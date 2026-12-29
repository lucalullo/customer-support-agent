from collections.abc import Iterator
from pathlib import Path
from secrets import token_urlsafe

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import URL, create_engine, text

from support.bootstrap import issue
from support.main import app
from support.migrate import migrate

owner = create_engine(
    URL.create(
        "postgresql+psycopg",
        "postgres",
        Path("/run/private/admin").read_text().strip(),
        "db",
        database="support",
    )
)


@pytest.fixture(scope="session", autouse=True)
def schema() -> None:
    with owner.begin() as conn:
        if conn.scalar(text("SELECT to_regclass('public.users')")):
            pytest.exit("Use a fresh, disposable Compose project")
    migrate()
    migrate("base")
    migrate()
    migrate()


@pytest.fixture(autouse=True)
def reset() -> None:
    with owner.begin() as conn:
        conn.execute(
            text(
                "TRUNCATE users, enrollment, attempts, tickets, documents, retired_messages CASCADE"
            )
        )


def browser() -> TestClient:
    return TestClient(app, base_url="https://localhost", headers={"X-Support-Request": "1"})


@pytest.fixture
def client() -> Iterator[TestClient]:
    with browser() as user:
        yield user


@pytest.fixture
def credentials() -> dict[str, str]:
    return {"username": "manager", "password": token_urlsafe()}


@pytest.fixture
def admin(client: TestClient, credentials: dict[str, str]) -> TestClient:
    assert (
        client.post("/api/v1/auth/setup", json={**credentials, "token": issue()}).status_code == 201
    )
    assert client.post("/api/v1/auth/login", json=credentials).status_code == 200
    return client
