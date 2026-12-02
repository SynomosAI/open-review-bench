#!/usr/bin/env python3
"""AIVS's two record shapes, against the two record shapes we already have.

The W3C community group's launch message pointed at a GitHub path that did not resolve on 2026-12-02;
the specification itself is on datatracker as an individual Internet-Draft, and that is what this reads
(it transcribes, it does not fetch - the field lists below were typed from the draft's sections, with
their numbers). Two comparisons, both of them field-set arithmetic, no judgement of the draft:

  1. their audit row (7 fields, canonical-JSON SHA-256, prev_hash chain) against one of our ledger rows
     (records/all.jsonl, canonical-JSON SHA-256 over the row minus its digest, prev chain)
  2. their AIVS-Micro (6 fields, signature may be "unsigned") against our eight-field receipt

    python interop/aivs_probe.py             # regenerate interop/aivs_probe.json
    python interop/aivs_probe.py --check
    python interop/aivs_probe.py --selftest
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SPEC = os.path.join(HERE, "samples", "aivs-spec-fields.json")
OUT = os.path.join(HERE, "aivs_probe.json")
LEDGER = os.path.join(ROOT, "records", "all.jsonl")
LEVELS = os.path.join(ROOT, "claims", "evidence_levels.py")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def first_row():
    with open(LEDGER, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                return json.loads(line)
    return {}


def receipt_keys():
    """Read the eight field names from the module that enforces them, rather than retyping them."""
    ns = {}
    with open(LEVELS, encoding="utf-8") as f:
        src = f.read()
    i = src.index("RECEIPT_KEYS")
    j = src.index(")", i)
    block = src[src.index("(", i):j + 1]
    exec("RECEIPT_KEYS = " + block, ns)
    return list(ns["RECEIPT_KEYS"])


def mapped(their_fields, our_fields, table):
    """Which of their fields our shape already supplies, by an explicit name mapping."""
    return {"supplied": [f for f in their_fields if table.get(f) in our_fields],
            "absent": [f for f in their_fields if table.get(f) not in our_fields],
            "our_name": {f: table.get(f) for f in their_fields if table.get(f) in our_fields}}


def probe():
    spec = load(SPEC)
    row = first_row()
    ours_row = sorted(row.keys())
    rk = receipt_keys()
    micro = spec["micro_fields"]["fields"]
    micro_map = {"url": None, "dom_hash": None, "timestamp": None, "signature": None,
                 "scanner_version_hash": None, "scan_origin": None}
    row_map = {"row_id": None, "session_id": None, "action_type": "kind", "tool_name": None,
               "cost_cents": None, "timestamp": "at", "prev_hash": "prev"}
    both_chain = {"ours": "digest = sha256(canonical json of the row minus its digest); prev names the "
                          "previous row's digest",
                  "theirs": "row_hash = sha256(canonical json of exactly seven named fields); prev_hash is "
                            "one of those seven, so the previous hash is inside the hashed input"}
    return {
        "probe": "AIVS's record shapes, against ours",
        "source": spec["_source"],
        "what_this_is_not": ["a conformance test: we have no AIVS verifier",
                             "a verdict on draft-stone-aivs",
                             "an implementation of the format"],
        "audit_row": {
            "their_fields": spec["audit_row_fields"]["fields"],
            "our_row_fields": ours_row,
            "mapping": mapped(spec["audit_row_fields"]["fields"], ours_row, row_map),
            "same_primitive": "SHA-256 over canonical JSON, chained by a previous hash - both sides use "
                              "this; the field lists differ, so the digests are not interchangeable",
            "why_not_interchangeable": "five of their seven inputs are not in our row (row_id, "
                                       "session_id, tool_name, cost_cents, and prev_hash under that "
                                       "name); their prev_hash is inside the hashed input, ours is "
                                       "outside it (our digest excludes the digest itself)",
            "convertible_without_inventing": False,
        },
        "micro": {
            "their_fields": micro,
            "our_receipt_fields": rk,
            "mapping": mapped(micro, rk, micro_map),
            "overlap": sorted(set(micro) & set(rk)),
            "their_signature_is_optional": spec["micro_fields"]["signature_optional"],
            "our_stance": "the receipt schema has no signature field at all, so their 'unsigned' case is "
                          "the only case we could ever occupy",
            "convertible_without_inventing": False,
        },
        "their_own_limits": spec["self_stated_limits"]["items"],
        "verdict": "same primitive, different field lists; neither is a subset of the other",
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    got = probe()
    text = json.dumps(got, ensure_ascii=False, indent=1) + "\n"
    if a.check:
        if not os.path.exists(OUT):
            print("FAIL no interop/aivs_probe.json on disk")
            return 2
        with open(OUT, encoding="utf-8") as f:
            if f.read() != text:
                print("FAIL aivs_probe.json does not match what the inputs produce")
                return 2
        print("%s: %s" % (got["probe"], got["verdict"]))
        return 0
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print("%s: %s" % (got["probe"], got["verdict"]))
    return 0


def selftest():
    c = {}
    p = probe()
    c["their_row_has_seven_fields"] = len(p["audit_row"]["their_fields"]) == 7
    c["our_row_supplies_three_of_them"] = len(p["audit_row"]["mapping"]["supplied"]) == 3
    c["the_absent_four_are_named"] = set(p["audit_row"]["mapping"]["absent"]) == {
        "row_id", "session_id", "tool_name", "cost_cents"}
    c["prev_hash_is_not_prev"] = p["audit_row"]["mapping"]["our_name"]["prev_hash"] == "prev"
    c["conversion_is_refused"] = p["audit_row"]["convertible_without_inventing"] is False
    c["micro_has_six_fields"] = len(p["micro"]["their_fields"]) == 6
    c["micro_overlaps_the_receipt_in_nothing"] = p["micro"]["overlap"] == []
    c["receipt_has_eight_fields"] = len(p["micro"]["our_receipt_fields"]) == 8
    c["their_signature_is_optional"] = "unsigned" in p["micro"]["their_signature_is_optional"]
    c["the_receipt_names_no_signature"] = "signature" not in p["micro"]["our_receipt_fields"]
    ok = all(c.values())
    print(json.dumps({"ok": ok, "checks": c}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
