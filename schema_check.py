#!/usr/bin/env python3
"""One checker for every format we claim to keep.

There is no third-party dependency here on purpose: a format that can only be
checked by installing something is a format strangers cannot check.

    python schema_check.py            # check every artifact that ships
    python schema_check.py --selftest # 6 checks, including a document that must fail

Exit code is 0 only when every check passes. It never rewrites an artifact.
"""

import json
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMAS = os.path.join(HERE, "schemas")
REPORTS = ["acceptance_report.md", "finance_report.md"]


def load_schema(name):
    return json.load(open(os.path.join(SCHEMAS, name + ".json"), encoding="utf-8"))


def _type_ok(value, want):
    types = want if isinstance(want, list) else [want]
    for t in types:
        if t == "string" and isinstance(value, str):
            return True
        if t == "number" and isinstance(value, (int, float)) and not isinstance(value, bool):
            return True
        if t == "integer" and isinstance(value, int) and not isinstance(value, bool):
            return True
        if t == "array" and isinstance(value, list):
            return True
        if t == "object" and isinstance(value, dict):
            return True
        if t == "boolean" and isinstance(value, bool):
            return True
        if t == "null" and value is None:
            return True
    return False


def check_item(item, schema, label):
    """Minimal, documented subset: required / type / enum / pattern / minLength / minItems."""
    problems = []
    for key in schema.get("required", []):
        if key not in item:
            problems.append("%s: missing `%s`" % (label, key))
    for key, rule in schema.get("properties", {}).items():
        if key not in item:
            continue
        value = item[key]
        if "type" in rule and not _type_ok(value, rule["type"]):
            problems.append("%s: `%s` has the wrong type" % (label, key))
            continue
        if "enum" in rule and value not in rule["enum"]:
            problems.append("%s: `%s` = %r is not one of %s" % (label, key, value, rule["enum"]))
        if "pattern" in rule and isinstance(value, str) and not re.search(rule["pattern"], value):
            problems.append("%s: `%s` does not match %s" % (label, key, rule["pattern"]))
        if "minLength" in rule and isinstance(value, str) and len(value) < rule["minLength"]:
            problems.append("%s: `%s` is shorter than %d characters" % (label, key, rule["minLength"]))
        if "minItems" in rule and isinstance(value, (list, tuple)) and len(value) < rule["minItems"]:
            problems.append("%s: `%s` has fewer than %d items" % (label, key, rule["minItems"]))
    for rule in schema.get("require_unless", []):
        other = item.get(rule["unless_field"])
        if other in rule["unless_values"]:
            continue
        value = item.get(rule["field"])
        if not isinstance(value, str) or len(value) < rule.get("minLength", 1):
            problems.append("%s: `%s` must be written out when `%s` is %r"
                            % (label, rule["field"], rule["unless_field"], other))
    return problems


def check_collection(path, schema_name, key=None):
    problems = []
    data = json.load(open(path, encoding="utf-8"))
    items = data[key] if key else data
    schema = load_schema(schema_name)
    for i, item in enumerate(items, 1):
        problems += check_item(item, schema, "%s #%d" % (os.path.basename(path), i))
    return problems, len(items)


def check_jsonl(path, schema_name):
    problems, n = [], 0
    for i, line in enumerate(open(path, encoding="utf-8"), 1):
        if not line.strip():
            continue
        n += 1
        try:
            item = json.loads(line)
        except Exception as e:
            problems.append("%s line %d: not JSON (%s)" % (os.path.basename(path), i, e))
            continue
        problems += check_item(item, load_schema(schema_name), "%s line %d" % (os.path.basename(path), i))
    return problems, n


def check_report(path):
    """Structural checks only: a report format should be checkable by looking at it."""
    problems = []
    spec = load_schema("report")
    text = open(path, encoding="utf-8").read()
    lines = [l for l in text.splitlines() if l.strip()]
    if not lines or not lines[0].startswith("# "):
        problems.append("%s: first non-empty line is not a title" % path)
    if not any(l.startswith("| ") for l in lines):
        problems.append("%s: no markdown table" % path)
    if "What this does not prove" not in text:
        problems.append("%s: no 'What this does not prove' section" % path)
    idx = text.find("What this does not prove")
    if idx >= 0 and not re.search(r"^-\s", text[idx:], re.M):
        problems.append("%s: the 'does not prove' section has no '- ' bullet" % path)
    for word in spec["rules"]["forbidden_verdict_words"]:
        if re.search(r"\b" + re.escape(word) + r"\b", text, re.I):
            problems.append("%s: uses the verdict word %r" % (path, word))
    return problems, 1


def all_checks():
    problems = []
    groups = []

    p, n = check_collection(os.path.join(HERE, "gap-cards", "gap_cards.json"), "gap_card")
    problems += p; groups.append(("gap cards", n))
    p, n = check_jsonl(os.path.join(HERE, "records", "all.jsonl"), "record")
    problems += p; groups.append(("records", n))
    p, n = check_collection(os.path.join(HERE, "ambassadors.json"), "seat", key="ambassadors")
    problems += p; groups.append(("seats", n))
    p, n = check_collection(os.path.join(HERE, "interop", "upstream-tests.json"), "upstream_test",
                            key="assets")
    problems += p; groups.append(("upstream test assets", n))
    p, n = check_collection(os.path.join(HERE, "ats", "purposes.json"), "test_purpose", key="purposes")
    problems += p; groups.append(("test purposes", n))
    p, n = check_jsonl(os.path.join(HERE, "interop", "filed.jsonl"), "filing")
    problems += p; groups.append(("filings", n))

    sample = os.path.join(HERE, "examples", "plan_sample.json")
    if os.path.exists(sample):
        plan = json.load(open(sample, encoding="utf-8"))
        problems += check_item(plan, load_schema("plan"), "plan_sample.json")
        item_rule = load_schema("plan").get("items", {}).get("check", {})
        for i, chk in enumerate(plan.get("checks", []), 1):
            problems += check_item(chk, item_rule, "plan_sample.json check #%d" % i)
        groups.append(("plan sample", len(plan.get("checks", []))))

    for rep in REPORTS:
        path = os.path.join(HERE, rep)
        if os.path.exists(path):
            p, n = check_report(path)
            problems += p; groups.append((rep, n))

    for label, n in groups:
        print("%-16s %d checked" % (label, n))
    for msg in problems:
        print("FAIL " + msg)
    print("%d problems" % len(problems))
    return 0 if not problems else 1, problems


def selftest():
    bad = []
    tmp = tempfile.mkdtemp()

    # 1. every schema parses and names itself
    for name in ("gap_card", "record", "plan", "seat", "report", "filing",
                 "upstream_test", "test_purpose"):
        s = load_schema(name)
        if not s.get("name"):
            bad.append("schema %s has no name" % name)

    # 2. a card with a bad status must fail
    card = {"card": "GAP-99", "field": "x", "status": "certified", "our_equivalent_en": "",
            "why_undecidable_en": "x" * 12, "who_could_close_en": "someone", "proves": [],
            "does_not_prove": []}
    if not check_item(card, load_schema("gap_card"), "card"):
        bad.append("a card with an invented status passed")

    # 3. a record with a missing prev key must fail
    rec = {"subject": "s", "kind": "run", "actor": "me", "actor_kind": "operator",
           "at": "2026-12-01T00:00:00+08:00", "digest": "sha256:" + "0" * 64,
           "proves": [], "does_not_prove": []}
    if not check_item(rec, load_schema("record"), "record"):
        bad.append("a record without prev passed")

    # 4. a plan with no checks must fail
    if not check_item({"author": "a"}, load_schema("plan"), "plan"):
        bad.append("a plan with no checks passed")

    # 5. a report without the 'does not prove' section must fail
    p = os.path.join(tmp, "no_dnu.md")
    open(p, "w", encoding="utf-8").write("# T\n\n| a | b |\n|---|---|\n| 1 | 2 |\n")
    if not check_report(p)[0]:
        bad.append("a report with no 'does not prove' section passed")

    # 6. a report that uses a verdict word must fail
    p2 = os.path.join(tmp, "verdict.md")
    open(p2, "w", encoding="utf-8").write("# T\n\n| a |\n|---|\n| 1 |\n\n## What this does not prove\n\n- x: this is certified.\n")
    if not check_report(p2)[0]:
        bad.append("a report claiming 'certified' passed")

    for msg in bad:
        print("FAIL " + msg)
    print("6 checks %s" % ("passed" if not bad else "failed"))
    return 0 if not bad else 1


def main(argv=None):
    argv = argv or sys.argv[1:]
    if "--selftest" in argv:
        return selftest()
    rc, _ = all_checks()
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
