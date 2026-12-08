"""A redaction is a record, not an absence.

The roadmap has carried one row as **not yet** for eight rounds, and the reason beside it is the
sharpest sentence on the page: *there is no redaction tool; deleting a line changes the hash the
report was signed over*. That sentence is not a complaint about tooling. It is the observation that
every way this bench could redact something today would leave evidence that is either gone or
unsigned, and both of those look exactly like a file.

So this file does not redact. It defines what a redaction has to be before this tree will believe
one, and then it refuses everything else.

**A redaction is a pair.** The redacted file, and a record that names it. The record carries the hash
of the bytes that are here now, the hash of the bytes that went, per span, and the literal strings
that must no longer appear. A redacted file with no record is an absence; a record whose hash does
not match the file is a claim about a tree nobody has; a record that leaves the old signature in
place is signed over bytes that no longer exist.

**The floor holds.** Four things may not be redacted at all, because redacting them is withdrawal
wearing a redaction's name: the verdict, the station counts, the commit the run is bound to, and the
reason a station gave. A record whose `kept` list drops one of them is refused, and the refusal says
which one. The report body itself is on a shorter list still: it may not be redacted, only
superseded.

**A person, not a process.** The `by` field is a person, for the same reason the stage marks and the
claim ledger need one: an instrument that redacts its own evidence and signs the result has certified
its own housekeeping.

  python redaction/redaction.py --check      every record, over this tree
  python redaction/redaction.py --render     writes redaction/REDACTION.md from the data
  python redaction/redaction.py --selftest   the cases, each one a rule broken on purpose
"""

import hashlib
import json
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
POLICY = os.path.join(HERE, "policy.json")
RECORDS = os.path.join(HERE, "records.jsonl")

HEX64 = re.compile(r"^[0-9a-f]{64}$")
ISO_DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# The same list the stage marks, the claim ledger and the deletion record use. Redaction is the one
# operation whose whole point is that a person decided something, so a process in this field is a
# refusal rather than a style note.
NOT_A_PERSON = ("agent", "model", "workflow", "bot", "automation", "assistant", "claude", "gpt",
                "script", "pipeline", "runner")

REQUIRED = ("id", "path", "redacted_on", "by", "why", "basis", "redacted_sha256",
            "removed", "absent_markers", "kept", "resigned")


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


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha_file(path):
    with open(path, "rb") as f:
        return sha_bytes(f.read())


def basis_resolves(basis, policy, root):
    """A basis is a citation. It resolves when the file it points at is in the tree, or when it is one
    of the bare words the policy allows -- because 'because a person consented' is a basis with no
    document, and pretending otherwise would push people to invent one."""
    if not isinstance(basis, str) or not basis.strip():
        return False, "cites nothing"
    head = basis.split("#")[0].strip()
    if head in (policy.get("bare_bases") or []):
        return True, ""
    if head and os.path.exists(os.path.join(root, head)):
        return True, ""
    return False, "cites %r, which is not in this tree and is not a bare basis" % (head or basis,)


def check_record(rec, policy, root):
    """Every way a redaction record can be wrong, as sentences. One record, one pass."""
    if not isinstance(rec, dict):
        return ["is not an object"]
    out = []
    for k in REQUIRED:
        if k not in rec:
            out.append("has no %r" % (k,))
    if out:
        return out

    path = str(rec["path"]).replace("\\", "/")
    never = [p for p in policy.get("never_redact") or [] if p == path]
    if never:
        out.append("names %s: the report is superseded, never redacted" % (path,))
        return out

    full = os.path.join(root, path)
    if not os.path.isfile(full):
        out.append("names %s, which is not in this tree" % (path,))
        return out
    disk = sha_file(full)

    said = str(rec.get("redacted_sha256") or "")
    if not HEX64.match(said):
        out.append("carries no sha256 for the redacted file")
    elif said != disk:
        out.append("says the redacted file is %s…, the tree has %s…: describes bytes nobody has"
                   % (said[:12], disk[:12]))

    resigned = rec.get("resigned") or {}
    over = str((resigned or {}).get("over_sha256") or "")
    if not over:
        out.append("does not say what the new signature is over")
    elif over != disk:
        out.append("signs bytes nobody has: resigned over %s…, the file is %s…"
                   % (over[:12], disk[:12]))

    removed = rec.get("removed")
    if not isinstance(removed, list) or not removed:
        out.append("removes nothing: a redaction with no span is a copy")
    else:
        for i, span in enumerate(removed):
            if not isinstance(span, dict):
                out.append("removed[%d] is not an object" % i)
                continue
            if not span.get("what"):
                out.append("removed[%d] says what it was in no words" % i)
            if not HEX64.match(str(span.get("sha256") or "")):
                out.append("removed[%d] carries no sha256, so a holder of the original cannot check it" % i)

    markers = rec.get("absent_markers")
    if not isinstance(markers, list) or not markers:
        out.append("names no string that must be gone, so nothing here can be tested for absence")
    else:
        raw = open(full, "rb").read()
        for m in markers:
            if not isinstance(m, str) or not m:
                out.append("has an empty absent marker")
                continue
            if m.encode("utf-8") in raw:
                out.append("still contains %r" % (m,))

    kept = rec.get("kept")
    kept = kept if isinstance(kept, list) else []
    for field in policy.get("must_keep") or []:
        if field not in kept:
            out.append("drops %r from what it kept: that is a withdrawal, not a redaction" % (field,))

    ok, why = basis_resolves(rec.get("basis"), policy, root)
    if not ok:
        out.append(why)

    who = str(rec.get("by") or "").lower()
    if any(w in who for w in NOT_A_PERSON):
        out.append("names %r as the person: a process may not redact its own evidence" % (rec.get("by"),))

    when = str(rec.get("redacted_on") or "")
    if not ISO_DAY.match(when):
        out.append("carries %r where a day belongs" % (when,))

    if not str(rec.get("why") or "").strip():
        out.append("gives no reason")

    return out


def check(records_path=None, policy_path=None, root=None):
    root = root or ROOT
    policy = read_json(policy_path or POLICY)
    rows = read_rows(records_path or RECORDS)
    problems = []
    for n, rec in rows:
        if rec is None:
            problems.append("records line %d is not json" % n)
            continue
        for p in check_record(rec, policy, root):
            problems.append("record %s (line %d) %s" % (rec.get("id", "?"), n, p))
    return problems, rows, policy


def render(policy=None, rows=None):
    policy = policy or read_json(POLICY)
    rows = read_rows(RECORDS) if rows is None else rows
    good = [r for _, r in rows if isinstance(r, dict)]
    lines = ["# Redaction, and what makes one a record", "",
             "Rendered by `python redaction/redaction.py --render`. Nothing on this page is counted by hand.",
             "",
             "**%d record(s); %d file(s) that may never be redacted; %d field(s) that must be kept.**"
             % (len(good), len(policy.get("never_redact") or []), len(policy.get("must_keep") or [])),
             "", "## What a redaction has to be", "",
             "A redacted file and a record that names it. The record carries the hash of the bytes that "
             "are here now, the hash of each span that went, and the strings that must no longer appear. "
             "Anything else is an absence with a story attached.", ""]
    if good:
        lines += ["| id | file | removed | day | by |", "| --- | --- | --- | --- | --- |"]
        for r in good:
            lines.append("| %s | `%s` | %d span(s) | %s | %s |"
                         % (r.get("id"), r.get("path"), len(r.get("removed") or []),
                            r.get("redacted_on"), r.get("by")))
        lines.append("")
    else:
        lines += ["No record. Nothing in this tree has been redacted, or nothing has yet been written "
                  "down. Both readings are the same file, which is the point of the record.", ""]
    lines += ["## What may never be redacted", ""]
    for p in policy.get("never_redact") or []:
        lines.append("- `%s`" % (p,))
    lines += ["", "## What every record must keep", ""]
    for f in policy.get("must_keep") or []:
        lines.append("- `%s`" % (f,))
    lines += ["", "## What this page cannot say", "",
              "It cannot tell whether the removed span was the right thing to remove, or whether the "
              "markers a person listed are the only places the value appeared. A record proves that a "
              "redaction was *declared* and that the declaration still matches the tree. Proving that "
              "the declaration is complete needs the original, and the original is the one thing this "
              "tree is not allowed to keep.", ""]
    return "\n".join(lines)


def selftest():
    checks = []
    tmp = tempfile.mkdtemp(prefix="orb_red_")
    sample = os.path.join(tmp, "notes", "visit.json")
    os.makedirs(os.path.dirname(sample))
    body = ('{"visitor": "ana@example.org", "verdict": "PASS", "stations": 57, '
            '"commit": "39471595f459", "reason": "all green"}')
    open(sample, "w", encoding="utf-8", newline="\n").write(body)
    disk = sha_file(sample)

    policy = {"never_redact": ["reports/ORB-REPORT-0001.json"],
              "must_keep": ["verdict", "stations", "commit", "reason"],
              "bare_bases": ["consent", "statute"]}

    def rec(**over):
        base = {"id": "red.0001", "path": "notes/visit.json", "redacted_on": "2026-12-08",
                "by": "Ana Ruiz", "why": "the visitor asked for their address to be removed",
                "basis": "consent", "redacted_sha256": disk,
                "removed": [{"what": "an email address", "sha256": "a" * 64}],
                "absent_markers": ["@example.org"],
                "kept": ["verdict", "stations", "commit", "reason"],
                "resigned": {"by": "Ana Ruiz", "at": "2026-12-08", "over_sha256": disk}}
        base.update(over)
        return base

    def run(label, record, expect):
        got = check_record(record, policy, tmp)
        joined = " | ".join(got)
        checks.append((label, (joined == "") if expect == "ok" else (expect in joined)))

    # The control. Without it, every case below could be satisfied by a checker that refuses all.
    redacted = os.path.join(tmp, "notes", "visit.redacted.json")
    open(redacted, "w", encoding="utf-8", newline="\n").write(
        body.replace("ana@example.org", "redacted"))
    disk2 = sha_file(redacted)
    good = rec(path="notes/visit.redacted.json", redacted_sha256=disk2,
               resigned={"by": "Ana Ruiz", "at": "2026-12-08", "over_sha256": disk2})
    run("a declared redaction that matches the tree is accepted", good, "ok")

    run("a marker still in the file is refused", good, "")  # placeholder replaced below
    checks.pop()

    still = dict(good, absent_markers=["verdict"])
    run("a marker still in the file is refused", still, "still contains")

    nosha = dict(good, redacted_sha256="0" * 64)
    run("a record whose hash does not match the file is refused", nosha, "describes bytes nobody has")

    oldsig = dict(good, resigned={"by": "Ana Ruiz", "at": "2026-12-08", "over_sha256": disk})
    run("a record still signed over the old bytes is refused", oldsig, "signs bytes nobody has")

    empty = dict(good, removed=[])
    run("a record that removes nothing is refused", empty, "removes nothing")

    drops = dict(good, kept=["verdict", "stations", "commit"])
    run("a record that drops the reason is refused, and the field is named", drops, "drops 'reason'")

    nobasis = dict(good, basis="")
    run("a record that cites nothing is refused", nobasis, "cites nothing")

    ghost = dict(good, basis="policy/nowhere.md#4")
    run("a record citing a document that is not in the tree is refused", ghost, "not in this tree")

    bot = dict(good, by="script:redactor")
    run("a process named as the person is refused", bot, "may not redact")

    report = dict(good, path="reports/ORB-REPORT-0001.json")
    run("a record that redacts the report itself is refused", report, "superseded")

    nomarkers = dict(good, absent_markers=[])
    run("a record with nothing to test for absence is refused", nomarkers, "tested for absence")

    missing = {k: v for k, v in good.items() if k != "resigned"}
    run("a record missing a required field is refused", missing, "has no 'resigned'")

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
        text = render()
        out = os.path.join(HERE, "REDACTION.md")
        with open(out, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        print("wrote redaction/REDACTION.md")
        return 0
    # --check; the three paths are injectable so a station can hand the checker a tree of bad records
    problems, rows, _ = check(records_path=value("--records", RECORDS),
                              policy_path=value("--policy", POLICY),
                              root=value("--root", ROOT))
    for p in problems:
        print("  " + p)
    print("%d record(s), %d problem(s)" % (len(rows), len(problems)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))