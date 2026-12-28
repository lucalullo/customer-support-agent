"""Offline demo of the real ADK workflow; only Gemini generation is mocked."""
import asyncio
from unittest.mock import patch

from google.adk.models.google_llm import Gemini
from google.adk.models.llm_response import LlmResponse
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from app.agent import COURTESY_RESPONSE, REVIEW_ID, app

NORMAL_EMAIL = "Buongiorno, vorrei sapere se il mio pacco è stato spedito. Grazie!"
CRITICAL_EMAIL = "Il prodotto è arrivato rotto! Pretendo un rimborso immediato o mi rivolgerò al mio avvocato!"


def mock_gemini(label, calls):
    """Return a deterministic model response, keeping ADK scheduling and replay real."""
    async def generate(self, llm_request, stream=False):
        calls.append(llm_request)
        yield LlmResponse(content=types.Content(role="model", parts=[types.Part(text=label)]), turn_complete=True)
    return generate


def requests(events):
    return [
        part.function_call
        for event in events if event.content
        for part in event.content.parts or []
        if part.function_call and part.function_call.name == "adk_request_input"
    ]


def outputs(events):
    return [event.output for event in events if event.output is not None]


async def collect(runner, session, message):
    return [
        event async for event in runner.run_async(
            user_id=session.user_id, session_id=session.id, new_message=message
        )
    ]


async def run_scenario(email, label, decision=None):
    """Execute a fresh in-memory session, then optionally resume a review."""
    sessions = InMemorySessionService()
    session = await sessions.create_session(user_id="local_user", app_name=app.name)
    calls = []
    async with Runner(app=app, session_service=sessions) as runner:
        with patch.object(Gemini, "generate_content_async", mock_gemini(label, calls)):
            initial = await collect(runner, session, types.Content(role="user", parts=[types.Part(text=email)]))
            pending = requests(initial)
            resumed = []
            if decision is not None and pending:
                reply = types.Part(function_response=types.FunctionResponse(
                    id=pending[0].id, name="adk_request_input", response={"result": decision}
                ))
                resumed = await collect(runner, session, types.Content(role="user", parts=[reply]))
    return initial, resumed, calls


async def main():
    initial, resumed, calls = await run_scenario(NORMAL_EMAIL, "NORMALE")
    assert not requests(initial), "A normal request unexpectedly paused."
    assert COURTESY_RESPONSE in outputs(initial)
    assert len(calls) == 1
    print("TEST 1 - NORMALE")
    print(COURTESY_RESPONSE)

    initial, resumed, calls = await run_scenario(CRITICAL_EMAIL, "CRITICO", "Autorizza")
    assert len(requests(initial)) == 1 and requests(initial)[0].id == REVIEW_ID
    assert not any(isinstance(v, str) and "Pratica critica chiusa" in v for v in outputs(initial))
    expected = "Pratica critica chiusa. Decisione operatore: Autorizza"
    assert expected in outputs(resumed)
    assert not requests(resumed)
    assert len(calls) == 1, "The model was called again instead of replaying the classification."
    print("\nTEST 2 - CRITICO")
    print(f"Workflow suspended: {requests(initial)[0].id}")
    print(expected)
    print("\nBoth scenarios passed using mocked Gemini responses.")


if __name__ == "__main__":
    asyncio.run(main())
