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


def self_test_of(rel):
    """The self-test output of a tool, parsed. Some tools print a summary line before the JSON."""
    r = subprocess.run([sys.executable, os.path.join(ROOT, rel), "--selftest"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    out = r.stdout
    start = out.find("{")
    try:
        return json.loads(out[start:] if start >= 0 else out)
    except ValueError:
        return None


def checks_of(rel):
    d = self_test_of(rel)
    if d is None:
        r = subprocess.run([sys.executable, os.path.join(ROOT, rel), "--selftest"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
        m = re.search(r"(\d+) checks passed", r.stdout)
        return (int(m.group(1)) if m else None), ("passed" in r.stdout)
    return len(d.get("checks", {})), d.get("ok")


def gap_cards():
    """How many cards, and how the 19 UC30 fields split. Both numbers live in prose on five pages,
    which is the family of defect L5 named: a number retyped until it is wrong."""
    d = self_test_of("gap-cards/gap_cards.py") or {}
    c = d.get("counts") or {}
    n = sum(v for v in c.values()) if c else None
    return n, c.get("covered"), c.get("analogous"), c.get("undecidable")


def facts():
    s = surface()
    chain, chain_ok = checks_of("delegation/chain_check.py")
    cards, cards_ok = checks_of("gap-cards/gap_cards.py")
    n, cov, ana, und = gap_cards()
    return [
        {"key": "surface", "value": "%d pages, %d URLs, %d commands" % (s["pages"], s["urls"], s["commands"]),
         "pages": ["docs/outward.md"]},
        {"key": "chain_checks", "value": "%d checks" % chain, "pages": ["docs/delegation.md"],
         "note": "the checker's own self-test count"},
        {"key": "gap_card_checks", "value": "%d checks" % cards,
         "pages": ["README.md", "CONTRIBUTING.md", "docs/coverage.md"]},
        {"key": "chain_checks_zh", "value": "%d \u9879" % chain,
         "pages": ["docs/delegation.zh-CN.md"]},
        {"key": "gap_card_checks_zh", "value": "%d \u9879\u81ea\u68c0" % cards,
         "pages": ["README.md"]},
        {"key": "gap_cards_readme", "value": "%s gap cards" % n, "pages": ["README.md"]},
        {"key": "gap_cards_short", "value": "%s cards" % n,
         "pages": ["CONTRIBUTING.md", "docs/coverage.md"]},
        # Four published pages counted the cards in their own words and the guard did not read them:
        # TRY.md told a stranger "one of the 21 gaps" for as long as the table held 23, and FORMATS.md,
        # docs/security.md and docs/formats-standard.md said 21 too. Each wording is its own retyping.
        {"key": "gap_cards_try", "value": "%s gaps" % n, "pages": ["TRY.md"]},
        {"key": "gap_cards_formats", "value": "%s gap cards" % n, "pages": ["FORMATS.md"]},
        {"key": "gap_cards_security", "value": "the %s gap cards" % n, "pages": ["docs/security.md"]},
        {"key": "gap_cards_zh_readme", "value": "卡共 %s 张" % n, "pages": ["README.zh-CN.md"]},
        # The Chinese entry page said "19 个缺口" while the table held 23, and no fact read that page.
        {"key": "gap_cards_try_zh", "value": "%s 个缺口" % n, "pages": ["TRY.zh-CN.md"]},
        {"key": "gap_split_zh_readme", "value": "覆盖 %s / 同构 %s / 判不了 %s" % (cov, ana, und),
         "pages": ["README.zh-CN.md"]},
        {"key": "gap_cards_standard", "value": "the %s cards" % n,
         "pages": ["docs/formats-standard.md"]},
        {"key": "gap_cards_zh", "value": "%s 张缺口卡" % n, "pages": ["README.md"]},
        {"key": "gap_split", "value": "%s covered / %s analogous / %s undecidable" % (cov, ana, und),
         "pages": ["README.md"]},
        {"key": "gap_split_zh", "value": "覆盖 %s / 同构 %s / 判不了 %s" % (cov, ana, und),
         "pages": ["README.md"]},
        {"key": "gap_split_short", "value": "%s/%s/%s" % (cov, ana, und),
         "pages": ["docs/coverage.md"]},
        # docs/coverage.md states the same three numbers three more ways: a title, a table, a total.
        # Each is a separate retyping, so each gets its own fact.
        {"key": "coverage_title", "value": "%s covered, %s analogous, %s out of scope" % (cov, ana, und),
         "pages": ["docs/coverage.md"]},
        {"key": "coverage_row_covered", "value": "| **covered** | %s |" % cov,
         "pages": ["docs/coverage.md"]},
        {"key": "coverage_row_analogous", "value": "| **analogous** | %s |" % ana,
         "pages": ["docs/coverage.md"]},
        {"key": "coverage_row_scope", "value": "| **out of scope** | %s |" % und,
         "pages": ["docs/coverage.md"]},
        {"key": "coverage_total", "value": "Total: %s." % n,
         "pages": ["docs/coverage.md"]},
    ]


CARD_STATEMENTS = [
    (re.compile(r"(\d+)\s+(?:gap\s+)?cards?\b", re.I)),
    (re.compile(r"(\d+)\s+gaps?\b", re.I)),
    (re.compile(r"(\d+)\s*\u5f20(?:\u7f3a\u53e3\u5361|\u5361)")),
    (re.compile(r"(\d+)\s*\u4e2a\u7f3a\u53e3")),
]

# A sweep over every page finds more than card counts: "13 gap" is the number of gap kinds,
# "1 gap" is a test fixture, "2 cards" is a paragraph about two examples. Each wrong-looking
# statement is excused by hand, with the reason, and the excuse list is printed - so an excuse
# is a visible decision, not a filter that hides the problem.
EXCUSED = {
    ("COMPETITORS.md", "13 gap"): "the number of gap kinds, not the number of cards",
    ("OUTREACH.md", "2 cards"): "a paragraph about two example cards",
    ("acceptance_report.md", "1 gap"): "a station's own fixture count",
    ("acceptance_report.md", "1 gaps"): "a station's own fixture count",
    ("acceptance_history/2026-12-13_49083047855/acceptance_report.md", "1 gap"): "the archived run's own fixture count",
    ("acceptance_history/2026-12-13_49083047855/acceptance_report.md", "1 gaps"): "the archived run's own fixture count",
    ("acceptance_history/2026-12-20_50610311132/acceptance_report.md", "1 gap"): "the archived run's own fixture count",
    ("acceptance_history/2026-12-20_50610311132/acceptance_report.md", "1 gaps"): "the archived run's own fixture count",
    ("acceptance_history/2026-12-20_50650854898/acceptance_report.md", "1 gap"): "the archived run's own fixture count",
    ("acceptance_history/2026-12-20_50650854898/acceptance_report.md", "1 gaps"): "the archived run's own fixture count",
    ("audit/test-results.md", "1 gap"): "a run's own fixture count",
    ("audit/test-results.md", "1 gaps"): "a run's own fixture count",
    ("diagnose/self_diagnosis_report.md", "1 gap"): "a diagnosis fixture",
    ("STATUS.md", "1 gap"): "one open question, not one card",
    ("docs/first-neighbour-run.md", "21 cards"): "a dated record of a run, deliberately left as it was",
    ("docs/first-neighbour-run.zh-CN.md", "21 \u5f20\u5361"): "a dated record of a run, deliberately left as it was",
}


# TRIAL.md is a dated log: it quotes what pages used to say, so every number in it is a quotation by
# construction. Sweeping it finds nothing but its own history. It is named here rather than filtered by
# pattern, and `--sweep` prints the list, so a page cannot quietly join it.
QUOTING_LOGS = {"TRIAL.md"}

# Three pages are written by the checkers themselves, and in them the word gap means "a finding of
# the last run", not "a gap card". Their numbers move every time a station passes or fails, so a
# hand-written excuse per number would be an excuse rewritten every run - and the first version of
# this sweep did exactly that: it read "3 gap(s), 0 of them P0" as a claim about the card table, got
# refused, wrote that refusal into the report, and then found the refusal in the report on the next
# run. A sweep that quotes its own output cannot settle. These pages are named, not pattern-filtered,
# and `--sweep` prints them, so the exemption stays visible.
FINDING_PAGES = {
    "acceptance_report.md",
    "diagnose/self_diagnosis_report.md",
    "diagnose/improvement_backlog.md",
    "audit/test-results.md",
}


def _pages(texts=None):
    if texts is not None:
        return texts
    out = {}
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in (".git", "out", "__pycache__")]
        for fn in files:
            if fn.endswith(".md"):
                p = os.path.join(base, fn)
                out[os.path.relpath(p, ROOT).replace("\\", "/")] = open(p, encoding="utf-8").read()
    return out


def sweep(texts=None):
    """Every page, not a list of pages. Returns (statements, problems, excused_used)."""
    n = len(json.load(open(os.path.join(ROOT, "gap-cards", "gap_cards.json"), encoding="utf-8")))
    seen, bad, used = 0, [], []
    if texts is None:
        for p in sorted(FINDING_PAGES):
            used.append((p, "written by a checker: gap there means a finding of the last run, not a card"))
    for rel, text in sorted(_pages(texts).items()):
        if rel in QUOTING_LOGS or rel in FINDING_PAGES:
            continue
        for pat in CARD_STATEMENTS:
            for m in pat.finditer(text):
                seen += 1
                said = int(m.group(1))
                if said == n:
                    continue
                key = (rel, m.group(0).strip())
                if key in EXCUSED:
                    used.append(key)
                    continue
                bad.append("%s: says %r, the table holds %d" % (rel, m.group(0).strip(), n))
    return seen, bad, used


def problems(rows=None):
    out = []
    for f in (rows if rows is not None else facts()):
        if "None" in str(f["value"]):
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



def scope_problems():
    """Three tools count pages; each counts a slightly different set. The differences are a fact
    worth stating, not an accident: .github templates and the ats markdown twins are outside the
    surface list, and the zh coverage table is not a page it tracks. This checks the differences
    are exactly the declared ones, so a page silently entering or leaving a scope fails here."""
    dec = json.load(open(os.path.join(HERE, "counts.json"), encoding="utf-8"))
    items = json.load(open(os.path.join(ROOT, "outward", "surfaces.json"),
                           encoding="utf-8"))["pages"]["items"]
    import importlib.util
    spec = importlib.util.spec_from_file_location("zc", os.path.join(ROOT, "zh_cover.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    zh = set(os.path.relpath(os.path.abspath(os.path.join(ROOT, x)), ROOT)
               .replace("\\", "/") for x in m.pages())
    a = set(items)
    out = []
    if sorted(a - zh) != sorted(dec["only_in_panorama_and_outward"]):
        out.append("surface minus zh scope is %s, declared %s"
                   % (sorted(a - zh), sorted(dec["only_in_panorama_and_outward"])))
    if sorted(zh - a) != sorted(dec["only_in_panorama"]):
        out.append("zh scope minus surface is %s, declared %s"
                   % (sorted(zh - a), sorted(dec["only_in_panorama"])))
    if not set(dec["only_in_panorama_and_outward"]) & a:
        out.append("a page declared to be in the surface but absent: %s"
                   % dec["only_in_panorama_and_outward"])
    return out

def render():
    lines = ["| fact | computed value | must appear in |", "|---|---|---|"]
    for f in facts():
        lines.append("| %s | %s | %s |" % (f["key"], str(f["value"]).replace("|", "\\|"),
                                           ", ".join(f["pages"])))
    lines += ["", "Only facts a command can settle are here. A page that states a number no script "
              "computes is still prose, and prose is not covered by this guard."]
    return "\n".join(lines)


def selftest():
    checks = {}
    checks["the_surface_computes"] = surface()["pages"] > 0
    checks["the_chain_self_test_runs"] = checks_of("delegation/chain_check.py")[1] is True
    checks["the_gap_cards_self_test_runs"] = checks_of("gap-cards/gap_cards.py")[1] is True
    checks["every_shipped_page_is_consistent"] = problems() == []
    checks["the_three_page_scopes_differ_as_declared"] = scope_problems() == []
    sentinel = {"key": "sentinel", "value": "999 pages, 999 URLs, 999 commands",
                "pages": ["docs/outward.md"]}
    checks["a_wrong_number_is_detected"] = bool(problems([sentinel]))
    card_sentinel = {"key": "sentinel_cards", "value": "999 gap cards", "pages": ["README.md"]}
    checks["a_wrong_card_count_is_detected"] = bool(problems([card_sentinel]))
    # A page outside README.md can carry the same retyping, and did: TRY.md, FORMATS.md,
    # docs/security.md and docs/formats-standard.md counted the cards in their own words.
    # The sentinel below sits on one of those pages, so a guard that only reads README fails.
    try_sentinel = {"key": "sentinel_try", "value": "999 gaps", "pages": ["TRY.md"]}
    checks["a_wrong_count_outside_the_readme_is_detected"] = bool(problems([try_sentinel]))
    # TRY.zh-CN.md is the second page outside README that carried a wrong count and was never read.
    zh_sentinel = {"key": "sentinel_try_zh", "value": "999 个缺口", "pages": ["TRY.zh-CN.md"]}
    checks["a_wrong_count_on_the_chinese_entry_page_is_detected"] = bool(problems([zh_sentinel]))
    # The sweep reads every page, not a list of pages. Its two failure modes are a wrong count on a page
    # nobody thought to list, and an excuse that quietly absorbs a real stale number - so both are tried.
    checks["a_wrong_count_on_an_unlisted_page_is_detected"] = len(sweep({"nowhere/x.md": "we hold 999 cards"})[1]) == 1
    checks["the_dated_log_is_skipped_by_name"] = "TRIAL.md" in QUOTING_LOGS
    excused_seen, excused_bad, excused_used = sweep({"COMPETITORS.md": "13 gap kinds, 23 cards"})
    checks["a_named_excuse_is_used_and_reported"] = not excused_bad and len(excused_used) == 1
    good = all(checks.values())
    print(json.dumps({"ok": good, "checks": checks}, ensure_ascii=False, indent=2))
    return 0 if good else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--sweep", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    seen, sweep_bad, used = sweep()
    if a.sweep:
        print(json.dumps({"statements": seen, "problems": sweep_bad,
                          "pages_not_swept": sorted(QUOTING_LOGS | FINDING_PAGES),
                          "excused": [list(k) + [EXCUSED.get(k, k[1])] for k in sorted(set(used))]},
                         ensure_ascii=False, indent=2))
        return 0 if not sweep_bad else 2
    bad = problems() + sweep_bad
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
