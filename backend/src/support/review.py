"""Human review and immutable, exact-message authorization for the local demo."""

from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import Field
from sqlalchemy import Connection, text

from support.auth import DB, Account, Actor
from support.db import audit
from support.knowledge import applicable, retrieve
from support.providers import critical_request, unsafe_reply
from support.screening import Screening, after_screening, restricted
from support.tickets import Input, Record, history, require_staff, revise, ticket

router = APIRouter(prefix="/tickets")
policy_revision = 6
clarifications = {
    "it": "Per individuare la procedura corretta, puoi precisare il problema senza includere dati sensibili?",
    "en": "Could you describe the issue in more detail without sharing sensitive information?",
}
acknowledgments = {
    "it": "Grazie per averci scritto. Abbiamo ricevuto la tua richiesta.",
    "en": "Thank you for writing. We have received your request.",
}


class TriageDecision(Input):
    screening: Screening
    version: int = Field(gt=0)
    previous: int = Field(ge=0)
    run_id: int = Field(ge=0)


class Compose(TriageDecision):
    run_id: int = Field(gt=0)
    body: str = Field(min_length=1, max_length=4000)


class Decision(Input):
    decision: Literal["approve", "reject"]
    reason: str = Field(min_length=2, max_length=400)


def latest(db: Connection, tid: int) -> int:
    return int(
        db.scalar(
            text("SELECT coalesce(max(revision),0) FROM drafts WHERE ticket_id=:tid"), dict(tid=tid)
        )
    )


@router.post("/{tid}/triage")
def triage(tid: int, data: TriageDecision, actor: Actor, db: DB) -> Record:
    """Record a decision without needing a source, a model run or a reply."""
    item = ticket(db, actor, tid, data.version)
    last_run = db.scalar(text("SELECT max(id) FROM ai_runs WHERE ticket_id=:t"), {"t": tid})
    if (
        item["status"] == "CLOSED"
        or (last_run or 0) != data.run_id
        or latest(db, tid) != data.previous
    ):
        raise HTTPException(409, "Triage context has changed")
    state = item["triage_state"]
    if state in restricted and data.screening == "checked":
        require_staff(actor, supervisor=True)
    # Manual work is possible before analysis or after the run budget is exhausted.
    # Retain the same deterministic guard even in that path.
    if state not in restricted and data.screening == "checked":
        bodies = (
            db.execute(
                text("""
                SELECT body FROM messages WHERE ticket_id=:t AND kind='customer'
                ORDER BY id DESC LIMIT 9
            """),
                {"t": tid},
            )
            .scalars()
            .all()
        )
        if (
            item["category"] == "privacy"
            or item["risk"] in {"high", "medium"}
            or critical_request(item["subject"])
            or len(bodies) >= 9
            or any(critical_request(body) for body in bodies)
        ):
            state = "referred"
    target = after_screening(state, data.screening, supervisor=actor.role == "supervisor")
    if target == item["triage_state"]:
        raise HTTPException(409, "Triage already recorded")
    item["triage_state"] = target
    if item["status"] == "NEW" or (item["status"] == "RESOLVED" and target == "referred"):
        item["status"] = "OPEN"
    updated = revise(db, item)
    history(db, actor, updated, "triage." + target)
    return updated


def valid_source(db: Connection, item: Record, result: Record) -> bool:
    # Re-evaluate uniqueness, expiry, scope and applicability against the original
    # customer question even if the cited article itself has not changed.
    ref = result.get("evidence")
    if not ref:
        return False
    bodies = (
        db.execute(
            text("""
            SELECT body FROM messages WHERE ticket_id=:tid AND kind='customer'
            ORDER BY id DESC LIMIT 2
        """),
            dict(tid=item["id"]),
        )
        .scalars()
        .all()
    )
    if len(bodies) != 1:
        return False
    category = result["triage"]["category"]
    hits = retrieve(db, None, bodies[0], item["language"], category, customer_safe=True)
    return (
        len(hits) == 1
        and all(
            hits[0][field] == ref.get(field) for field in ("id", "revision", "position", "body")
        )
        and applicable(bodies[0], hits[0], category)
    )


def verdict(db: Connection, item: Record, result: Record, body: str) -> tuple[str, str]:
    lang = item["language"]
    if body in (clarifications[lang], acknowledgments[lang]):
        return "escalated", "manual_template"
    if unsafe_reply(body):
        return "blocked", "unsafe_claim"
    if result.get("outcome") != "proposed" or not valid_source(db, item, result):
        return "blocked", "missing_evidence"
    # Preserve the cited paragraph verbatim. Free edits remain available for correction.
    allowed = {result["draft"], result["evidence"]["body"]}
    if body not in allowed:
        return "blocked", "unsupported_change"
    if (
        item["risk"] in {"high", "medium"}
        or result["triage"]["risk"] != "low"
        or item["category"] != result["triage"]["category"]
        or item["category"] in {"privacy", "billing", "complaint", "unknown"}
    ):
        return "escalated", "supervisor_required"
    if item["triage_state"] in restricted or db.scalar(
        text("SELECT EXISTS(SELECT FROM drafts WHERE ticket_id=:t AND reason='human_referral')"),
        {"t": item["id"]},
    ):
        return "escalated", "human_referral"
    return "ordinary", "source_verified"


def current_run(db: Connection, item: Record) -> Record:
    row = (
        db.execute(
            text("""
        SELECT id,ticket_version,policy_version,result FROM ai_runs WHERE ticket_id=:tid ORDER BY id DESC LIMIT 1
    """),
            dict(tid=item["id"]),
        )
        .mappings()
        .first()
    )
    if (
        not row
        or row["ticket_version"] != item["version"]
        or row["policy_version"] != policy_revision
    ):
        raise HTTPException(409, "Refresh analysis")
    return dict(row)


@router.post("/{tid}/drafts", status_code=201)
def compose(tid: int, data: Compose, actor: Actor, db: DB) -> Record:
    item = ticket(db, actor, tid, data.version)
    run = current_run(db, item)
    if (
        run["id"] != data.run_id
        or latest(db, tid) != data.previous
        or item["status"] in {"CLOSED", "RESOLVED"}
    ):
        raise HTTPException(409, "Draft context has changed")
    kind, reason = verdict(db, item, run["result"], data.body)
    if data.screening == "refer" and kind != "blocked":
        kind, reason = "escalated", "human_referral"
    # A referral must survive even a blocked edit. A draft cannot clear a prior restriction.
    state = after_screening(
        item["triage_state"], data.screening, supervisor=actor.role == "supervisor"
    )
    db.execute(
        text("UPDATE tickets SET triage_state=:state WHERE id=:tid"),
        dict(state=state, tid=tid),
    )
    audit(db, actor.id, "screen." + data.screening, f"ticket/{tid}/run/{data.run_id}", state)
    row = (
        db.execute(
            text("""
        INSERT INTO drafts(ticket_id,ticket_version,run_id,author,revision,recipient,policy,content,disposition,reason,channel)
        VALUES (:tid,:version,:run_id,:uid,:revision,:recipient,:policy,:body,:kind,:reason,
        CASE WHEN EXISTS (SELECT FROM trial_mail g JOIN messages m ON m.id=g.message_id WHERE m.ticket_id=:tid)
        THEN 'gmail_test' ELSE 'demo' END) RETURNING *
    """),
            dict(
                tid=tid,
                version=data.version,
                run_id=data.run_id,
                uid=actor.id,
                revision=data.previous + 1,
                recipient=item["customer"],
                policy=policy_revision,
                body=data.body,
                kind=kind,
                reason=reason,
            ),
        )
        .mappings()
        .one()
    )
    audit(db, actor.id, "draft.create", f"ticket/{tid}/draft/{row['id']}", kind)
    return dict(row)


@router.get("/{tid}/drafts")
def drafts(tid: int, actor: Actor, db: DB) -> Record:
    item = ticket(db, actor, tid)
    runs = (
        db.execute(
            text("""
        SELECT id,ticket_version,policy_version,provider,model,result,created_at,elapsed_ms FROM ai_runs
        WHERE ticket_id=:tid ORDER BY id DESC LIMIT 1
    """),
            dict(tid=tid),
        )
        .mappings()
        .first()
    )
    versions = db.execute(
        text("""
        SELECT d.*,r.reviewer,r.decision,r.reason AS review_reason,r.reviewed_at,o.id AS delivery_id,o.state
        FROM drafts d LEFT JOIN reviews r ON d.id=r.draft_id LEFT JOIN outbox o ON d.id=o.draft_id
        WHERE d.ticket_id=:tid ORDER BY d.revision DESC
    """),
        dict(tid=tid),
    ).mappings()
    lang = item["language"]
    return {
        "run": dict(runs) if runs else None,
        "policy": policy_revision,
        "versions": [dict(v) for v in versions],
        "alternatives": [clarifications[lang], acknowledgments[lang]],
    }


def check(
    db: Connection, item: Record, draft_id: int, actor: Actor, *, approving: bool = True
) -> Record:
    draft = (
        db.execute(
            text("SELECT * FROM drafts WHERE id=:did AND ticket_id=:tid"),
            dict(did=draft_id, tid=item["id"]),
        )
        .mappings()
        .first()
    )
    if not draft:
        raise HTTPException(404, "Draft unavailable")
    if (
        draft["disposition"] != "ordinary" or draft["channel"] == "gmail_test"
    ) and actor.role != "supervisor":
        raise HTTPException(403, "Supervisor required")
    if (
        item["status"] in {"CLOSED", "RESOLVED"}
        or item["triage_state"] == "pending"
        or item["version"] != draft["ticket_version"]
        or latest(db, item["id"]) != draft["revision"]
        or item["customer"] != draft["recipient"]
        or draft["policy"] != policy_revision
    ):
        raise HTTPException(409, "Stale draft")
    run = current_run(db, item)
    if run["id"] != draft["run_id"]:
        raise HTTPException(409, "Newer analysis available")
    if approving:
        status, _ = verdict(db, item, run["result"], draft["content"])
        if status == "ordinary" and draft["reason"] == "human_referral":
            status = "escalated"
        if status == "blocked" or status != draft["disposition"]:
            raise HTTPException(409, "Correct the draft and submit a new revision")
    return dict(draft)


def reviewer(db: Connection, uid: int) -> Record:
    row = (
        db.execute(
            text(
                "SELECT id,username,role,active,auth_version FROM users WHERE id=:uid AND active FOR SHARE"
            ),
            dict(uid=uid),
        )
        .mappings()
        .first()
    )
    if not row:
        raise HTTPException(409, "Access withdrawn")
    return dict(row)


@router.post("/{tid}/drafts/{did}/review")
def review(tid: int, did: int, data: Decision, actor: Actor, db: DB) -> Record:
    item = ticket(db, actor, tid, lock=True)
    check(db, item, did, actor, approving=data.decision == "approve")
    revision = reviewer(db, actor.id)["auth_version"]
    saved = db.scalar(
        text("""
        INSERT INTO reviews(draft_id,reviewer,reviewer_role,auth_version,decision,reason)
        VALUES (:did,:uid,:role,:rev,:decision,:reason) ON CONFLICT DO NOTHING RETURNING draft_id
    """),
        dict(did=did, uid=actor.id, role=actor.role, rev=revision, **data.model_dump()),
    )
    if not saved:
        raise HTTPException(409, "Review already recorded")
    audit(db, actor.id, "review." + data.decision, f"ticket/{tid}/draft/{did}")
    return {"draft_id": did, "decision": data.decision}


def validate_approval(db: Connection, item: Record, did: int) -> Record:
    decision = (
        db.execute(
            text("""
        SELECT reviewer,reviewer_role,auth_version FROM reviews WHERE draft_id=:did AND decision='approve'
    """),
            dict(did=did),
        )
        .mappings()
        .first()
    )
    if not decision:
        raise HTTPException(409, "Approval required")
    account = reviewer(db, decision["reviewer"])
    if (
        account["auth_version"] != decision["auth_version"]
        or account["role"] != decision["reviewer_role"]
    ):
        raise HTTPException(409, "Approval expired")
    user = Account.model_validate(account)
    ticket(db, user, item["id"])
    return check(db, item, did, user)


@router.post("/{tid}/drafts/{did}/send", status_code=202)
def enqueue(tid: int, did: int, actor: Actor, db: DB) -> Record:
    item = ticket(db, actor, tid, lock=True)
    draft = check(db, item, did, actor)
    validate_approval(db, item, did)
    version = reviewer(db, actor.id)["auth_version"]
    key = db.scalar(
        text("""
        INSERT INTO outbox(draft_id,ticket_id,inbound_id,requested_by,auth_version)
        VALUES (:did,:tid,(SELECT max(id) FROM messages WHERE ticket_id=:tid AND kind='customer'),:uid,:rev)
        ON CONFLICT DO NOTHING RETURNING id
    """),
        dict(did=did, tid=tid, uid=actor.id, rev=version),
    )
    if not key:
        raise HTTPException(409, "Delivery intent already exists")
    audit(
        db,
        actor.id,
        "trial.enqueue" if draft["channel"] == "gmail_test" else "demo.enqueue",
        f"ticket/{tid}/draft/{did}",
    )
    return {"delivery_id": key, "state": "PENDING"}


@router.post("/{tid}/deliveries/{key}/reconcile")
def reconcile(tid: int, key: int, actor: Actor, db: DB) -> Record:
    if actor.role != "supervisor":
        raise HTTPException(403, "Supervisor required")
    ticket(db, actor, tid)
    state = db.scalar(
        text("""
        UPDATE outbox SET state=CASE WHEN EXISTS
            (SELECT FROM demo_receipts WHERE delivery_id=:key) THEN 'SENT' ELSE 'FAILED' END,
            updated_at=clock_timestamp()
        WHERE id=:key AND ticket_id=:tid AND state='UNKNOWN'
        AND NOT EXISTS (SELECT FROM trial_mail WHERE message_id=outbox.inbound_id) RETURNING state
    """),
        dict(key=key, tid=tid),
    )
    if not state:
        raise HTTPException(409, "Unknown delivery required")
    audit(db, actor.id, "demo.reconcile", f"outbox/{key}", state)
    return {"delivery_id": key, "state": state}


@router.post("/{tid}/deliveries/{key}/cancel")
def cancel_gmail(tid: int, key: int, actor: Actor, db: DB) -> Record:
    """Release only an unclaimed Gmail intent; the original approval stays immutable."""
    if actor.role != "supervisor":
        raise HTTPException(403, "Supervisor required")
    current = reviewer(db, actor.id)
    if current["role"] != "supervisor":
        raise HTTPException(409, "Access changed")
    # Lock the same outbox row as dispatch. Supervisors can access all tickets;
    # do not acquire a ticket lock here (enqueue locks the ticket first).
    pending = db.scalar(
        text("""
        SELECT o.id FROM outbox o JOIN drafts d ON d.id=o.draft_id
        WHERE o.id=:key AND o.ticket_id=:tid AND o.state='PENDING'
          AND d.channel='gmail_test'
          AND EXISTS (SELECT FROM trial_mail WHERE message_id=o.inbound_id)
          AND NOT EXISTS (SELECT FROM trial_dispatch WHERE delivery_id=o.id)
        FOR UPDATE OF o
    """),
        dict(key=key, tid=tid),
    )
    if not pending:
        raise HTTPException(409, "Unclaimed Gmail delivery required")
    db.execute(
        text("""
        UPDATE outbox SET state='CANCELLED',lease_until=NULL,updated_at=clock_timestamp()
        WHERE id=:key
    """),
        dict(key=key),
    )
    audit(db, actor.id, "trial.cancel", f"outbox/{key}", "CANCELLED")
    return {"delivery_id": key, "state": "CANCELLED"}
