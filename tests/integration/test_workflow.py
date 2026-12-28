import pytest

from app.agent import COURTESY_RESPONSE, EMPTY_EMAIL, INVALID_DECISION, REVIEW_ID
from test_local_support import CRITICAL_EMAIL, NORMAL_EMAIL, outputs, requests, run_scenario


def assert_paused(events):
    pending = requests(events)
    assert len(pending) == 1
    assert pending[0].id == REVIEW_ID
    assert pending[0].args["message"]
    assert REVIEW_ID in {item for event in events for item in event.long_running_tool_ids or []}
    assert COURTESY_RESPONSE not in outputs(events)
    assert not any(isinstance(v, str) and "Pratica critica chiusa" in v for v in outputs(events))


@pytest.mark.asyncio
async def test_normal_request():
    initial, resumed, calls = await run_scenario(NORMAL_EMAIL, "NORMALE")
    assert not requests(initial)
    assert COURTESY_RESPONSE in outputs(initial)
    assert not resumed and len(calls) == 1


@pytest.mark.asyncio
async def test_critical_stays_suspended_without_decision():
    initial, resumed, calls = await run_scenario(CRITICAL_EMAIL, "CRITICO")
    assert_paused(initial)
    assert not resumed and len(calls) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("decision", ["Autorizza", "Rifiuta"])
async def test_resume_with_supervisor_decision(decision):
    initial, resumed, calls = await run_scenario(CRITICAL_EMAIL, "CRITICO", decision)
    assert_paused(initial)
    assert f"Pratica critica chiusa. Decisione operatore: {decision}" in outputs(resumed)
    assert not requests(resumed)
    assert len(calls) == 1  # ADK replay must not call Gemini again.


@pytest.mark.asyncio
async def test_ambiguous_model_output_escalates():
    initial, resumed, calls = await run_scenario(CRITICAL_EMAIL, "FORSE")
    assert_paused(initial)
    assert not resumed and len(calls) == 1


@pytest.mark.asyncio
async def test_invalid_supervisor_decision_does_not_authorize():
    initial, resumed, calls = await run_scenario(CRITICAL_EMAIL, "CRITICO", "Non so")
    assert_paused(initial)
    assert INVALID_DECISION in outputs(resumed)
    assert not any(isinstance(v, str) and "Pratica critica chiusa" in v for v in outputs(resumed))
    assert len(calls) == 1


@pytest.mark.asyncio
async def test_empty_email_does_not_call_gemini():
    initial, resumed, calls = await run_scenario("   ", "NORMALE")
    assert EMPTY_EMAIL in outputs(initial)
    assert not requests(initial)
    assert not resumed and not calls
