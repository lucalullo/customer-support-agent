"""Authorized local exports and metadata-only operational audit."""

from typing import Annotated

from fastapi import APIRouter, Query, Response
from sqlalchemy import text

from support.auth import DB, Actor, Admin
from support.db import audit
from support.tickets import Record, require_staff, ticket

router = APIRouter()


@router.get("/audit")
def events(
    actor: Admin,
    db: DB,
    before: Annotated[int, Query(gt=0)] = 9223372036854775807,
    action: Annotated[str, Query(max_length=64)] = "",
) -> list[Record]:
    rows = db.execute(
        text("""
        SELECT id,occurred_at,actor_id,action,resource,outcome FROM audit_events
        WHERE id<:before AND (:action='' OR action=:action) ORDER BY id DESC LIMIT 100
    """),
        dict(before=before, action=action),
    ).mappings()
    audit(db, actor.id, "audit.read", "events")
    return [dict(row) for row in rows]


@router.get("/tickets/{tid}/export")
def export_case(tid: int, actor: Actor, db: DB, response: Response) -> Record:
    require_staff(actor, supervisor=True)
    item = ticket(db, actor, tid)
    # This is a manual review bundle. Staff-only content and model context stay internal.
    info = db.execute(
        text("""
        SELECT id,body,received_at FROM messages WHERE ticket_id=:tid AND kind='customer' ORDER BY id
    """),
        dict(tid=tid),
    ).mappings()
    delivered = db.execute(
        text("""
        SELECT d.content,d.revision,o.id AS delivery_id,c.accepted_at FROM drafts d
        JOIN outbox o ON d.id=o.draft_id JOIN demo_receipts c ON c.delivery_id=o.id
        WHERE d.ticket_id=:tid ORDER BY o.id
    """),
        dict(tid=tid),
    ).mappings()
    # A provider acceptance is separate from the demo ledger and from proof of delivery.
    # An ambiguous submission must not disappear from a manual data review.
    external = db.execute(
        text("""
        SELECT d.content,d.revision,o.id AS delivery_id,o.state,o.updated_at
        FROM drafts d JOIN outbox o ON o.draft_id=d.id
        JOIN trial_dispatch c ON c.delivery_id=o.id
        WHERE d.ticket_id=:tid AND d.channel='gmail_test'
          AND o.state IN ('SENDING','SENT','UNKNOWN') ORDER BY o.id
    """),
        dict(tid=tid),
    ).mappings()
    audit(db, actor.id, "ticket.export", f"ticket/{tid}/v{item['version']}")
    response.headers["Content-Disposition"] = f'attachment; filename="ticket-{tid}.json"'
    return {
        "id": tid,
        "version": item["version"],
        "subject": item["subject"],
        "customer": item["customer"],
        "status": item["status"],
        "inbound": [dict(row) for row in info],
        "simulated_replies": [dict(row) for row in delivered],
        "trial_submissions": [dict(row) for row in external],
    }
