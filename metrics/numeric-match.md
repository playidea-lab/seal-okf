---
type: Metric
title: numeric_match/v1
description: Accuracy over single numeric answers, parsed as exact rationals. Digit grouping and trailing zeros count as notation, not as difference.
tags: [metric, llm, acceptance]
generated: { by: human:cm, at: 2026-07-29T18:00:00Z }
verified:
  - { by: human:cm, at: 2026-07-29T21:00:00Z }
status: stable
sources:
  - id: exam-record
    resource: /attestations/llm-qa-20260729.md
    title: The examination where this metric was actually used
    author: human:cm
    last_modified: 2026-07-29
---

# Definition

One sample is one question and its answer is a single number. The submission and
the label are **parsed as exact rationals** and compared; digit grouping
(`1,200`) and trailing zeros (`4.50`) are notation, not difference. The value is
computed by [the acceptance computation](/computations/llm-qa-acceptance.md).

# Why not exact_match

This metric exists because of a measured mis-scoring. The SQuAD-style
normalisation used by `exact_match` **strips decimal points** — it makes `4.5`
equal to `45`. In the 2026-07-29 test paper, **51 of 297 answers were decimals**,
so leaving it alone would have mis-scored 51 items.

> **A false failure damages an acceptance certificate as much as a false pass**,
> because it rejects a working system. Strictness is not conservatism here.

Choosing a normalisation after seeing results is choosing the metric after
seeing results, so preprocessing is pinned inside the metric id
(`numeric_match/v1`). It lands on the ledger when the session opens and cannot
change afterwards.

# Used together with

`abstention_rate/v1` — the share of questions left unanswered. Declining to
answer is sometimes better than guessing, so it is a separate metric; but since
abstention can also inflate accuracy, a ceiling on it belongs in the same pass
criteria (`<=0.10` in this examination).
