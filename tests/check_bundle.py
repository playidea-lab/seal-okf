#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml>=6"]
# ///
"""Check that the bundle has not drifted from the certificate it quotes.

**Runs without the `seal` binary.** Signatures, the hash chain and the TSA
tokens are the verifier's job (`attesters/seal_verify.py`); this checks only
what needs nothing of ours: do the documents say what the certificate says?

The reason is plain. The bundle is a set of documents derived from a real
artifact, and a person editing documents away from that artifact is the most
common accident of this kind. A drifted document is one that claims a run
happened the way it did not — the exact state this bundle argues against.

Run:  uv run tests/check_bundle.py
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
        fail(f"{path.name}: no frontmatter")
        return {}
    return yaml.safe_load(m.group(1)) or {}


def contract(path: Path) -> dict:
    """Pull the contract JSON out of the concept's `# Computation` fence."""
    text = path.read_text(encoding="utf-8")
    m = re.search(r"```json\s*(.*?)```", text, re.S)
    if not m:
        fail(f"{path.name}: no `# Computation` json fence")
        return {}
    return json.loads(m.group(1))


def main() -> int:
    doc = json.loads(CERT.read_text(encoding="utf-8"))
    core = doc["core"]
    claim = core["claim"]

    # (1) does the contract point at the same examination as the certificate?
    c = contract(CONCEPT)
    if sorted(c.get("metrics", [])) != sorted(claim["metrics"].keys()):
        fail(f"metrics mismatch: contract {sorted(c.get('metrics', []))} vs certificate {sorted(claim['metrics'])}")
    if c.get("criteria") != claim.get("criteria"):
        fail(f"criteria mismatch: contract {c.get('criteria')} vs certificate {claim.get('criteria')}")
    declared_method = c.get("exam_method_hash")
    actual_method = (claim.get("exam_method") or {}).get("hash")
    if declared_method != actual_method:
        fail(f"exam-method hash mismatch: {declared_method} vs {actual_method}")
    if c.get("operator_relation") != core["limits"]["operator_relation"]:
        fail("operator relation mismatch")

    # (2) does the order the contract requires match the certificate's events?
    #     That the seal precedes the reveal is the whole of this protocol.
    pos = {e["event_type"]: e["seq"] for e in core["evidence"]["events"]}
    prev = -1
    for name in c.get("required_order", []):
        if name not in pos:
            fail(f"an event the contract requires is absent from the certificate: {name}")
            continue
        if pos[name] <= prev:
            fail(f"order differs from what the contract requires: {name}")
        prev = pos[name]
    if pos.get("MODEL_SEALED", 0) >= pos.get("TEST_REVEALED", 0):
        fail("in the certificate the seal does not precede the reveal")

    # (3) does the attestation record point at this certificate?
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
            fail(f"attestation record {field}: {rec.get(field)!r} != certificate {want!r}")

    # (4) do bundle-relative paths resolve? A document pointing at nothing
    #     costs the reader exactly as much trust as it saves us effort.
    for md in ROOT.rglob("*.md"):
        if ".git" in md.parts:
            continue
        for ref in re.findall(r"^\s*(?:resource|computation):\s*(/\S+)\s*$",
                              md.read_text(encoding="utf-8"), re.M):
            if not (ROOT / ref.lstrip("/")).exists():
                fail(f"{md.relative_to(ROOT)}: path does not exist: {ref}")

    if failures:
        print("x the bundle disagrees with the certificate it quotes\n")
        for f in failures:
            print("  -", f)
        return 1
    print("ok  bundle matches the certificate")
    print(f"  {core['cert_id']}")
    print(f"    grade {core['grade']} - {claim['verdict']} - "
          f"sealed {pos['MODEL_SEALED']} -> revealed {pos['TEST_REVEALED']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
