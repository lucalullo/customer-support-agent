"""Immutable drafts, decisions and a local-only dispatch ledger."""

from alembic import op

revision = "004_review"
down_revision = "003_knowledge"


def upgrade() -> None:
    op.execute("""
        ALTER TABLE users ADD COLUMN auth_version bigint NOT NULL DEFAULT 1;
        CREATE TABLE analysis_jobs (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            ticket_id bigint NOT NULL REFERENCES tickets(id),
            ticket_version bigint NOT NULL,
            requester bigint NOT NULL REFERENCES users(id),
            auth_version bigint NOT NULL,
            state text NOT NULL DEFAULT 'QUEUED' CHECK (state IN ('QUEUED','RUNNING','COMPLETED','FAILED','CANCELLED')),
            attempts int NOT NULL DEFAULT 0,
            lease_until timestamptz,
            run_id bigint REFERENCES ai_runs(id),
            created_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE(ticket_id,ticket_version)
        );
        GRANT SELECT, INSERT, UPDATE ON analysis_jobs TO support_app;
        CREATE TABLE drafts (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            ticket_id bigint NOT NULL REFERENCES tickets(id),
            ticket_version bigint NOT NULL,
            run_id bigint NOT NULL REFERENCES ai_runs(id),
            author bigint NOT NULL REFERENCES users(id),
            revision int NOT NULL,
            recipient text NOT NULL,
            channel text NOT NULL DEFAULT 'demo' CHECK (channel='demo'),
            policy int NOT NULL,
            content text NOT NULL,
            disposition text NOT NULL CHECK (disposition IN ('ordinary','escalated','blocked')),
            reason text NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE(ticket_id,revision)
        );
        CREATE TABLE reviews (
            draft_id bigint PRIMARY KEY REFERENCES drafts(id),
            reviewer bigint NOT NULL REFERENCES users(id),
            reviewer_role text NOT NULL,
            auth_version bigint NOT NULL,
            decision text NOT NULL CHECK (decision IN ('approve','reject')),
            reason text NOT NULL,
            reviewed_at timestamptz NOT NULL DEFAULT now()
        );
        CREATE TABLE outbox (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            draft_id bigint NOT NULL UNIQUE REFERENCES reviews(draft_id),
            ticket_id bigint NOT NULL REFERENCES tickets(id),
            inbound_id bigint NOT NULL REFERENCES messages(id),
            requested_by bigint NOT NULL REFERENCES users(id),
            auth_version bigint NOT NULL,
            state text NOT NULL DEFAULT 'PENDING' CHECK
                (state IN ('PENDING','SENDING','SENT','FAILED','UNKNOWN','CANCELLED')),
            lease_until timestamptz,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now()
        );
        CREATE UNIQUE INDEX one_intent_per_message ON outbox(inbound_id) WHERE state NOT IN ('CANCELLED','FAILED');
        CREATE INDEX pending_delivery ON outbox(state,id);
        CREATE TABLE demo_receipts (
            delivery_id bigint PRIMARY KEY REFERENCES outbox(id),
            accepted_at timestamptz NOT NULL DEFAULT now()
        );
        GRANT SELECT, INSERT ON drafts, reviews, demo_receipts TO support_app;
        GRANT SELECT, INSERT, UPDATE ON outbox TO support_app;
    """)


def downgrade() -> None:
    op.execute(
        "DROP TABLE demo_receipts, outbox, reviews, drafts, analysis_jobs; ALTER TABLE users DROP COLUMN auth_version"
    )
