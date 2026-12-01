#!/usr/bin/env python3
"""Accept a filled worksheet and file it. No judgement, no score, no badge.

A filed worksheet is a record that a named (or anonymous) party submitted these
words with this digest on this date. It is filed, not reviewed: this script
cannot check who the filer is, cannot check that the filer is independent, and
does not agree or disagree with any row.

    python interop/file_worksheet.py --file interop/worksheet.json --dry-run
    python interop/file_worksheet.py --file interop/worksheet.json
    python interop/file_worksheet.py --selftest

Rules that are enforced:
  - every row in conformance.json must be present exactly once;
  - a row with no `your_verdict` counts as unfilled, and a sheet with no filled
    row is refused (an empty form is not a submission);
  - `your_verdict` must be one of covered / analogous / absent / no view;
  - the filer block needs a name or the literal `anonymous`, plus a date;
  - sha256 of the file is the identity of the submission; the same bytes filed
    twice is one line, not two.

What a line proves: that this content was submitted and when.
What it does not prove: that the filer exists, that they are independent of
this project, that their verdicts are right, or that anyone read them.
"""

import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "filed.jsonl")
ALLOWED = ("covered", "analogous", "absent", "no view")
MAX_BYTES = 1 << 20


def table_rows():
    return [r["id"] for r in json.load(
        open(os.path.join(HERE, "conformance.json"), encoding="utf-8"))["rows"]]


def inspect(sheet, expected):
    """Return (classification, detail dict) or raise ValueError with the reason."""
    rows = sheet.get("rows") or []
    ids = [r.get("row") for r in rows]
    if ids != expected:
        missing = [i for i in expected if i not in ids]
        extra = [i for i in ids if i not in expected]
        raise ValueError("rows do not match the table (missing %s, extra %s)"
                         % (missing or "none", extra or "none"))

    filled, disagreements, bad = [], [], []
    for r in rows:
        v = r.get("your_verdict")
        if v is None or v == "":
            continue
        if v not in ALLOWED:
            bad.append("%s: %r is not one of %s" % (r["row"], v, ", ".join(ALLOWED)))
            continue
        filled.append(r["row"])
        if v != "no view" and v != r.get("our_verdict"):
            disagreements.append("%s: you %s / we %s" % (r["row"], v, r.get("our_verdict")))
    if bad:
        raise ValueError("; ".join(bad))
    if not filled:
        raise ValueError("no row is filled: an unfilled form is not a submission")

    filer = sheet.get("filer") or {}
    name = (filer.get("name") or "").strip()
    date = (filer.get("date") or "").strip()
    if not name:
        raise ValueError("filer.name is empty; write a name or the word anonymous")
    if not date:
        raise ValueError("filer.date is empty")

    judged = [r for r in rows if r.get("your_verdict") not in (None, "", "no view")]
    if disagreements:
        kind = "disagrees on %d of %d judged rows (%d no view)" % (
            len(disagreements), len(judged), len(filled) - len(judged))
    else:
        kind = "agrees with all %d judged rows (%d no view) - a confirmation, not a review" % (
            len(judged), len(filled) - len(judged))
    return kind, {
        "filer_declared": name,
        "affiliation_declared": (filer.get("affiliation") or "").strip(),
        "date_declared": date,
        "rows_in_table": len(expected),
        "rows_filled": len(filled),
        "no_view": sum(1 for r in rows if r.get("your_verdict") == "no view"),
        "disagreements": disagreements,
        "verdicts": {v: sum(1 for r in rows if r.get("your_verdict") == v) for v in ALLOWED},
    }


def filed_text(sheet):
    return json.dumps(sheet, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def already(digest):
    if not os.path.exists(LEDGER):
        return False
    for line in open(LEDGER, encoding="utf-8"):
        if not line.strip():
            continue
        try:
            if json.loads(line).get("sha256") == digest:
                return True
        except ValueError:
            continue
    return False


def file_one(path, dry_run=False):
    raw = open(path, "rb").read()
    if len(raw) > MAX_BYTES:
        raise ValueError("file is %d bytes, over the %d limit" % (len(raw), MAX_BYTES))
    try:
        sheet = json.loads(raw.decode("utf-8"))
    except ValueError as e:
        raise ValueError("not JSON: %s" % e)

    expected = table_rows()
    kind, detail = inspect(sheet, expected)
    digest = hashlib.sha256(filed_text(sheet)).hexdigest()
    line = {
        "sha256": digest,
        "rows_filled": detail["rows_filled"],
        "classification": kind,
        "disagreements": detail["disagreements"],
        "filer_declared": detail["filer_declared"],
        "affiliation_declared": detail["affiliation_declared"],
        "date_declared": detail["date_declared"],
        "verdicts": detail["verdicts"],
        "proves": "that this content was submitted to this repository, with this digest, on the date of filing",
        "does_not_prove": ["that the filer exists", "that the filer is independent of this project",
                           "that any filed verdict is right", "that anyone read it"],
    }
    if already(digest):
        print("already filed: %s" % digest[:12])
        return 0
    if dry_run:
        print("dry run, not written: %s -> %s" % (digest[:12], kind))
        return 0
    with open(LEDGER, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(line, ensure_ascii=False, sort_keys=True) + "\n")
    print("%s -> %s" % (digest[:12], kind))
    for d in detail["disagreements"]:
        print("  disagreement  " + d)
    print("filed. This records that you said it; it does not record that we checked it.")
    return 0


def selftest():
    expected = table_rows()
    good = {"filer": {"name": "someone", "affiliation": "an organisation", "date": "2026-12-01"},
            "rows": [{"row": i, "our_verdict": "covered", "your_verdict": "covered"} for i in expected]}
    good["rows"][0]["your_verdict"] = "absent"
    bad = []

    kind, detail = inspect(good, expected)
    if "1 of" not in kind or len(detail["disagreements"]) != 1:
        bad.append("a single disagreement was not counted")

    try:
        inspect({"filer": {"name": "x", "date": "2026-12-01"}, "rows": []}, expected)
        bad.append("an empty row list was accepted")
    except ValueError:
        pass

    try:
        s = json.loads(json.dumps(good)); s["rows"][0]["your_verdict"] = "passes"
        inspect(s, expected); bad.append("an unknown verdict was accepted")
    except ValueError:
        pass

    try:
        s = json.loads(json.dumps(good))
        for r in s["rows"]:
            r["your_verdict"] = None
        inspect(s, expected); bad.append("a wholly unfilled form was accepted")
    except ValueError:
        pass

    try:
        s = json.loads(json.dumps(good)); s["filer"]["name"] = ""
        inspect(s, expected); bad.append("a form with no filer name was accepted")
    except ValueError:
        pass

    try:
        s = json.loads(json.dumps(good)); s["rows"] = s["rows"][:-1]
        inspect(s, expected); bad.append("a form missing a row was accepted")
    except ValueError:
        pass

    # same bytes twice is one line
    d1 = hashlib.sha256(filed_text(good)).hexdigest()
    d2 = hashlib.sha256(filed_text(json.loads(json.dumps(good)))).hexdigest()
    if d1 != d2:
        bad.append("the same content produced two digests")

    for m in bad:
        print("FAIL " + m)
    print("7 checks %s" % ("passed" if not bad else "failed"))
    return 0 if not bad else 1


def main(argv=None):
    argv = argv or sys.argv[1:]
    if "--selftest" in argv:
        return selftest()
    if "--file" not in argv:
        print(__doc__)
        return 2
    path = argv[argv.index("--file") + 1]
    try:
        return file_one(path, dry_run="--dry-run" in argv)
    except ValueError as e:
        print("REFUSED: %s" % e)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
