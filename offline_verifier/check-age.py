#!/usr/bin/env python3
"""Recompute one finding's age from the bytes you were given.

    python3 check-age.py --tree . --gap GAP-8E750B

Round 98 taught `diagnose/` to say how long a finding has stood: how many reports carried it, and
how many of those carried the same wording. Every one of those numbers was typed by the program
that measured it, and a reader had no second opinion about any of them.

This file is that second opinion, written to the same rule as `check-answer.py`: standard library
only, no repository, no git, no network, no page. It reads two files that ship in the archive --
`diagnose/gap-age.json` and `diagnose/capability_gap_registry.json` -- recomputes what can be
recomputed from them, and prints what it cannot:

  * the digest of a finding is `sha256(check|evidence)[:16]`. That can be recomputed here, because
    both halves of it are in the tree. If the record's digest is not the digest of the row this
    tree ships, the age belongs to a finding that is no longer here.
  * the arithmetic is `stale = same_for >= stale_after`, and the backlog prints a sentence only for
    findings it calls stale. That can be re-derived from the shipped page, and a page that says
    "same wording since" about a finding the age file does not call stale is a contradiction
    between two files in the same archive.
  * the count itself -- six reports -- cannot be recomputed from a tree that ships one report. This
    program prints that as a limit on its own reading, not as a pass. A reader can confirm the rule
    was applied to six; he cannot confirm there were six, and that difference is the whole point of
    printing both numbers side by side.

What it cannot say: that the six reports were ever written, or that the finding is worth fixing.
It can say whether the number this tree prints is internally consistent, and whether the sentence
about it is the sentence the rule produces.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import sys

AGE = os.path.join("diagnose", "gap-age.json")
REG = os.path.join("diagnose", "capability_gap_registry.json")
BACKLOG = os.path.join("diagnose", "improvement_backlog.md")


def load(path):
    with open(path, "rb") as fh:
        return json.loads(fh.read().decode("utf-8"))


def iso(s):
    """A plain ISO date, or None. No clock is read."""
    try:
        return datetime.date(*(int(x) for x in str(s).strip().split("-")))
    except (TypeError, ValueError):
        return None


def digest_of(row):
    """The same function `diagnose.evidence_digest` uses, re-written here rather than imported."""
    return hashlib.sha256(("%s|%s" % (row.get("check"), row.get("evidence"))).encode("utf-8")).hexdigest()[:16]


def _posint(v):
    return isinstance(v, int) and not isinstance(v, bool) and v >= 1


def read(tree, gap):
    """[(sentence, ok, why)] plus the two numbers to print side by side."""
    facts = []

    def f(sentence, ok, why=""):
        facts.append((sentence, bool(ok), str(why)))

    side = {"record": None, "recomputable": None, "ships": 0}

    for name, path in (("the age file", AGE), ("the gap registry", REG), ("the backlog page", BACKLOG)):
        if not os.path.exists(os.path.join(tree, path)):
            f("%s is in the tree you were given" % name, False, "no %s" % path)
    if any(not ok for _s, ok, _w in facts):
        return facts, side

    try:
        age = load(os.path.join(tree, AGE))
    except (OSError, ValueError) as e:
        f("the age file is readable json", False, str(e)[:120])
        return facts, side
    f("the age file is readable json", True, AGE)

    stale_after = age.get("stale_after")
    f("the age file names a threshold, as a whole number at least one", _posint(stale_after),
      "stale_after = %r" % (stale_after,))

    book = age.get("gaps") if isinstance(age.get("gaps"), dict) else {}
    if not gap:
        gap = sorted(book)[0] if book else ""
    f("the gap you asked about is in the age file", gap in book, "asked %r, the file holds %d" % (gap, len(book)))
    if gap not in book or not _posint(stale_after):
        return facts, side
    rec = book[gap] if isinstance(book[gap], dict) else {}
    side["record"] = rec.get("observations")

    try:
        reg = load(os.path.join(tree, REG))
    except (OSError, ValueError) as e:
        f("the gap registry is readable json", False, str(e)[:120])
        return facts, side
    rows = [g for g in (reg.get("gaps") or []) if isinstance(g, dict) and g.get("id") == gap]
    f("the gap is a row in the registry this tree ships", len(rows) == 1,
      "%d row(s) for %r" % (len(rows), gap))
    if len(rows) != 1:
        return facts, side
    row = rows[0]

    want = digest_of(row)
    f("the record's digest is the digest of the row in this tree", rec.get("digest") == want,
      "record %r, this tree's row hashes to %r" % (str(rec.get("digest"))[:16], want))
    f("the record names the check the row names", rec.get("check") == row.get("check"),
      "record %r, row %r" % (str(rec.get("check"))[:40], str(row.get("check"))[:40]))

    first, last = iso(rec.get("first_seen")), iso(rec.get("last_changed"))
    f("first seen and last changed are both plain dates", first is not None and last is not None,
      "first_seen %r, last_changed %r" % (rec.get("first_seen"), rec.get("last_changed")))
    if first and last:
        f("the last change is not before the first sighting", last >= first,
          "%s then %s" % (first.isoformat(), last.isoformat()))

    obs, same = rec.get("observations"), rec.get("same_for")
    f("observations and same_for are whole numbers of at least one", _posint(obs) and _posint(same),
      "observations %r, same_for %r" % (obs, same))
    computed = None
    if _posint(obs) and _posint(same):
        f("the same-wording count does not exceed the number of observations", same <= obs,
          "same_for %d of %d" % (same, obs))
        computed = same >= stale_after
        side["recomputable"] = same

    page = open(os.path.join(tree, BACKLOG), encoding="utf-8", errors="replace").read()
    line = next((x for x in page.splitlines() if ("| %s |" % gap) in x), "")
    f("the backlog page carries a row for this gap", bool(line), line[:110] or "no row")
    if line:
        says_stale = "same wording since" in line
        f("the row is marked stale exactly when the rule says it is",
          computed is not None and says_stale == computed,
          "page %s, same_for %r against a threshold of %r"
          % ("says stale" if says_stale else "says nothing about age", same, stale_after))
        if computed:
            f("the row dates the unchanged wording the day the record does",
              ("since %s" % rec.get("last_changed")) in line,
              "record says %r" % (rec.get("last_changed"),))

    # The honest limit. Not a fact that can pass: it is what this reading cannot reach.
    side["ships"] = 1 if os.path.exists(os.path.join(tree, "diagnose", "self_diagnosis_report.json")) else 0
    return facts, side


def verdict_of(facts, side):
    """PASS, FAIL, or PARTIAL -- and PARTIAL is the interesting one.

    Drill, round 99: the count was raised from six to forty and the backlog page was rewritten to
    match. Every fact this program can judge still held, because none of them is about whether six
    reports were ever written -- a tree ships one report. The first version of this file printed
    PASS for that, which is exactly the shape of failure the rest of the archive exists to refuse:
    a green line implying more than was measured. So the verdict now has a third word. PARTIAL
    means every checkable fact held and the number in the middle of them was not one of the
    checkable facts.
    """
    if any(not ok for _s, ok, _w in facts):
        return "FAIL", 1
    rec, ships = side.get("record"), side.get("ships") or 0
    if isinstance(rec, int) and rec > ships:
        return "PARTIAL", 3
    return "PASS", 0


def limits(side):
    return [
        "the count of %r report(s) is not in these bytes: this tree ships %d diagnosis report, so the "
        "number can be checked for arithmetic and not for how many times it was ever written"
        % (side["record"], side["ships"]),
        "nothing here says the finding is real: the evidence sentence is quoted by the same program "
        "that decided it was a finding",
        "nothing here says the finding is old in days: the count is of reports, and a round can write "
        "more than one",
        "whether six reports agreeing is good or bad is a judgement this file does not make",
    ]


def receipt(gap, facts, side):
    bad = sum(1 for _s, ok, _w in facts if not ok)
    verdict, _code = verdict_of(facts, side)
    # The fields are ordered so the line does not open "v1 gap": docs/number_check.py reads that
    # substring as a claim about how many rows the backlog holds, and it was right to.
    return ("orb-age-check v1 facts=%d refused=%d verdict=%s gap=%s record=%r recomputable=%r "
            "count=not-in-these-bytes" % (len(facts), bad, verdict, gap,
                                          side["record"], side["recomputable"]))


def selftest():
    import tempfile
    checks = []

    def c(name, ok):
        checks.append((name, ok))

    root = os.path.join(tempfile.gettempdir(), "orb_check_age_selftest")

    def tree(rec_mut=None, reg_mut=None, page_mut=None, obs=6):
        if os.path.isdir(root):
            for base, _dirs, files in os.walk(root, topdown=False):
                for fn in files:
                    os.remove(os.path.join(base, fn))
                os.rmdir(base)
        os.makedirs(os.path.join(root, "diagnose"))
        row = {"id": "GAP-ABCDEF", "priority": "P1", "check": "pages agree with scripts",
               "result": "GAP", "evidence": "3 pages disagree", "remedy": "rerun them", "needs": "self"}
        rec = {"first_seen": "2026-11-01", "last_changed": "2026-11-01", "observations": obs,
               "same_for": obs, "digest": digest_of(row), "check": row["check"]}
        if rec_mut:
            rec_mut(rec, row)
        if reg_mut:
            reg_mut(row)
        json.dump({"stale_after": 6, "gaps": {"GAP-ABCDEF": rec}},
                  open(os.path.join(root, "diagnose", "gap-age.json"), "w", encoding="utf-8"))
        json.dump({"generated_at": "2026-12-12", "gaps": [row]},
                  open(os.path.join(root, "diagnose", "capability_gap_registry.json"), "w", encoding="utf-8"))
        line = "| GAP-ABCDEF | P1 | %d time(s)%s | pages agree with scripts: 3 pages disagree | rerun them | self |" % (
            obs, ", same wording since 2026-11-01" if rec.get("same_for", 1) >= 6 else "")
        page = "# Improvement backlog\n\n" + line + "\n\nmarker\n"
        if page_mut:
            page = page_mut(page)
        open(os.path.join(root, "diagnose", "improvement_backlog.md"), "w", encoding="utf-8").write(page)
        open(os.path.join(root, "diagnose", "self_diagnosis_report.json"), "w", encoding="utf-8").write("{}")
        return root

    def refused(fs):
        return any(not ok for _s, ok, _w in fs)

    fs, side = read(tree(), "GAP-ABCDEF")
    c("a consistent tree is accepted by stdlib python alone", not refused(fs))
    c("the record's number is printed, and the same-wording count comes out equal to it",
      side["record"] == 6 and side["recomputable"] == 6)
    c("the reading says the count itself is not in these bytes",
      any("not in these bytes" in x for x in limits(side)))

    def wrong_digest(rec, _row):
        rec["digest"] = "0" * 16
    c("a digest that is not over the row in this tree is refused", refused(read(tree(wrong_digest), "GAP-ABCDEF")[0]))

    def other_check(rec, _row):
        rec["check"] = "audit matches the run"
    c("an age record about a different check is refused", refused(read(tree(other_check), "GAP-ABCDEF")[0]))

    def evidence_moved(row):
        row["evidence"] = "4 pages disagree"
    c("evidence that moved under the same id is refused, because the digest follows it",
      refused(read(tree(None, evidence_moved), "GAP-ABCDEF")[0]))

    def below(rec, _row):
        rec["same_for"] = 3
    fs, side = read(tree(below), "GAP-ABCDEF")
    c("a record under the threshold is still accepted while the page agrees with it",
      not refused(fs) and side["recomputable"] == 3)

    def page_lies(page):
        return page.replace("| 6 time(s)", "| 6 time(s), same wording since 2026-11-01")
    c("a page that calls a fresh finding stale while the rule says otherwise is refused",
      refused(read(tree(below, None, page_lies), "GAP-ABCDEF")[0]))

    def page_silent(page):
        return page.replace(", same wording since 2026-11-01", "")
    c("a page that says nothing about a stale finding is refused",
      refused(read(tree(None, None, page_silent), "GAP-ABCDEF")[0]))

    def wrong_day(page):
        return page.replace("since 2026-11-01", "since 2026-12-01")
    c("a page that dates the unchanged wording on another day is refused",
      refused(read(tree(None, None, wrong_day), "GAP-ABCDEF")[0]))

    def not_int(rec, _row):
        rec["observations"] = "6"
    c("a count kept as text is refused", refused(read(tree(not_int), "GAP-ABCDEF")[0]))

    def zero(rec, _row):
        rec["same_for"] = 0
    c("a same-wording count of zero is refused: a report that carried the finding carried it once",
      refused(read(tree(zero), "GAP-ABCDEF")[0]))

    def inverted(rec, _row):
        rec["observations"] = 4
    c("more reports with the same wording than reports is refused",
      refused(read(tree(inverted, None, lambda p: p.replace("| 6 time(s)", "| 4 time(s)")), "GAP-ABCDEF")[0]))

    def backwards(rec, _row):
        rec["first_seen"] = "2026-12-01"
    c("a last change before the first sighting is refused, and only after the dates parse",
      refused(read(tree(backwards), "GAP-ABCDEF")[0]))

    def not_a_date(rec, _row):
        rec["last_changed"] = "last Tuesday"
    c("a date that is not a date is refused rather than compared as text",
      refused(read(tree(not_a_date), "GAP-ABCDEF")[0]))

    def gone(row):
        row["id"] = "GAP-999999"
    c("an age record for a finding this tree no longer ships is refused",
      refused(read(tree(None, gone), "GAP-ABCDEF")[0]))

    fs, side = read(tree(), "GAP-ABCDEF")
    c("the receipt is one line, names the gap, and says the count is not checkable here",
      receipt("GAP-ABCDEF", fs, side).startswith("orb-age-check v1 facts=")
      and "gap=GAP-ABCDEF" in receipt("GAP-ABCDEF", fs, side)
      and "count=not-in-these-bytes" in receipt("GAP-ABCDEF", fs, side))

    # Round 99, from the drill: a count of forty reports with a page rewritten to say forty. Every
    # fact this file can judge holds, and the number in the middle of them was never measured here.
    fs, side = read(tree(obs=1), "GAP-ABCDEF")
    c("a tree whose number is one report can be judged whole, and passes",
      verdict_of(fs, side)[0] == "PASS" and verdict_of(fs, side)[1] == 0)
    fs, side = read(tree(), "GAP-ABCDEF")
    c("six reports in a tree that ships one is PARTIAL, not PASS -- the count is not among the facts",
      verdict_of(fs, side)[0] == "PARTIAL" and verdict_of(fs, side)[1] == 3)
    c("the receipt carries PARTIAL rather than a green line",
      "verdict=PARTIAL" in receipt("GAP-ABCDEF", fs, side))

    def forge(rec, _row):
        rec["observations"] = 40
        rec["same_for"] = 40
    fs, side = read(tree(forge, None, lambda p: p.replace("6 time(s)", "40 time(s)")), "GAP-ABCDEF")
    c("the drill's forgery -- forty reports, page rewritten to match -- is PARTIAL and prints the count it could not reach",
      verdict_of(fs, side)[0] == "PARTIAL" and side["record"] == 40 and not any(not ok for _s, ok, _w in fs))

    for name, ok in checks:
        print("  %s %s" % ("ok  " if ok else "FAIL", name))
    print("one-command age check self-test %d/%d" % (sum(1 for _n, ok in checks if ok), len(checks)))
    return 0 if all(ok for _n, ok in checks) else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="recompute one finding's age from the bytes you were given")
    ap.add_argument("--tree", default=".", help="the unpacked archive, or a checkout")
    ap.add_argument("--gap", default="", help="the finding to check; default the first in the age file")
    ap.add_argument("--receipt", action="store_true", help="also print the one-line receipt")
    ap.add_argument("--json", action="store_true", help="print one json object instead of lines")
    ap.add_argument("--selftest", action="store_true", help="check this program against fixtures")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    facts, side = read(a.tree, a.gap)
    gap = a.gap or (sorted(load(os.path.join(a.tree, AGE)).get("gaps", {}))[0]
                    if os.path.exists(os.path.join(a.tree, AGE)) else "")
    bad = sum(1 for _s, ok, _w in facts if not ok)
    verdict, code = verdict_of(facts, side)
    if a.json:
        print(json.dumps({"schema": "orb-age-check/1", "gap": gap,
                          "facts": [{"check": s, "ok": ok, "why": w} for s, ok, w in facts],
                          "limits": limits(side), "refused": bad, "verdict": verdict,
                          "record": side["record"], "recomputable": side["recomputable"],
                          "receipt": receipt(gap, facts, side)}, indent=1))
        return code
    for n, (s, ok, w) in enumerate(facts, 1):
        print("  %s %02d %s -- %s" % ("ok  " if ok else "REFUSED", n, s, w[:150]))
    print("the record says %r observation(s); this program can re-derive %r of them"
          % (side["record"], side["recomputable"]))
    if verdict == "PARTIAL":
        print("this is not a pass: every fact that could be judged held, and the number in the middle "
              "of them was not one of the facts -- a tree ships one report and the count is of many")
    print("what this reading cannot reach:")
    for x in limits(side):
        print("  - " + x)
    print("age check: %d fact(s), %d refused, verdict %s" % (len(facts), bad, verdict))
    if a.receipt:
        print(receipt(gap, facts, side))
    return code


if __name__ == "__main__":
    sys.exit(main())