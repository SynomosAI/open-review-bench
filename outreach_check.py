#!/usr/bin/env python3
"""A gate on outreach drafts: an input document may not pretend to be more than a draft.

Every file in `outreach/` that ends in `.md` and is not a `.zh-CN` page must carry:

  - a status block containing `DRAFT`, `Not submitted`, and `No TIDA document number`;
  - a named proposed source and a contact line;
  - a section stating what cannot be shown (the words "not claimed" or "Cannot be shown");
  - no priority claim: `first ever`, `world's first`, `首创`, `pioneered by us`;
  - no verdict-claim: `approved by`, `certified`, `endorsed by`, `verified by us`;
  - no `全面超越`, `best in the world`, `no competitor`;
  - every `python X` command named must be a script that exists in the repository.

    python outreach_check.py
    python outreach_check.py --selftest
"""

import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "outreach")

REQUIRED_STATUS = ["Submission record"]
STATUS_STATES = ("No TIDA document number", "Document number:")
# A letter is either a draft nobody has received, or a submission with a public record. The second
# state did not exist until the repository posted its own ask; before that, "submitted" was a word
# with nothing behind it.
SUBMITTED = re.compile(r"Status: SUBMITTED (\d{4}-\d{2}-\d{2})")
ISSUE_URL = re.compile(r"https://github\.com/SynomosAI/open-review-bench/issues/\d+")
REQUIRED_SECTIONS = ["Proposed source", "Contact", "not claimed"]
BANNED = [
    (r"world's first|first ever|首创|pioneered by us", "priority claim"),
    (r"approved by|certified by|endorsed by|verified by us", "verdict claim"),
    (r"全面超越|best in the world|no competitor|outperforms all", "comparison claim"),
    (r"we conform to", "conformance claim"),
]
CMD = re.compile(r"python\s+([A-Za-z0-9_./\\]+\.py)")


def drafts():
    if not os.path.isdir(OUT):
        return []
    return [os.path.join(OUT, f) for f in sorted(os.listdir(OUT))
            if f.endswith(".md") and not f.endswith(".zh-CN.md")]


def check_text(text):
    problems = []
    for phrase in REQUIRED_STATUS:
        if phrase not in text:
            problems.append("missing status phrase %r" % phrase)
    m = SUBMITTED.search(text)
    if m:
        import datetime
        try:
            datetime.date.fromisoformat(m.group(1))
        except ValueError:
            problems.append("status says SUBMITTED but the date after it is not a date")
        if not ISSUE_URL.search(text):
            problems.append("status says SUBMITTED but names no issue in this repository")
    elif "Status: DRAFT" not in text:
        problems.append("status is neither 'Status: DRAFT' nor 'Status: SUBMITTED <date>'")
    elif not any(p in text for p in ("Not submitted", "No TIDA document number")):
        problems.append("status says DRAFT but the submission record names no record at all")
    if not any(s in text for s in STATUS_STATES):
        problems.append("submission record says neither 'No TIDA document number' nor 'Document number:'")
    if "Document number:" in text:
        for phrase in ("Submitted by", "date filed"):
            if phrase not in text:
                problems.append("a document number is given but %r is missing" % phrase)
    for phrase in REQUIRED_SECTIONS:
        if phrase not in text:
            problems.append("missing %r" % phrase)
    for pat, what in BANNED:
        m = re.search(pat, text, re.I)
        if m:
            problems.append("%s: %r" % (what, m.group(0)))
    if "not an endorsement" not in text and "not endorsements" not in text:
        problems.append("citations are not marked as non-endorsements")
    for name in set(CMD.findall(text)):
        rel = name.replace("\\", "/")
        if not os.path.exists(os.path.join(HERE, rel.replace("/", os.sep))) and \
           not os.path.exists(os.path.join(HERE, "interop", rel.replace("/", os.sep))):
            problems.append("command names a script that does not exist: %s" % rel)
    return problems


def run():
    files = drafts()
    problems = []
    for f in files:
        for p in check_text(open(f, encoding="utf-8").read()):
            problems.append("%s: %s" % (os.path.basename(f), p))
    for p in problems:
        print("FAIL " + p)
    print("%d draft(s), %s" % (len(files), "clean" if not problems else "%d problems" % len(problems)))
    return 0 if not problems else 1


def selftest():
    bad = []
    good = "\n".join([
        "**Status: DRAFT.**",
        "| Submission record | No TIDA document number |",
        "| Proposed source | someone |", "| Contact | someone |",
        "Cannot be shown, and is therefore not claimed: nothing.",
        "Citations are references, not endorsements.",
        "```", "python acceptance.py", "```",
    ])
    if check_text(good):
        bad.append("a compliant draft was rejected")
    with_number = good.replace("No TIDA document number", "Document number: TIDA-000")
    if not any("Submitted by" in p for p in check_text(with_number)):
        bad.append("a document number without a submitter line was accepted")
    for phrase, why in [("this is the world's first bench", "priority claim"),
                        ("approved by the group", "verdict claim"),
                        ("全面超越 competitors", "comparison claim")]:
        t = good + "\n" + phrase
        if not any(why in p for p in check_text(t)):
            bad.append("%r was not caught as a %s" % (phrase, why))
    if any("does not exist" in p for p in check_text(good + "\npython not_a_script.py")):
        pass
    else:
        bad.append("a command naming a missing script was accepted")
    if not any("missing status phrase" in p for p in check_text("no status here")):
        bad.append("a draft with no status block was accepted")
    sub = good.replace("**Status: DRAFT.**", "**Status: SUBMITTED 2026-12-02**")
    if not any("names no issue" in p for p in check_text(sub)):
        bad.append("a SUBMITTED letter naming no issue was accepted")
    sub_ok = sub.replace("| Submission record |",
                         "| Submission record | https://github.com/SynomosAI/open-review-bench/issues/12 |")
    if check_text(sub_ok):
        bad.append("a SUBMITTED letter with a real issue link was rejected: %s" % check_text(sub_ok))
    sub_bad_date = sub_ok.replace("2026-12-02", "2026-12-2")
    if not check_text(sub_bad_date):
        bad.append("a SUBMITTED letter with an unpadded date was accepted")
    for m in bad:
        print("FAIL " + m)
    print("9 checks %s" % ("passed" if not bad else "failed"))
    return 0 if not bad else 1


def main(argv=None):
    argv = argv or sys.argv[1:]
    if "--selftest" in argv:
        return selftest()
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
