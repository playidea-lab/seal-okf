#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml>=6"]
# ///
"""번들이 자기가 인용한 성적서와 어긋나지 않는지 검사한다.

**`seal` 바이너리 없이 돈다.** 서명·해시사슬·TSA 검증은 검증기의 몫이고
(`attesters/seal_verify.py`), 여기서는 그것 없이도 확인할 수 있는 것만 본다:
문서가 말하는 값이 성적서 안의 값과 같은가.

이 검사가 필요한 이유는 단순하다. 번들은 실물에서 파생된 문서 셋이고, 사람이
문서를 고치다 실물과 갈라지는 것이 이 부류에서 가장 흔한 사고다. 갈라진 문서는
"실행되지 않은 것을 실행됐다고 말하는" 상태이고, 그것은 이 번들이 반대하려는
바로 그 상태다.

실행:  uv run tests/check_bundle.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CONCEPT = ROOT / "computations/llm-qa-acceptance.md"
RECORD = ROOT / "attestations/llm-qa-20260729.md"
CERT = ROOT / "references/certs/seal-llm-qa-20260729-2159-cert.json"

failures: list[str] = []


def fail(msg: str) -> None:
    failures.append(msg)


def frontmatter(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        fail(f"{path.name}: frontmatter가 없다")
        return {}
    return yaml.safe_load(m.group(1)) or {}


def contract(path: Path) -> dict:
    """개념 본문의 `# Computation` 펜스에서 계약 JSON을 꺼낸다."""
    text = path.read_text(encoding="utf-8")
    m = re.search(r"```json\s*(.*?)```", text, re.S)
    if not m:
        fail(f"{path.name}: `# Computation` json 펜스가 없다")
        return {}
    return json.loads(m.group(1))


def main() -> int:
    doc = json.loads(CERT.read_text(encoding="utf-8"))
    core = doc["core"]
    claim = core["claim"]

    # ① 계약이 성적서와 같은 시험을 가리키는가.
    c = contract(CONCEPT)
    if sorted(c.get("metrics", [])) != sorted(claim["metrics"].keys()):
        fail(f"지표 불일치: 계약 {sorted(c.get('metrics', []))} vs 성적서 {sorted(claim['metrics'])}")
    if c.get("criteria") != claim.get("criteria"):
        fail(f"합격 기준 불일치: 계약 {c.get('criteria')} vs 성적서 {claim.get('criteria')}")
    declared_method = c.get("exam_method_hash")
    actual_method = (claim.get("exam_method") or {}).get("hash")
    if declared_method != actual_method:
        fail(f"시험 방법 해시 불일치: {declared_method} vs {actual_method}")
    if c.get("operator_relation") != core["limits"]["operator_relation"]:
        fail("발급 관계 불일치")

    # ② 계약이 요구한 순서가 성적서의 사건 순서와 맞는가.
    #    봉인이 개봉보다 먼저라는 것이 이 프로토콜의 전부다.
    pos = {e["event_type"]: e["seq"] for e in core["evidence"]["events"]}
    prev = -1
    for name in c.get("required_order", []):
        if name not in pos:
            fail(f"계약이 요구한 사건이 성적서에 없다: {name}")
            continue
        if pos[name] <= prev:
            fail(f"계약이 요구한 순서와 다름: {name}")
        prev = pos[name]
    if pos.get("MODEL_SEALED", 0) >= pos.get("TEST_REVEALED", 0):
        fail("성적서에서 봉인이 개봉보다 먼저가 아니다")

    # ③ attestation 기록이 이 성적서를 가리키는가.
    rec = frontmatter(RECORD)
    for field, want in (
        ("cert_id", core["cert_id"]),
        ("session_id", core["session_id"]),
        ("grade", core["grade"]),
        ("verdict", claim["verdict"]),
        ("sealed_seq", pos.get("MODEL_SEALED")),
        ("revealed_seq", pos.get("TEST_REVEALED")),
    ):
        if str(rec.get(field)) != str(want):
            fail(f"attestation 기록의 {field}: {rec.get(field)!r} ≠ 성적서 {want!r}")

    # ④ 번들 상대 경로가 실제로 있는가. 없는 경로를 가리키는 문서는
    #    읽는 쪽에서 우리 주장을 그만큼 깎는다.
    for md in ROOT.rglob("*.md"):
        if ".git" in md.parts:
            continue
        for ref in re.findall(r"^\s*(?:resource|computation):\s*(/\S+)\s*$",
                              md.read_text(encoding="utf-8"), re.M):
            if not (ROOT / ref.lstrip("/")).exists():
                fail(f"{md.relative_to(ROOT)}: 없는 경로 {ref}")

    if failures:
        print("✗ 번들이 인용한 성적서와 어긋난다\n")
        for f in failures:
            print("  -", f)
        return 1
    print("✓ 번들과 성적서가 일치한다")
    print(f"  {core['cert_id']}")
    print(f"  등급 {core['grade']} · {claim['verdict']} · "
          f"봉인 {pos['MODEL_SEALED']} → 개봉 {pos['TEST_REVEALED']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
