---
type: Metric
title: numeric_match/v1
description: 수치 정답 하나를 유리수로 파싱해 비교하는 정확도. 자릿점·후행 0은 표기 변형으로 같게 본다.
tags: [metric, llm, acceptance]
generated: { by: human:cm, at: 2026-07-29T18:00:00Z }
verified:
  - { by: human:cm, at: 2026-07-29T21:00:00Z }
status: stable
sources:
  - id: exam-method
    resource: /attestations/llm-qa-20260729.md
    title: 이 지표가 실제로 쓰인 검수 기록
    author: human:cm
    last_modified: 2026-07-29
---

# Definition

표본 하나는 문항 1건이고, 정답은 수치 하나다. 제출값과 정답을 **유리수로
정확히 파싱해** 비교하며, 자릿점(`1,200`)과 후행 0(`4.50`)은 표기 변형으로
같게 본다. 값은 [LLM 수치응답 검수](/computations/llm-qa-acceptance.md)가
계산한다.

# 왜 exact_match를 쓰지 않는가

이 지표는 실측된 오채점에서 나왔다. SQuAD 계열 `exact_match`의 정규화가
**소수점을 지운다** — `4.5`와 `45`가 같아진다. 2026-07-29 시험지 297건 중
**51건이 소수 정답**이었으므로, 그대로 뒀다면 51건이 잘못 채점됐다.

> **거짓 불합격은 거짓 합격만큼 성적서를 망가뜨린다** — 작동하는 시스템을
> 떨어뜨리기 때문이다. 검수에서 엄격함은 보수성이 아니다.

정규화를 결과를 본 뒤에 고르는 것은 지표를 결과 본 뒤에 고르는 것과 같으므로,
전처리는 지표 id 안에 고정된다(`numeric_match/v1`). 세션 개설 시 원장에 박히고
이후 변경 불가다.

# 함께 쓰는 지표

`abstention_rate/v1` — 기권 비율. 모르면 답하지 않는 것이 정답보다 나은 경우가
있으므로 별도 지표로 두되, 기권으로 정확도를 올리는 길을 막기 위해 상한을
합격 기준에 함께 건다(이 검수에서는 `<=0.10`).
