#!/usr/bin/env python3
"""Build the fillable worksheet from the mapping table, so the two cannot drift.

    python interop/make_worksheet.py           # rewrite interop/worksheet.json
    python interop/make_worksheet.py --check   # fail if it is out of date

The worksheet is the same twelve rows as `conformance.json`, with our verdict
filled in and an empty box beside it for someone else. It is generated rather
than hand-maintained: a worksheet with rows that no longer match the table
would be a form that asks about the wrong things.
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

HEADER = (
    "This worksheet is for someone outside this project. Read `interop-report.md` first. "
    "For each row, write your own verdict and, if you disagree, what you looked at. "
    "Filing it records that you said these words on this date; it does not make you a "
    "reviewer, it does not make the bench right, and it does not make the bench wrong. "
    "We do not adjudicate. If you want a row changed, say which row and why in your note."
)


def build():
    conf = json.load(open(os.path.join(HERE, "conformance.json"), encoding="utf-8"))
    rows = []
    for r in conf["rows"]:
        src = conf["sources"][r["source"]]
        rows.append({
            "row": r["id"],
            "source": src["title"],
            "source_url": src["url"],
            "citation": r["citation"],
            "requirement": r["requirement"],
            "our_verdict": r["verdict"],
            "your_verdict": None,
            "your_note": "",
            "your_evidence": "",
        })
    return {
        "what_this_is": HEADER,
        "how_to_file": "fill your_verdict on every row, then: python interop/file_worksheet.py --file interop/worksheet.json",
        "allowed_verdicts": ["covered", "analogous", "absent", "no view"],
        "filer": {"name": "", "affiliation": "", "date": ""},
        "rows": rows,
    }


def main(argv=None):
    argv = argv or sys.argv[1:]
    text = json.dumps(build(), ensure_ascii=False, indent=1) + "\n"
    path = os.path.join(HERE, "worksheet.json")
    if "--check" in argv:
        if not os.path.exists(path):
            print("FAIL no worksheet on disk")
            return 1
        old = open(path, encoding="utf-8").read()
        if old != text:
            print("FAIL worksheet is out of date; run without --check")
            return 1
        print("worksheet matches the table: %d rows" % len(build()["rows"]))
        return 0
    open(path, "w", encoding="utf-8", newline="\n").write(text)
    print("wrote interop/worksheet.json: %d rows" % len(build()["rows"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
