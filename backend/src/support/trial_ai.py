"""Worker-only ADK runs on pre-authorized synthetic inputs. No tools or sessions shared."""

import asyncio
import hashlib
import json
import re
import time
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import Connection, text

from support.adk_adapter import AdkProvider, Evidence
from support.analysis import classify, safety_route
from support.providers import Context, critical_request, untrusted
from support.tickets import Record


class Trial(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    model: str = Field(pattern=r"^gemini-[a-z0-9.-]{2,64}$")
    approved_hashes: frozenset[Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]] = Field(
        min_length=1, max_length=500
    )
    hourly_jobs: int = Field(ge=1, le=50)
    daily_jobs: int = Field(default=5, ge=1, le=100)
    total_jobs: int = Field(default=10, ge=1, le=500)
    input_per_million_usd: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    output_per_million_usd: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    authorization: Literal["SYNTHETIC_GEMINI_TRIAL"]


def reserve(db: Connection, key: int, config: Trial) -> bool:
    # Committed before I/O, including failed attempts. A lost lease cannot repurchase a run.
    db.execute(text("SELECT pg_advisory_xact_lock(318419)"))
    hour, day, total = db.execute(
        text("""
        SELECT count(*) FILTER (WHERE reserved_at > clock_timestamp()-interval '1 hour'),
               count(*) FILTER (WHERE reserved_at > clock_timestamp()-interval '24 hours'),
               count(*) FROM inference_budget
        """)
    ).one()
    if hour >= config.hourly_jobs or day >= config.daily_jobs or total >= config.total_jobs:
        return False
    return bool(
        db.scalar(
            text("""
        INSERT INTO inference_budget(job_id,model) VALUES (:job,:model)
        ON CONFLICT DO NOTHING RETURNING id
    """),
            dict(job=key, model=config.model),
        )
    )


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def configured(config: Trial) -> AdkProvider:
    from google.adk.models.google_llm import Gemini
    from google.genai import Client, types

    if not re.fullmatch(r"gemini-[a-z0-9.-]+", config.model):
        raise ValueError("Invalid model")
    key = Path("/run/secrets/gemini_key").read_text().strip()
    if not key:
        raise ValueError("Empty key")
    client = Client(
        api_key=key,
        vertexai=False,
        http_options=types.HttpOptions(
            timeout=4000, retry_options=types.HttpRetryOptions(attempts=1)
        ),
    )
    return AdkProvider(Gemini(model=config.model, client=client))


def usage(events: list[dict[str, int | None]], config: Trial) -> Record:
    data: Record = {"usage_events": len(events), "estimated_usd": None, "billed_usd": None}
    if events:
        for field in ("input", "output", "thinking", "cached", "total"):
            values = [event[field] for event in events]
            data[field] = None if None in values else sum(v or 0 for v in values)
        if (
            config.input_per_million_usd is not None
            and config.output_per_million_usd is not None
            and data["cached"] == 0
            and data["input"] is not None
            and data["output"] is not None
            and data["total"] == data["input"] + data["output"] + (data["thinking"] or 0)
        ):
            data["estimated_usd"] = (
                data["input"] * config.input_per_million_usd
                + (data["total"] - data["input"]) * config.output_per_million_usd
            ) / 1_000_000
    return data


async def consult(
    provider: AdkProvider, context: Context, local: Record, config: Trial, attempts: list[str]
) -> Record:
    attempts.append("classification")
    triage = await classify(provider, context)
    route = safety_route(context, triage)
    base: Record = {
        "triage": {
            **triage.model_dump(),
            "summary": context.body[:240],
            "reason": "structured_classification",
        }
    }
    if route:
        return {**base, **route}
    if local["outcome"] != "proposed" or triage.category != local["triage"]["category"]:
        return {**base, "outcome": "uncertain", "reason": "classification_disagreement"}
    body = local["evidence"]["body"]
    reference = digest(body)
    if reference not in config.approved_hashes:
        return {**base, "outcome": "uncertain", "reason": "unapproved_source"}
    attempts.append("grounding")
    selection = await provider.choose(Evidence(message=context, reference=reference, excerpt=body))
    if selection.decision == "escalate":
        return {**base, "outcome": "escalate", "reason": "sensitive_request"}
    if selection.decision != "quote" or selection.reference != reference:
        return {**base, "outcome": "uncertain", "reason": "invalid_reference"}
    # Only the literal, locally assembled reply can reach the approval boundary.
    return {**local, **base}


def gate(config: Trial, context: Context, local: Record) -> Record | None:
    if local["outcome"] in ("escalate", "blocked", "manual"):
        return local
    if (
        digest(context.body) not in config.approved_hashes
        or len(context.body) > 4000
        or untrusted.search(context.body)
    ):
        return {"outcome": "manual", "reason": "unapproved_input"}
    # Recompute at the disclosure boundary even when a caller supplies a stale route.
    if context.local_only or context.supervisor_required or critical_request(context.body):
        return {"outcome": "escalate", "reason": "sensitive_request"}
    if local["outcome"] == "proposed" and (
        len(local["evidence"]["body"]) > 1200
        or digest(local["evidence"]["body"]) not in config.approved_hashes
    ):
        return {"outcome": "uncertain", "reason": "unapproved_source"}
    return None


def infer(
    config: Trial, context: Context, local: Record, provider: AdkProvider | None = None
) -> Record:
    denied = gate(config, context, local)
    if denied is not None:
        return denied
    started = time.monotonic()
    attempts: list[str] = []
    try:
        provider = provider or configured(config)
        decision = asyncio.run(
            asyncio.wait_for(consult(provider, context, local, config, attempts), timeout=11)
        )
    except TimeoutError:
        decision = {"outcome": "manual", "reason": "timeout"}
    except Exception:
        decision = {"outcome": "manual", "reason": "invalid_or_unavailable"}
    if provider:
        decision["usage"] = usage(provider.usage, config)
    decision["provider_stage_attempts"] = attempts
    decision["provider_ms"] = round((time.monotonic() - started) * 1000)
    return decision


def load_config() -> Trial:
    raw = json.loads(Path("/run/secrets/trial_model").read_text())
    return Trial.model_validate(raw)
