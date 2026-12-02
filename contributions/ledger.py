#!/usr/bin/env python3
"""A contribution record that counts effects, not filings.

gaming/vectors.json g8 named the shape of the attack before we had anything to attack: "inflate the
contribution record with splits and duplicate filings". Until today the answer was that no record
existed - `interop/filed.jsonl` is 0 bytes - and the honest note was that the *first* record we built
would decide whether the hole ever opened. This is that record, written before the first filing so
that padding has to fight a rule instead of a habit.

The rule is one sentence: **a row is not a contribution; an effect is.** A filing names what changed
in the tree or in the record, the vocabulary is fixed, and the same effect on the same artifact by
the same person is one contribution no matter how many rows are filed for it.

Refused by name:

  - a row whose `effect` is outside the fixed vocabulary (a label is not a contribution);
  - a row with no artifact or evidence that exists (a path that is not in the tree, a URL that is
    not `https://`);
  - a second filing of the same (contributor, effect, artifact) — a duplicate;
  - a parent and its `split_of` children counted together — a split, which inflates the total;
  - a row that is `split_of` a row which does not exist — an orphan split.

The count printed is the number of distinct (contributor, effect, artifact) triples, never the number
of rows. With an empty ledger that is zero, and zero is the answer this repository should be
comfortable printing.

    python contributions/ledger.py              # how many effects, from how many rows
    python contributions/ledger.py --check      # refuse a padded or broken ledger
    python contributions/ledger.py --add r.json # one row, validated
    python contributions/ledger.py --selftest

Exit codes: 0 ok, 2 refused, 3 unreadable.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LEDGER = os.path.join(HERE, "ledger.jsonl")

# The vocabulary is what an effect can be. It is deliberately short: each word means a change someone
# else can point at, and none of them mean "was involved".
EFFECTS = ("text-change", "test-added", "bug-reproduced", "artifact-located", "record-corrected")

KEYS = ("contributor", "effect", "artifact", "evidence", "what")


def load(path=LEDGER):
    if not os.path.exists(path):
        return []
    rows = []
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    rows.append({"__unparsable_line__": n})
    return rows


def _exists(root, artifact):
    """A path must be in the tree; a location may be an https URL, which we do not fetch here."""
    a = str(artifact or "").strip()
    if a.startswith("https://"):
        return len(a) > len("https://")
    return os.path.exists(os.path.join(root, a))


def _triple(r):
    return (str(r.get("contributor") or "").strip(), str(r.get("effect") or "").strip(),
            str(r.get("artifact") or "").strip())


def problems(rows, root=ROOT):
    """Why this ledger may not be printed as a contribution record. Empty list means it may."""
    out = []
    seen = {}
    ids = {r.get("id") for r in rows if r.get("id")}
    for i, r in enumerate(rows, 1):
        if "__unparsable_line__" in r:
            out.append("line %d is not JSON" % r["__unparsable_line__"])
            continue
        who = str(r.get("contributor") or "row #%d" % i)
        missing = [k for k in KEYS if str(r.get(k) or "").strip() == ""]
        if missing:
            out.append("%s: missing %s" % (who, ", ".join(missing)))
            continue
        if r["effect"] not in EFFECTS:
            out.append("%s: effect %r is not one of %s - a label is not a contribution"
                       % (who, r["effect"], ", ".join(EFFECTS)))
        if not _exists(root, r["artifact"]):
            out.append("%s: artifact %r is neither a path in the tree nor an https location"
                       % (who, r["artifact"]))
        if not _exists(root, r["evidence"]):
            out.append("%s: evidence %r does not exist, so the effect cannot be checked"
                       % (who, r["evidence"]))
        if r.get("split_of"):
            if r["split_of"] not in ids:
                out.append("%s: split_of %r names no row - an orphan split"
                           % (who, r["split_of"]))
            else:
                out.append("%s: split_of %r - a parent and its parts counted together inflate the "
                           "record; file the effect once" % (who, r["split_of"]))
        t = _triple(r)
        if t in seen:
            out.append("%s: same contributor, effect and artifact as row %d - a duplicate is not a "
                       "second contribution" % (who, seen[t]))
        else:
            seen[t] = i
    return out


def count(rows):
    """Distinct effects: (contributor, effect, artifact). Rows are filings, not contributions."""
    return len({_triple(r) for r in rows if "__unparsable_line__" not in r})


def add(path):
    try:
        r = json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError) as e:
        print("FAIL cannot read %s: %s" % (path, e))
        return 3
    bad = problems(load() + [r])
    if bad:
        print("REFUSED %s" % path)
        for b in bad:
            print("  " + b)
        return 2
    with open(LEDGER, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
    print("accepted one filing; %d distinct effect(s) on record" % count(load()))
    return 0


def check():
    rows = load()
    bad = problems(rows)
    if bad:
        for b in bad:
            print("FAIL " + b)
        return 2
    print("%d filing(s), %d distinct effect(s); the count is of effects, never of rows"
          % (len(rows), count(rows)))
    return 0


GOOD = {"contributor": "a-stranger", "effect": "bug-reproduced",
        "artifact": "linkcheck.py", "evidence": "linkcheck.py",
        "what": "a broken link that the checker reported and the run reproduced"}


def selftest():
    checks = {}
    checks["an_empty_ledger_is_valid_and_counts_zero"] = (
        problems([]) == [] and count([]) == 0)
    checks["one_row_one_effect"] = problems([GOOD]) == [] and count([GOOD]) == 1
    checks["a_label_is_not_a_contribution"] = bool(
        problems([dict(GOOD, effect="involved")]))
    checks["a_duplicate_filing_is_refused"] = bool(problems([GOOD, dict(GOOD)]))
    checks["a_split_is_refused"] = bool(
        problems([dict(GOOD, id="p"), dict(GOOD, id="c", split_of="p",
                                           artifact="gaming/vectors.py")]))
    checks["an_orphan_split_is_refused"] = bool(
        problems([dict(GOOD, split_of="no-such-row")]))
    checks["an_artifact_that_is_not_in_the_tree_is_refused"] = bool(
        problems([dict(GOOD, artifact="no/such/file.py")]))
    checks["an_evidence_that_does_not_exist_is_refused"] = bool(
        problems([dict(GOOD, evidence="no/such/proof.json")]))
    checks["three_rows_with_one_effect_count_once"] = count(
        [GOOD, dict(GOOD), dict(GOOD)]) == 1
    checks["two_effects_by_one_person_count_twice"] = count(
        [GOOD, dict(GOOD, effect="test-added")]) == 2
    checks["the_ledger_this_repository_ships_is_clean"] = problems(load()) == []
    ok = all(checks.values())
    print(json.dumps({"ok": ok, "checks": checks}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--add")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if a.add:
        return add(a.add)
    if a.check:
        return check()
    rows = load()
    if not rows:
        print("no contribution is on record: 0 distinct effects. An empty record is the honest "
              "starting point, and it is what g8 required us to be able to print")
        return 0
    print("%d filing(s), %d distinct effect(s)" % (len(rows), count(rows)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
