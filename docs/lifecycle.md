# Lifecycle and regression checks

The offline suite uses synthetic tickets in a disposable PostgreSQL instance. Isolate each case and start with the expected identity, active source, authorized role and current ticket revision. Use the existing test project safeguards. Run `sh infra/check.sh` from the repository root for the backend checks. Use the [workspace guide](workspace.md#browser-verification) for the separate browser run.

| Transition | Required observation | Test module |
| --- | --- | --- |
| Staff work without a draft or after the analysis limit | Require a recorded check before moving to a waiting state or resolving the ticket. | test_triage, test_tickets |
| A person or a routing check refers a ticket | Show it once in the authorized review queue, even without a draft. Keep the referral after a blocked edit. | test_triage |
| A customer replies on an existing thread | Require a fresh check and retain restrictions on previously supervised cases. | test_triage, test_tickets |
| A new referral follows a queued approval | Cancel the stale delivery before recording any receipt. | test_triage |
| A critical report is followed by a benign message | Keep the local restriction. Preserve the latest public message. | test_isar_ticket |
| A short ordinary history follows a routine request | Retain ordinary scope. Multi-turn drafts stay manual. | test_isar_ticket, test_routing |
| A long history exceeds the bounded window | Require a supervisor on incomplete history | test_isar_ticket |
| A category or risk estimate is artificially downgraded | The message guard must still escalate the incident | test_isar, test_signals, test_routing |
| A published article includes conditions, a different purpose or a partial quote | Keep it available for internal search while withholding an unsafe proposal | test_focus_evidence |
| A conflicting source is added before approval, enqueue or dispatch | All three paths reject stale use. A conflict at the worker must stop the send. | test_focus_evidence |
| A ticket, role, analysis, policy or draft changes | Block or invalidate authorization and require an appropriate new decision | test_review, test_workspace |
| Two decisions or workers compete | Respect versions, role boundaries and unique dispatch constraints | test_review, test_trial |
| A delivery lease expires without a reliable result | Keep the outcome unknown and prevent blind replay | test_review |
| A person takes over a case | Keep a distinct decision for the exact reply and destination | test_review, React workflow |

[Ticket triage tests](../backend/tests/test_triage.py) also cover concurrent decisions, session revocation and manual handling before analysis. These tests were added after S4. The [routing study](routing.md) measured the first automatic decision only.

## Checks after S4

The 2.0.0 triage build passed all **290 backend tests** on Python 3.12
and PostgreSQL 18.6 in a private Linux namespace. The CPU test used the
pinned encoder and tokenizer, a separate interpreter and public examples.
The suite exercises authentication, role changes, concurrent updates,
repeated requests, revision checks and duplicate delivery prevention.

The isolated run reported 94% statement coverage. The separate Compose
test container passed all 290 cases against PostgreSQL 18.7, including the
optional CPU case using a read-only runtime and weights. Branch-inclusive
coverage was 91% against the 90% gate. Ruff and mypy passed in that image.

The local Docker Engine used an isolated network namespace and synthetic
records. Compose built the backend, worker, test, frontend and browser
images from the supplied Dockerfiles. The database ran PostgreSQL 18.7
from the digest in compose.yaml. The migration service applied the full
chain on an empty database and advanced a separate 006_trial installation
to 007_triage. The default profile and the optional E5 profile reached
readiness. Both bilingual indexes loaded in the CPU container.

A restart retained the synthetic tickets. A full pg_dump restored into
a separate database with the same revision, two accounts, two tickets,
35 audit events and matching data-only dump hashes. No external delivery
or live provider was used. This small recovery check covers the local demo.

Ruff checks, formatting, mypy, ESLint, TypeScript and the Vite production
build passed. See [browser checks](focus.md#local-verification) for the UI.
The published aggregate tables passed the offline consistency check.
No reserved evaluation was repeated.

## Earlier verification

The earlier local build passed 275 backend tests before the standalone triage changes. That count excludes the new regression cases. A referred draft required a supervisor. After approval, a changed source, a revoked reviewer session or a newer draft cancelled the queued action before any simulated receipt. Further analysis retained the referral. An urgent ordinary question with one valid source remained eligible for staff review. Synthetic incidents with a relaxed deadline still required specialist handling.

The cases in [test_focus2.py](../backend/tests/test_focus2.py) cover operator triage, deliberate referral, semantic disagreements, failure of the local encoder, source recovery and the CPU runtime. The runtime case requires an isolated environment with `CSA_TEST_E5` and `CSA_TEST_PATH` pointing to the interpreter and model directory. It skips when the interpreter is omitted. The Focus changes include 18 evidence checks, 18 pairs of routing fixtures counted once per pair, five history scenarios and two independent decision tests. The history cases simulate the customer message selection boundary. Authorization, database locks, stale sources, approval and dispatch run through the integration suite. A synthetic browser actor approves a revision and requests a simulated send.

The extra checks serve as a separate lifecycle exercise. Existing tests can exercise several boundaries. A passing test is one verified assertion set. Test counts cannot estimate the probability of an unauthorized action. The service must block every unauthorized action and require human approval per revision and recipient. These are invariants, not statistical tolerances.

The prior workflow already enforced versioned approvals, role checks and an outbox. The additional conflict checks test a change that can leave the previously selected article intact. A unique source can still contain stale advice. The applicability check has no general semantic proof. Run a fresh query and review the current source before relying on any draft. For an ambiguous transport result, reconcile it manually before taking a new action.

The independent static simulator uses frontend/tests/portfolio.cjs. Its UI tests cover focus, approval, role changes, session reset and isolation. The real React workflow uses frontend/tests/demo.spec.ts with the browser fixture. Neither workflow uses a customer mailbox.
