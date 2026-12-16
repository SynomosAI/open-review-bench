#!/usr/bin/env python3
"""The door an outsider's receipt goes through, and the checks it must survive.

The invitation (outreach/review-request.md) asks a stranger to run two commands and write one line
into `claims/outside_receipts.jsonl`. Before this file existed, that line would have arrived as prose
in an issue and "we now have an external review" would have been a claim made by the person who
benefits from it. Now the line is a record with the same eight fields our validator already demands,
and it enters the ledger only if that validator accepts it.

Deliberately *not* invented here: no extra fields, no extra vocabulary. A second set of rules is a
second set of rules, and this repository has been bitten by exactly that before (L3: two renderings
of the same fact disagreeing). The only checks added on top of the existing validator are ones that
cannot misfire on a stranger following the letter:

  - an account that maintains this repository is never "independent";
  - a receipt that declares itself an example is refused;
  - the same person filing twice for the same claim and the same scope is not a second reviewer.

On 2026-12-03 one field was added, and it is the exception that proves the rule: `identity`, because
the existing `reviewer` string was exactly what g7 in `gaming/vectors.json` described - a name the
filer chose for themselves, carrying nothing another person could check. `receive/identity.py` now
decides which identity blocks count (a key fingerprint, an organisation's domain, a persistent
identifier, a signed page) and refuses `username-only` by name. A receipt that passes is `checkable`,
not `checked by us`.

What this cannot do: it cannot check that the reviewer is who they say. Independence is a fact about
the world; what is checkable is whether the receipt says enough to be argued with. The commit the
reviewer ran on lives in the free-text `scope` field, which is a known weakness - a receipt can be
complete and still not say which commit it was about.

    python receive/ingest.py                    # what the ledger holds now
    python receive/ingest.py --check            # refuses a malformed ledger; an empty one is fine
    python receive/ingest.py --add r.json       # validate, then append one receipt
    python receive/ingest.py --selftest

Exit codes: 0 ok, 2 refused, 3 unreadable.
"""
import argparse
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LEDGER = os.path.join(ROOT, "claims", "outside_receipts.jsonl")


def levels_module():
    spec = importlib.util.spec_from_file_location(
        "orb_evidence_levels", os.path.join(ROOT, "claims", "evidence_levels.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def identity_module():
    spec = importlib.util.spec_from_file_location("orb_identity", os.path.join(HERE, "identity.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def load():
    if not os.path.exists(LEDGER):
        return []
    out = []
    with open(LEDGER, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    out.append({"__unparsable_line__": n})
    return out


def refusals(r, existing=None):
    """Why this receipt may not enter the ledger. Empty list means it may."""
    L = levels_module()
    if r.get("category") in L.REGISTRY_CATEGORIES:
        # Outside-rerun registry entry (auto_record.py), not a claim review: it is
        # validated on the registry fields and carries no identity declaration, so
        # demanding one would fabricate a review. It never counts toward E3/E4.
        return list(L.receipt_problems([r]))
    out = list(L.receipt_problems([r]))  # the eight fields, and the independence vocabulary
    if out:
        return out
    I = identity_module()
    for b in I.problems(r.get("identity")):
        out.append(b)
    if out:
        return out
    who = str(r.get("reviewer") or "").strip()
    if r.get("independence") == "independent" and who in L.MAINTAINERS:
        out.append("%s maintains this repository, so a receipt from that account is not independent"
                   % who)
    if "example" in str(r.get("review_status") or "").lower():
        out.append("this receipt declares itself an example, so it cannot enter the ledger")
    if existing is not None:
        for e in existing:
            if (e.get("reviewer") == who and e.get("claim") == r.get("claim")
                    and e.get("scope") == r.get("scope")):
                out.append("%s already filed this receipt (%s, same scope); a repeat is not a "
                           "second reviewer" % (who, r.get("claim")))
                break
            same = ((e.get("identity") or {}).get("pointer"),
                    (e.get("identity") or {}).get("basis"))
            now = ((r.get("identity") or {}).get("pointer"), (r.get("identity") or {}).get("basis"))
            if same == now and e.get("claim") == r.get("claim") and e.get("scope") == r.get("scope"):
                # 换了个名字、同一个可核验的指针，同一条主张同一范围——还是同一个人，不是第二位复核者。
                out.append("this identity (%s) already filed this receipt (%s, same scope); one "
                           "pointer is one reviewer" % (now[0], r.get("claim")))
                break
    return out


def add(path):
    try:
        r = json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError) as e:
        print("FAIL cannot read %s: %s" % (path, e))
        return 3
    bad = refusals(r, load())
    if bad:
        print("REFUSED %s" % path)
        for b in bad:
            print("  " + b)
        return 2
    os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
    with open(LEDGER, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
    print("accepted %s <- %s (claim %s, %s)"
          % (os.path.basename(LEDGER), os.path.basename(path), r.get("claim"),
             r.get("independence")))
    return 0


def check():
    rows = load()
    bad = []
    for i, r in enumerate(rows, 1):
        if "__unparsable_line__" in r:
            bad.append("line %d is not JSON" % r["__unparsable_line__"])
            continue
        for b in refusals(r, None):
            bad.append("receipt %d: %s" % (i, b))
    if bad:
        for b in bad:
            print("FAIL " + b)
        return 2
    registry = sum(1 for r in rows if r.get("category"))
    print("%d receipt(s) in the ledger (%d outside-rerun registry entries, validated on the "
          "registry fields and counting toward no claim level; %d claim reviews carrying the "
          "eight fields and an identity block); none of this proves a reviewer is that person, "
          "and none of it was checked by us" % (len(rows), registry, len(rows) - registry))
    return 0


# The example from the letter, used only to test acceptance. Never written to the ledger.
GOOD = {
    "claim": "R7", "reviewer": "a-reviewer-neither-of-us",
    "affiliation": "independent", "coi": "none declared",
    "scope": "ran linkcheck.py and outward_check.py --check on 3f2a9c1d",
    "evidence_source": "own run", "review_status": "reviewed", "independence": "independent",
    "identity": {"basis": "organization-domain", "pointer": "acme.example.org"},
}


def selftest():
    checks = {}
    checks["an_empty_ledger_is_valid"] = check() == 0
    checks["a_registry_entry_needs_no_identity_block"] = refusals(
        {"id": "bench-1-x", "date": "2026-12-16", "runner": "outsider",
         "category": "bench_outside_run", "material": "probe", "pin": "abc",
         "environment": "Linux", "result": "1/1", "scope": "self-test only",
         "unused_reason": "no claim raised on it"}) == []
    checks["the_letter_example_is_accepted"] = refusals(GOOD) == []
    checks["a_blank_field_is_refused"] = bool(refusals(dict(GOOD, coi="")))
    checks["a_maintainer_account_is_refused"] = bool(
        refusals(dict(GOOD, reviewer="stevenzhao07")))
    checks["an_invented_independence_value_is_refused"] = bool(
        refusals(dict(GOOD, independence="outside")))
    checks["a_self_declared_example_is_refused"] = bool(
        refusals(dict(GOOD, review_status="example")))
    checks["a_duplicate_is_not_counted_twice"] = bool(refusals(GOOD, [dict(GOOD)]))
    # g7：把「给我一个用户名」当成一份回执的旧形状，现在必须被点名拒绝。
    checks["a_receipt_with_a_bare_username_is_refused"] = bool(
        refusals(dict(GOOD, identity={"basis": "username-only", "pointer": "alice"})))
    checks["a_receipt_with_no_identity_block_is_refused"] = bool(
        refusals({k: v for k, v in GOOD.items() if k != "identity"}))
    checks["a_key_fingerprint_counts_as_identity"] = refusals(
        dict(GOOD, identity={"basis": "public-key",
                             "pointer": "9F2A1C7B44D08E156B332A9071CF08DD3E445B11"})) == []
    checks["the_same_pointer_is_one_reviewer_not_two"] = bool(
        refusals(dict(GOOD, reviewer="someone-else"), [dict(GOOD)]))
    # The letter offers a template, so compare the fields it names, not the words in them.
    import re
    letter = open(os.path.join(ROOT, "outreach", "review-request.md"), encoding="utf-8").read()
    m = re.search(r"```json\n(.*?)```", letter, re.S)
    block = json.loads(m.group(1)) if m else {}
    checks["the_letter_block_names_the_same_fields"] = set(block) == set(GOOD)
    good = all(checks.values())
    print(json.dumps({"ok": good, "checks": checks}, ensure_ascii=False, indent=2))
    return 0 if good else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--add")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if a.add:
        return add(a.add)
    if a.check:
        return check()
    rows = load()
    if a.json:
        print(json.dumps({"tool": "receive/ingest.py", "receipts": rows},
                         ensure_ascii=False, indent=2))
        return 0
    if not rows:
        print("the ledger is empty: no external receipt exists, and every level above E2 is out of reach")
        return 0
    who = sorted({r.get("reviewer", "?") for r in rows})
    print("%d receipt(s) from %d reviewer(s): %s" % (len(rows), len(who), ", ".join(who)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
