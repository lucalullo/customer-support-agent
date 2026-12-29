from collections.abc import Iterator
from pathlib import Path

from sqlalchemy import URL, Connection, create_engine

from support.audit import audit as audit

engine = create_engine(
    URL.create(
        "postgresql+psycopg",
        "support_app",
        Path("/run/client/password").read_text().strip(),
        "db",
        database="support",
    ),
    pool_pre_ping=True,
    hide_parameters=True,
    echo=False,
    pool_timeout=5,
    connect_args={"connect_timeout": 4, "options": "-c statement_timeout=8000"},
)


def transaction() -> Iterator[Connection]:
    with engine.begin() as conn:
        yield conn
