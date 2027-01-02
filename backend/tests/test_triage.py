"""Human screening on real ticket paths, including cases with no draft or model run."""

from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient
from sqlalchemy import text

from support.worker import step
from tests import test_review as cases
from tests.conftest import owner
from tests.test_knowledge import publish
from tests.test_review import decide, proposed, save, setup_case
from tests.test_tickets import check_case, mail, path, sample, staff

agent = cases.agent
lead = cases.lead


def decision(
    version: int, screening: str, run_id: int = 0, previous: int = 0
) -> dict[str, int | str]:
    return {"version": version, "screening": screening, "run_id": run_id, "previous": previous}


def assert_queue(actor: TestClient, ids: list[int]) -> None:
    queue = actor.get("/api/v1/review-queue")
    assert queue.status_code == 200
    assert [row["id"] for row in queue.json()] == ids
    assert actor.get("/api/v1/analytics").json()["pending"] == len(ids)


def test_first_read_without_automation(agent: TestClient, lead: TestClient) -> None:
    item = agent.post(path, json=sample).json()
    url = f"{path}/{item['id']}"
    assert item["triage_state"] == "pending"
    assert agent.patch(url, json={"version": 1, "status": "OPEN"}).status_code == 200
    assert agent.patch(url, json={"version": 2, "triage_state": "checked"}).status_code == 422
    for status in ("WAITING_INTERNAL", "WAITING_CUSTOMER", "RESOLVED"):
        assert agent.patch(url, json={"version": 2, "status": status}).status_code == 409
    check_case(agent, url, 2)
    assert agent.post(url + "/triage", json=decision(3, "checked")).status_code == 409
    assert agent.patch(url, json={"version": 3, "status": "RESOLVED"}).status_code == 200
    assert agent.patch(url, json={"version": 4, "status": "CLOSED"}).status_code == 403
    assert lead.patch(url, json={"version": 4, "status": "CLOSED"}).status_code == 200
    assert lead.post(url + "/triage", json=decision(5, "refer")).status_code == 409
    data = lead.get(url + "/drafts").json()
    assert data["run"] is None and data["versions"] == []
    assert not step()


def test_referral_without_draft_is_visible_and_scoped(
    admin: TestClient, agent: TestClient, lead: TestClient
) -> None:
    other = staff(admin, "unassigned", "operator")
    tid = agent.post(path, json=sample).json()["id"]
    url = f"{path}/{tid}"
    route = url + "/triage"
    referral = decision(1, "refer")
    assert admin.post(route, json=referral).status_code == 403
    assert other.post(route, json=referral).status_code == 404
    assert agent.post(route, json=decision(1, "approve")).status_code == 422
    result = agent.post(route, json=referral)
    assert result.status_code == 200
    assert result.json()["triage_state"] == "referred" and result.json()["status"] == "OPEN"
    assert_queue(lead, [tid])
    assert_queue(other, [])
    assert agent.post(route, json=decision(2, "checked")).status_code == 403
    assert lead.patch(url, json={"version": 2, "status": "RESOLVED"}).status_code == 409
    takeover = lead.post(route, json=decision(2, "checked"))
    assert takeover.status_code == 200 and takeover.json()["triage_state"] == "supervised"
    assert_queue(lead, [])
    assert agent.patch(url, json={"version": 3, "status": "RESOLVED"}).status_code == 409
    assert lead.patch(url, json={"version": 3, "status": "RESOLVED"}).status_code == 200
    trail = lead.get(url).json()["history"]
    assert [record["action"] for record in trail[1:3]] == ["triage.referred", "triage.supervised"]
    assert trail[1]["actor_id"] != trail[2]["actor_id"]
    assert not step()


def test_risk_guard_also_applies_before_analysis(agent: TestClient, lead: TestClient) -> None:
    item = agent.post(path, json={**sample, "body": "Please delete my account."}).json()
    url = f"{path}/{item['id']}"
    result = agent.post(url + "/triage", json=decision(1, "checked"))
    assert result.status_code == 200 and result.json()["triage_state"] == "referred"
    assert lead.get(url + "/drafts").json()["run"] is None
    assert_queue(lead, [item["id"]])


def test_system_referral_is_not_a_human_check(agent: TestClient, lead: TestClient) -> None:
    url, run = setup_case(agent, "Refund requested")
    assert run["outcome"] == "escalate"
    item = lead.get(url).json()
    assert item["triage_state"] == "referred" and len(item["history"]) == 1
    assert_queue(lead, [item["id"]])
    assert lead.post(url + "/triage", json=decision(1, "checked")).status_code == 409
    payload = decision(1, "checked", run["run_id"])
    assert agent.post(url + "/triage", json=payload).status_code == 403
    assert lead.post(url + "/triage", json=payload).json()["triage_state"] == "supervised"
    assert_queue(lead, [])
    assert not step()


def test_exhausted_run_budget_still_allows_manual_triage(agent: TestClient) -> None:
    url, run = setup_case(agent)
    for _ in range(2):
        response = agent.post(url + "/analysis", json={"version": 1})
        assert response.status_code == 201
        run = response.json()
    assert agent.post(url + "/analysis", json={"version": 1}).status_code == 429
    result = agent.post(url + "/triage", json=decision(1, "checked", run["run_id"]))
    assert result.status_code == 200 and result.json()["triage_state"] == "checked"
    assert agent.get(url + "/drafts").json()["versions"] == []
    assert agent.patch(url, json={"version": 2, "status": "RESOLVED"}).status_code == 200


def test_revoked_session_cannot_take_over(
    admin: TestClient, agent: TestClient, lead: TestClient
) -> None:
    url, run = setup_case(agent, "Refund requested")
    uid = lead.get("/api/v1/auth/me").json()["id"]
    assert admin.post(f"/api/v1/users/{uid}/revoke").status_code == 204
    data = decision(1, "checked", run["run_id"])
    assert lead.post(url + "/triage", json=data).status_code == 401
    assert agent.get(url).json()["triage_state"] == "referred"


def test_referred_thread_needs_fresh_supervision_after_inbound(lead: TestClient) -> None:
    tid = mail(lead).json()["id"]
    url = f"{path}/{tid}"
    assert lead.post(url + "/triage", json=decision(1, "refer")).status_code == 200
    assert lead.post(url + "/triage", json=decision(2, "checked")).status_code == 200
    assert lead.patch(url, json={"version": 3, "status": "RESOLVED"}).status_code == 200
    assert mail(lead, "two", "one").json()["id"] == tid
    item = lead.get(url).json()
    assert item["triage_state"] == "referred" and item["status"] == "OPEN"
    assert_queue(lead, [tid])
    assert lead.patch(url, json={"version": 5, "status": "RESOLVED"}).status_code == 409
    assert lead.post(url + "/triage", json=decision(5, "checked")).status_code == 200
    assert lead.patch(url, json={"version": 6, "status": "RESOLVED"}).status_code == 200


def test_blocked_text_cannot_erase_referral(
    admin: TestClient, agent: TestClient, lead: TestClient
) -> None:
    publish(admin)
    url, run = setup_case(agent)
    payload = decision(1, "refer", run["run_id"])
    response = agent.post(
        url + "/drafts", json={**payload, "body": "We promise delivery tomorrow."}
    )
    assert response.status_code == 201 and response.json()["disposition"] == "blocked"
    assert decide(lead, f"{url}/drafts/{response.json()['id']}") == 409
    item = lead.get(url).json()
    assert item["triage_state"] == "referred"
    assert_queue(lead, [item["id"]])
    revision = save(agent, url, run, run["draft"], 1)
    assert revision["disposition"] == "escalated"
    assert decide(agent, f"{url}/drafts/{revision['id']}") == 403
    assert_queue(lead, [item["id"]])
    retry = agent.post(url + "/analysis", json={"version": 1}).json()
    assert retry["outcome"] == "escalate" and "draft" not in retry
    assert_queue(lead, [item["id"]])


def test_new_triage_revokes_queued_approval(admin: TestClient, agent: TestClient) -> None:
    url, address, run, _ = proposed(admin, agent)
    assert decide(agent, address) == 200
    assert agent.post(address + "/send").status_code == 202
    stale = decision(1, "refer", run["run_id"])
    assert agent.post(url + "/triage", json=stale).status_code == 409
    current = decision(1, "refer", run["run_id"], 1)
    assert agent.post(url + "/triage", json=current).status_code == 200
    assert agent.post(url + "/triage", json=current).status_code == 409
    assert step()
    with owner.begin() as conn:
        assert conn.scalar(text("SELECT state FROM outbox")) == "CANCELLED"
        assert conn.scalar(text("SELECT count(*) FROM demo_receipts")) == 0


def test_racing_decisions_are_serialized(agent: TestClient, lead: TestClient) -> None:
    tid = agent.post(path, json=sample).json()["id"]
    url = f"{path}/{tid}"
    with ThreadPoolExecutor(2) as pool:
        checked = pool.submit(lead.post, url + "/triage", json=decision(1, "checked"))
        referred = pool.submit(agent.post, url + "/triage", json=decision(1, "refer"))
        assert sorted([checked.result().status_code, referred.result().status_code]) == [200, 409]
    item = lead.get(url).json()
    assert item["version"] == 2 and len(item["history"]) == 2
    assert item["history"][-1]["action"] == "triage." + item["triage_state"]


def test_privacy_change_requires_supervisor(agent: TestClient, lead: TestClient) -> None:
    tid = agent.post(path, json=sample).json()["id"]
    url = f"{path}/{tid}"
    check_case(agent, url, 1)
    change = {"version": 2, "category": "privacy"}
    assert agent.patch(url, json={**change, "status": "RESOLVED"}).status_code == 409
    assert agent.patch(url, json=change).json()["triage_state"] == "referred"
    revert = agent.patch(url, json={"version": 3, "category": "returns"})
    assert revert.json()["triage_state"] == "referred"
    assert agent.patch(url, json={"version": 4, "status": "RESOLVED"}).status_code == 409
    assert_queue(lead, [tid])
    assert lead.post(url + "/triage", json=decision(4, "checked")).status_code == 200
    assert lead.patch(url, json={"version": 5, "status": "RESOLVED"}).status_code == 200
    assert_queue(lead, [])


def test_referral_reopens_resolved_case(agent: TestClient, lead: TestClient) -> None:
    tid = agent.post(path, json=sample).json()["id"]
    url = f"{path}/{tid}"
    check_case(agent, url, 1)
    assert agent.patch(url, json={"version": 2, "status": "RESOLVED"}).status_code == 200
    result = agent.post(url + "/triage", json=decision(3, "refer")).json()
    assert result["status"] == "OPEN" and result["triage_state"] == "referred"
    assert_queue(lead, [tid])
