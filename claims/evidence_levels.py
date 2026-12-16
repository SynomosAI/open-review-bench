"""Levels of evidence for claims this repository makes about itself.

E0  an unverified assertion - nothing behind it
E1  checkable material exists (a file, a page, a template)
E2  a result anyone can reproduce here: a stored artefact plus a command that recomputes it
E3  independent review - a receipt from someone who does not maintain this repository
E4  several independent reviews, or evidence from a deployment we did not run

The rule this file enforces is the unglamorous one: **a level cannot be raised by writing a
higher letter**. E2 needs a real path and a real command; E3 needs an entry in
claims/outside_receipts.jsonl naming a reviewer who is not a maintainer; E4 needs two distinct
such reviewers. The receipts file does not exist yet, so every E3 or E4 claim is refused - and
that refusal is a feature, not an outage.

A receipt carries eight fields (claim, reviewer, affiliation, coi, scope, evidence_source,
review_status, independence). `coi` must say something - "none declared" is a declaration, an
empty string is an omission - and a receipt naming a maintainer, or declaring itself
self-review, does not count toward E3. A malformed receipt fails `--check` rather than being
quietly ignored.

    python claims/evidence_levels.py            # the table
    python claims/evidence_levels.py --check    # refuse any unsupported level
    python claims/evidence_levels.py --json
    python claims/evidence_levels.py --selftest

Exit codes: 0 = everything supported, 2 = at least one unsupported level, 3 = the file could
not be read.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CLAIMS = os.path.join(HERE, "claims.json")
RECEIPTS = os.path.join(HERE, "outside_receipts.jsonl")
LEVELS = ("E0", "E1", "E2", "E3", "E4")
MAINTAINERS = ("stevenzhao07", "zhaoxinghua09-cell", "SynomosAI", "LGD-Eval")
# A receipt is not a name in a file. It carries the fields an evaluator would have to disclose
# for the review to be readable as independent, and `coi` is one of them: "none declared" is a
# declaration, an empty string is an omission.
RECEIPT_KEYS = ("claim", "reviewer", "affiliation", "coi", "scope", "evidence_source",
                "review_status", "independence")
INDEPENDENCE = ("independent", "self-review", "second-run-by-us", "maintainer")
# The same file also carries the outside-rerun registry (auto_record.py): records that
# somebody ran a pinned artefact, with category/runner/result/scope. Those are not claim
# reviews: they carry no affiliation/coi/identity declaration, so inventing the eight
# fields for them would fabricate a review that never happened. A registry entry is
# validated on its own fields and never counts toward E3/E4 (reviews_for only matches
# independence == "independent" claim receipts).
REGISTRY_CATEGORIES = ("bench_outside_run", "sister_repo_outside_run",
                       "outside_material_brought", "pending_classification")
REGISTRY_KEYS = ("id", "date", "runner", "category", "material", "pin",
                 "environment", "result", "scope", "unused_reason")


def load_receipts(path=RECEIPTS):
    """[{claim, reviewer, kind, date}] - empty when the file is absent or empty (the honest zero)."""
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def receipt_problems(receipts):
    """Every receipt must carry the eight fields; reasons say which one is missing or unusable."""
    out = []
    for i, r in enumerate(receipts):
        if r.get("category") in REGISTRY_CATEGORIES:
            missing = [k for k in REGISTRY_KEYS if str(r.get(k) or "").strip() == ""]
            if missing:
                out.append("%s: registry entry missing %s"
                           % (r.get("id") or "receipt #%d" % (i + 1), ", ".join(missing)))
            if r.get("independence") == "independent":
                out.append("%s: a registry entry may not claim independence; "
                           "that word is for claim reviews" % (r.get("id") or i + 1))
            continue
        who = r.get("reviewer") or "receipt #%d" % (i + 1)
        missing = [k for k in RECEIPT_KEYS if str(r.get(k) or "").strip() == ""]
        if missing:
            out.append("%s: missing %s" % (who, ", ".join(missing)))
            continue
        if r["independence"] not in INDEPENDENCE:
            out.append("%s: independence %r is not one of %s"
                       % (who, r["independence"], ", ".join(INDEPENDENCE)))
    return out


def reviews_for(claim_id, receipts):
    """Distinct reviewers who filed an independent receipt for this claim."""
    who = set()
    for r in receipts:
        if r.get("claim") == claim_id and (r.get("independence") == "independent"
                                           or r.get("kind") == "independent"):
            name = (r.get("reviewer") or "").strip()
            if name and name not in MAINTAINERS:
                who.add(name)
    return who


def support(claim, receipts):
    """(is the declared level supported, [reasons]) - reasons say what is missing."""
    lvl = claim.get("level")
    ev = claim.get("evidence") or {}
    why = []
    if lvl not in LEVELS:
        return False, ["level %r is not one of %s" % (lvl, ", ".join(LEVELS))]
    idx = LEVELS.index(lvl)
    if idx >= 1:
        p = ev.get("path")
        if not p:
            why.append("E1 needs evidence.path")
        elif not os.path.exists(os.path.join(HERE, os.pardir, p)):
            why.append("evidence.path %r does not exist" % p)
    if idx >= 2:
        if not (ev.get("command") or "").strip():
            why.append("E2 needs evidence.command - something that recomputes the result")
    if idx >= 3:
        n = len(reviews_for(claim.get("id"), receipts))
        if n < 1:
            why.append("E3 needs an independent receipt; there are %d" % n)
    if idx >= 4:
        if n < 2:
            why.append("E4 needs two distinct independent reviewers; there are %d" % n)
    return not why, why


def check(data, receipts):
    bad = []
    for problem in receipt_problems(receipts):
        bad.append("receipt refused: " + problem)
    # Two claims under one id make every later reference ambiguous, so it is refused before the
    # ladders are read - found by mutation (gaming/mutation.py), not by reading the file, 2026-12-03.
    seen = {}
    for c in data.get("claims", []):
        cid = c.get("id")
        if cid in seen:
            bad.append("%s: this id is used by more than one claim; a reference to it cannot say "
                       "which claim it means" % cid)
        else:
            seen[cid] = True
    for c in data.get("claims", []):
        ok, why = support(c, receipts)
        if not ok:
            bad.append("%s (%s): %s" % (c.get("id"), c.get("level"), "; ".join(why)))
    for c in data.get("refused", []):
        ok, _ = support(c, receipts)
        if ok:
            bad.append("%s is listed as refused but its evidence now supports %s: promote it or "
                       "delete the line" % (c.get("id"), c.get("level")))
    return bad


def independent_count(receipts):
    """Receipts that claim independence - validity is judged separately by receipt_problems."""
    return len([r for r in receipts
                if r.get("independence") == "independent" or r.get("kind") == "independent"])


def render(data, receipts):
    lines = ["| claim | level | why it is that level |", "|---|---|---|"]
    for c in data.get("claims", []):
        ok, why = support(c, receipts)
        mark = "" if ok else " **UNSUPPORTED**"
        lines.append("| %s: %s | %s%s | %s |" % (
            c["id"], c["claim"], c["level"], mark,
            (c.get("evidence") or {}).get("note", "").replace("|", "/")))
    note = data.get("note", "")
    lines += ["", "%d claim(s) at a supported level; %d listed as refused." % (
        len(data.get("claims", [])), len(data.get("refused", []))),
              "Nothing here is above E2: the receipts file holds %d independent review(s)."
              % independent_count(receipts)]
    if note:
        lines += ["", note]
    return "\n".join(lines)


def as_json(data, receipts):
    return json.dumps({
        "tool": "claims/evidence_levels.py",
        "levels": list(LEVELS),
        "claims": [{"id": c["id"], "level": c["level"],
                    "supported": support(c, receipts)[0]} for c in data.get("claims", [])],
        "refused": [{"id": c["id"], "level": c["level"]} for c in data.get("refused", [])],
        "independent_receipts": independent_count(receipts),
    }, sort_keys=True, ensure_ascii=False, indent=2) + "\n"


def selftest():
    checks = {}
    empty = []
    checks["a_path_alone_is_not_e2"] = not support(
        {"id": "x", "level": "E2", "evidence": {"path": "README.md"}}, empty)[0]
    checks["e2_needs_a_command"] = "E2 needs evidence.command" in " ".join(
        support({"id": "x", "level": "E2", "evidence": {"path": "README.md"}}, empty)[1])
    checks["a_missing_path_is_not_e1"] = not support(
        {"id": "x", "level": "E1", "evidence": {"path": "no/such/file.md"}}, empty)[0]
    checks["e3_is_refused_without_a_receipt"] = not support(
        {"id": "x", "level": "E3", "evidence": {"path": "README.md", "command": "ls"}}, empty)[0]
    one = [{"claim": "x", "reviewer": "outsider", "affiliation": "unaffiliated",
            "coi": "none declared", "scope": "one chain", "evidence_source": "own run",
            "review_status": "complete", "independence": "independent", "date": "2026-12-02"}]
    checks["e3_is_allowed_with_one_outside_receipt"] = support(
        {"id": "x", "level": "E3", "evidence": {"path": "README.md", "command": "ls"}}, one)[0]
    checks["e4_needs_two"] = not support(
        {"id": "x", "level": "E4", "evidence": {"path": "README.md", "command": "ls"}}, one)[0]
    checks["a_maintainer_is_not_an_outsider"] = not support(
        {"id": "x", "level": "E3", "evidence": {"path": "README.md", "command": "ls"}},
        [dict(one[0], reviewer="stevenzhao07")])[0]
    checks["a_receipt_without_coi_is_refused"] = bool(receipt_problems(
        [{k: v for k, v in one[0].items() if k != "coi"}]))
    checks["an_empty_coi_is_an_omission"] = bool(receipt_problems([dict(one[0], coi="  ")]))
    checks["none_declared_is_a_declaration"] = receipt_problems(one) == []
    checks["a_self_review_does_not_count_as_outsider"] = not support(
        {"id": "x", "level": "E3", "evidence": {"path": "README.md", "command": "ls"}},
        [dict(one[0], independence="self-review")])[0]
    good = {"claims": [{"id": "g", "level": "E2", "evidence": {"path": "README.md",
                                                               "command": "python -V"}}], "refused": []}
    checks["a_supported_claim_passes_check"] = check(good, empty) == []
    checks["an_unsupported_level_fails_check"] = bool(check(
        {"claims": [{"id": "b", "level": "E4", "evidence": {"path": "README.md", "command": "x"}}],
         "refused": []}, empty))
    checks["a_refused_claim_that_is_now_supported_is_flagged"] = bool(check(
        {"claims": [], "refused": [{"id": "x", "level": "E3", "evidence": {"path": "README.md",
                                                                          "command": "x"}}]}, one))
    here = json.load(open(CLAIMS, encoding="utf-8"))
    registry = [{"id": "bench-1-x", "date": "2026-12-16", "runner": "outsider",
                 "category": "bench_outside_run", "material": "probe", "pin": "abc",
                 "environment": "Linux", "result": "1/1", "scope": "self-test only",
                 "unused_reason": "no claim raised on it"}]
    checks["a_registry_entry_is_not_a_claim_review"] = (
        receipt_problems(registry) == []
        and not support({"id": "x", "level": "E3",
                         "evidence": {"path": "README.md", "command": "ls"}}, registry)[0]
        and independent_count(registry) == 0)
    checks["a_registry_entry_claiming_independence_is_refused"] = bool(receipt_problems(
        [dict(registry[0], independence="independent")]))
    checks["the_shipped_file_is_consistent"] = check(here, load_receipts()) == []
    checks["nothing_shipped_is_above_e2"] = all(LEVELS.index(c["level"]) <= 2
                                                for c in here.get("claims", []))
    ok = all(checks.values())
    print(json.dumps({"ok": ok, "checks": checks}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    try:
        data = json.load(open(CLAIMS, encoding="utf-8"))
    except (OSError, ValueError) as e:
        print("cannot read %s: %s" % (CLAIMS, e))
        return 3
    receipts = load_receipts()
    if a.json:
        sys.stdout.write(as_json(data, receipts))
        return 0
    if a.check:
        bad = check(data, receipts)
        for b in bad:
            print("FAIL " + b)
        if bad:
            return 2
        print("%d claim(s), every declared level supported" % len(data.get("claims", [])))
        return 0
    print(render(data, receipts))
    return 0


if __name__ == "__main__":
    sys.exit(main())
