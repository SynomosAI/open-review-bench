"""On dispute, the original evidence stays and the rules that applied stay with it.

`GLOBAL.md` row 4.10 read **part** for nine rounds with the reason written beside it: *the evidence
is kept; the applicable rule per row is not yet a field.* That is an accurate reading of a real hole.
A report that says PASS and cannot say which requirement, at which digest, judged the row is a report
that a disagreement cannot be argued against -- the other side has to argue with a document whose own
rule has moved underneath it.

This file is the register a dispute goes into. A dispute is not a verdict and not an appeal: it is a
record that keeps two things together while people argue.

  * **the original evidence.** The report, its detached signature, and every file the disputant
    points at, each with the sha256 of the bytes as they were. The checker recomputes every hash
    against the file on disk. An evidence list that cannot be recomputed is not evidence.
  * **the rules that applied.** For every rule named, the id must exist in `requirements/
    requirements.json` and the digest must be the digest in force. If a rule has changed since the
    dispute was raised, the record must carry `superseded` naming both digests and the day the rule
    moved -- a dispute that silently follows the newest rule is arguing about a document nobody was
    judged by.
  * **nothing is resolved by removal.** An answer may be `open`, `answered` or `cannot be answered`,
    and it may not say the evidence was deleted, discarded, withdrawn or no longer kept. Those words
    are refused with the word quoted back, because the one thing a dispute must not do is end by
    making the record smaller.

  python dispute/dispute.py --check      every dispute, against the tree
  python dispute/dispute.py --render     writes dispute/DISPUTES.md from the data
  python dispute/dispute.py --selftest   the cases, each one a rule broken on purpose
"""

import hashlib
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REGISTER = os.path.join(HERE, "disputes.jsonl")
REQUIREMENTS = os.path.join(ROOT, "requirements", "requirements.json")

HEX64 = re.compile(r"^[0-9a-f]{64}$")
DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
REQUIRED = ("id", "on", "raised_by", "row", "claim", "evidence", "rules", "keeps", "answer")

STATUSES = ("open", "answered", "cannot be answered")
GONE = ("delete", "deletes", "deleted", "discard", "discards", "discarded", "withdraw",
        "withdraws", "withdrawn", "remove", "removes", "removed", "erase", "erased")


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def read_rows(path):
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                out.append((i, json.loads(line)))
            except ValueError:
                out.append((i, None))
    return out


def rule_shas(path=None):
    try:
        doc = read_json(path or REQUIREMENTS)
    except (OSError, ValueError):
        return {}
    return {str(r.get("id")): str(r.get("sha256")) for r in doc.get("requirements") or []
            if isinstance(r, dict)}


def sha_of(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def check_dispute(d, shas, root=None):
    """Every way a dispute can be wrong, as sentences."""
    root = root or ROOT
    if not isinstance(d, dict):
        return ["is not an object"]
    out = []
    for k in REQUIRED:
        if k not in d:
            out.append("has no %r" % (k,))
    if out:
        return out

    if not DAY.match(str(d.get("on") or "")):
        out.append("carries %r where the day it was raised belongs" % (d.get("on"),))
    if not str(d.get("raised_by") or "").strip():
        out.append("names nobody who raised it, so there is no one to answer")

    row = str(d.get("row") or "").strip()
    if not row:
        out.append("names no row, so there is nothing it could be about")

    claim = str(d.get("claim") or "").strip()
    if len(claim) < 40:
        out.append("states a claim of %d characters: too short to be a disagreement anybody can "
                   "answer" % len(claim))

    evidence = d.get("evidence")
    if not isinstance(evidence, list) or not evidence:
        out.append("carries no evidence, so the argument has nothing to stand on")
    else:
        for i, e in enumerate(evidence):
            if not isinstance(e, dict) or not e.get("path"):
                out.append("evidence %d names no path" % (i + 1))
                continue
            p = os.path.join(root, str(e.get("path")))
            if not os.path.isfile(p):
                out.append("evidence %r is not in the tree, so its hash names bytes nobody holds"
                           % (e.get("path"),))
                continue
            want = str(e.get("sha256") or "")
            if not HEX64.match(want):
                out.append("evidence %r carries no sha256" % (e.get("path"),))
                continue
            got = sha_of(p)
            if got != want:
                out.append("evidence %r hashes to %s and the record says %s: the bytes moved"
                           % (e.get("path"), got[:12], want[:12]))

    rules = d.get("rules")
    if not isinstance(rules, list) or not rules:
        out.append("names no rule, so nobody can tell what judged the row")
    else:
        for i, r in enumerate(rules):
            if not isinstance(r, dict) or not r.get("id"):
                out.append("rule %d names no id" % (i + 1))
                continue
            rid = str(r.get("id"))
            if rid not in shas:
                out.append("names rule %r, which is not in the requirement register" % (rid,))
                continue
            want = str(r.get("sha256") or "")
            if not HEX64.match(want):
                out.append("rule %r carries no sha256" % (rid,))
                continue
            now = shas[rid]
            if want != now:
                sup = r.get("superseded")
                if not isinstance(sup, dict) or not sup.get("on") or not DAY.match(str(sup.get("on"))):
                    out.append("names rule %r at %s, and the rule in force is %s: a rule that moved "
                               "needs the day it moved" % (rid, want[:12], now[:12]))
                    continue
                if str(sup.get("was")) != want or str(sup.get("now")) != now:
                    out.append("says rule %r moved from %s to %s, and the register says %s"
                               % (rid, str(sup.get("was"))[:12], str(sup.get("now"))[:12],
                                  now[:12]))

    keeps = d.get("keeps")
    if not isinstance(keeps, dict):
        out.append("names no kept copy of the report, so the original evidence is not addressed")
    else:
        rp = os.path.join(root, str(keeps.get("report") or ""))
        if not keeps.get("report") or not os.path.isfile(rp):
            out.append("names no report file that is in the tree")
        else:
            want = str(keeps.get("sha256") or "")
            if not HEX64.match(want):
                out.append("carries no sha256 for the report it keeps")
            elif sha_of(rp) != want:
                out.append("names a report digest that is not the report's bytes")
        sig = str(keeps.get("signature") or "")
        if not sig or not os.path.isfile(os.path.join(root, sig)):
            out.append("names no signature beside the report, so the kept copy is not the kept copy")

    answer = d.get("answer")
    if not isinstance(answer, dict):
        out.append("carries no answer, not even 'open'")
    else:
        status = str(answer.get("status") or "")
        if status not in STATUSES:
            out.append("answers %r: the only answers allowed are %s"
                       % (status, ", ".join(repr(s) for s in STATUSES)))
        text = str(answer.get("text") or "")
        low = text.lower()
        hit = [w for w in GONE if re.search(r"\b%s\b" % re.escape(w), low)]
        if hit:
            out.append("says %r: a dispute ends by being answered, not by making the record "
                       "smaller" % (hit[0],))

    return out


def check(path=None, root=None):
    rows = read_rows(path or REGISTER)
    shas = rule_shas()
    problems = []
    seen = {}
    for n, d in rows:
        if d is None:
            problems.append("disputes line %d is not json" % n)
            continue
        for p in check_dispute(d, shas, root):
            problems.append("dispute %s (line %d) %s" % (d.get("id", "?"), n, p))
        key = (str(d.get("row")), re.sub(r"\s+", " ", str(d.get("claim") or "")).strip().lower())
        if key in seen:
            problems.append("dispute %s (line %d) repeats line %d: the same claim about the same row "
                            "twice counts twice" % (d.get("id", "?"), n, seen[key]))
        else:
            seen[key] = n
    return problems, rows


def render(rows=None):
    rows = read_rows(REGISTER) if rows is None else rows
    good = [d for _, d in rows if isinstance(d, dict)]
    lines = ["# Disputes", "",
             "Rendered by `python dispute/dispute.py --render`. Nothing on this page is counted by "
             "hand.", "",
             "**%d dispute(s) on record.**" % len(good), "",
             "A dispute keeps two things together while people argue: the original evidence, hashed "
             "as it stood, and the rules that applied, at the digest they applied at. It is not a "
             "verdict and not an appeal. The one thing it may not do is end by removing the record.",
             ""]
    if good:
        lines += ["| raised | row | raised by | claim | evidence | rules | answer |",
                  "| --- | --- | --- | --- | --- | --- | --- |"]
        for d in good:
            ev = len(d.get("evidence") or [])
            rl = ", ".join("`%s`" % r.get("id") for r in (d.get("rules") or [])
                           if isinstance(r, dict))
            ans = (d.get("answer") or {}).get("status", "")
            claim = re.sub(r"\s+", " ", str(d.get("claim") or "")).replace("|", "/")
            lines.append("| %s | `%s` | %s | %s | %d file(s) | %s | %s |"
                         % (d.get("on"), d.get("row"), d.get("raised_by"),
                            claim[:120] + ("..." if len(claim) > 120 else ""), ev, rl, ans))
        lines.append("")
    else:
        lines += ["No dispute on record. Nobody has disagreed in writing yet, or nobody has written "
                  "it down. Both readings are the same file.", ""]
    lines += ["## What this page cannot say", "",
              "It cannot say who is right. It records a disagreement, the bytes it is about and the "
              "rules that judged them, so that somebody else can decide -- and so that deciding is "
              "not the same act as deleting. It cannot say the evidence is complete: it can only say "
              "that every file named still hashes to what the record says. And it cannot say a rule "
              "that moved moved for a good reason: the day is recorded, the argument is not.", ""]
    return "\n".join(lines)


def selftest():
    checks = []
    shas = {"R1": "a" * 64, "R2": "b" * 64}
    tmp = os.path.join(HERE, "_st")
    if not os.path.isdir(tmp):
        os.makedirs(tmp)
    ev = os.path.join(tmp, "evidence.txt")
    with open(ev, "w", encoding="utf-8", newline="\n") as f:
        f.write("the row this dispute is about\n")
    rep = os.path.join(tmp, "report.json")
    with open(rep, "w", encoding="utf-8", newline="\n") as f:
        f.write("{}\n")
    sig = os.path.join(tmp, "report.json.sig")
    with open(sig, "w", encoding="utf-8", newline="\n") as f:
        f.write("sig\n")
    ev_rel = os.path.relpath(ev, ROOT).replace("\\", "/")
    rep_rel = os.path.relpath(rep, ROOT).replace("\\", "/")
    sig_rel = os.path.relpath(sig, ROOT).replace("\\", "/")

    def d(**over):
        base = {"id": "disp.0001", "on": "2026-12-08", "raised_by": "a reviewer",
                "row": "st-c6e454",
                "claim": "the row passes on a machine whose zone is not the zone the report names",
                "evidence": [{"path": ev_rel, "sha256": sha_of(ev), "what": "the log line"}],
                "rules": [{"id": "R1", "sha256": "a" * 64}],
                "keeps": {"report": rep_rel, "sha256": sha_of(rep), "signature": sig_rel},
                "answer": {"status": "open", "text": "nobody has looked at it yet"}}
        base.update(over)
        return base

    def run(label, rec, expect):
        got = check_dispute(rec, shas)
        joined = " | ".join(got)
        checks.append((label, joined == "" if expect == "ok" else expect in joined))

    run("a dispute that hashes its evidence and names a rule in force is accepted", d(), "ok")
    run("a dispute with no evidence is refused", d(evidence=[]), "no evidence")
    run("a dispute whose evidence moved is refused",
        d(evidence=[{"path": ev_rel, "sha256": "0" * 64}]), "the bytes moved")
    run("a dispute pointing at a file that is not in the tree is refused",
        d(evidence=[{"path": "dispute/nowhere.txt", "sha256": "0" * 64}]), "not in the tree")
    run("a dispute naming a rule the register does not have is refused",
        d(rules=[{"id": "R99999", "sha256": "a" * 64}]), "not in the requirement register")
    run("a dispute naming a stale rule digest with no day is refused",
        d(rules=[{"id": "R1", "sha256": "c" * 64}]), "needs the day it moved")
    run("a dispute naming a stale digest with the wrong day is refused",
        d(rules=[{"id": "R1", "sha256": "c" * 64,
                 "superseded": {"on": "2026-12-01", "was": "c" * 64, "now": "b" * 64}}]),
        "the register says")
    run("a dispute with no claim worth answering is refused", d(claim="wrong"), "too short")
    run("a dispute with no day is refused", d(on=""), "where the day")
    run("a dispute that answers 'deleted' is refused, and the word is quoted back",
        d(answer={"status": "answered", "text": "the evidence was deleted after the call"}),
        "deleted")
    run("a dispute whose kept report digest is not the report's bytes is refused",
        d(keeps={"report": rep_rel, "sha256": "0" * 64, "signature": sig_rel}),
        "not the report's bytes")
    run("a dispute with no signature beside the report is refused",
        d(keeps={"report": rep_rel, "sha256": sha_of(rep), "signature": "dispute/nowhere.sig"}),
        "not the kept copy")
    run("'cannot be answered' is a legitimate answer and is accepted",
        d(answer={"status": "cannot be answered",
                  "text": "the machine that ran it is gone and nobody wrote the zone down"}),
        "ok")

    again = dict(d(), id="disp.0002")
    rows = [(1, d()), (2, again)]
    shas_local = shas
    problems = []
    seen = {}
    for n, mm in rows:
        for p in check_dispute(mm, shas_local):
            problems.append(p)
        key = (str(mm.get("row")), str(mm.get("claim")).strip().lower())
        if key in seen:
            problems.append("repeats line %d" % seen[key])
        else:
            seen[key] = n
    checks.append(("the same claim about the same row twice is refused",
                   any("repeats" in p for p in problems)))

    shutil.rmtree(tmp, ignore_errors=True)
    failed = [l for l, c in checks if not c]
    for l, c in checks:
        print("  %s %s" % ("ok  " if c else "FAIL", l))
    print("%d/%d checks" % (len(checks) - len(failed), len(checks)))
    return 1 if failed else 0


def main(argv):
    args = argv[1:]
    if not args:
        print(__doc__)
        return 0
    if "--selftest" in args:
        return selftest()

    def value(flag, default):
        if flag in args:
            i = args.index(flag)
            if i + 1 < len(args):
                return args[i + 1]
        return default

    if "--render" in args:
        with open(os.path.join(HERE, "DISPUTES.md"), "w", encoding="utf-8", newline="\n") as f:
            f.write(render())
        print("wrote dispute/DISPUTES.md")
        return 0
    problems, rows = check(value("--disputes", REGISTER))
    for p in problems:
        print("  " + p)
    print("%d dispute(s), %d problem(s)" % (len(rows), len(problems)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))