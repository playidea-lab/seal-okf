---
type: Attested Computation
title: LLM numeric-answer acceptance (seal-llm-qa)
description: The score a sealed model achieved on a single-use test paper, computed by the examiner's server against escrowed labels. The contract is pinned to a ledger before the paper is revealed.
tags: [acceptance, llm, attested, seal]
runtime: seal
parameters:
  - { name: project, type: string, required: true }
  - { name: release, type: string, required: true }
  - { name: model_artifacts, type: path, required: true }
executor:
  resource: /skills/run-with-seal.md
  receipt: [cert_id, cert_hash, session_id, sealed_seq, revealed_seq, metrics, verdict, grade]
attester:
  resource: /attesters/seal_verify.py
generated: { by: human:cm, at: 2026-07-29T21:59:00Z }
verified:
  - { by: human:cm, at: 2026-07-29T22:10:00Z }
status: stable
stale_after: 2027-07-29
sources:
  - id: seal-spec
    resource: https://github.com/playidea-lab/seal-spec
    title: SEAL Protocol 0.2 — tag v0.2, content hash sha256:7091a5f4…6097
    author: team:pi-lab
    last_modified: 2026-07-30
  - id: attestation-record
    resource: /attestations/llm-qa-20260729.md
    title: The attestation this contract produced on 2026-07-29
    author: human:cm
    last_modified: 2026-07-29
---

# Computation

The computation is not a query. It is a **declaration pinned to a ledger** at
`SESSION_OPENED`, after which no party can change it.[^seal-spec]

```json
{
  "metrics": ["numeric_match/v1", "abstention_rate/v1"],
  "criteria": {
    "numeric_match/v1": ">=0.90",
    "abstention_rate/v1": "<=0.10"
  },
  "exam_method_hash": "sha256:b6a263689d4b37fb2a6fbd29843352a5e48fc78d5ce96d5558de4a9b86a9ee41",
  "operator_relation": "self",
  "required_order": [
    "MODEL_SEALED",
    "TEST_REVEALED",
    "PREDICTIONS_SUBMITTED",
    "EVAL_SCORED",
    "GRADE_DECIDED",
    "APPROVED"
  ]
}
```

`required_order` is the substance of this computation. The fingerprint of every
file in the model lands on the ledger (`MODEL_SEALED`) **before** the test
inputs are released (`TEST_REVEALED`), and both events carry an RFC 3161
timestamp. Within this run, training on the test data is therefore not something
anyone promises not to do — it is something the record shows could not have
happened.

# What the attester checks

[`/attesters/seal_verify.py`](/attesters/seal_verify.py) takes the certificate
named in the receipt and recomputes **six steps**. No LLM is involved and the
issuer's server is not contacted.

| # | what it establishes |
|---|---|
| 1 | issuer signature — the certificate has not changed since issuance |
| 2 | approver signature — signed with the key pinned when the session opened |
| 3 | hash chain — no event was dropped or inserted |
| 4 | third-party timestamp — the seal and reveal times are a TSA's statement, not ours |
| 5 | ordering invariant — **the seal came before the reveal** |
| 6 | grade re-decision — the stated grade follows from what the ledger holds |

Two checks specific to this concept follow: the `metrics`, `criteria` and
`exam_method_hash` on the certificate must equal the declaration above, and the
value the caller is about to display must equal the certificate's — read from
the certificate, not taken from the receipt's own numbers.

# Why this is not SQL equality

OKF's stock attester asks whether the executed thing equals the declared thing.
It does not ask **when the declaration was fixed**. Look at the result, edit the
computation, claim it was always the sanctioned one: git history can be
rewritten and a bundle carries no signature, so the comparison still passes.

That gap is what `runtime: seal` closes. Here the declaration's **timing** is on
a ledger, witnessed by a third party. In this examination the contract preceded
the reveal, and that ordering is re-checkable from the certificate file alone.

# Known limits

- `operator_relation: self` — the examiner and the applicant are the same
  organisation, so the highest grade reachable under this contract is **A**.
  S requires a third party to author the exam.
- The contract is **bound to one test paper**. If the paper is reused, the
  certificate says `first_reveal: false` and the grade drops.
- Evaluation-aware model behaviour — a model that detects it is being tested —
  is not excluded by this procedure. The certificate carries that limit on its
  face rather than in a footnote.

[^seal-spec]: SEAL Protocol 0.2 — tag v0.2, content hash sha256:7091a5f4…6097
