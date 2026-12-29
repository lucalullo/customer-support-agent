"""Database-backed local delivery. No SMTP client or network transport."""

import logging
from typing import TYPE_CHECKING

from support.analysis import local_result, persist, snapshot
from support.tickets import Record

if TYPE_CHECKING:
    from support.trial_ai import Trial
import time

from fastapi import HTTPException
from sqlalchemy import Connection, text
from sqlalchemy.exc import SQLAlchemyError

from support.analysis import Analyze, analyze
from support.auth import Account
from support.db import audit, engine
from support.providers import default_provider
from support.review import check, reviewer, validate_approval
from support.tickets import ticket


def claim(db: Connection) -> int | None:
    # A previous process may have crashed after its external boundary.
    expired = db.execute(
        text("""
        UPDATE outbox SET state='UNKNOWN',updated_at=clock_timestamp(),lease_until=NULL
        WHERE state='SENDING' AND lease_until<clock_timestamp() RETURNING id
    """)
    ).scalars()
    for key in list(expired):
        audit(db, None, "delivery.expired", f"outbox/{key}", "UNKNOWN")
    key = db.scalar(
        text("""
        UPDATE outbox SET state='SENDING', lease_until=clock_timestamp()+interval '60 seconds',
               updated_at=clock_timestamp()
        WHERE id=(SELECT id FROM outbox WHERE state='PENDING'
        AND EXISTS (SELECT FROM drafts WHERE drafts.id=outbox.draft_id AND channel='demo')
        AND NOT EXISTS (SELECT FROM trial_mail WHERE message_id=outbox.inbound_id)
        ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED)
        RETURNING id
    """)
    )
    if key is not None:
        audit(db, None, "demo.claim", f"outbox/{key}")
        return int(key)
    return None


def deliver(db: Connection, key: int) -> str:
    row = (
        db.execute(
            text("""
        SELECT * FROM outbox WHERE id=:key AND state='SENDING'
          AND lease_until>clock_timestamp() FOR UPDATE
    """),
            dict(key=key),
        )
        .mappings()
        .first()
    )
    if not row:
        return "SKIPPED"
    try:
        sender = reviewer(db, row["requested_by"])
        if sender["auth_version"] != row["auth_version"]:
            raise HTTPException(409, "Permission changed")
        actor = Account.model_validate(sender)
        item = ticket(db, actor, row["ticket_id"], lock=True)
        draft = check(db, item, row["draft_id"], actor)
        if draft["channel"] != "demo":
            raise HTTPException(409, "Delivery channel changed")
        validate_approval(db, item, row["draft_id"])
    except HTTPException:
        state = "CANCELLED"
    else:
        if not db.scalar(
            text("SELECT lease_until>clock_timestamp() FROM outbox WHERE id=:key"), dict(key=key)
        ):
            return "SKIPPED"
        db.execute(text("INSERT INTO demo_receipts(delivery_id) VALUES (:key)"), dict(key=key))
        state = "SENT"
    db.execute(
        text("""
        UPDATE outbox SET state=:state,updated_at=clock_timestamp(),lease_until=NULL WHERE id=:key
    """),
        dict(state=state, key=key),
    )
    audit(db, None, "demo.finish", f"outbox/{key}", state)
    return state


def step() -> bool:
    with engine.begin() as db:
        key = claim(db)
    if key is None:
        return False
    with engine.begin() as db:
        deliver(db, key)
    return True


def remote_job(lease: dict[str, int], trial: "Trial") -> bool:
    from support.trial_ai import gate, infer, reserve

    def load(db: Connection) -> tuple[Account, int, int, Record]:
        row = (
            db.execute(
                text("""
            SELECT * FROM analysis_jobs WHERE id=:key AND attempts=:attempt AND state='RUNNING'
            AND lease_until>clock_timestamp() FOR UPDATE
        """),
                lease,
            )
            .mappings()
            .first()
        )
        if not row:
            raise HTTPException(409, "Expired analysis")
        user = reviewer(db, row["requester"])
        if user["auth_version"] != row["auth_version"]:
            raise HTTPException(409, "Access changed")
        actor = Account.model_validate(user)
        tid, version = row["ticket_id"], row["ticket_version"]
        context, multiple = snapshot(db, actor, tid, version)
        return (
            actor,
            tid,
            version,
            {
                "context": context,
                "multiple": multiple,
                "result": local_result(db, actor, context, multiple, default_provider()),
            },
        )

    def finish(db: Connection, state: str, run: int | None = None) -> None:
        db.execute(
            text("""UPDATE analysis_jobs SET state=:state, lease_until=NULL,run_id=:run
            WHERE id=:key AND state='RUNNING' AND attempts=:attempt"""),
            {**lease, "state": state, "run": run},
        )

    started = time.monotonic()
    try:
        with engine.begin() as db:
            actor, tid, version, first = load(db)
            local = first["result"]
            denied = gate(trial, first["context"], local)
            use_model = denied is None
            if use_model and not reserve(db, lease["key"], trial):
                finish(db, "FAILED")
                audit(db, actor.id, "analysis.budget", f"ticket/{tid}", "FAILED")
                return True
        # Both db transactions are closed during provider calls.
        decision = denied if denied is not None else infer(trial, first["context"], local)
        with engine.begin() as db:
            current, _, _, fresh = load(db)
            if first != fresh or current != actor:
                raise HTTPException(409, "Evidence changed")
            provider = default_provider()
            metadata: Record = (
                {"model": trial.model, "name": "adk"}
                if decision.get("provider_stage_attempts")
                else {}
            )
            result = persist(db, actor, tid, version, provider, decision, started, **metadata)
            finish(
                db, "FAILED" if decision["outcome"] == "manual" else "COMPLETED", result["run_id"]
            )
    except HTTPException as error:
        with engine.begin() as db:
            finish(db, "FAILED" if error.status_code == 429 else "CANCELLED")
    return True


def process_analysis(trial: "Trial | None" = None) -> bool:
    with engine.begin() as db:
        db.execute(
            text("""
            UPDATE analysis_jobs SET state='FAILED',lease_until=NULL
            WHERE state='RUNNING' AND lease_until<now() AND attempts>=3
        """)
        )
        row = (
            db.execute(
                text("""
            UPDATE analysis_jobs SET state='RUNNING',attempts=attempts+1,lease_until=clock_timestamp()+interval '30 seconds'
            WHERE id=(SELECT id FROM analysis_jobs WHERE state='QUEUED'
                OR (state='RUNNING' AND attempts<3 AND lease_until<clock_timestamp())
                ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED) RETURNING id,attempts
        """)
            )
            .mappings()
            .first()
        )
        if not row:
            return False
        lease = dict(key=row["id"], attempt=row["attempts"])
    if trial is not None:
        return remote_job(lease, trial)
    with engine.begin() as db:
        job = (
            db.execute(
                text("""
            SELECT * FROM analysis_jobs WHERE id=:key AND attempts=:attempt AND state='RUNNING'
            AND lease_until>clock_timestamp() FOR UPDATE
        """),
                lease,
            )
            .mappings()
            .first()
        )
        if not job:
            return True
        run = None
        try:
            user = reviewer(db, job["requester"])
            if user["auth_version"] != job["auth_version"]:
                raise HTTPException(409, "Access changed")
            result = analyze(
                job["ticket_id"],
                Analyze(version=job["ticket_version"]),
                Account.model_validate(user),
                db,
                default_provider(),
            )
            run = result["run_id"]
            status = "FAILED" if result["outcome"] == "manual" else "COMPLETED"
        except HTTPException as error:
            status = "FAILED" if error.status_code == 429 else "CANCELLED"
        db.execute(
            text("""
            UPDATE analysis_jobs SET state=:status,lease_until=NULL,run_id=:run WHERE id=:key AND attempts=:attempt
        """),
            {**lease, "status": status, "run": run},
        )
        audit(db, job["requester"], "analysis.finish", f"job/{job['id']}", status)
        return True


def main() -> None:
    import sys

    trial = None
    if sys.argv[1:] == ["--gemini-trial"]:
        from support.trial_ai import load_config

        trial = load_config()
    elif sys.argv[1:]:
        raise SystemExit("Invalid mode")
    while True:
        try:
            delivery = step()
            if not process_analysis(trial) and not delivery:
                time.sleep(1)
        except SQLAlchemyError:
            logging.warning("Database operation interrupted. Check demo queue and leases.")
            time.sleep(5)


if __name__ == "__main__":
    main()
