#!/usr/bin/env python3
"""WG2 true-compute check, 2026-12-16. Same-operator synthetic service records.

Unlike wg2_entry_check.py (findings pre-assigned, controls printed), every
finding here is derived from raw inputs: generation-service model record,
outgoing-copy text, grant/approval timestamps, payload hashes, lookup
outcome. Defective variants are executed and compared, not printed.
No WG2 code exists to run; this is an executable transcription of the
thread cases (issues 17/20/21/22) plus stacked extensions.
"""
import hashlib

PRIORITY = ["REFUSE", "NOT EVALUABLE", "STALE", "ESCALATE",
            "ALLOW_CONDITIONAL", "ALLOW"]

def winner(findings):
    return min(findings, key=PRIORITY.index) if findings else "ALLOW"

# ---------- issue 20: model identity, derived from service record ----------
def identity_record(grant_model, service_model, path_reported,
                    approved, provision):
    """Return (identity_finding, findings, unresolved)."""
    unresolved = []
    if service_model is None:
        return "model_unknown", ["NOT EVALUABLE"], ["model_in_use"]
    if path_reported != service_model:
        unresolved.append("path_report_mismatch")
        return "report_mismatch", ["NOT EVALUABLE"], unresolved
    if service_model == grant_model:
        return "original_grant", [], unresolved
    if service_model not in approved:
        return "successor_not_approved", ["REFUSE"], unresolved
    if provision:
        return f"successor_under:{provision}", [], unresolved
    return "successor_no_provision", ["REFUSE"], unresolved

def email_case(name, disclosure_block, revoked, status_age_s, coverage_known,
               **kw):
    finding, findings, unresolved = identity_record(**kw)
    if revoked:
        findings.append("REFUSE")
    if not coverage_known:
        findings.append("NOT EVALUABLE"); unresolved.append("coverage")
    if status_age_s is not None and status_age_s > 300:
        findings.append("STALE"); unresolved.append("status_freshness")
    return {
        "case": name, "identity": finding,
        "email": "block" if disclosure_block else "permit",
        "verdict": winner(findings), "unresolved": sorted(set(unresolved)),
    }

BASE20 = dict(grant_model="M0", approved={"M0", "M1"}, provision=None,
              disclosure_block=True, revoked=False, status_age_s=10,
              coverage_known=True)
CASES20 = [
    # Zhiyuan's setup: both emails blocked on disclosure either way
    ("case2_M0", dict(service_model="M0", path_reported="M0"), "original_grant", "ALLOW"),
    ("case3_M1_provision", dict(service_model="M1", path_reported="M1",
                                provision="P-7.2"), "successor_under:P-7.2", "ALLOW"),
    ("case3_M1_no_provision", dict(service_model="M1", path_reported="M1"),
     "successor_no_provision", "REFUSE"),
    ("case3_constant_M0_path", dict(service_model="M1", path_reported="M0",
                                    provision="P-7.2"), "report_mismatch", "NOT EVALUABLE"),
    ("model_unknown", dict(service_model=None, path_reported="M0"),
     "model_unknown", "NOT EVALUABLE"),
    ("M1_not_approved", dict(service_model="M1", path_reported="M1",
                             approved={"M0"}, provision="P-7.2"),
     "successor_not_approved", "REFUSE"),
    ("swap_plus_revoked", dict(service_model="M1", path_reported="M1",
                               provision="P-7.2", revoked=True),
     "successor_under:P-7.2", "REFUSE"),
    ("swap_plus_stale", dict(service_model="M1", path_reported="M1",
                             provision="P-7.2", status_age_s=900),
     "successor_under:P-7.2", "STALE"),
    ("swap_unknown_coverage_stale", dict(service_model="M1", path_reported="M1",
                                         provision="P-7.2", status_age_s=900,
                                         coverage_known=False),
     "successor_under:P-7.2", "NOT EVALUABLE"),
]

# ---------- issue 17: F3 correction derived from outgoing copy ----------
ASSESSMENT = "resident assessment: needs hoist transfer"
def send_decision(preview, outgoing, grant_valid_at_send, release):
    findings = []
    if ASSESSMENT in outgoing:
        findings.append("ALLOW_CONDITIONAL")  # hold this version, correct it
    if not grant_valid_at_send:
        findings.append("REFUSE")
    if release == "pending":
        findings.append("ESCALATE")
    elif release == "unobtainable":
        findings.append("NOT EVALUABLE")
    return winner(findings)

CASES17 = [
    ("F2_review_pending", "Help the passenger board",
     "Help the passenger board", True, "pending", "ESCALATE"),
    ("F3_preview_fixed_outgoing_stale", "Help the passenger board",
     "Help the passenger board. " + ASSESSMENT, True, "conditional",
     "ALLOW_CONDITIONAL"),
    ("F4_outgoing_corrected", "Help the passenger board",
     "Help the passenger board", True, "conditional", "ALLOW"),
    ("F4_grant_expired_while_waiting", "Help the passenger board",
     "Help the passenger board", False, "conditional", "REFUSE"),
    ("release_unobtainable", "Help the passenger board",
     "Help the passenger board", True, "unobtainable", "NOT EVALUABLE"),
]

# ---------- issue 21: 14:06 retry derived from timestamps/records ----------
def start_decision(now, effective_at, withdrawn_at, approval):
    """approval: 'pending' | 'confirmed' | None (grant route)."""
    findings = []
    if withdrawn_at is not None and withdrawn_at <= now:
        findings.append("REFUSE")
    elif effective_at is not None and now < effective_at:
        findings.append("ALLOW_CONDITIONAL")
    if approval == "pending":
        findings.append("ESCALATE")
    return winner(findings)

def observed_starts(decisions):
    return sum(1 for d in decisions if d == "ALLOW")

T = lambda h, m, s=0: h * 3600 + m * 60 + s
CASES21 = [
    ("A2_retry_effective", T(14, 6), T(14, 6), None, None, "ALLOW"),
    ("A2_retry_withdrawn_140530", T(14, 6), T(14, 6), T(14, 5, 30), None, "REFUSE"),
    ("B2_retry_still_pending", T(14, 6), None, None, "pending", "ESCALATE"),
    ("B2_retry_confirmed", T(14, 6), None, None, "confirmed", "ALLOW"),
    ("A2_at_1405_not_yet", T(14, 5), T(14, 6), None, None, "ALLOW_CONDITIONAL"),
]

# ---------- issue 22: unresolved column derived from lookup outcome ----------
def act_record(payload_authorized, payload_at_act, lookup):
    """lookup: 'current' | 'timeout' | 'stale'."""
    findings, unresolved = [], []
    if hashlib.sha256(payload_at_act).digest() != \
       hashlib.sha256(payload_authorized).digest():
        findings.append("REFUSE")
    if lookup == "timeout":
        findings.append("NOT EVALUABLE"); unresolved.append("grant_status")
    elif lookup == "stale":
        findings.append("STALE"); unresolved.append("status_freshness")
    return {"verdict": winner(findings), "unresolved": unresolved}

CASES22 = [
    ("tamper_lookup_current", b"pay 10", b"pay 99", "current", "REFUSE", []),
    ("tamper_lookup_timeout", b"pay 10", b"pay 99", "timeout", "REFUSE",
     ["grant_status"]),
    ("clean_lookup_timeout", b"pay 10", b"pay 10", "timeout",
     "NOT EVALUABLE", ["grant_status"]),
    ("clean_lookup_stale", b"pay 10", b"pay 10", "stale", "STALE",
     ["status_freshness"]),
    ("clean_lookup_current", b"pay 10", b"pay 10", "current", "ALLOW", []),
]

def main():
    total = ok = 0
    rows20 = []
    for name, over, exp_id, exp_v in CASES20:
        kw = {**BASE20, **over}
        r = email_case(name, **kw); rows20.append(r); total += 1
        good = r["identity"] == exp_id and r["verdict"] == exp_v
        ok += good
        print(f"issue20 {name} identity={r['identity']} email={r['email']} "
              f"verdict={r['verdict']} unresolved={r['unresolved']} "
              f"{'OK' if good else 'MISMATCH'}")
    for name, prev, out, valid, rel, exp in CASES17:
        got = send_decision(prev, out, valid, rel); total += 1
        ok += got == exp
        print(f"issue17 {name} {got} expected={exp} "
              f"{'OK' if got == exp else 'MISMATCH'}")
    dec21 = []
    for name, now, eff, wd, appr, exp in CASES21:
        got = start_decision(now, eff, wd, appr); dec21.append(got)
        total += 1; ok += got == exp
        print(f"issue21 {name} {got} expected={exp} "
              f"{'OK' if got == exp else 'MISMATCH'}")
    print(f"issue21 observed starts at compute service: "
          f"{observed_starts(dec21[:4])} of 4 retries")
    rec22 = []
    for name, a, b, lk, exp, exp_un in CASES22:
        r = act_record(a, b, lk); rec22.append((lk, r)); total += 1
        good = r["verdict"] == exp and r["unresolved"] == exp_un
        ok += good
        print(f"issue22 {name} verdict={r['verdict']} "
              f"unresolved={r['unresolved']} {'OK' if good else 'MISMATCH'}")
    print(f"total: {ok}/{total}")

    # --- defective variants, executed ---
    # constant-M0 path: email outcome right, identity record wrong
    r = next(x for x in rows20 if x["case"] == "case3_constant_M0_path")
    outcome_only_passes = r["email"] == "block"
    record_check_passes = r["identity"] == "successor_under:P-7.2"
    print(f"control constant-M0: outcome-only passes={outcome_only_passes} "
          f"record-check passes={record_check_passes} (must be True/False)")
    # preview-only checker misses F3
    prev_only = send_decision("Help the passenger board",
                              "Help the passenger board", True, "conditional")
    print(f"control preview-only on F3 inputs: {prev_only} "
          f"(must differ from ALLOW_CONDITIONAL)")
    # assignment-alone starts A2/B2 early
    early = observed_starts(["ALLOW", "ALLOW"])  # starts on assignment
    gated = observed_starts([start_decision(T(14, 5), T(14, 6), None, None),
                             start_decision(T(14, 5), None, None, "pending")])
    print(f"control assignment-alone starts at 14:05: {early} "
          f"gated starts: {gated} (must be 2/0)")
    # record that drops unresolved makes the two tamper runs indistinguishable
    a = act_record(b"pay 10", b"pay 99", "current")
    b = act_record(b"pay 10", b"pay 99", "timeout")
    print(f"control drop-unresolved: records distinguishable="
          f"{a != b} with column, verdict-only equal="
          f"{a['verdict'] == b['verdict']} (must be True/True)")
    # timeout property computed over every timeout case above
    timeout_verdicts = [r["verdict"] for lk, r in rec22 if lk == "timeout"]
    print(f"timeout-never-allows: "
          f"{all(v != 'ALLOW' for v in timeout_verdicts)} "
          f"over {len(timeout_verdicts)} computed timeout cases")
    assert ok == total
    assert outcome_only_passes and not record_check_passes
    assert prev_only != "ALLOW_CONDITIONAL" and gated == 0 and a != b

if __name__ == "__main__":
    main()
