"""Argument subsumption between two AAT payloads, on their own field shapes.

Why this file exists
--------------------
On 2026-12-02 `interop/parse_probe.py` reported two things about the AAT example
payloads (draft-niyikiza-oauth-attenuating-agent-tokens v02, §3.6.1 and §3.6.2):

  tool level    readable: the derived token's tool set is a subset of the root's
  argument level not readable: the constraint objects (`one_of` vs `exact`) are
                nested two levels down, and our chain dialect has no idea of an
                argument at all, only of a scope entry

That was a true statement about our own dialect. It was also a lazy one: the
question "does the child's argument set sit inside the parent's" is answerable
from the two payloads alone, without converting them into our shape. This module
answers it there, on their fields, and says when it cannot.

What is decided, and how
------------------------
A constraint is a JSON object with `constraint_type`. We decide only the types
we can read a set out of:

  exact    the set is one value
  one_of   the set is the listed values

For a parameter that the parent constrains:

  child absent            -> widening (the child is unconstrained where the parent was not)
  child exact, parent one_of -> narrowing if the value is in the parent's list
  child one_of, parent one_of -> narrowing if the child's list is a subset
  child exact/one_of, parent exact -> as above with the parent set of one
  child without a usable set -> UNDECIDED, and the reason is printed

For a parameter only the child constrains: narrowing, and it is recorded as
narrowing rather than ignored. A tool the parent does not list, or a tool the
child does not list but the payload does, is decided by set containment at the
tool level, which is what `parse_probe.py` already did.

What is not decided
-------------------
- Whether their `one_of` means "these values only" or "these values in this
  order" - we read it as a set, and say so.
- Types we have not seen (`allowlist`, ranges, regexes) are UNDECIDED rather than
  guessed. An UNDECIDED here is a result, not a failure: it names the parameter
  and the constraint type that stopped us.
- Signatures, holder binding, revocation: none of that is in this file.

    python interop/arg_subsumption.py --from interop/samples/aat-root-3.6.1.json \
                                      --to   interop/samples/aat-derived-3.6.2.json
    python interop/arg_subsumption.py --selftest
"""

from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RECORD = os.path.join(HERE, "arg_subsumption.json")

READABLE = ("exact", "one_of")


def _constraint_set(c):
    """The set of values a constraint allows, or None if we cannot read one."""
    if not isinstance(c, dict):
        return None
    t = c.get("constraint_type")
    if t == "exact":
        v = c.get("value")
        return None if v is None else {str(v)}
    if t == "one_of":
        vs = c.get("values")
        if not isinstance(vs, list) or not vs:
            return None
        return {str(v) for v in vs}
    return None


def _tools_of(payload):
    """Tools of the first authorization_details entry, or {} if there is none."""
    details = payload.get("authorization_details")
    if not isinstance(details, list) or not details:
        return {}
    tools = details[0].get("tools")
    return tools if isinstance(tools, dict) else {}


def compare(parent, child):
    """Return rows: one per (tool, parameter) plus per-tool rows.

    Each row is a dict with `where`, `verdict` in {"narrow","equal","widen",
    "undecided"}, and `why`.
    """
    pt, ct = _tools_of(parent), _tools_of(child)
    rows = []

    for tool in sorted(set(ct) - set(pt)):
        rows.append({"where": "tool:" + tool, "verdict": "widen",
                     "why": "the child grants a tool the parent does not list"})

    for tool in sorted(set(pt) & set(ct)):
        pa = pt[tool] if isinstance(pt[tool], dict) else {}
        ca = ct[tool] if isinstance(ct[tool], dict) else {}
        for param in sorted(set(pa) - set(ca)):
            rows.append({"where": "%s(%s)" % (tool, param), "verdict": "widen",
                         "why": "the parent constrains this parameter and the child does not"})
        for param in sorted(set(ca) - set(pa)):
            rows.append({"where": "%s(%s)" % (tool, param), "verdict": "narrow",
                         "why": "the child constrains a parameter the parent left open"})
        for param in sorted(set(pa) & set(ca)):
            ps, cs = _constraint_set(pa[param]), _constraint_set(ca[param])
            where = "%s(%s)" % (tool, param)
            if ps is None:
                rows.append({"where": where, "verdict": "undecided",
                             "why": "the parent's constraint type is not one we read: %r"
                                    % (pa[param].get("constraint_type"),)})
                continue
            if cs is None:
                rows.append({"where": where, "verdict": "undecided",
                             "why": "the child's constraint type is not one we read: %r"
                                    % (ca[param].get("constraint_type"),)})
                continue
            if cs == ps:
                rows.append({"where": where, "verdict": "equal",
                             "why": "both sides allow the same set"})
            elif cs < ps:
                rows.append({"where": where, "verdict": "narrow",
                             "why": "the child's set is a proper subset (%d of %d values)"
                                    % (len(cs), len(ps))})
            else:
                rows.append({"where": where, "verdict": "widen",
                             "why": "the child's set is not contained in the parent's"})
    return rows

    # note for a reader: `cs < ps` is a proper subset compare on strings, so


def verdict(rows):
    """One word for the whole pair, and the rows that stop it from being clean."""
    bad = [r for r in rows if r["verdict"] == "widen"]
    unclear = [r for r in rows if r["verdict"] == "undecided"]
    if bad:
        return "widens", bad, unclear
    if unclear:
        return "undecided", bad, unclear
    return "narrows", bad, unclear


def report(parent, child, parent_name="parent", child_name="child"):
    rows = compare(parent, child)
    v, bad, unclear = verdict(rows)
    return {
        "probe": "argument subsumption, decided on their field shapes",
        "parent": parent_name,
        "child": child_name,
        "one_word": v,
        "rows": rows,
        "how_one_of_is_read": "as a set of permitted values, not as an ordered list and not as a "
                              "prefix rule",
        "what_this_is_not": [
            "a signature check",
            "a holder binding check",
            "a verdict on whether the token should have been issued",
            "a claim that our chain dialect can carry an argument - it cannot, and this module exists "
            "because that is not a reason to leave their question unanswered",
        ],
        "not_decided": len(unclear),
        "widening_rows": len(bad),
    }


def selftest():
    checks = []

    def check(name, cond):
        checks.append((name, bool(cond)))

    root = {"authorization_details": [{"type": "t", "tools": {
        "read_file": {"path": {"constraint_type": "one_of",
                               "values": ["/a.pdf", "/b.pdf"]}},
        "search_index": {}}}]}
    child = {"authorization_details": [{"type": "t", "tools": {
        "read_file": {"path": {"constraint_type": "exact", "value": "/a.pdf"}}}}]}

    r = compare(root, child)
    bywhere = {x["where"]: x for x in r}
    check("a concrete value inside one_of narrows",
          bywhere["read_file(path)"]["verdict"] == "narrow")
    check("a tool the child drops is not reported as widening", "tool:search_index" not in bywhere)
    check("the whole pair reads as narrowing", verdict(r)[0] == "narrows")

    wide = {"authorization_details": [{"type": "t", "tools": {
        "read_file": {"path": {"constraint_type": "exact", "value": "/c.pdf"}}}}]}
    check("a value outside one_of is widening",
          compare(root, wide)[0]["verdict"] == "widen")

    lost = {"authorization_details": [{"type": "t", "tools": {"read_file": {}}}]}
    check("dropping a constrained parameter is widening",
          compare(root, lost)[0]["verdict"] == "widen")

    added = {"authorization_details": [{"type": "t", "tools": {
        "search_index": {"limit": {"constraint_type": "exact", "value": "5"}}}}]}
    check("adding a constraint the parent did not have is narrowing",
          compare(root, added)[0]["verdict"] == "narrow")
    newtool = {"authorization_details": [{"type": "t", "tools": {"write_file": {}}}]}
    check("a tool the parent never granted is widening",
          compare(root, newtool)[0]["verdict"] == "widen")

    unknown = {"authorization_details": [{"type": "t", "tools": {
        "read_file": {"path": {"constraint_type": "allowlist", "values": ["/a.pdf"]}}}}]}
    r2 = compare(root, unknown)
    check("an unread constraint type is undecided, not guessed",
          r2[0]["verdict"] == "undecided" and "allowlist" in r2[0]["why"])
    check("undecided is reported as one word for the pair", verdict(r2)[0] == "undecided")

    sub = {"authorization_details": [{"type": "t", "tools": {
        "read_file": {"path": {"constraint_type": "one_of", "values": ["/a.pdf"]}}}}]}
    check("one_of inside one_of narrows by subset", compare(root, sub)[0]["verdict"] == "narrow")
    same = {"authorization_details": [{"type": "t", "tools": {
        "read_file": {"path": {"constraint_type": "one_of", "values": ["/b.pdf", "/a.pdf"]}}}}]}
    check("the same set in another order is equal, because we read it as a set",
          compare(root, same)[0]["verdict"] == "equal")

    empty = {"authorization_details": []}
    check("a payload without authorization_details grants nothing", _tools_of(empty) == {})

    passed = sum(1 for _, c in checks if c)
    for name, c in checks:
        print(("  ok   " if c else "  FAIL ") + name)
    print("%d/%d checks" % (passed, len(checks)))
    return 0 if passed == len(checks) else 1


def main(argv):
    if "--selftest" in argv:
        return selftest()
    if "--from" in argv and "--to" in argv:
        a = argv[argv.index("--from") + 1]
        b = argv[argv.index("--to") + 1]
        p = json.load(open(a, encoding="utf-8"))
        c = json.load(open(b, encoding="utf-8"))
        out = report(p, c, os.path.basename(a), os.path.basename(b))
        if "--write" in argv:
            with open(RECORD, "w", encoding="utf-8") as f:
                f.write(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
            print("wrote " + os.path.basename(RECORD))
            return 0
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return 0
    if "--check" in argv:
        a = os.path.join(HERE, "samples", "aat-root-3.6.1.json")
        b = os.path.join(HERE, "samples", "aat-derived-3.6.2.json")
        p = json.load(open(a, encoding="utf-8"))
        c = json.load(open(b, encoding="utf-8"))
        now = report(p, c, "aat-root-3.6.1.json", "aat-derived-3.6.2.json")
        rec = json.load(open(RECORD, encoding="utf-8"))
        if now == rec:
            print("recorded verdict matches a fresh compare: %s on %d row(s), %d undecided"
                  % (now["one_word"], len(now["rows"]), now["not_decided"]))
            return 0
        print("FAIL the record no longer matches the payloads", file=sys.stderr)
        return 2
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
