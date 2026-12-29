from fastapi.testclient import TestClient

from tests.test_review import decide, proposed
from tests.test_tickets import staff


def test_queue_and_statistics_are_scoped(admin: TestClient) -> None:
    alice = staff(admin, "alice", "operator")
    bob = staff(admin, "bob", "operator")
    lead = staff(admin, "lead", "supervisor")
    url, address, _, _ = proposed(admin, alice)
    stats = "/api/v1/analytics?days=14"
    queue = "/api/v1/review-queue"
    assert admin.get(stats).status_code == 403
    assert admin.get(queue).status_code == 403
    assert alice.get("/api/v1/operators").status_code == 403
    assert lead.get("/api/v1/operators").status_code == 200
    assert lead.get("/api/v1/analytics?days=0").status_code == 422
    assert bob.get(stats).json()["total"] == 0 and not bob.get(queue).json()
    for client in (alice, lead):
        data = client.get(stats).json()
        assert (
            len(data["series"]) == 14
            and sum(d["total"] for d in data["series"]) == data["total"] == 1
        )
        assert data["pending"] == data["backlog"] == data["analyses"] == 1
        assert data["median_ms"] == data["p95_ms"] and data["median_ms"] >= 0
        assert [x["id"] for x in client.get(queue).json()] == [int(url.split("/")[-1])]
    assert decide(alice, address, "reject") == 200
    assert lead.get(queue).json() == []
    observed = lead.get(stats).json()
    assert observed["decisions"] == observed["rejected"] == 1
    assert observed["pending"] == observed["simulated"] == 0


def test_stale_review_and_filters(admin: TestClient) -> None:
    user = staff(admin, "assigned", "operator")
    url, _, _, _ = proposed(admin, user)
    assert user.post(url + "/notes", json={"body": "Recheck", "version": 1}).status_code == 201
    assert user.get("/api/v1/review-queue").json() == []
    assert user.get("/api/v1/analytics").json()["pending"] == 0
    assert user.get("/api/v1/tickets?priority=urgent&size=1").json()["items"] == []


def test_session_and_response_headers(admin: TestClient) -> None:
    assert not admin.get("/api/v1/auth/enrollment").json()["required"]
    reply = admin.get("/api/v1/auth/me")
    assert reply.headers["cache-control"] == "no-store"
    assert "frame-ancestors 'none'" in reply.headers["content-security-policy"]
    assert admin.get("/api/v1/users", headers={"Host": "external.invalid"}).status_code == 400
    assert (
        admin.post(
            "/api/v1/auth/logout", json={}, headers={"Origin": "http://localhost:5000"}
        ).status_code
        == 403
    )
    assert admin.get("/api/v1/auth/me").status_code == 200
