"""Intent continuity: did the work stay the work that was asked for?

A drift tool is easy to write and easy to make useless, because the interesting cases are the
ones where we grade ourselves. So the rule here is structural rather than generous:

  * PASS needs an evidence file that exists, a command a stranger can run, and an approval
    written next to **every** change;
  * a change in category D (unauthorised) or E (conflicts with the original) can never be PASS;
  * a change with no approval recorded forces INCOMPLETE, however good the work was;
  * a constraint whose `enforced_by` is empty is a constraint loss, not a constraint.

The five change kinds match the note this was built from; each row in `kinds` says which
mechanism *would* show that change, so the vocabulary cannot silently shrink.

    python drift/drift.py            # the table
    python drift/drift.py --check    # verdicts are supported by evidence
    python drift/drift.py --json
    python drift/drift.py --selftest

Exit codes: 0 ok, 2 a verdict is unsupported, 3 unreadable.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FILE = os.path.join(HERE, "tasks.json")
VERDICTS = ("PASS", "FAIL", "INCOMPLETE", "NOT VERIFIED")
CATS = ("A", "B", "C", "D", "E")


def problems(data, root=None):
    root = root or ROOT
    out = []
    kinds = [k.get("name") for k in data.get("kinds", [])]
    want = ["intent_drift", "constraint_loss", "context_decay", "delegation_drift",
            "unauthorized_expansion"]
    if kinds != want:
        out.append("the five change kinds are not the five the vocabulary declares")
    for t in data.get("tasks", []):
        who = t.get("id") or "unnamed task"
        v = t.get("verdict")
        if v not in VERDICTS:
            out.append("%s: verdict %r is not one of the four" % (who, v))
            continue
        ev = t.get("evidence") or {}
        path, command = ev.get("path"), (ev.get("command") or "").strip()
        if not path:
            out.append("%s: no evidence path" % who)
        elif not os.path.exists(os.path.join(root, path)):
            out.append("%s: cites %s, which does not exist" % (who, path))
        if not command:
            out.append("%s: no command" % who)
        changes = t.get("changes") or []
        for c in changes:
            if c.get("category") not in CATS:
                out.append("%s: change without a category A-E" % who)
        unapproved = [c for c in changes if "not " in str(c.get("approved") or "").lower()[:8]
                      or not str(c.get("approved") or "").strip()]
        for c in t.get("constraints") or []:
            if not str(c.get("enforced_by") or "").strip():
                out.append("%s: constraint %r is not enforced by anything"
                           % (who, (c.get("text") or "")[:40]))
        if v == "PASS":
            if not path or not command or not os.path.exists(os.path.join(root, path or "")):
                out.append("%s: PASS without runnable evidence" % who)
            if unapproved:
                out.append("%s: PASS while a change has no approval" % who)
            if any(c.get("category") in ("D", "E") for c in changes):
                out.append("%s: PASS while a change is unauthorised or conflicting" % who)
        if v == "INCOMPLETE" and not changes:
            out.append("%s: INCOMPLETE but no change is recorded to explain it" % who)
    return out


def render(data):
    lines = ["| task | asked | executed | drift | constraint loss | expansion | verdict |",
             "|---|---|---|---|---|---|---|"]
    for t in data.get("tasks", []):
        lines.append("| %s | %s | %s | %s | %s | %s | **%s** |" % (
            t.get("id"), t.get("original_intent"), t.get("current_intent"),
            "yes" if t.get("drift_detected") else "no",
            "yes" if t.get("constraint_loss") else "no",
            "yes" if t.get("unauthorized_expansion") else "no", t.get("verdict")))
    n = len(data.get("tasks", []))
    passed = [t["id"] for t in data.get("tasks", []) if t.get("verdict") == "PASS"]
    lines += ["", "%d tasks recorded, %d PASS (%s); nothing here is checked by a stranger"
              % (n, len(passed), ", ".join(passed) or "none")]
    lines += ["", data.get("note", "")]
    return "\n".join(lines)


def selftest():
    ok = {"id": "t", "original_intent": "o", "current_intent": "c", "verdict": "PASS",
          "evidence": {"path": "acceptance.py", "command": "python acceptance.py"},
          "changes": [{"category": "B", "what": "w", "approved": "user said yes"}],
          "constraints": [{"text": "x", "enforced_by": "python acceptance.py"}]}
    base = {"kinds": [{"name": n} for n in ("intent_drift", "constraint_loss", "context_decay",
                                            "delegation_drift", "unauthorized_expansion")]}
    def bad(**kw):
        one = dict(ok)
        one.update(kw)
        return bool(problems(dict(base, tasks=[one])))

    checks = {}
    checks["a_sound_task_passes"] = problems(dict(base, tasks=[ok])) == []
    checks["pass_without_evidence_fails"] = bad(evidence={"path": "no/such.py", "command": "x"})
    checks["pass_with_an_unapproved_change_fails"] = bad(
        changes=[{"category": "C", "what": "w", "approved": "not answered yet"}])
    checks["pass_with_category_d_fails"] = bad(
        changes=[{"category": "D", "what": "w", "approved": "yes"}])
    checks["incomplete_with_no_change_fails"] = bad(verdict="INCOMPLETE", changes=[])
    checks["an_unenforced_constraint_fails"] = bad(constraints=[{"text": "x", "enforced_by": ""}])
    checks["a_bad_verdict_word_fails"] = bad(verdict="OK")
    checks["a_shrunk_vocabulary_fails"] = bool(
        problems(dict(base, kinds=[{"name": "intent_drift"}], tasks=[])))
    here = json.load(open(FILE, encoding="utf-8"))
    checks["the_shipped_file_is_clean"] = problems(here) == []
    checks["not_every_task_is_pass"] = len([t for t in here["tasks"] if t["verdict"] != "PASS"]) >= 1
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
        rows = data.get("tasks", [])
        print(json.dumps({"tool": "drift/drift.py", "tasks": len(rows),
                          "pass": [t["id"] for t in rows if t.get("verdict") == "PASS"],
                          "problems": problems(data)}, ensure_ascii=False, indent=2))
        return 0
    bad = problems(data)
    if a.check:
        for b in bad:
            print("FAIL " + b)
        if bad:
            return 2
        print("%d tasks, every verdict supported: PASS only where evidence exists and every change "
              "names its approval" % len(data.get("tasks", [])))
        return 0
    print(render(data))
    return 0


if __name__ == "__main__":
    sys.exit(main())
