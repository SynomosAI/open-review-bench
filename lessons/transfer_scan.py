"""Does a lesson stay learned, or only stay written down?

`lessons/lessons.json` records what went wrong. This scans the tree for the patterns those lessons
describe, so that "we learned this" is tested rather than assumed - the way L6 was found: the same
string-date comparison, twenty days after the lesson naming it.

Three outcomes are possible for each lesson and all three are printed, because a scanner that only
reports success is a scanner nobody should believe:

  no instance found      the pattern was searched for and is absent;
  instance found         the pattern is present, with file and line;
  not mechanically scannable  the lesson is about something a regex cannot see (whether two
                              renderings of one finding agree, whether validation is per type).
                              Those are listed as unscanned rather than marked clean.

    python lessons/transfer_scan.py            # per-lesson table
    python lessons/transfer_scan.py --check    # fails if a scannable lesson has an instance
    python lessons/transfer_scan.py --json
    python lessons/transfer_scan.py --selftest

Exit codes: 0 ok, 2 an instance of a known defect is present, 3 unreadable.
"""
import argparse
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SKIP_DIRS = ("_local", "_remote", ".git", ".skills", "__pycache__")

# Each scanner is a name, a pattern, and what it is looking for. Ordered from mechanical to soft.
DATE_TEXT = re.compile(r'(str\([^)]*(?:date|_on|expires|checked)[^)]*\)\s*[<>]'
                       r'|(?:date|_on|expires|checked_on)\s*[<>]=?\s*"20\d\d-[\d-]+")')
MULTI_RENDER = re.compile(r'def (?:render|as_json)\(')
PROSE_NUMBER = re.compile(r'\b(?:[0-9]{1,3}\s+(?:pages|scripts|steps|commands|checks|urls|pairs|outcomes))\b')
PER_FIELD = re.compile(r'if\s+\w+\.get\("(?:max_depth|budget|depth)"\)')


def py_files():
    out = []
    for p in glob.glob(os.path.join(ROOT, "**", "*.py"), recursive=True):
        rel = os.path.relpath(p, ROOT).replace("\\", "/")
        if any(part in rel.split("/") for part in SKIP_DIRS):
            continue
        out.append(rel)
    return sorted(out)


def md_files():
    out = []
    for p in glob.glob(os.path.join(ROOT, "**", "*.md"), recursive=True):
        rel = os.path.relpath(p, ROOT).replace("\\", "/")
        if any(part in rel.split("/") for part in SKIP_DIRS):
            continue
        out.append(rel)
    return sorted(out)


def hits(rel, pattern):
    found = []
    try:
        text = open(os.path.join(ROOT, rel), encoding="utf-8", errors="ignore").read()
    except OSError:
        return found
    for n, line in enumerate(text.split("\n"), 1):
        if pattern.search(line) and not line.strip().startswith("#"):
            found.append({"file": rel, "line": n, "text": line.strip()[:120]})
    return found


def scan():
    files = py_files()
    # L1 and L6 are the same pattern, deliberately: L6 exists because L1 did not transfer.
    l1 = [h for f in files for h in hits(f, DATE_TEXT) if f != "lessons/transfer_scan.py"]
    # L3: two renderings of one finding is only a defect if they are computed separately; a regex
    # cannot tell. It reports the places that would need a human look.
    l3_suspects = [f for f in files if MULTI_RENDER.search(
        open(os.path.join(ROOT, f), encoding="utf-8", errors="ignore").read())]
    # L5: a number in prose that code owns. Whether a given number is stale is not decidable by a
    # regex, so this lists every place a counted noun follows digits and says plainly that a reader
    # has to judge. Filtering by "page is generated" was tried and dropped: surfaces.json lists the
    # public pages, not the generated ones, so the filter silently emptied the check.
    l5 = []
    for f in md_files():
        for h in hits(f, PROSE_NUMBER):
            h["why"] = "a counted noun in prose; a reader decides whether a script owns this value"
            l5.append(h)
    rows = [
        {"lesson": "L1", "subject": "dates compared as text, not as parsed values",
         "method": "regex for a str() comparison or a literal date compared with < >",
         "status": "instance found" if l1 else "no instance found",
         "instances": l1},
        {"lesson": "L2", "subject": "free text compared without normalising it first",
         "method": "no mechanical test: whether a field needs normalising depends on what it means",
         "status": "not mechanically scannable", "instances": []},
        {"lesson": "L3", "subject": "two renderings of one finding that can drift apart",
         "method": "lists files that define both render() and as_json(); agreement needs reading",
         "status": "needs a human look" if l3_suspects else "no instance found",
         "instances": [{"file": f} for f in l3_suspects]},
        {"lesson": "L4", "subject": "the same field validated twice, by two different rules",
         "method": "no mechanical test: per-type validation is a design property, not a pattern",
         "status": "not mechanically scannable", "instances": []},
        {"lesson": "L5", "subject": "a hand-written number where a script owns the value",
         "method": "digits followed by a counted noun, listed as candidates; staleness needs a reader",
         "status": "needs a human look" if l5 else "no instance found",
         "instances": l5[:12]},
        {"lesson": "L6", "subject": "a lesson recorded but not applied elsewhere",
         "method": "same pattern as L1, scanned across all scripts; non-zero means the lesson did not transfer",
         "status": "instance found" if l1 else "no instance found",
         "instances": l1},
    ]
    return {"checked_on": "2026-12-02", "scripts_scanned": len(files),
            "pages_scanned": len(md_files()), "rows": rows}


def problems(result):
    out = []
    for r in result["rows"]:
        if r["status"] == "instance found":
            for i in r["instances"][:3]:
                out.append("%s: %s:%s %s" % (r["lesson"], i.get("file"), i.get("line"),
                                            (i.get("text") or "")[:70]))
    return out


def render(result):
    lines = ["| lesson | what it warns about | method | result |", "|---|---|---|---|"]
    for r in result["rows"]:
        lines.append("| %s | %s | %s | %s |" % (r["lesson"], r["subject"], r["method"], r["status"]))
    n = len(result["rows"])
    unclean = [r["lesson"] for r in result["rows"] if r["status"] == "instance found"]
    soft = [r["lesson"] for r in result["rows"] if r["status"] in ("not mechanically scannable",
                                                                  "needs a human look")]
    lines += ["", "%d lessons, %d scanned mechanically and clean, %d with an instance (%s); "
              "%d unscanned or needing a reader (%s)"
              % (n, n - len(unclean) - len(soft), len(unclean), ", ".join(unclean) or "none",
                 len(soft), ", ".join(soft) or "none")]
    return "\n".join(lines)


def selftest():
    checks = {}
    checks["the_tree_is_scanned"] = scan()["scripts_scanned"] > 30
    checks["a_date_text_comparison_is_detected"] = bool(DATE_TEXT.search('str(r["x_on"]) < "2026-06-01"'))
    checks["a_parsed_comparison_is_not_detected"] = not DATE_TEXT.search("d = date.fromisoformat(s)\nif d < start:")
    checks["a_prose_number_is_detected"] = bool(PROSE_NUMBER.search("60 pages, 43 urls, 51 commands"))
    checks["a_written_number_command_is_ignored"] = not PROSE_NUMBER.search("python acceptance.py")
    checks["every_lesson_has_a_row"] = len(scan()["rows"]) == 6
    checks["two_lessons_are_declared_unscannable"] = len(
        [r for r in scan()["rows"] if r["status"] == "not mechanically scannable"]) == 2
    checks["nothing_known_to_be_broken_is_shipped"] = problems(scan()) == []
    good = all(checks.values())
    print(json.dumps({"ok": good, "checks": checks}, ensure_ascii=False, indent=2))
    return 0 if good else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    result = scan()
    if a.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    bad = problems(result)
    if a.check:
        for b in bad:
            print("FAIL " + b)
        if bad:
            return 2
        rows = result["rows"]
        print("%d lessons scanned over %d scripts: %d clean, %d unscannable or needing a reader, "
              "0 instances of a known defect"
              % (len(rows), result["scripts_scanned"],
                 len([r for r in rows if r["status"] == "no instance found"]),
                 len([r for r in rows if r["status"] in ("not mechanically scannable",
                                                        "needs a human look")])))
        return 0
    print(render(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
