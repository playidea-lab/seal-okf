#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""The attester for `runtime: seal` — takes a receipt, returns a verdict.

Deterministic, no LLM, runs consumer-side (OKF v0.2 §10.2). The issuer's server
is not contacted and no network is needed.

It looks at three things.

1. **The certificate** — the six steps of `seal verify`: issuer signature,
   approver signature, hash chain, third-party timestamp, ordering invariant,
   grade re-decision. The ordering step is what establishes that the seal came
   before the reveal.
2. **Contract match** — the metrics, pass bars and exam-method hash the
   certificate carries must equal the concept's `# Computation` declaration.
   If they differ, something other than the contract was executed.
3. **Receipt fidelity** — the value the caller is about to display must equal
   the certificate's. Values are re-read from the certificate; the numbers the
   receipt asserts are not trusted.

If the `seal` binary is missing this **fails**. Treating "cannot verify" as
"verified" would remove the reason this file exists.

Usage:
    uv run attesters/seal_verify.py --concept computations/llm-qa-acceptance.md \\
        --receipt receipt.json [--cert references/certs/<file>.json]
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
    """Pull the contract JSON out of the concept's `# Computation` fence."""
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
    """Recompute the certificate's six steps. The ledger cross-check (step 7) needs a token and is optional."""
    binary = shutil.which("seal")
    if binary is None:
        return False, "seal binary not found (check PATH)"
    proc = subprocess.run(  # noqa: S603 - fixed argv, no shell
        [binary, "verify", str(cert)],
        capture_output=True,
        text=True,
        timeout=120,
    )
    return proc.returncode == 0, (proc.stdout + proc.stderr).strip()


def attest(concept: Path, receipt: dict, cert: Path) -> dict:
    if not cert.exists():
        return fail("certificate not found", str(cert))

    ok, output = run_seal_verify(cert)
    if not ok:
        return fail("certificate verification failed", output)

    contract = contract_of(concept)
    if contract is None:
        return fail("could not read the contract declaration from the concept", str(concept))

    core = json.loads(cert.read_text(encoding="utf-8"))["core"]
    claim = core["claim"]

    # (2) contract match — was the declared contract the thing executed?
    declared_metrics = sorted(contract.get("metrics", []))
    actual_metrics = sorted(claim.get("metrics", {}).keys())
    if declared_metrics != actual_metrics:
        return fail("metrics mismatch", f"declared {declared_metrics} vs certificate {actual_metrics}")

    if contract.get("criteria") != claim.get("criteria"):
        return fail("criteria mismatch",
                    f"declared {contract.get('criteria')} vs certificate {claim.get('criteria')}")

    declared_method = contract.get("exam_method_hash")
    actual_method = (claim.get("exam_method") or {}).get("hash")
    if declared_method and declared_method != actual_method:
        return fail("exam-method declaration mismatch", f"{declared_method} vs {actual_method}")

    declared_rel = contract.get("operator_relation")
    actual_rel = (core.get("limits") or {}).get("operator_relation")
    if declared_rel and declared_rel != actual_rel:
        return fail("operator relation mismatch", f"{declared_rel} vs {actual_rel}")

    # Ordering is checked against the certificate's event list. seal verify
    # already asserts the invariant; what this adds is that every event the
    # contract requires is actually present.
    seen = [e["event_type"] for e in core["evidence"]["events"]]
    pos = {t: i for i, t in enumerate(seen)}
    required = contract.get("required_order", [])
    missing = [t for t in required if t not in pos]
    if missing:
        return fail("an event the contract requires is missing", ", ".join(missing))
    order = [pos[t] for t in required]
    if order != sorted(order):
        return fail("order differs from what the contract requires", " → ".join(required))

    # (3) receipt fidelity — values are re-read from the certificate.
    for key, want in (receipt.get("metrics") or {}).items():
        got = claim.get("metrics", {}).get(key)
        if str(got) != str(want):
            return fail("receipt value disagrees with the certificate", f"{key}: receipt {want} vs certificate {got}")
    for key, path in (("verdict", ("claim", "verdict")), ("grade", (None, "grade"))):
        if key not in receipt:
            continue
        got = claim.get("verdict") if path[0] else core.get("grade")
        if str(receipt[key]) != str(got):
            return fail(f"receipt {key} disagrees with the certificate", f"{receipt[key]} vs {got}")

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
                    help="certificate path (defaults to the receipt's cert_path)")
    args = ap.parse_args()

    receipt = json.loads(args.receipt.read_text(encoding="utf-8"))
    cert = args.cert or Path(receipt.get("cert_path", ""))
    result = attest(args.concept, receipt, cert)

    json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0 if result["verdict"] == VERDICT_PASS else 1


if __name__ == "__main__":
    raise SystemExit(main())
