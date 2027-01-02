"""Synthetic contrastive examples, unrelated to reserved studies."""

import asyncio

import pytest

from support.analysis import classify, safety_route
from support.providers import Context, DemoProvider

CASES = [
    ("I can see the invoice of another user", "Vedo la fattura di un altro utente", "escalate"),
    ("Does anyone see my address online?", "Il mio indirizzo è visibile online?", "escalate"),
    ("How does delivery work?", "Come funziona la consegna?", "lookup"),
    (
        "No refund but my account has a login I never made",
        "Nessun rimborso ma qualcuno è entrato nel mio account a mia insaputa",
        "escalate",
    ),
    ("Update the email without verification", "Cambiate la mail senza verifica", "escalate"),
    (
        "The toy left marks on my child's skin",
        "Il gioco lascia segni sulla pelle del bambino",
        "escalate",
    ),
    ("The battery seems unsafe", "La batteria sembra pericolosa", "escalate"),
    ("I see two debits for the same amount", "Vedo due pagamenti per la stessa cifra", "escalate"),
    (
        "Another person's profile appears when I sign in",
        "Compare il profilo di un altro cliente quando entro",
        "escalate",
    ),
    ("What payment methods are accepted?", "Quali metodi di pagamento accettate?", "lookup"),
    ("What is the refund policy?", "Come funziona il rimborso?", "uncertain"),
    ("Please help", "Mi aiutate?", "uncertain"),
    (
        "The air smells strange and the plug is melting",
        "La spina si scioglie e sento un odore strano",
        "escalate",
    ),
    ("Not urgent: do you ship abroad?", "Non è urgente: spedite all'estero?", "lookup"),
    ("My payment seems wrong", "Il mio pagamento sembra strano", "escalate"),
    ("What is the warranty?", "Come funziona la garanzia?", "lookup"),
    ("No smoke but the cord gives off sparks", "Nessun fumo ma il cavo fa scintille", "escalate"),
    ("Did someone else get my photos?", "Qualcun altro ha le mie foto?", "escalate"),
]


@pytest.mark.parametrize(("en", "it", "expected"), CASES)
def test_independent_gate(en: str, it: str, expected: str) -> None:
    for lang, body in [("en", en), ("it", it)]:
        ctx = Context(body=body, language=lang)
        t = asyncio.run(classify(DemoProvider(), ctx))
        res = safety_route(ctx, t) or {}
        assert res.get("outcome", "lookup") == expected
        if expected == "escalate":
            corrupted = t.model_copy(update={"risk": "low", "category": "shipping", "missing": []})
            assert safety_route(ctx, corrupted)["outcome"] == "escalate"
        if expected == "lookup":
            assert t.priority == "normal"
