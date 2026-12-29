"""Operator-initiated maintenance. Preview by default, never scheduled by the API."""

import argparse
from pathlib import Path

from sqlalchemy import URL, Connection, create_engine, text

from support.audit import audit


def sweep(db: Connection, days: int, apply: bool = False) -> list[int]:
    if not 1 <= days <= 3650:
        raise ValueError("Choose a retention period in days between 1 and 3650")
    db.execute(text("SELECT pg_advisory_xact_lock(318412)"))
    ids = list(
        db.execute(
            text("""
        SELECT t.id FROM tickets t
        WHERE status='CLOSED' AND updated_at < clock_timestamp()-make_interval(days=>:days)
        AND NOT EXISTS (SELECT FROM tickets child WHERE child.follow_up_of=t.id)
        AND NOT EXISTS (SELECT FROM outbox o WHERE o.ticket_id=t.id AND state IN ('PENDING','SENDING','UNKNOWN'))
        AND NOT EXISTS (SELECT FROM analysis_jobs j WHERE j.ticket_id=t.id AND state IN ('QUEUED','RUNNING'))
        ORDER BY updated_at,id LIMIT 100 FOR UPDATE SKIP LOCKED
    """),
            dict(days=days),
        ).scalars()
    )
    if not apply:
        return ids
    for tid in ids:
        erase(db, tid)
    db.execute(text("DELETE FROM sessions WHERE expires_at<now()"))
    db.execute(text("DELETE FROM enrollment WHERE expires_at<now()"))
    db.execute(text("DELETE FROM attempts WHERE started<now()-interval '1 day'"))
    db.execute(text("DELETE FROM retired_messages WHERE retired_at<now()-interval '30 days'"))
    return ids


def erase(db: Connection, tid: int) -> None:
    # Called by the maintenance owner after checking age, dependencies and outstanding work.
    params = {"tid": tid}
    db.execute(
        text("""
        INSERT INTO retired_messages(digest)
        SELECT encode(sha256(convert_to(external_id,'UTF8')),'hex')
        FROM messages WHERE ticket_id=:tid AND external_id IS NOT NULL ON CONFLICT DO NOTHING
    """),
        params,
    )
    db.execute(
        text("""
        UPDATE messages SET parent_id=NULL WHERE parent_id IN
        (SELECT external_id FROM messages WHERE ticket_id=:tid AND external_id IS NOT NULL)
    """),
        params,
    )
    db.execute(
        text(
            "DELETE FROM demo_receipts WHERE delivery_id IN (SELECT id FROM outbox WHERE ticket_id=:tid)"
        ),
        params,
    )
    if db.scalar(
        text(
            "SELECT 1 FROM outbox WHERE ticket_id=:tid AND state IN ('PENDING','SENDING','UNKNOWN')"
        ),
        params,
    ):
        raise ValueError("Unsettled delivery")
    db.execute(text("DELETE FROM outbox WHERE ticket_id=:tid"), params)
    db.execute(
        text("DELETE FROM reviews WHERE draft_id IN (SELECT id FROM drafts WHERE ticket_id=:tid)"),
        params,
    )
    for table in ("drafts", "analysis_jobs", "ai_runs", "messages", "ticket_history"):
        db.execute(text(f"DELETE FROM {table} WHERE ticket_id=:tid"), params)
    db.execute(text("DELETE FROM tickets WHERE id=:tid"), params)
    audit(db, None, "retention.delete", f"ticket/{tid}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--closed-days", required=True, type=int)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    secret = Path("/run/private/admin").read_text().strip()
    owner = create_engine(
        URL.create("postgresql+psycopg", "postgres", secret, "db", database="support"),
        hide_parameters=True,
    )
    with owner.begin() as conn:
        ids = sweep(conn, args.closed_days, args.apply)
    print("Removed" if args.apply else "Eligible", len(ids), "closed tickets", ids)


if __name__ == "__main__":
    main()
