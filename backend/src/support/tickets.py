import re
from email import policy
from email.errors import MessageError
from email.message import EmailMessage, MIMEPart
from email.parser import BytesParser
from hashlib import sha256
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Body, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy import Connection, text

from support.auth import DB, Actor
from support.db import audit
from support.screening import after_follow_up, can_progress

router = APIRouter(prefix="/tickets")
State = Literal["NEW", "OPEN", "WAITING_CUSTOMER", "WAITING_INTERNAL", "RESOLVED", "CLOSED"]
Priority = Literal["low", "normal", "high", "urgent"]
Language = Literal["it", "en"]
Category = Literal[
    "shipping",
    "delay",
    "returns",
    "damage",
    "product",
    "billing",
    "technical",
    "complaint",
    "privacy",
    "unknown",
]
Content = Annotated[str, Field(min_length=1, max_length=20000)]
Record = dict[str, Any]
transitions: dict[str, set[str]] = {
    "NEW": {"OPEN"},
    "OPEN": {"WAITING_CUSTOMER", "WAITING_INTERNAL", "RESOLVED"},
    "WAITING_CUSTOMER": {"OPEN", "RESOLVED"},
    "WAITING_INTERNAL": {"OPEN", "RESOLVED"},
    "RESOLVED": {"OPEN", "CLOSED"},
    "CLOSED": set(),
}


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    @field_validator("*", mode="before")
    @classmethod
    def valid_text(cls, value: Any) -> Any:
        # PostgreSQL text and UTF-8 cannot represent these JSON inputs.
        if isinstance(value, str) and ("\x00" in value or re.search(r"[\ud800-\udfff]", value)):
            raise ValueError("Invalid text character")
        return value


class NewTicket(Input):
    customer: str = Field(pattern=r"^[a-z0-9._+-]{1,64}@[a-z0-9.-]{1,128}\.invalid$")
    subject: str = Field(min_length=1, max_length=200, pattern=r"^[^\r\n]+$")
    body: Content
    language: Language
    category: Category = "unknown"
    priority: Priority = "normal"


class Edit(Input):
    version: int = Field(gt=0)
    status: State | None = None
    assignee: int | None = Field(default=None, gt=0)
    priority: Priority | None = None
    category: Category | None = None

    @model_validator(mode="after")
    def valid_changes(self) -> "Edit":
        changed = self.model_fields_set - {"version"}
        if not changed or any(getattr(self, key) is None for key in changed - {"assignee"}):
            raise ValueError("Provide a valid update")
        return self


class Note(Input):
    version: int = Field(gt=0)
    body: Content


def require_staff(actor: Actor, *, supervisor: bool = False) -> None:
    if actor.role == "admin" or (supervisor and actor.role != "supervisor"):
        raise HTTPException(403, "Insufficient privileges")


def ticket(
    db: Connection, actor: Actor, tid: int, version: int | None = None, *, lock: bool = False
) -> Record:
    require_staff(actor)
    query = "SELECT * FROM tickets WHERE id=:tid AND (:team OR assignee=:uid)"
    if version is not None or lock:
        query += " FOR UPDATE"
    else:
        query += " FOR SHARE"
    row = (
        db.execute(text(query), dict(tid=tid, team=actor.role == "supervisor", uid=actor.id))
        .mappings()
        .first()
    )
    if not row:
        raise HTTPException(404, "Ticket unavailable")
    if version is not None and row["version"] != version:
        raise HTTPException(409, "Reload the updated ticket")
    return dict(row)


def history(db: Connection, actor: Actor, item: Record, action: str) -> None:
    db.execute(
        text("""
        INSERT INTO ticket_history(ticket_id,actor_id,version,action,status,assignee)
        VALUES (:id,:actor,:version,:action,:status,:assignee)
    """),
        {**item, "actor": actor.id, "action": action},
    )
    audit(db, actor.id, action, f"ticket/{item['id']}/v{item['version']}")


def insert_ticket(
    db: Connection, actor: Actor, data: NewTicket, parent: int | None = None
) -> Record:
    assigned = actor.id if actor.role == "operator" else None
    row = (
        db.execute(
            text("""
        INSERT INTO tickets(customer,subject,language,category,priority,assignee,follow_up_of)
        VALUES (:customer,:subject,:language,:category,:priority,:assigned,:parent)
        RETURNING *
    """),
            {**data.model_dump(exclude={"body"}), "assigned": assigned, "parent": parent},
        )
        .mappings()
        .one()
    )
    return dict(row)


def message(
    db: Connection,
    tid: int,
    body: str,
    author: int | None = None,
    external: str | None = None,
    parent: str | None = None,
    fingerprint: str | None = None,
) -> None:
    db.execute(
        text("""
        INSERT INTO messages(ticket_id, kind, body, author_id, external_id, parent_id, fingerprint)
        VALUES (:tid,:kind,:body,:author,:external,:parent,:fingerprint)
    """),
        dict(
            tid=tid,
            kind="customer" if author is None else "note",
            body=body,
            author=author,
            external=external,
            parent=parent,
            fingerprint=fingerprint,
        ),
    )


def revise(db: Connection, item: Record) -> Record:
    row = (
        db.execute(
            text("""
        UPDATE tickets SET version=version+1,updated_at=clock_timestamp(),status=:status,
        priority=:priority,category=:category,assignee=:assignee,triage_state=:triage_state
        WHERE id=:id AND version=:version RETURNING *
    """),
            item,
        )
        .mappings()
        .first()
    )
    if not row:
        raise HTTPException(409, "Ticket changed")
    return dict(row)


def reopen_for_message(db: Connection, previous: Record) -> Record:
    return revise(
        db,
        {**previous, "status": "OPEN", "triage_state": after_follow_up(previous["triage_state"])},
    )


@router.post("", status_code=201)
def create(data: NewTicket, actor: Actor, db: DB) -> Record:
    require_staff(actor)
    item = insert_ticket(db, actor, data)
    message(db, item["id"], data.body)
    history(db, actor, item, "ticket.create")
    return item


@router.get("")
def inbox(
    actor: Actor,
    db: DB,
    status: State | None = None,
    category: Category | None = None,
    priority: Priority | None = None,
    assignee: int | None = None,
    q: Annotated[str, Query(max_length=100)] = "",
    page: Annotated[int, Query(ge=1, le=100000)] = 1,
    size: Annotated[int, Query(ge=1, le=100)] = 25,
    sort: Literal["recent", "oldest", "action"] = "recent",
) -> Record:
    require_staff(actor)
    filters = ["(:team OR t.assignee=:uid)"]
    params: Record = dict(
        team=actor.role == "supervisor", uid=actor.id, limit=size, offset=(page - 1) * size
    )
    for field, value in (
        ("status", status),
        ("priority", priority),
        ("assignee", assignee),
        ("category", category),
    ):
        if value is not None:
            filters.append(f"t.{field}=:{field}")
            params[field] = value
    if q.strip():
        filters.append("""(strpos(lower(subject), lower(:query))>0 OR EXISTS
            (SELECT FROM messages m WHERE m.ticket_id=t.id AND m.kind='customer'
            AND strpos(lower(m.body), lower(:query))>0))""")
        params["query"] = q.strip()
    # Both the page boundary and the JSON array must use the same total order.
    order = "updated_at ASC,id ASC" if sort == "oldest" else "updated_at DESC,id DESC"
    if sort == "action":
        order = (
            "CASE WHEN status IN ('CLOSED','RESOLVED') THEN 3 "
            "WHEN priority='urgent' THEN 0 WHEN priority='high' THEN 1 ELSE 2 END, " + order
        )
    rows = (
        db.execute(
            text(f"""
        WITH visible AS (SELECT t.* FROM tickets t WHERE {" AND ".join(filters)}),
        page AS (SELECT * FROM visible ORDER BY {order} LIMIT :limit OFFSET :offset)
        SELECT count(*) AS total, count(*) FILTER (WHERE status NOT IN ('CLOSED','RESOLVED')) AS backlog,
               (SELECT coalesce(json_agg(page ORDER BY {order}),'[]') FROM page) AS items
        FROM visible
    """),
            params,
        )
        .mappings()
        .one()
    )
    return dict(rows)


@router.get("/{tid}")
def detail(tid: int, actor: Actor, db: DB) -> Record:
    item = ticket(db, actor, tid)
    audit(db, actor.id, "ticket.read", f"ticket/{tid}")
    for key, query in {
        "conversation": "SELECT id,body,received_at,external_id FROM messages WHERE ticket_id=:tid AND kind='customer' ORDER BY id",
        "notes": "SELECT id,body,author_id,received_at FROM messages WHERE ticket_id=:tid AND kind='note' ORDER BY id",
        "history": "SELECT version,actor_id,action,status,assignee,occurred_at FROM ticket_history WHERE ticket_id=:tid ORDER BY version",
    }.items():
        item[key] = [dict(row) for row in db.execute(text(query), {"tid": tid}).mappings()]
    return item


@router.patch("/{tid}")
def edit(tid: int, data: Edit, actor: Actor, db: DB) -> Record:
    item = ticket(db, actor, tid, data.version)
    if item["status"] == "CLOSED":
        raise HTTPException(409, "Closed ticket")
    if "assignee" in data.model_fields_set:
        require_staff(actor, supervisor=True)
        if data.assignee is not None and not db.scalar(
            text("""
            SELECT id FROM users WHERE id=:uid AND active AND role='operator' FOR SHARE
        """),
            dict(uid=data.assignee),
        ):
            raise HTTPException(422, "Invalid operator")
    # Check the prospective restriction before a combined category and status edit.
    if data.category and data.category != item["category"]:
        if "privacy" in (item["category"], data.category):
            if item["status"] == "RESOLVED" and data.status != "OPEN":
                raise HTTPException(409, "Reopen the ticket before changing its privacy scope")
            item["triage_state"] = "referred"
    if data.status is not None:
        if data.status == "CLOSED":
            require_staff(actor, supervisor=True)
        if data.status not in transitions[item["status"]]:
            raise HTTPException(409, "Invalid transition")
        if data.status != "OPEN" and not can_progress(
            item["triage_state"], supervisor=actor.role == "supervisor"
        ):
            raise HTTPException(409, "Complete human triage before changing this status")
    changes = data.model_dump(exclude_unset=True, exclude={"version"})
    if all(item[k] == v for k, v in changes.items()):
        raise HTTPException(409, "No changes")
    updated = revise(db, {**item, **changes})
    history(db, actor, updated, "ticket.edit")
    return updated


@router.post("/{tid}/notes", status_code=201)
def add_note(tid: int, data: Note, actor: Actor, db: DB) -> Record:
    item = ticket(db, actor, tid, data.version)
    if item["status"] == "CLOSED":
        raise HTTPException(409, "Closed ticket")
    message(db, tid, data.body, actor.id)
    updated = revise(db, item)
    history(db, actor, updated, "ticket.note")
    return updated


def plain_body(mail: EmailMessage) -> str:
    # Never follow links, render active markup or open a nested message.
    if mail.get_content_disposition() == "attachment" or mail.get_filename():
        raise ValueError
    content: MIMEPart = mail
    if mail.get_content_type() == "multipart/alternative":
        parts = list(mail.iter_parts())
        if not 1 <= len(parts) <= 2 or any(
            part.get_content_type() not in ("text/plain", "text/html")
            or part.get_filename()
            or part.get_content_disposition() == "attachment"
            for part in parts
        ):
            raise ValueError
        plain = [part for part in parts if part.get_content_type() == "text/plain"]
        if len(plain) != 1:
            raise ValueError
        content = plain[0]
    if content.get_content_type() != "text/plain":
        raise ValueError
    decoded = content.get_content()
    if not isinstance(decoded, str) or any(c in decoded for c in ("\x00", "\ufffd")):
        raise ValueError
    return decoded


def parse_email(raw: bytes, language: Language) -> tuple[NewTicket, str, str | None]:
    try:
        if len(raw) > 65536 or b"\x00" in raw or any(len(line) > 998 for line in raw.splitlines()):
            raise ValueError
        mail = BytesParser(policy=policy.default.clone(raise_on_defect=True)).parsebytes(raw)
        if not isinstance(mail, EmailMessage) or len(mail) > 100:
            raise ValueError
        if any(
            len(mail.get_all(h, [])) > 1
            for h in (
                "From",
                "To",
                "Subject",
                "Message-ID",
                "In-Reply-To",
                "References",
                "Content-Type",
                "Content-Disposition",
                "Content-Transfer-Encoding",
            )
        ):
            raise ValueError
        if (
            not mail["From"]
            or any(mail[key] for key in ("Bcc", "Cc", "Resent-To", "Resent-From"))
            or str(mail["To"]) != "help@demo.invalid"
            or len(mail["From"].addresses) != 1
        ):
            raise ValueError
        customer = mail["From"].addresses[0].addr_spec.lower()
        external = str(mail["Message-ID"])
        parent = str(mail["In-Reply-To"]) if mail["In-Reply-To"] else None
        refs = str(mail["References"] or "").split()
        if len(refs) > 20 or (refs and parent and refs[-1] != parent):
            raise ValueError
        if not parent and refs:
            parent = refs[-1]
        if (
            external == parent
            or external in refs
            or any(ord(char) < 32 for char in str(mail["Subject"]))
        ):
            raise ValueError
        for ref in (external, parent, *refs):
            if ref is not None and (
                len(ref) > 254
                or not re.fullmatch(r"<[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+>", ref)
                or not ref.endswith(">")
                or "@" not in ref
                or any(c.isspace() for c in ref)
            ):
                raise ValueError
        decoded = plain_body(mail)
        return (
            NewTicket(
                customer=customer,
                subject=str(mail["Subject"] or ""),
                body=decoded,
                language=language,
            ),
            external,
            parent,
        )
    except (
        ValueError,
        TypeError,
        AttributeError,
        LookupError,
        MessageError,
        RecursionError,
    ) as error:
        raise HTTPException(422, "Unsupported local email") from error


@router.post("/import/email", status_code=201)
def import_email(
    actor: Actor,
    db: DB,
    response: Response,
    language: Language,
    raw: Annotated[bytes, Body(media_type="message/rfc822", max_length=65536)],
    verified: bool = False,
) -> Record:
    require_staff(actor, supervisor=True)
    data, external, parent = parse_email(raw, language)
    fingerprint = sha256(raw).hexdigest()
    db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:key,0))"), {"key": external})
    if db.scalar(
        text("SELECT 1 FROM retired_messages WHERE digest=:fingerprint"),
        dict(fingerprint=sha256(external.encode()).hexdigest()),
    ):
        raise HTTPException(410, "Previously removed message")
    existing = (
        db.execute(
            text("""
        SELECT t.id, m.fingerprint FROM messages m
        JOIN tickets t ON t.id=m.ticket_id WHERE external_id=:key
    """),
            {"key": external},
        )
        .mappings()
        .first()
    )
    if existing:
        if existing["fingerprint"] != fingerprint:
            raise HTTPException(409, "Conflicting message identifier")
        response.status_code = 200
        return {"id": existing["id"], "duplicate": True}
    previous = None
    if parent and verified:
        previous = (
            db.execute(
                text("""
            SELECT t.* FROM tickets t JOIN messages m ON m.ticket_id=t.id
            WHERE m.external_id=:parent AND t.customer=:address FOR UPDATE OF t
        """),
                dict(parent=parent, address=data.customer),
            )
            .mappings()
            .first()
        )
    if previous and previous["status"] != "CLOSED":
        item = reopen_for_message(db, dict(previous))
    else:
        item = insert_ticket(db, actor, data, previous["id"] if previous else None)
    message(db, item["id"], data.body, external=external, parent=parent, fingerprint=fingerprint)
    history(db, actor, item, "mail.import")
    return {"id": item["id"], "duplicate": False}
