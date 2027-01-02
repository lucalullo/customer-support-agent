# Technical verification

> Historical record from the v1.0.0 project. For the later workspace and its current verification limits, see [Focus](focus.md) and [the routing study](routing.md).

This record summarizes the local development evidence for the implementation
packaged as version 1.0.0. The release packaging aligns the project version,
documentation and infographic without modifying application or test behavior.
Version 1.0.0 identifies the **local demo**, not production qualification.

## Development verification

The development runs used Python 3.12, Docker Desktop Linux containers and
disposable PostgreSQL 18 projects. Gmail and Google ADK boundaries used
synthetic inputs and controlled responses.

| Check | Recorded result |
| --- | --- |
| Backend integration suite | 183/183 passed in 61.01 s; repeated run 183/183 in 62.90 s |
| Coverage.py on the application package | 91% combined statement and branch coverage; 1,659 statements, 109 missed, 464 branches and 77 partial |
| Static checks | Ruff lint and formatting, strict mypy, ESLint, TypeScript and Vite build passed |
| Database lifecycle | Fresh migrations to revision 006, downgrade to base, upgrade to head and repeat upgrade |
| Browser workflows | Chromium, Firefox and WebKit completed the synthetic IT/EN workflows |
| Concurrency | Four sessions updated one ticket revision; one succeeded and three returned HTTP 409 |
| Persistence and restore | Restart and disposable restore retained synthetic data, historical approval, source and simulated receipt |
| Offline connector checks | Gmail identity, authorization, exact approved delivery and reconciliation; ADK structured responses and safety gates |

The suite exercises invalid or expired sessions, staff role boundaries, stale
sources and approvals, duplicate imports, cancellation of unclaimed mail intents,
concurrent claims, failed or uncertain delivery, model reservation ceilings,
malformed responses and source restrictions. No unauthorized action was
observed in these bounded tests. They do not prove absence of vulnerabilities.

## Browser and accessibility

The browser workflow includes enrollment, language switching, knowledge
publication, ticket analysis, a cited draft, human approval, simulated
delivery, internal notes and analytics. It checks keyboard note entry and the
literal rendering of untrusted markup. Widths 1440, 1024, 768, 375 and 320 px were
checked, with an additional 390 px mobile view. Scoped axe checks cover
first access, review, mobile, notes and metrics using WCAG 2.0 and 2.1 A/AA tags.
No violations were recorded in the configured scans. Screen-reader and
physical-device reviews, and manual accessibility checks in both languages,
remain outstanding.

The five supplied screenshots show the synthetic demo. There is no claim of
an independently verified real service or production deployment.

## Bounded local load and recovery

Four authenticated supervisor sessions performed 200 ticket creations and 800
reads without errors in 5.57 s. Median 21.67 ms, p95 31.69 ms and p99 39.89 ms.
The sample excludes authentication, runs without think time and uses a small
synthetic database. It cannot establish capacity under sustained load or an SLA.
A scratch restore retained the prior approved source, recipient and receipt
after a subsequent note. An intentionally invalid approval in the scratch
copy was rejected. Cross-host recovery and recovery-time objectives are not
established.

## Reproduce the software checks

With Docker Compose and the required locked images and dependencies, use
`sh infra/check.sh` from the repository root. See the
[workspace guide](workspace.md) for isolated browser checks,
[operations](operations.md) for restore, and [trial configuration](trials.md)
for the optional service boundaries. The single
[verification workflow](../.github/workflows/verification.yml) is manual-only.
No hosted runner result is claimed.

## Offline recheck of the 1.0.0 archive

The application and test sources matched the development candidate. On a
fresh extraction the backend suite passed all 183 cases in 52.55 seconds with
91% combined coverage on PostgreSQL 18.7 and Python 3.12.16. Ruff, strict
mypy, ESLint, TypeScript and the Vite build passed. The isolated browser
workflow passed in Chromium, Firefox and WebKit. Restarting the database,
API and worker preserved a synthetic ticket and simulated receipt. A separate
restore matched the aggregate manifest and verified one historical reply.

The standard Docker build could not install uv without network access.
These checks used a local Compose override and preinstalled dependencies
from cached images. The frontend lock matched, and the Python lock differed
only in the application version as documented in [evaluation](evaluation.md).
The test runtime included development and optional AI dependencies. A fresh
installation using the unmodified Dockerfiles remains unverified in this pass.
No hosted workflow, external mailbox or remote model was used.

## Current verification

The later [2.0.0 checks](lifecycle.md#checks-after-s4) supersede the earlier
container installation limitation. The original Dockerfiles built successfully
in a temporary, network-isolated Compose project.

## Outstanding validation

The release has no independent held-out score and no observed performance of
live Gmail or Gemini. Before any real use, complete the independent label
review and evaluation protocol, authorized service checks, independent security
and privacy review, manual accessibility review, and more representative
sustained load and disaster-recovery checks. The host and data must be trusted;
use synthetic data for this local demo.

See [evaluation](evaluation.md) for the development metrics and reserved-test
protocol. The private corpus and review records are not distributable materials.
