"""Record human screening separately from approval of an individual reply."""

from alembic import op

revision = "007_triage"
down_revision = "006_trial"


def upgrade() -> None:
    op.execute("""
        ALTER TABLE tickets ADD COLUMN triage_state text NOT NULL DEFAULT 'pending'
            CHECK (triage_state IN ('pending','checked','referred','supervised'));
        -- Preserve known restrictions without inventing retrospective human decisions.
        UPDATE tickets t SET triage_state='referred'
        WHERE t.category='privacy' OR t.risk IN ('high','medium')
           OR EXISTS (SELECT 1 FROM ai_runs a WHERE a.ticket_id=t.id AND
                (a.result->>'outcome'='escalate' OR a.result->'triage'->>'risk'='high'))
           OR EXISTS (SELECT 1 FROM drafts d WHERE d.ticket_id=t.id AND d.reason='human_referral')
           OR EXISTS (SELECT 1 FROM audit_events e JOIN ai_runs a
                ON e.resource='ticket/' || a.ticket_id || '/run/' || a.id
                WHERE a.ticket_id=t.id AND e.action='screen.refer');
        CREATE INDEX triage_referrals ON tickets(priority,updated_at)
            WHERE triage_state='referred' AND status NOT IN ('CLOSED','RESOLVED');
    """)


def downgrade() -> None:
    op.execute("DROP INDEX triage_referrals; ALTER TABLE tickets DROP COLUMN triage_state")
