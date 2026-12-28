# Customer Support Agent

An educational Google ADK workflow for customer-support email triage, with human-in-the-loop (HITL) escalation for sensitive requests.

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white) ![Google ADK](https://img.shields.io/badge/Google%20ADK-4285F4) ![Gemini](https://img.shields.io/badge/Gemini-8E75B2)

[Course](https://www.kaggle.com/competitions/5-day-ai-agents-intensive-vibecoding-course-with-google) · [Kaggle writeup](https://www.kaggle.com/competitions/vibecoding-agents-capstone-project/writeups/support-agent) · [Video demonstration](https://www.youtube.com/watch?v=7j_QI4WMEJs)

[![Workflow diagram: Gemini classifies an email as normal or critical, with a template response for normal requests and a suspended ADK review for critical requests. The reconstruction was verified with mocked model responses.](project-infographic.png)](project-infographic.png)

## Overview

Can sensitive customer-support emails be routed to a human reviewer while routine inquiries follow a simpler automated path?

The original project was developed with Google Antigravity for the **5-Day AI Agents: Intensive Vibe Coding Course With Google**, held from June 15 to June 19, 2026. It was submitted on June 20, 2026 to the AI Agents: Intensive Vibe Coding Capstone Project, in the Agents for Business track.

The original GitHub export contained the course scaffold, dependency lock, documentation and local simulation, but not the implementation in `app/`. The current implementation reconstructs the documented workflow from those materials. It is not a recovered copy of the original source or a new capstone submission.

## Architecture

The agent uses an ADK graph workflow with two main components:

- **`analyst_agent`**: a single-turn Gemini LLM agent prompted to return `NORMALE` for routine requests or `CRITICO` for anger, legal threats or refund requests.
- **`process_email`**: an ADK workflow node that invokes the analyst, routes the result, and handles suspension and resumption.

| Classification | Workflow behavior |
| --- | --- |
| `NORMALE` | Return a predefined courtesy response. |
| `CRITICO` | Yield `RequestInput` with ID `escalation_review`, then wait for a supervisor decision. |

The reconstruction also routes unexpected model output to human review. ADK resumability replays the prior classification when the workflow resumes in the same session. A recognized supervisor decision is reported as a simulated final outcome; an invalid decision does not authorize or close the case. No messages are sent to customers, no refunds are issued, and no external action is executed.

The original Gemini model identifier was not recoverable. The implementation uses a configurable `GEMINI_MODEL` variable, with `gemini-2.5-flash` as an example default. The precise courtesy-response text is also a reconstruction.

## Local verification

The original capstone described an offline mocked simulation of a normal request and a critical request requiring review. The reconstructed project preserves both examples and adds assertions.

The verification uses the actual ADK 2.2.0 workflow, runner, in-memory session service and interrupt events. Only Gemini generation is mocked; no API key or cloud account is required for the tests.

| Scenario | Verified behavior |
| --- | --- |
| Routine email | Returns the courtesy response without interruption. |
| Critical email | Suspends at `escalation_review` and does not complete before a response. |
| Supervisor authorizes or refuses | Resumes with the corresponding simulated result, without repeating the model call. |
| Unexpected classification | Requests human review. |
| Invalid supervisor decision | Does not authorize or close the case. |
| Empty message | Requests a valid email without calling the model. |

The reconstructed source passed **18 automated tests** (11 unit cases and 7 ADK integration cases) on Python 3.12.16 with the original lock file, Google ADK 2.2.0 and Google GenAI 2.8.0. The two-scenario demonstration also completed successfully. ADK marks resumability as experimental in this version and emits dependency deprecation warnings. These checks do not measure Gemini classification reliability or demonstrate production safety.

## Getting started

### Requirements

Python 3.11–3.13 and [uv](https://docs.astral.sh/uv/). The original course lock file is retained; Python 3.12.16 was used for the reconstruction checks.

Clone the repository and synchronize the locked environment:

```bash
git clone https://github.com/lucalullo/customer-support-agent.git
cd customer-support-agent
uv sync --frozen
```

Run the offline demonstration and automated tests:

```bash
uv run --frozen python test_local_support.py
uv run --frozen pytest -q
```

### Optional live Gemini experiment

For interactive testing on your own machine, copy `.env.example` to `app/.env`, set your own Google API key, and select a Gemini model available to your account. Keep credentials outside version control. Start ADK's built-in local developer interface:

```bash
uv run --frozen adk web --host 127.0.0.1
```

Select `app` in the interface. Use synthetic emails only. This optional live path requires network access and may incur API charges; it was not exercised during the offline verification. There is no custom frontend: the original materials did not establish its implementation, so the reconstructed package declares only `app/`.

## Repository structure

```text
customer-support-agent/
├── app/
│   ├── __init__.py
│   └── agent.py
├── tests/
│   ├── integration/
│   │   └── test_workflow.py
│   └── unit/
│       └── test_logic.py
├── archive/
│   ├── README.md
│   ├── README.original.md
│   ├── deployment_metadata.original.json
│   └── test_local_support.original.py.txt
├── .env.example
├── .gitignore
├── agents-cli-manifest.yaml
├── GEMINI.md
├── project-infographic.png
├── pyproject.toml
├── README.md
├── test_local_support.py
└── uv.lock
```

The original Agents CLI manifest, course development guide and lock file are preserved. The packaging configuration is aligned with the reconstructed Python source. The original demonstration script, README and deployment record are retained separately in [archive/](archive/README.md); the historical deployment record is not an active configuration and no new deployment was performed.

## Limitations

- This is a course capstone and reconstructed demonstration, not a production support application.
- The binary prompt-based classifier can misclassify messages, including adversarial instructions or requests outside the two categories. No labeled email benchmark or real Gemini evaluation was conducted here.
- The workflow uses in-memory sessions for local verification; continuity across process restarts, user authentication and authorization have not been established.
- The simulated supervisor decision does not trigger a refund, legal commitment, external email or ticketing operation.
- No response-time improvement, data-loss prevention or production security claim is established by the mocked tests.
- The exact original source, model revision and deployment behavior cannot be independently recovered from the provided files.

## Related projects

- [Building AI Agent](https://github.com/lucalullo/building-ai-agent)
- [Building Supervised AI Agents](https://github.com/lucalullo/building-supervised-ai-agents)

## License

No repository-level software license was included in the original capstone repository. The original [Kaggle writeup](https://www.kaggle.com/competitions/vibecoding-agents-capstone-project/writeups/support-agent) is identified as CC BY 4.0; this is not a declaration of a license for the repository code. Third-party dependencies and course material remain subject to their own terms.

## Author

Created by [Luca Lullo](https://github.com/lucalullo) as a Google/Kaggle course capstone using Google Antigravity. The missing implementation was reconstructed with AI-assisted development and checked with local mocked tests.

[Portfolio](https://www.lucalullo.dev/) · [Kaggle](https://www.kaggle.com/lucalullo)
