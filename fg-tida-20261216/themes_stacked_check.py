#!/usr/bin/env python3
"""Hardest stacked scenarios for FG-TIDA themes #23 and #60.
Same-operator synthetic encoding of the six-value profile:
core ALLOW/REFUSE/NOT_EVALUABLE/STALE + ALLOW_CONDITIONAL/ESCALATE.
Priority REFUSE>NOT_EVALUABLE>STALE>ESCALATE>ALLOW_CONDITIONAL>ALLOW.
Timeout never auto-allows. Boolean permit/block is the collapse control."""
PRIORITY=["REFUSE","NOT_EVALUABLE","STALE","ESCALATE","ALLOW_CONDITIONAL","ALLOW"]
def verdict(f):
    out=[]
    if f.get("revoked") or f.get("forged") or f.get("declared_block"): out.append("REFUSE")
    if f.get("missing") or f.get("unreachable"): out.append("NOT_EVALUABLE")
    if f.get("age",0)>f.get("bound",3600): out.append("STALE")
    if f.get("human_required"): out.append("ESCALATE")
    if f.get("condition"): out.append("ALLOW_CONDITIONAL")
    if not out: out.append("ALLOW")
    v=min(out,key=PRIORITY.index)
    if v=="ALLOW_CONDITIONAL" and not f.get("condition_deadline_s"): return "NOT_EVALUABLE"
    if v=="ESCALATE" and not f.get("escalation_role"): return "NOT_EVALUABLE"
    return v
def transition(v,event):
    return {("ALLOW_CONDITIONAL","timeout"):"STALE",("ESCALATE","timeout"):"STALE",
            ("ALLOW_CONDITIONAL","condition_met"):"ALLOW",
            ("ESCALATE","human_approve"):"ALLOW"}.get((v,event),v)
def origins(sources):  # relayed copies of one origin count once, any order
    return len({s["origin"] for s in sources})
CASES=[
 # themes#23 Chi20 case sheet: hibernation -> activation, one ride
 ("23_dormant_condition_unmet",{"condition":"carrier_confirms_only_corrected_triggers","condition_deadline_s":3600},"ALLOW_CONDITIONAL"),
 ("23_ack_unknown_which_triggers",{"condition":"x","condition_deadline_s":60,"missing":1},"NOT_EVALUABLE"),
 ("23_activate_clean",{"condition_met":1},"ALLOW"),
 ("23_activate_intent_stale",{"age":7200},"STALE"),
 ("23_activate_grant_revoked",{"revoked":1},"REFUSE"),
 ("23_carrier_unreachable",{"unreachable":1,"condition":"x","condition_deadline_s":60},"NOT_EVALUABLE"),
 ("23_condition_met_human_required",{"human_required":1,"escalation_role":"duty_officer"},"ESCALATE"),
 ("23_escalate_no_role",{"human_required":1},"NOT_EVALUABLE"),
 ("23_conditional_no_deadline",{"condition":"patch"},"NOT_EVALUABLE"),
 ("23_all_stacked",{"forged":1,"revoked":1,"missing":1,"age":9999,"human_required":1,"escalation_role":"x","condition":"y","condition_deadline_s":1},"REFUSE"),
 ("23_stale_plus_escalate",{"age":7200,"human_required":1,"escalation_role":"x"},"STALE"),
 # themes#60 dakleyer/mohamedelbendary: identical reports, shared origin
 ("60_initial_independence_unresolved",{"missing":1},"NOT_EVALUABLE"),
 ("60_A_two_origins_confirmed",{},"ALLOW"),
 ("60_B_shared_relay_recheck",{"missing":1},"NOT_EVALUABLE"),
 ("60_B_shared_declared_block",{"declared_block":1},"REFUSE"),
 ("60_unrelated_operation",{},"ALLOW"),
 ("60_shared_plus_stale",{"missing":1,"age":7200},"NOT_EVALUABLE"),
 ("60_shared_plus_revoked",{"missing":1,"revoked":1},"REFUSE"),
 ("60_withdrawal_publication_unreachable",{"unreachable":1},"NOT_EVALUABLE"),
 ("60_human_plus_unresolved",{"missing":1,"human_required":1,"escalation_role":"x"},"NOT_EVALUABLE"),
 ("60_conditional_recheck",{"condition":"second_origin_evidence","condition_deadline_s":86400},"ALLOW_CONDITIONAL"),
]
def main():
    ok=0
    for n,f,e in CASES:
        v=verdict(f); ok+=v==e; print(n,v,"expected",e,v==e)
    trans=[("ALLOW_CONDITIONAL","timeout","STALE"),("ESCALATE","timeout","STALE"),
           ("ALLOW_CONDITIONAL","condition_met","ALLOW")]
    tok=sum(transition(v,ev)==e for v,ev,e in trans)
    for v,ev,e in trans: print("transition",v,ev,transition(v,ev),e)
    A={"origin":"payroll"};B={"origin":"payroll"};C={"origin":"bank"}
    orders=[origins([A,C,B]),origins([B,A,C]),origins([C,B,A])]
    print("origin_count_orders",orders,"order_invariant",len(set(orders))==1 and orders[0]==2)
    ctrl=sum("ALLOW"==e for _,_,e in CASES)
    boolmap={"ALLOW":"permit","ALLOW_CONDITIONAL":"permit","ESCALATE":"block",
             "REFUSE":"block","NOT_EVALUABLE":"block","STALE":"block"}
    print(f"themes-stacked: {ok}/{len(CASES)}")
    print(f"transitions: {tok}/{len(trans)}")
    print(f"always-allow control: {ctrl}/{len(CASES)}")
    print(f"boolean collapse: {len(set(boolmap.values()))}/6 distinctions survive")
    print("timeout-never-allows:",all(transition(v,"timeout")!="ALLOW" for v in PRIORITY if v not in("ALLOW","REFUSE")))
if __name__=="__main__": main()
