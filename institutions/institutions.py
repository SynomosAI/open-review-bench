"""Who has run this bench, and whether "two institutions" is true yet.

`GLOBAL.md` row 7 of the testing table said: one operator, one machine, two platforms. That sentence
is true and it is the whole reason the row could not move. A bench whose independence claim rests on
its own author is not independently tested, and no amount of prose fixes that.

This module is the register, not the testing. It holds one row per institution that has run the full
battery on its own machine, and it refuses the ways that register would lie:

  - a seat keyed to this repository's maintainer key is not a second institution, whatever the row
    calls itself;
  - the same key filed twice is one seat, not two;
  - the same institution and the same key filed twice is one seat, not two;
  - a seat that ran zero stations ran nothing;
  - a seat with no jurisdiction cannot be placed, and "somewhere" is not a jurisdiction;
  - a seat whose row says VERIFIED while `claims/outside_receipts.jsonl` holds no receipt for it is
    a claim made by the party that benefits from it;
  - the register may not say "two institutions" while holding fewer than two distinct ones.

When the register is empty, `--status` says so in one line rather than in a paragraph, because an
empty register is the honest state and a paragraph invites reading it as a near-miss.

    python institutions/institutions.py --status      # how many institutions, in one line
    python institutions/institutions.py --check       # refuse a register that lies
    python institutions/institutions.py --selftest    # the refusals, one by one
    python institutions/institutions.py --register PATH   # read another register, for a station to hand in a bad one
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTER = os.path.join(ROOT, "institutions", "institutions.json")
RECEIPTS = os.path.join(ROOT, "claims", "outside_receipts.jsonl")
SCHEMA = "orb-institutions/1"
MAINTAINER_KEY = "ed25519:658a2ae150e0cbd5"


def load(path=REGISTER):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def receipt_lines(path=RECEIPTS):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def problems(doc, receipts=None):
    """Every way a seat register can be wrong, one sentence each."""
    out = []
    if doc.get("schema") != SCHEMA:
        out.append("the register does not say schema %s" % SCHEMA)
    if not doc.get("maintainer_key"):
        out.append("the register does not name the maintainer key, so nothing can be told apart")
    seats = doc.get("seats")
    if not isinstance(seats, list):
        return out + ["the register has no list of seats"]

    seen_keys, seen_pairs, institutions = set(), set(), set()
    for s in seats:
        sid = s.get("id") or "(no id)"
        for field in ("institution", "key", "jurisdiction", "first_run", "scope"):
            if not str(s.get(field) or "").strip():
                out.append("seat %s has no %s" % (sid, field))
        key = s.get("key") or ""
        if key and key == doc.get("maintainer_key"):
            out.append("seat %s files the maintainer key, which is this repository answering for "
                       "itself" % sid)
        if key:
            if key in seen_keys:
                out.append("seat %s files a key another seat already filed; one key is one seat"
                           % sid)
            seen_keys.add(key)
        pair = (s.get("institution"), key)
        if s.get("institution") and key:
            if pair in seen_pairs:
                out.append("seat %s repeats an institution and key already in the register" % sid)
            seen_pairs.add(pair)
        stations = s.get("stations_run")
        if not isinstance(stations, int) or stations <= 0:
            out.append("seat %s ran %r stations, so it ran nothing" % (sid, stations))
        jur = str(s.get("jurisdiction") or "").strip()
        if jur and len(jur) < 2:
            out.append("seat %s gives %r as a jurisdiction, which cannot be looked up" % (sid, jur))
        if s.get("role") == "maintainer":
            out.append("seat %s is the maintainer under another name" % sid)
        if s.get("verdict") == "VERIFIED" and not s.get("receipt"):
            out.append("seat %s says VERIFIED with no receipt path, which is the beneficiary "
                       "grading its own work" % sid)
    for s in seats:
        if s.get("receipt"):
            got = [r for r in (receipts or []) if r.get("receipt") == s.get("receipt")]
            if not got:
                out.append("seat %s names receipt %s and the ledger holds no such line"
                           % (s.get("id"), s.get("receipt")))
        if s.get("institution"):
            institutions.add(s["institution"])
    if doc.get("claims_two_institutions") and len(institutions) < 2:
        out.append("the register claims two institutions and holds %d" % len(institutions))
    return out


def status(doc):
    seats = doc.get("seats") or []
    inst = sorted({s.get("institution") for s in seats if s.get("institution")})
    if not seats:
        return ("0 seats: one institution has run this bench, and it is the one that wrote it "
                "(%s)" % (doc.get("maintainer_key") or "no key named"))
    return "%d seat(s) over %d institution(s): %s" % (len(seats), len(inst), ", ".join(inst))


def selftest():
    doc = load()
    receipts = receipt_lines()
    base = json.loads(json.dumps(doc))
    checks = {"the register in the tree passes": not problems(base, receipts)}

    def seat(**over):
        s = {"id": "SEAT-02", "institution": "Example University", "key": "ed25519:0011",
             "jurisdiction": "DE", "first_run": "2026-12-09", "stations_run": 66,
             "scope": "the full battery, python 3.12 on ubuntu 24.04", "verdict": "UNVERIFIED"}
        s.update(over)
        return s

    def broken(seat_doc, **doc_over):
        d = json.loads(json.dumps(base))
        d["seats"] = [seat_doc] if seat_doc else []
        d.update(doc_over)
        return " | ".join(problems(d, receipts))

    checks["the maintainer key filed as a seat is refused"] = "maintainer key" in broken(
        seat(key=base["maintainer_key"]))
    d = json.loads(json.dumps(base))
    d["seats"] = [seat(), seat(id="SEAT-03")]
    checks["the same key twice is refused"] = "one key is one seat" in " | ".join(problems(d, receipts))
    checks["a seat that ran nothing is refused"] = "ran nothing" in broken(seat(stations_run=0))
    checks["a seat with no jurisdiction is refused"] = "no jurisdiction" in broken(
        seat(jurisdiction=""))
    checks["a seat with no scope is refused"] = "no scope" in broken(seat(scope=""))
    checks["a seat with no key is refused"] = "no key" in broken(seat(key=""))
    checks["the maintainer in a second hat is refused"] = "another name" in broken(
        seat(role="maintainer"))
    checks["VERIFIED with no receipt is refused"] = "beneficiary" in broken(seat(verdict="VERIFIED"))
    checks["a receipt the ledger does not hold is refused"] = "no such line" in broken(
        seat(receipt="claims/outside_receipts.jsonl#999"))
    checks["wanting two institutions with one is refused"] = "holds 1" in broken(
        seat(), claims_two_institutions=True)
    d = json.loads(json.dumps(base))
    d["seats"] = [seat(), seat(id="SEAT-03", institution="Other Lab", key="ed25519:0022")]
    checks["two distinct institutions pass"] = not problems(d, receipts)
    checks["an empty register is not an error"] = not problems(
        {"schema": SCHEMA, "maintainer_key": MAINTAINER_KEY, "seats": []}, receipts)

    ok = sum(1 for v in checks.values() if v)
    for k, v in checks.items():
        print(("  ok   " if v else "  FAIL ") + k)
    print("%d/%d checks" % (ok, len(checks)))
    return ok == len(checks)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--register", default=REGISTER)
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    doc = load(a.register)
    if a.status:
        print(status(doc))
        return
    issues = problems(doc, receipt_lines())
    if issues:
        for i in issues:
            print("  " + i)
        sys.exit(2)
    print("seats: %s; 0 problem(s)" % status(doc))


if __name__ == "__main__":
    main()