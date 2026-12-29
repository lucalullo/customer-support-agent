"""Persistent inbox and immutable conversation entries."""

from alembic import op

revision = "002_tickets"
down_revision = "001_identity"


def upgrade() -> None:
    op.execute("""
        CREATE TABLE tickets (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            customer text NOT NULL,
            subject text NOT NULL,
            category text NOT NULL DEFAULT 'unknown',
            priority text NOT NULL DEFAULT 'normal' CHECK (priority IN ('low','normal','high','urgent')),
            risk text NOT NULL DEFAULT 'unknown' CHECK (risk IN ('low','medium','high','unknown')),
            language text NOT NULL CHECK (language IN ('it','en')),
            status text NOT NULL DEFAULT 'NEW' CHECK (status IN
                ('NEW','OPEN','WAITING_CUSTOMER','WAITING_INTERNAL','RESOLVED','CLOSED')),
            assignee bigint REFERENCES users(id),
            follow_up_of bigint REFERENCES tickets(id),
            version bigint NOT NULL DEFAULT 1,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now()
        );
        CREATE INDEX tickets_queue ON tickets(updated_at DESC,id DESC);
        ALTER TABLE tickets ADD CHECK (category IN
            ('shipping','delay','returns','damage','product','billing','technical','complaint','privacy','unknown'));
        CREATE INDEX tickets_assignment ON tickets(assignee,status);
        CREATE TABLE messages (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            ticket_id bigint NOT NULL REFERENCES tickets(id),
            kind text NOT NULL CHECK (kind IN ('customer','note')),
            body text NOT NULL,
            author_id bigint REFERENCES users(id),
            external_id text UNIQUE,
            fingerprint text,
            CHECK ((external_id IS NULL)=(fingerprint IS NULL)),
            parent_id text,
            received_at timestamptz NOT NULL DEFAULT now(),
            CHECK ((kind='note')=(author_id IS NOT NULL))
        );
        CREATE INDEX messages_thread ON messages(ticket_id,id);
        CREATE TABLE ticket_history (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            ticket_id bigint NOT NULL REFERENCES tickets(id),
            actor_id bigint NOT NULL REFERENCES users(id),
            version bigint NOT NULL,
            action text NOT NULL,
            status text NOT NULL,
            assignee bigint REFERENCES users(id),
            occurred_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE(ticket_id,version)
        );
        GRANT SELECT, INSERT, UPDATE ON tickets TO support_app;
        GRANT SELECT, INSERT ON messages, ticket_history TO support_app;
    """)


def downgrade() -> None:
    op.execute("DROP TABLE ticket_history, messages, tickets")
