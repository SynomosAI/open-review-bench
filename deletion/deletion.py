"""Where deletion stops: a deletion is a record, not an absence.

The roadmap has carried one row marked **not yet** since the first round, and it is the sharpest of
them: *deletion, and where deletion stops* -- "a signed report that can be deleted proves nothing, and
the boundary has not been written". Every bench in this neighbourhood can produce a signed report.
None of them can tell you what happens to it afterwards, because none of them has written down what
may be removed and what may not.

This file writes the boundary, and then checks that the tree obeys it.

The boundary has two parts.

**The floor.** Four things may never be deleted, because they are what a report is: the report body,
its signature, the manifest that names the hashes it was computed over, and the claim ledger that the
report answers to. Removing any of them does not tidy the tree, it withdraws the evidence, and a
withdrawal dressed up as housekeeping is the quietest way to make a bad result disappear.

**The tombstone.** Everything else in the tree may go, but not silently. A file that is deleted leaves
a row in `deletion/tombstones.jsonl`: which path, the sha256 it had when it went, the date, the person,
the reason, and the decision that authorised it. A path that was published once (it is in
`publish/inventory.json`) or that the evidence ledger names, and is now gone, must have one of those
rows. No row, no deletion: what happened is that the file vanished, and vanishing is not an operation
this bench recognises.

Withdrawal has its own record. A report that is wrong is not deleted and is not quietly rewritten; it
is retracted, in `deletion/retractions.jsonl`, with the reason and what replaces it, and the original
stays where it is. A retraction that points at a report file which no longer exists is refused,
because that is a deletion wearing the word "retracted".

  python deletion/deletion.py --check      the floor, the tombstones and the retractions, over the tree
  python deletion/deletion.py --render     writes deletion/DELETION.md from the data
  python deletion/deletion.py --selftest   the cases, each one a rule being broken on purpose
"""

import hashlib
import json
import os
import re
import sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

HEX64 = re.compile(r"^[0-9a-f]{64}$")
ISO_DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# The same list the claim ledger and the report stages use, for the same reason: an instrument may not
# certify its own housekeeping either.
NOT_A_PERSON = ("agent", "model", "workflow", "bot", "automation", "assistant", "claude", "gpt",
                "script", "pipeline", "runner")

REQUIRED_TOMBSTONE = ("path", "sha256", "deleted_on", "by", "why", "auth")
REQUIRED_RETRACTION = ("report", "retracted_on", "by", "why", "replaces_with")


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
    """A day is parsed before it is compared. L1 in lessons/ exists because one did not, once."""
    return date.fromisoformat(str(value))


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def floor_files():
    doc = read_json(os.path.join(HERE, "floor.json"))
    return list(doc.get("files") or []), str(doc.get("why") or "")


def published_paths():
    """Every path that was frozen into a published inventory. These are the files the bench once told
    the world it stood behind, so their disappearance is the one that needs a record."""
    p = os.path.join(ROOT, "publish", "inventory.json")
    if not os.path.exists(p):
        return set()
    doc = read_json(p)
    out = set()
    # The inventory keeps a dict of path -> blob sha, and a count under "files". Only the dict is a
    # list of paths; reading the count as one is how this tool failed its first run.
    entries = doc.get("entries")
    if isinstance(entries, dict):
        out |= set(entries.keys())
    for e in doc.get("files") if isinstance(doc.get("files"), list) else []:
        if isinstance(e, dict) and e.get("path"):
            out.add(e["path"])
        elif isinstance(e, str):
            out.add(e)
    return out


def ledger_paths():
    p = os.path.join(ROOT, "ledger", "evidence.jsonl")
    out = set()
    for _, r in read_rows(p):
        if isinstance(r, dict) and r.get("path"):
            out.add(r["path"])
    return out


def problems(floor=None, tombstones=None, retractions=None, exists=None, hashes=None,
             published=None, ledgered=None, today=None):
    """Every way the boundary can be broken, in the order a reader would want to hear them."""
    out = []
    if floor is None or tombstones is None or retractions is None:
        f, _ = floor_files()
        floor = f if floor is None else floor
        tombstones = read_rows(os.path.join(HERE, "tombstones.jsonl")) \
            if tombstones is None else tombstones
        retractions = read_rows(os.path.join(HERE, "retractions.jsonl")) \
            if retractions is None else retractions
    if exists is None:
        exists = lambda p: os.path.exists(os.path.join(ROOT, p))  # noqa: E731
    if hashes is None:
        def hashes(p):
            full = os.path.join(ROOT, p)
            return sha256_of(full) if os.path.exists(full) else None
    if published is None:
        published = published_paths()
    if ledgered is None:
        ledgered = ledger_paths()
    if today is None:
        today = "2026-12-08"

    gone = set()          # paths with a tombstone
    seen = {}
    for ln, t in tombstones:
        if not isinstance(t, dict):
            out.append("tombstones.jsonl line %d is not a record" % ln)
            continue
        path = t.get("path")
        missing = [k for k in REQUIRED_TOMBSTONE if not str(t.get(k) or "").strip()]
        if missing:
            out.append("tombstone for %r does not say %s"
                       % (path or ("line %d" % ln), ", ".join(missing)))
            continue
        if not HEX64.match(str(t.get("sha256"))):
            out.append("tombstone for %r carries a sha256 that is not a sha256" % path)
        if not ISO_DAY.match(str(t.get("deleted_on"))):
            out.append("tombstone for %r is dated %r, which is not a day"
                       % (path, t.get("deleted_on")))
        elif _day(t["deleted_on"]) > _day(today):
            out.append("tombstone for %r is dated %s, which has not happened yet"
                       % (path, t.get("deleted_on")))
        who = str(t.get("by") or "")
        if any(w in who.lower() for w in NOT_A_PERSON):
            out.append("tombstone for %r was signed by %r, which is not a person" % (path, who))
        if path in seen:
            out.append("%r is buried twice (lines %d and %d); one deletion, one record"
                       % (path, seen[path], ln))
        seen[path] = ln
        gone.add(path)
        if path in floor:
            out.append("%r is on the floor and cannot be deleted at all; a report that can be "
                       "removed proves nothing" % path)
        # A tombstone for a file that is still there is not a deletion, it is a replacement, and a
        # replacement has to say what it was replaced with.
        if exists(path) and not str(t.get("replaced_by") or "").strip():
            out.append("%r still exists and is also buried; if it was replaced, the record must say "
                       "what replaced it" % path)

    for p in floor:
        if not exists(p):
            out.append("%r is on the floor and is not in the tree" % p)

    for p in sorted(published | ledgered):
        if p in gone or p in floor:
            continue
        if not exists(p):
            where = "was published and is gone" if p in published else "is named by the evidence ledger and is gone"
            out.append("%r %s, and no tombstone says who removed it or why" % (p, where))

    rseen = set()
    for ln, r in retractions:
        if not isinstance(r, dict):
            out.append("retractions.jsonl line %d is not a record" % ln)
            continue
        rep = r.get("report")
        missing = [k for k in REQUIRED_RETRACTION if not str(r.get(k) or "").strip()]
        if missing:
            out.append("retraction of %r does not say %s" % (rep or ("line %d" % ln), ", ".join(missing)))
            continue
        if rep in rseen:
            out.append("%r is retracted twice" % rep)
        rseen.add(rep)
        who = str(r.get("by") or "")
        if any(w in who.lower() for w in NOT_A_PERSON):
            out.append("retraction of %r was signed by %r, which is not a person" % (rep, who))
        if not ISO_DAY.match(str(r.get("retracted_on"))):
            out.append("retraction of %r is dated %r, which is not a day"
                       % (rep, r.get("retracted_on")))
        elif _day(r["retracted_on"]) > _day(today):
            out.append("retraction of %r is dated %s, which has not happened yet"
                       % (rep, r.get("retracted_on")))
        # A retraction is not a deletion. If the report file is gone, what happened is a deletion
        # with a nicer word on it.
        if not exists(rep):
            out.append("retraction of %r points at a file that is not in the tree; a withdrawal "
                       "leaves the original where it is" % rep)
    return out


def render(floor=None, why=None, tombstones=None, retractions=None):
    if floor is None:
        floor, why = floor_files()
    if tombstones is None:
        tombstones = read_rows(os.path.join(HERE, "tombstones.jsonl"))
    if retractions is None:
        retractions = read_rows(os.path.join(HERE, "retractions.jsonl"))
    ts = [t for _, t in tombstones if isinstance(t, dict)]
    rs = [r for _, r in retractions if isinstance(r, dict)]

    lines = ["# Deletion, and where it stops", "",
             "Rendered by `python deletion/deletion.py --render`. Nothing on this page is counted by "
             "hand.", "",
             "**%d file(s) on the floor, %d tombstone(s), %d retraction(s).**"
             % (len(floor), len(ts), len(rs)), "",
             "## The floor", "",
             why or "The report, its signature, and the two files that say what it was computed over.", "",
             "| path | may be deleted |", "| --- | --- |"]
    for p in floor:
        lines.append("| `%s` | no, never |" % p)
    lines += ["", "Everything not on this list may be deleted, once a tombstone says so.", "",
              "## Tombstones", ""]
    if not ts:
        lines += ["None. Nothing that was once published has been removed, or nothing has yet been "
                  "written down. Both readings are the same file, which is the point of the record.", ""]
    else:
        lines += ["| path | sha256 | deleted | by | why | authorised by |",
                  "| --- | --- | --- | --- | --- | --- |"]
        for t in ts:
            lines.append("| `%s` | `%s` | %s | %s | %s | %s |"
                         % (t.get("path"), str(t.get("sha256"))[:16], t.get("deleted_on"),
                            t.get("by"), t.get("why"), t.get("auth")))
        lines.append("")
    lines += ["## Retractions", ""]
    if not rs:
        lines += ["None. No report has been withdrawn.", ""]
    else:
        lines += ["| report | withdrawn | by | why | replaced by |",
                  "| --- | --- | --- | --- | --- |"]
        for r in rs:
            lines.append("| `%s` | %s | %s | %s | `%s` |"
                         % (r.get("report"), r.get("retracted_on"), r.get("by"), r.get("why"),
                            r.get("replaces_with")))
        lines.append("")
    lines += ["---", "",
              "The rule this page exists to state: a file that was published and is now gone, with no "
              "row here, did not get deleted. It vanished, and vanishing is not an operation this bench "
              "recognises.", ""]
    return "\n".join(lines)


# ---------------------------------------------------------------------------------------------
# The cases. Each one breaks exactly one rule, on fixtures, and the rule has to name itself.

FLOOR = ["reports/ORB-REPORT-0001.json", "reports/ORB-REPORT-0001.json.sig"]


def _t(**over):
    base = {"path": "docs/old.md", "sha256": "a" * 64, "deleted_on": "2026-12-07",
            "by": "Zhao Xinghua", "why": "superseded by docs/old.zh-CN.md", "auth": "ADR-0009"}
    base.update(over)
    return (1, base)


def _r(**over):
    base = {"report": "reports/ORB-REPORT-0001.json", "retracted_on": "2026-12-07",
            "by": "Zhao Xinghua", "why": "the rule it tested was withdrawn", "replaces_with": "none"}
    base.update(over)
    return (1, base)


def selftest():
    checks = {}
    all_here = lambda p: True  # noqa: E731
    only_floor = lambda p: p in FLOOR  # noqa: E731

    def run(name, tomb=(), retr=(), want=True, needle=None, exists=only_floor, published=(),
            ledgered=(), floor=None):
        got = problems(floor=FLOOR if floor is None else floor, tombstones=list(tomb),
                       retractions=list(retr), exists=exists, hashes=lambda p: "a" * 64,
                       published=set(published), ledgered=set(ledgered))
        ok = (not got) if want else bool(got)
        if ok and needle:
            ok = any(needle in g for g in got)
        checks[name] = ok
        return ok

    run("a tree with the floor standing and nothing buried passes")
    run("a floor file missing from the tree is refused", exists=lambda p: p not in FLOOR,
        want=False, needle="is on the floor and is not in the tree")
    run("burying a floor file is refused", tomb=[_t(path=FLOOR[0], sha256="a" * 64)],
        want=False, needle="cannot be deleted at all")
    run("a tombstone with no reason is refused",
        tomb=[_t(why="")], want=False, needle="does not say why")
    run("a tombstone with no authorising decision is refused",
        tomb=[_t(auth="")], want=False, needle="does not say auth")
    run("a tombstone with a sha256 that is not a hash is refused",
        tomb=[_t(sha256="abc")], want=False, needle="not a sha256")
    run("a tombstone dated with a word instead of a day is refused",
        tomb=[_t(deleted_on="last Tuesday")], want=False, needle="not a day")
    run("a tombstone dated in the future is refused",
        tomb=[_t(deleted_on="2027-01-01")], want=False, needle="has not happened yet")
    run("a tombstone signed by a workflow is refused",
        tomb=[_t(by="workflow/cleanup")], want=False, needle="not a person")
    run("a file buried twice is refused",
        tomb=[_t(), _t(sha256="b" * 64)], want=False, needle="buried twice")
    run("a tombstone for a file still in the tree is refused",
        tomb=[_t(path="docs/index.html")], exists=lambda p: True, want=False,
        needle="still exists and is also buried")
    run("a still-present file is allowed once the record says what replaced it",
        tomb=[_t(path="docs/index.html", replaced_by="docs/index.zh-CN.html")], exists=lambda p: True)
    run("a published file that vanished with no tombstone is refused",
        published=["docs/old.md"], want=False, needle="was published and is gone")
    run("a published file that vanished is allowed once buried",
        published=["docs/old.md"], tomb=[_t()])
    run("a ledgered file that vanished with no tombstone is refused",
        ledgered=["ledger/blobs/x.json"], want=False, needle="named by the evidence ledger")
    run("a retraction pointing at a report that is gone is refused",
        retr=[_r(report="reports/OLD.json")], want=False, needle="leaves the original where it is")
    run("a retraction signed by an agent is refused",
        retr=[_r(by="agents/cleanup")], want=False, needle="not a person")
    run("a retraction with no replacement named is refused",
        retr=[_r(replaces_with="")], want=False, needle="does not say replaces_with")
    run("a proper retraction of a report still in the tree passes", retr=[_r()])
    run("a round where the floor is empty and nothing is buried passes", floor=[])
    return checks


def opts(argv):
    """Which records to read, and which tree to judge. The station hands broken copies under _acc/ so
    that each refusal is seen happening on disk, not only inside the selftest."""
    o = {"floor": os.path.join(HERE, "floor.json"),
         "tombstones": os.path.join(HERE, "tombstones.jsonl"),
         "retractions": os.path.join(HERE, "retractions.jsonl"),
         "root": ROOT}
    rest = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a.startswith("--") and a[2:] in o and i + 1 < len(argv):
            o[a[2:]] = argv[i + 1]
            i += 2
            continue
        rest.append(a)
        i += 1
    return rest, o


def main(argv):
    rest, o = opts(argv)
    cmd = rest[1] if len(rest) > 1 else "--check"
    floor = list(read_json(o["floor"]).get("files") or [])
    tombstones = read_rows(o["tombstones"])
    retractions = read_rows(o["retractions"])
    root = o["root"]

    def exists(p):
        return os.path.exists(os.path.join(root, p))

    def published():
        p = os.path.join(root, "publish", "inventory.json")
        if not os.path.exists(p):
            return set()
        doc = read_json(p)
        e = doc.get("entries")
        return set(e.keys()) if isinstance(e, dict) else set()

    def ledgered():
        out = set()
        for _, r in read_rows(os.path.join(root, "ledger", "evidence.jsonl")):
            if isinstance(r, dict) and r.get("path"):
                out.add(r["path"])
        return out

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
        text = render(floor=floor, why=str(read_json(o["floor"]).get("why") or ""),
                      tombstones=tombstones, retractions=retractions)
        p = os.path.join(HERE, "DELETION.md")
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        print("rendered %s: %d on the floor, %d tombstone(s), %d retraction(s)"
              % (os.path.join("deletion", "DELETION.md"), len(floor),
                 len([t for _, t in tombstones if isinstance(t, dict)]),
                 len([r for _, r in retractions if isinstance(r, dict)])))
        return 0
    if cmd == "--check":
        got = problems(floor=floor, tombstones=tombstones, retractions=retractions, exists=exists,
                       published=published(), ledgered=ledgered())
        for g in got:
            print(g)
        if got:
            print("%d problem(s)" % len(got), file=sys.stderr)
            return 1
        print("%d on the floor, %d tombstone(s), %d retraction(s); 0 problem(s)"
              % (len(floor), len([t for _, t in tombstones if isinstance(t, dict)]),
                 len([r for _, r in retractions if isinstance(r, dict)])))
        return 0
    print("usage: deletion.py --check | --render | --selftest", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))