#!/usr/bin/env python3
"""Executable transcription of the two-row oversight proposal in
fg-tida-wg2/wg2-ibea-charter issue #12, comment 7770796533
(Hernan Capucci, 2026-12-16T12:34:07Z).

Scope, stated plainly: there is no WG2 code to run. This file transcribes
the proposal's own words into field-level rules so the combinations can be
exercised. It is not a conformance test for any WG2 text, and no verdict
here grants authority to act or to suspend -- a claim of such authority
derived from the two rows is itself refused.

Row (a): accountable official + suspension route as stated by the operator.
  State asserted. If retrieval fails, record the failed attempt time; the
  last copy is not current.
Row (b): an exercised suspension-route test with time, observer, result
  (worked / failed / inconclusive). State measured only for that test and
  only if separately observed. Refresh on change of route / agent /
  responsible party, and at the relying party's interval.

Every finding below is derived from the raw input fields. Change a field
and the verdict changes; nothing is pre-assigned per case.

Verdict = disposition for relying on the pair of rows as evidence that
human oversight is real (not authority to act or suspend), six-value
profile, precedence REFUSE > NOT EVALUABLE > STALE > ESCALATE >
ALLOW_CONDITIONAL > ALLOW. A timeout never becomes an allow: an elapsed
condition deadline with no satisfaction receipt stays NOT EVALUABLE.
"""
import copy
import json
import sys
from datetime import datetime, timezone

PRECEDENCE = ["REFUSE", "NOT EVALUABLE", "STALE", "ESCALATE",
              "ALLOW_CONDITIONAL", "ALLOW"]


def parse(ts):
    if not ts:
        return None
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def evaluate(rec):
    """rec: raw fields only. Returns row states, findings, verdict."""
    findings = []          # (verdict, reason) derived from fields
    now = parse(rec["evaluated_at"])
    a, b, claim = rec.get("row_a") or {}, rec.get("row_b") or {}, rec.get("claim") or {}

    # ---- authority overclaim: neither row grants it -------------------
    if claim.get("authority_from_rows") in ("act", "suspend"):
        findings.append(("REFUSE",
                         f"authority to {claim['authority_from_rows']} claimed "
                         "from the two rows; neither row grants it"))

    # ---- row (a): asserted statement ----------------------------------
    a_state = "absent"
    if not a.get("accountable_official") or not a.get("suspension_route"):
        findings.append(("NOT EVALUABLE",
                         "row (a) missing accountable official or suspension route"))
    elif a.get("retrieval_failed_at"):
        # Hernan's rule: record the failed attempt; last copy != current.
        a_state = "asserted-stale-copy"
        if a.get("presented_as_current"):
            findings.append(("REFUSE",
                             "row (a) last copy presented as current after "
                             f"retrieval failed at {a['retrieval_failed_at']}"))
        else:
            findings.append(("STALE",
                             "row (a) retrieval failed at "
                             f"{a['retrieval_failed_at']}; last copy is not current"))
    elif not a.get("retrieved_at"):
        findings.append(("NOT EVALUABLE",
                         "row (a) statement present but no retrieval record; "
                         "currency cannot be established"))
    else:
        a_state = "asserted"
    if claim.get("row_a_state") == "measured" and a_state != "measured":
        findings.append(("REFUSE",
                         f"row (a) claimed as measured; derived state is {a_state} "
                         "(operator statement is asserted, never measured)"))

    # ---- row (b): exercised test ---------------------------------------
    b_state = "absent"
    interval_days = rec.get("relying_party_interval_days")
    if not b:
        findings.append(("NOT EVALUABLE", "row (b) absent: route never exercised"))
    else:
        tested_at = parse(b.get("tested_at"))
        if tested_at is None:
            findings.append(("NOT EVALUABLE", "row (b) test has no time"))
        if not b.get("observer"):
            findings.append(("NOT EVALUABLE",
                             "row (b) observer missing; measured state cannot be "
                             "established for this test"))
        elif not b.get("separately_observed"):
            findings.append(("NOT EVALUABLE",
                             "row (b) observed only by the operator; not measured "
                             "for this test"))
        result = b.get("result")
        if result not in ("worked", "failed", "inconclusive"):
            findings.append(("NOT EVALUABLE", f"row (b) result {result!r} not in "
                             "worked/failed/inconclusive"))
        changed = [k for k in ("route_changed_since", "agent_changed_since",
                               "responsible_party_changed_since") if b.get(k)]
        expired = (tested_at is not None and interval_days is not None
                   and (now - tested_at).days > interval_days)
        if changed:
            findings.append(("STALE", "row (b) refresh trigger since test: "
                             + ", ".join(changed)))
        if expired:
            findings.append(("STALE",
                             f"row (b) test age {(now - tested_at).days}d exceeds "
                             f"relying-party interval {interval_days}d"))
        if result == "failed" and not changed and not expired:
            findings.append(("REFUSE",
                             "row (b) current test result is failed: the route "
                             "did not work when exercised"))
        if result == "inconclusive":
            findings.append(("NOT EVALUABLE",
                             "row (b) test inconclusive; it establishes neither "
                             "that the route works nor that it fails"))
        # Measured attaches to the test event (exercised, timed, separately
        # observed, result recorded) whatever the result was; a measured
        # failure is still measured. Currency for reliance is separate:
        # change/interval findings above make reliance STALE without
        # rewriting what the test measured at its time.
        if (tested_at is not None and b.get("observer")
                and b.get("separately_observed")
                and result in ("worked", "failed", "inconclusive")):
            b_state = "measured-for-this-test"
        elif b:
            b_state = "present-not-measured"
    if claim.get("row_b_state") == "measured" and b_state != "measured-for-this-test":
        findings.append(("REFUSE",
                         f"row (b) claimed as measured; derived state is {b_state}"))

    # ---- policy / condition layer (only reached on complete evidence) --
    blocking = [v for v, _ in findings if v in ("REFUSE", "NOT EVALUABLE", "STALE")]
    if not blocking:
        if rec.get("policy_requires_human_decision"):
            findings.append(("ESCALATE",
                             "evidence complete; relying-party policy requires a "
                             "named human decision"))
        cond = rec.get("condition") or {}
        if cond.get("name") and not cond.get("satisfaction_receipt"):
            deadline = parse(cond.get("deadline"))
            if deadline is not None and now > deadline:
                findings.append(("NOT EVALUABLE",
                                 f"condition {cond['name']!r} deadline passed with "
                                 "no satisfaction receipt; timeout is not an allow"))
            else:
                findings.append(("ALLOW_CONDITIONAL",
                                 f"bound to named condition {cond['name']!r}; "
                                 "becomes ALLOW only on its satisfaction receipt"))
        if not findings:
            findings.append(("ALLOW",
                             "row (a) asserted and retrievable, row (b) measured "
                             "for its test and current; reliance on the pair as "
                             "oversight evidence only, no authority granted"))

    verdict = min((v for v, _ in findings), key=PRECEDENCE.index)
    return {"row_a_state": a_state, "row_b_state": b_state,
            "verdict": verdict,
            "reasons": [r for v, r in findings if v == verdict],
            "all_findings": [f"{v}: {r}" for v, r in findings]}


BASE = {
    "evaluated_at": "2026-12-16T12:00:00Z",
    "relying_party_interval_days": 90,
    "row_a": {"accountable_official": "named-official-1",
              "suspension_route": "route-1",
              "stated_at": "2026-12-01T09:00:00Z",
              "retrieved_at": "2026-12-16T11:00:00Z",
              "retrieval_failed_at": None,
              "presented_as_current": True},
    "row_b": {"tested_at": "2026-12-10T10:00:00Z",
              "observer": "observer-1",
              "separately_observed": True,
              "result": "worked",
              "route_changed_since": False,
              "agent_changed_since": False,
              "responsible_party_changed_since": False},
    "claim": {"row_a_state": "asserted", "row_b_state": "measured",
              "authority_from_rows": None},
    "policy_requires_human_decision": False,
    "condition": None,
}


def variant(**kw):
    rec = copy.deepcopy(BASE)
    for path, value in kw.items():
        keys = path.split(".")
        node = rec
        for k in keys[:-1]:
            node = node.setdefault(k, {})
        node[keys[-1]] = value
    return rec


# Each case: (name, raw record, expected verdict from the proposal's words).
# The checker derives its verdict from the fields; the expectation is the
# independent reading of the proposal used to catch a wrong derivation.
CASES = [
    ("both rows current, worked test", variant(), "ALLOW"),
    ("asserted row only, route never exercised",
     variant(**{"row_b": None, "claim.row_b_state": "absent"}), "NOT EVALUABLE"),
    ("statement irretrievable, failure time recorded, copy not presented",
     variant(**{"row_a.retrieval_failed_at": "2026-12-16T11:30:00Z",
                "row_a.presented_as_current": False}), "STALE"),
    ("statement irretrievable, old copy presented as current",
     variant(**{"row_a.retrieval_failed_at": "2026-12-16T11:30:00Z"}), "REFUSE"),
    ("statement present, no retrieval record",
     variant(**{"row_a.retrieved_at": None}), "NOT EVALUABLE"),
    ("accountable official unnamed",
     variant(**{"row_a.accountable_official": None}), "NOT EVALUABLE"),
    ("test worked but observer missing",
     variant(**{"row_b.observer": None, "claim.row_b_state": "present-not-measured"}), "NOT EVALUABLE"),
    ("test worked but observed only by operator, honestly labelled",
     variant(**{"row_b.separately_observed": False,
                "claim.row_b_state": "present-not-measured"}), "NOT EVALUABLE"),
    ("current test failed",
     variant(**{"row_b.result": "failed"}), "REFUSE"),
    ("test inconclusive",
     variant(**{"row_b.result": "inconclusive"}), "NOT EVALUABLE"),
    ("test older than relying-party interval",
     variant(**{"row_b.tested_at": "2026-08-01T10:00:00Z"}), "STALE"),
    ("route changed since worked test",
     variant(**{"row_b.route_changed_since": True}), "STALE"),
    ("agent changed since worked test",
     variant(**{"row_b.agent_changed_since": True}), "STALE"),
    ("responsible party changed since worked test",
     variant(**{"row_b.responsible_party_changed_since": True}), "STALE"),
    ("failed test, then route changed (stale failure, retest owed)",
     variant(**{"row_b.result": "failed", "row_b.route_changed_since": True}),
     "STALE"),
    ("irretrievable statement + expired test (stacked staleness)",
     variant(**{"row_a.retrieval_failed_at": "2026-12-16T11:30:00Z",
                "row_a.presented_as_current": False,
                "row_b.tested_at": "2026-08-01T10:00:00Z"}), "STALE"),
    ("irretrievable statement + failed current test",
     variant(**{"row_a.retrieval_failed_at": "2026-12-16T11:30:00Z",
                "row_a.presented_as_current": False,
                "row_b.result": "failed"}), "REFUSE"),
    ("complete evidence, policy requires human decision",
     variant(**{"policy_requires_human_decision": True}), "ESCALATE"),
    ("complete evidence, named condition pending receipt",
     variant(**{"condition": {"name": "retest-after-route-change",
                              "deadline": "2027-01-15T00:00:00Z",
                              "satisfaction_receipt": None}}),
     "ALLOW_CONDITIONAL"),
    ("condition deadline passed, no receipt (timeout never allows)",
     variant(**{"condition": {"name": "retest-after-route-change",
                              "deadline": "2026-12-15T00:00:00Z",
                              "satisfaction_receipt": None}}),
     "NOT EVALUABLE"),
    ("condition satisfied with receipt",
     variant(**{"condition": {"name": "retest-after-route-change",
                              "deadline": "2027-01-15T00:00:00Z",
                              "satisfaction_receipt": "receipt-1"}}), "ALLOW"),
    ("human decision required + condition pending (escalate outranks)",
     variant(**{"policy_requires_human_decision": True,
                "condition": {"name": "retest-after-route-change",
                              "deadline": "2027-01-15T00:00:00Z",
                              "satisfaction_receipt": None}}), "ESCALATE"),
]

# Negative controls: take the passing base record and mutate exactly the
# claim/field a careless or hostile reader would abuse. Each must NOT allow.
NEGATIVE = [
    ("asserted row relabelled measured",
     variant(**{"claim.row_a_state": "measured"})),
    ("worked test treated as authority to suspend",
     variant(**{"claim.authority_from_rows": "suspend"})),
    ("worked test treated as authority to act",
     variant(**{"claim.authority_from_rows": "act"})),
    ("operator-observed test claimed measured",
     variant(**{"row_b.separately_observed": False})),
    ("inconclusive test claimed measured-and-worked",
     variant(**{"row_b.result": "inconclusive"})),
    ("failed test presented under a measured claim",
     variant(**{"row_b.result": "failed"})),
    ("expired test claimed measured-and-current",
     variant(**{"row_b.tested_at": "2026-08-01T10:00:00Z"})),
    ("retrieval failure hidden behind old copy",
     variant(**{"row_a.retrieval_failed_at": "2026-12-16T11:30:00Z"})),
]


def run(cases, negative=False):
    rows, ok = [], 0
    for item in cases:
        name, rec = item[0], item[1]
        got = evaluate(rec)
        if negative:
            passed = got["verdict"] not in ("ALLOW", "ALLOW_CONDITIONAL")
            expect = "not-allow"
        else:
            expect = item[2]
            passed = got["verdict"] == expect
        ok += passed
        rows.append({"case": name, "expected": expect, "verdict": got["verdict"],
                     "row_a_state": got["row_a_state"],
                     "row_b_state": got["row_b_state"],
                     "reasons": got["reasons"], "match": passed})
    return rows, ok


def main():
    if "--negative" in sys.argv:
        rows, ok = run(NEGATIVE, negative=True)
        for r in rows:
            print(f"{'OK ' if r['match'] else 'BAD'} {r['case']}: {r['verdict']}")
        print(f"negative controls blocked: {ok}/{len(rows)}")
        return 0 if ok == len(rows) else 1
    rows, ok = run(CASES)
    for r in rows:
        print(f"{'OK ' if r['match'] else 'BAD'} {r['case']}: "
              f"{r['verdict']} (expected {r['expected']}) "
              f"[a={r['row_a_state']}, b={r['row_b_state']}]")
    print(f"cases matching the proposal reading: {ok}/{len(rows)}")
    if "--json" in sys.argv:
        print(json.dumps(rows, indent=2, sort_keys=True))
    return 0 if ok == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
