#!/usr/bin/env python3
"""Render the interoperability table, and refuse to render it dishonestly.

`interop/conformance.json` is a mapping table: each row takes one requirement
from ITU-T X.1254, W3C VC 2.0, W3C DID Core or IETF RFC 9943 and says whether
we cover it, do something analogous, or do not do it at all.

This script checks the table and writes interop-report.md. It fails when:
  - a row cites a source that is not in the sources block, or has no read date;
  - a row names an artifact that does not exist on disk;
  - a verdict is none of covered / analogous / absent;
  - a card in gap_cards.json has no phase, or sits in two;
  - the rendered text claims conformance, approval or endorsement.

    python interop/conformance.py            # check + write the report
    python interop/conformance.py --selftest # five rows broken on purpose
"""

import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
VERDICTS = ("covered", "analogous", "absent")
PHASES = ("enrolment", "credential management", "entity authentication")

# a bench may cite a standard; it may not say it conforms to one
BANNED = [
    r"we conform",
    r"\bconformant implementation\b",
    r"we meet the standard",
    r"certified by",
    r"approved by [A-Z]",
    r"endorsed by",
    r"officially compliant",
]


def load():
    conf = json.load(open(os.path.join(HERE, "conformance.json"), encoding="utf-8"))
    phase = json.load(open(os.path.join(HERE, "phase-map.json"), encoding="utf-8"))
    cards = json.load(open(os.path.join(ROOT, "gap-cards", "gap_cards.json"), encoding="utf-8"))
    return conf, phase, cards


def validate(conf, phase, cards):
    problems = []
    sources = conf.get("sources", {})
    for key, s in sources.items():
        for field in ("title", "url", "read", "what_it_values"):
            if not s.get(field):
                problems.append("source %s has no %s" % (key, field))
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", s.get("read", "")):
            problems.append("source %s read date is not YYYY-MM-DD" % key)
        if not s.get("url", "").startswith(("https://www.w3.org/", "https://www.itu.int/",
                                            "https://www.rfc-editor.org/", "https://datatracker.ietf.org/")):
            problems.append("source %s url is not one of the four bodies" % key)

    ids = set()
    for r in conf["rows"]:
        if r["id"] in ids:
            problems.append("duplicate row id %s" % r["id"])
        ids.add(r["id"])
        if r.get("verdict") not in VERDICTS:
            problems.append("%s verdict %r is not allowed" % (r["id"], r.get("verdict")))
        if r.get("source") not in sources:
            problems.append("%s cites an unknown source %r" % (r["id"], r.get("source")))
        for field in ("citation", "requirement", "why", "our_artifact"):
            if not r.get(field):
                problems.append("%s has no %s" % (r["id"], field))
        art = r.get("our_artifact", "")
        if art and art != "none" and not os.path.exists(os.path.join(ROOT, art.replace("/", os.sep))):
            problems.append("%s names an artifact that is not on disk: %s" % (r["id"], art))
        if r.get("verdict") == "absent" and not str(r.get("why", "")).strip():
            problems.append("%s is absent with no reason" % r["id"])

    card_ids = {c["card"] for c in cards}
    seen = {}
    for ph, list_ in phase["phases"].items():
        if ph not in PHASES:
            problems.append("phase %r is not one of the three" % ph)
        for cid in list_:
            if cid not in card_ids:
                problems.append("phase map has %s which is not a card" % cid)
            if cid in seen:
                problems.append("%s is in two phases (%s and %s)" % (cid, seen[cid], ph))
            seen[cid] = ph
    for cid in sorted(card_ids - set(seen)):
        problems.append("%s has no phase" % cid)
    return problems


def render(conf, phase, cards):
    src = conf["sources"]
    out = io.StringIO()
    out.write("# Interoperability table\n\n")
    out.write("One row per requirement taken from a published text. Verdicts are "
              "`covered`, `analogous`, `absent`. A citation is a reference, not an "
              "endorsement: none of the bodies named here has seen this bench.\n\n")
    out.write("| row | source | where it comes from | verdict | what we have | why |\n")
    out.write("| --- | --- | --- | --- | --- | --- |\n")
    for r in conf["rows"]:
        s = src[r["source"]]
        out.write("| `%s` | %s | %s | **%s** | %s | %s |\n" % (
            r["id"], s["title"].split(" (")[0], r["citation"], r["verdict"],
            r["our_artifact"], r["why"]))

    counts = {v: sum(1 for r in conf["rows"] if r["verdict"] == v) for v in VERDICTS}
    out.write("\n| verdict | rows |\n| --- | --- |\n")
    for v in VERDICTS:
        out.write("| %s | %d |\n" % (v, counts[v]))
    out.write("| total | %d |\n" % len(conf["rows"]))

    out.write("\n## The 19 fields by phase\n\n")
    out.write("| phase | cards | count |\n| --- | --- | --- |\n")
    by_card = {c["card"]: c for c in cards}
    for ph in PHASES:
        ids = phase["phases"][ph]
        out.write("| %s | %s | %d |\n" % (
            ph, ", ".join("`%s` %s" % (i, by_card[i]["field"]) for i in ids), len(ids)))

    out.write("\n## The theory difference, in one sentence\n\n")
    out.write("A standard gives a level number; we give the name of a missing field. A number "
              "hides which stage was short; a name does not. This is the `ITU-2` row, said once. "
              "Until 2026-12-02 the sentence was on the Chinese page only.\n")

    out.write("\n## What this does not prove\n\n")
    for r in conf["rows"]:
        if r["verdict"] == "absent":
            out.write("- `%s` is absent, so nothing here stands in for %s.\n" % (r["id"], r["citation"]))
    out.write("- A citation is not a review. No working group, study group or editor named "
              "here has read this repo, and none of them would call this an implementation of their text.\n")
    out.write("- `analogous` means the shape is similar. It is not evidence of equivalence, "
              "and we have not run any conformance test suite.\n")
    out.write("- The mapping is ours. A reader who disagrees with a row should say which row "
              "and why; that is the intended use.\n")

    out.write("\n## Reproduce\n\n```\npython interop/conformance.py\n```\n")
    return out.getvalue()


def scan(text):
    bad = []
    low = text.lower()
    for pat in BANNED:
        m = re.search(pat, text, re.I)
        if m:
            bad.append("banned phrase in the report: %r" % m.group(0))
    if "not an endorsement" not in low:
        bad.append("the report does not say a citation is not an endorsement")
    return bad


def selftest():
    conf, phase, cards = load()
    bad = []
    cases = []
    rows = [dict(r) for r in conf["rows"]]

    cases.append(("unknown source", [dict(rows[0], source="nobody")]))
    cases.append(("bad verdict", [dict(rows[0], verdict="passes")]))
    cases.append(("missing artifact", [dict(rows[0], our_artifact="no/such/file.py")]))
    cases.append(("absent and silent", [dict(rows[0], verdict="absent", why="")]))
    for name, mutated in cases:
        c2 = dict(conf, rows=mutated)
        probs = validate(c2, phase, cards)
        if not probs:
            bad.append("%s was accepted" % name)

    # a card pulled out of the phase map must fail
    p2 = json.loads(json.dumps(phase))
    p2["phases"]["enrolment"] = [c for c in p2["phases"]["enrolment"] if c != "GAP-01"]
    if not validate(conf, p2, cards):
        bad.append("a card with no phase was accepted")

    for m in bad:
        print("FAIL " + m)
    print("%d checks %s" % (len(cases) + 1, "passed" if not bad else "failed"))
    return 0 if not bad else 1


def main(argv=None):
    argv = argv or sys.argv[1:]
    if "--selftest" in argv:
        return selftest()
    conf, phase, cards = load()
    problems = validate(conf, phase, cards)
    text = render(conf, phase, cards)
    problems += scan(text)
    path = os.path.join(ROOT, "interop-report.md")
    if problems:
        for p in problems:
            print("FAIL " + p)
        return 1
    open(path, "w", encoding="utf-8", newline="\n").write(text)
    counts = {v: sum(1 for r in conf["rows"] if r["verdict"] == v) for v in VERDICTS}
    print("%d rows: %s -> interop-report.md" % (
        len(conf["rows"]), ", ".join("%d %s" % (counts[v], v) for v in VERDICTS)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
