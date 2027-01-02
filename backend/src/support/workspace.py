"""Role-scoped operational views over observed activity."""

from typing import Annotated

from fastapi import APIRouter, Query
from sqlalchemy import text

from support.auth import DB, Actor
from support.review import policy_revision
from support.tickets import Record, require_staff

router = APIRouter()


@router.get("/operators")
def operators(actor: Actor, db: DB) -> list[Record]:
    require_staff(actor, supervisor=True)
    return [
        dict(row)
        for row in db.execute(
            text("""
        SELECT id,username FROM users WHERE active AND role='operator' ORDER BY username
    """)
        ).mappings()
    ]


# A referral belongs in the queue even without a draft. Count each ticket once.
pending_tickets = """
    SELECT t.id,t.subject,t.language,t.priority,t.status,t.assignee,t.triage_state,
           CASE WHEN t.triage_state='referred' THEN 'escalated' ELSE d.disposition END AS disposition,
           CASE WHEN t.triage_state='referred' THEN 'supervisor_required' ELSE d.reason END AS reason,
           d.revision,a.result->'triage'->>'risk' AS risk,coalesce(d.created_at,t.updated_at) AS created_at
    FROM tickets t
    LEFT JOIN ai_runs a ON a.id=(SELECT max(id) FROM ai_runs WHERE ticket_id=t.id)
        AND a.ticket_version=t.version AND a.policy_version=:policy
    LEFT JOIN drafts d ON d.id=(
        SELECT id FROM drafts WHERE ticket_id=t.id ORDER BY revision DESC LIMIT 1
    ) AND d.run_id=a.id AND d.ticket_version=t.version AND d.policy=:policy
    LEFT JOIN reviews r ON d.id=r.draft_id
    WHERE (:team OR t.assignee=:uid) AND t.status NOT IN ('CLOSED','RESOLVED')
      AND (t.triage_state='referred' OR (d.id IS NOT NULL AND r.decision IS NULL))
"""


@router.get("/review-queue")
def queue(actor: Actor, db: DB, page: Annotated[int, Query(ge=1, le=100000)] = 1) -> list[Record]:
    require_staff(actor)
    rows = db.execute(
        text(f"""
        WITH pending AS ({pending_tickets})
        SELECT * FROM pending
        ORDER BY CASE priority WHEN 'urgent' THEN 0 WHEN 'high' THEN 1 ELSE 2 END,
          created_at,id LIMIT 26 OFFSET :offset
    """),
        dict(
            team=actor.role == "supervisor",
            uid=actor.id,
            offset=(page - 1) * 25,
            policy=policy_revision,
        ),
    ).mappings()
    return [dict(row) for row in rows]


@router.get("/analytics")
def metrics(actor: Actor, db: DB, days: Annotated[int, Query(ge=1, le=90)] = 7) -> Record:
    require_staff(actor)
    row = (
        db.execute(
            text(f"""
        WITH pending AS ({pending_tickets}), visible AS (
            SELECT * FROM tickets WHERE :team OR assignee=:uid
        ), period AS (
            SELECT * FROM visible WHERE created_at>=current_date-(:days-1)
        ), series AS (
            SELECT day::date AS date,count(p.id) AS total FROM
            generate_series(current_date-(:days-1),current_date,interval '1 day') day
            LEFT JOIN period p ON p.created_at::date=day::date GROUP BY day
        ), decisions AS (
            SELECT r.* FROM reviews r JOIN drafts d ON d.id=r.draft_id JOIN visible v ON v.id=d.ticket_id
            WHERE r.reviewed_at>=current_date-(:days-1)
        ), runs AS (
            SELECT a.* FROM ai_runs a JOIN visible v ON v.id=a.ticket_id WHERE a.created_at>=current_date-(:days-1)
        )
        SELECT (SELECT count(*) FROM visible WHERE status NOT IN ('CLOSED','RESOLVED')) AS backlog,
               (SELECT count(*) FROM visible WHERE priority IN ('urgent','high') AND status NOT IN ('CLOSED','RESOLVED')) AS important,
               (SELECT count(*) FROM pending) AS pending,
               (SELECT count(*) FROM period) AS total,
               (SELECT count(*) FROM decisions) AS decisions,
               (SELECT count(*) FROM decisions WHERE decision='reject') AS rejected,
               (SELECT count(*) FROM runs) AS analyses,
               (SELECT count(*) FROM runs WHERE result->>'outcome'='escalate') AS escalations,
               (SELECT count(*) FROM runs WHERE result->>'outcome'='manual') AS failures,
               (SELECT percentile_disc(0.5) WITHIN GROUP (ORDER BY elapsed_ms) FROM runs) AS median_ms,
               (SELECT percentile_disc(0.95) WITHIN GROUP (ORDER BY elapsed_ms) FROM runs) AS p95_ms,
               (SELECT json_agg(series ORDER BY date) FROM series) AS series,
               (SELECT count(*) FROM outbox o JOIN visible v ON v.id=o.ticket_id WHERE state='SENT'
                 AND EXISTS(SELECT FROM demo_receipts r WHERE r.delivery_id=o.id)
                 AND o.updated_at>=current_date-(:days-1)) AS simulated
    """),
            dict(team=actor.role == "supervisor", uid=actor.id, days=days, policy=policy_revision),
        )
        .mappings()
        .one()
    )
    return dict(row)
