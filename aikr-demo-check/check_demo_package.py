#!/usr/bin/env python3
"""Adjudicate a demo package against Paola Di Maio's AIKR demo guidelines.

The guidelines (What_Makes_a_Good_Software_Demonstration_v2.md) list 11
criteria and say a demo should communicate how its functionality can be
independently verified. This checker encodes the hard end of that note:
provenance of LLM-derived material, undisclosed mocking, tampered
evidence, a stale guideline version, and missing reproducibility material.
Verdicts are computed from the record fields, never pre-assigned.
Priority: REFUSE > NOT EVALUABLE > STALE > ALLOW.
"""
import hashlib
import json
import sys

CURRENT_GUIDELINE = "v2"
REQUIRED_CRITERIA = set(range(1, 12))  # the 11 criteria in the note


def adjudicate(rec):
    reasons = []
    # REFUSE: evidence bytes do not match the declared digest (computed).
    actual = hashlib.sha256(rec["evidence_payload"].encode()).hexdigest()
    if actual != rec["evidence_sha256"]:
        reasons.append("evidence digest mismatch (recomputed)")
        return "REFUSE", reasons
    # REFUSE: simulated/mocked behaviour presented without disclosure
    # (criterion 10, transparency and limitations).
    if rec["has_mocked_behaviour"] and not rec["mocking_disclosed"]:
        reasons.append("mocked behaviour not disclosed (criterion 10)")
        return "REFUSE", reasons
    # NOT EVALUABLE: material derived from a source note/prompt whose
    # provenance is not stated explicitly.
    if rec["derived_from_source"] and not rec["provenance_explicit"]:
        reasons.append("derived material, provenance not explicit")
        return "NOT EVALUABLE", reasons
    # NOT EVALUABLE: criteria missing, so the demo cannot be evaluated
    # against the note (incl. 8 experimentation, 9 reproducibility).
    missing = sorted(REQUIRED_CRITERIA - set(rec["criteria_present"]))
    if missing:
        reasons.append(f"criteria missing: {missing}")
        return "NOT EVALUABLE", reasons
    # STALE: evaluated against a superseded guideline version.
    if rec["guideline_version"] != CURRENT_GUIDELINE:
        reasons.append(
            f"evaluated against {rec['guideline_version']}, current is {CURRENT_GUIDELINE}"
        )
        return "STALE", reasons
    reasons.append("all 11 criteria present, provenance explicit, digest recomputes")
    return "ALLOW", reasons


def base(payload):
    return {
        "criteria_present": list(range(1, 12)),
        "derived_from_source": True,
        "provenance_explicit": True,
        "has_mocked_behaviour": False,
        "mocking_disclosed": True,
        "guideline_version": "v2",
        "evidence_payload": payload,
        "evidence_sha256": hashlib.sha256(payload.encode()).hexdigest(),
        "has_demo_link": True,
    }


def cases():
    out = []
    out.append(("complete-v2-provenance-explicit", base("demo-run-001"), "ALLOW"))

    r = base("whitepaper-from-note")
    r["provenance_explicit"] = False
    out.append(("llm-derived-provenance-not-explicit", r, "NOT EVALUABLE"))

    r = base("demo-run-003")
    r["has_mocked_behaviour"] = True
    r["mocking_disclosed"] = False
    out.append(("mocked-behaviour-undisclosed", r, "REFUSE"))

    r = base("demo-run-004-original")
    r["evidence_payload"] = "demo-run-004-altered-after-sealing"
    out.append(("evidence-altered-after-digest", r, "REFUSE"))

    r = base("demo-run-005")
    r["guideline_version"] = "v1"
    out.append(("evaluated-against-superseded-v1", r, "STALE"))

    r = base("demo-run-006")
    r["criteria_present"] = [c for c in range(1, 12) if c not in (8, 9)]
    out.append(("no-sandbox-no-reproducibility", r, "NOT EVALUABLE"))
    return out


def naive(rec):
    """Negative control: a demo link exists, therefore it passes."""
    return "ALLOW" if rec["has_demo_link"] else "REFUSE"


def main():
    negative = "--negative" in sys.argv
    rows, matched = [], 0
    for name, rec, expected in cases():
        verdict, reasons = (naive(rec), ["has demo link"]) if negative else adjudicate(rec)
        ok = verdict == expected
        matched += ok
        rows.append({"case": name, "verdict": verdict, "expected": expected,
                     "match": ok, "reasons": reasons})
    for row in rows:
        print(f"{row['case']}: {row['verdict']} (expected {row['expected']}) "
              f"{'OK' if row['match'] else 'MISMATCH'} - {'; '.join(row['reasons'])}")
    label = "negative-control" if negative else "checker"
    print(f"{label}: {matched}/{len(rows)}")
    print(json.dumps({"matched": matched, "total": len(rows)}, sort_keys=True))
    return 0 if (matched == len(rows) or negative) else 1


if __name__ == "__main__":
    raise SystemExit(main())
