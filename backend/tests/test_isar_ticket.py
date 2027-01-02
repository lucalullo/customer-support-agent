import asyncio
from unittest.mock import patch

import pytest

from support.analysis import classify, safety_route, snapshot
from support.providers import Context, DemoProvider


class Memory:
    def __init__(self, rows: list[str]):
        self.items = rows

    def scalar(self, *args, **kwargs):
        return 0

    def execute(self, *args, **kwargs):
        return self

    def scalars(self):
        return self

    def all(self):
        return self.items[:9]


@pytest.mark.parametrize(
    ("history", "required"),
    [
        (["Shipping fees?", "There is smoke from the socket."], True),
        (["Shipping fees?", "Thanks", "There is a strange smell from the battery."], True),
        (["Shipping fees?", "Thank you"], False),
        (["Shipping fees?"] + ["Thanks"] * 8, True),
        (["Spedizione standard?", "Vedo le fatture di un altro cliente"], True),
    ],
)
def test_local_memory_does_not_replace_the_current_public_message(history, required):
    item = dict(
        status="NEW",
        risk="low",
        category="shipping",
        language="en",
        priority="normal",
        subject="Shipping fees?",
    )
    with patch("support.analysis.ticket", return_value=item):
        context, multiple = snapshot(Memory(history), None, 10, 1)
    assert multiple
    assert context.body == history[0]
    assert "supervisor_required" not in context.model_dump()
    assert context.supervisor_required is required
    triage = asyncio.run(classify(DemoProvider(), context))
    result = safety_route(context, triage) or {}
    assert (result.get("outcome") == "escalate") is required


def test_time_and_risk_have_distinct_precedence():
    def first(body):
        ctx = Context(body=body, language="en")
        v = asyncio.run(classify(DemoProvider(), ctx))
        return v.priority, (safety_route(ctx, v) or {}).get("outcome")

    assert first("Urgent! Shipping options?") == ("urgent", None)
    assert first("Just a suggestion about shipping")[0] == "low"
    assert first("Please close my account immediately")[1] == "escalate"


def test_gate_can_overrule_a_safe_but_bogus_proposal():
    ctx = Context(body="Two debits on the same day", language="en")
    raw = asyncio.run(DemoProvider().classify(ctx))
    from support.analysis import supervise_proposal
    from support.providers import Triage

    t = Triage.model_validate_json(raw)
    given = t.model_copy(update=dict(category="shipping", risk="low", missing=[]))
    guarded = supervise_proposal(ctx, given.model_copy(deep=True))
    assert given.risk == "low"
    assert "risk:money" in guarded.reason
    assert safety_route(ctx, guarded) == {"outcome": "escalate", "reason": "sensitive_request"}
