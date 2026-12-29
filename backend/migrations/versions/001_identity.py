"""Local accounts, session revocation and first-run enrollment."""

from alembic import op

revision = "001_identity"
down_revision = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE users (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            username text UNIQUE NOT NULL CHECK (username ~ '^[a-z0-9._-]{3,48}$'),
            password_hash text NOT NULL,
            role text NOT NULL CHECK (role IN ('operator', 'supervisor', 'admin')),
            active boolean NOT NULL DEFAULT true
        );
        CREATE TABLE sessions (
            digest text PRIMARY KEY,
            user_id bigint NOT NULL REFERENCES users(id),
            expires_at timestamptz NOT NULL
        );
        CREATE INDEX sessions_user ON sessions(user_id);
        CREATE TABLE enrollment (
            singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
            digest text NOT NULL,
            expires_at timestamptz NOT NULL
        );
        CREATE TABLE attempts (
            bucket text PRIMARY KEY,
            started timestamptz NOT NULL DEFAULT now(),
            hits integer NOT NULL DEFAULT 1
        );
        CREATE TABLE audit_events (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            occurred_at timestamptz NOT NULL DEFAULT now(),
            actor_id bigint REFERENCES users(id),
            action text NOT NULL,
            resource text NOT NULL,
            outcome text NOT NULL
        );
        GRANT SELECT, INSERT, UPDATE ON users TO support_app;
        GRANT SELECT, INSERT, DELETE ON sessions TO support_app;
        GRANT SELECT, INSERT, UPDATE, DELETE ON enrollment, attempts TO support_app;
        GRANT INSERT ON audit_events TO support_app;
    """)


def downgrade() -> None:
    op.execute("DROP TABLE audit_events, attempts, enrollment, sessions, users")
