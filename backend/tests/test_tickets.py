from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from secrets import token_urlsafe

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from tests.conftest import browser, owner

path = "/api/v1/tickets"
sample = {
    "subject": "Returns",
    "customer": "guest@demo.invalid",
    "language": "en",
    "body": "Can I return this jacket?",
}


def staff(admin: TestClient, name: str, role: str) -> TestClient:
    data = {"username": name, "password": token_urlsafe()}
    assert admin.post("/api/v1/users", json={**data, "role": role}).status_code == 201
    c = browser()
    assert c.post("/api/v1/auth/login", json=data).status_code == 200
    return c


@pytest.fixture
def supervisor(admin: TestClient) -> TestClient:
    return staff(admin, "lead", "supervisor")


def check_case(actor: TestClient, url: str, version: int) -> None:
    data = {"version": version, "run_id": 0, "previous": 0, "screening": "checked"}
    response = actor.post(url + "/triage", json=data)
    assert response.status_code == 200
    assert response.json()["triage_state"] == "checked"
    assert response.json()["version"] == version + 1


def test_isolation(admin: TestClient, supervisor: TestClient) -> None:
    alice = staff(admin, "alice", "operator")
    bob = staff(admin, "bob", "operator")
    item = alice.post(path, json=sample).json()
    url = f"{path}/{item['id']}"
    assert admin.get(url).status_code == 403
    assert bob.get(url).status_code == 404
    assert bob.post(url + "/notes", json={"version": 1, "body": "hidden"}).status_code == 404
    assert bob.get(path, params={"q": "jacket"}).json()["total"] == 0
    assert alice.patch(url, json={"version": 1, "assignee": None}).status_code == 403
    assert (
        supervisor.patch(
            url, json={"version": 1, "assignee": bob.get("/api/v1/auth/me").json()["id"]}
        ).status_code
        == 200
    )
    assert alice.get(url).status_code == 404
    assert bob.get(url).status_code == 200


def test_lifecycle(supervisor: TestClient) -> None:
    item = supervisor.post(path, json=sample).json()
    url = f"{path}/{item['id']}"
    assert supervisor.patch(url, json={"version": 1, "status": "CLOSED"}).status_code == 409
    assert (
        supervisor.post(url + "/notes", json={"version": 1, "body": "internal only"}).status_code
        == 201
    )
    assert supervisor.patch(url, json={"version": 2, "status": "OPEN"}).status_code == 200
    check_case(supervisor, url, 3)
    for v, state in enumerate(
        ["WAITING_INTERNAL", "OPEN", "WAITING_CUSTOMER", "RESOLVED", "CLOSED"], 4
    ):
        result = supervisor.patch(url, json={"version": v, "status": state})
        assert result.status_code == 200
    detail = supervisor.get(url).json()
    assert detail["notes"][0]["body"] == "internal only"
    assert [entry["body"] for entry in detail["conversation"]] == [sample["body"]]
    assert [event["version"] for event in detail["history"]] == list(range(1, 10))
    assert detail["history"][3]["action"] == "triage.checked"
    assert supervisor.get(path).json()["backlog"] == 0
    assert supervisor.post(url + "/notes", json={"version": 9, "body": "late"}).status_code == 409


def test_racing_notes(supervisor: TestClient) -> None:
    uid = supervisor.post(path, json=sample).json()["id"]

    def write(i: int) -> int:
        return supervisor.post(
            f"{path}/{uid}/notes", json={"version": 1, "body": str(i)}
        ).status_code

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(write, [1, 2])) == [201, 409]
    assert len(supervisor.get(f"{path}/{uid}").json()["notes"]) == 1


def mail(
    supervisor: TestClient,
    key: str = "one",
    ref: str = "",
    sender: str = "guest",
    verified: bool = True,
):
    parent = f"In-Reply-To: <{ref}@demo.invalid>\r\n" if ref else ""
    raw = (
        f"From: {sender}@demo.invalid\r\nTo: help@demo.invalid\r\nMessage-ID: <{key}@demo.invalid>\r\n"
        f"{parent}Subject: Ordine\r\nContent-Type: text/plain; charset=utf-8\r\n\r\nDov’è il pacco?"
    ).encode()
    return supervisor.post(
        path + "/import/email",
        params={"language": "it", "verified": verified},
        content=raw,
        headers={"Content-Type": "message/rfc822"},
    )


def test_mail_race(supervisor: TestClient) -> None:
    with ThreadPoolExecutor(2) as pool:
        replies = list(pool.map(lambda _: mail(supervisor), range(2)))
    assert sorted(result.status_code for result in replies) == [200, 201]
    assert len({r.json()["id"] for r in replies}) == 1
    assert mail(supervisor, sender="other").status_code == 409
    with owner.begin() as conn:
        assert conn.scalar(text("SELECT count(*) FROM messages")) == 1
        assert conn.scalar(text("SELECT count(*) FROM ticket_history")) == 1


def test_local_file(supervisor: TestClient) -> None:
    raw = Path(__file__).with_name("data").joinpath("returns.eml").read_bytes()

    def ingest(data: bytes) -> int:
        return supervisor.post(
            path + "/import/email?language=it",
            content=data,
            headers={"Content-Type": "message/rfc822"},
        ).status_code

    assert ingest(raw) == 201
    assert ingest(raw) == 200
    assert ingest(raw.replace(b"Subject: Reso", b"Subject: Cambio")) == 409
    assert ingest(raw.replace(b"From:", b"Missing:")) == 422
    assert ingest(raw.replace(b"text/plain", b"text/html")) == 422
    assert ingest(bytes(131073)) == 413
    assert supervisor.get(path).json()["total"] == 1


def test_threading(supervisor: TestClient) -> None:
    uid = mail(supervisor).json()["id"]
    url = f"{path}/{uid}"
    assert mail(supervisor, "two", "one", "other").json()["id"] != uid
    assert mail(supervisor, "three", "one", verified=False).json()["id"] != uid
    assert supervisor.patch(url, json={"version": 1, "status": "OPEN"}).status_code == 200
    check_case(supervisor, url, 2)
    assert supervisor.patch(url, json={"version": 3, "status": "RESOLVED"}).status_code == 200
    assert mail(supervisor, "four", "one").json()["id"] == uid
    assert supervisor.get(url).json()["status"] == "OPEN"
    assert supervisor.get(url).json()["triage_state"] == "pending"
    assert supervisor.patch(url, json={"version": 5, "status": "RESOLVED"}).status_code == 409
    check_case(supervisor, url, 5)
    for version, state in enumerate(["RESOLVED", "CLOSED"], 6):
        assert supervisor.patch(url, json={"version": version, "status": state}).status_code == 200
    follow = mail(supervisor, "five", "four").json()["id"]
    assert follow != uid and supervisor.get(f"{path}/{follow}").json()["follow_up_of"] == uid
    assert len(supervisor.get(url).json()["conversation"]) == 2


def test_search(supervisor: TestClient) -> None:
    for label in ["first", "second", "third"]:
        assert (
            supervisor.post(
                path, json={**sample, "subject": label, "priority": "urgent"}
            ).status_code
            == 201
        )
    result = supervisor.get(
        path, params={"priority": "urgent", "size": 1, "page": 2, "sort": "oldest", "q": "JACKET"}
    ).json()
    assert result["total"] == 3 and result["items"][0]["subject"] == "second"
    assert supervisor.get(path, params={"category": "privacy"}).json()["total"] == 0
    assert supervisor.get(path, params={"q": "%"}).json()["total"] == 0


def test_reject_invalid_mail(supervisor: TestClient) -> None:
    response = supervisor.post(
        path + "/import/email?language=en",
        content=b"invalid",
        headers={"Content-Type": "message/rfc822"},
    )
    assert response.status_code == 422
    assert supervisor.get(path).json()["total"] == 0
