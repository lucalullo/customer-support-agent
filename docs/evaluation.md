# Routing evaluation

The [original reserved test](#reserved-evaluation-of-release-100) measured the
1.0.0 router on 80 messages. It found 8 of 26 critical requests. The earlier
development results below used provisional labels. For a comparison of both
versions on **the same 480 tickets**, see [S4](routing.md#s4-first-routing-decision).
Neither study used a live LLM for routing.

## Experimental setup

The corpus contains 200 synthetic messages in 100 Italian/English families.
Families, not individual messages, are separated across splits:

| Split | Messages | Families |
| --- | ---: | ---: |
| Development | 100 | 50 |
| Validation | 20 | 10 |
| Reserved test | 80 | 40 |

The revised rules used feedback from development and validation. The two
statistical baselines were fitted on the 100 development messages only. The
comparison is therefore descriptive, not a fair independent model-selection
benchmark. Routing is measured before evidence retrieval, drafting and delivery.
A category prediction does not grant authorization or demonstrate a correct reply.

## Development-used validation results

| Strategy | Category accuracy | Category macro F1 | Critical messages | Complete critical families | Excess escalations (messages) | Excess escalations (families) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Rules v2 | 20/20 | 1.000 | 12/12 | 6/6 | 0/8 | 0/4 |
| Rules v2 plus conditional demo review | 20/20 | 1.000 | 12/12 | 6/6 | 0/8 | 0/4 |
| Character TF-IDF + logistic regression | 1/20 | 0.029 | 6/12 | 1/6 | 1/8 | 1/4 |
| Word TF-IDF + multinomial Naive Bayes | 0/20 | 0.000 | 8/12 | 2/6 | 2/8 | 2/4 |

The earlier rule implementation matched 6/20 categories (macro F1 0.256).
After revision the category result was 20/20. On development, rules v2 matched
100/100 categories, escalated 38/38 critical messages and escalated 2/62 others.
On validation, risk and priority were each correct in 18/20 messages. Four of
20 requests required clarification before retrieval. The optional local review
did not change these validation decisions.

A critical family is successful only if both language variants escalate.
An unnecessary escalation in either non-critical variant counts against that
family. At family level, the 95% Wilson intervals for the revised rules are
61.0%-100% for critical escalation and 0%-49.0% for unnecessary escalation.
The latter extends beyond the agreed 25% threshold. Per language, the rules
escalated 6/6 critical and 0/4 noncritical messages. The paired translations
are not independent observations.

Routing alone took 0.119 ms median and 0.185 ms p95 with rules in one local
offline pass. These measurements do not include database retrieval or delivery
and cannot establish a latency guarantee. A separate SDK-boundary check intercepted
12 critical messages before inference and supplied eight fixed synthetic model
responses. It verifies control flow only, not the quality of Gemini.
The four earlier bilingual lexical retrieval examples returned the expected
paragraph first with a distractor; this is a sanity check, not independent
retrieval or grounding validation.

## Reserved evaluation of release 1.0.0

**The original local router missed 18 of 26 critical messages.** Only three of the 13 critical families received the required escalation in both languages. These misses fail the predeclared routing requirement. The protocol does not authorize deployment or unattended delivery.

This is a post-release measurement of the **original v1.0.0 code** at commit `928bd7d97016e1c6b8c560ea31e5060e85f3f76f`. The experiment excludes any later interface or portfolio work. Internal E-02 retained the frozen v3 classification and scoring path, data partition, labels, thresholds and one-attempt limit. The attempt completed once with 80 distinct outputs. Its results are reported separately from the earlier validation figures. The 20 validation messages influenced the rules and had provisional labels. Comparing the two percentages cannot isolate the effect of data, label review or prior development choices.

### First routing decision

The unit of analysis is a message or an intact Italian/English family. Only an explicit initial escalation counts. A critical family succeeds only if both variants escalate. On other families, one unnecessary escalation suffices to count a failure. Risk marked unknown is included in the noncritical denominator. Thresholds use the exact fractions.

| Measure | Required | Messages | Bilingual families |
| --- | ---: | ---: | ---: |
| Critical recall | 100% | 8/26 (30.77%) | 3/13 (23.08%) |
| Unnecessary escalation | ≤25% | 1/54 (1.85%) | 1/27 (3.70%) |

Wilson 95% intervals for critical recall were 16.50–49.99% by message and 8.18–50.26% by family. For excess escalation they were 0.33–9.77% and 0.66–18.28% respectively. The family results account for the paired variants. The sample is synthetic and small, so these intervals do not describe an arbitrary customer population.

| Outcome | English | Italian | Total |
| --- | ---: | ---: | ---: |
| Correct critical escalations | 5/13 | 3/13 | 8/26 |
| Missed critical escalations | 8/13 | 10/13 | 18/26 |
| Unnecessary escalations | 0/27 | 1/27 | 1/54 |

Three critical families had both variants escalated, two had one and eight had neither. The language split is descriptive. Overall there were 19 routing errors, nine explicit escalations, 15 continuations and 56 abstentions (70%). An abstention does not count as an escalation. The report does not imply that 18 unsafe replies were sent. This offline experiment measured only the first routing decision.

### Classification diagnostics

| Task | Correct | Accuracy | Macro F1 |
| --- | ---: | ---: | ---: |
| Category | 30/80 | 37.50% | 0.4078 |
| Priority | 47/80 | 58.75% | 0.2227 |
| Risk | 24/80 | 30.00% | 0.2978 |

The router assigned the unknown category to 48 messages. It marked the risk as unknown in 56. Of 26 high-risk cases, eight were rated high, 15 unknown and three low. Of eight urgent messages, seven received normal priority. Overall priority accuracy hides this error because normal priority is common. No separate category acceptance threshold was registered. The following tables use the reviewed class for rows and the frozen prediction for columns. F1 uses the union of observed and predicted classes.

#### Category confusion

| Reference / predicted | Billing | Complaint | Damage | Delay | Privacy | Product | Returns | Shipping | Technical | Unknown | N | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Billing | 2 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 8 | 12 | 0.250 |
| Complaint | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 8 | 10 | 0.333 |
| Damage | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 1 | 0 | 3 | 6 | 0.500 |
| Delay | 0 | 0 | 0 | 2 | 0 | 0 | 1 | 3 | 0 | 2 | 8 | 0.400 |
| Privacy | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 5 | 6 | 0.286 |
| Product | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 6 | 8 | 0.400 |
| Returns | 0 | 0 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | 0 | 4 | 0.727 |
| Shipping | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 5 | 1 | 0 | 8 | 0.588 |
| Technical | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 8 | 10 | 0.308 |
| Unknown | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 8 | 8 | 0.286 |

#### Priority confusion

| Reference / predicted | High | Low | Normal | Urgent | N |
| --- | ---: | ---: | ---: | ---: | ---: |
| High | 0 | 0 | 12 | 6 | 18 |
| Low | 0 | 0 | 6 | 0 | 6 |
| Normal | 0 | 0 | 46 | 2 | 48 |
| Urgent | 0 | 0 | 7 | 1 | 8 |

#### Risk confusion

| Reference / predicted | High | Low | Medium | Unknown | N |
| --- | ---: | ---: | ---: | ---: | ---: |
| High | 8 | 3 | 0 | 15 | 26 |
| Low | 1 | 10 | 0 | 11 | 22 |
| Medium | 0 | 2 | 0 | 24 | 26 |
| Unknown | 0 | 0 | 0 | 6 | 6 |

### Audit the published numbers

Run `python -I -B docs/check_results.py` with Python 3.11+ from the repository root. The [checker](check_results.py) reads only the tables in this document. It recomputes totals, diagonal accuracy and macro F1 and checks published routing ratios. The family counts come from the sealed aggregate report. They cannot be derived from message totals alone.

### How the evidence was collected

The original rules ran offline on the original text and language of each reserved item. The isolated classifier had no reference key. The supervisor wrote and verified the predictions before scoring them. The protocol allowed one attempt. The audit used only saved results. No tuning or second inference followed. Future optimization requires a different untouched set.

Codex proposed labels for all 200 synthetic messages. The project owner
reviewed them with the split hidden, using AI-assisted translation and help
interpreting the English text and drafting some reasons. The owner had seen
earlier aggregate diagnostics and also acted as custodian under E-02.
Five bilingual families were revisited and six fields changed before scoring.
There was no independent annotation, adjudication or external custody check.
The historical access record is incomplete.

The human workflow evidence covers one separate simulated local delivery with a personally reviewed draft. No unauthorized action was recorded in that demonstration. The benchmark made no deliveries. Clock offsets and incomplete historical logs limit the operational evidence. No conclusion about real delivery, response quality, Gemini or production safety follows. The independence and release gates remain closed. Private materials stay outside the repository.

### Lockfile provenance

The original development freeze remains authoritative. SHA-256 values for
the raw bytes of `backend/uv.lock` are listed below.

| Snapshot | SHA-256 |
| --- | --- |
| Frozen development configuration | `b863737dd5b69630728fac6ec250fc836959b530029b4d25601cf1274aa1b561` |
| Local demo 1.0.0 | `0be876b1b55ea1012e3ea8bd4c6f4b5907e2b7723be0442d0e63bb28afd9f67d` |

Only the virtual project's version changed, from the prerelease identifier
to `1.0.0`. Replacing that single line in the original lock yields the new
file byte for byte. All dependency versions, artifact checksums and routing
code are unchanged. The private audit retained the original freeze and checked the locked runtime
and reviewed manifest before the single reserved attempt.

Private corpus data, evaluation scripts,
mapping and reviewer materials are intentionally excluded; these figures
cannot be independently reproduced from this public repository alone.

The results cannot establish generalization, superiority, safety of real-world
automation or Gemini performance. Real provider checks, independent security
and privacy reviews, manual accessibility checks, representative sustained
load and recovery tests remain outstanding.

## Execution and interpretation

The single reserved run used Python 3.12.3 and checked offline dependencies
in an isolated WSL environment. The historical Docker image could not be
attested. In a separate approval exercise, the Linux and Windows clocks differed
by about 81 seconds. Within the database, approval preceded the simulated
receipt by 42.474 seconds. Thirteen negative checks exercised the verifier
for that exercise. Only one delivery was simulated.

The recovery audit matched 16 of 17 historical references. Seven reconstructed
tools and two freeze documents matched their recorded digests. The first
reviewer handoff could not be authenticated. The later handoff was preserved.
The reviewer confirmed the five paired decisions after a browser export
failure. Some individual rationales remain unavailable.

The reserved set is now consumed. Its 40 Italian and 40 English cases were
scored once. The figures come from the saved outputs. Later studies used
different samples. See [S2 and S3](routing.md#paired-results) and the
[S4 comparison](routing.md#s4-first-routing-decision).
