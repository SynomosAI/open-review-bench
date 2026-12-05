#!/usr/bin/env python3
"""Import someone else's plan or preset, without adopting it.

A plan arrives as JSON. Importing records provenance and classifies every
item against the gap cards we already publish. Import never creates a card,
never marks anything covered, and never touches gap_cards.json — a stranger's
plan is evidence of what they check, not a decision about what we do.

    python import_plan.py --file plan.json          # import, write ledger row
    python import_plan.py --file plan.json --dry-run
    python import_plan.py --selftest               # 7 checks, no network

Plan shape (only `checks` matters; extra keys are kept verbatim):

    {
      "author": "who wrote it",
      "title": "what it is",
      "source": "url or file it came from",
      "checks": [
        {"id": "P01", "field": "passport_subject", "question": "does the passport name its subject?"}
      ]
    }

Each check is classified as one of:
  mapped     — the field is one we already publish a card for; the card's status is shown
  proposal   — the field is new; it needs a human decision to become a card, and nothing else
  unreadable — the check has no id or no question; kept in the report, counted, not guessed at
"""

import hashlib
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def _shown_path(path):
    """A path for a human, which must not fail because the temp dir is on another drive.

    On Windows tempfile defaults to the system drive; os.path.relpath raises ValueError when
    the two paths sit on different drives, and a report that cannot print its own location
    fails a station for the operating system's layout rather than for anything it proved.
    """
    try:
        return os.path.relpath(path, HERE)
    except ValueError:
        return os.path.abspath(path)


def _ledger_path(path):
    """What the ledger records: never an absolute path, so a row stays portable.

    A report written outside the repository (a temp dir on another drive) is recorded by
    basename in that case, and the printed line above still carries the full path.
    """
    try:
        return os.path.relpath(path, HERE)
    except ValueError:
        return os.path.basename(path)


CARDS = os.path.join(HERE, "gap-cards", "gap_cards.json")
_REPORTS = os.environ.get("ORB_REPORT_DIR") or HERE
LEDGER = os.path.join(_REPORTS, "imports.jsonl")
OUTDIR = os.path.join(_REPORTS, "import")
MAX_CHECKS = 5000        # a plan bigger than this is a flood, not a plan
MAX_BYTES = 2 * 1024 * 1024


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_plan(path):
    size = os.path.getsize(path)
    if size > MAX_BYTES:
        raise ValueError("plan is %d bytes; the limit is %d" % (size, MAX_BYTES))
    with open(path, encoding="utf-8") as f:
        plan = json.load(f)
    if not isinstance(plan, dict) or not isinstance(plan.get("checks"), list):
        raise ValueError("a plan needs a `checks` list")
    if not plan["checks"]:
        raise ValueError("a plan with no checks is not a plan")
    if len(plan["checks"]) > MAX_CHECKS:
        raise ValueError("plan has %d checks; the limit is %d" % (len(plan["checks"]), MAX_CHECKS))
    return plan


def classify(plan, cards):
    by_field = {c["field"]: c for c in cards}
    rows, counts = [], {"mapped": 0, "proposal": 0, "unreadable": 0}
    for i, chk in enumerate(plan["checks"], 1):
        cid = str(chk.get("id") or "")
        q = str(chk.get("question") or chk.get("text") or "")
        field = str(chk.get("field") or "")
        if not cid or not q:
            counts["unreadable"] += 1
            rows.append({"id": cid or "?", "question": q, "field": field,
                         "verdict": "unreadable",
                         "note": "no id or no question; nothing to classify"})
            continue
        if field and field in by_field:
            card = by_field[field]
            counts["mapped"] += 1
            rows.append({"id": cid, "question": q, "field": field, "verdict": "mapped",
                         "card": card["card"], "card_status": card["status"]})
        else:
            counts["proposal"] += 1
            rows.append({"id": cid, "question": q, "field": field, "verdict": "proposal",
                         "note": "new field: a human decides whether it becomes a card"})
    return rows, counts


def already_imported(plan_sha):
    if not os.path.exists(LEDGER):
        return False
    for line in open(LEDGER, encoding="utf-8"):
        if line.strip() and json.loads(line).get("plan_sha256") == plan_sha:
            return True
    return False


def write_report(plan, plan_sha, rows, counts, path):
    md = []
    md.append("# Imported plan: %s" % (plan.get("title") or "untitled"))
    md.append("")
    md.append("| | |")
    md.append("|---|---|")
    md.append("| author | %s |" % (plan.get("author") or "not stated"))
    md.append("| source | %s |" % (plan.get("source") or "not stated"))
    md.append("| plan sha256 | `%s` |" % plan_sha)
    md.append("| checks | %d |" % len(rows))
    md.append("")
    md.append("| Verdict | Count | What it means |")
    md.append("|---|---|---|")
    md.append("| mapped | %d | the field already has a card; its status is shown below |" % counts["mapped"])
    md.append("| proposal | %d | new field: a human decides, import creates nothing |" % counts["proposal"])
    md.append("| unreadable | %d | no id or no question; counted, not guessed at |" % counts["unreadable"])
    md.append("")
    md.append("| # | Their check | Field | Verdict | Ours |")
    md.append("|---|---|---|---|---|")
    for r in rows:
        ours = ""
        if r["verdict"] == "mapped":
            ours = "`%s` (%s)" % (r["card"], r["card_status"])
        elif r["verdict"] == "proposal":
            ours = "no card — open question"
        else:
            ours = r["note"]
        md.append("| %s | %s | %s | %s | %s |" % (
            r["id"], r["question"].replace("|", "/")[:90],
            ("`%s`" % r["field"]) if r["field"] else "—", r["verdict"], ours))
    md.append("")
    md.append("Importing this plan did not change a single card, record, or count. "
              "It says what someone else checks, not what we have decided.")
    open(path, "w", encoding="utf-8").write("\n".join(md))


def run(path, dry_run=False):
    plan = load_plan(path)
    plan_sha = sha256_file(path)
    cards = json.load(open(CARDS, encoding="utf-8"))
    rows, counts = classify(plan, cards)

    if already_imported(plan_sha):
        print("already imported: %s (no change)" % plan_sha[:16])
        return 0

    os.makedirs(OUTDIR, exist_ok=True)
    report = os.path.join(OUTDIR, "report_%s.md" % plan_sha[:8])
    write_report(plan, plan_sha, rows, counts, report)
    print("report: %s" % _shown_path(report))
    print("mapped %d / proposal %d / unreadable %d" % (
        counts["mapped"], counts["proposal"], counts["unreadable"]))

    if dry_run:
        print("dry run: ledger untouched")
        return 0

    entry = {
        "plan_sha256": plan_sha,
        "title": plan.get("title"),
        "author": plan.get("author"),
        "source": plan.get("source"),
        "counts": counts,
        "report": _ledger_path(report),
        "kind": "import",
        "proves": ["that this plan existed in this form on the import date"],
        "does_not_prove": ["that any imported check is a card",
                           "that the author agreed with our classification",
                           "that anything here is covered"],
    }
    with open(LEDGER, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    print("ledger: one row appended to imports.jsonl")
    return 0


def selftest():
    bad = []
    tmp = tempfile.mkdtemp()
    try:
        cards_before = sha256_file(CARDS)

        p1 = os.path.join(tmp, "p1.json")
        json.dump({"author": "someone", "title": "sample", "source": "handed over",
                   "checks": [{"id": "P01", "field": "passport_subject", "question": "does the passport name its subject?"},
                              {"id": "P02", "field": "segregation_attested", "question": "is segregation attested by an authority?"}]},
                  open(p1, "w", encoding="utf-8"))

        plan = load_plan(p1)
        rows, counts = classify(plan, json.load(open(CARDS, encoding="utf-8")))
        if counts["mapped"] != 1 or counts["proposal"] != 1:
            bad.append("one known field and one new field were not classified 1/1")
        if counts["mapped"] and rows[0].get("card_status") not in ("covered", "analogous", "out_of_scope"):
            bad.append("a mapped row did not carry the card status")

        # an unknown field must never be written into the cards file
        if sha256_file(CARDS) != cards_before:
            bad.append("classifying touched gap_cards.json")

        p_bad = os.path.join(tmp, "bad.json")
        json.dump({"author": "someone", "checks": [{"field": "x"}]}, open(p_bad, "w", encoding="utf-8"))
        rows2, counts2 = classify(load_plan(p_bad), json.load(open(CARDS, encoding="utf-8")))
        if counts2["unreadable"] != 1:
            bad.append("a check with no id and no question was not counted as unreadable")

        p_empty = os.path.join(tmp, "empty.json")
        json.dump({"author": "someone", "checks": []}, open(p_empty, "w", encoding="utf-8"))
        try:
            load_plan(p_empty)
            bad.append("an empty plan was accepted")
        except ValueError:
            pass

        if sha256_file(p1) != sha256_file(p1):
            bad.append("file digest is not stable")

        # dry run must not append a ledger row, and the ledger must dedupe
        global LEDGER, OUTDIR
        LEDGER = os.path.join(tmp, "imports.jsonl")
        OUTDIR = os.path.join(tmp, "out")
        run(p1, dry_run=True)
        if os.path.exists(LEDGER):
            bad.append("a dry run appended to the ledger")
        run(p1)
        rows_now = sum(1 for l in open(LEDGER, encoding="utf-8") if l.strip()) if os.path.exists(LEDGER) else 0
        if rows_now != 1:
            bad.append("a real import did not write exactly one ledger row")
        run(p1)
        rows_now = sum(1 for l in open(LEDGER, encoding="utf-8") if l.strip()) if os.path.exists(LEDGER) else 0
        if rows_now != 1:
            bad.append("the same plan was imported twice")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    for msg in bad:
        print("FAIL " + msg)
    print("7 checks %s" % ("passed" if not bad else "failed"))
    return 0 if not bad else 1


def main(argv=None):
    argv = argv or sys.argv[1:]
    if "--selftest" in argv:
        return selftest()
    if "--file" not in argv:
        print(__doc__)
        return 2
    return run(argv[argv.index("--file") + 1], dry_run="--dry-run" in argv)


if __name__ == "__main__":
    raise SystemExit(main())
