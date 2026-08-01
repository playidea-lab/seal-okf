#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""runtime: seal 의 attester — receipt를 받아 verdict를 돌려준다.

결정론적이고, LLM이 개입하지 않으며, 소비자 측에서 돈다 (OKF v0.2 §10.2).
발급자 서버는 필요 없다. 네트워크도 필요 없다.

세 가지를 본다.

1. **성적서 자체**  — `seal verify`의 여섯 단계(발급자 서명·승인 서명·해시 사슬·
   제3자 공증·순서 불변식·등급 재판정). 여기서 순서 불변식이 "봉인이 개봉보다
   먼저였다"를 확인한다.
2. **계약 일치**    — 성적서가 싣고 있는 지표·합격선·시험 방법 해시가 개념의
   `# Computation` 선언과 같은가. 다르면 계약이 아닌 것을 실행한 것이다.
3. **receipt 충실** — 호출자가 표시하려는 값이 성적서의 값과 같은가. 값은
   성적서에서 다시 읽으며, receipt가 주장하는 숫자를 믿지 않는다.

`seal` 바이너리가 없으면 **실패**한다. 검증할 수 없는 것을 통과로 처리하면
이 파일이 존재하는 이유가 없어진다.

사용:
    uv run attesters/seal_verify.py --concept computations/llm-qa-acceptance.md \\
        --receipt receipt.json [--cert references/certs/<파일>.json]
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

VERDICT_PASS = "attested"
VERDICT_FAIL = "unattested"


def fail(reason: str, detail: str = "") -> dict:
    return {"verdict": VERDICT_FAIL, "reason": reason, "detail": detail}


def contract_of(concept: Path) -> dict | None:
    """개념 본문의 `# Computation` 펜스에서 계약 JSON을 꺼낸다."""
    text = concept.read_text(encoding="utf-8")
    m = re.search(r"^# Computation\s*$(.*?)^# ", text, re.M | re.S)
    section = m.group(1) if m else text.split("# Computation", 1)[-1]
    fence = re.search(r"```json\s*(.*?)```", section, re.S)
    if not fence:
        return None
    try:
        return json.loads(fence.group(1))
    except json.JSONDecodeError:
        return None


def run_seal_verify(cert: Path) -> tuple[bool, str]:
    """성적서 여섯 단계를 재계산한다. 원장 대조(7단계)는 토큰이 필요하므로 선택이다."""
    binary = shutil.which("seal")
    if binary is None:
        return False, "seal 바이너리를 찾을 수 없다 (PATH 확인)"
    proc = subprocess.run(  # noqa: S603 - 고정된 인자, 셸 없음
        [binary, "verify", str(cert)],
        capture_output=True,
        text=True,
        timeout=120,
    )
    return proc.returncode == 0, (proc.stdout + proc.stderr).strip()


def attest(concept: Path, receipt: dict, cert: Path) -> dict:
    if not cert.exists():
        return fail("성적서 없음", str(cert))

    ok, output = run_seal_verify(cert)
    if not ok:
        return fail("성적서 검증 실패", output)

    contract = contract_of(concept)
    if contract is None:
        return fail("개념에서 계약 선언을 읽지 못함", str(concept))

    core = json.loads(cert.read_text(encoding="utf-8"))["core"]
    claim = core["claim"]

    # ② 계약 일치 — 실행된 것이 선언된 계약인가.
    declared_metrics = sorted(contract.get("metrics", []))
    actual_metrics = sorted(claim.get("metrics", {}).keys())
    if declared_metrics != actual_metrics:
        return fail("지표 불일치", f"선언 {declared_metrics} vs 성적서 {actual_metrics}")

    if contract.get("criteria") != claim.get("criteria"):
        return fail("합격 기준 불일치",
                    f"선언 {contract.get('criteria')} vs 성적서 {claim.get('criteria')}")

    declared_method = contract.get("exam_method_hash")
    actual_method = (claim.get("exam_method") or {}).get("hash")
    if declared_method and declared_method != actual_method:
        return fail("시험 방법 선언 불일치", f"{declared_method} vs {actual_method}")

    declared_rel = contract.get("operator_relation")
    actual_rel = (core.get("limits") or {}).get("operator_relation")
    if declared_rel and declared_rel != actual_rel:
        return fail("발급 관계 불일치", f"{declared_rel} vs {actual_rel}")

    # 순서 요구는 성적서의 사건 목록으로 확인한다. seal verify가 이미 순서
    # 불변식을 보지만, 계약이 요구한 사건이 실제로 다 있는지는 여기서 본다.
    seen = [e["event_type"] for e in core["evidence"]["events"]]
    pos = {t: i for i, t in enumerate(seen)}
    required = contract.get("required_order", [])
    missing = [t for t in required if t not in pos]
    if missing:
        return fail("계약이 요구한 사건 누락", ", ".join(missing))
    order = [pos[t] for t in required]
    if order != sorted(order):
        return fail("계약이 요구한 순서와 다름", " → ".join(required))

    # ③ receipt 충실 — 값은 성적서에서 다시 읽는다.
    for key, want in (receipt.get("metrics") or {}).items():
        got = claim.get("metrics", {}).get(key)
        if str(got) != str(want):
            return fail("receipt 값이 성적서와 다름", f"{key}: receipt {want} vs 성적서 {got}")
    for key, path in (("verdict", ("claim", "verdict")), ("grade", (None, "grade"))):
        if key not in receipt:
            continue
        got = claim.get("verdict") if path[0] else core.get("grade")
        if str(receipt[key]) != str(got):
            return fail(f"receipt {key}가 성적서와 다름", f"{receipt[key]} vs {got}")

    return {
        "verdict": VERDICT_PASS,
        "cert_id": core.get("cert_id"),
        "session_id": core.get("session_id"),
        "grade": core.get("grade"),
        "metrics": claim.get("metrics"),
        "sealed_before_revealed": True,
        "checked": ["issuer-signature", "approver-signature", "chain", "tsa",
                    "ordering", "grade-redecide", "contract-match", "receipt-fidelity"],
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="runtime: seal attester")
    ap.add_argument("--concept", required=True, type=Path)
    ap.add_argument("--receipt", required=True, type=Path)
    ap.add_argument("--cert", type=Path,
                    help="성적서 경로 (생략 시 receipt의 cert_path를 쓴다)")
    args = ap.parse_args()

    receipt = json.loads(args.receipt.read_text(encoding="utf-8"))
    cert = args.cert or Path(receipt.get("cert_path", ""))
    result = attest(args.concept, receipt, cert)

    json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0 if result["verdict"] == VERDICT_PASS else 1


if __name__ == "__main__":
    raise SystemExit(main())
