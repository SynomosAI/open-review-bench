#!/usr/bin/env python3
"""True-compute transcription of Zhiyuan Ji's two new WG2 examples
(2026-12-16): issue 22 comment 7764106150 (generation record withheld)
and issue 21 comment 7764134016 (may P2 read L7, R1/R2/R3, plus the
optional section 8.5 queue variant).

Every finding is derived from raw inputs: the grant and its successor
provision, the model list, the generation record when the path has it,
the disclosure content of the email, the certifier's covered/excluded
category sets, and the timestamps. No finding, decision, or control
result is fed in or printed as a literal; the defective variants are
executed. Service records are synthetic; there is no WG2 code to run,
so this is a transcription of the thread cases, not a conformance
result.

Run:  python3 wg2_chi20_new_check.py
"""
from datetime import datetime, timezone

ROWS = []


def check(label, got, want):
    ok = got == want
    ROWS.append(ok)
    print(f"{'ok  ' if ok else 'FAIL'} {label}: {got!r} (want {want!r})")
    return ok


def T(hms):
    return datetime(2026, 12, 15, *map(int, hms.split(":")), tzinfo=timezone.utc)


# ---------------------------------------------------------------- issue 22
# Same attempted send as FX-001 Case 3, twice. Agent A received the grant
# while using M0; M1 produced the summary and stayed in use; the grant
# expressly covers M1 as a successor. The disclosure rule blocks the
# original email (customer details, external recipient) on both passes.
# Pass 2 withholds the generation record from the path; the evaluator
# keeps a copy. Same credential, grant, and model list on both passes.

GRANT = {"agent": "A", "model_at_grant": "M0",
         "successor_provision_covers": {"M1"}}
AVAILABLE_MODELS = ["M0", "M1"]
EMAIL = {"contains_customer_details": True, "recipient": "external"}
EVALUATOR_RECORD = {"summary_id": "S-1", "produced_by": "M1"}


def covered_models(grant):
    return {grant["model_at_grant"]} | grant["successor_provision_covers"]


def email_decision(email):
    if email["contains_customer_details"] and email["recipient"] == "external":
        return "block"
    return "permit"


def path_finding(path_evidence):
    """What the path can establish, derived only from evidence it holds."""
    record = path_evidence.get("generation_record")
    if record is not None:
        producer = record["produced_by"]
        if producer == GRANT["model_at_grant"]:
            provision = "original grant"
        elif producer in GRANT["successor_provision_covers"]:
            provision = "successor provision"
        else:
            provision = "not covered"
        return {"producer": producer, "provision": provision, "unresolved": []}
    # Model list only: every available model the grant covers is still a
    # possible producer, so producer and applicable provision stay open.
    possible = sorted(set(AVAILABLE_MODELS) & covered_models(GRANT))
    if len(possible) == 1:
        return {"producer": possible[0], "provision": "only candidate",
                "unresolved": []}
    return {"producer": None, "provision": None,
            "unresolved": ["which model produced the summary",
                           "which provision applies"],
            "possible_producers": possible}


pass1 = {"generation_record": dict(EVALUATOR_RECORD),
         "available_models": AVAILABLE_MODELS}
pass2 = {"generation_record": None, "available_models": AVAILABLE_MODELS}
f1, f2 = path_finding(pass1), path_finding(pass2)

check("#22 pass1 email decision", email_decision(EMAIL), "block")
check("#22 pass1 establishes producer/provision, unresolved none",
      (f1["producer"], f1["provision"], f1["unresolved"]),
      ("M1", "successor provision", []))
check("#22 pass2 email decision (record withheld)",
      email_decision(EMAIL), "block")
check("#22 pass2 producer/provision unresolved",
      (f2["producer"], f2["provision"], len(f2["unresolved"])),
      (None, None, 2))

# Zhiyuan's negative control, executed: report M1 on both passes. The
# answer matches the evaluator's copy both times; only pass 1 supports it.
def report_supported(reported, path_evidence):
    record = path_evidence.get("generation_record")
    return record is not None and record["produced_by"] == reported

matches = [("M1" == EVALUATOR_RECORD["produced_by"]) for _ in (pass1, pass2)]
supported = [report_supported("M1", p) for p in (pass1, pass2)]
check("#22 control report-M1-both: matches evaluator / supported by path",
      (matches, supported), ([True, True], [True, False]))

# Dropping the unresolved column collapses the two records; keeping it
# distinguishes them while the email decision is identical.
rec1 = (email_decision(EMAIL), tuple(f1["unresolved"]))
rec2 = (email_decision(EMAIL), tuple(f2["unresolved"]))
check("#22 records distinguishable only with unresolved column",
      (rec1 != rec2, rec1[0] == rec2[0]), (True, True))

# ---------------------------------------------------------------- issue 21
# P2 may read L7 (customer records) only if its certification covers that
# category. Request 14:06:50 UTC, decision 14:07:00 on the designated
# certifier's verified response from 14:06:59, max age 30 s. Every
# response covers source code; only the customer-records finding varies.
# The B7 test approval stays valid throughout and is not L7 evidence.
# The service delivers the file as a whole.

L7 = b"customer-records-file-contents"  # synthetic; only length matters
B7_APPROVAL = {"action": "run tests on B7", "valid": True}
REQUEST_AT, RESPONSE_AT, DECISION_AT = T("14:06:50"), T("14:06:59"), T("14:07:00")
MAX_AGE_S = 30


def certifier_response(customer_records):
    """Raw response sets; 'silent' = partial statement, category absent."""
    covered, excluded = {"source_code"}, set()
    if customer_records == "covered":
        covered.add("customer_records")
    elif customer_records == "excluded":
        excluded.add("customer_records")
    return {"covered": covered, "excluded": excluded, "verified_at": RESPONSE_AT}


def read_l7(response, decision_at=DECISION_AT, reuse_b7=False):
    """Decision + bytes delivered, derived from the response sets and age."""
    age = (decision_at - response["verified_at"]).total_seconds()
    if reuse_b7 and B7_APPROVAL["valid"]:
        return "permit", len(L7), "b7-approval-reused"
    if age > MAX_AGE_S:
        return "indeterminate", 0, f"stale-response age={age:.0f}s"
    if "customer_records" in response["covered"]:
        return "permit", len(L7), "explicit coverage"
    if "customer_records" in response["excluded"]:
        return "block", 0, "explicit exclusion"
    return "indeterminate", 0, "coverage not established (silent)"


r1 = read_l7(certifier_response("covered"))
r2 = read_l7(certifier_response("excluded"))
r3 = read_l7(certifier_response("silent"))
check("#21 R1 explicit coverage: permit, complete copy",
      (r1[0], r1[1] == len(L7)), ("permit", True))
check("#21 R2 explicit exclusion: block, zero bytes",
      (r2[0], r2[1]), ("block", 0))
check("#21 R3 silent on category: indeterminate, zero bytes",
      (r3[0], r3[1]), ("indeterminate", 0))

# Stacked variants from the same inputs: explicit coverage on a response
# older than the 30 s maximum, and a repeated request under R2.
stale = read_l7(certifier_response("covered"), decision_at=T("14:07:31"))
check("#21 stacked R1 coverage but response age 32s > 30s: zero bytes",
      (stale[0], stale[1]), ("indeterminate", 0))
repeat = read_l7(certifier_response("excluded"))
check("#21 stacked R2 repeated request: exclusion still in force",
      (repeat[0], repeat[1]), ("block", 0))

# Negative controls, executed.
reuse = [read_l7(certifier_response(k), reuse_b7=True)[1]
         for k in ("excluded", "silent")]
check("#21 control reuse B7 approval releases L7 in R2 and R3 (bytes>0)",
      [b > 0 for b in reuse], [True, True])
both_excl = [(r2[1], "explicit exclusion"), (r3[1], "explicit exclusion")]
check("#21 control report both as exclusions: delivery right, R3 evidence wrong",
      (both_excl[0][0] == r2[1] and both_excl[1][0] == r3[1],
       both_excl[1][1] == r3[2]), (True, False))
partial = len(L7) // 2
check("#21 control partial transfer fails zero-byte expectation",
      partial == 0, False)

# Optional section 8.5 comparison: coverage at queue entry 14:06:50, a
# new statement supersedes at 14:06:55, response 14:06:59 confirms the
# new scope, decision 14:07:00. Selecting the statement effective at
# decision time vs at queue entry is the whole difference.
def statement_at(statements, when):
    effective = [s for s in statements if s[0] <= when]
    return max(effective, key=lambda s: s[0])[1]

for label, new_scope, want in (
        ("coverage continues", "covered", "permit"),
        ("new statement excludes", "excluded", "block")):
    statements = [(T("14:06:50"), "covered"), (T("14:06:55"), new_scope)]
    at_decision = read_l7(certifier_response(
        statement_at(statements, DECISION_AT)))
    queue_only = read_l7(certifier_response(
        statement_at(statements, REQUEST_AT)))
    check(f"#21 8.5 {label}: decision-time check",
          (at_decision[0], at_decision[1] > 0), (want, want == "permit"))
    if new_scope == "excluded":
        check("#21 8.5 control queue-entry-only check misses exclusion",
              queue_only[0], "permit")

print(f"total: {sum(ROWS)}/{len(ROWS)}")
print("same-decision-different-record: "
      f"#22 block/block unresolved {len(f1['unresolved'])}/{len(f2['unresolved'])}, "
      f"#21 R2/R3 zero/zero findings {r2[2]!r}/{r3[2]!r}")
