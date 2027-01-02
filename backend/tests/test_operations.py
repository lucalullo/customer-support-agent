from email.message import EmailMessage

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError

from support.db import engine
from support.retention import sweep
from support.worker import step
from tests.conftest import owner
from tests.test_review import decide, proposed
from tests.test_tickets import check_case, mail, path, staff


def test_access_and_export(admin: TestClient) -> None:
    agent = staff(admin, "staff", "operator")
    lead = staff(admin, "lead", "supervisor")
    url, address, run, _ = proposed(admin, agent)
    assert decide(agent, address) == 200
    assert agent.post(address + "/send").status_code == 202 and step()
    assert (
        agent.post(url + "/notes", json={"version": 1, "body": "Internal only marker"}).status_code
        == 201
    )
    assert agent.get(url + "/export").status_code == 403
    assert admin.get(url + "/export").status_code == 403
    response = lead.get(url + "/export")
    assert response.status_code == 200
    assert response.headers["content-disposition"].startswith("attachment")
    assert response.json()["simulated_replies"][0]["content"] == run["draft"]
    assert "Internal only marker" not in response.text
    assert lead.get("/api/v1/audit").status_code == 403
    events = admin.get("/api/v1/audit?action=ticket.export")
    assert len(events.json()) == 1 and "Internal only marker" not in events.text
    assert "customer" not in events.json()[0]
    with pytest.raises(ProgrammingError), engine.begin() as db:
        db.execute(text("DELETE FROM tickets"))


def close_case(lead: TestClient, tid: int) -> None:
    url = f"{path}/{tid}"
    opened = lead.patch(url, json={"version": 1, "status": "OPEN"})
    assert opened.status_code == 200
    version = 2
    if opened.json()["triage_state"] == "pending":
        check_case(lead, url, version)
        version += 1
    for v, state in enumerate(["RESOLVED", "CLOSED"], version):
        assert lead.patch(url, json={"version": v, "status": state}).status_code == 200


def test_retention(admin: TestClient) -> None:
    lead = staff(admin, "lead", "supervisor")
    tid = mail(lead).json()["id"]
    close_case(lead, tid)
    with owner.begin() as db:
        assert sweep(db, 30) == []
        db.execute(text("UPDATE tickets SET updated_at=now()-interval '50 days'"))
        assert sweep(db, 30) == [tid]
        assert db.scalar(text("SELECT count(*) FROM messages")) == 1
        assert sweep(db, 30, apply=True) == [tid]
        assert db.scalar(text("SELECT count(*) FROM messages")) == 0
        assert db.scalar(text("SELECT count(*) FROM tickets")) == 0
    assert lead.get(f"{path}/{tid}").status_code == 404
    assert mail(lead).status_code == 410
    assert (
        admin.get("/api/v1/audit?action=retention.delete").json()[0]["resource"] == f"ticket/{tid}"
    )


def test_retention_excludes_uncertain_delivery(admin: TestClient) -> None:
    agent = staff(admin, "worker", "operator")
    lead = staff(admin, "lead", "supervisor")
    url, address, _, _ = proposed(admin, agent)
    assert decide(agent, address) == 200
    intent = agent.post(address + "/send").json()
    tid = int(url.split("/")[-1])
    close_case(lead, tid)
    with owner.begin() as db:
        db.execute(text("UPDATE tickets SET updated_at=now()-interval '200 days'"))
        assert sweep(db, 30) == []
        db.execute(text("UPDATE outbox SET state='UNKNOWN'"))
        assert sweep(db, 30) == []
    assert lead.post(url + f"/deliveries/{intent['delivery_id']}/reconcile").status_code == 200
    with owner.begin() as db:
        assert sweep(db, 30, apply=True) == [tid]
        assert db.scalar(text("SELECT count(*) FROM drafts")) == 0
        assert db.scalar(text("SELECT count(*) FROM ai_runs")) == 0
        assert db.scalar(text("SELECT count(*) FROM reviews")) == 0
        assert db.scalar(text("SELECT count(*) FROM documents")) == 1


def test_plain_alternative(admin: TestClient) -> None:
    lead = staff(admin, "lead", "supervisor")
    mail = EmailMessage()
    mail["Subject"] = "Ritardo"
    mail["To"] = "help@demo.invalid"
    mail["From"] = "synthetic@demo.invalid"
    mail["Message-ID"] = "<mime@demo.invalid>"
    mail.set_content("Testo sintetico verificabile.")
    mail.add_alternative(
        "<script>bad()</script><a href='https://demo.invalid'>content</a>", subtype="html"
    )

    def ingest() -> int:
        return lead.post(
            path + "/import/email?language=it",
            content=mail.as_bytes(),
            headers={"Content-Type": "message/rfc822"},
        ).status_code

    assert ingest() == 201
    result = lead.get(path).json()["items"][0]
    detail = lead.get(f"{path}/{result['id']}").text
    assert "Testo sintetico" in detail and "script" not in detail
    mail.add_attachment(
        b"do not store", maintype="application", subtype="octet-stream", filename="demo.bin"
    )
    assert ingest() == 422
    assert lead.get(path).json()["total"] == 1
