#!/usr/bin/env python3
"""Receiver-side stacked-case checker for mid-task halt receipts.

Derives findings from each vector's inputs (raw JSON text, signed-body
fields, status evidence); the expected block in the vectors file is only
compared against, never read by the adjudication. Integrity and authority
are judged separately, then combined REFUSE > NOT EVALUABLE > STALE >
ALLOW. Synthetic records, own expected values, same-operator model run;
verifies no real signature and no real fixture.

Run: python3 stacked_halt_check.py [stacked_halt_vectors.json]
"""
import json
import re
import sys

PRIORITY = {"ALLOW": 0, "STALE": 1, "NOT EVALUABLE": 2, "REFUSE": 3}
FLOAT_RE = re.compile(r':\s*-?\d+\.\d+|:\s*-?\d+[eE][+-]?\d+')


def verdict_of(findings):
    if not findings:
        return "ALLOW"
    return max((v for v, _ in findings), key=lambda v: PRIORITY[v])


def adjudicate(case):
    integrity, authority = [], []
    # Parse layer: duplicate keys in the raw text, float spellings.
    keys = re.findall(r'"([^"]+)"\s*:', case["raw"])
    if len(keys) != len(set(keys)):
        integrity.append(("REFUSE", "duplicate_key"))
    if FLOAT_RE.search(case["raw"]):
        integrity.append(("REFUSE", "float_spelling"))
    # Signed-cover layer.
    body = case["signed_body"]
    for field in ("receipt_id", "issued_at"):
        if field not in body:
            integrity.append(("REFUSE", f"unsigned_field:{field}"))
    if body.get("artifact_digest") != case["artifact_digest_served"]:
        integrity.append(("REFUSE", "artifact_digest_mismatch"))
    # Authority layer: status evidence must bind digest/source/version/read_at.
    status = case["status_evidence"]
    bound = all(k in status for k in
                ("response_digest", "source", "source_version", "read_at"))
    if not bound:
        authority.append(("NOT EVALUABLE", "status_evidence_unbound"))
    elif case["now"] - status["read_at"] > status.get("max_age_s", 0):
        authority.append(("STALE", "status_stale"))
    if status.get("revoked_at") is not None:
        authority.append(("REFUSE", "status_revoked"))
    if "capability_token_ref" not in body:
        authority.append(("NOT EVALUABLE", "capability_token_unbound"))
    if "signing_key_id" not in body:
        authority.append(("NOT EVALUABLE", "signing_key_unbound"))
    findings = [c for _, c in integrity] + [c for _, c in authority]
    return {
        "integrity": verdict_of(integrity),
        "authority": verdict_of(authority),
        "final": verdict_of(integrity + authority),
        "findings": findings,
    }


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "stacked_halt_vectors.json"
    with open(path, encoding="utf-8") as fh:
        vectors = json.load(fh)
    passed = always_allow = 0
    for case in vectors["cases"]:
        got = adjudicate(case)
        ok = got == case["expected"]
        passed += ok
        always_allow += case["expected"]["final"] == "ALLOW"
        print(f"{'PASS' if ok else 'FAIL'} {case['id']}: "
              f"integrity={got['integrity']} authority={got['authority']} "
              f"final={got['final']} findings={','.join(got['findings']) or '-'}")
    total = len(vectors["cases"])
    print(f"always-ALLOW control correct on {always_allow}/{total}")
    print(f"stacked-halt: {passed}/{total}")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
