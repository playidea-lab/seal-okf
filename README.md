---
type: Reference
title: "SEAL as an OKF bundle — runtime: seal"
description: An OKF v0.2 bundle whose Attested Computation runs on a SEAL ledger, so the attestation stays in the bundle instead of vanishing with the run.
tags: [seal, attested, okf, reference]
generated: { by: human:cm, at: 2026-08-02T10:00:00Z }
status: stable
---

# SEAL as an OKF bundle — `runtime: seal`

[![check](https://github.com/playidea-lab/seal-okf/actions/workflows/check.yml/badge.svg)](https://github.com/playidea-lab/seal-okf/actions/workflows/check.yml)

An [Open Knowledge Format](https://github.com/GoogleCloudPlatform/knowledge-catalog/tree/main/okf)
v0.2 bundle. OKF asks, through `Attested Computation`, whether a number was
produced the sanctioned way. This bundle shows what that looks like when the
runtime is a ledger — as a working artifact, not an argument.

> **OKF records what is true now. SEAL records since when it was true, and what
> turned out to be false.**

## What `runtime: seal` adds

OKF's stock attester compares **executed against declared**. That comparison
never asks *when the declaration was fixed*. Edit the computation after seeing
the result and claim it was always yours: git history rewrites, and a bundle
carries no signature, so nothing catches it.

| | stock runtime (e.g. `bigquery`) | `runtime: seal` |
|---|---|---|
| check | executed SQL == declared SQL | + signatures · hash chain · **third-party timestamp** |
| when the declaration was fixed | not checked | on a ledger, witnessed by an RFC 3161 TSA |
| ordering | no concept of it | **the model is sealed before the test set is revealed** — an invariant |
| receipt | the executor's own report | a **signed document** |
| adversary | none assumed (honest executor) | neither the executor nor the issuer is trusted |
| retention | §10.6 — **not stored in the bundle** | kept in [`attestations/`](attestations/) |

The last row is why this bundle exists. With OKF alone you can say *"it passes
if you run it now"* but not **"it passed then"** — and a contract, an audit or a
dispute lives on the second one.

## Layout

| | |
|---|---|
| [`computations/llm-qa-acceptance.md`](computations/llm-qa-acceptance.md) | `type: Attested Computation`, `runtime: seal`. The contract is not SQL but a **declaration pinned to a ledger**: metrics, pass bars, exam-method hash, required order |
| [`attestations/llm-qa-20260729.md`](attestations/llm-qa-20260729.md) | What one run left behind on 2026-07-29. **The thing OKF keeps outside the bundle** |
| [`skills/run-with-seal.md`](skills/run-with-seal.md) | The executor — pin the contract, seal, reveal, score, human approval |
| [`attesters/seal_verify.py`](attesters/seal_verify.py) | The attester — deterministic, no LLM, runs consumer-side |
| [`references/certs/`](references/certs/) | The certificate itself (JSON) and an **HTML copy that verifies itself in a browser** |
| [`tests/check_bundle.py`](tests/check_bundle.py) | Fails if the bundle drifts from the certificate it quotes. Runs **without the `seal` binary** |

## Check it yourself

Start with what needs nothing of ours.

```sh
# 1. OKF v0.2 conformance — using the community validator, not one we wrote
git clone --depth 1 https://github.com/scaccogatto/okf-skills.git /tmp/okf-skills
uv run /tmp/okf-skills/skills/validate/scripts/okf_validate.py . --strict
#   ✓ conformant — no issues

# 2. Does the bundle still match the certificate it quotes?
uv run tests/check_bundle.py
#   compares metrics, pass bars, exam-method hash, required order and the
#   attestation record against the certificate
```

Both run on every push ([`.github/workflows/check.yml`](.github/workflows/check.yml)).
The first deliberately uses **someone else's checker**: passing our own proves
nothing.

**To verify the certificate itself**, there are three paths.

| | what you need | what it establishes |
|---|---|---|
| Browser | open [`references/certs/seal-llm-qa-cert.html`](references/certs/seal-llm-qa-cert.html) | issuer signature · approver signature · hash chain · ordering · grade re-decision — **offline** |
| `seal verify` | the reference binary (**not published today**) | the above + RFC 3161 token validation |
| Write your own | [the SEAL 0.2 spec](https://github.com/playidea-lab/seal-spec) | all of it |

The third path is the protocol's actual claim. The six verification steps are a
standard combination — Ed25519, a SHA-256 chain, RFC 3161, an ordering
invariant, a grade re-decision — so **anyone with the spec can implement them**,
and only then does "it verifies even if we disappear" lose the footnote *"…as
long as you have our binary."* The second path is empty today, and saying so is
part of the claim rather than an exception to it.

To run the attester directly (when a binary is available):

```sh
uv run attesters/seal_verify.py \
  --concept computations/llm-qa-acceptance.md --receipt <receipt.json>
```

Its verdict is the result of eight checks: issuer signature · approver
signature · hash chain · third-party timestamp · **ordering invariant** · grade
re-decision · contract match · receipt fidelity.

## What it refuses (measured)

A checker that only ever passes is not a checker. Three tampers were tried
against this bundle:

| tamper | result |
|---|---|
| loosen the pass bar in the contract to fit the result | `unattested` — criteria mismatch |
| inflate the score in the receipt (0.9846 → 0.9999) | `unattested` — receipt disagrees with the certificate |
| edit the grade on the certificate from A to S | `unattested` — issuer signature fails, grade re-decision disagrees |

## Related discussion

This bundle sits on the same problems three OKF issues describe.

- [#253](https://github.com/GoogleCloudPlatform/knowledge-catalog/issues/253)
  *"OKF Corpus is not bitemporal"* — a corpus whose errors get pruned converges
  on *looking* reliable (*"you are measuring the survivors"*). The attestation
  record here carries the fact that this was **the third attempt and that the
  first one failed**.
- [#247](https://github.com/GoogleCloudPlatform/knowledge-catalog/issues/247)
  *"bind trust tiers to current content"* — verification that keeps vouching for
  content it no longer checked. The certificate binds every claim on its face to
  a ledger event.
- [#255](https://github.com/GoogleCloudPlatform/knowledge-catalog/issues/255)
  *"Invariant truths"* — attestation is scoped to a single run. Sealing a period
  of runs and signing that is the next piece of work.

## Limits (the certificate states these itself)

- This was a **self-examination** (`operator_relation: self`), so the grade is
  capped at A. S requires a third party to author the exam.
- Execution was on applicant hardware (`E1`), and evaluation-aware model
  behaviour is not excluded by this procedure.
- The contract is **bound to one test paper**. A reused paper is marked
  `first_reveal: false` and the grade drops.
