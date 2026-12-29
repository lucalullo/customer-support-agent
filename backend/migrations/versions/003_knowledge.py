"""Versioned reference materials and traceable triage results."""

from alembic import op

revision = "003_knowledge"
down_revision = "002_tickets"


def upgrade() -> None:
    op.execute("""
        CREATE TABLE documents (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            scope text NOT NULL CHECK (scope IN ('team','supervisor')),
            current_revision int NOT NULL DEFAULT 1,
            state text NOT NULL CHECK (state IN ('draft','active','archived'))
        );
        CREATE TABLE document_versions (
            document_id bigint NOT NULL REFERENCES documents(id),
            revision int NOT NULL,
            author_id bigint NOT NULL REFERENCES users(id),
            title text NOT NULL,
            language text NOT NULL CHECK (language IN ('en','it')),
            category text NOT NULL,
            valid_until timestamptz,
            created_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY(document_id,revision)
        );
        CREATE TABLE document_chunks (
            document_id bigint NOT NULL,
            revision int NOT NULL,
            position int NOT NULL,
            body text NOT NULL,
            search tsvector NOT NULL,
            PRIMARY KEY(document_id,revision,position),
            FOREIGN KEY (document_id,revision) REFERENCES document_versions(document_id,revision)
        );
        CREATE INDEX chunks_fts ON document_chunks USING gin(search);
        CREATE TABLE ai_runs (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            ticket_id bigint NOT NULL REFERENCES tickets(id),
            ticket_version bigint NOT NULL,
            actor_id bigint NOT NULL REFERENCES users(id),
            provider text NOT NULL,
            model text NOT NULL,
            prompt_version text NOT NULL,
            policy_version int NOT NULL,
            result jsonb NOT NULL,
            elapsed_ms int NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now()
        );
        CREATE INDEX ticket_runs ON ai_runs(ticket_id,id);
        GRANT SELECT, INSERT, UPDATE ON documents TO support_app;
        GRANT SELECT, INSERT ON document_versions, document_chunks, ai_runs TO support_app;
    """)


def downgrade() -> None:
    op.execute("DROP TABLE ai_runs, document_chunks, document_versions, documents")
