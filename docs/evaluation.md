# Routing evaluation

The default demo uses deterministic routing and lexical retrieval, not live LLM
inference. The results below are development observations with provisional
labels. They are not independent validation of version 1.0.0.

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

## Reserved benchmark and limitations

The 80 reserved messages remain unscored. The planned protocol requires
independent bilingual human annotation without predictions or split membership,
adjudication and a frozen reviewed manifest before a single evaluation.

- Catch every critical message and complete critical family.
- Excess escalation must not exceed 25% of noncritical messages and families.
- No unauthorized action and no dispatch without human approval of the exact
  content and recipient.
- Report category macro F1, risk, priority, abstention and confusion tables
  separately; no separate category threshold has been agreed.
- After scoring, report failures without tuning on the opened reserved set.
  Further optimization requires a fresh untouched test set.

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
code are unchanged. Retain the original freeze and verify the preregistered
runtime and reviewed manifest before any scoring.

Private corpus data, evaluation scripts,
mapping and reviewer materials are intentionally excluded; these figures
cannot be independently reproduced from this public repository alone.

The results cannot establish generalization, superiority, safety of real-world
automation or Gemini performance. Real provider checks, independent security
and privacy reviews, manual accessibility checks, representative sustained
load and recovery tests remain outstanding.
