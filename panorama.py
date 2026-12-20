#!/usr/bin/env python3
"""Keep the numbers in PANORAMA.md true, and keep the front page to one page.

The panorama is the only page a newcomer should need. Its counts are computed
from the repository, between `<!-- counts:start -->` and `<!-- counts:end -->`,
so the page cannot quietly describe a repository that no longer exists.

Since 2026-12-03 the directories the counts skip are a declared list
(`panorama/ignored.json`), not a prefix rule. Before that, `panorama.py` skipped
every directory whose name began with an underscore, so moving a file into
`_local/` removed it from the numbers with nothing complaining - attack g6 in
`gaming/vectors.json`. Now:

  an underscore directory that is not declared  -> failure, named
  a declared directory that no longer exists    -> failure, named
  a declared directory with no reason           -> failure, named

    python panorama.py           # refresh the numbers
    python panorama.py --check   # fail if the page is out of date or the list is wrong
"""

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# version control and bytecode caches are not content: skipped by the walk itself, not by a declaration.
# `__pycache__` starts with an underscore, so without this line the hidden-directory rule fires on
# something CI creates by itself (found in run 777, step 39).
ALWAYS_SKIP = {".git", "__pycache__"}
PAGE = os.path.join(HERE, "PANORAMA.md")
LIST = os.path.join(HERE, "panorama", "ignored.json")


def ignored():
    """The declared skip list: {relative path: entry}."""
    data = json.load(open(LIST, encoding="utf-8"))
    out = {}
    for row in data["dirs"]:
        if not str(row.get("why", "")).strip():
            raise SystemExit("panorama/ignored.json: %r is declared without a reason" % row.get("path"))
        if "in_clone" not in row:
            raise SystemExit("panorama/ignored.json: %r does not say whether it exists in a fresh checkout "
                             "(in_clone true or false)" % row.get("path"))
        out[row["path"].strip("/")] = row
    return out


def _walk(suffix, skip):
    """Count files ending in `suffix`, descending only through declared directories."""
    n = 0
    for base, dirs, files in os.walk(HERE):
        rel = os.path.relpath(base, HERE).replace("\\", "/")
        rel = "" if rel == "." else rel + "/"
        keep = []
        for d in dirs:
            path = rel + d
            if path in skip or d in ALWAYS_SKIP:
                continue
            keep.append(d)
        dirs[:] = keep
        n += sum(1 for f in files if f.endswith(suffix))
    return n


def problems():
    """Directories that are hidden without a declaration, or declared and gone."""
    skip = ignored()
    found = []
    for base, dirs, _files in os.walk(HERE):
        rel = os.path.relpath(base, HERE).replace("\\", "/")
        rel = "" if rel == "." else rel + "/"
        for d in dirs:
            path = (rel + d).strip("/")
            if d.startswith("_") and path not in skip and d not in ALWAYS_SKIP:
                found.append(("hidden", path))
        dirs[:] = [d for d in dirs if (rel + d).strip("/") not in skip and d not in ALWAYS_SKIP]
    for path, row in skip.items():
        if row["in_clone"] and not os.path.isdir(os.path.join(HERE, path.replace("/", os.sep))):
            found.append(("stale", path))
    return sorted(found)


def count_py():
    return _walk(".py", ignored())


def count_md():
    return _walk(".md", ignored())


def numbers():
    cards = json.load(open(os.path.join(HERE, "gap-cards", "gap_cards.json"), encoding="utf-8"))
    twins = json.load(open(os.path.join(HERE, "gap-cards", "twins.json"), encoding="utf-8"))["pairs"]
    rows = [json.loads(l) for l in open(os.path.join(HERE, "records", "all.jsonl"), encoding="utf-8") if l.strip()]
    conf = json.load(open(os.path.join(HERE, "interop", "conformance.json"), encoding="utf-8"))
    verdicts = {v: sum(1 for r in conf["rows"] if r["verdict"] == v) for v in ("covered", "analogous", "absent")}
    filed = 0
    p = os.path.join(HERE, "interop", "filed.jsonl")
    if os.path.exists(p):
        filed = sum(1 for l in open(p, encoding="utf-8") if l.strip())
    # Count the station calls, not the function definitions: one station function
    # (s_lifecycle) is registered under two names, so "def s_" and "station()"
    # only happen to agree.  The same reader that preflight uses separates the
    # all-mode registrations from the --ci ones; 74 defined is not 74 answered.
    import preflight
    stations, _opaque = preflight.declared(preflight.HERE / "acceptance.py")
    acc, acc_ci = len(stations), sum(1 for _name, _line, local_only in stations if not local_only)
    rm = json.load(open(os.path.join(HERE, "roles", "role-map.json"), encoding="utf-8"))
    th = {k: 0 for k in ("phase", "no-trust", "unit-of-interop", "none")}
    for c in cards:
        k = c.get("theory", "none")
        th[k] = th.get(k, 0) + 1
    return {
        "scripts": count_py(),
        "pages": count_md(),
        "cards": len(cards),
        "twins": len(twins),
        "records": len(rows),
        "rows_total": len(conf["rows"]),
        "covered": verdicts["covered"], "analogous": verdicts["analogous"], "absent": verdicts["absent"],
        "filings": filed,
        "acceptance": str(acc) if acc else "not defined",
        "acceptance_ci": str(acc_ci) if acc else "not defined",
        "contributions": len(rm["contributions"]),
        "assigned": sum(1 for c in rm["contributions"] if c["owner"] != "unassigned"),
        "th_phase": th["phase"], "th_notrust": th["no-trust"], "th_unit": th["unit-of-interop"],
        "th_none": th["none"], "th_linked": len(cards) - th["none"],
        "declared_skips": len(ignored()),
    }


BLOCK = """<!-- counts:start -->
| thing | count |
| --- | --- |
| python scripts in the repository | {scripts} |
| markdown pages | {pages} |
| gap cards, each with a lookalike pair | {cards} / {twins} pairs |
| sealed records | {records} |
| rows in the interoperability table | {rows_total} ({covered} covered, {analogous} analogous, {absent} absent) |
| outside filings (someone who is not us) | **{filings}** |
| acceptance stations registered (all modes) | {acceptance} — `--ci` runs {acceptance_ci}; `pinned theory texts` is local-only |
| cards that illustrate a claim on the theory page | {th_linked} of {cards} ({th_phase} on §1 phase, {th_notrust} on §2 no-trust, {th_unit} on §3 unit-of-interop; {th_none} on no claim) |
| contribution packages, assigned | {contributions}, {assigned} assigned |
| directories the counts skip, declared with reasons in `panorama/ignored.json` | {declared_skips} |
<!-- counts:end -->"""


def render(text):
    body = BLOCK.format(**numbers())
    return re.sub(r"<!-- counts:start -->.*?<!-- counts:end -->", lambda m: body, text, flags=re.S)


def main(argv=None):
    argv = argv or sys.argv[1:]
    for kind, path in problems():
        print("FAIL %s directory: %s" % (kind, path))
    if problems():
        print("a directory is hidden without a declaration, or declared and missing; "
              "fix panorama/ignored.json rather than the rule")
        return 2
    text = open(PAGE, encoding="utf-8").read()
    new = render(text)
    if "--check" in argv:
        if new != text:
            print("FAIL PANORAMA.md numbers are out of date; run python panorama.py")
            n = numbers()
            print("here: " + ", ".join("%s=%s" % (k, v) for k, v in sorted(n.items())))
            old_lines = text.splitlines()
            new_lines = new.splitlines()
            for a, b in zip(old_lines, new_lines):
                if a != b:
                    print("page: " + a.strip())
                    print("repo: " + b.strip())
            return 1
        print("panorama numbers are current")
        return 0
    open(PAGE, "w", encoding="utf-8", newline="\n").write(new)
    print("panorama refreshed: %d scripts, %d pages, %d filings" % (
        numbers()["scripts"], numbers()["pages"], numbers()["filings"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
