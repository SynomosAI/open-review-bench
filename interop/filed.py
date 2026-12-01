#!/usr/bin/env python3
"""The filing channel: one line per person who checked something here and said so.

`interop/filed.jsonl` is a plain JSON-lines file. Anyone can append a line by
opening a pull request. Nothing in it is a score, and nothing in it is ours to
award. The file is currently empty, and the checker says so out loud rather than
printing a reassuring zero.

    python interop/filed.py --check      # validate every line, and say how many are by others
    python interop/filed.py --template   # print one empty line to fill in
    python interop/filed.py --selftest    # 7 checks, including lines that must fail

Exit code: 0 when every line is well formed, 2 when at least one is not, 3 when
the file cannot be read as JSON lines. An empty file is well formed (exit 0) and
prints the honest reading: nobody outside this repository has filed anything.
"""

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FILED = os.path.join(HERE, "filed.jsonl")

CLAIMS = ["confirmed", "contradicted", "partial", "inconclusive"]
# "none" is the only value that may be counted as a reader from outside.
RELATIONS = ["none", "contributor", "reader", "declined"]
KINDS = ["upstream", "card", "conformance", "suite"]
ID_RE = re.compile(r"^F-[0-9]{4}$")
DATE_RE = re.compile(r"^20[0-9]{2}-[0-9]{2}-[0-9]{2}$")


def _load(path, default):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return default


def known_assets():
    """Every identifier a filing is allowed to point at, taken from the repo itself."""
    out = {}
    upstream = _load(os.path.join(HERE, "upstream-tests.json"), {})
    for n, row in enumerate(upstream.get("assets", []), 1):
        if "asset" in row:
            out[("upstream", "U-%02d" % n)] = row.get("asset", "")
    conf = _load(os.path.join(HERE, "conformance.json"), {"sources": {}})
    for key, row in conf.get("sources", {}).items():
        out[("conformance", key)] = row.get("title", "")
    cards = _load(os.path.join(ROOT, "gap-cards", "gap_cards.json"), [])
    if isinstance(cards, dict):
        cards = cards.get("cards", [])
    for card in cards:
        key = card.get("card") or card.get("id")
        if key:
            out[("card", key)] = card.get("field", "")
    out[("suite", "TP-DEL-01")] = "delegation suite"
    out[("suite", "TP-DEL-02")] = "delegation suite"
    out[("suite", "TP-DEL-03")] = "delegation suite"
    out[("suite", "TP-DEL-04")] = "delegation suite"
    return out


def check_line(row, assets, seen):
    problems = []
    for key in ("id", "filed_at", "filed_by", "relationship", "asset_kind", "asset_id",
                "claim", "evidence_url", "evidence_note", "note"):
        if key not in row:
            problems.append("missing `%s`" % key)
    if problems:
        return problems
    if not ID_RE.match(str(row["id"])):
        problems.append("`id` must look like F-0001")
    if row["id"] in seen:
        problems.append("`id` %s is used twice" % row["id"])
    if not DATE_RE.match(str(row["filed_at"])):
        problems.append("`filed_at` must be a date, YYYY-MM-DD")
    if row["relationship"] not in RELATIONS:
        problems.append("`relationship` must be one of %s" % "/".join(RELATIONS))
    if row["asset_kind"] not in KINDS:
        problems.append("`asset_kind` must be one of %s" % "/".join(KINDS))
    key = (row["asset_kind"], row["asset_id"])
    if key not in assets:
        problems.append("`asset_id` %r is not an identifier this repository publishes" % row["asset_id"])
    if row["claim"] not in CLAIMS:
        problems.append("`claim` must be one of %s" % "/".join(CLAIMS))
    if not str(row["evidence_url"]).startswith("https://"):
        problems.append("`evidence_url` must be https, so a reader can go there")
    if len(str(row["evidence_note"]).strip()) < 12:
        problems.append("`evidence_note` must say what the evidence shows, not link to it")
    if re.search(r"\b(certified|endorsed|approved|first ever)\b", str(row["note"]), re.I):
        problems.append("`note` uses a word this bench does not use (certified/endorsed/approved/first ever)")
    return problems


def read_filings(path):
    if not os.path.exists(path):
        return [], []
    text = open(path, encoding="utf-8").read()
    rows, bad = [], []
    for i, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except Exception as exc:
            bad.append("line %d is not JSON: %s" % (i, exc))
    return rows, bad


def check(path=FILED, quiet=False):
    rows, bad = read_filings(path)
    assets = known_assets()
    seen = set()
    problems = list(bad)
    for n, row in enumerate(rows, 1):
        label = "line %d" % n
        for msg in check_line(row, assets, seen):
            problems.append("%s: %s" % (label, msg))
        seen.add(row.get("id"))
    others = [r for r in rows if r.get("relationship") == "none"]
    ours = len(rows) - len(others)
    if not quiet:
        print("%d filing(s): %d by people with no connection to this repository, %d with one."
              % (len(rows), len(others), ours))
        if not rows:
            print("Empty is the honest reading: nobody outside this repository has filed anything.")
            print("This channel being ready is not the channel having been used.")
        for msg in problems:
            print("FAIL " + msg)
        print("%d problems" % len(problems))
    return (0 if not problems else 2), problems


TEMPLATE = {
    "id": "F-0001",
    "filed_at": "YYYY-MM-DD",
    "filed_by": "a handle, not an address",
    "relationship": "none",
    "asset_kind": "suite",
    "asset_id": "TP-DEL-02",
    "claim": "contradicted",
    "evidence_url": "https://...",
    "evidence_note": "what you ran, and what it printed",
    "note": "what you want the maintainers to change; this is not a verdict",
}


def selftest():
    import tempfile
    assets = known_assets()
    good = dict(TEMPLATE, filed_at="2026-12-01", evidence_note="ran the command, it exited 2 on a clean chain",
                note="please look at the second hop", evidence_url="https://example.org/x")
    bad = []
    if check_line(good, assets, set()):
        bad.append("a well-formed line was rejected: %s" % check_line(good, assets, set()))

    for label, mutate in [
        ("an unknown asset", lambda r: r.update(asset_id="TP-DEL-99")),
        ("a claim that is not a claim", lambda r: r.update(claim="verified")),
        ("evidence that is not https", lambda r: r.update(evidence_url="http://example.org")),
        ("a missing relationship", lambda r: r.pop("relationship")),
        ("a note that certifies something", lambda r: r.update(note="this is certified")),
        ("an undated filing", lambda r: r.update(filed_at="someday")),
    ]:
        row = dict(good)
        mutate(row)
        if not check_line(row, assets, set()):
            bad.append("%s passed" % label)

    if not check_line(good, assets, {"F-0001"}):
        bad.append("a duplicate id passed")

    tmp = os.path.join(tempfile.mkdtemp(), "filed.jsonl")
    open(tmp, "w", encoding="utf-8").write("not json\n")
    if check(tmp, quiet=True)[0] != 2:
        bad.append("a file that is not JSON lines passed")

    open(tmp, "w", encoding="utf-8").write("")
    rc, _ = check(tmp, quiet=True)
    if rc != 0:
        bad.append("an empty file was treated as an error instead of as an empty channel")

    for msg in bad:
        print("FAIL " + msg)
    print("7 checks %s" % ("passed" if not bad else "failed"))
    return 0 if not bad else 1


def main(argv=None):
    argv = argv or sys.argv[1:]
    if "--selftest" in argv:
        return selftest()
    if "--template" in argv:
        print(json.dumps(TEMPLATE, ensure_ascii=False, indent=1))
        return 0
    if "--check" in argv or not argv:
        return check()[0]
    print(__doc__)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
