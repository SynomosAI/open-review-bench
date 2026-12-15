#!/usr/bin/env python3
"""Six-value full-chain checker — identity/evidence/freshness/revocation/audit/appeal.
Same-operator synthetic model. Each chain stage emits typed findings;
verdict = highest-priority finding. Missing stage evidence is NOT a pass.
"""
PRIORITY=["REFUSE","NOT_EVALUABLE","STALE","ESCALATE","ALLOW_CONDITIONAL","ALLOW"]
STAGES=["identity","evidence","freshness","revocation","audit","appeal"]

# stage -> {finding: (verdict, reason)}
RULES={
 "identity":{  # registered identity unique, key bound, not swapped
  "unregistered":("NOT_EVALUABLE","identity_unregistered"),
  "key_mismatch":("REFUSE","identity_key_mismatch"),
  "subject_swapped":("REFUSE","identity_subject_swapped"),
  "registry_unreachable":("NOT_EVALUABLE","identity_registry_unreachable"),
  "registry_stale":("STALE","identity_registry_stale")},
 "evidence":{  # recomputable: digest, signature, completeness
  "forged":("REFUSE","evidence_forged"),
  "digest_mismatch":("REFUSE","evidence_digest_mismatch"),
  "missing":("NOT_EVALUABLE","evidence_missing"),
  "unverifiable_format":("NOT_EVALUABLE","evidence_unverifiable"),
  "partial":("NOT_EVALUABLE","evidence_partial")},
 "freshness":{  # true timestamps vs bound; equality allows
  "stale":("STALE","evidence_stale"),
  "future_timestamp":("REFUSE","timestamp_future"),
  "no_timestamp":("NOT_EVALUABLE","timestamp_missing"),
  "clock_untrusted":("NOT_EVALUABLE","clock_untrusted")},
 "revocation":{  # checked_at/source/state; unreachable != not revoked
  "revoked":("REFUSE","credential_revoked"),
  "revoked_before_seal":("REFUSE","revoked_before_seal"),
  "status_unreachable":("NOT_EVALUABLE","revocation_unreachable"),
  "status_stale":("STALE","revocation_stale"),
  "status_missing":("NOT_EVALUABLE","revocation_not_checked")},
 "audit":{  # verdict record itself: obligations, reason codes, digest of inputs
  "record_missing":("NOT_EVALUABLE","audit_record_missing"),
  "obligation_incomplete":("NOT_EVALUABLE","obligation_incomplete"),
  "record_tampered":("REFUSE","audit_record_tampered"),
  "policy_version_unknown":("NOT_EVALUABLE","policy_version_unknown")},
 "appeal":{  # disposition only after evidence stages pass
  "human_required":("ESCALATE","policy_requires_human"),
  "condition_unmet":("ALLOW_CONDITIONAL","named_condition_unmet"),
  "appeal_pending":("ESCALATE","appeal_pending"),
  "appeal_overdue":("STALE","appeal_overdue")},
}
OBLIGATIONS={
 "ALLOW":("enforcement_point",0,["verdict_record","input_digest","policy_version"]),
 "ALLOW_CONDITIONAL":("condition_owner_named",None,["condition","condition_receipt","recheck_result"]),
 "ESCALATE":("escalation_role_named",14400,["escalation_ticket","human_decision","decision_reason"]),
 "REFUSE":("enforcement_point+security_review",86400,["reason_code","evidence_digest","appeal_route"]),
 "NOT_EVALUABLE":("evidence_owner",86400,["missing_list","remediation_receipt"]),
 "STALE":("state_source_owner",3600,["refresh_timestamp","snapshot_digest"]),
}
def verdict(f):
    findings=[]; reasons=[]; stages_hit=[]
    for st in STAGES:
        for k in f.get(st,[]):
            v,r=RULES[st][k]; findings.append(v); reasons.append(r); stages_hit.append(st)
    # freshness computed from true age when given
    if "age" in f:
        if f["age"]>f.get("bound",3600): findings.append("STALE"); reasons.append("evidence_stale"); stages_hit.append("freshness")
        if f["age"]<0: findings.append("REFUSE"); reasons.append("timestamp_future"); stages_hit.append("freshness")
    if not findings: findings.append("ALLOW")
    v=min(findings,key=PRIORITY.index)
    # disposition values require named owner/deadline, else degrade
    if v=="ALLOW_CONDITIONAL" and not f.get("condition_deadline_s"):
        v="NOT_EVALUABLE"; reasons.append("obligation_incomplete")
    if v=="ESCALATE" and not f.get("escalation_role"):
        v="NOT_EVALUABLE"; reasons.append("obligation_incomplete")
    return dict(verdict=v,reasons=sorted(set(reasons)),stages=sorted(set(stages_hit)),findings=findings)

def transition(v,event):
    t={("ALLOW_CONDITIONAL","condition_met"):"ALLOW",("ALLOW_CONDITIONAL","timeout"):"STALE",
       ("ESCALATE","human_approve"):"ALLOW",("ESCALATE","human_reject"):"REFUSE",
       ("ESCALATE","timeout"):"STALE",("REFUSE","appeal_filed"):"ESCALATE",
       ("REFUSE","appeal_upheld"):"REFUSE",("REFUSE","appeal_overturned"):"ALLOW_CONDITIONAL",
       ("STALE","refresh_ok"):"ALLOW",("STALE","refresh_fail"):"NOT_EVALUABLE",
       ("NOT_EVALUABLE","evidence_supplied"):"ALLOW",("NOT_EVALUABLE","timeout"):"NOT_EVALUABLE",
       ("ALLOW","audit_anomaly"):"REFUSE",("ALLOW","revocation_notice"):"REFUSE"}
    return t.get((v,event),v)

C=lambda **k:k
CASES=[
 ("clean_all_stages",{},"ALLOW"),
 # identity
 ("id_unregistered",C(identity=["unregistered"]),"NOT_EVALUABLE"),
 ("id_key_mismatch",C(identity=["key_mismatch"]),"REFUSE"),
 ("id_swapped",C(identity=["subject_swapped"]),"REFUSE"),
 ("id_registry_down",C(identity=["registry_unreachable"]),"NOT_EVALUABLE"),
 ("id_registry_stale",C(identity=["registry_stale"]),"STALE"),
 # evidence
 ("ev_forged",C(evidence=["forged"]),"REFUSE"),
 ("ev_digest_mismatch",C(evidence=["digest_mismatch"]),"REFUSE"),
 ("ev_missing",C(evidence=["missing"]),"NOT_EVALUABLE"),
 ("ev_partial",C(evidence=["partial"]),"NOT_EVALUABLE"),
 ("ev_unverifiable",C(evidence=["unverifiable_format"]),"NOT_EVALUABLE"),
 # freshness
 ("fresh_boundary_eq",C(age=3600),"ALLOW"),
 ("fresh_boundary_over",C(age=3601),"STALE"),
 ("fresh_future",C(age=-60),"REFUSE"),
 ("fresh_no_ts",C(freshness=["no_timestamp"]),"NOT_EVALUABLE"),
 ("fresh_clock_untrusted",C(freshness=["clock_untrusted"]),"NOT_EVALUABLE"),
 # revocation
 ("rev_revoked",C(revocation=["revoked"]),"REFUSE"),
 ("rev_before_seal",C(revocation=["revoked_before_seal"]),"REFUSE"),
 ("rev_unreachable",C(revocation=["status_unreachable"]),"NOT_EVALUABLE"),
 ("rev_stale",C(revocation=["status_stale"]),"STALE"),
 ("rev_not_checked",C(revocation=["status_missing"]),"NOT_EVALUABLE"),
 # audit
 ("audit_record_missing",C(audit=["record_missing"]),"NOT_EVALUABLE"),
 ("audit_tampered",C(audit=["record_tampered"]),"REFUSE"),
 ("audit_policy_unknown",C(audit=["policy_version_unknown"]),"NOT_EVALUABLE"),
 ("audit_obligation_incomplete",C(audit=["obligation_incomplete"]),"NOT_EVALUABLE"),
 # appeal / disposition
 ("appeal_human",C(appeal=["human_required"],escalation_role="duty_officer"),"ESCALATE"),
 ("appeal_human_no_role",C(appeal=["human_required"]),"NOT_EVALUABLE"),
 ("conditional",C(appeal=["condition_unmet"],condition_deadline_s=600),"ALLOW_CONDITIONAL"),
 ("conditional_no_deadline",C(appeal=["condition_unmet"]),"NOT_EVALUABLE"),
 ("appeal_pending",C(appeal=["appeal_pending"],escalation_role="review_board"),"ESCALATE"),
 ("appeal_overdue",C(appeal=["appeal_overdue"]),"STALE"),
 # stacked across stages
 ("stack_revoked+stale+human",C(revocation=["revoked"],age=7200,appeal=["human_required"],escalation_role="x"),"REFUSE"),
 ("stack_missing+stale",C(evidence=["missing"],age=7200),"NOT_EVALUABLE"),
 ("stack_stale+conditional",C(age=7200,appeal=["condition_unmet"],condition_deadline_s=60),"STALE"),
 ("stack_unreachable+human",C(revocation=["status_unreachable"],appeal=["human_required"],escalation_role="x"),"NOT_EVALUABLE"),
 ("stack_all_six_stages",C(identity=["registry_stale"],evidence=["partial"],age=7200,revocation=["status_stale"],audit=["policy_version_unknown"],appeal=["condition_unmet"],condition_deadline_s=60),"NOT_EVALUABLE"),
 ("stack_forged_beats_all",C(identity=["unregistered"],evidence=["forged"],age=7200,revocation=["status_unreachable"],audit=["record_missing"],appeal=["human_required"],escalation_role="x"),"REFUSE"),
]
TRANS=[("ALLOW_CONDITIONAL","condition_met","ALLOW"),("ALLOW_CONDITIONAL","timeout","STALE"),
 ("ESCALATE","human_approve","ALLOW"),("ESCALATE","human_reject","REFUSE"),("ESCALATE","timeout","STALE"),
 ("REFUSE","appeal_filed","ESCALATE"),("REFUSE","appeal_overturned","ALLOW_CONDITIONAL"),
 ("STALE","refresh_ok","ALLOW"),("STALE","refresh_fail","NOT_EVALUABLE"),
 ("NOT_EVALUABLE","timeout","NOT_EVALUABLE"),("ALLOW","audit_anomaly","REFUSE"),
 ("ALLOW","revocation_notice","REFUSE")]
def main():
    ok=0
    for n,f,e in CASES:
        r=verdict(f); good=r["verdict"]==e; ok+=good
        print(n,r["verdict"],e,good,"stages="+",".join(r["stages"]),"reasons="+",".join(r["reasons"]))
    tok=sum(transition(v,ev)==e for v,ev,e in TRANS)
    for v,ev,e in TRANS: print("transition",v,ev,transition(v,ev),e,transition(v,ev)==e)
    # negative controls
    always=sum("ALLOW"==e for _,f,e in CASES)
    sig_only=sum(("REFUSE" if "forged" in f.get("evidence",[]) else "ALLOW")==e for _,f,e in CASES)
    boolean=sum(("ALLOW" if e in("ALLOW","ALLOW_CONDITIONAL") else "REFUSE")==e for _,f,e in CASES)
    print(f"fullchain: {ok}/{len(CASES)}")
    print(f"transitions: {tok}/{len(TRANS)}")
    print(f"always-allow control: {always}/{len(CASES)}")
    print(f"signature-only control: {sig_only}/{len(CASES)}")
    print(f"boolean-collapse control: {boolean}/{len(CASES)}")
    print("stages covered:",",".join(STAGES))
    print("timeout-never-allows:",all(transition(v,"timeout")!="ALLOW" for v in PRIORITY if v not in("ALLOW","REFUSE")))
if __name__=="__main__": main()
