"""A station that disappears takes its question with it, and nothing in the battery would say so.

The bench answers its own questions one station at a time, and the only place the list of stations
lives is the report a run writes. Between two seats this repository went from 54 stations to 55 and
back without any check noticing: the count moved and the sentence moved with it, because both were
written by whoever added the station. A station that is *removed* is the dangerous shape, and it
looks exactly like a station that was never there.

So this checker holds two reports side by side: the one kept in the tree, which is what the last
workflow run answered, and the one this run just wrote. An id present in the first and absent from
the second is a refusal unless `stations/retired.json` says, for that id, when it was retired and
why. Renaming a station is not retiring it -- the id is what is counted, so prose can change freely.

It lives outside `acceptance.py` on purpose, for the same reason `publish_parity.py` does: a station
inside the battery cannot report that the battery lost a station, since the loss is the thing that
would stop it from running.
"""
import argparse, json, os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RETIRED = HERE / "retired.json"
STATUSES = ("PASS", "FAIL", "NOT_APPLICABLE", "UNKNOWN", "BLOCKED")
REASON_MIN = 40


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def station_ids(report: dict) -> dict[str, str]:
    return {str(s.get("id")): str(s.get("station")) for s in (report.get("stations") or [])}


def open_problems(report: dict) -> list[str]:
    """The report has to say what it ran on, or the comparison has nothing to stand on."""
    out = []
    b = report.get("binding") or {}
    for key in ("tested_commit_sha", "run_id"):
        if not str(b.get(key) or "").strip():
            out.append("the report has no %s, so it does not say what it ran on" % key)
    rows = report.get("stations") or []
    if not rows:
        out.append("the report names no stations at all")
    if report.get("total") not in (None, len(rows)):
        out.append("the report says total %s while it lists %d stations"
                   % (report.get("total"), len(rows)))
    for row in rows:
        if str(row.get("status")) not in STATUSES:
            out.append("%s has status %r, which is not one of the five words"
                       % (row.get("id"), row.get("status")))
    return out


def compare(archived: dict, current: dict, retired: list[dict]) -> list[str]:
    """Ids that were answered last time and are not answered now, unless a register says why."""
    old, new = station_ids(archived), station_ids(current)
    gone = sorted(set(old) - set(new))
    registered = {str(r.get("id")): r for r in retired}
    out = []
    for sid in gone:
        r = registered.get(sid)
        if r is None:
            out.append("%s (%s) was answered in the report kept in the tree and is not answered "
                       "here, and no register entry retires it" % (sid, old[sid]))
        elif not str(r.get("reason") or "").strip():
            out.append("%s is retired with no reason" % sid)
        elif len(str(r.get("reason") or "").strip()) < REASON_MIN:
            out.append("%s is retired with a reason too short to be a decision: %r"
                       % (sid, str(r.get("reason")).strip()))
        elif not str(r.get("on") or "").strip():
            out.append("%s is retired with no date" % sid)
    # An exemption for a station that is still there is a stale exemption: it would go on excusing
    # a removal for the rest of the project's life, which is how a register stops being read.
    for sid in sorted(registered):
        if sid in new:
            out.append("%s is retired in the register and is answered by this run anyway" % sid)
    return out


def report(archived: dict, current: dict, retired: list[dict]) -> int:
    old, new = station_ids(archived), station_ids(current)
    problems = open_problems(archived) + open_problems(current) + compare(archived, current, retired)
    gone = len(set(old) - set(new))
    added = sorted(set(new) - set(old))
    print("stations in the report kept in the tree: %d (commit %s, run %s)"
          % (len(old), str((archived.get("binding") or {}).get("tested_commit_sha") or "")[:7],
             (archived.get("binding") or {}).get("run_id")))
    print("  stations answered by this run: %d" % len(new))
    print("  gone since then: %d, retired by register: %d, added since then: %d"
          % (gone, len(retired), len(added)))
    for sid in added[:5]:
        print("    added: %s (%s)" % (sid, new[sid]))
    for line in problems[:20]:
        print("    " + line)
    if len(problems) > 20:
        print("    ... and %d more" % (len(problems) - 20))
    print("LEDGER OK" if not problems else "LEDGER FAILED")
    return 0 if not problems else 1


def selftest() -> int:
    checks = []

    def check(name, cond):
        checks.append((name, bool(cond)))

    def rep(ids, commit="a" * 40, run="1", statuses=None):
        rows = [{"id": i, "station": "s " + i, "status": (statuses or {}).get(i, "PASS")}
                for i in ids]
        return {"schema": "orb.acceptance/2", "binding": {"tested_commit_sha": commit, "run_id": run},
                "stations": rows, "total": len(rows),
                "status_counts": {"PASS": len(rows), "FAIL": 0}}

    base = rep(["st-a", "st-b", "st-c"])
    check("the same stations twice is not a problem", compare(base, rep(["st-a", "st-b", "st-c"]), []) == [])
    check("a station that disappears is refused, and the sentence names it",
          compare(base, rep(["st-a", "st-b"]), []) ==
          ["st-c (s st-c) was answered in the report kept in the tree and is not answered here, "
           "and no register entry retires it"])
    good = [{"id": "st-c", "on": "2026-12-08",
             "reason": "the question moved into the merge checker, which asks it of both engines"}]
    check("a retired station passes when the register says when and why",
          compare(base, rep(["st-a", "st-b"]), good) == [])
    check("a reason too short to be a decision is refused",
          any("too short" in p for p in compare(base, rep(["st-a", "st-b"]),
                                                 [{"id": "st-c", "on": "2026-12-08", "reason": "gone"}])))
    check("a register entry with no date is refused",
          any("no date" in p for p in compare(base, rep(["st-a", "st-b"]),
                                              [{"id": "st-c", "reason": good[0]["reason"]}])))
    check("an exemption for a station that is still answered is refused, so it cannot go stale",
          any("anyway" in p for p in compare(base, rep(["st-a", "st-b", "st-c"]), good)))
    check("an added station is not a problem", compare(base, rep(["st-a", "st-b", "st-c", "st-d"]), []) == [])
    check("a report with no binding is refused, because it says nothing to compare against",
          any("no tested_commit_sha" in p for p in open_problems(rep(["st-a"], commit=""))))
    check("a report whose total disagrees with its rows is refused",
          any("total" in p for p in open_problems({**base, "total": 5})))
    check("a sixth status word is refused",
          any("five words" in p for p in open_problems(rep(["st-a"], statuses={"st-a": "OK"}))))
    check("an empty report is refused", any("no stations" in p for p in open_problems(rep([]))))

    passed = sum(1 for _, c in checks if c)
    for name, c in checks:
        print(("  ok   " if c else "  FAIL ") + name)
    print("%d/%d checks" % (passed, len(checks)))
    return 0 if passed == len(checks) else 1


def main(argv) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--archived", default=None)
    ap.add_argument("--current", default=None)
    ap.add_argument("--register", default=None)
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if a.check:
        archived = load(Path(a.archived or (ROOT / "acceptance_report.json")))
        current = load(Path(a.current or (ROOT / "acceptance_report.json")))
        reg = load(Path(a.register or RETIRED)) if Path(a.register or RETIRED).exists() else {"retired": []}
        return report(archived, current, list(reg.get("retired") or []))
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
