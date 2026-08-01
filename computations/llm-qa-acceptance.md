---
type: Attested Computation
title: LLM 수치응답 검수 (seal-llm-qa)
description: 봉인된 모델이 1회용 시험지에 낸 수치 응답을 심사관 서버가 수탁 라벨로 채점한 값. 계약은 시험지 개봉 이전에 원장에 고정된다.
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
    title: 2026-07-29 검수의 attestation 기록 (성적서 포함)
    author: human:cm
    last_modified: 2026-07-29
---

# Computation

계약은 SQL이 아니라 **원장에 고정되는 선언**이다. 아래가 `SESSION_OPENED`
시점에 박히고, 이후 누구도 바꿀 수 없다.[^seal-spec]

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

`required_order`가 이 계산의 본체다. 모델 전체 파일의 지문(`MODEL_SEALED`)이
시험지 개봉(`TEST_REVEALED`)보다 **먼저** 원장에 박히고, 두 사건 모두 RFC 3161
공증 시각을 갖는다. 그래서 이 run 안에서 시험 데이터를 학습에 쓰는 것이
구조적으로 불가능하다 — "안 했다"는 약속이 아니라 "할 수 없었다"는 기록이다.

# What the attester checks

`/attesters/seal_verify.py`는 receipt의 성적서를 받아 **여섯 단계**를 재계산한다.
LLM은 개입하지 않으며 발급자 서버도 필요 없다.

| # | 확인하는 것 |
|---|---|
| 1 | 발급자 서명 — 성적서 내용이 발급 후 바뀌지 않았다 |
| 2 | 승인 서명 — 세션 개설 때 고정된 키로 서명됐다 |
| 3 | 해시 사슬 — 사건이 빠지거나 끼워지지 않았다 |
| 4 | 제3자 공증 — 봉인·개봉 시각이 TSA의 서명이다 |
| 5 | 순서 불변식 — **봉인이 개봉보다 먼저였다** |
| 6 | 등급 재판정 — 표시된 등급이 원장 내용과 맞다 |

여기에 이 개념 고유의 대조가 하나 더 붙는다: 성적서가 싣고 있는
`metrics`·`criteria`·`exam_method_hash`가 위 `# Computation` 선언과 **같아야**
한다. 다르면 계약이 아닌 것을 실행한 것이다.

# Why this is not the same as SQL equality

OKF의 기본 attester는 "실행된 것 == 선언된 것"을 본다. 그 비교는 **선언이 언제
고정됐는지를 묻지 않는다.** 결과를 본 뒤 계산식을 고치고 "이게 원래 우리
계산"이라고 해도, git은 재작성 가능하고 번들에는 서명이 없으므로 잡히지 않는다.

`runtime: seal`이 더하는 것이 그것이다 — 선언의 **시점**이 제3자 공증과 함께
원장에 박혀 있다. 이 검수에서 계약은 시험지 개봉보다 앞섰고, 그 순서는
성적서 파일 한 장만으로 재확인된다.

# Known limits

- `operator_relation: self` — 출제자와 응시자가 같은 조직이므로 이 계약으로
  받을 수 있는 최고 등급은 **A**다. S는 제3자 출제를 요구한다.
- 이 계약은 **한 시험지에 결박**된다. 시험지가 재사용되면 `first_reveal: false`가
  성적서에 표시되고 등급이 내려간다.
- 평가 인지 모델 거동(시험임을 감지해 다르게 답하기)은 이 절차로 배제되지 않는다.
  성적서가 그 한계를 명시적으로 싣는다.

[^seal-spec]: SEAL Protocol 0.2 — tag v0.2, content hash sha256:7091a5f4…6097
