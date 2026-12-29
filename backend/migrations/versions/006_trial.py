"""Trial-only message identities, provider receipts and durable model reservations."""

from alembic import op

revision = "006_trial"
down_revision = "005_operational"


def upgrade() -> None:
    op.execute("""
        CREATE TABLE trial_mail (
            message_id bigint PRIMARY KEY REFERENCES messages(id) ON DELETE CASCADE,
            mailbox text NOT NULL,
            sender text NOT NULL,
            provider_id text NOT NULL,
            thread_id text NOT NULL,
            external_id text NOT NULL,
            subject text NOT NULL,
            UNIQUE(mailbox,provider_id), UNIQUE(mailbox,external_id)
        );
        ALTER TABLE drafts DROP CONSTRAINT drafts_channel_check;
        ALTER TABLE drafts ADD CONSTRAINT drafts_channel_check CHECK(channel IN ('demo','gmail_test'));
        CREATE TABLE trial_dispatch (
            delivery_id bigint PRIMARY KEY REFERENCES outbox(id) ON DELETE CASCADE,
            reference text UNIQUE NOT NULL,
            provider_id text UNIQUE,
            recorded_at timestamptz NOT NULL DEFAULT clock_timestamp()
        );
        CREATE TABLE inference_budget (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            job_id bigint UNIQUE REFERENCES analysis_jobs(id) ON DELETE SET NULL,
            model text NOT NULL,
            reserved_at timestamptz NOT NULL DEFAULT clock_timestamp()
        );
        CREATE INDEX inference_time ON inference_budget(reserved_at);
        GRANT SELECT, INSERT ON trial_mail, trial_dispatch, inference_budget TO support_app;
        GRANT USAGE ON SEQUENCE inference_budget_id_seq TO support_app;
        GRANT UPDATE(provider_id) ON trial_dispatch TO support_app;
    """)


def downgrade() -> None:
    op.execute("""
        DROP TABLE inference_budget,trial_dispatch,trial_mail;
        ALTER TABLE drafts DROP CONSTRAINT drafts_channel_check;
        ALTER TABLE drafts ADD CONSTRAINT drafts_channel_check CHECK(channel='demo');
    """)
