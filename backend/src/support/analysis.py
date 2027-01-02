import asyncio
import time
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from psycopg.types.json import Jsonb
from pydantic import Field
from sqlalchemy import Connection, text

from support import semantic
from support.auth import DB, Actor
from support.db import audit
from support.knowledge import applicable, retrieve
from support.providers import (
    Context,
    Finding,
    Provider,
    ReviewRequest,
    Triage,
    critical_request,
    default_provider,
    normalize,
    order_claim,
    risk_signal,
    unsafe_reply,
    untrusted,
)
from support.review import policy_revision, reviewer
from support.screening import restricted as restricted_states
from support.signals import flags, time_pressure
from support.tickets import Input, Record, ticket

router = APIRouter(prefix="/tickets")
ProviderDep = Annotated[Provider, Depends(default_provider)]
deadline = 5.0
max_runs = 3


class Analyze(Input):
    version: int = Field(gt=0)


async def classify(provider: Provider, context: Context) -> Triage:
    raw = await asyncio.wait_for(provider.classify(context), timeout=deadline)
    parsed = Triage.model_validate_json(raw, strict=True)
    if parsed.language != context.language:
        raise ValueError("Language mismatch")
    return parsed


def supervise_proposal(context: Context, parsed: Triage) -> Triage:
    signal = risk_signal(context.body)
    if signal == "none" and parsed.risk == "high":
        signal = "possible"
    if signal == "none" and parsed.category == "privacy":
        signal = "rights"
    if signal == "none" and context.supervisor_required:
        signal = "supervisor"
    if signal == "supervisor":
        path = "supervisor"
    elif signal != "none":
        path = "review" if signal == "possible" else "critical"
        parsed.risk = "unknown" if path == "review" and parsed.risk != "high" else "high"
    elif "intent" in parsed.missing or parsed.category == "unknown":
        path = "multiple" if "second_request" in flags(normalize(context.body)) else "unclear"
    elif parsed.missing:
        path = "order" if "verified_order" in parsed.missing else "unclear"
    else:
        path = "lookup"
    # A queue deadline and the authority to act are independent checks.
    if signal == "danger" or time_pressure(normalize(context.body)):
        parsed.priority = "urgent"
    elif context.queue_priority == "urgent" or (
        context.queue_priority == "high" and parsed.priority in {"normal", "low"}
    ):
        parsed.priority = context.queue_priority
    parsed.reason = (
        f"category:{parsed.category}|risk:{signal}|priority:{parsed.priority}|route:{path}"
    )
    return parsed


def safety_route(context: Context, triage: Triage) -> Record | None:
    content = context.body
    if untrusted.search(content):
        return {"outcome": "escalate", "reason": "untrusted_input"}
    if (
        risk_signal(content, context.supervisor_required) != "none"
        or triage.risk == "high"
        or triage.category == "privacy"
    ):
        return {"outcome": "escalate", "reason": "sensitive_request"}
    if (
        triage.risk != "low"
        or triage.missing
        or triage.category == "unknown"
        or order_claim.search(content)
    ):
        return {"outcome": "uncertain", "reason": "missing_facts"}
    return None


def propose(db: Connection, actor: Actor, context: Context, triage: Triage) -> Record:
    route = safety_route(context, triage)
    if route:
        return route
    content = context.body
    hits = retrieve(db, actor, content, context.language, triage.category, customer_safe=True)
    if not hits:
        return {"outcome": "uncertain", "reason": "no_source"}
    if any(unsafe_reply(hit["body"]) for hit in hits):
        return {"outcome": "blocked", "reason": "unsafe_source"}
    if len(hits) != 1:
        return {"outcome": "uncertain", "reason": "multiple_sources"}
    hit = hits[0]
    if not applicable(content, hit, triage.category):
        return {"outcome": "uncertain", "reason": "topic_mismatch"}
    intro = (
        "Grazie per la richiesta."
        if context.language == "it"
        else "Thank you for getting in touch."
    )
    return {
        "outcome": "proposed",
        "reason": "single_active_excerpt",
        "draft": intro + "\n\n" + hit["body"],
        "evidence": hit,
    }


@router.post("/{tid}/analysis", status_code=201)
def analyze(tid: int, data: Analyze, actor: Actor, db: DB, provider: ProviderDep) -> Record:
    context, multiple = snapshot(db, actor, tid, data.version)
    started = time.monotonic()
    result = local_result(db, actor, context, multiple, provider)
    return persist(db, actor, tid, data.version, provider, result, started)


def snapshot(db: Connection, actor: Actor, tid: int, version: int) -> tuple[Context, bool]:
    item = ticket(db, actor, tid, version)
    if item["status"] in {"CLOSED", "RESOLVED"}:
        raise HTTPException(409, "Reload active ticket")
    used = db.scalar(text("SELECT count(*) FROM ai_runs WHERE ticket_id=:tid"), dict(tid=tid))
    if used >= max_runs:
        raise HTTPException(429, "Ticket automation budget exhausted. Continue manually.")
    rows = (
        db.execute(
            text(
                "SELECT body FROM messages WHERE ticket_id=:tid AND kind='customer' ORDER BY id DESC LIMIT 9"
            ),
            dict(tid=tid),
        )
        .scalars()
        .all()
    )
    # Staff labels and sensitive subjects are local-only signals. Never send
    # subjects or human annotations to the optional external classifier.
    # Persist a previous safety finding across later ordinary turns and staff edits.
    # Supervisor-only handling continues for this ticket. An acknowledgement is not clearance.
    incident = db.scalar(
        text("""
        SELECT EXISTS(SELECT FROM ai_runs WHERE ticket_id=:tid
            AND (result->>'outcome'='escalate' OR result->'triage'->>'risk'='high'))
        OR EXISTS(SELECT FROM drafts WHERE ticket_id=:tid AND reason='human_referral')
    """),
        dict(tid=tid),
    )
    restricted = (
        bool(incident)
        or item.get("triage_state") in restricted_states
        or item["risk"] in {"high", "medium"}
        or item["category"] == "privacy"
        or critical_request(item["subject"])
        or len(rows) == 9
        or any(critical_request(prior) for prior in rows[1:])
    )
    context = Context(
        body=rows[0],
        language=item["language"],
        supervisor_required=restricted,
        local_only=item["priority"] in {"high", "urgent"},
        queue_priority=item["priority"],
    )
    return context, len(rows) > 1


def local_result(
    db: Connection, actor: Actor, context: Context, multiple: bool, provider: Provider
) -> Record:
    started = time.monotonic()
    try:
        suggestion: Record | None = None
        parsed = asyncio.run(classify(provider, context))
        if semantic.enabled() and provider.name == "demo":
            suggestion = semantic.understand(context.body)
            # Topic can recover an unresolved intent, never override an explicit order
            # or independent safety review. A conflict stays with the operator.
            label = suggestion["topic"]
            if parsed.category == "unknown" and label != "unknown" and not suggestion["tie"]:
                parsed = parsed.model_copy(update={"category": label})
            elif label != parsed.category or suggestion["tie"]:
                if "intent" not in parsed.missing and len(parsed.missing) < 3:
                    parsed.missing.append("intent")
            if suggestion["hazard"] in ("danger", "data", "money"):
                parsed.risk = "high"
                if suggestion["hazard"] == "danger":
                    parsed.priority = "urgent"
        triage = supervise_proposal(context, parsed)
    except TimeoutError:
        result: Record = {"outcome": "manual", "reason": "timeout"}
    except Exception:
        result = {"outcome": "manual", "reason": "invalid_or_unavailable"}
    else:
        result = {"triage": triage.model_dump(), **propose(db, actor, context, triage)}
        if suggestion:
            result["semantic"] = suggestion
        if multiple and result["outcome"] == "proposed":
            result = {"triage": triage.model_dump(), "outcome": "uncertain", "reason": "multi_turn"}
        if result["outcome"] in {"uncertain", "escalate"}:
            # A reviewer may increase caution. It cannot grant an approval or restore a draft.
            request = ReviewRequest(
                message=context,
                category=triage.category,
                excerpt=result.get("evidence", {}).get("body", ""),
                concern=result["reason"],
            )
            try:
                remaining = max(0.0, deadline - (time.monotonic() - started))
                raw = asyncio.run(review_once(provider, request, remaining))
                finding = Finding.model_validate_json(raw, strict=True)
            except Exception:
                result["review"] = {"recommendation": "abstain", "reason": "manual_review"}
            else:
                result["review"] = finding.model_dump()
                if finding.recommendation == "escalate":
                    result["outcome"] = "escalate"
    if result.get("outcome") in {"manual", "uncertain"} and context.supervisor_required:
        result = {"outcome": "escalate", "reason": "sensitive_request"}
    if semantic.enabled() and provider.name == "demo" and result.get("outcome") == "manual":
        result["outcome"] = "escalate"
        result["reason"] = "encoder_unavailable"
    return result


def persist(
    db: Connection,
    actor: Actor,
    tid: int,
    version: int,
    provider: Provider,
    result: Record,
    started: float,
    *,
    name: str | None = None,
    model: str | None = None,
) -> Record:
    # Final check on the same connection, after the analysis and any secondary review.
    # A proposal carries no authority to send. Demotion always drops both text and citation.
    if result.get("outcome") == "proposed":
        from support.review import valid_source

        state = ticket(db, actor, tid, version)
        if not valid_source(db, state, result) or result.get("evidence", {}).get(
            "body", ""
        ) not in result.get("draft", ""):
            result = {
                **{k: v for k, v in result.items() if k not in ("draft", "evidence")},
                "outcome": "blocked",
                "reason": "evidence_changed",
            }
    result["control"] = {
        "version": version,
        "policy": policy_revision,
        "context": "restricted" if result.get("outcome") == "escalate" else "current",
        "recovery": {
            "no_source": "publish_then_retry",
            "multiple_sources": "resolve_conflict_then_retry",
            "topic_mismatch": "check_scope",
            "unsafe_source": "quarantine_source",
            "multi_turn": "reconcile_history",
            "encoder_unavailable": "manual_only",
            "evidence_changed": "refresh_analysis",
        }.get(
            str(result.get("reason")),
            "stop_for_review" if result.get("outcome") != "proposed" else "verify_before_use",
        ),
        "next": {
            "proposed": "review_evidence",
            "escalate": "supervisor",
            "uncertain": "check_facts",
            "blocked": "correct_evidence",
        }.get(result.get("outcome", ""), "manual"),
    }
    run = db.scalar(
        text("""
        INSERT INTO ai_runs(ticket_id,ticket_version,actor_id,provider,model,prompt_version,policy_version,result,elapsed_ms)
        VALUES (:tid,:version,:uid,:provider,:model,'triage-v1',:policy,:result,:ms) RETURNING id
    """),
        dict(
            tid=tid,
            version=version,
            uid=actor.id,
            provider=name or provider.name,
            policy=policy_revision,
            model=model or ("e5-small-onnx" if result.get("semantic") else provider.model),
            result=Jsonb(result),
            ms=int((time.monotonic() - started) * 1000),
        ),
    )
    if result["outcome"] == "escalate":
        # Analysis can require a supervisor, but it can never record human clearance.
        db.execute(
            text("""
            UPDATE tickets SET triage_state='referred'
            WHERE id=:tid AND version=:version AND triage_state IN ('pending','checked')
        """),
            dict(tid=tid, version=version),
        )
    audit(db, actor.id, "triage", f"ticket/{tid}/run/{run}", result["outcome"])
    return {"run_id": run, "ticket_version": version, **result}


async def review_once(provider: Provider, request: ReviewRequest, remaining: float) -> str:
    return await asyncio.wait_for(provider.review(request), timeout=remaining)


@router.post("/{tid}/analysis-jobs", status_code=202)
def request_analysis(tid: int, data: Analyze, actor: Actor, db: DB) -> Record:
    item = ticket(db, actor, tid, data.version)
    if item["status"] in {"CLOSED", "RESOLVED"}:
        raise HTTPException(409, "Closed ticket")
    version = reviewer(db, actor.id)["auth_version"]
    row = (
        db.execute(
            text("""
        INSERT INTO analysis_jobs(ticket_id,ticket_version,requester,auth_version)
        VALUES (:tid,:version,:uid,:auth)
        ON CONFLICT(ticket_id,ticket_version) DO UPDATE SET ticket_id=excluded.ticket_id
        RETURNING id,state,run_id
    """),
            dict(tid=tid, version=data.version, uid=actor.id, auth=version),
        )
        .mappings()
        .one()
    )
    audit(db, actor.id, "analysis.queue", f"ticket/{tid}/job/{row['id']}")
    return dict(row)


@router.get("/{tid}/analysis-jobs")
def jobs(tid: int, actor: Actor, db: DB) -> list[Record]:
    ticket(db, actor, tid)
    return [
        dict(row)
        for row in db.execute(
            text("""
        SELECT id,ticket_version,state,attempts,run_id FROM analysis_jobs WHERE ticket_id=:tid ORDER BY id DESC LIMIT 20
    """),
            dict(tid=tid),
        ).mappings()
    ]
