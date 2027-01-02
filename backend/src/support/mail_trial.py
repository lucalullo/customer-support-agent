"""Database side of the dedicated two-address trial. Network calls are outside transactions."""

from email import policy
from email.parser import BytesParser
from hashlib import sha256
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import Connection, text

from support.auth import Account
from support.db import audit, engine
from support.gmail import ApprovedReply, Gmail, Incoming, Mailbox, Receipt, Unavailable
from support.review import check, reviewer, validate_approval
from support.tickets import (
    NewTicket,
    history,
    insert_ticket,
    message,
    reopen_for_message,
    require_staff,
    ticket,
)


class TrialMailbox(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    account: str
    correspondent: str
    operator_id: int = Field(gt=0)
    authorization: Literal["DEDICATED_SYNTHETIC_GMAIL"]
    allow_send: bool = False
    messages: dict[
        Annotated[str, Field(pattern=r"^[a-zA-Z0-9_-]{1,120}$")],
        Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")],
    ] = Field(max_length=100)

    def binding(self) -> Mailbox:
        return Mailbox(self.account, self.correspondent, enabled=True, test_verified=True)


def supervisor(db: Connection, key: int) -> Account:
    actor = Account.model_validate(reviewer(db, key))
    require_staff(actor, supervisor=True)
    return actor


def intake(
    db: Connection,
    actor: Account,
    config: Mailbox,
    selected: Incoming,
    language: Literal["it", "en"],
) -> int:
    require_staff(actor, supervisor=True)
    if selected.sender != config.correspondent or not (config.enabled and config.test_verified):
        raise Unavailable("invalid_correspondent")
    mime = BytesParser(policy=policy.default).parsebytes(selected.raw)
    body = mime.get_payload(decode=True)
    if (
        not isinstance(body, bytes)
        or mime.defects
        or mime.get_content_type() != "text/plain"
        or str(mime["To"]) != config.account
        or str(mime["From"]) != selected.sender
        or str(mime["Message-ID"]) != selected.external
        or str(mime["Subject"]) != selected.subject
    ):
        raise Unavailable("invalid_body")
    case = NewTicket(
        customer="trial@demo.invalid",
        subject=selected.subject,
        language=language,
        body=body.decode(mime.get_content_charset() or "ascii", errors="strict"),
    )
    values = dict(
        mailbox=config.account,
        sender=selected.sender,
        pid=selected.provider_id,
        thread=selected.thread,
        external=selected.external,
        subject=selected.subject,
        signature=sha256(selected.raw).hexdigest(),
    )
    db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:mailbox,1))"), values)
    duplicate = (
        db.execute(
            text("""
        SELECT m.ticket_id,m.fingerprint,g.provider_id,g.external_id,g.thread_id,g.sender FROM trial_mail g
        JOIN messages m ON m.id=g.message_id WHERE g.mailbox=:mailbox AND
        (g.provider_id=:pid OR g.external_id=:external)
    """),
            values,
        )
        .mappings()
        .all()
    )
    if duplicate:
        if len(duplicate) != 1 or tuple(duplicate[0].values())[1:] != (
            values["signature"],
            selected.provider_id,
            selected.external,
            selected.thread,
            selected.sender,
        ):
            raise Unavailable("conflicting_identity")
        return int(duplicate[0]["ticket_id"])
    retired = sha256(selected.external.encode()).hexdigest()
    if db.scalar(text("SELECT 1 FROM retired_messages WHERE digest=:hash"), dict(hash=retired)):
        raise Unavailable("retired")
    if db.scalar(text("SELECT 1 FROM messages WHERE external_id=:external"), values):
        raise Unavailable("external_identity_collision")
    parent = (
        db.execute(
            text("""
        SELECT t.* FROM tickets t JOIN messages m ON m.ticket_id=t.id JOIN trial_mail g ON g.message_id=m.id
        WHERE g.mailbox=:mailbox AND g.sender=:sender AND g.thread_id=:thread
        ORDER BY m.id DESC LIMIT 1 FOR UPDATE OF t
    """),
            values,
        )
        .mappings()
        .first()
    )
    if parent and (parent["customer"] != selected.sender or parent["language"] != language):
        raise Unavailable("thread_conflict")
    if parent and parent["status"] != "CLOSED":
        item = reopen_for_message(db, dict(parent))
    else:
        item = insert_ticket(db, actor, case, parent["id"] if parent else None)
        db.execute(
            text("UPDATE tickets SET customer=:sender WHERE id=:tid"),
            dict(sender=selected.sender, tid=item["id"]),
        )
    message(db, item["id"], case.body, external=selected.external, fingerprint=values["signature"])
    db.execute(
        text("""
        INSERT INTO trial_mail(message_id,mailbox,sender,provider_id,thread_id,external_id,subject)
        SELECT id,:mailbox,:sender,:pid,:thread,:external,:subject FROM messages WHERE external_id=:external AND ticket_id=:tid
    """),
        {**values, "tid": item["id"]},
    )
    history(db, actor, item, "mail.import")
    audit(db, actor.id, "trial.import", f"ticket/{item['id']}")
    return int(item["id"])


def bind(
    db: Connection, settings: TrialMailbox, key: int, *, recovery: bool = False
) -> ApprovedReply:
    config = settings.binding()
    actor = supervisor(db, settings.operator_id)
    if not recovery and not settings.allow_send:
        raise Unavailable("sending_disabled")
    row = (
        db.execute(
            text("""
        SELECT o.*,g.*,r.reviewer,d.ticket_version,d.revision,d.content,d.recipient,d.channel,m.fingerprint
        FROM outbox o JOIN trial_mail g ON g.message_id=o.inbound_id
        JOIN drafts d ON d.id=o.draft_id JOIN reviews r ON r.draft_id=d.id
        JOIN messages m ON m.id=g.message_id
        WHERE o.id=:key AND r.decision='approve' AND r.reviewer_role='supervisor'
        AND o.state=:state AND g.mailbox=:box AND g.sender=:sender AND d.recipient=g.sender
        AND d.ticket_id=o.ticket_id AND d.channel='gmail_test'
        AND m.ticket_id=o.ticket_id AND m.external_id=g.external_id
        FOR UPDATE OF o
    """),
            dict(
                key=key,
                state="UNKNOWN" if recovery else "PENDING",
                box=config.account,
                sender=config.correspondent,
            ),
        )
        .mappings()
        .first()
    )
    if not row or not config.enabled or not config.test_verified:
        raise Unavailable("invalid_binding")
    if not recovery:
        expected = settings.messages.get(row["provider_id"])
        if not expected or expected != row["fingerprint"]:
            raise Unavailable("message_not_authorized")
        sender = reviewer(db, row["requested_by"])
        if (
            sender["role"] != "supervisor"
            or sender["auth_version"] != row["auth_version"]
            or actor.id != row["requested_by"]
        ):
            raise Unavailable("stale_operator")
        item = ticket(db, actor, row["ticket_id"], lock=True)
        check(db, item, row["draft_id"], actor)
        validate_approval(db, item, row["draft_id"])
        if (
            db.scalar(
                text("SELECT max(id) FROM messages WHERE ticket_id=:tid AND kind='customer'"),
                dict(tid=item["id"]),
            )
            != row["message_id"]
        ):
            raise Unavailable("inbound_changed")
    return ApprovedReply(
        key,
        row["ticket_version"],
        row["revision"],
        row["reviewer"],
        row["recipient"],
        row["content"],
        row["subject"],
        row["external_id"],
        row["thread_id"],
    )


def dispatch(
    gateway: Gmail, settings: TrialMailbox, key: int, confirmation: str, *, recovery: bool = False
) -> Receipt:
    box = gateway.config
    if box != settings.binding():
        raise Unavailable("account_changed")
    operator = settings.operator_id
    with engine.begin() as db:
        reply = bind(db, settings, key, recovery=recovery)
        reference = reply.reference_id(box.account)
        if recovery:
            if (
                db.scalar(
                    text("SELECT reference FROM trial_dispatch WHERE delivery_id=:key"),
                    dict(key=key),
                )
                != reference
            ):
                raise Unavailable("reference_mismatch")
        else:
            if confirmation != reference:
                raise Unavailable("exact_confirmation_required")
            db.execute(
                text("INSERT INTO trial_dispatch(delivery_id,reference) VALUES (:key,:ref)"),
                dict(key=key, ref=reference),
            )
            db.execute(
                text("""UPDATE outbox SET state='SENDING', lease_until=clock_timestamp()+interval '60 seconds',
                updated_at=clock_timestamp() WHERE id=:key"""),
                dict(key=key),
            )
            audit(db, operator, "trial.claim", f"outbox/{key}")
    try:
        receipt = gateway.reconcile(reply) if recovery else gateway.submit_once(reply)
        if receipt.state == "SENT" and not receipt.provider_id:
            receipt = Receipt("UNKNOWN")
    except Exception:
        receipt = Receipt("UNKNOWN")
    with engine.begin() as db:
        state = db.scalar(
            text("""UPDATE outbox SET state=:state,lease_until=NULL,updated_at=clock_timestamp()
            WHERE id=:key AND state IN ('SENDING','UNKNOWN') RETURNING state"""),
            dict(key=key, state=receipt.state),
        )
        if not state:
            raise Unavailable("already_reconciled")
        if receipt.state == "SENT":
            db.execute(
                text("UPDATE trial_dispatch SET provider_id=:pid WHERE delivery_id=:key"),
                dict(pid=receipt.provider_id, key=key),
            )
        audit(
            db,
            operator,
            "trial.reconcile" if recovery else "trial.finish",
            f"outbox/{key}",
            receipt.state,
        )
    return receipt
