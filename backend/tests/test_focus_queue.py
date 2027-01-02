from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient
from sqlalchemy import text

from tests.conftest import owner
from tests.test_tickets import path, sample, staff


def test_action_order_is_global_and_scoped(admin: TestClient) -> None:
    team = staff(admin, "operalice", "operator")
    peer = staff(admin, "operbob", "operator")
    lead = staff(admin, "leadqa", "supervisor")
    for actor, weight in [
        (team, "urgent"),
        (team, "high"),
        (peer, "urgent"),
        (team, "normal"),
        (team, "urgent"),
    ]:
        result = actor.post(path, json={**sample, "priority": weight})
        assert result.status_code == 201
    closed = result.json()["id"]
    with owner.begin() as conn:
        conn.execute(text("UPDATE tickets SET status='CLOSED' WHERE id=:t"), {"t": closed})

    def priorities(actor: TestClient, size: int, n: int, order: str) -> list[str]:
        reply = actor.get(path, params={"page": n, "size": size, "sort": order})
        assert reply.status_code == 200
        return [v["priority"] for v in reply.json()["items"]]

    assert priorities(lead, 2, 1, "action") == ["urgent", "urgent"]
    assert priorities(lead, 2, 2, "action") == ["high", "normal"]
    assert priorities(lead, 2, 3, "action") == ["urgent"]
    assert priorities(team, 2, 1, "action") == ["urgent", "high"]
    assert priorities(team, 2, 2, "action") == ["normal", "urgent"]
    assert priorities(peer, 4, 1, "action") == ["urgent"]
    assert priorities(team, 3, 1, "oldest") == ["urgent", "high", "normal"]
    assert priorities(team, 2, 1, "recent") == ["urgent", "normal"]
    assert lead.get(path, params={"sort": "recent;invalid"}).status_code == 422


def test_invalid_text_leaves_no_ticket(admin: TestClient) -> None:
    agent = staff(admin, "textuser", "operator")
    for attribute in ("subject", "body"):
        bad = {**sample, attribute: "A\x00B"}
        assert agent.post(path, json=bad).status_code == 422
    assert agent.get(path).json()["total"] == 0


def test_concurrent_failed_signins_remain_limited(admin: TestClient) -> None:
    # Each client exercises a fresh connection, without any real password.
    from tests.conftest import browser

    def once(n: int) -> int:
        with browser() as visitor:
            return visitor.post(
                "/api/v1/auth/login",
                json={"username": "fiction", "password": "fiction-only-never-a-secret-" + str(n)},
            ).status_code

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(once, range(24)))
    assert set(results) == {401, 429}
    assert results.count(429) >= 1
