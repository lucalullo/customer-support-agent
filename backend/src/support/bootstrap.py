"""Issue a short-lived first-admin token only from the local console."""

import hashlib
import secrets

from sqlalchemy import Connection, text

from support.db import engine


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def lock_setup(conn: Connection) -> None:
    conn.execute(text("SELECT pg_advisory_xact_lock(318412)"))


def issue() -> str:
    with engine.begin() as conn:
        lock_setup(conn)
        if conn.scalar(text("SELECT EXISTS (SELECT FROM users)")):
            raise SystemExit("Setup already completed.")
        token = secrets.token_urlsafe(32)
        conn.execute(
            text("""
            INSERT INTO enrollment(digest, expires_at) VALUES (:digest, now() + interval '10 minutes')
            ON CONFLICT (singleton) DO UPDATE SET digest = excluded.digest, expires_at = excluded.expires_at
        """),
            {"digest": digest(token)},
        )
        return token


if __name__ == "__main__":
    print(issue())
