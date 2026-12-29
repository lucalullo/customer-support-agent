from concurrent.futures import ThreadPoolExecutor
from secrets import token_urlsafe

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError

from support.bootstrap import issue
from support.db import engine
from tests.conftest import browser, owner

auth = "/api/v1/auth/"
users = "/api/v1/users"


def test_readiness(client: TestClient) -> None:
    assert client.get("/ready").status_code == 204
    assert client.get(auth + "me").status_code == 401
    assert client.get(users).status_code == 401


def test_setup_race(credentials: dict[str, str]) -> None:
    data = {**credentials, "token": issue()}

    def attempt(_: int) -> int:
        with browser() as c:
            return c.post(auth + "setup", json=data).status_code

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(attempt, range(2))) == [201, 403]
    with pytest.raises(SystemExit):
        issue()


def test_expiry(client: TestClient, credentials: dict[str, str]) -> None:
    first = issue()
    second = issue()
    assert client.post(auth + "setup", json={**credentials, "token": first}).status_code == 403
    with owner.begin() as conn:
        conn.execute(text("UPDATE enrollment SET expires_at=now()"))
    assert client.post(auth + "setup", json={**credentials, "token": second}).status_code == 403


def test_session(admin: TestClient, credentials: dict[str, str]) -> None:
    assert admin.get(auth + "me").json()["role"] == "admin"
    with owner.begin() as conn:
        stored = conn.scalar(text("SELECT password_hash FROM users"))
        assert stored.startswith("$argon2id$") and credentials["password"] not in stored
        assert conn.scalar(text("SELECT digest FROM sessions")) != admin.cookies["support_session"]
    old = admin.cookies["support_session"]
    assert admin.post(auth + "logout").status_code == 204
    admin.cookies.set("support_session", old)
    assert admin.get(auth + "me").status_code == 401
    admin.cookies.clear()
    response = admin.post(auth + "login", json=credentials)
    header = response.headers["set-cookie"].lower()
    assert all(value in header for value in ("secure", "httponly", "samesite=strict"))
    with owner.begin() as conn:
        conn.execute(text("UPDATE sessions SET expires_at=now()"))
    assert admin.get(auth + "me").status_code == 401


@pytest.mark.parametrize("role", ["operator", "supervisor"])
def test_permissions_and_revocation(admin: TestClient, role: str) -> None:
    data = {"username": "staff", "password": token_urlsafe()}
    result = admin.post(users, json={**data, "role": role})
    assert result.status_code == 201 and "password" not in result.text
    uid = result.json()["id"]
    assert len(admin.get(users).json()) == 2
    with browser() as staff:
        assert staff.post(auth + "login", json=data).json()["role"] == role
        assert staff.get(users).status_code == 403
        assert staff.post(users, json={**data, "role": "admin"}).status_code == 403
        assert staff.post(f"{users}/{uid}/revoke").status_code == 403
        assert admin.post(f"{users}/{uid}/revoke").status_code == 204
        assert staff.get(auth + "me").status_code == 401
        assert staff.post(auth + "login", json=data).status_code == 200
        assert (
            admin.put(f"{users}/{uid}/access", json={"role": role, "active": False}).status_code
            == 200
        )
        assert staff.get(auth + "me").status_code == 401
        assert staff.post(auth + "login", json=data).status_code == 401


def test_csrf_and_validation(client: TestClient, credentials: dict[str, str]) -> None:
    assert (
        client.post(
            auth + "login", json=credentials, headers={"Origin": "http://example.invalid"}
        ).status_code
        == 403
    )
    client.headers.clear()
    assert client.post(auth + "login", json=credentials).status_code == 403
    client.headers["X-Support-Request"] = "1"
    result = client.post(auth + "login", json={**credentials, "unexpected": 1})
    assert result.status_code == 422 and credentials["password"] not in result.text


def test_throttle(client: TestClient, credentials: dict[str, str]) -> None:
    for _ in range(10):
        assert client.post(auth + "login", json=credentials).status_code == 401
    assert client.post(auth + "login", json=credentials).status_code == 429


@pytest.mark.parametrize(
    "sql", ["DELETE FROM audit_events", "CREATE TABLE invalid (id int)", "SELECT * FROM pg_authid"]
)
def test_db_grants(sql: str) -> None:
    with pytest.raises(ProgrammingError, match="permission denied"), engine.begin() as conn:
        conn.execute(text(sql))
