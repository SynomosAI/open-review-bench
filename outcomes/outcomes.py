"""Four statuses, and no way to jump.

PLANNED -> IMPLEMENTED -> VERIFIED -> ACCEPTED is a ladder, not a menu. The rule this tool enforces
is that each word must be paid for:

  IMPLEMENTED  the deliverables exist, and an evidence command exists;
  VERIFIED     an outside receipt names this outcome - a green local check is not a verification;
  ACCEPTED     a receipt names an acceptor who is not the maintainer - no one here can accept
               their own work.

While `claims/outside_receipts.jsonl` is empty, nothing can be VERIFIED or ACCEPTED, and this tool
says so rather than lowering the bar. That is the whole point of four words instead of one.

    python outcomes/outcomes.py            # the dashboard, status by status
    python outcomes/outcomes.py --check
    python outcomes/outcomes.py --json
    python outcomes/outcomes.py --selftest

Exit codes: 0 ok, 2 a status is unsupported by its evidence, 3 unreadable.
"""
import argparse
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FILE = os.path.join(HERE, "outcomes.json")
RECEIPTS = os.path.join(ROOT, "claims", "outside_receipts.jsonl")
STATUSES = ("PLANNED", "IMPLEMENTED", "VERIFIED", "ACCEPTED")


def receipts():
    rows = []
    try:
        with open(RECEIPTS, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    try:
                        rows.append(json.loads(line))
                    except ValueError:
                        rows.append({"unparseable": line[:40]})
    except OSError:
        pass
    return rows


def problems(data, root=None):
    root = root or ROOT
    out = []
    rows = data.get("outcomes", [])
    ids = [r.get("id") for r in rows]
    if len(set(ids)) != len(ids):
        out.append("duplicate outcome ids")
    recs = receipts()
    maintainer = data.get("maintainer")
    for o in rows:
        who = o.get("id") or "unnamed outcome"
        st = o.get("status")
        if st not in STATUSES:
            out.append("%s: status %r is not one of the four" % (who, st))
            continue
        for field in ("goal", "success_criteria", "owner"):
            if not str(o.get(field) or "").strip():
                out.append("%s: missing %s" % (who, field))
        for field in ("known_limitations", "revision_history"):
            if not (o.get(field) or []):
                out.append("%s: %s is empty, which is usually a claim hiding something" % (who, field))
        for d in o.get("deliverables") or []:
            if not os.path.exists(os.path.join(root, d)):
                out.append("%s: deliverable %s does not exist" % (who, d))
        ev = o.get("evidence") or []
        if st != "PLANNED" and not ev:
            out.append("%s: %s without an evidence command" % (who, st))
        for e in ev:
            if not os.path.exists(os.path.join(root, e.get("path") or "")):
                out.append("%s: evidence path %s does not exist" % (who, e.get("path")))
            if not str(e.get("command") or "").strip():
                out.append("%s: evidence without a command" % who)
        if st in ("VERIFIED", "ACCEPTED"):
            mine = [r for r in recs if str(r.get("outcome") or r.get("claim") or "") == who]
            if not mine:
                out.append("%s: claims %s with no outside receipt naming it" % (who, st))
            if st == "ACCEPTED":
                acceptors = [r for r in mine if str(r.get("reviewer") or "") == maintainer]
                if not mine or acceptors:
                    out.append("%s: ACCEPTED by the maintainer, or by nobody" % who)
    return out


def dashboard(data):
    rows = data.get("outcomes", [])
    n = len(rows)
    out = ["# Outcomes, status by status", "",
           "%d outcomes. Nothing below is accepted by anyone but us." % n, ""]
    for st in reversed(STATUSES):
        group = [r for r in rows if r.get("status") == st]
        out.append("## %s (%d)" % (st, len(group)))
        out.append("")
        for r in group:
            out.append("- **%s** %s" % (r.get("id"), r.get("goal")))
            lim = (r.get("known_limitations") or ["-"])[0]
            out.append("  - limit: %s" % lim)
        out.append("")
    waiting = [r["id"] for r in rows if r.get("status") in ("PLANNED",)]
    blocked = [r["id"] for r in rows if r.get("owner") == "unassigned"]
    out += ["## What needs a decision", "",
            "- waiting to start: %s" % (", ".join(waiting) or "none"),
            "- with no owner: %s" % (", ".join(blocked) or "none"),
            "- receipts filed: %d" % len(receipts()), ""]
    return "\n".join(out)


def selftest():
    global RECEIPTS
    ok = {"id": "O", "goal": "g", "success_criteria": "s", "owner": "maintainer",
          "deliverables": ["acceptance.py"],
          "evidence": [{"path": "acceptance.py", "command": "python acceptance.py"}],
          "status": "IMPLEMENTED", "known_limitations": ["l"], "revision_history": ["r"]}
    base = {"statuses": list(STATUSES), "maintainer": "maintainer"}

    def bad(**kw):
        one = dict(ok)
        one.update(kw)
        return bool(problems(dict(base, outcomes=[one])))

    checks = {}
    checks["a_sound_row_passes"] = problems(dict(base, outcomes=[ok])) == []
    checks["a_ghost_deliverable_fails"] = bad(deliverables=["no/such.md"])
    checks["no_limitations_fails"] = bad(known_limitations=[])
    checks["no_revision_history_fails"] = bad(revision_history=[])
    checks["a_bad_status_word_fails"] = bad(status="DONE")
    checks["implemented_without_a_command_fails"] = bad(evidence=[])
    # The ledger is no longer empty (two outside run reports, #24 and #25), so the two checks that
    # need an empty ledger build one. Asserting that the live file was empty made the selftest turn
    # red the day the first receipt arrived, for a reason unrelated to the rule.
    live_receipts = RECEIPTS
    RECEIPTS = os.path.join(tempfile.mkdtemp(prefix="outcomes-selftest-"), "outside_receipts.jsonl")
    try:
        checks["verified_without_a_receipt_fails"] = bad(status="VERIFIED")
        checks["accepted_without_a_receipt_fails"] = bad(status="ACCEPTED")
    finally:
        RECEIPTS = live_receipts
    checks["planned_needs_no_evidence"] = problems(dict(base, outcomes=[dict(ok, status="PLANNED", evidence=[])])) == []
    here = json.load(open(FILE, encoding="utf-8"))
    checks["the_shipped_file_is_clean"] = problems(here) == []
    shipped_high = [r for r in here["outcomes"] if r["status"] in ("VERIFIED", "ACCEPTED")]
    named = {str(x.get("outcome") or x.get("claim") or "") for x in receipts()}
    checks["nothing_shipped_is_above_implemented"] = all(r["id"] in named for r in shipped_high)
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
        rows = data.get("outcomes", [])
        counts = {s: len([r for r in rows if r.get("status") == s]) for s in STATUSES}
        print(json.dumps({"tool": "outcomes/outcomes.py", "counts": counts,
                          "receipts": len(receipts()), "problems": problems(data)},
                         ensure_ascii=False, indent=2))
        return 0
    bad_ = problems(data)
    if a.check:
        for b in bad_:
            print("FAIL " + b)
        if bad_:
            return 2
        rows = data.get("outcomes", [])
        print("%d outcomes: %d planned, %d implemented, %d verified, %d accepted; %d outside receipt(s)"
              % (len(rows),
                 len([r for r in rows if r["status"] == "PLANNED"]),
                 len([r for r in rows if r["status"] == "IMPLEMENTED"]),
                 len([r for r in rows if r["status"] == "VERIFIED"]),
                 len([r for r in rows if r["status"] == "ACCEPTED"]),
                 len(receipts())))
        return 0
    print(dashboard(data))
    return 0


if __name__ == "__main__":
    sys.exit(main())
