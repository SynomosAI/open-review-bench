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


def rules_here(root=None):
    """Round 104: the version AND the three digests it is made of, from this tree.

    Round 103 printed a version number, which answers "same or different" and nothing else. A reader who
    sees `rules-45354e95` against `rules-765e22d6` still has to trust that one of them belongs to the
    battery that produced the numbers; what they cannot see is *which file moved*, so they cannot tell a
    requirement row being added from the station code itself changing. Returns (version, rows).
    """
    import hashlib
    root = root or HERE
    rows, h = [], hashlib.sha256()
    for p in RULE_FILES:
        try:
            digest = hashlib.sha256((root / p).read_bytes()).hexdigest()
        except OSError:
            digest = None
        rows.append({"path": p, "sha256": digest})
        h.update(("%s:%s\n" % (p, digest)).encode("utf-8"))
    return "rules-" + h.hexdigest()[:8], rows


def _said_rows(report):
    """The per-file digests a report carries, as (rows, problem). Absent is allowed for older reports."""
    rows = ((report or {}).get("binding") or {}).get("rules")
    if rows is None:
        return None, None
    if not isinstance(rows, list) or len(rows) != len(RULE_FILES):
        return None, ("the report carries %s rule file row(s) where this tree's rules are made of %d, so "
                      "its version cannot be re-derived from its own rows"
                      % (len(rows) if isinstance(rows, list) else "no", len(RULE_FILES)))
    out = []
    for p, row in zip(RULE_FILES, rows):
        if not isinstance(row, dict) or row.get("path") != p:
            return None, ("the report's rule rows are not the files this tree's rules are made of: expected "
                          "%r in that position and found %r" % (p, (row or {}).get("path")))
        out.append({"path": p, "sha256": row.get("sha256")})
    return out, None


def _version_of(rows):
    import hashlib
    h = hashlib.sha256()
    for r in rows:
        h.update(("%s:%s\n" % (r["path"], r["sha256"])).encode("utf-8"))
    return "rules-" + h.hexdigest()[:8]


def rules_problems(report, here=None, here_rows=None):
    """Round 103/104: a count without the rules it was reached under is a number with no subject.

    Returns (refusals, said, here_rules, drift) where drift names the rule files that differ, each as
    (path, the digest the report carries, the digest this tree has). Divergence is still not a refusal --
    the tree may hold an older battery's report and `stations/unanswered.json` is how a re-run is declared
    owed -- but a reader now learns *which file moved* from this run, not from a later contradiction.

    Refused, because they are not divergences but broken claims: a report naming no rules; a report whose
    rows do not hash back to the version it prints; rows that are not the three files this tree's rules
    are made of.
    """
    if here_rows is None:
        computed, here_rows = rules_here()
        if here is None:
            here = computed
    entire = here is None
    here = here if here is not None else _version_of(here_rows)
    said = str(((report or {}).get("binding") or {}).get("rule_version") or "").strip()
    bad, drift = [], []
    if not RULE_VERSION.match(said):
        bad.append("the report does not say which rules it was measured under: binding.rule_version is %r, "
                   "and a count without its rules is a number with no subject" % (said or "missing",))
    rows, row_problem = _said_rows(report)
    if row_problem:
        bad.append(row_problem)
    elif rows is not None:
        rederived = _version_of(rows)
        if rederived != said:
            bad.append("the report prints %s but the three rule rows it carries hash to %s; one of those two "
                       "is stale, and a version that does not follow from its own rows cannot be compared "
                       "with anything" % (said or "no version", rederived))
        for r, t in zip(rows, here_rows):
            if r["sha256"] != t["sha256"]:
                drift.append((r["path"], r["sha256"], t["sha256"]))
    return bad, said, here, drift


def registered_moves(doc=None, root=None):
    """Round 105: for each governed rule path, the id and digest of the newest entry that records it.

    A move named by a digest is visible but not explained. `governance/rule_changes.json` is where this
    project writes reasons down, so a moved rule file whose current bytes are not the bytes of the newest
    entry for that path is a bar raised where nobody wrote it down -- round 104 could see that move and
    could not say whether anyone had answered for it.
    """
    root = root or HERE
    if doc is None:
        try:
            doc = json.loads((root / "governance" / "rule_changes.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
    out = {}
    for name, rule in (doc.get("rules") or {}).items():
        path = (rule or {}).get("path")
        if not path:
            continue
        entries = [e for e in (doc.get("entries") or []) if isinstance(e, dict) and e.get("rule") == name]
        if not entries:
            continue
        last = entries[-1]
        out[path] = {"rule": name, "entry": last.get("id"), "sha256": last.get("rules_sha256"),
                     # Round 106: a file cannot record its own digest, so an entry about the register
                     # records the entries behind it. Its digest is not comparable to the file's.
                     "self": last.get("rule") == "register"}
    return out


def registration_sentence(drift, registered):
    """Round 105: say, per moved file, whether a written reason already covers the bytes now in the tree."""
    if not drift:
        return ""
    parts = []
    for path, _said, here_sha in drift:
        rec = registered.get(path)
        if rec and rec.get("self"):
            parts.append("%s moved and the move is registered as %s -- the register governs itself by "
                         "prefix, so its entry names the entries behind it rather than these bytes"
                         % (path, rec.get("entry")))
        elif rec and rec.get("sha256") == here_sha:
            parts.append("%s moved and the move is registered as %s" % (path, rec.get("entry")))
        elif rec:
            parts.append("%s moved and no governance entry records these bytes: %s carries %s, the tree hashes %s"
                         % (path, rec.get("entry"), str(rec.get("sha256"))[:12], str(here_sha)[:12]))
        else:
            parts.append("%s moved and no governance entry covers it at all, so nobody has written down why"
                         % path)
    return "; ".join(parts)


def drift_sentence(drift, here_rows):
    """One line naming the files that moved, with the two digests for each -- the round 104 answer."""
    if not drift:
        return ""
    parts = []
    for path, said_sha, here_sha in drift:
        parts.append("%s (the report hashes %s, this tree hashes %s)"
                     % (path, (said_sha or "nothing")[:12], (here_sha or "nothing")[:12]))
    same = [r["path"] for r in here_rows if r["path"] not in {p for p, _s, _h in drift}]
    tail = ("; %s did not move" % ", ".join(same)) if same else ""
    return "the difference is in %s%s" % (" and ".join(parts), tail)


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
    # Round 103/104: a count is a count under some rules. The report carries the version it was measured
    # under and the three digests behind it; refusing a report whose version does not follow from its own
    # rows, and naming which file moved when the two versions differ, is what keeps "73 of 73" from
    # outliving the battery it describes without ever saying how.
    here_rules, here_rows = rules_here()
    rule_bad, said_rules, here_rules, drift = rules_problems(report, here_rules, here_rows)
    bad.extend(rule_bad)
    ci_count = sum(1 for _n, _l, local_only in stations if not local_only)
    local_count = len(stations) - ci_count
    if bad:
        print("%d problem(s) between %s and %s:" % (len(bad), report_path.name, source.name))
        for p in bad:
            print(" - " + p)
        return 1
    answered = max(0, ci_count - len(waiting))
    tail = "" if said_rules == here_rules else (
        " -- the rules moved, so these numbers answer an older battery and a re-run is owed")
    if drift:
        tail += "; " + drift_sentence(drift, here_rows)
        registration = registration_sentence(drift, registered_moves())
        if registration:
            tail += "; " + registration
    print("%s answers %d of the %d station(s) a CI run asks, in a report written by run %s; "
          "%d registered as waiting on the next run; %d local-only station(s) are outside the "
          "comparison; 0 problem(s); the report was measured under %s and this tree asks %s%s"
          % (report_path.name, answered, ci_count,
             (report.get("binding") or {}).get("run_id"), len(waiting), local_count,
             said_rules, here_rules, tail))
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

        # Round 104: the version is not a number to trust, it is the digest of three rows. So the rows are
        # checked on their own terms -- they must be the three files, and they must hash back to the
        # version printed -- and when the versions differ the drift is named file by file.
        here_rows = [{"path": "acceptance.py", "sha256": "a" * 64},
                     {"path": "requirements/requirements.json", "sha256": "b" * 64},
                     {"path": "governance/rule_changes.json", "sha256": "c" * 64}]
        here_ver = _version_of(here_rows)
        rows_ok = dict(_report(ok_names), binding=dict(
            _report(ok_names)["binding"], rule_version=here_ver, rules=here_rows))
        state = rules_problems(rows_ok, here_ver, here_rows)
        check("a report whose rows hash to the version it prints passes, and no file is named as moved",
              state[0] == [] and state[3] == [])
        # one file moved: the station code itself
        other_rows = [dict(here_rows[0], sha256="d" * 64), here_rows[1], here_rows[2]]
        other_ver = _version_of(other_rows)
        old = dict(rows_ok, binding=dict(rows_ok["binding"], rule_version=other_ver, rules=other_rows))
        st = rules_problems(old, here_ver, here_rows)
        check("a report measured before the station code moved is not refused, and the file that moved is "
              "named with both digests",
              st[0] == [] and [p for p, _s, _h in st[3]] == ["acceptance.py"]
              and "acceptance.py (the report hashes dddddddddddd, this tree hashes aaaaaaaaaaaa)"
              in drift_sentence(st[3], here_rows)
              and drift_sentence(st[3], here_rows).endswith(
                  "; requirements/requirements.json, governance/rule_changes.json did not move"))
        # two files moved: both are named, in the order this tree's rules are made of
        two_rows = [other_rows[0], here_rows[1], dict(here_rows[2], sha256="e" * 64)]
        two = dict(rows_ok, binding=dict(rows_ok["binding"], rule_version=_version_of(two_rows), rules=two_rows))
        st2 = rules_problems(two, here_ver, here_rows)
        check("two files moved and both are named, in the order the rules are made of",
              [p for p, _s, _h in st2[3]] == ["acceptance.py", "governance/rule_changes.json"])
        # a version that does not follow from the rows it carries is refused, not compared
        forged = dict(rows_ok, binding=dict(rows_ok["binding"], rule_version="rules-1a2b3c4d"))
        check("a report printing a version its own rows do not hash to is refused, not compared",
              any("does not follow from its own rows" in p or "hash to" in p
                  for p in rules_problems(forged, here_ver, here_rows)[0]))
        # rows for the wrong files are refused
        wrong = dict(rows_ok, binding=dict(rows_ok["binding"], rules=[
            dict(here_rows[1], path="acceptance.py"), here_rows[0], here_rows[2]]))
        check("rule rows for the wrong files are refused by name",
              any("not the files this tree's rules are made of" in p
                  for p in rules_problems(wrong, here_ver, here_rows)[0]))
        # a two-row report is refused: this tree's rules are three files
        short = dict(rows_ok, binding=dict(rows_ok["binding"], rules=here_rows[:2]))
        check("a report carrying two rule rows where the rules are three files is refused",
              any("rule file row(s)" in p for p in rules_problems(short, here_ver, here_rows)[0]))
        # an older report with no rows at all is still only a version comparison, not a refusal
        oldstyle = dict(rows_ok, binding={"rule_version": here_ver})
        check("a report from before the rows existed is compared by version and not refused for missing rows",
              rules_problems(oldstyle, here_ver, here_rows)[0] == [])

        # Round 105: a move named by a digest is visible; whether anyone answered for it is a second
        # question, and the governance register is where this project answers it.
        doc = {"rules": {"requirements": {"path": "requirements/requirements.json"}},
               "entries": [{"id": "RC-0002", "rule": "requirements", "rules_sha256": "b" * 64}]}
        reg = registered_moves(doc)
        check("the newest governance entry for a rule path is the one that speaks for it",
              reg.get("requirements/requirements.json", {}).get("entry") == "RC-0002")
        mine = [("requirements/requirements.json", "d" * 64, "b" * 64)]
        check("a move whose bytes are the registered bytes says the move is registered, by id",
              "the move is registered as RC-0002" in registration_sentence(mine, reg))
        unreg = [("requirements/requirements.json", "d" * 64, "e" * 64)]
        check("a move whose bytes no entry records says so, with both digests",
              "no governance entry records these bytes" in registration_sentence(unreg, reg)
              and "eeeeeeeeeeee" in registration_sentence(unreg, reg))
        check("a moved file the register never governs says nobody has written down why",
              "no governance entry covers it at all" in
              registration_sentence([("acceptance.py", "d" * 64, "f" * 64)], reg))
        check("no drift means nothing is said about registration",
              registration_sentence([], reg) == "")

        # Round 106: the register is a rule too. Its entry records the entries behind it, so its digest
        # can never equal the file's own, and the sentence must say that instead of claiming a mismatch.
        selfdoc = {"rules": {"register": {"path": "governance/rule_changes.json"}},
                   "entries": [{"id": "RC-0006", "rule": "register", "rules_sha256": "a" * 64}]}
        selfreg = registered_moves(selfdoc)
        check("the register's own path is read as governed by prefix, not by its file digest",
              selfreg.get("governance/rule_changes.json", {}).get("self") is True)
        said = registration_sentence([("governance/rule_changes.json", "d" * 64, "c" * 64)], selfreg)
        check("a moved register is called registered, with the prefix reason and no byte mismatch",
              "RC-0006" in said and "by prefix" in said and "no governance entry" not in said)
        other = registered_moves({"rules": {"uc30": {"path": "uc30/check_uc30.py"}},
                                  "entries": [{"id": "RC-0001", "rule": "uc30", "rules_sha256": "a" * 64}]})
        check("a rule that is not the register is still compared byte for byte",
              other.get("uc30/check_uc30.py", {}).get("self") is False)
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