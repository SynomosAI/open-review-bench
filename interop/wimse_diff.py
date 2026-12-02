#!/usr/bin/env python3
"""Seven findings on the left, WIMSE's rules on the right, and the arithmetic between them.

This checks the diff table, not the draft and not our checker. What it can settle:

  every finding in delegation/chain_check.py appears exactly once (read from the module, not retyped)
  every their-only row has no finding, every matched row names one
  counts agree with the file's own lists rather than with a sentence in a page
  each row states why ours is weaker, and none of them claims priority or equivalence

What it cannot settle is whether a row's "same_question: strong" is fair. That is the point of the
last section: an outsider has to say so, and we say we cannot.

    python interop/wimse_diff.py             # one line per row
    python interop/wimse_diff.py --check
    python interop/wimse_diff.py --selftest
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DIFF = os.path.join(HERE, "wimse_diff.json")
CHAIN = os.path.join(ROOT, "delegation", "chain_check.py")
KINDS = ("strong", "partial", "different_instrument", "theirs_only")
BANNED = ("first", "only tool", "superior", "better than", "全面超越", "首创")


def load():
    with open(DIFF, encoding="utf-8") as f:
        return json.load(f)


def findings_from_module():
    ns = {}
    with open(CHAIN, encoding="utf-8") as f:
        src = f.read()
    i = src.index("FINDINGS = (")
    j = src.index(")", i)
    exec("FINDINGS = " + src[src.index("(", i):j + 1], ns)
    return list(ns["FINDINGS"])


def problems(doc=None):
    doc = load() if doc is None else doc
    rows = doc["rows"]
    declared = findings_from_module()
    out = []
    ours = [r["our_finding"] for r in rows if r.get("our_finding")]
    for f in declared:
        if ours.count(f) != 1:
            out.append("%s appears %d times, and every finding must appear exactly once"
                       % (f, ours.count(f)))
    for f in ours:
        if f not in declared:
            out.append("%s is not a finding of delegation/chain_check.py" % f)
    for r in rows:
        if r.get("same_question") not in KINDS:
            out.append("same_question %r is not one of %s" % (r.get("same_question"), ", ".join(KINDS)))
        only = r.get("same_question") == "theirs_only"
        if only and r.get("our_finding"):
            out.append("%s: a theirs_only row must not name one of our findings" % r.get("their_rule"))
        if not only and not r.get("our_finding"):
            out.append("%s: a matched row must name the finding it matches" % r.get("their_rule"))
        for k in ("their_rule", "their_text", "ours_weaker_because"):
            if not str(r.get(k) or "").strip():
                out.append("%s: %s is empty" % (r.get("their_rule"), k))
    n_cond = len(doc["their_subsumption_conditions"]["conditions"])
    n_step = len(doc["their_verification_steps"]["steps"])
    if n_cond != 5:
        out.append("their condition list has %d entries, and section 4.2 is five conditions" % n_cond)
    if n_step != 8:
        out.append("their step list has %d entries, and section 6 is an eight-step algorithm" % n_step)
    text = json.dumps(doc, ensure_ascii=False).lower()
    for b in BANNED:
        if b in text:
            out.append("contains %r, which this repository refuses to claim" % b)
    if not doc.get("who_could_settle_this", {}).get("why_not_us"):
        out.append("the table does not say why we cannot grade it")
    if set(doc.get("who_could_settle_this", {}).get("what_we_do_not_claim", [])) == set():
        out.append("the table does not list what it does not claim")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    bad = problems()
    if a.check and bad:
        for b in bad:
            print("FAIL " + b)
        return 2
    if a.check:
        doc = load()
        n = len(doc["rows"])
        strong = sum(1 for r in doc["rows"] if r["same_question"] == "strong")
        part = sum(1 for r in doc["rows"] if r["same_question"] == "partial")
        diff = sum(1 for r in doc["rows"] if r["same_question"] == "different_instrument")
        theirs = sum(1 for r in doc["rows"] if r["same_question"] == "theirs_only")
        print("%d rows: %d strong, %d partial, %d different instrument, %d theirs only; every finding "
              "appears once, no row claims priority" % (n, strong, part, diff, theirs))
        return 0
    for r in load()["rows"]:
        print("%-24s %-22s %s" % (r.get("our_finding") or "-", r["same_question"], r["their_rule"]))
    for b in bad:
        print("note " + b)
    return 0


def selftest():
    c = {}
    doc = load()
    c["the_file_passes"] = problems() == []
    g = dict(doc)
    dup = dict(g, rows=[dict(doc["rows"][0])] + [dict(doc["rows"][0])] + doc["rows"][1:])
    c["a_duplicated_finding_is_caught"] = bool(problems(dup))
    bad_kind = json.loads(json.dumps(doc))
    bad_kind["rows"][0]["same_question"] = "stronger_than_theirs"
    c["an_invented_kind_is_caught"] = bool(problems(bad_kind))
    no_why = json.loads(json.dumps(doc))
    no_why["rows"][0]["ours_weaker_because"] = ""
    c["a_row_without_a_reason_is_caught"] = bool(problems(no_why))
    theirs_named = json.loads(json.dumps(doc))
    theirs_named["rows"][-1]["our_finding"] = "scope_widens"
    c["a_theirs_only_row_claiming_ours_is_caught"] = bool(problems(theirs_named))
    boast = json.loads(json.dumps(doc))
    boast["note"] = boast["note"] + " 首创"
    c["a_boast_is_caught"] = bool(problems(boast))
    short_cond = json.loads(json.dumps(doc))
    short_cond["their_subsumption_conditions"]["conditions"] = short_cond[
        "their_subsumption_conditions"]["conditions"][:4]
    c["a_short_condition_list_is_caught"] = bool(problems(short_cond))
    silent = json.loads(json.dumps(doc))
    silent["who_could_settle_this"]["why_not_us"] = ""
    c["silence_about_who_judges_is_caught"] = bool(problems(silent))
    c["findings_are_read_not_retyped"] = findings_from_module() == doc["our_findings"]
    ok = all(c.values())
    print(json.dumps({"ok": ok, "checks": c}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
