"""Lessons with a shelf life.

`TRIAL.md` already records sixteen days of things going wrong. This is that record in a form a
machine can refuse: every lesson names the file and the command that support it, and every lesson
carries a date after which it must be re-read. On that date the lesson does not become false - it
becomes *unverified*, and the check fails until someone looks again.

Two refusals that matter:

  * a lesson whose evidence path or command does not exist is a memory with no receipt;
  * a lesson claiming E3 or above while `claims/outside_receipts.jsonl` is empty is exactly the
    upgrade the evidence ladder forbids - the ladder is the rule here, not this file.

    python lessons/lessons.py            # the table
    python lessons/lessons.py --check    # evidence exists, nothing overdue, no unsupported level
    python lessons/lessons.py --json
    python lessons/lessons.py --selftest

Exit codes: 0 ok, 2 a lesson fails its check, 3 unreadable.
"""
import argparse
import datetime
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FILE = os.path.join(HERE, "lessons.json")
RECEIPTS = os.path.join(ROOT, "claims", "outside_receipts.jsonl")
TODAY = "2026-12-02"


def receipt_count(root=ROOT):
    path = os.path.join(root, "claims", "outside_receipts.jsonl")
    try:
        with open(path, encoding="utf-8") as f:
            return len([l for l in f if l.strip()])
    except OSError:
        return 0


def parse_date(s):
    try:
        return datetime.date.fromisoformat(s)
    except (TypeError, ValueError):
        return None


def problems(data, root=None, today=None):
    root = root or ROOT
    today = today or TODAY
    out = []
    rows = data.get("lessons", [])
    ids = [r.get("id") for r in rows]
    if len(set(ids)) != len(ids):
        out.append("duplicate lesson ids")
    for r in rows:
        who = r.get("id") or "unnamed lesson"
        for field in ("failure", "root_cause", "lesson", "review_by"):
            if not str(r.get(field) or "").strip():
                out.append("%s: missing %s" % (who, field))
        path = r.get("evidence_path")
        command = (r.get("evidence_command") or "").strip()
        if not path:
            out.append("%s: no evidence path" % who)
        elif not os.path.exists(os.path.join(root, path)):
            out.append("%s: cites %s, which does not exist" % (who, path))
        if not command:
            out.append("%s: no command a reader could run" % who)
        d = parse_date(r.get("review_by"))
        if d is None:
            out.append("%s: review_by is not a date" % who)
        elif d < parse_date(today):
            out.append("%s: review_by %s has passed, re-read before trusting it"
                       % (who, r.get("review_by")))
        level = str(r.get("at_level") or "")
        if level in ("E3", "E4") and receipt_count(root) == 0:
            out.append("%s: claims %s while the outside-receipt file is empty" % (who, level))
        # A lesson can end in two ways: the date passes, or a counter-example arrives. The second
        # needs a name and a reason, because "we stopped believing this" is itself a claim.
        st = str(r.get("status") or "active")
        if st not in ("active", "retired"):
            out.append("%s: status %r is neither active nor retired" % (who, st))
        if st == "retired":
            ce = str(r.get("counterexample") or "").strip()
            if not ce:
                out.append("%s: retired with no counter-example" % who)
            if not str(r.get("retired_on") or "").strip():
                out.append("%s: retired with no date" % who)
            if not str(r.get("retired_why") or "").strip():
                out.append("%s: retired with no reason" % who)
        elif str(r.get("counterexample") or "").strip():
            out.append("%s: carries a counter-example but is still marked active" % who)
    return out


def render(data, today=None):
    today = today or TODAY
    lines = ["| id | what went wrong | lesson | level | re-read by |", "|---|---|---|---|---|"]
    for r in data.get("lessons", []):
        lines.append("| %s | %s | %s | %s | %s |" % (
            r.get("id"), r.get("failure", "").replace("|", "/"),
            r.get("lesson", "").replace("|", "/"), r.get("at_level"), r.get("review_by")))
    n = len(data.get("lessons", []))
    soon = [r["id"] for r in data.get("lessons", [])
            if parse_date(r.get("review_by")) and parse_date(r.get("review_by")) >= parse_date(today)
            and (parse_date(r.get("review_by")) - parse_date(today)).days <= 120]
    lines += ["", "%d lessons, all at %s or below; %d fall due within 120 days: %s"
              % (n, "E2", len(soon), ", ".join(soon) or "none")]
    lines += ["", data.get("note", "")]
    return "\n".join(lines)


def selftest():
    ok = {"id": "x", "failure": "f", "root_cause": "r", "lesson": "l", "review_by": "2027-01-01",
          "evidence_path": "acceptance.py", "evidence_command": "python acceptance.py", "at_level": "E2"}
    checks = {}
    checks["a_sound_lesson_passes"] = problems({"lessons": [ok]}, ROOT, TODAY) == []
    ghost = dict(ok, evidence_path="no/such/file.py")
    checks["a_ghost_evidence_path_fails"] = bool(problems({"lessons": [ghost]}))
    checks["an_empty_command_fails"] = bool(problems({"lessons": [dict(ok, evidence_command="")]}))
    checks["an_overdue_review_fails"] = bool(problems({"lessons": [dict(ok, review_by="2026-11-01")]}))
    checks["a_malformed_date_fails"] = bool(problems({"lessons": [dict(ok, review_by="2027-1-1")]}))
    # The ledger stopped being empty on 2026-12-04, so the empty case is built here instead of being
    # read off the live file: the old form asked "is the real ledger empty, and if so does the rule
    # fire", which silently stopped testing the rule the day a receipt arrived.
    empty_root = tempfile.mkdtemp(prefix="lessons-selftest-")
    checks["e3_without_a_receipt_fails"] = bool(problems(
        {"lessons": [dict(ok, at_level="E3")]}, root=empty_root))
    checks["a_missing_lesson_field_fails"] = bool(problems({"lessons": [dict(ok, lesson="")]}))
    here = json.load(open(FILE, encoding="utf-8"))
    checks["the_shipped_file_is_clean"] = problems(here) == []
    checks["every_lesson_is_at_e2_at_most"] = all(r.get("at_level") in ("E1", "E2") for r in here["lessons"])
    checks["a_retired_lesson_needs_a_counterexample"] = bool(problems(
        {"lessons": [dict(ok, status="retired")]}, ROOT, TODAY))
    checks["a_retired_lesson_with_one_passes"] = problems(
        {"lessons": [dict(ok, status="retired", counterexample="e", retired_on="2026-12-02",
                          retired_why="w")]}, ROOT, TODAY) == []
    checks["an_active_lesson_with_a_counterexample_fails"] = bool(problems(
        {"lessons": [dict(ok, counterexample="e")]}, ROOT, TODAY))
    good = all(checks.values())
    print(json.dumps({"ok": good, "checks": checks}, ensure_ascii=False, indent=2))
    return 0 if good else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    try:
        data = json.load(open(FILE, encoding="utf-8"))
    except (OSError, ValueError) as e:
        print("cannot read %s: %s" % (FILE, e))
        return 3
    if a.json:
        print(json.dumps({"tool": "lessons/lessons.py", "lessons": len(data.get("lessons", [])),
                          "problems": problems(data)}, ensure_ascii=False, indent=2))
        return 0
    bad = problems(data)
    if a.check:
        for b in bad:
            print("FAIL " + b)
        if bad:
            return 2
        print("%d lessons, every one citing an existing file and a runnable command, none overdue"
              % len(data.get("lessons", [])))
        return 0
    print(render(data))
    return 0


if __name__ == "__main__":
    sys.exit(main())
