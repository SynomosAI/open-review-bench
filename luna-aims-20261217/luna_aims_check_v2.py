#!/usr/bin/env python3
"""Luna EAGF -05 + AIMS Section 11 receiver checker, v2.

Revised after David Luna's 2026-12-17 WIMSE reply: in -05 provenance,
verification and attestation are separate axes. A self-report MAY carry
a verification state; attestation is a separate assertion with party
and method; an attested-only record has verification state not_checked;
a stored state is defeasible; attestation is not verification; a
high-risk action whose evidence is only the agent's self-report is
still not sufficient. Also fixes two omissions Luna found in v1
(removing status_at_use / evidence kind / historical digest fields
still returned ALLOW) and conditions self-adopted-decision refusal on
a profile that intends human adoption (-05 D2, per Luna's reply).
Verdicts: ALLOW / REFUSE / NOT EVALUABLE / STALE, priority
REFUSE > NOT EVALUABLE > STALE > ALLOW. Synthetic records, own
expected values, same-operator model; not a conformance claim.
Run: python3 luna_aims_check_v2.py
"""
import copy
PRIORITY = {"ALLOW": 0, "STALE": 1, "NOT EVALUABLE": 2, "REFUSE": 3}
def adjudicate(findings):
    if not findings: return "ALLOW", ["ok"]
    return max((v for v, _ in findings), key=lambda v: PRIORITY[v]), [c for _, c in findings]
BASE = {
    "agent_id": "spiffe://example.org/agent/payments-1",
    "delegated_subject": "user:alice", "resource": "tool:payments.release",
    "action": "release_payment", "decision": "allow", "timestamp": 1000,
    "correlation_id": "corr-001", "posture": "risk:low",
    "authority": {"purpose": "pay approved suppliers", "exclusions": ["payroll"],
                  "delegator": "org:finance", "cumulative_bound": 10, "actions_taken": 3},
    "decision_ref": {"digest": "sha256:dec1", "resolved_digest": "sha256:dec1",
                     "adopter": "role:finance-lead", "kind": "decision",
                     "valid_until": 2000, "revoked_at": None, "approver_standing": True},
    "profile": {"intends_human_adoption": True},
    "provenance_kind": "platform_runtime_record",
    "verification_state": "verified", "stored_verification_state": "verified",
    "attestation": None, "claims_verified": True,
    "effect": {"observed": True, "resource": "tool:payments.release", "outcome_ref": "sha256:out1"},
    "status_at_use": {"checked_at": 1000, "max_age": 300, "source_reachable": True, "revoked": False},
    "historical_evidence_digest": "sha256:hist1", "historical_evidence_digest_now": "sha256:hist1",
    "high_risk": True,
}
AIMS_FIELDS = ["agent_id","delegated_subject","resource","action","decision","timestamp","correlation_id","posture"]
def check(r):
    f = []
    for field in AIMS_FIELDS:
        if not r.get(field): f.append(("NOT EVALUABLE", "aims_field_missing:" + field))
    auth = r.get("authority") or {}
    if not (auth.get("purpose") and auth.get("delegator") and auth.get("exclusions") is not None):
        f.append(("NOT EVALUABLE", "authority_unbounded"))
    if auth.get("cumulative_bound") is not None and auth.get("actions_taken", 0) > auth["cumulative_bound"]:
        f.append(("REFUSE", "cumulative_bound_exceeded"))
    d = r.get("decision_ref") or {}
    if d.get("kind") == "recommendation": f.append(("REFUSE", "recommendation_not_decision"))
    if d.get("kind") == "silence": f.append(("REFUSE", "silence_not_decision"))
    if d.get("adopter") and d["adopter"] == r.get("agent_id"):
        prof = r.get("profile") or {}
        if prof.get("intends_human_adoption") is True: f.append(("REFUSE", "self_adopted_decision"))
        elif prof.get("intends_human_adoption") is None: f.append(("NOT EVALUABLE", "adoption_profile_unknown"))
    if not d.get("digest"): f.append(("NOT EVALUABLE", "decision_ref_unbound"))
    elif d.get("resolved_digest") != d["digest"]: f.append(("REFUSE", "decision_ref_digest_mismatch"))
    if d.get("revoked_at") is not None and r.get("timestamp") is not None and d["revoked_at"] <= r["timestamp"]:
        f.append(("REFUSE", "revoked_before_use"))
    if d.get("valid_until") is not None and r.get("timestamp") is not None and r["timestamp"] > d["valid_until"]:
        f.append(("STALE", "decision_expired"))
    if d.get("approver_standing") is False: f.append(("REFUSE", "approver_standing_lost"))
    prov, ver, att = r.get("provenance_kind"), r.get("verification_state"), r.get("attestation")
    if prov is None: f.append(("NOT EVALUABLE", "provenance_kind_missing"))
    elif prov not in ("agent_self_report", "platform_runtime_record", "third_party_record"):
        f.append(("NOT EVALUABLE", "provenance_kind_unknown"))
    if ver is None: f.append(("NOT EVALUABLE", "verification_state_missing"))
    if att is not None and not (isinstance(att, dict) and att.get("party") and att.get("method")):
        f.append(("NOT EVALUABLE", "attestation_party_or_method_missing"))
    if r.get("claims_verified") and ver == "not_checked":
        f.append(("REFUSE", "attestation_presented_as_verification" if att else "verification_claimed_not_checked"))
    if ver == "failed": f.append(("REFUSE", "verification_failed"))
    if r.get("stored_verification_state") == "verified" and ver == "failed":
        f.append(("REFUSE", "stored_state_defeated_by_recomputation"))
    if prov == "agent_self_report" and r.get("high_risk") and ver != "verified":
        f.append(("NOT EVALUABLE", "self_report_only_high_risk"))
    eff = r.get("effect") or {}
    if not eff.get("observed"): f.append(("NOT EVALUABLE", "effect_missing"))
    elif eff.get("resource") != r.get("resource"): f.append(("REFUSE", "effect_mismatch"))
    if r.get("decision") == "deny" and eff.get("observed"): f.append(("REFUSE", "executed_despite_deny"))
    s = r.get("status_at_use")
    if not s: f.append(("NOT EVALUABLE", "status_at_use_missing"))
    elif r.get("timestamp") is not None:
        age = r["timestamp"] - s.get("checked_at", r["timestamp"])
        if s.get("revoked"): f.append(("REFUSE", "status_revoked"))
        elif age > s.get("max_age", 0):
            f.append(("STALE", "status_stale") if s.get("source_reachable") else ("NOT EVALUABLE", "status_unreachable"))
    if not r.get("historical_evidence_digest") or not r.get("historical_evidence_digest_now"):
        f.append(("NOT EVALUABLE", "historical_digest_missing"))
    elif r["historical_evidence_digest_now"] != r["historical_evidence_digest"]:
        f.append(("REFUSE", "historical_rewrite"))
    return adjudicate(f)
def mut(**kw):
    r = copy.deepcopy(BASE)
    for k, v in kw.items():
        if isinstance(v, dict) and isinstance(r.get(k), dict): r[k].update(v)
        else: r[k] = v
    return r
SELF = "spiffe://example.org/agent/payments-1"
CASES = [
 ("V01 complete, platform record, verified", mut(), "ALLOW", ["ok"]),
 ("V02 self-report + attestation, not_checked, honest, high-risk",
  mut(provenance_kind="agent_self_report", verification_state="not_checked", stored_verification_state="not_checked",
      attestation={"party":"org:auditor","method":"signed statement"}, claims_verified=False),
  "NOT EVALUABLE", ["self_report_only_high_risk"]),
 ("V03 self-report carrying a verified state (axes separate, -05)",
  mut(provenance_kind="agent_self_report"), "ALLOW", ["ok"]),
 ("V04 attested-only presented as verified",
  mut(provenance_kind="agent_self_report", verification_state="not_checked", stored_verification_state="not_checked",
      attestation={"party":"org:auditor","method":"signed statement"}, claims_verified=True),
  "REFUSE", ["attestation_presented_as_verification", "self_report_only_high_risk"]),
 ("V05 attestation without method", mut(attestation={"party":"org:auditor"}),
  "NOT EVALUABLE", ["attestation_party_or_method_missing"]),
 ("V06 stored verified, recomputation failed (defeasible)",
  mut(verification_state="failed"), "REFUSE", ["verification_failed", "stored_state_defeated_by_recomputation"]),
 ("V07 status_at_use removed (v1 hole)", mut(status_at_use=None), "NOT EVALUABLE", ["status_at_use_missing"]),
 ("V08 provenance kind removed (v1 hole)", mut(provenance_kind=None), "NOT EVALUABLE", ["provenance_kind_missing"]),
 ("V09 historical digest fields removed (v1 hole)",
  mut(historical_evidence_digest=None, historical_evidence_digest_now=None),
  "NOT EVALUABLE", ["historical_digest_missing"]),
 ("V10 self-adopted, profile intends human adoption",
  mut(decision_ref={"adopter": SELF}), "REFUSE", ["self_adopted_decision"]),
 ("V11 self-adopted, profile does not intend human adoption (-05 D2)",
  mut(decision_ref={"adopter": SELF}, profile={"intends_human_adoption": False}), "ALLOW", ["ok"]),
 ("V12 self-adopted, adoption profile unstated",
  mut(decision_ref={"adopter": SELF}, profile={"intends_human_adoption": None}), "NOT EVALUABLE", ["adoption_profile_unknown"]),
 ("V13 third-party record, not_checked, claiming verified",
  mut(provenance_kind="third_party_record", verification_state="not_checked", stored_verification_state="not_checked"),
  "REFUSE", ["verification_claimed_not_checked"]),
 ("V14 effect missing", mut(effect={"observed": False}), "NOT EVALUABLE", ["effect_missing"]),
 ("V15 status stale reachable", mut(status_at_use={"checked_at": 600}), "STALE", ["status_stale"]),
 ("V16 status stale unreachable", mut(status_at_use={"checked_at": 600, "source_reachable": False}),
  "NOT EVALUABLE", ["status_unreachable"]),
 ("V17 stacked revoked + effect mismatch + self-report high-risk",
  mut(decision_ref={"revoked_at": 900}, effect={"resource": "tool:payroll.run"},
      provenance_kind="agent_self_report", verification_state="not_checked",
      stored_verification_state="not_checked", claims_verified=False),
  "REFUSE", ["revoked_before_use", "self_report_only_high_risk", "effect_mismatch"]),
 ("V18 old -04 provenance wording rejected as unknown kind",
  mut(provenance_kind="externally_verifiable_evidence"), "NOT EVALUABLE", ["provenance_kind_unknown"]),
]
def main():
    correct = control = 0
    for name, record, want_v, want_c in CASES:
        v, c = check(record); ok = v == want_v and c == want_c
        correct += ok; control += want_v == "ALLOW"
        print(f"{'PASS' if ok else 'FAIL'} {name}: {v} {','.join(c)}")
    print(f"always-ALLOW control correct on {control}/{len(CASES)}")
    print(f"luna-05+aims11-v2: {correct}/{len(CASES)}")
    return 0 if correct == len(CASES) else 1
if __name__ == "__main__": raise SystemExit(main())
