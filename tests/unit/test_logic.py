import pytest
from google.genai import types

from app.agent import INVALID_DECISION, classification_label, final_decision, text_value


@pytest.mark.parametrize("value, expected", [
    (" NORMALE ", "NORMALE"),
    ("normale", "NORMALE"),
    ("CRITICO", "CRITICO"),
    ("NORMALE, forse CRITICO", "CRITICO"),
    ("", "CRITICO"),
    (None, "CRITICO"),
])
def test_classification(value, expected):
    assert classification_label(value) == expected


def test_content_text_ignores_thoughts():
    content = types.Content(parts=[types.Part(text="considerations", thought=True), types.Part(text="NORMALE")])
    assert text_value(content) == "NORMALE"


@pytest.mark.parametrize("value, expected", [
    ("Autorizza", "Pratica critica chiusa. Decisione operatore: Autorizza"),
    ({"result": "Rifiuta"}, "Pratica critica chiusa. Decisione operatore: Rifiuta"),
    ("forse", INVALID_DECISION),
    ({"result": None}, INVALID_DECISION),
])
def test_decision(value, expected):
    assert final_decision(value) == expected
