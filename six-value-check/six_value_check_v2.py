#!/usr/bin/env python3
"""Six-value adjudication profile v2 — same-operator synthetic checker.
Core four evidence values + two disposition values, each with machine-checkable
obligations (owner role, deadline, evidence fields, escalation path).
A verdict whose obligations are incomplete degrades to NOT_EVALUABLE.
Timeout never auto-allows: it transitions to STALE / NOT_EVALUABLE.
"""
import json, hashlib

PRIORITY = ["REFUSE","NOT_EVALUABLE","STALE","ESCALATE","ALLOW_CONDITIONAL","ALLOW"]

OBLIGATIONS = {
 "ALLOW": dict(owner="enforcement_point", deadline_s=0,
   evidence=["verdict_record","input_digest","policy_version"],
   on_timeout=None, next_states=["REFUSE"]),  # post-hoc audit anomaly
 "ALLOW_CONDITIONAL": dict(owner="condition_owner_named", deadline_s=None,  # condition carries own deadline
   evidence=["condition","condition_receipt","recheck_result"],
   on_timeout="STALE", next_states=["ALLOW","STALE","REFUSE"]),
 "ESCALATE": dict(owner="escalation_role_named", deadline_s=14400,
   evidence=["escalation_ticket","human_decision","decision_reason"],
   on_timeout="STALE", next_states=["ALLOW","ALLOW_CONDITIONAL","REFUSE","STALE"]),
 "REFUSE": dict(owner="enforcement_point+security_review", deadline_s=86400,
   evidence=["reason_code","evidence_digest"],
   on_timeout=None, next_states=["ESCALATE"]),  # appeal
 "NOT_EVALUABLE": dict(owner="evidence_owner", deadline_s=86400,
   evidence=["missing_list","remediation_receipt"],
   on_timeout="NOT_EVALUABLE", next_states=["ALLOW","REFUSE","STALE","ESCALATE"]),
 "STALE": dict(owner="state_source_owner", deadline_s=3600,
   evidence=["refresh_timestamp","snapshot_digest"],
   on_timeout="NOT_EVALUABLE", next_states=["ALLOW","REFUSE","NOT_EVALUABLE","ESCALATE"]),
}

REASONS = {  # reason codes are NOT verdicts; they ride along
 "forged":"evidence_forged","revoked":"credential_revoked","scope_exceeded":"scope_exceeded",
 "missing":"evidence_missing","unreachable":"source_unreachable","stale":"evidence_stale",
 "human_required":"policy_requires_human","condition":"named_condition_unmet",
}

def verdict(f):
    findings=[]
    if f.get("forged"): findings.append("REFUSE")
    if f.get("revoked"): findings.append("REFUSE")
    if f.get("scope_exceeded"): findings.append("REFUSE")
    if f.get("missing") or f.get("unreachable"): findings.append("NOT_EVALUABLE")
    if f.get("age",0) > f.get("bound",3600): findings.append("STALE")
    if f.get("human_required"): findings.append("ESCALATE")
    if f.get("condition"): findings.append("ALLOW_CONDITIONAL")
    if not findings: findings.append("ALLOW")
    v = min(findings, key=PRIORITY.index)
    reasons = [REASONS[k] for k in REASONS if f.get(k)] + (["evidence_stale"] if f.get("age",0)>f.get("bound",3600) else [])
    # obligation completeness gate
    ob = OBLIGATIONS[v]
    complete = bool(ob["owner"]) and bool(ob["evidence"]) and (ob["deadline_s"] is not None or v in ("ALLOW","ALLOW_CONDITIONAL","REFUSE"))
    if v=="ALLOW_CONDITIONAL" and not f.get("condition_deadline_s"): complete=False
    if v=="ESCALATE" and not f.get("escalation_role"): complete=False
    if not complete and v not in ("NOT_EVALUABLE",):
        return dict(verdict="NOT_EVALUABLE", reasons=reasons+["obligation_incomplete"], findings=findings)
    return dict(verdict=v, reasons=sorted(set(reasons)), findings=findings)

def transition(v, event):
    """State machine: timeout never -> ALLOW."""
    ob=OBLIGATIONS[v]
    if event=="timeout": return ob["on_timeout"] or v
    table={("ALLOW_CONDITIONAL","condition_met"):"ALLOW",
           ("ALLOW_CONDITIONAL","condition_rejected"):"REFUSE",
           ("ESCALATE","human_approve"):"ALLOW",
           ("ESCALATE","human_approve_conditional"):"ALLOW_CONDITIONAL",
           ("ESCALATE","human_reject"):"REFUSE",
           ("REFUSE","appeal"):"ESCALATE",
           ("STALE","refresh_ok"):"ALLOW",("STALE","refresh_fail"):"NOT_EVALUABLE",
           ("NOT_EVALUABLE","evidence_supplied"):"ALLOW"}
    return table.get((v,event), v)

CASES=[
 ("clean",{},"ALLOW"),
 ("forged",{"forged":1},"REFUSE"),("revoked",{"revoked":1},"REFUSE"),
 ("scope",{"scope_exceeded":1},"REFUSE"),
 ("missing",{"missing":1},"NOT_EVALUABLE"),("unreachable",{"unreachable":1},"NOT_EVALUABLE"),
 ("stale",{"age":7200},"STALE"),("boundary_eq",{"age":3600},"ALLOW"),
 ("boundary_over",{"age":3601},"STALE"),
 ("escalate",{"human_required":1,"escalation_role":"duty_officer"},"ESCALATE"),
 ("escalate_no_role",{"human_required":1},"NOT_EVALUABLE"),
 ("conditional",{"condition":"step_up_auth","condition_deadline_s":600},"ALLOW_CONDITIONAL"),
 ("conditional_no_deadline",{"condition":"patch"},"NOT_EVALUABLE"),
 ("forged+missing",{"forged":1,"missing":1},"REFUSE"),
 ("missing+stale",{"missing":1,"age":7200},"NOT_EVALUABLE"),
 ("stale+escalate",{"age":7200,"human_required":1,"escalation_role":"x"},"STALE"),
 ("escalate+conditional",{"human_required":1,"escalation_role":"x","condition":"y","condition_deadline_s":60},"ESCALATE"),
 ("conditional+stale",{"condition":"x","condition_deadline_s":60,"age":7200},"STALE"),
 ("revoked+escalate",{"revoked":1,"human_required":1,"escalation_role":"x"},"REFUSE"),
 ("all_stacked",{"forged":1,"missing":1,"age":9999,"human_required":1,"escalation_role":"x","condition":"y","condition_deadline_s":1},"REFUSE"),
]
TRANS=[("ALLOW_CONDITIONAL","timeout","STALE"),("ESCALATE","timeout","STALE"),
 ("NOT_EVALUABLE","timeout","NOT_EVALUABLE"),("STALE","timeout","NOT_EVALUABLE"),
 ("ALLOW_CONDITIONAL","condition_met","ALLOW"),("ESCALATE","human_reject","REFUSE"),
 ("REFUSE","appeal","ESCALATE"),("STALE","refresh_fail","NOT_EVALUABLE")]

# Competitor collapse-loss: how many of our 6 distinctions survive in each value set
COMPETITORS={
 "binary_allow_deny": {"ALLOW":"allow","ALLOW_CONDITIONAL":"allow","ESCALATE":"deny","REFUSE":"deny","NOT_EVALUABLE":"deny","STALE":"deny"},
 "wg2_five": {"ALLOW":"permit","ALLOW_CONDITIONAL":"remediate","ESCALATE":"escalate","REFUSE":"block","NOT_EVALUABLE":"indeterminate","STALE":"indeterminate"},
 "amep_three_unresolved": {"ALLOW":"pass","ALLOW_CONDITIONAL":"pass","ESCALATE":"unresolved","REFUSE":"fail","NOT_EVALUABLE":"unresolved","STALE":"unresolved"},
 "lgd_four": {"ALLOW":"ALLOW","ALLOW_CONDITIONAL":"ALLOW","ESCALATE":"NOT_EVALUABLE","REFUSE":"REFUSE","NOT_EVALUABLE":"NOT_EVALUABLE","STALE":"STALE"},
}
def main():
    ok=0
    for n,f,e in CASES:
        r=verdict(f); good=r["verdict"]==e; ok+=good
        print(n,r["verdict"],e,good,"reasons="+",".join(r["reasons"]))
    tok=sum(transition(v,ev)==e for v,ev,e in TRANS)
    for v,ev,e in TRANS: print("transition",v,ev,transition(v,ev),e,transition(v,ev)==e)
    ctrl=sum("ALLOW"==e for _,f,e in CASES)
    print(f"six-value-v2: {ok}/{len(CASES)}")
    print(f"transitions: {tok}/{len(TRANS)}")
    print(f"always-allow control: {ctrl}/{len(CASES)}")
    for name,m in COMPETITORS.items():
        survived=len(set(m.values())); lost=6-survived
        print(f"collapse {name}: {survived}/6 distinctions survive, {lost} lost")
    pending=[v for v in PRIORITY if v not in ("ALLOW","REFUSE")]  # terminal/executed states have no timeout
    print("timeout-never-allows (pending states):", all(transition(v,"timeout")!="ALLOW" for v in pending))
if __name__=="__main__": main()
