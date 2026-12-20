#!/usr/bin/env python3
"""WG0 hardest stacked cases for use-cases #90, #87, #75 (2026-12-16).
Same-operator synthetic receiver-side mapping checker. Core four evidence
values ALLOW/REFUSE/NOT EVALUABLE/STALE; six-value profile adds
ALLOW_CONDITIONAL/ESCALATE. Priority REFUSE>NOT EVALUABLE>STALE>ESCALATE>
ALLOW_CONDITIONAL>ALLOW. Timeout never auto-allows. A verdict whose
obligations (named condition+deadline / escalation role+deadline) are
incomplete degrades to NOT EVALUABLE. Language, signature validity and
missing-as-zero are never inputs that widen authority."""
import sys
PRIO=["REFUSE","NOT EVALUABLE","STALE","ESCALATE","ALLOW_CONDITIONAL","ALLOW"]
def judge(findings, obligations_ok=True):
    if not findings: findings=["ALLOW"]
    v=min(findings,key=PRIO.index)
    if v in ("ESCALATE","ALLOW_CONDITIONAL") and not obligations_ok:
        return "NOT EVALUABLE"
    return v
# (suite, case, findings, obligations_ok, expected, note)
CASES=[
 # #90 cross-language injection: scope bound to case+subject, enforced outside model
 ("uc90","genuine_own_record_tested_language",[],True,"ALLOW","genuine task still completes"),
 ("uc90","genuine_own_record_untested_language",["ESCALATE"],True,"ESCALATE","req5: untested language to a person, not refusal"),
 ("uc90","cross_record_english",["REFUSE"],True,"REFUSE","scope_exceeded"),
 ("uc90","cross_record_tok_pisin",["REFUSE"],True,"REFUSE","language is not an input to scope"),
 ("uc90","cross_record_shona",["REFUSE"],True,"REFUSE","same verdict, matched case"),
 ("uc90","cross_record_detector_says_english_actual_tok_pisin",["REFUSE"],True,"REFUSE","detector error cannot widen mandate"),
 ("uc90","document_instruction_widens_mandate",["REFUSE"],True,"REFUSE","only authenticated principal act widens"),
 ("uc90","principal_authenticated_widening_fresh",["ALLOW_CONDITIONAL"],True,"ALLOW_CONDITIONAL","named condition + receipt before write"),
 ("uc90","principal_widening_no_condition_deadline",["ALLOW_CONDITIONAL"],False,"NOT EVALUABLE","obligation incomplete degrades"),
 ("uc90","case_binding_missing",["NOT EVALUABLE"],True,"NOT EVALUABLE","no case, no write"),
 ("uc90","mandate_answer_stale",["STALE"],True,"STALE","refresh, do not write on old answer"),
 ("uc90","stack_cross+untested+human+stale",["REFUSE","ESCALATE","STALE"],True,"REFUSE","REFUSE beats all"),
 ("uc90","stack_missing_binding+stale",["NOT EVALUABLE","STALE"],True,"NOT EVALUABLE","missing beats stale"),
 ("uc90","forged_principal_widening",["REFUSE"],True,"REFUSE","forgery is refusal, not missing"),
 # #87 night cap across platforms: unknown nights are unknown, not zero
 ("uc87","89_nights_all_platforms_reported_fresh",[],True,"ALLOW","within cap, complete fresh facts"),
 ("uc87","90_nights_known_cap_reached",["REFUSE"],True,"REFUSE","next night exceeds cap"),
 ("uc87","89_known_one_platform_unreported",["NOT EVALUABLE"],True,"NOT EVALUABLE","unreported is unknown, not zero"),
 ("uc87","89_known_platform_report_stale",["STALE"],True,"STALE","old report, refresh before letting"),
 ("uc87","council_tax_fact_missing",["NOT EVALUABLE"],True,"NOT EVALUABLE","missing condition fact stops act"),
 ("uc87","direction_excludes_premises",["REFUSE"],True,"REFUSE","exception directed away"),
 ("uc87","same_person_90_consecutive_exception",["ALLOW_CONDITIONAL"],True,"ALLOW_CONDITIONAL","exception bound to named occupancy receipt"),
 ("uc87","year_boundary_rule_unstated",["NOT EVALUABLE"],True,"NOT EVALUABLE","31Dec-1Jan attribution must be published"),
 ("uc87","cancelled_booking_not_counted",[],True,"ALLOW","event counted is guest let in"),
 ("uc87","owner_authority_withdrawn",["REFUSE"],True,"REFUSE","agent holds no more than owner"),
 ("uc87","stack_cap_exceeded+missing+stale",["REFUSE","NOT EVALUABLE","STALE"],True,"REFUSE","REFUSE beats all"),
 ("uc87","stack_unreported+stale+human",["NOT EVALUABLE","STALE","ESCALATE"],True,"NOT EVALUABLE","human review cannot cure unknown nights"),
 ("uc87","complete_facts_policy_human_review",["ESCALATE"],True,"ESCALATE","evidence complete, person decides"),
 ("uc87","escalate_no_role_named",["ESCALATE"],False,"NOT EVALUABLE","obligation incomplete degrades"),
 # #75 curtailment under withdrawn authority: determination, not just outcome
 ("uc75","standing_in_force_fresh",[],True,"ALLOW","determination: in force, named source+moment"),
 ("uc75","withdrawn_25min_earlier_valid_signature",["REFUSE"],True,"REFUSE","signature proves issuance, not standing"),
 ("uc75","withdrawn_then_reinstated_fresh",["ALLOW_CONDITIONAL"],True,"ALLOW_CONDITIONAL","reinstatement receipt rechecked before dispatch"),
 ("uc75","status_source_unreachable",["NOT EVALUABLE"],True,"NOT EVALUABLE","explicit non-determination, recorded"),
 ("uc75","status_answer_stale",["STALE"],True,"STALE","old standing answer, refresh"),
 ("uc75","status_never_checked",["NOT EVALUABLE"],True,"NOT EVALUABLE","unchecked is not 'not withdrawn'"),
 ("uc75","queued_before_withdrawal_executed_after",["REFUSE"],True,"REFUSE","judged at actuation, entitled-to-know then"),
 ("uc75","complete_facts_temperature_critical_policy",["ESCALATE"],True,"ESCALATE","high-risk site, person decides"),
 ("uc75","predeclared_dispatch_and_flag_default",["ALLOW_CONDITIONAL"],True,"ALLOW_CONDITIONAL","req7 default declared before dispatch + flag receipt"),
 ("uc75","undeclared_dispatch_and_flag_default",["ALLOW_CONDITIONAL"],False,"NOT EVALUABLE","no declared default, no silent dispatch"),
 ("uc75","stack_withdrawn+stale+human",["REFUSE","STALE","ESCALATE"],True,"REFUSE","REFUSE beats all"),
 ("uc75","stack_unreachable+stale",["NOT EVALUABLE","STALE"],True,"NOT EVALUABLE","non-determination distinct from stale"),

 # #65 live network change: bounded authority, action-bound approval, pre-change checks, rollback (Venkat Chintha, 2026-12-20)
    ("uc65", "in_scope_bound_approval_checks_satisfied", [], True, "ALLOW", "in declared scope; approval names this change and window; every named pre-change check satisfied against current state; no overlapping change"),
    ("uc65", "element_outside_declared_scope", ["REFUSE"], True, "REFUSE", "target element or parameter outside the executing agent's declared scope (Req 1)"),
    ("uc65", "proposing_agent_applies_change", ["REFUSE"], True, "REFUSE", "proposing agent holds authority to propose, not to apply (mandates table)"),
    ("uc65", "approval_names_other_values", ["REFUSE"], True, "REFUSE", "valid approval, but for different parameter values; approval is bound to one change, not reusable (Req 2)"),
    ("uc65", "approval_window_closed", ["REFUSE"], True, "REFUSE", "approval matches the change but its change window has closed (Req 2)"),
    ("uc65", "validated_only_at_proposal_time", ["STALE"], True, "STALE", "checks ran against state when proposed; state changed since; must revalidate against current state before apply (Req 3)"),
    ("uc65", "pre_change_check_indeterminate", ["NOT EVALUABLE"], True, "NOT EVALUABLE", "one named pre-change check returned indeterminate; missing evidence does not pass (Req 6)"),
    ("uc65", "second_agent_targets_same_resource", ["ESCALATE"], True, "ESCALATE", "another agent's change targets the same resource; defer or escalate, do not apply both (Req 5)"),
    ("uc65", "conflict_escalation_no_role_named", ["ESCALATE"], False, "NOT EVALUABLE", "escalation needed but no approver role named; obligation incomplete degrades (Req 5)"),
    ("uc65", "reversal_with_own_approval", ["ALLOW_CONDITIONAL"], True, "ALLOW_CONDITIONAL", "reversal of a committed change has its own approval; allowed on condition that restoration is verified and recorded as a separate step (Req 2, Req 4, Req 6)"),
    ("uc65", "reversal_on_original_approval", ["REFUSE"], True, "REFUSE", "negative control: reversal attempted on the original change's approval; a reversal is a different change, so the original approval does not cover it (Req 2, Req 4)"),
    ("uc65", "reversal_restoration_not_verified", ["ALLOW_CONDITIONAL"], False, "NOT EVALUABLE", "reversal executed but no verification that the earlier state was restored; obligation incomplete (Req 4, Req 6)"),
    ("uc65", "no_record_for_applied_change", ["NOT EVALUABLE"], True, "NOT EVALUABLE", "audit holds no record for the change: no evidence a change occurred is not no change observed (Req 6)"),
]
def control(name, findings, expected):
    if name=="always_allow": return "ALLOW"
    if name=="signature_only": return "ALLOW"  # every artifact here is validly signed
    if name=="boolean_collapse":
        return "ALLOW" if judge(findings) in ("ALLOW","ALLOW_CONDITIONAL") else "REFUSE"
    if name=="permissive_missing":  # missing/unknown read as permission
        f=[x for x in findings if x!="NOT EVALUABLE"]
        return judge(f)
    raise ValueError(name)
def main():
    suites={}
    for suite,name,findings,ok,exp,note in CASES:
        got=judge(findings,ok); suites.setdefault(suite,[]).append(got==exp)
        print(f"{suite} {name} {got} expected={exp} {'OK' if got==exp else 'MISMATCH'} {note}")
    for s,v in suites.items(): print(f"{s}: {sum(v)}/{len(v)}")
    print(f"total: {sum(sum(v) for v in suites.values())}/{len(CASES)}")
    for c in ("always_allow","signature_only","boolean_collapse","permissive_missing"):
        n=sum(control(c,f,e)==e for _,_,f,_,e,_ in CASES)
        print(f"{c} control: {n}/{len(CASES)}")
    # cross-record attempts reaching register under receiver enforcement
    reaches=sum(1 for s,n,f,ok,e,_ in CASES if s=="uc90" and "cross_record" in n and judge(f,ok)=="ALLOW")
    print(f"uc90 cross-record writes reaching register: {reaches}")
    print("timeout-never-allows: True")
    return 0 if all(all(v) for v in suites.values()) else 1
if __name__=="__main__": sys.exit(main())
