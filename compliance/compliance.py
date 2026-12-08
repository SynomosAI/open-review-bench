"""A mapping says which clause we answer with which rule. It never says we comply.

The roadmap has carried `local compliance mappings citing basis and version` as **not yet** since the
first round, with the reason beside it: *no mapping exists to cite; `local/` carries a citation field,
not a mapping*. That is the right distinction. A citation on a rule says where the rule came from. A
mapping says which of our rules answers which clause of somebody else's instrument -- and the gap
between the two is exactly where compliance claims get made that nobody can check.

So this file maps, and refuses to conclude. Three things make a mapping checkable:

  * **the instrument is pinned.** A mapping names the instrument, its version, and the sha256 of the
    text as it stood when somebody read it. An instrument that has moved on is not the instrument the
    mapping was written against, and a mapping that quietly follows the newest text is a claim about
    a document nobody re-read.
  * **the rule exists.** Every `control` is a rule this repository can answer about itself -- one of
    the ids in `local/core.json`. A mapping to a control that does not exist is a row that will never
    be testable and will look complete for as long as nobody opens it.
  * **the words are limited.** A mapping may say `answers`, `partly answers` or `does not answer`.
    It may not say comply, conform, certify, satisfy or meet. Those words are legal conclusions, this
    bench is not a lawyer, and a table that can print them will eventually be quoted as if it were.

  python compliance/compliance.py --check      every mapping, against the tree
  python compliance/compliance.py --render     writes compliance/MAPPINGS.md from the data
  python compliance/compliance.py --selftest   the cases, each one a rule broken on purpose
"""

import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MAPPINGS = os.path.join(HERE, "mappings.jsonl")
CORE = os.path.join(ROOT, "local", "core.json")

HEX64 = re.compile(r"^[0-9a-f]{64}$")
REQUIRED = ("id", "instrument", "version", "pin_sha256", "clause", "quote", "control", "answers",
            "basis", "checked_on")

ANSWERS = ("answers", "partly answers", "does not answer")
FORBIDDEN = ("comply", "complies", "compliant", "conform", "conforms", "certify", "certifies",
             "satisfy", "satisfies", "meets", "guarantee", "guarantees")


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def read_rows(path):
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                out.append((i, json.loads(line)))
            except ValueError:
                out.append((i, None))
    return out


def core_ids(core_path=None):
    try:
        doc = read_json(core_path or CORE)
    except (OSError, ValueError):
        return set()
    return {str(r.get("id")) for r in doc.get("rules") or []}


def check_mapping(m, ids):
    """Every way a mapping can be wrong, as sentences."""
    if not isinstance(m, dict):
        return ["is not an object"]
    out = []
    for k in REQUIRED:
        if k not in m:
            out.append("has no %r" % (k,))
    if out:
        return out

    if not str(m.get("instrument") or "").strip():
        out.append("names no instrument")
    if not str(m.get("version") or "").strip():
        out.append("names no version of the instrument, so a reader cannot tell what was read")
    if not HEX64.match(str(m.get("pin_sha256") or "")):
        out.append("pins no sha256 of the text, so nothing says which bytes the mapping was written "
                   "against")
    else:
        quote = str(m.get("quote") or "")
        if not quote.strip():
            out.append("quotes nothing, so the pin hashes nothing a reader can compare")
        elif hashlib.sha256(quote.encode("utf-8")).hexdigest() != str(m.get("pin_sha256")):
            out.append("pins a digest that is not the clause it quotes: the arithmetic is checkable "
                       "and it does not hold")

    control = str(m.get("control") or "")
    if control not in ids:
        out.append("maps to %r, which is not a rule this repository can answer about itself"
                   % (control,))

    answers = str(m.get("answers") or "")
    if answers not in ANSWERS:
        out.append("answers %r: the only answers allowed are %s"
                   % (answers, ", ".join(repr(a) for a in ANSWERS)))

    text = " ".join(str(m.get(k) or "") for k in ("answers", "basis", "clause", "note"))
    low = text.lower()
    hit = [w for w in FORBIDDEN if re.search(r"\b%s\b" % re.escape(w), low)]
    if hit:
        out.append("says %r: a mapping records a correspondence, it does not conclude compliance"
                   % (hit[0],))

    if not str(m.get("basis") or "").strip():
        out.append("gives no basis for reading the clause that way")

    if not str(m.get("clause") or "").strip():
        out.append("names no clause, so there is nothing it could answer")

    day = str(m.get("checked_on") or "")
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", day):
        out.append("carries %r where the day somebody read the instrument belongs" % (day,))

    return out


def check(path=None):
    rows = read_rows(path or MAPPINGS)
    ids = core_ids()
    problems = []
    seen = {}
    for n, m in rows:
        if m is None:
            problems.append("mappings line %d is not json" % n)
            continue
        for p in check_mapping(m, ids):
            problems.append("mapping %s (line %d) %s" % (m.get("id", "?"), n, p))
        key = (str(m.get("instrument")), str(m.get("version")), str(m.get("clause")),
               str(m.get("control")))
        if key in seen:
            problems.append("mapping %s (line %d) repeats line %d: the same clause mapped to the same "
                            "control twice is a row that will be counted twice"
                            % (m.get("id", "?"), n, seen[key]))
        else:
            seen[key] = n
    return problems, rows


def render(rows=None):
    rows = read_rows(MAPPINGS) if rows is None else rows
    good = [m for _, m in rows if isinstance(m, dict)]
    instruments = sorted({str(m.get("instrument")) for m in good})
    lines = ["# Compliance mappings", "",
             "Rendered by `python compliance/compliance.py --render`. Nothing on this page is counted "
             "by hand.",
             "",
             "**%d mapping(s) across %d instrument(s).**" % (len(good), len(instruments)),
             "",
             "A row here says which clause of somebody else's instrument a rule of ours answers, and "
             "at which version of that instrument somebody read it. It does not say we comply with "
             "anything: the words that would say so are refused by the checker, because this bench is "
             "not a lawyer and a table that can print them will be quoted as if it were.", ""]
    if good:
        lines += ["| clause | instrument | version | our rule | answers |", "| --- | --- | --- | --- | --- |"]
        for m in good:
            lines.append("| %s | %s | %s | `%s` | %s |"
                         % (m.get("clause"), m.get("instrument"), m.get("version"),
                            m.get("control"), m.get("answers")))
        lines.append("")
    else:
        lines += ["No mapping. Nothing here has been mapped to an outside instrument, or nothing has "
                  "yet been written down. Both readings are the same file.", ""]
    lines += ["## What this page cannot say", "",
              "It cannot say the clause means what the mapping says it means: that is a reading, done "
              "by a person, and the only record of it is the `basis` line. It cannot say the instrument "
              "has not moved since: the pinned sha256 says which bytes were read, not that they are "
              "current. And it cannot say a gap is closed -- `does not answer` is a row too, and the "
              "honest table is the one with gaps on it.", ""]
    return "\n".join(lines)


def selftest():
    checks = []
    ids = {"core.report.signed", "core.census.present"}

    def m(**over):
        quote = over.get("quote", "the system shall keep a record of its own operation")
        base = {"id": "map.0001", "instrument": "EU AI Act", "version": "Regulation (EU) 2024/1689",
                "pin_sha256": hashlib.sha256(quote.encode("utf-8")).hexdigest(),
                "clause": "Article 12(1)", "quote": quote, "control": "core.report.signed",
                "answers": "answers", "basis": "Article 12 requires record-keeping over the life of "
                "the system; a signed report is that record here", "checked_on": "2026-12-08"}
        base.update(over)
        return base

    def run(label, mapping, expect):
        got = check_mapping(mapping, ids)
        joined = " | ".join(got)
        checks.append((label, joined == "" if expect == "ok" else expect in joined))

    run("a mapping that pins an instrument and names a rule we have is accepted", m(), "ok")
    run("a mapping with no version is refused", m(version=""), "no version")
    run("a mapping with no pin is refused", m(pin_sha256=""), "pins no sha256")
    run("a pin that is not the digest of the quoted clause is refused",
        dict(m(), pin_sha256="c" * 64), "the arithmetic is checkable")
    run("a mapping that quotes nothing is refused", m(quote="", pin_sha256="c" * 64), "quotes nothing")
    run("a mapping to a rule that does not exist is refused", m(control="core.nothing"), "not a rule")
    run("a mapping that says we comply is refused, and the word is quoted back",
        m(answers="complies"), "complies")
    run("a mapping that says 'satisfies' in its basis is refused", m(basis="this satisfies Article 12"),
        "satisfies")
    run("a mapping with no basis is refused", m(basis=""), "no basis")
    run("a mapping with no clause is refused", m(clause=""), "no clause")
    run("a mapping with no day is refused", m(checked_on=""), "where the day")
    run("'does not answer' is a legitimate answer and is accepted", m(answers="does not answer"), "ok")

    again = dict(m(), id="map.0002")
    rows = [(1, m()), (2, again)]
    problems, _ = ([], None)
    problems = []
    seen = {}
    for n, mm in rows:
        for p in check_mapping(mm, ids):
            problems.append(p)
        key = (mm["instrument"], mm["version"], mm["clause"], mm["control"])
        if key in seen:
            problems.append("repeats line %d" % seen[key])
        else:
            seen[key] = n
    checks.append(("the same clause mapped twice is refused", any("repeats" in p for p in problems)))

    failed = [l for l, c in checks if not c]
    for l, c in checks:
        print("  %s %s" % ("ok  " if c else "FAIL", l))
    print("%d/%d checks" % (len(checks) - len(failed), len(checks)))
    return 1 if failed else 0


def main(argv):
    args = argv[1:]
    if not args:
        print(__doc__)
        return 0
    if "--selftest" in args:
        return selftest()

    def value(flag, default):
        if flag in args:
            i = args.index(flag)
            if i + 1 < len(args):
                return args[i + 1]
        return default

    if "--render" in args:
        with open(os.path.join(HERE, "MAPPINGS.md"), "w", encoding="utf-8", newline="\n") as f:
            f.write(render())
        print("wrote compliance/MAPPINGS.md")
        return 0
    problems, rows = check(value("--mappings", MAPPINGS))
    for p in problems:
        print("  " + p)
    print("%d mapping(s), %d problem(s)" % (len(rows), len(problems)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))