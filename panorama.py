#!/usr/bin/env python3
"""Keep the numbers in PANORAMA.md true, and keep the front page to one page.

The panorama is the only page a newcomer should need. Its counts are computed
from the repository, between `<!-- counts:start -->` and `<!-- counts:end -->`,
so the page cannot quietly describe a repository that no longer exists.

    python panorama.py           # refresh the numbers
    python panorama.py --check   # fail if the page is out of date
"""

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(HERE, "PANORAMA.md")


def count_py():
    n = 0
    for base, dirs, files in os.walk(HERE):
        dirs[:] = [d for d in dirs if not d.startswith(("_", ".")) and d not in ("out", "out_nine", "imports", "uc30")]
        n += sum(1 for f in files if f.endswith(".py"))
    return n


def count_md():
    n = 0
    for base, dirs, files in os.walk(HERE):
        dirs[:] = [d for d in dirs if not d.startswith(("_", ".")) and d not in ("out", "out_nine", "imports", "fixtures")]
        n += sum(1 for f in files if f.endswith(".md"))
    return n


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
    # 站数从 acceptance.py 自己数出来，不看上一次运行的报告：报告会被任何一次本地重跑改写，
    # 而首页描述的是「这个仓里定义了多少站」，这件事在每份副本里都一样。
    acc = len(re.findall(r"^def s_[a-z0-9_]+\(", open(os.path.join(HERE, "acceptance.py"), encoding="utf-8").read(), re.M))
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
        "contributions": len(rm["contributions"]),
        "assigned": sum(1 for c in rm["contributions"] if c["owner"] != "unassigned"),
        "th_phase": th["phase"], "th_notrust": th["no-trust"], "th_unit": th["unit-of-interop"],
        "th_none": th["none"], "th_linked": len(cards) - th["none"],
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
| acceptance stations defined (last run: `acceptance_report.md`) | {acceptance} |
| cards that illustrate a claim on the theory page | {th_linked} of {cards} ({th_phase} on §1 phase, {th_notrust} on §2 no-trust, {th_unit} on §3 unit-of-interop; {th_none} on no claim) |
| contribution packages, assigned | {contributions}, {assigned} assigned |
<!-- counts:end -->"""


def render(text):
    body = BLOCK.format(**numbers())
    return re.sub(r"<!-- counts:start -->.*?<!-- counts:end -->", lambda m: body, text, flags=re.S)


def main(argv=None):
    argv = argv or sys.argv[1:]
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
