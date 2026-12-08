"""A retention period is a policy only if something would notice it ending.

The roadmap has carried `a stated retention period` as **not yet** since the first round, with the
reason written next to it: *retention is the repository's own history, which is not a policy*. A git
history keeps everything, which sounds like retention and is actually the absence of a decision: nobody
chose how long a report lives, so nothing can ever be wrong about it.

Round six wrote the other half of the pair -- what may be deleted, and where deletion stops. This file
writes the first half: how long each class of evidence is kept, on what basis, and what has to happen
when the clock runs out. Neither half works alone. A deletion boundary with no retention says "nothing
may vanish silently" while never asking whether anything should have gone; a retention period with no
deletion boundary says "this expires in three years" and then loses the record of it expiring.

Four things it refuses:

  * a class with no basis -- "keep for 1095 days" without a sentence saying why 1095 is not 30 is a
    number, not a policy;
  * a class that protects nothing -- a match string that hits no file in the tree is a promise about
    an empty set, and it will stay empty without anyone noticing;
  * the floor on a clock -- any class that covers a file in `deletion/floor.json` must keep it forever.
    A retention period that expires the report is a deletion with a schedule, and the floor already
    says the report does not go;
  * a file no class covers -- if the tree holds a file and no class says how long it lives, the answer
    is "nobody decided", and that is the state this file exists to end.

Renewal leaves a record. `retention/renewals.jsonl` extends one class, with who, why, and until. A
renewal that does not move the date forward, or that tries to put the floor on a clock, is refused.

  python retention/retention.py --check     the classes, the coverage and the renewals, over the tree
  python retention/retention.py --due       which classes have passed their stated date
  python retention/retention.py --render    writes retention/RETENTION.md from the data
  python retention/retention.py --selftest  the cases, each one a rule being broken on purpose
"""

import fnmatch
import json
import os
import re
import sys
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

ISO_DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
NOT_A_PERSON = ("agent", "model", "workflow", "bot", "automation", "assistant", "claude", "gpt",
                "script", "pipeline", "runner")
REQUIRED_CLASS = ("id", "match", "keep_days", "basis")
REQUIRED_RENEWAL = ("class", "until", "by", "why")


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


def _day(value):
    """A day is parsed before it is compared. L1 in lessons/ exists because one was not."""
    return date.fromisoformat(str(value))


def tree_files(root=None):
    root = root or ROOT
    skip = {".git", "_acc", "__pycache__", "_local", ".user_skills"}
    out = []
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in skip]
        for f in files:
            rel = os.path.relpath(os.path.join(base, f), root).replace("\\", "/")
            out.append(rel)
    return sorted(out)


def floor_files(root=None):
    p = os.path.join(root or ROOT, "deletion", "floor.json")
    if not os.path.exists(p):
        return []
    return list(read_json(p).get("files") or [])


def class_for(path, classes):
    """First match wins, in the order the policy lists them: the floor sits at the top because it is the
    most specific promise in the file."""
    for c in classes:
        if fnmatch.fnmatch(path, str(c.get("match") or "")):
            return c
    return None


def problems(policy=None, renewals=None, files=None, floor=None, today=None, tombs=None):
    out = []
    if policy is None:
        policy = read_json(os.path.join(HERE, "policy.json"))
    if renewals is None:
        renewals = read_rows(os.path.join(HERE, "renewals.jsonl"))
    if files is None:
        files = tree_files()
    if floor is None:
        floor = floor_files()
    if today is None:
        today = "2026-12-08"
    if tombs is None:
        tombs = set()
        tp = os.path.join(ROOT, "deletion", "tombstones.jsonl")
        if os.path.exists(tp):
            for _, t in read_rows(tp):
                if isinstance(t, dict) and t.get("path"):
                    tombs.add(t["path"])
    else:
        tombs = set(tombs)

    classes = policy.get("classes") or []
    if not classes:
        out.append("the policy names no class, so nothing in the tree has a stated retention")
        return out
    if not str(policy.get("from") or "").strip():
        out.append("the policy does not say when its clock starts")
    elif not ISO_DAY.match(str(policy.get("from"))):
        out.append("the policy starts its clock at %r, which is not a day" % policy.get("from"))

    ids = {}
    for c in classes:
        cid = str(c.get("id") or "")
        missing = [k for k in REQUIRED_CLASS if not str(c.get(k) if c.get(k) is not None else "").strip()]
        if missing:
            out.append("class %r does not say %s" % (cid or "?", ", ".join(missing)))
            continue
        if cid in ids:
            out.append("class %r is declared twice" % cid)
        ids[cid] = c
        keep = c.get("keep_days")
        if not isinstance(keep, int) or isinstance(keep, bool) or keep <= 0:
            if str(keep).lower() not in ("never", "null"):
                out.append("class %r keeps for %r, which is not a number of days and not 'never'"
                           % (cid, keep))
        if len(str(c.get("basis") or "").strip()) < 20:
            out.append("class %r states a period without saying why it is that period" % cid)

    # every class has to hit something, or it is a promise about an empty set. A class whose files are
    # all buried has hit something: what it covered left under a tombstone, which is the designed exit.
    for cid, c in ids.items():
        hit = [f for f in files if fnmatch.fnmatch(f, str(c.get("match") or ""))
               and class_for(f, classes) is c]
        buried = [t for t in tombs if fnmatch.fnmatch(t, str(c.get("match") or ""))
                  and class_for(t, classes) is c]
        if not hit and not buried:
            out.append("class %r matches no file in the tree, so it protects nothing" % cid)

    # the floor does not go, and a period that expires it is a deletion with a schedule
    for p in floor:
        c = class_for(p, classes)
        if c is None:
            out.append("%r is on the floor and is covered by no retention class" % p)
            continue
        keep = c.get("keep_days")
        if not (str(keep).lower() in ("never", "null")):
            out.append("class %r covers %r, which is on the floor, and puts it on a clock of %r days; "
                       "the floor does not go" % (c.get("id"), p, keep))

    # a file nobody decided about
    uncovered = [f for f in files if class_for(f, classes) is None]
    if uncovered:
        out.append("%d file(s) are covered by no class, so nobody decided how long they live: %s"
                   % (len(uncovered), ", ".join(uncovered[:4])))

    # renewals
    seen = {}
    for ln, r in renewals:
        if not isinstance(r, dict):
            out.append("renewals.jsonl line %d is not a record" % ln)
            continue
        missing = [k for k in REQUIRED_RENEWAL if not str(r.get(k) or "").strip()]
        if missing:
            out.append("a renewal at line %d does not say %s" % (ln, ", ".join(missing)))
            continue
        cid = str(r.get("class"))
        if cid not in ids:
            out.append("a renewal names class %r, which the policy does not declare" % cid)
            continue
        if not ISO_DAY.match(str(r.get("until"))):
            out.append("a renewal of %r runs until %r, which is not a day" % (cid, r.get("until")))
            continue
        if any(w in str(r.get("by")).lower() for w in NOT_A_PERSON):
            out.append("a renewal of %r was signed by %r, which is not a person" % (cid, r.get("by")))
        c = ids[cid]
        if str(c.get("keep_days")).lower() in ("never", "null"):
            out.append("class %r is never deleted by policy, so it cannot be renewed" % cid)
        elif str(policy.get("from")) and ISO_DAY.match(str(policy.get("from"))):
            natural = _day(policy["from"]) + timedelta(days=int(c["keep_days"]))
            if _day(r["until"]) <= natural:
                out.append("a renewal of %r runs until %s, which is not later than the %s the policy "
                           "already gives it" % (cid, r.get("until"), natural.isoformat()))
        seen[cid] = r

    # due: a class past its date, with nothing renewed and nothing buried
    if str(policy.get("from") or "") and ISO_DAY.match(str(policy.get("from"))):
        for cid, c in ids.items():
            keep = c.get("keep_days")
            if not isinstance(keep, int) or isinstance(keep, bool):
                continue
            due_on = _day(policy["from"]) + timedelta(days=keep)
            if _day(today) < due_on:
                continue
            if cid in seen:
                continue
            hit = [f for f in files if fnmatch.fnmatch(f, str(c.get("match") or ""))
                   and class_for(f, classes) is c and f not in tombs]
            if hit:
                out.append("class %r came due on %s and %d file(s) under it are neither renewed nor "
                           "buried, starting with %s"
                           % (cid, due_on.isoformat(), len(hit), hit[0]))
    return out


def due_list(policy=None, today=None):
    policy = policy or read_json(os.path.join(HERE, "policy.json"))
    today = today or date.today().isoformat()
    rows = []
    if not policy.get("from") or not ISO_DAY.match(str(policy["from"])):
        return rows
    for c in policy.get("classes") or []:
        keep = c.get("keep_days")
        if not isinstance(keep, int) or isinstance(keep, bool):
            rows.append((c.get("id"), "never", None))
            continue
        rows.append((c.get("id"), ( _day(policy["from"]) + timedelta(days=keep)).isoformat(), keep))
    return rows


def render(policy=None, renewals=None):
    policy = policy or read_json(os.path.join(HERE, "policy.json"))
    renewals = read_rows(os.path.join(HERE, "renewals.jsonl")) if renewals is None else renewals
    classes = policy.get("classes") or []
    rs = [r for _, r in renewals if isinstance(r, dict)]
    lines = ["# Retention", "",
             "Rendered by `python retention/retention.py --render`. Nothing on this page is counted by "
             "hand.", "",
             "**%d class(es), %d renewal(s), clock started %s.**"
             % (len(classes), len(rs), policy.get("from")), "",
             "The other half of [docs/deletion.md](../docs/deletion.md): that page says how something "
             "may leave, this one says how long it stays. A deletion boundary with no retention never "
             "asks whether anything should have gone; a retention period with no deletion boundary "
             "loses the record of it going.", "",
             "| class | covers | kept for | why that period |", "| --- | --- | --- | --- |"]
    for c in classes:
        keep = c.get("keep_days")
        shown = "never deleted" if str(keep).lower() in ("never", "null") else "%s days" % keep
        lines.append("| `%s` | `%s` | %s | %s |"
                     % (c.get("id"), c.get("match"), shown, c.get("basis")))
    lines += ["", "First match wins, top to bottom: the floor sits first because it is the most "
              "specific promise in the file.", "", "## Renewals", ""]
    if not rs:
        lines += ["None. No class has been extended, because none has come due.", ""]
    else:
        lines += ["| class | until | by | why |", "| --- | --- | --- | --- |"]
        for r in rs:
            lines.append("| `%s` | %s | %s | %s |"
                         % (r.get("class"), r.get("until"), r.get("by"), r.get("why")))
        lines.append("")
    lines += ["---", "",
              "A period nobody checks is a sentence. The checker reads every class against the tree: a "
              "class that covers nothing, a file that no class covers, and a floor file put on a clock "
              "are all refusals, and a class that comes due is a refusal until it is renewed in writing "
              "or its files are buried with a tombstone.", ""]
    return "\n".join(lines)


# ---------------------------------------------------------------------------------------------
# The cases. Each one breaks exactly one rule, on fixtures, and the rule has to name itself.

FILES = ["reports/ORB-REPORT-0001.json", "reports/ORB-REPORT-0001.json.sig",
         "docs/a.md", "ledger/evidence.jsonl"]
FLOOR = ["reports/ORB-REPORT-0001.json", "reports/ORB-REPORT-0001.json.sig"]


def _policy(**over):
    base = {"note": "A fixture policy.", "from": "2026-12-08", "classes": [
        {"id": "floor", "match": "reports/*", "keep_days": "never",
         "basis": "a signed report is the artefact the bench exists to produce; it does not expire"},
        {"id": "ledger", "match": "ledger/*", "keep_days": 1095,
         "basis": "three years covers a supervisory cycle and then some, which is what a ledger is for"},
        {"id": "docs", "match": "docs/*", "keep_days": 365,
         "basis": "documents describe the current design and are rewritten rather than kept"},
    ]}
    base.update(over)
    return base


def selftest():
    checks = {}

    def run(name, policy=None, renewals=(), files=None, floor=None, today="2026-12-08", want=True,
            needle=None, tombs=()):
        got = problems(policy=policy if policy is not None else _policy(),
                       renewals=list(renewals), files=FILES if files is None else files,
                       floor=FLOOR if floor is None else floor, today=today, tombs=set(tombs))
        ok = (not got) if want else bool(got)
        if ok and needle:
            ok = any(needle in g for g in got)
        checks[name] = ok
        return ok

    run("a policy that covers the tree and never expires the floor passes")
    run("a policy with no class is refused", policy={"from": "2026-12-08", "classes": []},
        want=False, needle="names no class")
    run("a policy that does not say when its clock starts is refused",
        policy=_policy(**{"from": ""}), want=False, needle="does not say when its clock starts")
    run("a class with no basis is refused",
        policy=_policy(classes=_policy()["classes"] + [
            {"id": "x", "match": "x/*", "keep_days": 30, "basis": ""}]),
        want=False, needle="does not say basis")
    run("a class whose basis is a number dressed as a sentence is refused",
        policy=_policy(classes=[
            {"id": "floor", "match": "reports/*", "keep_days": "never",
             "basis": "a signed report is the artefact the bench exists to produce"},
            {"id": "ledger", "match": "ledger/*", "keep_days": 1095, "basis": "1095 days"},
            {"id": "docs", "match": "docs/*", "keep_days": 365,
             "basis": "documents describe the current design and are rewritten rather than kept"}]),
        want=False, needle="without saying why it is that period")
    run("a class that keeps for nothing is refused",
        policy=_policy(classes=[
            {"id": "floor", "match": "reports/*", "keep_days": "never",
             "basis": "a signed report is the artefact the bench exists to produce"},
            {"id": "ledger", "match": "ledger/*", "keep_days": 0,
             "basis": "three years covers a supervisory cycle and then some, which is what a ledger is"},
            {"id": "docs", "match": "docs/*", "keep_days": 365,
             "basis": "documents describe the current design and are rewritten rather than kept"}]),
        want=False, needle="which is not a number of days")
    run("a class that matches no file is refused",
        policy=_policy(classes=_policy()["classes"] + [
            {"id": "ghost", "match": "ghost/*", "keep_days": 30,
             "basis": "a class for files that do not exist yet, which is how a promise goes stale"}]),
        want=False, needle="protects nothing")
    run("a file no class covers is refused", files=FILES + ["stray.md"], want=False,
        needle="covered by no class")
    run("the floor on a clock is refused",
        policy=_policy(classes=[
            {"id": "floor", "match": "reports/*", "keep_days": 3650,
             "basis": "ten years matches how long a supervisory file is kept by the regulator"},
            {"id": "ledger", "match": "ledger/*", "keep_days": 1095,
             "basis": "three years covers a supervisory cycle and then some, which is what a ledger is"},
            {"id": "docs", "match": "docs/*", "keep_days": 365,
             "basis": "documents describe the current design and are rewritten rather than kept"}]),
        want=False, needle="the floor does not go")
    run("a duplicate class id is refused",
        policy=_policy(classes=_policy()["classes"] + [
            {"id": "docs", "match": "dist/*", "keep_days": 30,
             "basis": "duplicate ids make the order of the policy meaningless to a reader"}]),
        want=False, needle="declared twice")
    ren = {"class": "ledger", "until": "2032-12-08", "by": "Zhao Xinghua", "why": "a dispute is open"}
    run("a renewal that moves the date forward passes", renewals=[(1, ren)])
    run("a renewal that does not move the date forward is refused",
        renewals=[(1, dict(ren, until="2029-01-01"))], want=False, needle="not later than")
    run("a renewal signed by a workflow is refused",
        renewals=[(1, dict(ren, by="workflow/cleanup"))], want=False, needle="not a person")
    run("a renewal of a class the policy does not declare is refused",
        renewals=[(1, dict(ren, **{"class": "ghost"}))], want=False, needle="does not declare")
    run("a renewal with no reason is refused",
        renewals=[(1, dict(ren, why=""))], want=False, needle="does not say why")
    run("a class that came due with files still in the tree is refused",
        today="2031-12-08", want=False, needle="came due")
    run("a class that came due but was renewed is accepted",
        policy=_policy(classes=[_policy()["classes"][0], _policy()["classes"][1]]),
        files=["reports/ORB-REPORT-0001.json", "reports/ORB-REPORT-0001.json.sig",
               "ledger/evidence.jsonl"],
        today="2031-12-08", renewals=[(1, ren)])
    run("a class that came due but whose files are buried is accepted",
        policy=_policy(classes=[_policy()["classes"][0], _policy()["classes"][1]]),
        files=["reports/ORB-REPORT-0001.json", "reports/ORB-REPORT-0001.json.sig"],
        today="2031-12-08", tombs=("ledger/evidence.jsonl",))
    return checks


def main(argv):
    paths = {"policy": os.path.join(HERE, "policy.json"),
             "renewals": os.path.join(HERE, "renewals.jsonl")}
    rest = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a.startswith("--") and a[2:] in paths and i + 1 < len(argv):
            paths[a[2:]] = argv[i + 1]
            i += 2
            continue
        rest.append(a)
        i += 1
    cmd = rest[1] if len(rest) > 1 else "--check"
    if cmd == "--selftest":
        checks = selftest()
        bad = [k for k, v in checks.items() if not v]
        print(json.dumps({"checks": checks}, ensure_ascii=False, indent=2))
        if bad:
            print("failed: " + "; ".join(bad), file=sys.stderr)
            return 1
        print("%d cases; all passed" % len(checks))
        return 0
    if cmd == "--render":
        text = render(policy=read_json(paths["policy"]), renewals=read_rows(paths["renewals"]))
        p = os.path.join(HERE, "RETENTION.md")
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        policy = read_json(paths["policy"])
        rs = read_rows(paths["renewals"])
        print("rendered %s: %d class(es), %d renewal(s)"
              % (os.path.join("retention", "RETENTION.md"), len(policy.get("classes") or []),
                 len([r for _, r in rs if isinstance(r, dict)])))
        return 0
    if cmd == "--due":
        rows = due_list(policy=read_json(paths["policy"]))
        for cid, when, keep in rows:
            print("%-14s %s" % (cid, when))
        print("%d class(es)" % len(rows))
        return 0
    if cmd == "--check":
        got = problems(policy=read_json(paths["policy"]), renewals=read_rows(paths["renewals"]))
        for g in got:
            print(g)
        if got:
            print("%d problem(s)" % len(got), file=sys.stderr)
            return 1
        policy = read_json(paths["policy"])
        rs = read_rows(paths["renewals"])
        print("%d class(es), %d renewal(s); every file in the tree is covered; 0 problem(s)"
              % (len(policy.get("classes") or []),
                 len([r for _, r in rs if isinstance(r, dict)])))
        return 0
    print("usage: retention.py --check | --due | --render | --selftest", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))