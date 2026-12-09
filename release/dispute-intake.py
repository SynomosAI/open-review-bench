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
import hashlib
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

# Optional, and only together: this dispute questions an answer that was already given and signed.
# Leave both out for an ordinary dispute.
rehears: <the sixteen hex characters of the complaint you are revisiting>
again: <one sentence: what changed, or what the earlier answer did not account for>

# Optional, and only together, and only while your complaint is still unanswered: more evidence.
# A dispute takes three pieces of evidence added after it was filed, and each needs a reason for
# arriving late -- a reason a reader can disagree with, which is the point of writing it down.
supplements: <the sixteen hex characters of the complaint you are adding to>
added: <one sentence: the evidence you did not send the first time>
late_because: <one sentence: why it was not in the first message>

# One reading gets one open complaint. If this credential already has one unanswered, add evidence to
# it instead of filing again; if it has an answer, file a rehears: that names that answer.

# Nobody has to say anything to you while your complaint waits, but the wait is measured: past thirty
# days the maintainer's sentence saying who is looking at it and where it is stuck has to sit in the
# ledger, or the build goes red. That sentence is signed with the key the repository publishes, so you
# can check who wrote it instead of taking a name in a file for a person. You do not write it; you can
# read it, and you can verify it.
"""

KEYS = ("who", "credential", "recomputed", "ran")
OPTIONAL = ("rehears", "again", "supplements", "added", "late_because")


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
        m = re.match(r"^([A-Za-z_]+)\s*:\s*(.+?)\s*$", line)
        if not m:
            continue
        k = m.group(1).lower()
        if (k in KEYS or k in OPTIONAL) and k not in got:
            got[k] = m.group(2)
    return got, [k for k in KEYS if not got.get(k)]


def judge(text, width=None, rows=None):
    """Pure: everything that can be said about a draft before anything is written.

    `rows` is the ledger as it stands, and it is read for one question only: a draft that rehears an
    earlier answer has to name a complaint this ledger actually settled. Passing it in keeps the
    function pure, so the self-test can hand it a ledger it made up.
    """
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
    row = {"on": _today(), "by": got["who"], "credential": got["credential"],
           "claim": "recomputed %s; ran %s" % (got["recomputed"], got["ran"]),
           "status": "open"}
    # Round 49: an open line carries the digest of its own complaint, so that evidence arriving tomorrow
    # has something to point at. Before this, only a settled line or a supplement had one, and the only
    # thing a filer could name was a dispute that had already been answered.
    row["claim_sha256"] = hashlib.sha256(row["claim"].encode("utf-8")).hexdigest()[:16]
    heard, again = (got.get("rehears") or "").strip(), (got.get("again") or "").strip()
    if heard and not again:
        return None, ["rehears: with no again: — a line that says which answer it is revisiting has to say "
                      "what changed, or it is the same complaint filed twice"]
    if again and not heard:
        return None, ["again: with no rehears: — say which settled complaint this is about, by the sixteen "
                      "hex characters of its digest, or file an ordinary dispute"]
    if heard:
        if not re.match(r"^[0-9a-f]{16}$", heard):
            return None, ["rehears %r is not the sixteen hex characters a claim digest is" % heard[:24]]
        if len(again) < 15:
            return None, ["again %r is too short to be a fact: one sentence saying what the earlier answer "
                          "did not account for" % again]
        settled = {str(r.get("claim_sha256") or "").strip() for r in (rows or [])
                   if str(r.get("status", "")).lower() == "settled"}
        if heard not in settled:
            return None, ["rehears names %r, and no settled line in this ledger carries that complaint: an "
                          "answer that was never given cannot be the one you are revisiting" % heard]
        row["rehears"] = heard
        row["why_rehear"] = again
    to_, added = (got.get("supplements") or "").strip(), (got.get("added") or "").strip()
    late = (got.get("late_because") or "").strip()
    if (to_ or added) and heard:
        return None, ["a draft cannot both revisit an answer and add to an open complaint: one of them is "
                      "about a dispute that is closed and the other is about one that is not"]
    if to_ and not added:
        return None, ["supplements: with no added: — a line that says which complaint it is adding to has to "
                      "say what it adds, or it is the same filing twice"]
    if added and not to_:
        return None, ["added: with no supplements: — say which complaint this evidence belongs to, by the "
                      "sixteen hex characters of its digest"]
    if to_:
        if not re.match(r"^[0-9a-f]{16}$", to_):
            return None, ["supplements %r is not the sixteen hex characters a claim digest is" % to_[:24]]
        if len(added) < 15:
            return None, ["added %r is too short to be evidence: one sentence saying what you did not send "
                          "the first time" % added]
        still_open = {str(r.get("claim_sha256") or "").strip() for r in (rows or [])
                      if str(r.get("status", "")).lower() not in ("settled", "supplement")}
        was_settled = {str(r.get("claim_sha256") or "").strip() for r in (rows or [])
                       if str(r.get("status", "")).lower() == "settled"}
        if to_ in was_settled:
            return None, ["supplements names %r, and that complaint has already been answered: an answered "
                          "dispute is revisited with rehears:, which says what changed, not with evidence "
                          "added behind the answer" % to_]
        if to_ not in still_open:
            return None, ["supplements names %r, and no open dispute in this ledger carries that complaint"
                          % to_]
        row["status"] = "supplement"
        row["supplements"] = to_
        row["added"] = added
        # Round 51: the reason it was not in the first message is required, and its digest is recorded so
        # it cannot be rewritten after filing. Round 51 also caps how many times a dispute can grow.
        if len(late) < 15:
            return None, ["late_because: is missing or too short: adding evidence after the answer was "
                          "written is allowed, and it needs one sentence saying why it was not in the first "
                          "message. 'I only found it later' is the reason a reader is entitled to read"]
        pitched = [r for r in (rows or []) if str(r.get("status", "")).lower() == "supplement"
                   and str(r.get("supplements") or "").strip() == to_]
        if len(pitched) >= 3:
            return None, ["this complaint already carries %d piece(s) of evidence added after it was filed, "
                          "and this ledger takes three: past that, an argument that grows one document a day "
                          "is not a bigger argument, it is one that never gets answered. File a new "
                          "complaint, or a rehears: if it has been answered" % len(pitched)]
        row["late_because"] = late
        row["late_sha256"] = hashlib.sha256(late.encode("utf-8")).hexdigest()[:16]
        row["claim_sha256"] = hashlib.sha256(row["claim"].encode("utf-8")).hexdigest()[:16]
    # Round 52: one reading, one open complaint. Round 51's cap told a filer at the limit to "file a new
    # complaint", which is a fresh digest and three more pieces: the cap priced nothing. So the door asks
    # the ledger two questions before writing an ordinary complaint.
    if not to_ and not heard:
        same = str(got["credential"]).strip()
        open_same = [r for r in (rows or []) if str(r.get("credential") or "").strip() == same
                     and str(r.get("status", "")).lower() not in ("settled", "supplement")]
        settled_same = [r for r in (rows or []) if str(r.get("credential") or "").strip() == same
                        and str(r.get("status", "")).lower() == "settled"]
        if open_same:
            return None, ["this reading already has an open complaint (%s), and one reading gets one open "
                          "complaint: two answers to one reading leave nobody able to say which one speaks "
                          "for it. Add evidence to the complaint already open with "
                          "supplements: %s, or wait for its answer"
                          % (str(open_same[-1].get("claim_sha256") or "")[:16],
                             str(open_same[-1].get("claim_sha256") or "")[:16])]
        if settled_same:
            return None, ["this reading was already answered (%s), so a second complaint on it is a "
                          "rehearing: file it with rehears: %s and an again: sentence saying what the "
                          "earlier answer did not account for. Filing it fresh would buy three more pieces "
                          "of evidence and leave the earlier answer standing unrevised"
                          % (str(settled_same[-1].get("claim_sha256") or "")[:16],
                             str(settled_same[-1].get("claim_sha256") or "")[:16])]
    return row, []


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

    # Rehearing, filed the same way: two extra labels, and both or neither.
    settled = [{"claim": "the count is wrong", "status": "settled",
                "claim_sha256": "0123456789abcdef"}]
    five = good + "rehears: 0123456789abcdef\nagain: the clone behind that recount was depth one\n"
    row7, bad7 = judge(five, 16, settled)
    c("a rehearing of a settled answer is accepted", row7 is not None and not bad7)
    c("the rehearing carries the complaint it revises", row7 and row7["rehears"] == "0123456789abcdef")
    c("the rehearing carries the fact that changed", row7 and "depth one" in row7["why_rehear"])
    row8, bad8 = judge(five, 16, [{"claim": "x", "status": "open", "claim_sha256": "0123456789abcdef"}])
    c("a rehearing of a line nobody answered is refused", row8 is None and bad8)
    row9, bad9 = judge(good + "rehears: 0123456789abcdef\n", 16, settled)
    c("naming which answer is revisited without saying what changed is refused", row9 is None and bad9)
    row10, bad10 = judge(good + "again: the clone was depth one\n", 16, settled)
    c("saying what changed without naming the answer is refused", row10 is None and bad10)
    row11, bad11 = judge(good + "rehears: 0123456789abcdef\nagain: wrong\n", 16, settled)
    c("a one-word reason for a rehearing is refused", row11 is None and bad11)
    c("an ordinary dispute carries no rehearing fields", "rehears" not in (row or {}))

    # Round 49: evidence added while the complaint is still unanswered, and refused once it has been.
    openrow = dict(row, claim_sha256=hashlib.sha256(row["claim"].encode("utf-8")).hexdigest()[:16])
    five2 = good + ("supplements: %s\nadded: the 2025 edition of the same clause, which I did not quote\n"
                    "late_because: I found the 2025 edition after I had already sent the first message\n"
                    % openrow["claim_sha256"])
    row12, bad12 = judge(five2, 16, [openrow])
    c("evidence added to an open dispute is accepted", row12 is not None and not bad12)
    c("the supplement is filed as evidence, not as a second dispute",
      row12 and row12["status"] == "supplement" and row12["supplements"] == openrow["claim_sha256"])
    c("the supplement carries a digest of its own sentence",
      row12 and row12["claim_sha256"] == hashlib.sha256(row12["claim"].encode("utf-8")).hexdigest()[:16])
    row13, bad13 = judge(five2, 16, [dict(openrow, status="settled")])
    c("evidence added behind an answer is refused, and the rehearing route is named",
      row13 is None and any("rehears" in b for b in bad13))
    row14, bad14 = judge(five2, 16, [])
    c("evidence added to a complaint this ledger does not hold is refused", row14 is None and bad14)
    row15, bad15 = judge(good + "supplements: %s\n" % openrow["claim_sha256"], 16, [openrow])
    c("naming the complaint without saying what is added is refused", row15 is None and bad15)
    row16, bad16 = judge(good + "supplements: %s\nadded: more\n" % openrow["claim_sha256"], 16, [openrow])
    c("a one-word piece of evidence is refused", row16 is None and bad16)

    # Round 51: the reason it arrives late, and the cap on how many times a dispute can grow.
    c("the supplement carries the digest of its late reason",
      row12 and row12["late_sha256"] == hashlib.sha256(row12["late_because"].encode("utf-8")).hexdigest()[:16])
    no_late = ("who: Jane Doe\ncredential: orb-read 278e03b6 ec302a18714c 37010b02a87572d0 2553\n"
               "recomputed: 2559 37010b02a87572d0 ec302a18714c\nran: git log\n"
               "supplements: %s\nadded: the 2025 edition of the same clause\n" % openrow["claim_sha256"])
    row18, bad18 = judge(no_late, 16, [openrow])
    c("evidence with no reason for arriving late is refused", row18 is None and bad18)
    row19, bad19 = judge(no_late + "late_because: later\n", 16, [openrow])
    c("a one-word late reason is refused", row19 is None and bad19)
    full = [openrow] + [dict(row12, claim_sha256="%016d" % n) for n in (1, 2, 3)]
    row20, bad20 = judge(five2, 16, full)
    c("a fourth piece on the same dispute is refused, and the other routes are named",
      row20 is None and any("rehears" in b and "new complaint" in b for b in bad20))
    row21, bad21 = judge(five2, 16, full[:3])
    c("a third piece on the same dispute is still accepted", row21 is not None and not bad21)
    row17, bad17 = judge(five + "supplements: %s\nadded: the 2025 edition of the same clause\n"
                         % openrow["claim_sha256"], 16, [openrow, settled[0]])
    c("a draft cannot both revisit an answer and add evidence", row17 is None and bad17)

    # Round 52: one reading, one open complaint -- and after an answer, a second complaint is a rehearing.
    row22, bad22 = judge(good, 16, [dict(openrow)])
    c("a second complaint on a reading that already has one open is refused, naming the open route",
      row22 is None and any("supplements:" in b for b in bad22))
    other = good.replace("278e03b6", "9f1c22a4")
    row23, bad23 = judge(other, 16, [dict(openrow)])
    c("a complaint on a different reading is not refused for that reason", row23 is not None and not bad23)
    row24, bad24 = judge(good, 16, [dict(openrow, status="settled")])
    c("a complaint on a reading already answered is refused, and the rehearing route is named with its "
      "digest", row24 is None and any("rehears: %s" % openrow["claim_sha256"] in b for b in bad24))
    row25, bad25 = judge(good + "rehears: %s\nagain: the answer counted the 2024 edition and not the 2025 "
                         "one\n" % openrow["claim_sha256"], 16, [dict(openrow, status="settled")])
    c("the same complaint filed as a rehearing of that answer is accepted", row25 is not None and not bad25)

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
    rows = []
    if os.path.exists(LEDGER):
        rows = [json.loads(l) for l in io.open(LEDGER, encoding="utf-8") if l.strip()]
    row, bad = judge(text, spec_width(), rows)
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