"""Synthetic ticket regressions. Real PostgreSQL, local provider and simulated outbox."""

import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from support import semantic
from support.worker import step
from tests import test_review as cases
from tests.conftest import owner
from tests.test_knowledge import publish
from tests.test_review import decide, save, setup_case
from tests.test_tickets import path, sample

agent = cases.agent
lead = cases.lead


def test_operator_screening_and_referral(
    admin: TestClient, agent: TestClient, lead: TestClient
) -> None:
    publish(admin)
    url, run = setup_case(agent)
    payload = {"run_id": run["run_id"], "version": 1, "previous": 0, "body": run["draft"]}
    assert agent.post(url + "/drafts", json=payload).status_code == 422
    assert agent.post(url + "/drafts", json={**payload, "screening": "approve"}).status_code == 422
    result = agent.post(url + "/drafts", json={**payload, "screening": "refer"})
    assert result.status_code == 201
    d = result.json()
    endpoint = f"{url}/drafts/{d['id']}"
    assert d["reason"] == "human_referral"
    assert decide(agent, endpoint) == 403
    assert agent.post(endpoint + "/send").status_code == 403
    assert lead.post(endpoint + "/send").status_code == 409
    assert decide(lead, endpoint) == 200
    assert agent.post(endpoint + "/send").status_code == 403
    assert lead.post(endpoint + "/send").status_code == 202
    assert step()
    history = lead.get(url + "/drafts").json()["versions"][0]
    assert history["decision"] == "approve" and history["state"] == "SENT"
    assert lead.post(endpoint + "/send").status_code == 409
    later = agent.post(url + "/analysis", json={"version": 1}).json()
    assert later["outcome"] == "escalate"
    assert later["control"]["next"] == "supervisor"
    assert (
        agent.post(
            url + "/drafts", json={**payload, "previous": 1, "screening": "checked"}
        ).status_code
        == 409
    )


def test_semantic_cannot_weaken_safety(agent: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CSA_E5_DIR", "/tmp/nonexistent")
    monkeypatch.setattr(
        semantic,
        "understand",
        lambda body: {"topic": "shipping", "hazard": "routine", "tie": False},
    )
    _, r = setup_case(agent, "Refund requested")
    assert r["outcome"] == "escalate"
    assert "draft" not in r and "evidence" not in r


def test_encoder_failure_requires_manual_review(
    agent: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CSA_E5_DIR", "/tmp/missing")
    monkeypatch.delenv("CSA_E5_PYTHON", raising=False)
    _, r = setup_case(agent)
    assert r["outcome"] == "escalate" and r["reason"] == "encoder_unavailable"
    assert r["control"]["recovery"] == "manual_only" and "draft" not in r


def test_isar_recovery_requires_new_evidence(agent: TestClient, admin: TestClient) -> None:
    url, first = setup_case(agent)
    assert first["outcome"] == "uncertain" and "draft" not in first
    assert first["control"]["recovery"] == "publish_then_retry"
    publish(admin)
    second = agent.post(url + "/analysis", json={"version": 1}).json()
    assert second["outcome"] == "proposed" and second["run_id"] != first["run_id"]
    assert second["evidence"]["body"] in second["draft"]
    assert (
        agent.post(
            url + "/drafts",
            json={
                "screening": "checked",
                "body": second["draft"],
                "previous": 0,
                "run_id": first["run_id"],
                "version": 1,
            },
        ).status_code
        == 409
    )
    draft = save(agent, url, second, second["draft"])
    assert agent.post(f"{url}/drafts/{draft['id']}/send").status_code == 409


def test_semantic_separation(agent: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CSA_E5_DIR", "/tmp/placeholder")
    monkeypatch.setattr(
        semantic, "understand", lambda body: {"topic": "shipping", "hazard": "danger", "tie": False}
    )
    _, r = setup_case(agent)
    assert r["triage"]["risk"] == "high"
    assert r["triage"]["priority"] == "urgent"
    assert r["triage"]["category"] == "shipping"
    assert r["outcome"] == "escalate"
    assert "draft" not in r


@pytest.mark.skipif(not os.getenv("CSA_TEST_E5"), reason="requires separately installed CPU pack")
def test_local_runtime(
    agent: TestClient, monkeypatch: pytest.MonkeyPatch, admin: TestClient
) -> None:
    monkeypatch.setenv("CSA_E5_PYTHON", os.environ["CSA_TEST_E5"])
    monkeypatch.setenv("CSA_E5_DIR", os.environ["CSA_TEST_PATH"])
    try:
        publish(admin)
        url, r = setup_case(agent, "Which shipping methods do you offer?")
        assert r["semantic"]["topic"] == "shipping", r.get("reason")
        assert r["control"]["version"] == 1
        assert r["outcome"] in {"proposed", "uncertain", "escalate"}
        assert "semantic" in agent.get(url + "/drafts").json()["run"]["result"]
        assert semantic.understand("Quali metodi di pagamento accettate?")["topic"] == "billing"
        with pytest.raises(ValueError):
            semantic.understand(" ")
    finally:
        semantic.stop()


@pytest.mark.parametrize("level", ["high", "urgent"])
def test_fast_queue_still_allows_a_supported_reply(
    admin: TestClient, agent: TestClient, level: str
) -> None:
    publish(admin)
    case = agent.post(
        path,
        json={
            **sample,
            "subject": "Shipping options",
            "body": "Shipping?",
            "category": "shipping",
            "priority": level,
        },
    )
    assert case.status_code == 201
    url = f"{path}/{case.json()['id']}"
    r = agent.post(url + "/analysis", json={"version": 1}).json()
    assert r["outcome"] == "proposed" and r["triage"]["risk"] == "low"
    assert agent.get(url).json()["priority"] == level
    assert r["triage"]["priority"] == level
    draft = save(agent, url, r, r["draft"])
    assert draft["disposition"] == "ordinary"
    end = f"{url}/drafts/{draft['id']}"
    assert agent.post(end + "/send").status_code == 409
    assert decide(agent, end) == 200
    assert agent.post(end + "/send").status_code == 202
    assert step()


@pytest.mark.parametrize(
    ("language", "message", "risk", "priority", "referral"),
    [
        ("en", "Urgent! Shipping options?", "low", "urgent", False),
        ("it", "Urgente, quali sono i costi della spedizione?", "low", "urgent", False),
        ("en", "No rush. Please delete my account.", "high", "normal", True),
        ("it", "Senza fretta, eliminate il mio account.", "high", "normal", True),
        ("en", "There is smoke from the socket. No rush.", "high", "urgent", True),
        ("it", "Esce fumo dalla presa. Senza fretta.", "high", "urgent", True),
        ("en", "Not urgent. What shipping options do you have?", "low", "normal", False),
        ("it", "Non è urgente. Quanto costa la spedizione?", "low", "normal", False),
    ],
)
def test_time_is_independent_of_exposure(
    agent: TestClient, language: str, message: str, risk: str, priority: str, referral: bool
) -> None:
    ticket = agent.post(
        path,
        json={
            **sample,
            "subject": "Support",
            "body": message,
            "language": language,
            "category": "shipping",
        },
    ).json()
    url = f"{path}/{ticket['id']}"
    run = agent.post(url + "/analysis", json={"version": 1}).json()
    assert run["triage"]["risk"] == risk
    assert run["triage"]["priority"] == priority
    assert (run["outcome"] == "escalate") is referral
    if referral:
        assert "draft" not in run and "evidence" not in run


@pytest.mark.parametrize("event", ["referral", "evidence", "role"])
def test_human_triage_follows_the_exact_revision_until_dispatch(
    admin: TestClient, agent: TestClient, lead: TestClient, event: str
) -> None:
    source = publish(admin)
    url, run = setup_case(agent)
    payload = {
        "run_id": run["run_id"],
        "version": 1,
        "previous": 0,
        "body": run["draft"],
        "screening": "refer",
    }
    created = agent.post(url + "/drafts", json=payload)
    assert created.status_code == 201
    d = created.json()
    endpoint = f"{url}/drafts/{d['id']}"
    assert decide(agent, endpoint) == 403
    assert lead.post(endpoint + "/send").status_code == 409
    assert decide(lead, endpoint) == 200
    assert lead.post(endpoint + "/send").status_code == 202
    if event == "referral":
        revised = save(agent, url, run, run["evidence"]["body"], 1)
        assert revised["disposition"] == "escalated"
        assert decide(agent, f"{url}/drafts/{revised['id']}") == 403
    elif event == "role":
        uid = lead.get("/api/v1/auth/me").json()["id"]
        assert admin.post(f"/api/v1/users/{uid}/revoke").status_code == 204
    else:
        assert (
            admin.put(
                source + "/publication", json={"state": "archived", "revision": 1}
            ).status_code
            == 200
        )
    assert step()
    with owner.begin() as conn:
        assert conn.scalar(text("SELECT count(*) FROM demo_receipts")) == 0
        assert conn.scalar(text("SELECT state FROM outbox")) == "CANCELLED"
