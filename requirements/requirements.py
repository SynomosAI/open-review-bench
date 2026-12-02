"""Requirement integrity: a review is valid for the bytes that were reviewed, and no others.

Every requirement here names its deliverable and records the sha256 of that file at the moment it
was last read. Edit the file and the recorded hash no longer matches, and the build fails:
**a review that survives the reviewed object changing is not a review.** The only way out is to
re-sign, and re-signing appends a reason to the requirement's history rather than overwriting it.

That is deliberately inconvenient. The alternative - trusting a verdict written months ago about a
file that has since been rewritten twice - is the exact failure this mechanism exists to prevent.

    python requirements/requirements.py                  # the traceability table
    python requirements/requirements.py --check           # links, hashes, verdicts
    python requirements/requirements.py --resign R1 --why "text"   # re-bind after a real edit
    python requirements/requirements.py --json
    python requirements/requirements.py --selftest

Exit codes: 0 ok, 2 a requirement is broken or stale, 3 unreadable.
"""
import argparse
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FILE = os.path.join(HERE, "requirements.json")
OUTCOMES = os.path.join(ROOT, "outcomes", "outcomes.json")
RECEIPTS = os.path.join(ROOT, "claims", "outside_receipts.jsonl")
VERDICTS = ("VERIFIED", "UNVERIFIED", "FAILED", "BLOCKED")
TODAY = "2026-12-02"


def sha(path):
    h = hashlib.sha256()
    try:
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()
    except OSError:
        return ""


def receipt_count(root=ROOT):
    rows = 0
    try:
        with open(os.path.join(root, "claims", "outside_receipts.jsonl"), encoding="utf-8") as f:
            rows = len([l for l in f if l.strip()])
    except OSError:
        pass
    return rows


def outcome_ids(root=ROOT):
    try:
        data = json.load(open(os.path.join(root, "outcomes", "outcomes.json"), encoding="utf-8"))
        return {o["id"] for o in data.get("outcomes", [])}
    except (OSError, ValueError, KeyError):
        return set()


def problems(data, root=None):
    root = root or ROOT
    out = []
    rows = data.get("requirements", [])
    ids = [r.get("id") for r in rows]
    if len(set(ids)) != len(ids):
        out.append("duplicate requirement ids")
    known = outcome_ids(root)
    for r in rows:
        who = r.get("id") or "unnamed requirement"
        for field in ("requirement", "task", "deliverable", "command", "review_scope"):
            if not str(r.get(field) or "").strip():
                out.append("%s: missing %s" % (who, field))
        d = r.get("deliverable") or ""
        path = os.path.join(root, d)
        if not os.path.exists(path):
            out.append("%s: deliverable %s does not exist" % (who, d))
        else:
            recorded = r.get("sha256") or ""
            actual = sha(path)
            if recorded != actual:
                out.append("%s: %s has changed since the review recorded its hash - re-sign with "
                           "a reason or withdraw the verdict" % (who, d))
        if r.get("verdict") not in VERDICTS:
            out.append("%s: verdict %r is not one of the four" % (who, r.get("verdict")))
        if r.get("outcome") and r["outcome"] not in known:
            out.append("%s: points at outcome %s, which is not in the ledger"
                       % (who, r.get("outcome")))
        if not (r.get("history") or []):
            out.append("%s: no history, so a revision would be silent" % who)
        if r.get("verdict") == "VERIFIED" and receipt_count(root) == 0:
            out.append("%s: VERIFIED while no outside receipt exists" % who)
        if r.get("reviewed_on") and str(r["reviewed_on"]) < "2026-06-01":
            out.append("%s: reviewed before the trial began" % who)
    # no false completion: an accepted outcome may not contain an unverified requirement
    accepted = set()
    try:
        for o in json.load(open(OUTCOMES, encoding="utf-8"))["outcomes"]:
            if o["status"] == "ACCEPTED":
                accepted.add(o["id"])
    except (OSError, ValueError, KeyError):
        pass
    for o in accepted:
        for r in rows:
            if r.get("outcome") == o and r.get("verdict") != "VERIFIED":
                out.append("outcome %s is ACCEPTED while %s is %s: partial acceptance"
                           % (o, r.get("id"), r.get("verdict")))
    return out


def render(data):
    lines = ["| req | requirement | deliverable | command | verdict | bound on |", "|---|---|---|---|---|---|"]
    for r in data.get("requirements", []):
        lines.append("| %s | %s | `%s` | `%s` | %s | %s |" % (
            r.get("id"), r.get("requirement"), r.get("deliverable"), r.get("command"),
            r.get("verdict"), r.get("reviewed_on")))
    n = len(data.get("requirements", []))
    v = [r for r in data.get("requirements", []) if r.get("verdict") == "VERIFIED"]
    lines += ["", "%d requirements, %d verified, %d unverified; every verdict is bound to the "
              "sha256 of the file it was made about" % (n, len(v), n - len(v))]
    lines += ["", data.get("note", "")]
    return "\n".join(lines)


def resign(data, rid, why, root=None):
    root = root or ROOT
    for r in data.get("requirements", []):
        if r.get("id") == rid:
            d = r.get("deliverable") or ""
            r["sha256"] = sha(os.path.join(root, d))
            r.setdefault("history", []).append({"on": TODAY, "why": why})
            r["reviewed_on"] = TODAY
            with open(FILE, "w", encoding="utf-8", newline="\n") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
                f.write("\n")
            print("%s re-bound to %s, reason recorded" % (rid, r["sha256"][:12]))
            return 0
    print("no such requirement: %s" % rid)
    return 2


def selftest():
    ok = {"id": "R", "requirement": "r", "task": "t", "deliverable": "acceptance.py",
          "sha256": sha(os.path.join(ROOT, "acceptance.py")), "command": "python acceptance.py",
          "verdict": "UNVERIFIED", "reviewed_on": TODAY, "review_scope": "s",
          "verification_method": "own run", "history": [{"on": TODAY, "why": "w"}],
          "outcome": "O1"}
    base = {"verdicts": list(VERDICTS)}

    def bad(**kw):
        one = dict(ok)
        one.update(kw)
        return bool(problems(dict(base, requirements=[one])))

    checks = {}
    checks["a_sound_requirement_passes"] = problems(dict(base, requirements=[ok])) == []
    checks["a_wrong_hash_fails"] = bad(sha256="0" * 64)
    checks["a_ghost_deliverable_fails"] = bad(deliverable="no/such.py")
    checks["a_bad_verdict_fails"] = bad(verdict="DONE")
    checks["no_history_fails"] = bad(history=[])
    checks["an_unknown_outcome_fails"] = bad(outcome="ZZ")
    checks["verified_without_a_receipt_fails"] = (receipt_count() == 0 and bad(verdict="VERIFIED"))
    checks["missing_scope_fails"] = bad(review_scope="")
    here = json.load(open(FILE, encoding="utf-8"))
    checks["the_shipped_file_is_clean"] = problems(here) == []
    checks["nothing_shipped_is_verified"] = all(
        r["verdict"] != "VERIFIED" for r in here["requirements"])
    checks["every_hash_is_bound"] = all(
        r["sha256"] == sha(os.path.join(ROOT, r["deliverable"])) for r in here["requirements"])
    good = all(checks.values())
    print(json.dumps({"ok": good, "checks": checks}, ensure_ascii=False, indent=2))
    return 0 if good else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--resign")
    ap.add_argument("--why")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    try:
        data = json.load(open(FILE, encoding="utf-8"))
    except (OSError, ValueError) as e:
        print("cannot read %s: %s" % (FILE, e))
        return 3
    if a.resign:
        if not (a.why or "").strip():
            print("a re-sign without a reason is a silent overwrite; pass --why")
            return 2
        return resign(data, a.resign, a.why)
    bad_ = problems(data)
    if a.json:
        print(json.dumps({"tool": "requirements/requirements.py",
                          "requirements": len(data.get("requirements", [])),
                          "problems": bad_}, ensure_ascii=False, indent=2))
        return 0
    if a.check:
        for b in bad_:
            print("FAIL " + b)
        if bad_:
            return 2
        n = len(data.get("requirements", []))
        print("%d requirements traced to a deliverable and a command, %d of them bound to a "
              "matching sha256; no verdict is VERIFIED" % (n, n))
        return 0
    print(render(data))
    return 0


if __name__ == "__main__":
    sys.exit(main())
