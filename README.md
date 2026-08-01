---
type: Reference
title: "SEAL as an OKF bundle — runtime: seal"
description: OKF v0.2 Attested Computation을 SEAL 원장으로 실행·검증하는 번들. attestation이 번들 안에 남는 형태를 실물로 보인다.
tags: [seal, attested, okf, reference]
generated: { by: human:cm, at: 2026-08-02T10:00:00Z }
status: stable
---

# SEAL as an OKF bundle — `runtime: seal`

[Open Knowledge Format](https://github.com/GoogleCloudPlatform/knowledge-catalog/tree/main/okf)
v0.2 번들이다. OKF v0.2가 `Attested Computation`으로 묻는 질문 — *"이 숫자는
우리가 정한 방식대로 산출됐는가"* — 에 SEAL이 답하는 형태를 실물로 보인다.

[![check](https://github.com/playidea-lab/seal-okf/actions/workflows/check.yml/badge.svg)](https://github.com/playidea-lab/seal-okf/actions/workflows/check.yml)

OKF v0.2 conformance는 **커뮤니티 validator**로, 번들과 성적서의 일치는 별도
검사로 확인한다 — 둘 다 매 push마다 돈다. [직접 확인하기](#직접-확인하기) 참조.

## 무엇이 다른가

OKF의 기본 attester는 **"실행된 것 == 선언된 것"**을 비교한다. 그 비교는
**선언이 언제 고정됐는지를 묻지 않는다.** 결과를 본 뒤 계산식을 고치고 "이게
원래 우리 계산"이라 해도, git은 재작성 가능하고 번들에는 서명이 없으므로
잡히지 않는다.

`runtime: seal`이 더하는 것이 그것이다:

| | OKF 기본 (예: `runtime: bigquery`) | `runtime: seal` |
|---|---|---|
| 검증 | 실행된 SQL == 선언된 SQL (문자열 정규화 비교) | + 서명 · 해시 사슬 · **제3자 공증 시각** |
| 선언 시점 | 확인하지 않음 | 원장에 박혀 있고 TSA가 시각을 증언 |
| 순서 | 개념 없음 | **봉인이 개봉보다 먼저**임이 불변식 |
| receipt | 실행자의 자기 신고 | **서명된 문서**(성적서) |
| 적대자 | 없음 (정직한 실행자 가정) | 실행자·발급자 모두 신뢰하지 않음 |
| 보존 | §10.6 — **번들에 저장되지 않음** | `attestations/`에 남음 |

마지막 줄이 이 번들이 존재하는 이유다. OKF만으로는 *"지금 실행하면 통과한다"*는
말할 수 있어도 **"그때 통과했다"**는 남지 않는다. 계약·감사·분쟁이 필요로 하는
것은 후자다.

## 구성

| | |
|---|---|
| [`computations/llm-qa-acceptance.md`](computations/llm-qa-acceptance.md) | `type: Attested Computation`, `runtime: seal`. 계약은 SQL이 아니라 **원장에 고정되는 선언**(지표·합격선·시험 방법 해시·요구 순서)이다 |
| [`attestations/llm-qa-20260729.md`](attestations/llm-qa-20260729.md) | 2026-07-29 실행이 남긴 기록. **OKF가 번들 밖에 두는 것** |
| [`skills/run-with-seal.md`](skills/run-with-seal.md) | executor — 계약 고정 → 봉인 → 개봉 → 채점 → 사람 승인 |
| [`attesters/seal_verify.py`](attesters/seal_verify.py) | attester — 결정론적, LLM 없음, 소비자 측 실행 |
| [`references/certs/`](references/certs/) | 성적서 원본(JSON)과 **브라우저에서 스스로 검증되는 HTML** |
| [`tests/check_bundle.py`](tests/check_bundle.py) | 번들이 인용한 성적서와 어긋나면 실패한다. `seal` 바이너리 없이 돈다 |

## 직접 확인하기

**우리 도구 없이 되는 것부터.**

```sh
# 1. OKF v0.2 conformance — 커뮤니티 validator로
git clone --depth 1 https://github.com/scaccogatto/okf-skills.git /tmp/okf-skills
uv run /tmp/okf-skills/skills/validate/scripts/okf_validate.py . --strict
#   ✓ conformant — no issues

# 2. 번들이 인용한 성적서와 어긋나지 않는가
uv run tests/check_bundle.py
#   지표·합격선·시험방법 해시·요구 순서·attestation 기록을 성적서와 대조한다
```

둘 다 CI에서 매 push마다 돈다([`.github/workflows/check.yml`](.github/workflows/check.yml)).
1번은 **남의 검사기로** 돌린다 — 우리가 만든 검사기로 우리 번들을 통과시키는 것은
통과가 아니기 때문이다.

**성적서 자체를 검증하려면** 세 경로가 있다.

| | 필요한 것 | 확인되는 것 |
|---|---|---|
| 브라우저 | [`references/certs/seal-llm-qa-cert.html`](references/certs/seal-llm-qa-cert.html) 를 열기 | 발급자 서명 · 승인 서명 · 해시 사슬 · 순서 · 등급 재판정 — **네트워크 불필요** |
| `seal verify` | 참조 구현 바이너리 (현재 공개 배포 없음) | 위 + RFC 3161 토큰 검증 |
| 직접 구현 | [SEAL 0.2 스펙](https://github.com/playidea-lab/seal-spec) | 위 전부 |

세 번째가 이 프로토콜의 주장이다: 검증 여섯 단계는 표준 조합(Ed25519, SHA-256
사슬, RFC 3161, 순서 불변식, 등급 재판정)이라 **스펙만 있으면 남이 짤 수 있고**,
그래야 "우리가 사라져도 검증된다"에서 "우리 바이너리를 갖고 계시면"이라는 단서가
빠진다. 지금은 두 번째 경로가 비어 있고, 그 사실을 숨기지 않는다.

attester를 직접 돌리려면 (바이너리가 있을 때):

```sh
uv run attesters/seal_verify.py \
  --concept computations/llm-qa-acceptance.md --receipt <receipt.json>
```

verdict는 여덟 가지 검사의 결과다: 발급자 서명 · 승인 서명 · 해시 사슬 ·
제3자 공증 · **순서 불변식** · 등급 재판정 · 계약 일치 · receipt 충실.

## 이 번들이 거부하는 것 (실측)

검증기가 통과만 시킨다면 없는 것과 같다. 세 가지를 실제로 시험했다.

| 조작 | 결과 |
|---|---|
| 계약의 합격선을 결과에 맞춰 고침 | `unattested` — 합격 기준 불일치 |
| receipt의 점수만 부풀림 (0.9846 → 0.9999) | `unattested` — receipt 값이 성적서와 다름 |
| 성적서 표면의 등급을 A → S로 올림 | `unattested` — 발급자 서명 실패 + 등급 재판정 불일치 |

## 관련 논의

이 번들은 OKF 이슈 셋이 지적한 문제와 같은 자리에 있다.

- [#253](https://github.com/GoogleCloudPlatform/knowledge-catalog/issues/253)
  *"OKF Corpus is not bitemporal"* — 실패를 지우는 코퍼스는 신뢰할 만해
  *보이도록* 수렴한다(*"you are measuring the survivors"*). 이 번들의
  attestation 기록은 **3회차였고 1회차는 불합격이었다는 사실**을 싣는다.
- [#247](https://github.com/GoogleCloudPlatform/knowledge-catalog/issues/247)
  *"bind trust tiers to current content"* — 내용이 바뀐 뒤에도 옛 검증이
  보증하는 문제. 성적서는 표면의 모든 주장을 원장 사건에 결박한다.
- [#255](https://github.com/GoogleCloudPlatform/knowledge-catalog/issues/255)
  *"Invariant truths"* — attestation은 한 번의 실행에 한정된다. 남은 것을
  주기적으로 봉인·서명하는 것이 다음 작업이다.

## 한계 (성적서가 스스로 밝히는 것)

- 이 검수는 **자가검수**(`operator_relation: self`)라 등급 상한이 A다.
  S는 제3자 출제를 요구한다.
- 실행은 신청자 하드웨어(`E1`)이고, 평가 인지 모델 거동은 이 절차로 배제되지 않는다.
- 계약은 **한 시험지에 결박**된다. 재사용된 시험지는 `first_reveal: false`로
  표시되고 등급이 내려간다.
