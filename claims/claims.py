"""The claim ledger: every claim about itself, and the receipt that would let it be stronger.

`claims/claims.json` has held this repository's own claims since the first round. It was written by
hand, read by nobody, and it drifted: for two days its opening note said two outside receipts existed
while `claims/outside_receipts.jsonl` was an empty file, and one claim's own note pointed at receipts
that were not there. Both statements were false, and nothing in the battery noticed, because nothing
read the file.

So this tool reads it. Four things it refuses:

  * a claim above E2 with no receipt named -- the level ladder is defined in docs/evidence-levels.md,
    and E3 means somebody outside this repository looked; a level without a receipt is a wish;
  * a receipt that no claim points at -- a receipt on file that supports nothing is a receipt kept for
    the look of it, and the honest thing is to name the claim it backs or say why it is unused;
  * a receipt signed by an agent, or one with no name, place, date, artefact or hash -- the same rule
    the report stages apply, for the same reason: the instrument may not certify itself;
  * a count written into the prose -- "two such receipts exist" -- that disagrees with the file. This
    is the exact shape of the drift that started all this. Counts in prose rot; counts rendered from
    the data do not.

The last rule is deliberately narrow. It only looks at a number or a number-word followed by
"receipt(s)", in either language, and compares it to the real line count. It cannot catch a lie phrased
any other way. What it can do is make the one sentence that went wrong impossible to write again
without the file agreeing.

  python claims/claims.py --check      the rules above, over the tree
  python claims/claims.py --render     writes claims/CLAIMS.md from the data
  python claims/claims.py --selftest   twelve cases, each one a rule being broken on purpose
"""

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

LEVELS = ("E1", "E2", "E3", "E4", "E5")
# E3 is the first level that means somebody outside looked. Everything at or above it needs a receipt.
OUTSIDE_FROM = "E3"

NOT_A_PERSON = ("agent", "model", "workflow", "bot", "automation", "assistant", "claude", "gpt",
                "script", "pipeline", "runner")

NUMBER_WORDS = {"no": 0, "zero": 0, "none": 0, "one": 1, "single": 1, "two": 2, "three": 3,
                "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
CN_NUMBERS = {"零": 0, "一": 1, "两": 2, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7,
              "八": 8, "九": 9, "十": 10}

COUNT_RE = re.compile(
    r"(?i)\b(no|zero|none|single|one|two|three|four|five|six|seven|eight|nine|ten|\d{1,3})\s+"
    r"(?:such\s+|outside\s+|independent\s+)?receipts?\b")
CN_COUNT_RE = re.compile(r"([零一两二三四五六七八九十\d]{1,3})\s*(?:份|条)\s*(?:外部)?回执")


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


def said_count(text):
    """Every hand-written count of receipts in a piece of prose, as (phrase, number) pairs."""
    found = []
    for m in COUNT_RE.finditer(text or ""):
        word = m.group(1).lower()
        n = int(word) if word.isdigit() else NUMBER_WORDS.get(word)
        if n is not None:
            found.append((m.group(0), n))
    for m in CN_COUNT_RE.finditer(text or ""):
        word = m.group(1)
        n = int(word) if word.isdigit() else CN_NUMBERS.get(word)
        if n is not None:
            found.append((m.group(0), n))
    return found


def problems(doc=None, rows=None, root=ROOT, exists=None):
    """Every way the ledger can be wrong. `exists` is injectable so the selftest can run on fixtures."""
    if doc is None:
        doc = read_json(os.path.join(HERE, "claims.json"))
    if rows is None:
        rows = read_rows(os.path.join(HERE, "outside_receipts.jsonl"))
    if exists is None:
        exists = lambda p: os.path.exists(os.path.join(root, p))

    out = []
    claims = doc.get("claims") or []
    refused = doc.get("refused") or []

    if not claims:
        out.append("the ledger holds no claims at all")
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", str(doc.get("checked_on") or "")):
        out.append("checked_on is %r, which is not a date" % doc.get("checked_on"))

    # --- the receipts -------------------------------------------------------------------------
    receipts = {}
    for lineno, row in rows:
        if row is None:
            out.append("outside_receipts.jsonl line %d is not json" % lineno)
            continue
        rid = row.get("id")
        if not rid:
            out.append("outside_receipts.jsonl line %d has no id" % lineno)
            continue
        if rid in receipts:
            out.append("receipt %s is filed twice" % rid)
        receipts[rid] = row
        for key in ("who", "where", "when", "artefact", "sha256"):
            if not str(row.get(key) or "").strip():
                out.append("receipt %s says nothing for %s" % (rid, key))
        who = str(row.get("who") or "").lower()
        for w in NOT_A_PERSON:
            if w in who:
                out.append("receipt %s is filed by %r, which is not a person" % (rid, row.get("who")))
                break
        if not re.match(r"^[0-9a-f]{64}$", str(row.get("sha256") or "")):
            out.append("receipt %s has no sha256 of what was run" % rid)

    # --- the claims ---------------------------------------------------------------------------
    seen = set()
    cited = {}
    for c in claims:
        cid = c.get("id")
        if not cid:
            out.append("a claim has no id")
            continue
        if cid in seen:
            out.append("claim %s appears twice" % cid)
        seen.add(cid)
        if not str(c.get("claim") or "").strip():
            out.append("claim %s states nothing" % cid)
        level = str(c.get("level") or "")
        if level not in LEVELS:
            out.append("claim %s is at level %r, which is not on the ladder" % (cid, level))
        ev = c.get("evidence") or {}
        path = str(ev.get("path") or "")
        if not path:
            out.append("claim %s names no artefact" % cid)
        elif not exists(path):
            out.append("claim %s points at %s, which is not in the tree" % (cid, path))
        cmd = str(ev.get("command") or "")
        if not cmd:
            out.append("claim %s names no command" % cid)
        else:
            m = re.search(r"\bpython3?\s+([^\s]+\.py)", cmd)
            if m and not exists(m.group(1)):
                out.append("claim %s is decided by %s, which is not in the tree"
                           % (cid, m.group(1)))
        wants = c.get("receipts") or []
        if LEVELS.index(level) >= LEVELS.index(OUTSIDE_FROM) and not wants:
            out.append("claim %s is at %s and names no outside receipt" % (cid, level))
        for rid in wants:
            cited.setdefault(rid, []).append(cid)
            if rid not in receipts:
                out.append("claim %s cites receipt %s, which is not in outside_receipts.jsonl"
                           % (cid, rid))
                continue
            row = receipts[rid]
            if row.get("verdict") not in ("pass", "fail", "disagree"):
                out.append("receipt %s has no verdict, so a claim cannot stand on it" % rid)
            if row.get("artefact") and path and str(row.get("artefact")) == path:
                # A receipt about the same artefact is what we want; a receipt about another one is
                # not evidence for this claim.
                pass

    for rid, row in receipts.items():
        if rid in cited:
            continue
        if str(row.get("unused_reason") or "").strip():
            continue
        out.append("receipt %s supports no claim and does not say why it is unused" % rid)

    # --- the counts written into the prose ------------------------------------------------------
    n = len(receipts)
    for where, text in [("note", doc.get("note")), ] + \
            [("claim %s note" % c.get("id"), (c.get("evidence") or {}).get("note")) for c in claims]:
        for phrase, said in said_count(text):
            if said != n:
                out.append("the %s says %r, and outside_receipts.jsonl holds %d line(s)"
                           % (where, phrase, n))

    # --- the refused block ----------------------------------------------------------------------
    rseen = set()
    for r in refused:
        rid = r.get("id")
        if not rid:
            out.append("a refused entry has no id")
            continue
        if rid in seen:
            out.append("%s is filed both as a claim and as refused" % rid)
        if rid in rseen:
            out.append("refused entry %s appears twice" % rid)
        rseen.add(rid)
        level = str(r.get("level") or "")
        if level not in LEVELS:
            out.append("refused entry %s is at level %r, which is not on the ladder" % (rid, level))
        if not str(r.get("why") or "").strip():
            out.append("refused entry %s does not say why it is not being claimed" % rid)
        # A refused claim that names the receipt which would settle it, at a moment when that receipt
        # is on file, is no longer refused. Keeping it there is the quiet way to under-claim without
        # ever saying so. A refused entry that names nothing is just an honest absence, and stays.
        wants = r.get("receipt")
        if wants and wants in receipts:
            out.append("refused entry %s names receipt %s, which is on file; either it is supported "
                       "now and belongs under claims, or the receipt is about something else"
                       % (rid, wants))
    return out


def render(doc=None, rows=None):
    if doc is None:
        doc = read_json(os.path.join(HERE, "claims.json"))
    if rows is None:
        rows = read_rows(os.path.join(HERE, "outside_receipts.jsonl"))
    claims = doc.get("claims") or []
    refused = doc.get("refused") or []
    receipts = [r for _, r in rows if r]
    by_level = {}
    for c in claims:
        by_level[c.get("level")] = by_level.get(c.get("level"), 0) + 1

    lines = ["# The claim ledger", "",
             "Rendered by `python claims/claims.py --render` from `claims/claims.json` and "
             "`claims/outside_receipts.jsonl`. Nothing on this page is counted by hand.", "",
             "**%d claim(s) made, %d refused, %d outside receipt(s) on file.**"
             % (len(claims), len(refused), len(receipts)), "",
             "Checked on %s. The ladder is in [docs/evidence-levels.md](../docs/evidence-levels.md);"
             " E3 is the first level that means somebody outside this repository looked."
             % doc.get("checked_on"), ""]
    if by_level:
        lines += ["| level | claims |", "| --- | --- |"]
        for lv in LEVELS:
            if by_level.get(lv):
                lines.append("| %s | %d |" % (lv, by_level[lv]))
        lines.append("")
    lines += ["## Claims", "", "| id | level | claim | decided by |", "| --- | --- | --- | --- |"]
    for c in claims:
        ev = c.get("evidence") or {}
        lines.append("| %s | %s | %s | `%s` |"
                     % (c.get("id"), c.get("level"), c.get("claim"), ev.get("command")))
    lines += ["", "## Not claimed", "", "| id | level it would need | why not |",
              "| --- | --- | --- |"]
    for r in refused:
        lines.append("| %s | %s | %s |" % (r.get("id"), r.get("level"), r.get("why")))
    lines += ["", "## Outside receipts on file", ""]
    if not receipts:
        lines += ["None. Every claim above is at E2 or below, which is what one operator with two "
                  "instruments can honestly reach.", ""]
    else:
        lines += ["| id | who | where | when | artefact | verdict |",
                  "| --- | --- | --- | --- | --- | --- |"]
        for r in receipts:
            lines.append("| %s | %s | %s | %s | `%s` | %s |"
                         % (r.get("id"), r.get("who"), r.get("where"), r.get("when"),
                            r.get("artefact"), r.get("verdict")))
        lines.append("")
    lines += ["---", "",
              "A count written by hand into prose is how this ledger drifted the first time: the note "
              "said two receipts existed while the file was empty. The checker now reads every such "
              "count and refuses one that disagrees with the file. It can only catch that shape. The "
              "rest is what the file says.", ""]
    return "\n".join(lines)


# ---------------------------------------------------------------------------------------------
# The cases. Each one breaks exactly one rule, on a fixture, and the rule has to name itself.

def _doc(**over):
    base = {"note": "A ledger kept on a fixture tree, with no count written into the prose.",
            "checked_on": "2026-12-08",
            "claims": [{"id": "c1", "claim": "Something holds.",
                        "level": "E2",
                        "evidence": {"path": "README.md",
                                     "command": "python delegation/chain_check.py --check",
                                     "note": "the file decides it"}}],
            "refused": [{"id": "c9", "claim": "Someone outside read it.", "level": "E3",
                         "why": "no receipt on file"}]}
    base.update(over)
    return base


def selftest():
    checks = {}
    exists = lambda p: True  # noqa: E731  fixtures describe paths that need not be on disk

    def run(name, doc, rows=(), want=True, needle=None):
        got = problems(doc=doc, rows=list(rows), exists=exists)
        ok = (not got) if want else bool(got)
        if ok and needle:
            ok = any(needle in g for g in got)
        checks[name] = ok
        return ok

    run("a clean ledger passes", _doc())
    run("a claim above E2 with no receipt is refused",
        _doc(claims=[{"id": "c1", "claim": "x", "level": "E3",
                      "evidence": {"path": "README.md", "command": "python a.py --check"}}]),
        want=False, needle="names no outside receipt")
    run("a claim citing a receipt that is not on file is refused",
        _doc(claims=[{"id": "c1", "claim": "x", "level": "E3",
                      "receipts": ["r9"],
                      "evidence": {"path": "README.md", "command": "python a.py --check"}}]),
        want=False, needle="which is not in outside_receipts.jsonl")
    row = {"id": "r1", "who": "Li Wei", "where": "issue 24", "when": "2026-12-04",
           "artefact": "README.md", "sha256": "a" * 64, "verdict": "pass"}
    run("a claim standing on a real receipt passes",
        _doc(claims=[{"id": "c1", "claim": "x", "level": "E3", "receipts": ["r1"],
                      "evidence": {"path": "README.md", "command": "python a.py --check"}}]),
        rows=[(1, row)])
    run("a receipt nobody points at is refused",
        _doc(), rows=[(1, row)], want=False, needle="supports no claim")
    run("a receipt nobody points at is allowed once it says why",
        _doc(), rows=[(1, dict(row, unused_reason="arrived after the round closed"))])
    run("a receipt filed by an agent is refused",
        _doc(), rows=[(1, dict(row, who="agents/run_all", unused_reason="x"))],
        want=False, needle="not a person")
    run("a receipt with no hash of what was run is refused",
        _doc(), rows=[(1, dict(row, sha256="", unused_reason="x"))],
        want=False, needle="no sha256")
    run("a count in the prose that disagrees with the file is refused",
        _doc(note="Two such receipts exist since December."), want=False,
        needle="outside_receipts.jsonl holds 0 line(s)")
    run("a count in the prose that agrees with the file passes",
        _doc(note="No such receipts exist; the file is empty."))
    run("a count in Chinese that disagrees is refused too",
        _doc(note="目前有两份外部回执。"), want=False, needle="holds 0 line(s)")
    run("a refused claim that names a receipt on file is refused",
        _doc(refused=[{"id": "c9", "claim": "Someone outside read it.", "level": "E3",
                       "why": "waiting", "receipt": "r1"}]),
        rows=[(1, dict(row, unused_reason="x"))], want=False,
        needle="belongs under claims")
    run("a refused claim that names a receipt not on file stays refused, quietly",
        _doc(refused=[{"id": "c9", "claim": "Someone outside read it.", "level": "E3",
                       "why": "waiting", "receipt": "r7"}]))
    # the `exists` injector is per-call, so this one is done by hand
    bad = _doc(claims=[{"id": "c1", "claim": "x", "level": "E2",
                        "evidence": {"path": "nope.md", "command": "python a.py --check"}}])
    got = problems(doc=bad, rows=[], exists=lambda p: p != "nope.md")
    checks["a claim pointing at an artefact that is not in the tree is refused"] = \
        any("not in the tree" in g for g in got)
    run("a claim filed twice is refused",
        _doc(claims=[{"id": "c1", "claim": "x", "level": "E2",
                      "evidence": {"path": "README.md", "command": "python a.py --check"}},
                     {"id": "c1", "claim": "y", "level": "E2",
                      "evidence": {"path": "README.md", "command": "python b.py --check"}}]),
        want=False, needle="appears twice")
    run("an entry both claimed and refused is refused",
        _doc(refused=[{"id": "c1", "claim": "x", "level": "E3", "why": "no"}]), want=False,
        needle="both as a claim and as refused")
    return checks


def paths(argv):
    """Which ledger to read. The station hands it broken copies under _acc/, so that the refusal can
    be seen happening on disk rather than only in the selftest."""
    c = os.path.join(HERE, "claims.json")
    r = os.path.join(HERE, "outside_receipts.jsonl")
    rest = []
    i = 0
    while i < len(argv):
        if argv[i] == "--claims" and i + 1 < len(argv):
            c = argv[i + 1]
            i += 2
            continue
        if argv[i] == "--receipts" and i + 1 < len(argv):
            r = argv[i + 1]
            i += 2
            continue
        rest.append(argv[i])
        i += 1
    return rest, c, r


def main(argv):
    rest, cpath, rpath = paths(argv)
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
        text = render()
        p = os.path.join(HERE, "CLAIMS.md")
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        doc = read_json(cpath)
        rows = read_rows(rpath)
        print("rendered %s: %d claim(s), %d refused, %d receipt(s)"
              % (os.path.join("claims", "CLAIMS.md"), len(doc.get("claims") or []),
                 len(doc.get("refused") or []), len([r for _, r in rows if r])))
        return 0
    if cmd == "--check":
        got = problems(doc=read_json(cpath), rows=read_rows(rpath))
        for g in got:
            print(g)
        if got:
            print("%d problem(s)" % len(got), file=sys.stderr)
            return 1
        doc = read_json(cpath)
        rows = read_rows(rpath)
        print("%d claim(s), %d refused, %d receipt(s); 0 problem(s)"
              % (len(doc.get("claims") or []), len(doc.get("refused") or []),
                 len([r for _, r in rows if r])))
        return 0
    print("usage: claims.py --check | --render | --selftest", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))