"""The report kept in the tree has to answer the stations this tree asks.

Every other check in this repository compares a report with another report. `stations/ledger.py` holds
the archived report beside a fresh one and refuses an id that fell out of the list. `audit.py` compares
the archived verdicts with a run. `dataset/build.py` compares its own table with the archived station
list. All three take the archived report as the description of the battery, so none of them can see the
battery grow: in round 21 the bench went from 69 stations to 70 and the archived report still said 69,
and the whole run stayed green because the auditors were reading the older list and agreeing with it.

That is the shape this file exists to refuse. It reads the station calls out of `acceptance.py` without
running them -- the list is the thing being checked, so asking the battery to run would answer a
different question -- and it holds that list beside the archived report in two directions:

  * a station this tree asks that the report has never answered;
  * a station the report answers that this tree no longer asks, which is a question somebody stopped
    asking without saying so (that direction also belongs to `stations/retired.json`, and an entry there
    is what makes the disappearance decided instead of accidental).

Stations that only run where the local inputs exist are left out of the comparison: a `--ci` run cannot
answer them, and refusing its report for that would make the gate impossible to pass. They are found in
the source too -- a station registered inside an `if` that tests `a.ci` is one of those -- rather than
listed here, because a second list would be a second place to forget.

A station that was added after the last workflow run legitimately has no answer yet. That case is not
excused in silence: `stations/unanswered.json` has to carry the station's name, the date and a reason,
and an entry for a station the report now answers is refused as stale, so the excuse cannot outlive the
gap it describes.

It lives outside `acceptance.py` for the reason `publish_parity.py` and `stations/ledger.py` do: a
station inside the battery cannot report that the battery and its own report disagree, because the
disagreement is about the list of stations, and that is the list the running battery is made of.
"""
import argparse
import ast
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPORTS = ("acceptance_report.json",)
REASON_MIN = 40
# Round 103: the same three files `acceptance.py` hashes to name the rules a run applied. Compared here
# so that the tree's own report says, on every run, which rules its numbers were reached under -- round
# 102 built the refusal in `stations/carry.py`, and this is the same question asked of the file already
# in the tree rather than of a run's log.
RULE_FILES = ("acceptance.py", "requirements/requirements.json", "governance/rule_changes.json")
RULE_VERSION = re.compile(r"^rules-[0-9a-f]{8}$")


def rules_here():
    import hashlib
    h = hashlib.sha256()
    for p in RULE_FILES:
        try:
            h.update(("%s:%s\n" % (p, hashlib.sha256((HERE / p).read_bytes()).hexdigest())).encode("utf-8"))
        except OSError:
            h.update(("%s:None\n" % p).encode("utf-8"))
    return "rules-" + h.hexdigest()[:8]


def rules_problems(report, here=None):
    """Round 103: a count without the rules it was reached under is a number with no subject.

    Returns (refusals, said, here_rules). The divergence is not a refusal -- the tree is allowed to hold a
    report from an older battery, and `stations/unanswered.json` is the honest way to say a re-run is
    owed -- but it is printed on every run, so it cannot be discovered later as a surprise.
    """
    here = here if here is not None else rules_here()
    said = str(((report or {}).get("binding") or {}).get("rule_version") or "").strip()
    bad = []
    if not RULE_VERSION.match(said):
        bad.append("the report does not say which rules it was measured under: binding.rule_version is %r, "
                   "and a count without its rules is a number with no subject" % (said or "missing",))
    return bad, said, here


def declared(source: Path):
    """(name, line, local_only) for every literal station call, in source order."""
    tree = ast.parse(source.read_text(encoding="utf-8"), filename=str(source))
    parent = {}
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            parent[child] = node
    out, opaque = [], []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        fn = node.func
        if not (isinstance(fn, ast.Name) and fn.id == "station"):
            continue
        first = node.args[0] if node.args else None
        if not (isinstance(first, ast.Constant) and isinstance(first.value, str)):
            opaque.append(node.lineno)
            continue
        out.append((first.value, node.lineno, _ci_guarded(node, parent)))
    out.sort(key=lambda row: row[1])
    return out, opaque


def _tests_ci(test):
    """True when this condition reads the run's --ci flag, as `a.ci` or a bare `ci`."""
    for node in ast.walk(test):
        if isinstance(node, ast.Attribute) and node.attr == "ci":
            return True
        if isinstance(node, ast.Name) and node.id == "ci":
            return True
    return False


def _ci_guarded(node, parent):
    """True when the call sits inside an `if` that tests the run's --ci flag."""
    cur = node
    while cur in parent:
        up = parent[cur]
        if isinstance(up, ast.If) and _tests_ci(up.test):
            return True
        cur = up
    return False


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def reported(report, key="station"):
    return [str(row.get(key) or "") for row in (report.get("stations") or [])]


def problems(report, stations, waiting, retired, report_name="the archived report"):
    """Every disagreement, in the words a reader needs; empty when the report answers this tree."""
    out = []
    names = reported(report)
    defined = [name for name, _line, local_only in stations if not local_only]
    local_only = [name for name, _line, local_only in stations if local_only]

    if len(defined) != len(set(defined)):
        dup = sorted({n for n in defined if defined.count(n) > 1})
        out.append("acceptance.py registers the same station twice: %s" % ", ".join(dup))
    if not names:
        out.append("%s names no stations at all, so it answers nothing" % report_name)
    if report.get("total") not in (None, len(names)):
        out.append("%s says total %s while it lists %d stations"
                   % (report_name, report.get("total"), len(names)))

    binding = report.get("binding") or {}
    run = str(binding.get("run_id") or "").strip()
    if not run:
        out.append("%s has no run_id, so it does not say which run wrote it" % report_name)
    elif run.startswith("local-"):
        out.append("%s names run %r: a local run wrote it, and only a workflow run may describe the tree"
                   % (report_name, run))
    if not str(binding.get("tested_commit_sha") or "").strip():
        out.append("%s has no tested_commit_sha" % report_name)

    answered = set(names)
    waiting_by_name = {str(w.get("station")): w for w in waiting}
    seen = set()
    for name in defined:
        if name in answered:
            continue
        w = waiting_by_name.get(name)
        if w is None:
            out.append("%r is a station this tree asks and %s has never answered it; either carry the "
                       "workflow's report into the tree or write the station into stations/unanswered.json "
                       "with a date and a reason" % (name, report_name))
            continue
        seen.add(name)
        if len(str(w.get("why") or "").strip()) < REASON_MIN:
            out.append("stations/unanswered.json explains %r in %d characters; %d is the floor for a "
                       "reason a stranger can weigh" % (name, len(str(w.get("why") or "").strip()), REASON_MIN))
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", str(w.get("since") or "")):
            out.append("stations/unanswered.json gives %r no since date in YYYY-MM-DD" % name)
    for name in sorted(set(waiting_by_name) - seen):
        if name in local_only:
            out.append("stations/unanswered.json excuses %r, which only runs where the local inputs exist; "
                       "it is already left out of this comparison" % name)
        elif name in answered:
            out.append("stations/unanswered.json still excuses %r, which %s answers; a stale excuse is "
                       "how a gap stops being visible" % (name, report_name))
        else:
            out.append("stations/unanswered.json excuses %r, which acceptance.py does not register" % name)

    known = set(name for name, _line, _in in stations)
    retired_ids = {str(r.get("id")) for r in retired} | {str(r.get("station")) for r in retired}
    for row in (report.get("stations") or []):
        name, sid = str(row.get("station") or ""), str(row.get("id") or "")
        if name in known or sid in retired_ids or name in retired_ids:
            continue
        out.append("%s answers %r, which this tree no longer asks; restore it or retire it in "
                   "stations/retired.json" % (report_name, name))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="compare the archived report with the stations this tree asks")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--defines", default=None, help="the file whose station calls are the list")
    ap.add_argument("--report", default=None, help="the report to hold beside that list")
    ap.add_argument("--waiting", default=None, help="the register of stations added but not yet answered")
    ap.add_argument("--retired", default=None)
    a = ap.parse_args(argv)
    source = Path(a.defines) if a.defines else HERE / "acceptance.py"
    report_path = Path(a.report) if a.report else HERE / REPORTS[0]
    waiting_path = Path(a.waiting) if a.waiting else HERE / "stations" / "unanswered.json"
    retired_path = Path(a.retired) if a.retired else HERE / "stations" / "retired.json"

    if a.selftest:
        return selftest()

    stations, opaque = declared(source)
    if opaque:
        print("REFUSED: %d station call(s) at line(s) %s take a name that is not a literal, so this "
              "checker cannot read the list it is supposed to compare against"
              % (len(opaque), ", ".join(str(n) for n in opaque)))
        return 3
    waiting = load(waiting_path).get("waiting") or []
    retired = load(retired_path).get("retired") or []
    try:
        report = load(report_path)
    except Exception as e:
        print("REFUSED: cannot read %s: %s" % (report_path, e))
        return 3
    bad = problems(report, stations, waiting, retired, report_name=report_path.name)
    # Round 103: a count is a count under some rules. The report already carries the version it was
    # measured under; refusing a report that names none, and printing the distance between the two
    # versions when they differ, is what keeps "73 of 73" from outliving the battery it describes.
    said_rules, here_rules = None, rules_here()
    rule_bad, said_rules, here_rules = rules_problems(report, here_rules)
    bad.extend(rule_bad)
    ci_count = sum(1 for _n, _l, local_only in stations if not local_only)
    local_count = len(stations) - ci_count
    if bad:
        print("%d problem(s) between %s and %s:" % (len(bad), report_path.name, source.name))
        for p in bad:
            print(" - " + p)
        return 1
    answered = max(0, ci_count - len(waiting))
    print("%s answers %d of the %d station(s) a CI run asks, in a report written by run %s; "
          "%d registered as waiting on the next run; %d local-only station(s) are outside the "
          "comparison; 0 problem(s); the report was measured under %s and this tree asks %s%s"
          % (report_path.name, answered, ci_count,
             (report.get("binding") or {}).get("run_id"), len(waiting), local_count,
             said_rules, here_rules,
             "" if said_rules == here_rules else " -- the rules moved, so these numbers answer an older "
             "battery and a re-run is owed"))
    return 0


def _report(names, run="1234567890", total=None):
    return {"schema": "orb.acceptance/2",
            "total": len(names) if total is None else total,
            "binding": {"run_id": run, "tested_commit_sha": "0" * 40},
            "stations": [{"id": "st-" + n[-12:], "station": n, "status": "PASS"} for n in names]}


def selftest():
    src = HERE / "_selftest_acceptance.py"
    src.write_text(
        'def main():\n'
        '    station("a question the report answers", f)\n'
        '    station("another question the report answers", g)\n'
        '    station("a question added after the last run", h)\n'
        '    if not a.ci:\n'
        '        station("a question only the local machine can answer", i)\n'
        '    station(name_variable, j)\n',
        encoding="utf-8", newline="\n")
    try:
        stations, opaque = declared(src)
        ok_names = [n for n, _l, local_only in stations if not local_only]
        local_names = [n for n, _l, local_only in stations if local_only]
        checks, bad = [], []

        def check(label, cond):
            checks.append((label, bool(cond)))
            if not cond:
                bad.append(label)

        check("four stations, one of them local-only",
              len(stations) == 4 and local_names == ["a question only the local machine can answer"])
        check("a name that is not a literal is reported, not dropped", opaque == [7])

        answered = _report(ok_names[:2])
        waiting = [{"station": ok_names[2], "since": "2026-12-09",
                    "why": "added after the last workflow run wrote the tree report, so no run has answered it yet"}]
        retired = []
        check("a report that answers the older list is accepted when the new station is registered",
              problems(answered, stations, waiting, retired) == [])
        check("the current tree report is one station short and says so",
              any("has never answered it" in p for p in problems(answered, stations, [], retired)))
        check("an excuse without a date is refused",
              any("no since date" in p for p in problems(answered, stations,
                                                         [dict(waiting[0], since="")], retired)))
        check("an excuse shorter than the floor is refused",
              any("is the floor for a reason" in p for p in problems(answered, stations,
                                                                     [dict(waiting[0], why="later")], retired)))
        check("an excuse for a station the report now answers is refused as stale",
              any("stale excuse" in p for p in problems(_report(ok_names), stations, waiting, retired)))
        check("an excuse for a local-only station is refused as pointless",
              any("only runs where the local inputs exist" in p
                  for p in problems(_report(ok_names), stations, [dict(waiting[0], station=local_names[0])], retired)))
        check("an excuse for a station that does not exist is refused",
              any("does not register" in p
                  for p in problems(_report(ok_names), stations, [dict(waiting[0], station="a question nobody asks")], retired)))
        check("a report answering a station this tree dropped is refused",
              any("no longer asks" in p
                  for p in problems(_report(ok_names + ["a question that was deleted"]), stations, [], retired)))
        check("retiring that station in the register makes the disappearance decided",
              problems(_report(ok_names + ["a question that was deleted"]), stations, [],
                       [{"id": "st-", "station": "a question that was deleted",
                         "retired_on": "2026-12-09", "why": "the question moved to a station that asks it"}]) == [])
        check("a local run cannot describe the tree",
              any("only a workflow run may describe the tree" in p
                  for p in problems(_report(ok_names, run="local-2026-12-09"), stations, [], retired)))
        check("a report with no run id is refused",
              any("no run_id" in p for p in problems(_report(ok_names, run=""), stations, [], retired)))
        check("a total that disagrees with the rows is refused",
              any("says total" in p for p in problems(_report(ok_names, total=9), stations, [], retired)))
        check("an empty report is refused",
              any("names no stations at all" in p for p in problems(_report([]), stations, [], retired)))
        check("the same station registered twice is refused",
              any("registers the same station twice" in p
                  for p in problems(_report(ok_names), stations + [stations[0]], [], retired)))
        # Round 103: the count's rules. A report that names none is refused; one that names another
        # version is not refused (the tree may hold an older battery's report) but the distance is
        # printed, so a reader learns it here rather than from a later contradiction.
        named = dict(_report(ok_names), binding=dict(_report(ok_names)["binding"],
                                                     rule_version="rules-1a2b3c4d"))
        check("a report that says which rules it ran under passes the rule check",
              rules_problems(named, "rules-1a2b3c4d")[0] == [])
        check("a report that does not say which rules it ran under is refused",
              any("does not say which rules" in p
                  for p in rules_problems(_report(ok_names), "rules-1a2b3c4d")[0]))
        moved = rules_problems(named, "rules-9f9f9f9f")
        check("a report from older rules is not a refusal, but both versions are carried so the page can "
              "print the distance",
              moved[0] == [] and moved[1] == "rules-1a2b3c4d" and moved[2] == "rules-9f9f9f9f")
    finally:
        try:
            src.unlink()
        except OSError:
            pass
    for label, ok in checks:
        print(("ok   " if ok else "FAIL ") + label)
    print("%d of %d self-checks passed" % (sum(1 for _l, ok in checks if ok), len(checks)))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())