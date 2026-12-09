# -*- coding: utf-8 -*-
"""Take a dispute from a person who has not read the code.

Round 42 gave the ledger a file and a state. It left the door at JSON: five keys, on one line, with the
right quoting — which is to say the door was open to anyone who already knew how the repository is
built. This takes four plain lines instead, the way somebody would write them into an issue:

    who: Jane Doe
    credential: orb-read 278e03b6 ec302a18714c 37010b02a87572d0 2553
    recomputed: 2559 37010b02a87572d0 ec302a18714c
    ran: git log 278e03b6 --pretty=%H | wc -l; python3 -c "..."

It checks what it can check: the credential has five tokens in the shape the rule in
release/reading-spec.json calls for, the count is a number, the digests are hex of the width that spec
names, and — the one that matters — your recomputation disagrees with the credential somewhere. If it
agrees, this is not a dispute, and saying so is more useful than filing it.

    python release/dispute-intake.py --template
    python release/dispute-intake.py --file draft.txt             # check only, nothing written
    python release/dispute-intake.py --file draft.txt --append    # write one line, then re-render
    python release/dispute-intake.py --selftest
"""
import datetime
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LEDGER = os.path.join(HERE, "disputes.jsonl")
SPEC = os.path.join(HERE, "reading-spec.json")
sys.path.insert(0, HERE)

TEMPLATE = """who: your name or handle
credential: orb-read <commit> <root> <digest> <count>     # the line you are disputing
recomputed: <count> <digest> <root>                        # what you got instead
ran: <the commands you ran, on one line>
"""

KEYS = ("who", "credential", "recomputed", "ran")


def spec_width():
    """The digest width is the rule's, not this file's: a spec that says twenty digits changes intake."""
    try:
        d = json.load(io.open(SPEC, encoding="utf-8"))
        w = d.get("digest", {}).get("shown_as") or d.get("shown_as") or ""
        m = re.search(r"(\d+)", str(w))
        if m:
            return int(m.group(1))
    except (OSError, ValueError):
        pass
    return 16


def parse(text):
    """Pure: four labelled lines to a dict, with the labels it did not find named."""
    got = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = re.match(r"^([A-Za-z]+)\s*:\s*(.+?)\s*$", line)
        if not m:
            continue
        k = m.group(1).lower()
        if k in KEYS and k not in got:
            got[k] = m.group(2)
    return got, [k for k in KEYS if not got.get(k)]


def judge(text, width=None):
    """Pure: everything that can be said about a draft before anything is written."""
    width = width or 16
    got, missing = parse(text)
    if missing:
        return None, ["no %s: line. Four lines, and the label is the part that makes it readable" % m
                      for m in missing]
    out = []
    tok = got["credential"].split()
    if len(tok) != 5 or tok[0] != "orb-read":
        out.append("the credential is not `orb-read <commit> <root> <digest> <count>`: %d token(s), "
                   "starting %r" % (len(tok), tok[0] if tok else ""))
    else:
        _tag, commit, root, digest, count = tok
        if not re.match(r"^[0-9a-f]{8,12}$", commit):
            out.append("commit %r is not the eight to twelve hex characters a credential shows" % commit)
        if not re.match(r"^[0-9a-f]{12}$", root):
            out.append("root %r is not twelve hex characters" % root)
        if not re.match(r"^[0-9a-f]{%d}$" % width, digest):
            out.append("digest %r is not %d hex characters, which is the width the rule names"
                       % (digest, width))
        if not count.isdigit():
            out.append("count %r is not a number" % count)
        mine = got["recomputed"].split()
        if len(mine) != 3:
            out.append("recomputed wants three values — count, digest, root — and has %d" % len(mine))
        elif not out:
            m_count, m_digest, m_root = mine
            if not m_count.isdigit():
                out.append("your count %r is not a number" % m_count)
            agreed = (m_count == count and m_digest.lower() == digest and m_root.lower() == root)
            if agreed:
                out.append("your numbers are the credential's numbers: you agree with the reading, so "
                           "there is nothing to dispute — which is a useful thing to have checked, and "
                           "not a line in the ledger")
    if out:
        return None, out
    return {"on": _today(), "by": got["who"], "credential": got["credential"],
            "claim": "recomputed %s; ran %s" % (got["recomputed"], got["ran"]),
            "status": "open"}, []


def append(row):
    with io.open(LEDGER, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
    print("appended one dispute; now run: python release/dispute.py --render")
    return row


def _today():
    return datetime.date.today().isoformat()


def selftest():
    checks = []

    def c(name, ok):
        checks.append((name, ok))

    good = ("who: Jane Doe\n"
            "credential: orb-read 278e03b6 ec302a18714c 37010b02a87572d0 2553\n"
            "recomputed: 2559 37010b02a87572d0 ec302a18714c\n"
            "ran: git log 278e03b6 --pretty=%H | wc -l\n")
    got, missing = parse(good)
    c("four labelled lines parse", not missing and got["who"] == "Jane Doe")
    row, bad = judge(good, 16)
    c("a disagreement is accepted", row is not None and not bad)
    c("the claim keeps what was run", row and "wc -l" in row["claim"])
    row2, bad2 = judge(good.replace("recomputed: 2559", "recomputed: 2553"), 16)
    c("agreement is refused, not filed", row2 is None and any("agree" in b for b in bad2))
    row3, bad3 = judge(good.replace("who: Jane Doe\n", ""), 16)
    c("a draft with no author is refused", row3 is None and any("no who" in b for b in bad3))
    row4, bad4 = judge(good.replace("37010b02a87572d0 2553", "37010b02a87572d0"), 16)
    c("a short credential is refused", row4 is None and bad4)
    row5, bad5 = judge(good.replace("37010b02a87572d0 2553", "37010b02a87572d0 2553"), 20)
    c("the digest width comes from the rule, not this file", row5 is None and
      any("20 hex" in b for b in bad5))
    row6, bad6 = judge(good.replace("ran: git log", "ran: \n# git log"), 16)
    c("a comment line is not a field", row6 is None and any("no ran" in b for b in bad6))

    for name, ok in checks:
        print("  %s %s" % ("ok  " if ok else "FAIL", name))
    print("dispute-intake self-test %d/%d" % (sum(1 for _n, ok in checks if ok), len(checks)))
    return 0 if all(ok for _n, ok in checks) else 1


def main(argv):
    if "--selftest" in argv:
        return selftest()
    if "--template" in argv:
        print(TEMPLATE)
        return 0
    if "--file" not in argv:
        print(TEMPLATE)
        return 2
    path = argv[argv.index("--file") + 1]
    text = io.open(path, encoding="utf-8").read()
    row, bad = judge(text, spec_width())
    if bad:
        for b in bad:
            print("  REFUSED " + b)
        print("%d problem(s); nothing written" % len(bad))
        return 1
    if "--append" in argv:
        append(row)
    else:
        print(json.dumps(row, ensure_ascii=False, indent=2, sort_keys=True))
        print("checked, not written; add --append to file it")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))