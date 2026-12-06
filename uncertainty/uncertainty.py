#!/usr/bin/env python3
"""Decide what a bad-looking observation is evidence about, before reporting it.

The bench already has seven report words and a rule that none of them may be
upgraded. What it did not have is a stated precedence: given one observation,
does it mean the object failed, the harness failed, the rule failed, the evidence
is too thin, the evidence is stale, the evidence disagrees with itself, the claim
cannot be checked, the request is out of scope, or the record is simply incomplete?

Every one of those has a different owner and a different next step, and collapsing
them into FAIL is how a bench ends up blaming whatever it was pointed at for its
own failures. So the precedence lives in state_machine.json, the classifier is this
file, and the cases in tests/ are the proof that each distinction actually fires.

    python uncertainty/uncertainty.py --check
    python uncertainty/uncertainty.py --selftest
    python uncertainty/uncertainty.py --table
    python uncertainty/uncertainty.py --classify path/to/observation.json
"""

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SM = os.path.join(HERE, "state_machine.json")
CASES = os.path.join(HERE, "tests", "cases.json")
SCHEMA = os.path.join(ROOT, "reports", "report_schema.json")

OBSERVED = ("pass", "fail", "error", "timeout", "missing", "refused")
CAUSES = ("object", "tool", "rule", "input")
EVIDENCE_FIELDS = ("count", "conflicting", "age_s", "valid_for_s")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def machine():
    return load(SM)


def report_words():
    """The words a report may carry. Read from the schema, not copied from it."""
    return load(SCHEMA)["result_enum"]


def states_by_id(m):
    return {s["id"]: s for s in m["states"]}


def incomplete(why):
    s = states_by_id(machine())["INCOMPLETE_OBSERVATION"]
    return {"state": s["id"], "kind": s["kind"], "report_result": s["report_result"],
            "who": s["who"], "sentence": s["sentence"], "may_retry": s["may_retry"],
            "refused": True, "reason": why}


def classify(obs):
    """Return the state an observation is evidence about, or a refusal to classify it.

    The order of the branches is the precedence in state_machine.json, and it is
    not cosmetic: an out-of-scope request beats a pass, a conflict beats a clean
    reading, and an incomplete record beats everything except scope, because
    nothing here is allowed to fill a missing field in.
    """
    if not isinstance(obs, dict):
        return incomplete("the observation is not an object")
    if str(obs.get("scope", "in")).lower() == "out":
        s = states_by_id(machine())["OUT_OF_SCOPE"]
        return {"state": s["id"], "kind": s["kind"], "report_result": s["report_result"],
                "who": s["who"], "sentence": s["sentence"], "may_retry": s["may_retry"],
                "refused": True, "reason": "the request declares itself outside this bench's scope"}

    got = obs.get("observed")
    if got is None:
        return incomplete("no observed outcome is recorded")
    if got not in OBSERVED:
        return incomplete("observed %r is not one of %s" % (got, ", ".join(OBSERVED)))
    ev = obs.get("evidence")
    if not isinstance(ev, dict):
        return incomplete("no evidence block is recorded")
    for k in EVIDENCE_FIELDS:
        if k not in ev:
            return incomplete("the evidence block has no %r" % k)
    if obs.get("claim_verifiable") is False:
        return state_row("UNVERIFIABLE_CLAIM", "the claim declares itself unfalsifiable here")
    if ev["conflicting"]:
        return state_row("EVIDENCE_CONFLICT", "two exhibits disagree")
    if int(ev["age_s"]) > int(ev["valid_for_s"]):
        return state_row("EVIDENCE_STALE",
                         "the exhibit is %ss old and its validity is %ss"
                         % (ev["age_s"], ev["valid_for_s"]))
    want = int(obs.get("want_exhibits", 1))
    if int(ev["count"]) < want:
        return state_row("EVIDENCE_THIN",
                         "%d exhibit(s) on file, %d wanted" % (int(ev["count"]), want))
    cause = obs.get("cause")
    if cause not in CAUSES:
        # "unknown" is not a cause this bench can act on, and guessing that an
        # unknown cause means the object is exactly the move this file exists to
        # stop. Refuse instead.
        return incomplete("cause %r is not one of %s" % (cause, ", ".join(CAUSES)))
    if cause == "tool":
        return state_row("TOOL_FAULT", "the harness reported %r" % got)
    if cause == "rule":
        return state_row("RULE_DEFECT", "the rule reported %r" % got)
    if cause == "input" or got == "missing":
        return state_row("NO_INPUT", "an input the test declares is absent")
    if got in ("error", "timeout"):
        # An error with an object cause is still the harness failing to complete;
        # it is not a verdict about the object.
        return state_row("TOOL_FAULT", "the run ended in %r before a verdict" % got)
    if got == "refused":
        return state_row("NO_INPUT", "the object refused to run the test")
    if got == "pass":
        return state_row("DECIDED_PASS", "the test ran and the object met the rule")
    return state_row("DECIDED_FAIL", "the test ran and the object did not meet the rule")


def state_row(sid, why):
    s = states_by_id(machine())[sid]
    return {"state": s["id"], "kind": s["kind"], "report_result": s["report_result"],
            "who": s["who"], "sentence": s["sentence"], "may_retry": s["may_retry"],
            "refused": s["kind"] == "cannot_test" and s["id"] in ("OUT_OF_SCOPE", "INCOMPLETE_OBSERVATION"),
            "reason": why}


def cases():
    return load(CASES)["cases"]


def problems():
    """Everything a reader would want to be able to trust, checked in one place."""
    out = []
    m = machine()
    words = report_words()
    by = states_by_id(m)
    if len(by) != len(m["states"]):
        out.append("two states share an id")
    kinds = {"decision", "cannot_test", "evidence"}
    for s in m["states"]:
        if s.get("kind") not in kinds:
            out.append("%s: kind %r is not one of %s" % (s.get("id"), s.get("kind"), sorted(kinds)))
        if s.get("report_result") not in words:
            out.append("%s: report_result %r is not in the report schema" % (s.get("id"), s.get("report_result")))
        if len((s.get("sentence") or "").split()) < 10:
            out.append("%s: the sentence is too short to check" % s.get("id"))
        if not s.get("who"):
            out.append("%s: nobody is named as the one who has to act" % s.get("id"))
    pairs = {(f["from"], f["to"]) for f in m["forbidden"]}
    for f in m["forbidden"]:
        if f["from"] not in by or f["to"] not in by:
            out.append("forbidden pair names a state that does not exist: %s -> %s" % (f["from"], f["to"]))
        if len((f.get("why") or "").split()) < 8:
            out.append("forbidden pair %s -> %s has no real reason" % (f["from"], f["to"]))
    # The point of the forbidden list is that nothing undecided can become a verdict
    # without a person acting. Every non-decision state must be barred from both
    # verdicts, or there is a path from "I could not tell" to "it passed/failed".
    for s in m["states"]:
        if s["kind"] == "decision":
            continue
        for to in ("DECIDED_PASS", "DECIDED_FAIL"):
            if (s["id"], to) not in pairs:
                out.append("%s can reach %s: an undecided observation must not become a verdict" % (s["id"], to))
    # Every rule must have a case, and every case must reach the state it claims.
    ids = {c["id"] for c in cases()}
    for r in m["rules"]:
        if r["observed_in"].split("#")[-1] not in ids:
            out.append("%s: no case reaches this rule" % r["id"])
    covered = set()
    for c in cases():
        got = classify(c["input"])
        want = c["expect"]
        if got["state"] != want["state"]:
            out.append("%s: reached %s, expected %s (%s)"
                       % (c["id"], got["state"], want["state"], got.get("reason")))
        if got["report_result"] != want["report_result"]:
            out.append("%s: report word %s, expected %s"
                       % (c["id"], got["report_result"], want["report_result"]))
        if c.get("not") and got["state"] == c["not"]:
            out.append("%s: reached the state the case forbids (%s)" % (c["id"], c["not"]))
        if c.get("not") and (got["state"], c["not"]) not in pairs and got["state"] != c["not"]:
            # A case forbidding a state should be forbidding a pair the machine names.
            out.append("%s: forbids %s but the machine does not record that pair"
                       % (c["id"], c["not"]))
        covered.add(got["state"])
    for s in m["states"]:
        if s["id"] not in covered:
            out.append("%s: no case ever reaches this state, so its sentence is untested" % s["id"])
    return out


def table():
    m = machine()
    lines = ["| state | report word | who has to act | may retry |", "|---|---|---|---|"]
    for s in m["states"]:
        lines.append("| %s | %s | %s | %s |" % (s["id"], s["report_result"], s["who"],
                                                 "yes" if s["may_retry"] else "no"))
    return "\n".join(lines)


def selftest():
    checks = {}
    m = machine()
    by = states_by_id(m)
    got = {c["id"]: classify(c["input"]) for c in cases()}

    checks["a test that did not run is not a failure"] = (
        got["U1"]["state"] == "NO_INPUT" and got["U1"]["report_result"] == "NOT_RUN")
    checks["thin evidence is GAP, not FAIL"] = got["U2"]["report_result"] == "GAP"
    checks["a harness fault never becomes an object fault"] = (
        got["U3"]["state"] == "TOOL_FAULT" and got["U3"]["report_result"] != "FAIL")
    checks["a rule defect never becomes an object defect"] = (
        got["U4"]["state"] == "RULE_DEFECT" and got["U4"]["report_result"] != "FAIL")
    checks["out of scope is refused, not attempted"] = (
        got["U5"]["state"] == "OUT_OF_SCOPE" and got["U5"]["report_result"] == "NOT_APPLICABLE")
    checks["an unverifiable claim is UNKNOWN"] = got["U6"]["report_result"] == "UNKNOWN"
    checks["no exhibit is not a pass"] = got["U7"]["report_result"] == "GAP"
    checks["conflicting evidence opens a human review"] = got["U8"]["report_result"] == "HUMAN_REVIEW"
    checks["stale evidence is marked, not counted"] = got["U9"]["state"] == "EVIDENCE_STALE"
    checks["a missing field is refused, not filled in"] = (
        got["U10"]["refused"] is True and got["U10b"]["refused"] is True)
    checks["a sound observation still decides"] = (
        got["U11"]["state"] == "DECIDED_PASS" and got["U12"]["state"] == "DECIDED_FAIL")
    checks["every report word exists in the report schema"] = (
        {s["report_result"] for s in m["states"]} <= set(report_words()))
    checks["nothing undecided can reach a verdict"] = not [
        p for p in problems() if "must not become a verdict" in p]
    checks["every state has a sentence a reader can check"] = all(
        len(s["sentence"].split()) >= 10 for s in m["states"])

    for name, ok in checks.items():
        print("  %s %s" % ("ok  " if ok else "FAIL", name))
    print("uncertainty self-test %d/%d" % (sum(checks.values()), len(checks)))
    return 0 if all(checks.values()) else 1


def main(argv):
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--table", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--classify", metavar="PATH")
    a = ap.parse_args(argv)

    if a.selftest:
        return selftest()
    if a.table:
        print(table())
        return 0
    if a.classify:
        r = classify(load(a.classify))
        print(json.dumps(r, ensure_ascii=False, indent=1))
        return 0 if r["state"] in ("DECIDED_PASS", "DECIDED_FAIL") or r.get("refused") else 1
    if a.check:
        bad = problems()
        m = machine()
        for b in bad:
            print("  BROKEN " + b)
        print("%d states, %d rules, %d cases; %d problem(s)"
              % (len(m["states"]), len(m["rules"]), len(cases()), len(bad)))
        if a.json:
            print(json.dumps({"states": len(m["states"]), "rules": len(m["rules"]),
                              "cases": len(cases()), "problems": len(bad)}, indent=1))
        return 0 if not bad else 1
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))