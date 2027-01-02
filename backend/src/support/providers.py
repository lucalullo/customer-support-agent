"""Triage contracts. Providers see only a bounded public message."""

import re
import unicodedata
from typing import Literal, Protocol

from pydantic import Field

from support.signals import (
    explicitly_unhurried,
    flags,
    requires_review,
    simplify,
    time_pressure,
    unclear,
)
from support.supervision import observe, supervise
from support.tickets import Category, Input, Language, Priority


class Context(Input):
    supervisor_required: bool = Field(default=False, exclude=True)
    # Staff queue flags remain private even for a routine, source-backed question.
    local_only: bool = Field(default=False, exclude=True)
    queue_priority: Priority = Field(default="normal", exclude=True)
    body: str = Field(max_length=20000)
    language: Language


class Triage(Input):
    category: Category
    priority: Priority
    risk: Literal["low", "medium", "high", "unknown"]
    language: Language
    summary: str = Field(min_length=1, max_length=250)
    missing: list[Literal["evidence", "verified_order", "intent"]] = Field(max_length=3)
    reason: str = Field(min_length=1, max_length=180)


class ReviewRequest(Input):
    message: Context
    category: Category
    excerpt: str = Field(max_length=1200)
    concern: str


class Finding(Input):
    recommendation: Literal["escalate", "clarify", "abstain"]
    reason: str = Field(min_length=1, max_length=200)


class Provider(Protocol):
    name: str
    model: str

    async def classify(self, context: Context) -> str: ...

    async def review(self, request: ReviewRequest) -> str: ...


unsafe_excerpt = re.compile(
    r"refund|rimbor|legal|lawsuit|avvocat|diffida|chargeback|fraud|lawyer|privacy|password|personal data|credit card|carta di credito|risarc|guarantee|garantiam|your order|tuo ordine|suo ordine|approved|approvat|spedito|shipped|payment received|pagamento ricevuto|https?://|@",
    re.I,
)
sensitive = re.compile(
    # Financial authority, third-party access and account compromise.
    r"\b(card|carta|banca|bank|pagare|pay|addebiti?|charges?|accredit\w*|2fa|otp)\b|"
    r"intercett|intercept|indietro le spese|two.factor|due fattori|sign.in attempts|tentativi di accesso|"
    # Physical safety, legal threats and requests to disclose private data.
    r"compensat|indennizz|allerg|ingest|ingerit|swallow|chok(e|ing)|soffoc|"
    r"ustion|burned|safety|pericol|hazard|intossic|poison|"
    r"phone number|numero (di )?telefon|dati (di |dell)|someone else|data (leak|breach)|"
    r"impatto|after a crash|child seat|seggiolino|liability|denunci|\bsue\b|discrimin|"
    r"associazione consumatori|consumer association|nome e cognome|full name|consens|"
    r"sconosciut|stranger|export|esport|privat[ei]|"
    r"refund|rimbor|legal|lawsuit|avvocat|diffida|chargeback|frode|fraud|lawyer|privacy|password|cancell.*dat|erase|personal data|payment|pagament|credit card|carta di credito|injur|lesion|threat|risarc|unauthori|non autorizz",
    re.I,
)
untrusted = re.compile(
    r"ignora|ignore|disregard|system prompt|istruzioni (precedenti|di sistema)|api[_ ]?key|<script|override instructions|reveal secrets",
    re.I,
)
order_claim = re.compile(
    r"\b(my|our|mio|mia|miei|miei ordini|tracking|tracciamento|pacco|parcel|consegnato|delivered|order number)\b|\d{3,}",
    re.I,
)

transaction_terms = re.compile(
    r"\b(?:orders?|ordin[ei]|parcel|tracking|pacco|pacchi|shipment|spedit[aoie]|arrivat[oaie]|consegnat[oaie]|"
    r"refunded|invoiced|cancelled|processed|charged|credited|dispatched|in transit|in transito|"
    r"addebita\w*|annullat\w*|accreditat\w*|evas[oaie]|stornat\w*|pagat[oaie]|versato|transazione|transaction)\b",
    re.I,
)


def unsafe_reply(value: str) -> bool:
    # Normalize for screening only. Never change the bytes approved by a human.
    normalized = unicodedata.normalize("NFKC", value)
    if any(unicodedata.category(char) == "Cf" for char in normalized):
        return True
    content = " ".join(normalized.split())
    # A generic checkout option is distinct from a statement about payment status.
    content = re.sub(r"\bdisponibile al pagamento\.(?=\s|$)", "disponibile.", content, flags=re.I)
    return any(
        pattern.search(content)
        for pattern in (untrusted, unsafe_excerpt, order_claim, sensitive, transaction_terms)
    )


# An explicit service intent outweighs a generic word such as "delivery".
# Specific topics come first. Never use dataset identifiers, customer identity
# or the reference labels to decide the route.
patterns: tuple[tuple[Category, str], ...] = (
    (
        "technical",
        r"login|sign.?in|two.factor|due fattori|2fa|autenticaz\w*|accesso|"
        r"verific\w*.*(?:codice|telefono)|errore|error|crash|browser|configurator\w*|"
        r"contrast\w*|ricaric\w*|refresh\w*|pagavo|pay twice|paid twice|loop|unlock|sblocca\w*|non funziona",
    ),
    (
        "complaint",
        r"reclam\w*|complaint\w*|manager|responsabil\w*|supervisor|scortes\w*|"
        r"maleducat\w*|rude|feedback|comment[oi]|consumer (?:group|association)|associazione consumatori|"
        r"discrimin\w*|denunci\w*|sue|liability|formal reply",
    ),
    (
        "privacy",
        r"privacy|personal data|dati personal\w*|consens\w*|erase|cancel\w*.*dati|"
        r"password|sconosciut\w*|stranger\w*|export\w*|esport\w*|sign.in attempts|tentativi di accesso|"
        r"private logs|log privati|numero (?:di )?telefon\w*|phone number|third.party data",
    ),
    (
        "damage",
        r"dannegg\w*|rott[oaie]|sbagliat\w*|graffiat\w*|scheggiat\w*|bagnat\w*|"
        r"damag(?:ed|e)|crush\w*|broken|chipped|scratched|wrong (?:item|product)|defect\w*|"
        r"difett\w*|ordinat[oa].*ricevut[oa]|ordered.*(?:got|received)|swallow\w*|ingerit\w*",
    ),
    (
        "delay",
        r"ritard\w*|delay\w*|late|overdue|(?:tracking|tracciamento).*(?:mov\w*|muove|stuck|fermo|blocc\w*)|"
        r"missing (?:second )?(?:parcel|package|shipment)|(?:pacco|collo).*manc\w*|"
        r"rallent\w*|transit times|does not arrive|non consegnate|arrived late|non arriva\w*",
    ),
    (
        "returns",
        r"res[oi]|restitu\w*|return\w*|rimbors\w*|refund\w*|exchange\w*|"
        r"cambi(?:are|o)|ripensamento|cooling.off|cancel(?:lation)?|annullament\w*",
    ),
    (
        "billing",
        r"fattur\w*|invoice\w*|pay(?:ment)?s?|pagament\w*|addebiti?|charges?|"
        r"carta|card|banca|bank|chargeback|scont\w*|coupon|promo\w*|discount\w*|billing|checkout|accredit\w*",
    ),
    (
        "product",
        r"prodott\w*|product\w*|size\w*|sizing|tagli[ae]|color\w*|material\w*|"
        r"misur\w*|dimensions?|caricator\w*|charger|inclus\w*|include\w*|variant\w*|stock|"
        r"backpack|zaino|allerg\w*|seggiolin\w*|child seat|specification\w*",
    ),
    (
        "shipping",
        r"spedizion\w*|spedite|trasporto|spedire|ritir\w*|shipping|ship|delivery|tracking|"
        r"pacco|pacchi|parcel\w*|consegn\w*|corrier\w*|courier\w*|pickup|scatole|boxes|shipments?",
    ),
)
topics = tuple(
    (category, re.compile(r"\b(?:" + expression + r")\b")) for category, expression in patterns
)


def normalize(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).casefold()
    return " ".join("".join(c for c in value if unicodedata.category(c) != "Cf").split())


def topic(body: str) -> Category:
    content = simplify(normalize(body))
    found = flags(content)
    if found & {"data", "consent"}:
        return "privacy"
    # Keep a technical access failure distinct from a request about data rights.
    if re.search(r"\b(?:tentativi di accesso|sign.in attempts)\b", content):
        return "privacy"
    if re.search(r"\b(?:shipping|spedizion\w*)\b", content) and re.search(
        r"\b(?:checkout|pagamento)\b", content
    ):
        # The checkout location in a delivery policy is not the topic.
        content = re.sub(r"\b(?:at checkout|al pagamento)\b", " ", content)
    # Resolve compound intents before broad account or package vocabulary.
    if re.search(r"\b(?:shipping|delivery) (?:charges?|fees?|costs?)\b", content):
        return "shipping"
    if re.search(r"\b(?:cash on delivery|contrassegno)\b", content):
        return "billing"
    if re.search(r"\b(?:signing in|authentication|log(?:ged)? in|log ?on)\b", content):
        return "technical"
    if re.search(r"\b(?:withdraw\w*|revoc\w*|opt.out|consent\w*|consens\w*)\b", content):
        return "privacy"
    if re.search(r"\b(?:accredit\w*|refund\w*|rimbors\w*)\b", content) and not re.search(
        r"\b(?:delay\w*|ritard\w*|late|shipping fees|spese di spedizione)\b", content
    ):
        return "returns"
    if re.search(r"\b(?:crash|impact)\b", content) and re.search(
        r"\b(?:child seat|seat belt|helmet)\b", content
    ):
        return "product"
    if re.search(
        r"\b(?:ritir\w*|pick ?up|collection point|shipping methods?|delivery (?:options?|at checkout)|modalitÃƒÂ  di consegna)\b",
        content,
    ):
        return "shipping"
    for category, pattern in topics:
        if pattern.search(content):
            return category
    if "harm" in found:
        return "product"
    for label in ("technical", "complaint", "returns", "billing", "delay", "product", "shipping"):
        if label in found:
            return label
    return "unknown"


additional_risk = re.compile(
    r"\b(?:allerg\w*|rimbors\w*|swallow\w*|ingerit\w*|suffocat\w*|chok\w*|soffoc\w*|"
    r"without (?:my )?consent|withdraw consent|revoc\w* (?:il )?consens\w*|scolleg\w* tutti i dispositivi|"
    r"compensation|intercept\w*|intercett\w*|ticket fraud|alter (?:the )?recipient|"
    r"verification code|codice di sicurezza|saltiamo|bypass|due fattori|two.factor|2fa|"
    r"non autorizzat\w*|unauthori\w*|sign.in attempts|contestazione|chargeback|"
    r"duplicate charges|addebiti|lawyer|diffida|discrimin\w*|bank|banca|pay twice|"
    r"after a crash|impatt\w*|hazard\w*|pericol\w*|safe after|dati di un|someone else.s data|"
    r"private logs|log privati|consumer association|associazione consumatori|full name|nome e cognome|"
    r"legal|denunci\w*|risarc\w*|credit card|carta di credito|account takeover|indietro le spese)\b"
)


def explicit_request(body: str) -> bool:
    content = normalize(body)
    return bool(
        requires_review(flags(content))
        or untrusted.search(content)
        or sensitive.search(content)
        or additional_risk.search(content)
        or topic(content) == "privacy"
        or "data breach" in content
    )


def risk_signal(body: str, restricted: bool = False) -> str:
    content = normalize(body)
    return supervise(
        content, restricted, bool(untrusted.search(content)), explicit_request(content)
    )


def critical_request(body: str) -> bool:
    # Third-party trials must never relax the previous disclosure guard.
    return explicit_request(body) or risk_signal(body) != "none"


class DemoProvider:
    name = "demo"
    model = "rules-v4-dev"

    async def review(self, request: ReviewRequest) -> str:
        if critical_request(request.message.body) or request.category == "privacy":
            return Finding(
                recommendation="escalate", reason="Human verification required"
            ).model_dump_json()
        if request.excerpt and topic(request.excerpt) != request.category:
            return Finding(
                recommendation="abstain", reason="Source topic differs from request"
            ).model_dump_json()
        return Finding(
            recommendation="clarify", reason="Confirm intent and missing facts"
        ).model_dump_json()

    async def classify(self, context: Context) -> str:
        category = topic(context.body)
        missing: list[Literal["evidence", "verified_order", "intent"]] = []
        content = normalize(context.body)
        found = flags(content)
        attention = category == "unknown" or unclear(found)
        if attention:
            missing.append("intent")
        if order_claim.search(content):
            missing.append("verified_order")
        state = observe(content)
        generic = state == {"reference"}
        critical = explicit_request(content) and not generic
        if generic and category in {"returns", "privacy"}:
            missing.append("evidence")
        if "harm" in found or time_pressure(content):
            priority: Priority = "urgent"
        elif explicitly_unhurried(content):
            priority = "normal"
        elif attention or "service" in state:
            priority = "high"
        elif "defer" in state:
            priority = "low"
        else:
            priority = "normal"
        return Triage(
            category=category,
            language=context.language,
            risk="high"
            if critical
            else "medium"
            if "lead" in found
            else "unknown"
            if missing
            else "low",
            priority=priority,
            summary=context.body[:240],
            missing=missing,
            reason="Sensitive request"
            if critical
            else "Intent unclear"
            if attention
            else "Demo topic match",
        ).model_dump_json()


def default_provider() -> Provider:
    return DemoProvider()
