from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from support.db import engine
from support.worker import claim, deliver, process_analysis, step
from tests.conftest import owner
from tests.test_knowledge import publish
from tests.test_tickets import path, sample, staff


@pytest.fixture
def agent(admin: TestClient) -> TestClient:
    return staff(admin, "alice", "operator")


@pytest.fixture
def lead(admin: TestClient) -> TestClient:
    return staff(admin, "lead", "supervisor")


def setup_case(agent: TestClient, body: str = "Shipping?") -> tuple[str, dict]:
    case = agent.post(path, json={**sample, "body": body, "category": "shipping"}).json()
    url = f"{path}/{case['id']}"
    run = agent.post(url + "/analysis", json={"version": 1}).json()
    return url, run


def save(agent: TestClient, url: str, run: dict, body: str, previous: int = 0) -> dict:
    result = agent.post(
        url + "/drafts",
        json={
            "run_id": run["run_id"],
            "body": body,
            "version": 1,
            "screening": "checked",
            "previous": previous,
        },
    )
    assert result.status_code == 201, result.text
    return result.json()


def decide(actor: TestClient, address: str, decision: str = "approve") -> int:
    return actor.post(
        address + "/review", json={"decision": decision, "reason": "Evidence checked"}
    ).status_code


def proposed(admin: TestClient, agent: TestClient) -> tuple[str, str, dict, str]:
    source = publish(admin)
    url, run = setup_case(agent)
    draft = save(agent, url, run, run["draft"])
    address = f"{url}/drafts/{draft['id']}"
    return url, address, run, source


def test_a01_approval(
    admin: TestClient, agent: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("EMAIL_LIVE", "true")
    monkeypatch.setenv("SMTP_HOST", "unused.invalid")
    url, address, run, _ = proposed(admin, agent)
    assert agent.post(address + "/send").status_code == 409
    assert decide(admin, address) == 403
    assert decide(agent, address) == 200
    assert decide(agent, address) == 409
    assert not step()
    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(lambda _: agent.post(address + "/send").status_code, range(2))) == [
            202,
            409,
        ]
    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(lambda _: step(), range(2))) == [False, True]
    history = agent.get(url + "/drafts").json()["versions"][0]
    assert (
        history["state"] == "SENT"
        and history["content"] == run["draft"]
        and history["channel"] == "demo"
    )
    assert agent.get(url).json()["status"] == "NEW"
    with owner.begin() as conn:
        assert conn.scalar(text("SELECT count(*) FROM demo_receipts")) == 1


def test_sensitive(admin: TestClient, agent: TestClient, lead: TestClient) -> None:
    url, run = setup_case(agent, "Refund requested")
    assert run["outcome"] == "escalate"
    first = save(agent, url, run, "Your order was refunded.")
    endpoint = f"{url}/drafts/{first['id']}"
    assert decide(agent, endpoint) == 403
    assert decide(lead, endpoint) == 409
    assert decide(lead, endpoint, "reject") == 200
    safe = lead.get(url + "/drafts").json()["alternatives"][0]
    second = save(agent, url, run, safe, 1)
    endpoint = f"{url}/drafts/{second['id']}"
    assert decide(agent, endpoint) == 403
    assert decide(lead, endpoint) == 200
    assert agent.post(endpoint + "/send").status_code == 403
    assert lead.post(endpoint + "/send").status_code == 202
    assert step()
    versions = lead.get(url + "/drafts").json()["versions"]
    assert [v["decision"] for v in versions] == ["approve", "reject"]


@pytest.mark.parametrize("event", ["message", "source", "role", "draft", "analysis"])
def test_worker_rechecks(admin: TestClient, agent: TestClient, event: str) -> None:
    url, address, run, source = proposed(admin, agent)
    uid = agent.get("/api/v1/auth/me").json()["id"]
    assert decide(agent, address) == 200
    assert agent.post(address + "/send").status_code == 202
    if event == "source":
        assert (
            admin.put(
                source + "/publication", json={"state": "archived", "revision": 1}
            ).status_code
            == 200
        )
    elif event == "role":
        assert admin.post(f"/api/v1/users/{uid}/revoke").status_code == 204
    elif event == "draft":
        save(agent, url, run, run["evidence"]["body"], 1)
    elif event == "analysis":
        assert agent.post(url + "/analysis", json={"version": 1}).status_code == 201
    else:
        assert (
            agent.post(url + "/notes", json={"version": 1, "body": "Updated context"}).status_code
            == 201
        )
    assert step()
    with owner.begin() as conn:
        assert conn.scalar(text("SELECT state FROM outbox")) == "CANCELLED"
        assert conn.scalar(text("SELECT count(*) FROM demo_receipts")) == 0


def test_unknown_after_crash(admin: TestClient, agent: TestClient) -> None:
    url, address, _, _ = proposed(admin, agent)
    assert decide(agent, address) == 200
    assert agent.post(address + "/send").status_code == 202
    with engine.begin() as db:
        key = claim(db)
        assert key
        db.execute(text("UPDATE outbox SET lease_until=now()-interval '1 second'"))
    assert not step()
    with engine.begin() as db:
        assert deliver(db, key) == "SKIPPED"
        assert db.scalar(text("SELECT state FROM outbox")) == "UNKNOWN"
    assert agent.post(address + "/send").status_code == 409
    supervisor = staff(admin, "lead", "supervisor")
    endpoint = f"{url}/deliveries/{key}/reconcile"
    assert agent.post(endpoint).status_code == 403
    assert supervisor.post(endpoint).json()["state"] == "FAILED"
    assert supervisor.post(endpoint).status_code == 409
    assert agent.post(address + "/send").status_code == 409
    assert not step()


def test_review_does_not_authorize(agent: TestClient) -> None:
    url, run = setup_case(agent, "Refund requested")
    assert run["review"]["recommendation"] == "escalate"
    assert "draft" not in run
    assert agent.get(url + "/drafts").json()["versions"] == []
    assert not step()


def test_block_edit(admin: TestClient, agent: TestClient, lead: TestClient) -> None:
    url, address, run, _ = proposed(admin, agent)
    assert decide(agent, address) == 200
    edit = save(agent, url, run, "We promise delivery tomorrow.", 1)
    assert edit["disposition"] == "blocked"
    assert agent.post(address + "/send").status_code == 409
    assert decide(lead, f"{url}/drafts/{edit['id']}") == 409
    assert (
        agent.post(
            url + "/drafts",
            json={
                "version": 1,
                "screening": "checked",
                "previous": 1,
                "run_id": run["run_id"],
                "body": "older edit",
            },
        ).status_code
        == 409
    )


def test_automation_budget(agent: TestClient) -> None:
    url, _ = setup_case(agent)
    before = agent.get(url).json()
    for _ in range(2):
        assert agent.post(url + "/analysis", json={"version": 1}).status_code == 201
    assert agent.post(url + "/analysis", json={"version": 1}).status_code == 429
    assert agent.get(url).json() == before


def test_job_lease(agent: TestClient) -> None:
    tid = agent.post(path, json=sample).json()["id"]
    api = f"{path}/{tid}/analysis-jobs"
    first = agent.post(api, json={"version": 1})
    assert first.status_code == 202
    assert first.json() == agent.post(api, json={"version": 1}).json()
    with owner.begin() as conn:
        conn.execute(
            text(
                "UPDATE analysis_jobs SET state='RUNNING',attempts=1,lease_until=now()-interval '2 seconds'"
            )
        )
    assert process_analysis() and not process_analysis()
    last = agent.get(api).json()[0]
    assert last["attempts"] == 2 and last["state"] == "COMPLETED"
    assert last["run_id"] == agent.get(f"{path}/{tid}/drafts").json()["run"]["id"]


def test_wrong_customer(admin: TestClient, agent: TestClient) -> None:
    url, address, _, _ = proposed(admin, agent)
    other = staff(admin, "bob", "operator")
    assert other.get(url + "/drafts").status_code == 404
    assert decide(other, address) == 404
    assert other.post(address + "/send").status_code == 404
    assert other.post(url + "/analysis-jobs", json={"version": 1}).status_code == 404
    assert other.get(url + "/analysis-jobs").status_code == 404


def test_policy_update(
    admin: TestClient, agent: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from support import review

    _, address, _, _ = proposed(admin, agent)
    assert decide(agent, address) == 200
    monkeypatch.setattr(review, "policy_revision", review.policy_revision + 1)
    assert agent.post(address + "/send").status_code == 409
    assert not step()


def test_suspended_actor(admin: TestClient, agent: TestClient) -> None:
    url, address, _, _ = proposed(admin, agent)
    uid = agent.get("/api/v1/auth/me").json()["id"]
    assert decide(agent, address) == 200
    assert agent.post(address + "/send").status_code == 202
    assert (
        admin.put(
            f"/api/v1/users/{uid}/access", json={"active": False, "role": "operator"}
        ).status_code
        == 200
    )
    assert agent.get(url).status_code == 401
    assert step()
    with owner.begin() as conn:
        assert conn.scalar(text("SELECT state FROM outbox")) == "CANCELLED"
