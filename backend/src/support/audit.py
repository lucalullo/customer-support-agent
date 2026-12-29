"""Metadata-only events shared by the runtime and maintenance commands."""

from sqlalchemy import Connection, text


def audit(
    conn: Connection, actor: int | None, action: str, resource: str, outcome: str = "ok"
) -> None:
    conn.execute(
        text("""
        INSERT INTO audit_events(actor_id, action, resource, outcome)
        VALUES (:actor, :action, :resource, :outcome)
    """),
        dict(actor=actor, action=action, resource=resource, outcome=outcome),
    )
