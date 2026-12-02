"""Numbers that a script owns must not be retyped into prose.

L5 said this in a sentence and it stayed a sentence for a day: `docs/outward.md` still claimed
`54 pages, 39 URLs, 48 commands` while the real surface was `62 / 43 / 52`, and
`docs/delegation.md` still claimed `21 checks` after the checker had grown to 48. Both were
published pages telling strangers how big the thing is.

This guard recomputes the value and greps the pages for it, so the retyped number has to equal the
computed one. It can only cover facts that a command can settle; everything else stays prose and is
labelled as prose.

    python docs/number_check.py            # fact by fact
    python docs/number_check.py --check    # fails on a stale retyped number
    python docs/number_check.py --json
    python docs/number_check.py --selftest

Exit codes: 0 ok, 2 a page disagrees with the computed value, 3 unreadable.
"""
import argparse
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def surface():
    path = os.path.join(ROOT, "outward", "surfaces.json")
    data = json.load(open(path, encoding="utf-8"))
    pages = data.get("pages")
    n_pages = pages.get("count") if isinstance(pages, dict) else len(pages or [])
    def count(v):
        return v.get("count") if isinstance(v, dict) else len(v or [])
    return {"pages": count(pages), "urls": count(data.get("urls")),
            "commands": count(data.get("commands"))}


def checks_of(rel):
    r = subprocess.run([sys.executable, os.path.join(ROOT, rel), "--selftest"],
                       capture_output=True, text=True, timeout=300)
    out = r.stdout
    # Some tools print a one-line summary before the JSON block; start at the first brace.
    start = out.find("{")
    try:
        d = json.loads(out[start:] if start >= 0 else out)
        return len(d.get("checks", {})), d.get("ok")
    except ValueError:
        m = re.search(r"(\d+) checks passed", out)
        return (int(m.group(1)) if m else None), ("passed" in out)


def facts():
    s = surface()
    chain, chain_ok = checks_of("delegation/chain_check.py")
    cards, cards_ok = checks_of("gap-cards/gap_cards.py")
    return [
        {"key": "surface", "value": "%d pages, %d URLs, %d commands" % (s["pages"], s["urls"], s["commands"]),
         "pages": ["docs/outward.md"]},
        {"key": "chain_checks", "value": "%d checks" % chain, "pages": ["docs/delegation.md"],
         "note": "the checker's own self-test count"},
        {"key": "gap_card_checks", "value": "%d checks" % cards,
         "pages": ["README.md", "CONTRIBUTING.md", "docs/coverage.md"]},
    ]


def problems(rows=None):
    out = []
    for f in (rows if rows is not None else facts()):
        if f["value"].startswith("None"):
            out.append("%s: the value could not be computed" % f["key"])
            continue
        for rel in f["pages"]:
            p = os.path.join(ROOT, rel)
            if not os.path.exists(p):
                out.append("%s: page %s does not exist" % (f["key"], rel))
                continue
            text = open(p, encoding="utf-8").read()
            if f["value"] not in text:
                out.append("%s: %s does not contain the computed value %r"
                           % (f["key"], rel, f["value"]))
    return out


def render():
    lines = ["| fact | computed value | must appear in |", "|---|---|---|"]
    for f in facts():
        lines.append("| %s | %s | %s |" % (f["key"], f["value"], ", ".join(f["pages"])))
    lines += ["", "Only facts a command can settle are here. A page that states a number no script "
              "computes is still prose, and prose is not covered by this guard."]
    return "\n".join(lines)


def selftest():
    checks = {}
    checks["the_surface_computes"] = surface()["pages"] > 0
    checks["the_chain_self_test_runs"] = checks_of("delegation/chain_check.py")[1] is True
    checks["the_gap_cards_self_test_runs"] = checks_of("gap-cards/gap_cards.py")[1] is True
    checks["every_shipped_page_is_consistent"] = problems() == []
    sentinel = {"key": "sentinel", "value": "999 pages, 999 URLs, 999 commands",
                "pages": ["docs/outward.md"]}
    checks["a_wrong_number_is_detected"] = bool(problems([sentinel]))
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
    bad = problems()
    if a.json:
        print(json.dumps({"tool": "docs/number_check.py", "facts": facts(),
                          "problems": bad}, ensure_ascii=False, indent=2))
        return 0
    if a.check:
        for b in bad:
            print("FAIL " + b)
        if bad:
            return 2
        print("%d retyped facts agree with the scripts that own them" % len(facts()))
        return 0
    print(render())
    return 0


if __name__ == "__main__":
    sys.exit(main())
