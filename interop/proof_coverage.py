#!/usr/bin/env python3
"""Proof-coverage matrix for the seven WIMSE-shaped adversarial chains.

`interop/proof_gap.py` (R18) counts the proof material and demonstrates what an
HMAC over *our own construction* can and cannot do. This file is the per-case and
per-hop register that the P0 review asked for: what proof the case would need,
which object it would be over, what material is actually present, which verifier
would judge it, the expected and actual results, and the missing item.

It is a register, not a promotion. On 2026-12-21 every one of the seven cases and
every one of the 22 hops has NO proof material: the chains are unsigned JSON and
the structural rules decide them. So every status is ABSENT, cryptographic
verification is 0 of 7, and the gate REFUSES any claim that the chain is
cryptographically verified. A PASS in this file only ever describes a structural
rejection; it never becomes a cryptographic result.

    python3 interop/proof_coverage.py --write   # write interop/proof_coverage.json
    python3 interop/proof_coverage.py --check   # recompute and compare, print summary
    python3 interop/proof_coverage.py --selftest
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import proof_gap as G  # noqa: E402
import wimse_vectors as W  # noqa: E402

OUT = os.path.join(HERE, "proof_coverage.json")
MATERIAL_KINDS = ("signature", "certificate", "timestamp", "witness")
CASE_FIELDS = ("id", "input_object", "hops", "expected_proof_type", "material",
               "verifier", "expected_result", "actual_structural_result",
               "actual_cryptographic_result", "missing", "status")


def _hops(cases, baseline=None):
    """One row per hop, with the proof-shaped fields it actually carries."""
    rows = []
    for name in ["baseline"] + list(cases):
        if name == "baseline":
            chain = baseline if baseline is not None else W.baseline()
        else:
            chain = cases[name]()
        for i, hop in enumerate(chain):
            found = [f for f in G.PROOF_FIELDS if f in hop]
            rows.append({
                "id": "%s[%d]" % (name, i),
                "case": name,
                "index": i,
                "issuer": hop.get("issuer"),
                "subject": hop.get("subject"),
                "proof_fields_present": found,
                "proof_artifact": "ABSENT" if not found else "PRESENT (unverified)",
                "status": "ABSENT" if not found else "PRESENT",
            })
    return rows


def _cases(cases, hops):
    """One row per adversarial case. Status is derived from its hops, not typed."""
    rows = []
    for name in cases:
        chain = cases[name]()
        by_case = [h for h in hops if h["case"] == name]
        material = any(h["proof_fields_present"] for h in by_case)
        rejections = W.rejections(chain)
        rows.append({
            "id": name,
            "input_object": "interop/wimse_vectors.py::CASES[%r]() (%d hop(s))" % (name, len(chain)),
            "hops": len(chain),
            "expected_proof_type": "a digital signature over each delegation hop (the draft's proof form; not present in our fixtures)",
            "material": {k: "ABSENT" for k in MATERIAL_KINDS},
            "verifier": "NONE — no verifier for the draft's tokens exists here; proof_gap.verify() verifies only our own HMAC construction",
            "expected_result": "reject",
            "actual_structural_result": ("reject: " + "; ".join(rejections)) if rejections else "NOT REJECTED",
            "actual_cryptographic_result": "NOT EVALUATED — ABSENT" if not material else "material present but no verifier has judged it",
            "missing": ["signed hop (sig/signature/jws/cose)",
                        "issuer certificate / public key binding",
                        "timestamp or freshness witness",
                        "named verifier that accepts the draft's format and its negative controls"],
            "status": "ABSENT" if not material else "PRESENT",
        })
    return rows


def _negative_tests():
    """The negative controls from the task list; only the HMAC ones exist to run."""
    base = W.baseline()
    signed = G.attach(base)
    tamper = not G.verify(G.tamper(G.attach(base)))
    wrong_key = not G.verify(signed, b"other")
    wide = G.attach(W.CASES["widened scope"]())
    wide_accepted = G.verify(wide)
    wide_structural = "widened scope" in W.rejections(W.CASES["widened scope"]())
    return [
        {"id": "tamper payload", "scope": "our own HMAC construction, not WIMSE",
         "expected": "verify() is False after the payload is changed post-attachment",
         "observed": tamper, "status": "PASS" if tamper else "FAIL"},
        {"id": "wrong key", "scope": "our own HMAC construction, not WIMSE",
         "expected": "verify() is False under another key",
         "observed": wrong_key, "status": "PASS" if wrong_key else "FAIL"},
        {"id": "widened scope still signed", "scope": "our own HMAC construction, not WIMSE",
         "expected": "the HMAC accepts the widened chain while structural rules still reject it",
         "observed": {"hmac_accepts": wide_accepted, "structural_rejects": wide_structural},
         "status": "PASS" if (wide_accepted and wide_structural) else "FAIL"},
        {"id": "wrong issuer", "scope": "WIMSE proof", "expected": "refuse",
         "observed": None, "status": "NOT_RUN",
         "why": "ABSENT: no signature and no issuer key exist to verify"},
        {"id": "expired or invalid timestamp", "scope": "WIMSE proof", "expected": "refuse",
         "observed": None, "status": "NOT_RUN",
         "why": "ABSENT: no timestamp material exists; `expires` is only a structural field"},
        {"id": "wrong subject or scope", "scope": "WIMSE proof", "expected": "refuse",
         "observed": "structural widened-scope rejection only", "status": "NOT_RUN",
         "why": "ABSENT: no signed subject/scope binding exists to verify"},
        {"id": "replayed nonce", "scope": "WIMSE proof", "expected": "reject a replayed token",
         "observed": "structural duplicate-nonce rejection only", "status": "NOT_RUN",
         "why": "ABSENT: no proof or replay ledger exists to verify cryptographically"},
    ]


def build(cases=None, baseline=None):
    cases = W.CASES if cases is None else cases
    hops = _hops(cases, baseline)
    case_rows = _cases(cases, hops)
    material = sum(len(h["proof_fields_present"]) for h in hops)
    rejected = sum(1 for c in case_rows if c["actual_structural_result"].startswith("reject"))
    # No verifier for the draft's format exists in this tree. Adding a proof-shaped
    # field to a fixture must not promote anything: only a named verifier's result
    # can do that, and there is none, so this stays 0 by construction.
    verified = 0
    summary = {
        "cases": len(case_rows),
        "cases_absent": sum(1 for c in case_rows if c["status"] == "ABSENT"),
        "hops": len(hops),
        "hops_with_proof_material": sum(1 for h in hops if h["proof_fields_present"]),
        "proof_fields_counted": material,
        "structural_cases_rejected": rejected,
        "cryptographic_cases_verified": verified,
        "witness_receipts": 0,
    }
    gate = {
        "verdict": "REFUSE",
        "claim": "the seven WIMSE-shaped cases are cryptographically verified",
        "reason": ("proof material is ABSENT on every hop (0 of 22 hops carry any proof field) and no "
                   "draft-format verifier exists here; a structural rejection is not cryptographic verification"),
        "required_before_any_verified_claim": [
            "proof-shaped material on each hop (signature or equivalent)",
            "a verifier named and run against the material",
            "positive and negative results recorded per case",
        ],
        "claims_allowed": [],
    }
    return {
        "schema": "orb.proof-coverage/1",
        "note": ("per-case and per-hop register over interop/wimse_vectors.py; it records ABSENT, not "
                 "verified. Derived by interop/proof_coverage.py --write; do not hand-edit."),
        "summary": summary,
        "claim_gate": gate,
        "cases": case_rows,
        "hops": hops,
        "negative_tests": _negative_tests(),
    }


def check():
    actual = build()
    try:
        stored = json.load(open(OUT, encoding="utf-8"))
    except (OSError, ValueError) as e:
        print("FAIL cannot read interop/proof_coverage.json: %s" % e)
        return 2
    if stored != actual:
        print("FAIL interop/proof_coverage.json differs from a fresh build; run --write")
        return 2
    s = actual["summary"]
    ok = (s["cases"] == 7 and s["hops"] == 22 and s["hops_with_proof_material"] == 0
          and s["cases_absent"] == 7 and s["cryptographic_cases_verified"] == 0
          and s["structural_cases_rejected"] == 7 and actual["claim_gate"]["verdict"] == "REFUSE")
    print("cases=%d" % s["cases"])
    print("cases with ABSENT proof=%d" % s["cases_absent"])
    print("hops=%d" % s["hops"])
    print("hops with proof material=%d" % s["hops_with_proof_material"])
    print("cryptographic cases verified=%d" % s["cryptographic_cases_verified"])
    print("claim gate=%s" % actual["claim_gate"]["verdict"])
    print("ok=%s" % str(ok).lower())
    return 0 if ok else 2


def selftest():
    d = build()
    c = {}
    c["there_are_seven_cases"] = d["summary"]["cases"] == 7
    c["there_are_22_hops"] = d["summary"]["hops"] == 22
    c["every_hop_has_a_unique_id"] = len({h["id"] for h in d["hops"]}) == len(d["hops"])
    c["every_case_has_every_required_field"] = all(all(k in row for k in CASE_FIELDS) for row in d["cases"])
    c["the_count_is_derived_from_the_chains"] = (
        d["summary"]["hops_with_proof_material"] ==
        sum(G.proof_material(ch) for _n, ch in G.chains()))
    # Negative control: add a proof-shaped field to one hop and the count must move.
    fake = [dict(h) for h in W.baseline()]
    fake[0]["sig"] = "not-verified"
    injected = build(baseline=fake)
    c["a_proof_shaped_field_is_counted_not_ignored"] = (
        injected["summary"]["hops_with_proof_material"] == 1)
    c["a_proof_shaped_field_does_not_raise_cryptographic_verification"] = (
        injected["summary"]["cryptographic_cases_verified"] == 0
        and injected["claim_gate"]["verdict"] == "REFUSE")
    c["structural_rejection_is_not_cryptographic_verification"] = (
        d["summary"]["structural_cases_rejected"] == 7
        and d["summary"]["cryptographic_cases_verified"] == 0)
    n = {t["id"]: t for t in d["negative_tests"]}
    c["the_hmac_negatives_actually_ran_and_passed"] = all(
        n[k]["status"] == "PASS" for k in ("tamper payload", "wrong key", "widened scope still signed"))
    c["the_wimse_negative_tests_are_not_run_not_passed"] = all(
        n[k]["status"] == "NOT_RUN" for k in ("wrong issuer", "expired or invalid timestamp",
                                             "wrong subject or scope", "replayed nonce"))
    c["every_case_is_absent_while_no_material_exists"] = all(row["status"] == "ABSENT" for row in d["cases"])
    ok = all(c.values())
    print(json.dumps({"ok": ok, "checks": c}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


def main(argv=None):
    argv = argv or sys.argv[1:]
    if "--write" in argv:
        payload = build()
        with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=1)
            fh.write("\n")
        print("wrote interop/proof_coverage.json: cases=%d hops=%d with_material=%d"
              % (payload["summary"]["cases"], payload["summary"]["hops"],
                 payload["summary"]["hops_with_proof_material"]))
        return 0
    if "--selftest" in argv:
        return selftest()
    return check()


if __name__ == "__main__":
    raise SystemExit(main())
