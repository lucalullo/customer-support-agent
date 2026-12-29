"""Support-limited audit reads and delivery recovery indexes."""

from alembic import op

revision = "005_operational"
down_revision = "004_review"


def upgrade() -> None:
    op.execute("""
        GRANT SELECT(id,occurred_at,actor_id,action,resource,outcome) ON audit_events TO support_app;
        CREATE INDEX audit_resource ON audit_events(resource,id DESC);
        CREATE INDEX runs_created ON ai_runs(created_at,ticket_id);
        CREATE INDEX expired_ticket ON tickets(updated_at) WHERE status='CLOSED';
        CREATE INDEX active_work ON analysis_jobs(state,lease_until) WHERE state IN ('QUEUED','RUNNING');
        CREATE TABLE retired_messages (
            digest text PRIMARY KEY,
            retired_at timestamptz NOT NULL DEFAULT now()
        );
        GRANT SELECT ON retired_messages TO support_app;
    """)


def downgrade() -> None:
    op.execute("""
        REVOKE SELECT(id,occurred_at,actor_id,action,resource,outcome) ON audit_events FROM support_app;
        DROP INDEX audit_resource,runs_created,expired_ticket,active_work;
        DROP TABLE retired_messages
    """)
