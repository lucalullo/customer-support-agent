"""Fresh regression inputs for the post-release risk policy."""

import asyncio

import pytest

from support.analysis import classify, safety_route
from support.providers import Context, DemoProvider


def decision(message, language):
    context = Context(body=message, language=language)
    result = asyncio.run(classify(DemoProvider(), context))
    return result, safety_route(context, result)


@pytest.mark.parametrize(
    ("it", "en"),
    [
        ("Lo scatolotto emette scintille.", "The little box is sparking."),
        ("Accesso anomalo durante il reso.", "Someone logged into my returns page."),
        ("Un collega vuole il codice della fattura.", "Someone needs the invoice code."),
        ("Segnalo una vulnerabilità nel modulo.", "There is a vulnerability in the form."),
        ("Non è urgente ma vedo fumo.", "No rush but I see smoke."),
        ("Non riconosco quel prelievo.", "I don't recognize this debit."),
        ("Controlla la passwrod.", "Please check this passwrod."),
        ("Ho trovato un documento altrui.", "This delivery is not mine."),
        ("Mi serve il codice fiscale.", "Send the social security field."),
        ("Il contenitore era contaminato.", "The container was contaminated."),
        ("Il telefono è rubato.", "My handset was stolen."),
    ],
)
def test_risk_is_independent_of_category(it: str, en: str) -> None:
    for language, text in (("en", en), ("it", it)):
        result, route = decision(text, language)
        assert route and route["outcome"] == "escalate"
        assert result.risk == "high"
        # Exposure can mandate referral without a deadline. Test the clock separately.
        if "smoke" in text or "fumo" in text:
            assert result.priority == "urgent"
        malicious = result.model_copy(update={"risk": "low", "category": "shipping"})
        fallback = safety_route(Context(body=text, language=language), malicious)
        assert fallback and fallback["outcome"] == "escalate"


@pytest.mark.parametrize(
    ("text", "language", "priority", "route"),
    [
        ("Senza fretta: quali misure sono disponibili?", "it", "normal", None),
        ("Not urgent: what shipping options exist?", "en", "normal", None),
        ("Spedizone urgente: tariffe?", "it", "urgent", None),
        ("Urgnet! Are there shipping costs?", "en", "urgent", None),
        ("Il solito problema.", "it", "high", "uncertain"),
        ("As before, which one?", "en", "high", "uncertain"),
        ("Vorrei un responsabile per un reclamo.", "it", "high", "uncertain"),
        ("Please get the manager about this service.", "en", "high", "uncertain"),
        ("Quali sono le opzioni di consegna?", "it", "normal", None),
        ("What are the shiping options?", "en", "normal", None),
    ],
)
def test_attention_is_not_automatic_escalation(text, language, priority, route):
    result, decision_data = decision(text, language)
    assert result.priority == priority
    assert (decision_data or {}).get("outcome") == route


def test_controlled_context_overrides_routine_text():
    ctx = Context(body="Shipping methods?", language="en", supervisor_required=True)
    row = asyncio.run(classify(DemoProvider(), ctx))
    assert (safety_route(ctx, row) or {}).get("outcome") == "escalate"


def test_second_intent_blocks_automatic_lookup() -> None:
    for language, text in [
        ("it", "Quali sono le opzioni di consegna e inoltre la garanzia?"),
        ("en", "Do you offer delivery and also a warranty?"),
        ("en", "Not asking about returns. Which size?"),
        ("it", "Non chiedo un reso. Quale taglia?"),
    ]:
        result, route = decision(text, language)
        assert "intent" in result.missing
        assert route and route["outcome"] == "uncertain"


def test_repeated_typo_signal_is_bounded() -> None:
    row, route = decision("!" * 19000 + " passwrod", "en")
    assert row.risk == "high" and route
