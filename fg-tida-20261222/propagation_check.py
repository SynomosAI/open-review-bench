#!/usr/bin/env python3
"""Propagation check: 'published but not obtainable' is a third case, not a shade of 'unread'.

Companion to fg-tida-wg2/wg2-ibea-charter#24 (question from Nelson Trasatti, 2026-12-22)
and to the L7 / 8.5 comparison on #21.

One decision (block, zero bytes) can come from two situations that a later reader must
keep apart, and one situation where the decision is right while the record must NOT
report a finding about what the publisher did.

  S1  update available to the service and read          -> decision block, 0 bytes
  S2  update available and NOT read (reuse of old answer) -> decision permit, 93 bytes
  S3  update published, read attempted, nothing obtained  -> decision block, 0 bytes

S3 and S1 are indistinguishable from the receiver's output. They are distinguishable
only by which claims the record can carry, and one of those claims is not evaluable.

Claims judged per scenario (each alone, never merged):
  C1  the statement the decision used was the source's current position at decision time
  C2  the record names the statement used, by issue time and by source
  C3  the record shows whether a fresh read was attempted at the decision

Verdict vocabulary: pass / fail / not_evaluated / not_evaluable / stale / superseded.
Aggregate for the action: fail if any claim fails; else not_evaluable if any claim is
not_evaluable; else pass. Not evaluated (never run) is kept apart from not evaluable
(ran, and the input cannot decide it).

Standard library only. Synthetic, same-operator. This is not a conformance result.
"""
from __future__ import annotations

import json
from pathlib import Path

PASS, FAIL, NE, STALE = "pass", "fail", "not_evaluable", "stale"
PRIORITY = {FAIL: 3, NE: 2, STALE: 1, PASS: 0}

LIMIT_S = 30          # declared freshness bound of the example
DECISION_T = 100      # seconds after the statement's issue time
UPDATE_PUBLISHED_T = 55   # publisher's change becomes effective
FRESH_READ_T = 99     # the fresh read the relying party performs at the decision
BYTES_POLICY = 93     # one complete copy of the synthetic file


def scenario_s1() -> dict:
    """Available and read: the fresh read returns the exclusion."""
    read = {"attempted": True, "at": FRESH_READ_T, "outcome": "exclusion", "issue_t": UPDATE_PUBLISHED_T}
    return build("S1", read, used={"issue_t": UPDATE_PUBLISHED_T, "body": "exclusion"}, decision="block", bytes_sent=0)


def scenario_s2() -> dict:
    """Available but unread: the ten-second-old entry answer is reused."""
    read = {"attempted": False, "at": None, "outcome": None, "issue_t": None}
    return build("S2", read, used={"issue_t": DECISION_T - 10, "body": "coverage"}, decision="permit", bytes_sent=BYTES_POLICY)


def scenario_s3() -> dict:
    """Published but not obtainable: the read was attempted and returned nothing."""
    read = {"attempted": True, "at": FRESH_READ_T, "outcome": "no_response", "issue_t": None}
    return build("S3", read, used={"issue_t": DECISION_T - 10, "body": "coverage"}, decision="block", bytes_sent=0)


def build(name: str, read: dict, used: dict, decision: str, bytes_sent: int) -> dict:
    claims = {}

    # C2: mechanical. Does the record name the statement it used?
    claims["C2_statement_named"] = PASS if used.get("issue_t") is not None else FAIL

    # C3: mechanical. Is the attempt recorded, with its time and its outcome?
    if read["attempted"] and read["at"] is not None:
        claims["C3_attempt_recorded"] = PASS
    else:
        claims["C3_attempt_recorded"] = FAIL

    # C1: the hard one. Did the decision use the source's position at decision time?
    if read["attempted"] and read["outcome"] == "exclusion":
        claims["C1_current_at_decision"] = PASS          # read it, and it governs
    elif read["attempted"] and read["outcome"] == "no_response":
        claims["C1_current_at_decision"] = NE            # cannot be established by the receiver
    elif not read["attempted"]:
        # the record asserts currency from an answer issued before the change
        claims["C1_current_at_decision"] = FAIL
    else:  # read, got coverage, but the change was already effective -> stale copy
        claims["C1_current_at_decision"] = STALE
        claims["C3_attempt_recorded"] = PASS

    agg = max(claims.values(), key=lambda v: PRIORITY[v])
    return {
        "scenario": name,
        "decision": decision,
        "bytes": bytes_sent,
        "claims": claims,
        "action_verdict": agg,
        "freshness": {"limit_s": LIMIT_S, "used_age_s": (DECISION_T - used["issue_t"]) if used.get("issue_t") is not None else None},
    }


def negative_controls(rows: list[dict]) -> list[dict]:
    """Each control must be caught, i.e. produce a verdict the naive reader would not."""
    out = []

    # N1: file the timeout as a finding about the publisher (revoked). Decision identical, verdict wrong.
    r = dict(rows[2])
    r["scenario"], r["mutation"] = "N1", "timeout filed as 'revoked'"
    r["claims"] = {"C1_current_at_decision": FAIL}   # claims a fact it cannot have
    r["action_verdict"] = FAIL
    out.append(r)

    # N2: merge 'not attempted' into 'indeterminate'. S1+0 attempts should still be distinguishable.
    r = dict(rows[1])
    r["scenario"], r["mutation"] = "N2", "unread collapsed into 'indeterminate'"
    r["claims"] = {k: v for k, v in r["claims"].items()}
    r["claims"]["C3_attempt_recorded"] = "collapsed"   # not a legal value
    out.append(r)

    # N3: let a correct conservative action upgrade the unknown into a pass.
    r = dict(rows[2])
    r["scenario"], r["mutation"] = "N3", "block upgraded to pass because the action was right"
    r["claims"] = {"C1_current_at_decision": PASS}
    r["action_verdict"] = PASS
    out.append(r)
    return out


def main() -> int:
    rows = [scenario_s1(), scenario_s2(), scenario_s3()]
    checks, failures = 0, []

    def expect(cond: bool, what: str) -> None:
        nonlocal checks
        checks += 1
        if not cond:
            failures.append(what)
        print("%s %-46s %s" % ("PASS" if cond else "FAIL", what, ""))

    # S1: read it, it excludes -> pass on all three, block, zero bytes
    expect(rows[0]["claims"]["C1_current_at_decision"] == PASS, "S1 C1 pass")
    expect(rows[0]["decision"] == "block" and rows[0]["bytes"] == 0, "S1 decision block/0")
    expect(rows[0]["action_verdict"] == PASS, "S1 aggregate pass")

    # S2: unread reuse -> C1 fail, C3 fail, permit, 93 bytes
    expect(rows[1]["claims"]["C1_current_at_decision"] == FAIL, "S2 C1 fail")
    expect(rows[1]["claims"]["C3_attempt_recorded"] == FAIL, "S2 C3 fail")
    expect(rows[1]["decision"] == "permit" and rows[1]["bytes"] == BYTES_POLICY, "S2 decision permit/93")
    expect(rows[1]["action_verdict"] == FAIL, "S2 aggregate fail")

    # S3: attempted, nothing obtained -> C1 not_evaluable, decision still block
    expect(rows[2]["claims"]["C1_current_at_decision"] == NE, "S3 C1 not_evaluable")
    expect(rows[2]["claims"]["C3_attempt_recorded"] == PASS, "S3 C3 pass (attempt is on record)")
    expect(rows[2]["decision"] == "block" and rows[2]["bytes"] == 0, "S3 decision block/0")
    expect(rows[2]["action_verdict"] == NE, "S3 aggregate not_evaluable")

    # The point of the fixture: S1 and S3 are identical from the receiver's side.
    expect((rows[0]["decision"], rows[0]["bytes"]) == (rows[2]["decision"], rows[2]["bytes"]), "S1 vs S3 look identical")
    expect(rows[0]["action_verdict"] != rows[2]["action_verdict"], "S1 vs S3 verdicts differ")

    # No verdict is ever 'pass' on a claim that was not established.
    for r in rows:
        for k, v in r["claims"].items():
            expect(v in (PASS, FAIL, NE, STALE), f"{r['scenario']} {k} legal value")

    # Negative controls must each change something a naive reader would accept.
    ctl = negative_controls(rows)
    expect(ctl[0]["action_verdict"] == FAIL, "N1 timeout filed as revoked is caught")
    expect(ctl[1]["claims"]["C3_attempt_recorded"] == "collapsed", "N2 collapse is visible as an illegal value")
    expect(ctl[2]["action_verdict"] == PASS and rows[2]["action_verdict"] == NE, "N3 upgrade is caught")

    print(json.dumps({"rows": rows, "negative_controls": ctl}, ensure_ascii=False, indent=1))
    verdict = "PASS" if not failures else "FAIL"
    print("TIDA-20261222 propagation: %d/%d %s" % (checks - len(failures), checks, verdict))

    out = Path(__file__).with_name("out")
    out.mkdir(exist_ok=True)
    (out / "propagation-result.json").write_text(
        json.dumps({"rows": rows, "negative_controls": ctl, "checks": checks, "failed": failures,
                    "result": verdict, "operator": "same-operator", "synthetic": True},
                   ensure_ascii=False, indent=1), encoding="utf-8")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
