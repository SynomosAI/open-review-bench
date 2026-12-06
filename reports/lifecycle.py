"""What happened to the document, kept apart from what the tests found.

A report is published, then corrected, then possibly withdrawn. None of those is a test result, and the
plan is explicit about it: a withdrawal does not mean the test failed, and a passing test does not mean the
document is valid. So this file governs the second field -- the lifecycle -- and never touches the first.

The ledger already knows which exhibits a report cites, and which have been withdrawn. That knowledge is
useless until something acts on it: a report still citing a withdrawn exhibit is a report someone must look
at again. Rule R2 is that act, and it is the reason this module exists rather than a paragraph in a policy.

  python reports/lifecycle.py --publish --report ORB-REPORT-0001 --why "..."
  python reports/lifecycle.py --republish --report ORB-REPORT-0001 --why "..."
  python reports/lifecycle.py --withdraw --report ORB-REPORT-0001 --why "..."
  python reports/lifecycle.py --status
  python reports/lifecycle.py --check
  python reports/lifecycle.py --selftest

Six rules, each checked against the files rather than asserted. `--check` refuses a report whose bytes moved
without an event, a report still ACTIVE while an exhibit it cites is withdrawn, a status spelled as a
result, an event with a two-word reason, and a correction that does not name what it supersedes.
"""

import hashlib
import json
import os
import re
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EVENTS = os.path.join(HERE, "lifecycle.jsonl")
SCHEMA = os.path.join(HERE, "report_lifecycle_schema.json")
LEDGER = os.path.join(ROOT, "ledger", "evidence.jsonl")


def schema():
    return json.load(open(SCHEMA, encoding="utf-8"))


def sha_file(p):
    return "sha256:" + hashlib.sha256(open(p, "rb").read()).hexdigest()


def read_events(root=HERE):
    p = os.path.join(root, "lifecycle.jsonl")
    if not os.path.exists(p):
        return []
    out = []
    for line in open(p, encoding="utf-8"):
        line = line.strip()
        if line:
            out.append(json.loads(line))
    return out


def refuse(ev):
    """Refuse a malformed event before it reaches the file.

    The first version wrote the event and let `--check` complain afterwards. That is backwards: an event log
    that accepts a line with no reason and then reports it is an event log whose history has to be repaired
    by hand. This is the same standard `--check` applies, moved to the write. The two cross-file rules (R1
    bytes moved, R2 withdrawn exhibit) cannot be decided here, because they are about other files.
    """
    m = schema()
    if ev.get("event") not in m["event_enum"]:
        raise SystemExit("%s: %r is not a lifecycle event" % (ev.get("report_id", "?"), ev.get("event")))
    for k in m["event_required"]:
        if not ev.get(k):
            raise SystemExit("%s: a %s event must carry %s" % (ev.get("report_id", "?"), ev.get("event"), k))
    why = ev.get("why", "")
    if len(why.split()) < 8:
        raise SystemExit("%s: R4 the reason must be at least eight words, got %r"
                         % (ev.get("report_id", "?"), why))
    if ev.get("event") in ("correction_requested", "correction_published") and not ev.get("supersedes"):
        raise SystemExit("%s: R6 a correction must name the report it supersedes" % ev.get("report_id", "?"))
    if ev.get("status") in m["result_enum"]:
        raise SystemExit("%s: R3 %r is a result, not a lifecycle state" % (ev.get("report_id", "?"),
                                                                           ev.get("status")))


def append(root, ev):
    ev = dict(ev)
    refuse(ev)
    ev["seq"] = len(read_events(root)) + 1
    with open(os.path.join(root, "lifecycle.jsonl"), "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(ev, ensure_ascii=False, sort_keys=True) + "\n")
    return ev


def statuses(evs):
    """report_id -> status, derived from the last event. The status is never stored as a field."""
    m = schema()
    st = {}
    for ev in evs:
        if ev.get("event") in m["derived_status"]:
            st[ev["report_id"]] = m["derived_status"][ev["event"]]
    return st


def report_path(report_id, root=None):
    return os.path.join(root or HERE, report_id + ".json")


def published_hash(evs, report_id):
    h = None
    for ev in evs:
        if ev["report_id"] == report_id and ev["event"] in ("published", "republished", "correction_published"):
            h = ev.get("sha256")
    return h


def problems(root=HERE):
    m = schema()
    evs = read_events(root)
    bad = []
    st = statuses(evs)
    ids = {e["report_id"] for e in evs}

    for ev in evs:
        if ev.get("event") not in m["event_enum"]:
            bad.append("%s: event %r is not in the schema" % (ev.get("report_id", "?"), ev.get("event")))
        for k in m["event_required"]:
            if not ev.get(k):
                bad.append("%s: %s event has no %s" % (ev.get("report_id", "?"), ev.get("event"), k))
        why = ev.get("why", "")
        if why and len(why.split()) < 8:
            bad.append("%s: R4 the reason %r is under eight words" % (ev.get("report_id", "?"), why))
        if ev.get("event") in ("correction_requested", "correction_published") and not ev.get("supersedes"):
            bad.append("%s: R6 a correction must name the report it supersedes" % ev.get("report_id", "?"))
        if ev.get("status") in m["result_enum"]:
            bad.append("%s: R3 %r is a result, not a lifecycle state" % (ev.get("report_id", "?"), ev.get("status")))

    # R1: bytes moved without an event
    for rid in sorted(ids):
        p = report_path(rid, root)
        want = published_hash(evs, rid)
        if not os.path.exists(p):
            bad.append("%s: published but the file is gone; R5 keeps history, it does not delete it" % rid)
            continue
        got = sha_file(p)
        if want and got != want:
            bad.append("%s: R1 ALTERED, published as %s, now %s -- republish with a reason"
                       % (rid, want[7:19], got[7:19]))

    # R2: an exhibit withdrawn under a report that is still ACTIVE
    led = {}
    if os.path.exists(LEDGER):
        for line in open(LEDGER, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            ev = json.loads(line)
            led.setdefault(ev.get("id"), set()).add(ev.get("event"))
    withdrawn = {k for k, v in led.items() if "retracted" in v}
    for rid in sorted(ids):
        p = report_path(rid, root)
        if not os.path.exists(p):
            continue
        try:
            doc = json.load(open(p, encoding="utf-8"))
        except Exception:
            continue
        refs = {r.get("id") for r in doc.get("evidence_refs", [])}
        hit = refs & withdrawn
        if hit and st.get(rid) == "ACTIVE":
            bad.append("%s: R2 cites withdrawn %s and is still ACTIVE; it must go to UNDER_REVIEW"
                       % (rid, ", ".join(sorted(hit))))
    return bad


def record(event, report_id, why, by, supersedes=None, root=HERE):
    if event in ("published", "republished", "correction_published"):
        p = report_path(report_id) if root == HERE else os.path.join(root, report_id + ".json")
        sha = sha_file(p)
    else:
        sha = None
    ev = {"event": event, "report_id": report_id, "at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
          "by": by, "why": why}
    if sha:
        ev["sha256"] = sha
    if supersedes:
        ev["supersedes"] = supersedes
    return append(root, ev)


def selftest():
    checks = {}
    with tempfile.TemporaryDirectory() as td:
        doc = {"report_id": "ORB-REPORT-0001", "summary": "GAP", "evidence_refs": [{"id": "EV-0001", "sha256": "x"}]}
        p = os.path.join(td, "ORB-REPORT-0001.json")
        json.dump(doc, open(p, "w", encoding="utf-8"))
        record("published", "ORB-REPORT-0001", "first publication of the report generated from this run", "maintainer", root=td)
        checks["a fresh report verifies clean"] = problems(td) == []

        data = open(p, "rb").read()
        open(p, "wb").write(data.replace(b"GAP", b"PASS"))
        v = problems(td)
        checks["R1 a silent edit is ALTERED"] = any("ALTERED" in x for x in v)
        record("republished", "ORB-REPORT-0001", "the summary was corrected after the run was repeated", "maintainer", root=td)
        checks["republishing with a reason clears the alarm"] = problems(td) == []

        record("withdrawn", "ORB-REPORT-0001", "an exhibit behind it was withdrawn pending a re-run of the checks", "maintainer", root=td)
        checks["R5 withdrawal keeps the history"] = len(read_events(td)) == 3
        checks["withdrawal is a status, not a result"] = statuses(read_events(td))["ORB-REPORT-0001"] == "WITHDRAWN"

        def refused(ev):
            try:
                append(td, ev)
            except SystemExit:
                return True
            return False

        def written_then_caught(ev):
            """A malformed line already in the file -- as if an older version had accepted it -- is still caught."""
            clean = {k: v for k, v in ev.items() if not k.startswith("_")}
            with open(os.path.join(td, "lifecycle.jsonl"), "a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(clean, ensure_ascii=False, sort_keys=True) + "\n")
            return ev.get("_rule", "") in "".join(problems(td))

        bad = {"event": "disputed", "report_id": "ORB-REPORT-0001", "at": "x", "by": "y", "why": "fix",
               "_rule": "R4"}
        checks["R4 a two-word reason is refused before it is written"] = refused(bad)
        checks["R4 a short reason already in the file is still caught"] = written_then_caught(dict(bad))

        bad2 = {"event": "review_closed", "report_id": "ORB-REPORT-0001", "at": "x", "by": "y",
                "why": "the review finished and the reviewer agreed with the correction", "status": "PASS",
                "_rule": "R3"}
        checks["R3 a status written as a result is refused"] = refused(bad2)
        checks["R3 a result in the status field is caught in the file"] = written_then_caught(dict(bad2))

        bad3 = {"event": "correction_published", "report_id": "ORB-REPORT-0002", "at": "x", "by": "y",
                "why": "a corrected report replaces the earlier one after new evidence arrived", "_rule": "R6"}
        checks["R6 a correction must name what it supersedes"] = refused(bad3)
        checks["R6 an unnamed supersession is caught in the file"] = written_then_caught(dict(bad3))

    # R2 against a fabricated ledger, since the real one has no withdrawn exhibit yet
    with tempfile.TemporaryDirectory() as td2:
        os.makedirs(os.path.join(td2, "ledger"))
        open(os.path.join(td2, "ledger", "evidence.jsonl"), "w", encoding="utf-8").write(
            json.dumps({"event": "taken", "id": "EV-9", "sha256": "a"}) + "\n" +
            json.dumps({"event": "retracted", "id": "EV-9", "why": "w"}) + "\n")
        p = os.path.join(td2, "ORB-REPORT-0001.json")
        json.dump({"report_id": "ORB-REPORT-0001", "evidence_refs": [{"id": "EV-9"}]}, open(p, "w", encoding="utf-8"))
        global LEDGER
        saved = LEDGER
        LEDGER = os.path.join(td2, "ledger", "evidence.jsonl")
        try:
            record("published", "ORB-REPORT-0001", "published while the exhibit it cites was still held", "maintainer", root=td2)
            v = problems(td2)
        finally:
            LEDGER = saved
        checks["R2 an ACTIVE report citing a withdrawn exhibit is refused"] = any("R2" in x for x in v)
    for name, ok in checks.items():
        print("  %s %s" % ("ok  " if ok else "FAIL", name))
    print("lifecycle self-test %d/%d" % (sum(checks.values()), len(checks)))
    return 0 if all(checks.values()) else 1


def main(argv):
    if "--selftest" in argv:
        return selftest()
    if "--check" in argv:
        bad = problems()
        for b in bad:
            print("  BROKEN " + b)
        st = statuses(read_events())
        print("%d event(s) over %d report(s); %d problem(s)" % (len(read_events()), len(st), len(bad)))
        return 1 if bad else 0
    if "--status" in argv:
        st = statuses(read_events())
        for rid, s in sorted(st.items()):
            print("%s  %s" % (rid, s))
        return 0
    for flag, event in (("--publish", "published"), ("--republish", "republished"),
                        ("--withdraw", "withdrawn"), ("--supersede", "superseded"),
                        ("--dispute", "disputed"), ("--correction", "correction_requested")):
        if flag in argv:
            rid = (argv[argv.index("--report") + 1] if "--report" in argv
                   else argv[argv.index(flag) + 1])
            why = argv[argv.index("--why") + 1] if "--why" in argv else ""
            sup = argv[argv.index("--supersedes") + 1] if "--supersedes" in argv else None
            record(event, rid, why, argv[argv.index("--by") + 1] if "--by" in argv else "maintainer",
                   supersedes=sup)
            print("%s: %s" % (rid, event))
            return 0
    print("usage: lifecycle.py [--publish|--republish|--withdraw|--supersede|--dispute|--correction REPORT"
          " --why W] | --status | --check | --selftest ]")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))