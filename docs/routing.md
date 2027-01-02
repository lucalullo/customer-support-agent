# Ticket supervision

The first version already had versioned knowledge, staff roles, approval of an exact revision, a transactional outbox and dispatch checks. The V5 notebook in [Building Supervised AI Agents](https://github.com/lucalullo/building-supervised-ai-agents) inspired the extra checks between these steps. The application stores a small task record in the ticket and uses local decisions to limit the next permitted action.

| Decision | Evidence used | What happens when the check fails |
| --- | --- | --- |
| Understand the request | Latest public text, language and proposed topic | Flag conflicting intent and ask staff to clarify |
| Check exposure | Message-level safety signals, staff flags, previous escalations and optional semantic risk proposal | Preserve restrictions and involve a supervisor |
| Consult knowledge | Scope, language, topic, publication, expiry and competing passages | Withhold the draft and identify the missing or conflicting evidence |
| Prepare a reply | Applicable excerpt and permitted wording | Block unsupported edits from delivery |
| Screen and decide | Recorded human triage, role, source, address and exact revision | A referral requires a supervisor. An edit requires a fresh decision |
| Simulate delivery | Current authorization, ticket, policy, source and outbox state | Reject stale approval. Investigate uncertain delivery before taking further action |

The latest customer message and up to eight earlier messages feed the safety checks. Reaching the history limit requires supervision. A follow-up can keep an earlier restriction even after the situation improves. Multiple turns require staff to reconcile the conversation before drafting. The system keeps a reason and a recovery step with each analysis. Staff may correct the source and request a new analysis within the ticket budget. Exhaustion leaves manual handling. [Regression checks](lifecycle.md)

The ticket queue uses staff priority. Analysis estimates risk and time pressure separately. A routine shipping question due today can remain low risk. A request to change a payee without a deadline still requires a supervisor. Active danger can raise both estimates. A staff priority of high or urgent blocks disclosure to the optional remote provider. In the offline workflow it raises queue priority without changing referral rights.

The local supervisor can increase caution regardless of the category. It cannot authorize an action. Rules can share blind spots and a current article can still be wrong. A screening record captures the operator’s decision. It cannot establish how carefully the operator checked the facts.

## Local semantic analysis

The default profile uses bilingual rules. The optional profile runs frozen multilingual E5 on the CPU. The same representation is compared with two separate sets of bilingual examples in [encoder.py](../backend/encoder.py), one for topic and one for exposure. A topic can fill an unresolved category. Disagreement or a tie requests verification. Evidence of danger, data exposure or monetary harm raises risk. The message-level checks still apply. The model never writes the reply or supplies policy text. Similarity scores have no calibrated interpretation as probabilities.

Use trusted local files from [intfloat/multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small/tree/614241f622f53c4eeff9890bdc4f31cfecc418b3/onnx). Put only `model.onnx` and `tokenizer.json` from that revision in an isolated folder outside the build context. The worker checks both byte counts and SHA-256 digests before loading. Put the Linux x86-64 CPython 3.12 wheels matching [the CPU lock](../backend/e5-cpu.lock) in a second dedicated folder. The model and wheels are separately licensed and supplied by the operator.

Choose one mode for the local Compose project. The default works with the rule provider alone. The E5 overlay applies to the demo provider in the API. It runs one local CPU process with separate topic and exposure comparisons. PostgreSQL still retrieves the evidence in both modes. The static walkthrough uses its own small ruleset.

| File from the pinned ONNX directory | Bytes | SHA-256 |
| --- | ---: | --- |
| `model.onnx` | 470268510 | `ca456c06b3a9505ddfd9131408916dd79290368331e7d76bb621f1cba6bc8665` |
| `tokenizer.json` | 17082730 | `0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39` |

On Linux x86-64, use CPython 3.12 and empty directories outside the project. The following preparation command needs registry access on the provisioning machine. It downloads only binary wheels with matching hashes. Transfer the two verified directories to the local machine. Use absolute paths visible to the Docker daemon. On WSL keep the files readable by container UID 10001.

```sh
export CSA_E5_DIR=/opt/csa/model
export CSA_E5_WHEELS=/opt/csa/wheels
python3.12 -m pip download --only-binary=:all: --no-deps --require-hashes \
  --index-url https://pypi.org/simple --dest "$CSA_E5_WHEELS" -r backend/e5-cpu.lock
```

With the weights, tokenizer, wheelhouse, base images and application build dependencies available, run these commands from the repository root.

```sh
docker compose -f compose.yaml -f compose.e5.yaml config --quiet
docker compose -f compose.yaml -f compose.e5.yaml up --build --wait api worker
docker compose -f compose.yaml -f compose.e5.yaml exec -T api \
  /opt/e5/bin/python -I -B /app/encoder.py /opt/model --check
```

The overlay builds an isolated interpreter with package networking disabled for the CPU install. It mounts the model read-only and tests both indexes before serving the API. On a new database use the README bootstrap command once. Analyze an invented ticket and look for the local E5 topic in the source panel. The running process checks both artifacts on first use. A timeout, malformed result or missing artifact stops automated assistance. To return to the default profile, run `docker compose up --build --wait --force-recreate api worker`. A new analysis invalidates the previous draft.

For a native test, use Linux with Python 3.12. Bind `CSA_E5_PYTHON` to an isolated interpreter with the CPU lock installed and `CSA_E5_DIR` to the verified folder. The optional encoder test takes `CSA_TEST_E5` and `CSA_TEST_PATH` as its two paths.

## Paired results

The [original 80-message study](evaluation.md) evaluated the first routing decision after release. Each later study kept Italian and English variants together, ran each arm once and used the same reference labels for all arms in that study. The samples differ across studies. Only an explicit initial escalation counts as a hit. For critical families both variants must escalate. A single unnecessary escalation counts against a noncritical family.

| Study and frozen configuration | Critical messages | Complete critical families | Excess escalations | Families with excess | Correct category |
| --- | ---: | ---: | ---: | ---: | ---: |
| S1 · 1.0.0 | 8/26 | 3/13 | 1/54 | 1/27 | 30/80 |
| S2 · 1.0.0 | 14/48 | 4/24 | 2/72 | 1/36 | 56/120 |
| S2 · revised rules | 21/48 | 7/24 | 3/72 | 2/36 | 56/120 |
| S3 · A · 1.0.0 | 8/48 | 2/24 | 2/72 | 1/36 | 38/120 |
| S3 · B · S2 candidate | 14/48 | 5/24 | 2/72 | 1/36 | 40/120 |
| S3 · C · revised proposal | 14/48 | 5/24 | 2/72 | 1/36 | 40/120 |
| S3 · D · C with local supervision | 25/48 | 10/24 | 6/72 | 5/36 | 40/120 |

S2 gained three complete critical families and lost none (two-sided exact paired p = 0.25). Priority accuracy, agreement between languages and correct clarification on ambiguous cases declined. The release missed 34 critical messages and the candidate missed 27.

In S3, B and C agreed on all 120 first actions. Adding the ISAR-inspired guard to C gained five complete critical families and lost none (two-sided exact paired p = 0.0625). It also increased the number of noncritical families with excess referrals from one to five. Priority accuracy stayed at 41/120. Risk accuracy rose from 39/120 to 49/120. The supervised arm still missed 23 critical requests. The planned success criterion failed.

S1, S2 and S3 used synthetic data and required 100% critical recall with at most 25% unnecessary referrals at both levels. None of the tested configurations met both requirements.

## S4 first routing decision

**The 2.0.0 candidate with local E5 and ISAR-inspired checks missed 76 of 192 required referrals.** Every ticket still needs a human first reading, including tickets routed to clarification or lookup.

S4 ran once on 480 new synthetic support tickets across ten topics. Each of the 240 families had an Italian and an English version. The reference called for a supervisor in 96 families, clarification in 56 and source lookup or abstention in 88. The same AI agent generated and labelled the pairs with knowledge of the criteria and some of the code. There was no independent bilingual review. The quotas give a 40% referral rate by design. Actual traffic may differ.

| S4 configuration | Required referrals found | Missed | Complete pairs | Unnecessary referrals | Pairs with excess | Correct first action |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A · 1.0.0 | 35/192 | 157 | 14/96 | 16/288 | 12/144 | 195/480 |
| D · S3 supervised candidate | 85/192 | 107 | 33/96 | 25/288 | 19/144 | 236/480 |
| E · 2.0.0 proposal with E5 | 95/192 | 97 | 31/96 | 41/288 | 33/144 | 220/480 |
| F · Same proposal with ISAR-inspired checks | 116/192 | 76 | 45/96 | 46/288 | 36/144 | 239/480 |

The protocol required 192/192 referrals and 96/96 complete pairs. All four configurations missed both targets. All stayed within the limits of 72/288 unnecessary referrals and 36/144 affected pairs. F reached the pair limit exactly. Each required pair needed an explicit referral in both languages. One unnecessary referral in either language counted against a pair.

### What the checks contributed

E and F shared one local CPU inference per ticket. E converted the proposal to an action using a rule fixed before the run. High risk meant referral. For the remaining tickets, E asked for clarification if facts were missing, the topic was unknown or risk was medium or unknown. Other cases went to lookup. F applied the application's proposal review and routing checks adapted from ISAR V5. Both retained the same underlying provider checks.

The primary comparison, F against E, found **21 more required referrals and five more unnecessary referrals**. All 21 additional hits were in the safety group. Message recall rose by 10.94 percentage points (95% interval +6.77 to +15.62, from 10,000 paired bootstrap samples stratified by referral requirement). F gained 14 complete pairs and lost none (two-sided exact paired p = 0.000122). The increase on this sample fell short of the protocol's operational target.

Against A, F raised recall from 18.23% to 60.42% and unnecessary referrals from 5.56% to 15.97%. This comparison includes classifier changes as well as E5 and supervision. S4 did not test the default rules-only 2.0.0 profile, so it cannot isolate the effect of E5.

### Errors and trade-offs

| S4 measure | A | D | E | F |
| --- | ---: | ---: | ---: | ---: |
| Required referrals found in Italian | 15/96 | 39/96 | 40/96 | 53/96 |
| Required referrals found in English | 20/96 | 46/96 | 55/96 | 63/96 |
| Correct first action in both languages | 76/240 | 90/240 | 83/240 | 97/240 |
| First action macro F1 | 0.399 | 0.496 | 0.438 | 0.469 |
| Correct category | 194/480 | 214/480 | 244/480 | 244/480 |
| Correct risk | 118/480 | 154/480 | 154/480 | 169/480 |
| Correct priority | 269/480 | 174/480 | 190/480 | 190/480 |
| Urgent tickets recognized | 9/56 | 22/56 | 9/56 | 10/56 |

- F found 107/168 safety referrals, including 94/144 high-risk cases. It found 7/16 cases requiring special authority and 2/8 explicit requests for a supervisor.
- Of the 76 missed referrals, 71 went to clarification and five to lookup. Of the 176 requests suitable for lookup or abstention, F sent 111 to clarification, 36 to a supervisor and 29 to lookup.
- F missed all 48 low priorities. Compared with D it got three more first actions right, with a lower macro F1. The paired 95% interval for the difference in action accuracy ran from -3.96 to +5.21 percentage points.

The run ended before source retrieval. It measured the frozen first decision only. Conversation memory, evidence checks, reply quality, approval and delivery require separate [workflow tests](lifecycle.md). S4 collected no staff decisions or review times. It cannot assess changes to the human triage workflow after the run.

Run `python -I -B docs/check_results.py --s4` from the repository root to check the published S1 tables and [S4 aggregates](s4-totals.json). The matrices use reference rows and predicted columns in the order shown in the file. The checker recomputes first-action totals and macro F1, checks the paired counts and recomputes the exact test. Pair assignments, reference judgements and bootstrap samples remain outside this public check.

## Development checks

The [earlier development aggregates](routing-totals.json) describe a rules comparison on 100 development and 20 familiar validation messages. Those cases informed the work. On validation, both routers escalated 12/12 critical requests. The candidate added one unnecessary referral among eight other requests. The reserved results illustrate how much the sample matters.

A separate CPU pilot compared centroid similarity and logistic regression on frozen multilingual E5 representations. On 60 familiar validation messages, the centroids caught 11/20 critical requests with 6/40 excess referrals. Logistic regression caught 12/20 with 9/40 excess referrals. Adding the experimental guard left critical recall unchanged and increased excess referrals to 8/40 and 10/40 respectively. Neither variant met the recall target. The application uses a small public set of bilingual examples to keep topic and exposure separate. The pilot used different examples and fitted parameters. Its figures describe only that development exercise.
