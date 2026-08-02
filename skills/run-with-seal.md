---
type: Skill
title: Running an Attested Computation with SEAL
description: "The executor for `runtime: seal` concepts. Pins the contract to a ledger, seals the model, reveals the test paper, and returns a signed certificate as the receipt."
tags: [skill, executor, seal]
generated: { by: human:cm, at: 2026-08-02T09:00:00Z }
status: stable
---

# Skill: run with SEAL

## When to use

An `Attested Computation` points its `executor.resource` here when its `runtime`
is `seal`.

## Preconditions

- The `seal` binary and an examiner session (`seal login`).
- Every required `parameter` declared by the concept has been supplied a value.
- **The executor does not hold the approver's key.** If it does, the ground for
  this whole procedure is gone — the signature comes from a person on their own
  machine.

## Steps

1. **Pin the contract.** Pass the concept's `# Computation` declaration —
   metrics, pass bars, exam-method hash, `operator_relation` — to
   `seal examine open`. From this point the metrics, the bars and the approver
   key cannot change.
2. **Register the test paper.** `seal examine register` freezes the sample set.
   For a self-examination use `--derived`: the samples are frozen first and the
   split seed is derived from a third-party TSA token, which closes the gap
   where whoever registers the samples picks a seed knowing what they contain.
3. **Issue the run kit.** `seal examine run <project> <run-id> --code <commit>`.
   The applicant runs it on their own hardware; raw data, model weights and
   source code are not transmitted.
4. **Seal → reveal → submit.** The applicant's `seal run` first records the
   fingerprint of every model file (`MODEL_SEALED`, TSA-timestamped); only then
   are the test inputs released (`TEST_REVEALED`). Predictions alone are
   submitted. **The executor cannot reorder these** — the ledger refuses.
5. **Score and decide.** `seal examine finish` scores against the escrowed
   labels (server-side), applies the pinned criteria (rules, not judgement), and
   stops before issuance if approval is missing.
6. **Human approval.** The approver reviews the decision and signs with their own
   SSH key. **The executor does not do this step.** There is no approval tool in
   the examiner's MCP server either — that absence is deliberate.
7. **Assemble the receipt.** Return exactly the fields declared in
   `executor.receipt`.

    ```json
    {
      "cert_id": "SEAL-seal-llm-qa-20260729-2159-run-1",
      "cert_hash": "sha256:<hash of the certificate's canonical bytes>",
      "session_id": "seal-llm-qa-20260729-2159",
      "sealed_seq": 81,
      "revealed_seq": 82,
      "metrics": { "numeric_match/v1": "0.9846", "abstention_rate/v1": "0.0000" },
      "verdict": "pass",
      "grade": "A"
    }
    ```

    Ship the certificate file (`*-cert.json`) with it. **This is where this
    runtime differs from the others**: the receipt is not the executor's own
    report but a signed document.

## Post-conditions

- Every event of the run is on an append-only ledger. Failed runs stay there too.
- The certificate verifies without the issuer's server — see
  [`/attesters/seal_verify.py`](/attesters/seal_verify.py).
- **A failing result is a normal output.** The verdict comes from criteria fixed
  in advance, and an executor must not retry its way to a different one — the
  cumulative attempt count is disclosed on the certificate, so attempts are not
  hidden.

## Failure modes

| symptom | what it means |
|---|---|
| `reveal refused: no MODEL_SEALED` | a reveal was attempted before sealing — a correct refusal |
| `ANCHOR_DEGRADED` | every TSA failed. The grade is capped at C and the fact stays on the ledger |
| repeat reveal refused | a final test paper is single-use. Rehearse against a `practice` release |
