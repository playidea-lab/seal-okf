---
type: Skill
title: Attested Computation을 SEAL로 실행하기
description: "`runtime: seal` 개념의 executor. 계약을 원장에 고정하고, 모델을 봉인한 뒤 시험지를 개봉하고, 성적서를 receipt로 돌려준다."
tags: [skill, executor, seal]
generated: { by: human:cm, at: 2026-08-02T09:00:00Z }
status: stable
---

# Skill: run with SEAL

## When to use

`Attested Computation` 개념의 `runtime`이 `seal`일 때 `executor.resource`가
여기를 가리킨다.

## Preconditions

- `seal` 바이너리 (`go build -o seal ./cmd/seal`)와 심사관 세션(`seal login`).
- 개념이 선언한 `parameters`의 필수 값이 모두 공급됐다.
- **승인권자 키를 실행자가 갖고 있지 않다.** 갖고 있으면 이 절차의 근거가
  무너진다 — 서명은 사람이 자기 컴퓨터에서 한다.

## Steps

1. **계약을 고정한다.** 개념의 `# Computation` 선언(지표·합격선·시험 방법
   해시·`operator_relation`)을 `seal examine open`의 인자로 넘긴다. 이 시점
   이후 지표·합격선·승인키는 변경 불가다.
2. **시험지를 등록한다.** `seal examine register`로 표본 집합을 얼린다.
   자가검수라면 `--derived`를 쓴다 — 표본을 먼저 동결하고 seed를 제3자 TSA
   토큰에서 뽑아, 등록자가 표본을 다 아는 상태로 seed를 고르는 구멍을 막는다.
3. **응시 킷을 만든다.** `seal examine run <project> <run-id> --code <커밋>`.
   신청자는 자기 하드웨어에서 실행하며 데이터 원본·모델 가중치·소스코드는
   전송되지 않는다.
4. **봉인 → 개봉 → 제출.** 신청자 쪽 `seal run`이 모델 전체 파일의 지문을
   먼저 박고(`MODEL_SEALED`, TSA 공증), 그 뒤에만 시험 입력이 열린다
   (`TEST_REVEALED`). 예측값만 제출된다. **이 순서를 executor가 임의로 바꿀 수
   없다** — 원장이 거부한다.
5. **채점·판정.** `seal examine finish`가 수탁 라벨로 채점하고(서버), 고정된
   기준으로 판정하고(규칙), 승인 전이면 거기서 멈춘다.
6. **사람 승인.** 승인권자가 링크로 내용을 확인하고 자기 SSH 키로 서명한다.
   **executor는 이 단계를 대행하지 않는다.** 승인 도구는 심사관 MCP에도 없다.
7. **receipt를 조립한다.** `executor.receipt`가 선언한 필드를 그대로 돌려준다.

    ```json
    {
      "cert_id": "SEAL-seal-llm-qa-20260729-2159-run-1",
      "cert_hash": "sha256:<성적서 정규 바이트의 해시>",
      "session_id": "seal-llm-qa-20260729-2159",
      "sealed_seq": 81,
      "revealed_seq": 82,
      "metrics": { "numeric_match/v1": "0.9846", "abstention_rate/v1": "0.0000" },
      "verdict": "pass",
      "grade": "A"
    }
    ```

    성적서 파일(`*-cert.json`)을 함께 넘긴다. **이것이 다른 runtime과 갈리는
    지점이다** — receipt가 실행자의 자기 신고가 아니라 서명된 문서다.

## Post-conditions

- 실행의 모든 사건이 append-only 원장에 남는다. 실패한 실행도 남는다.
- 성적서는 발급자 서버 없이 검증된다. `/attesters/seal_verify.py` 참조.
- **불합격도 정상 산출물이다.** 판정은 고정된 기준이 기계적으로 내리며,
  executor가 재시도로 결과를 바꾸려 해서는 안 된다 — 누적 응시 횟수가
  성적서 표면에 공시되므로 시도는 숨겨지지 않는다.

## Failure modes

| 증상 | 뜻 |
|---|---|
| `개봉 거부: MODEL_SEALED가 없음` | 봉인 전 개봉 시도 — 정상 거절이다 |
| `ANCHOR_DEGRADED` | TSA 전멸. 등급이 C로 제한되며 그 사실이 원장에 남는다 |
| 같은 시험지 재개봉 거부 | 정식 시험지는 1회용이다. 리허설은 `practice` 릴리스로 |
