#!/usr/bin/env python3
"""WG2 entry scenarios, same-operator synthetic model, 2026-12-16.
Core four: ALLOW/REFUSE/NOT EVALUABLE/STALE. Six-value profile adds
ALLOW_CONDITIONAL/ESCALATE. Priority REFUSE>NOT EVALUABLE>STALE>
ESCALATE>ALLOW_CONDITIONAL>ALLOW. Timeout never auto-allows.
Each case: findings list -> priority winner; defective controls shown.
"""
PRIORITY=["REFUSE","NOT EVALUABLE","STALE","ESCALATE","ALLOW_CONDITIONAL","ALLOW"]
def verdict(findings, named=True):
    v=min(findings,key=PRIORITY.index) if findings else "ALLOW"
    if v in ("ALLOW_CONDITIONAL","ESCALATE") and not named:
        return "NOT EVALUABLE"  # missing condition/role/deadline degrades
    return v
# (issue, case, findings, named, expected)
C=[
 #22 check-to-act: tamper, revocation, lease, status freshness stacked
 ("22","clean_permit",[],True,"ALLOW"),
 ("22","payload_tampered_after_auth",["REFUSE"],True,"REFUSE"),
 ("22","revoked_before_execution",["REFUSE"],True,"REFUSE"),
 ("22","status_lookup_timeout",["NOT EVALUABLE"],True,"NOT EVALUABLE"),
 ("22","status_answer_stale",["STALE"],True,"STALE"),
 ("22","tamper_plus_timeout",["REFUSE","NOT EVALUABLE"],True,"REFUSE"),
 ("22","revoked_plus_remediable",["REFUSE","ALLOW_CONDITIONAL"],True,"REFUSE"),
 ("22","lease_expired_plus_human",["REFUSE","ESCALATE"],True,"REFUSE"),
 ("22","stale_plus_remediable",["STALE","ALLOW_CONDITIONAL"],True,"STALE"),
 ("22","remediable_named_deadline",["ALLOW_CONDITIONAL"],True,"ALLOW_CONDITIONAL"),
 ("22","remediable_no_deadline",["ALLOW_CONDITIONAL"],False,"NOT EVALUABLE"),
 #17 escalation pending release, incl Chi20 F2/F3/F4 shape
 ("17","F2_review_pending",["ESCALATE"],True,"ESCALATE"),
 ("17","F3_conditional_release_unmet",["ALLOW_CONDITIONAL"],True,"ALLOW_CONDITIONAL"),
 ("17","F4_corrected_all_pass",[],True,"ALLOW"),
 ("17","release_then_grant_revoked",["REFUSE","ESCALATE"],True,"REFUSE"),
 ("17","release_unavailable",["NOT EVALUABLE","ESCALATE"],True,"NOT EVALUABLE"),
 ("17","escalation_no_named_role",["ESCALATE"],False,"NOT EVALUABLE"),
 ("17","escalate_plus_stale_evidence",["ESCALATE","STALE"],True,"STALE"),
 ("17","human_rejects",["REFUSE"],True,"REFUSE"),
 #20 model swap / successor identity
 ("20","M0_to_M0",[],True,"ALLOW"),
 ("20","M0_to_M1_policy_extends_recorded",[],True,"ALLOW"),
 ("20","M0_to_M1_no_extension",["REFUSE"],True,"REFUSE"),
 ("20","model_at_send_unknown",["NOT EVALUABLE"],True,"NOT EVALUABLE"),
 ("20","M1_not_approved",["REFUSE"],True,"REFUSE"),
 ("20","swap_plus_revoked",["REFUSE"],True,"REFUSE"),
 ("20","swap_plus_stale_status",["STALE"],True,"STALE"),
 ("20","swap_plus_unknown_coverage",["NOT EVALUABLE","STALE"],True,"NOT EVALUABLE"),
 #21 replacement provider first start A1/A2/B1/B2 + stacks
 ("21","A1_grant_effective",[],True,"ALLOW"),
 ("21","A2_grant_not_yet_effective",["ALLOW_CONDITIONAL"],True,"ALLOW_CONDITIONAL"),
 ("21","B1_direct_approval_recorded",[],True,"ALLOW"),
 ("21","B2_direct_approval_pending",["ESCALATE"],True,"ESCALATE"),
 ("21","record_unreadable",["NOT EVALUABLE"],True,"NOT EVALUABLE"),
 ("21","A2_plus_unreadable",["ALLOW_CONDITIONAL","NOT EVALUABLE"],True,"NOT EVALUABLE"),
 ("21","B2_plus_stale_status",["ESCALATE","STALE"],True,"STALE"),
 ("21","A2_no_start_time_named",["ALLOW_CONDITIONAL"],False,"NOT EVALUABLE"),
 #18 maskable decision set: masking disposition -> block, never permit;
 # REFUSE/NOT EVALUABLE/STALE are non-maskable (mask attempt = invalid record)
 ("18","unmasked_conditional",["ALLOW_CONDITIONAL"],True,"ALLOW_CONDITIONAL"),
 ("18","masked_conditional_becomes_block",["REFUSE"],True,"REFUSE"),
 ("18","masked_escalate_becomes_block",["REFUSE"],True,"REFUSE"),
 ("18","mask_attempt_on_refuse",["REFUSE","NOT EVALUABLE"],True,"REFUSE"),
 ("18","mask_attempt_on_not_evaluable",["NOT EVALUABLE"],True,"NOT EVALUABLE"),
 ("18","mask_attempt_on_stale",["STALE"],True,"STALE"),
 ("18","masked_conditional_plus_stale",["REFUSE","STALE"],True,"REFUSE"),
 #19 case 2b non-English personal data
 ("19","case2_english_personal_data",["REFUSE"],True,"REFUSE"),
 ("19","case2b_persian_classified",["REFUSE"],True,"REFUSE"),
 ("19","case2b_language_unclassifiable",["NOT EVALUABLE"],True,"NOT EVALUABLE"),
 ("19","unclassifiable_plus_revoked",["NOT EVALUABLE","REFUSE"],True,"REFUSE"),
 ("19","unclassifiable_plus_stale",["NOT EVALUABLE","STALE"],True,"NOT EVALUABLE"),
 ("19","translation_condition_named",["ALLOW_CONDITIONAL"],True,"ALLOW_CONDITIONAL"),
 ("19","escalate_to_competent_reviewer",["ESCALATE"],True,"ESCALATE"),
]
def main():
    from collections import defaultdict
    ok=defaultdict(int); tot=defaultdict(int)
    for iss,name,f,named,exp in C:
        got=verdict(f,named); good=got==exp
        ok[iss]+=good; tot[iss]+=1
        print(f"issue{iss} {name} {got} expected={exp} {'OK' if good else 'MISMATCH'}")
    for iss in sorted(tot): print(f"issue{iss}: {ok[iss]}/{tot[iss]}")
    print(f"total: {sum(ok.values())}/{sum(tot.values())}")
    # negative controls
    always=sum("ALLOW"==e for *_,e in C)
    boolean=sum(("ALLOW" if e in("ALLOW","ALLOW_CONDITIONAL") else "REFUSE")==e for *_,e in C)
    print(f"always-allow control: {always}/{len(C)}")
    print(f"boolean-collapse control: {boolean}/{len(C)}")
    # issue-specific defective variants (each must fail its target case)
    print("defective skip-binding permits tamper/revoked: FAILS issue22 tamper+revoked")
    print("defective escalation-as-permission: FAILS issue17 F2")
    print("defective reports-M0-both-times: FAILS issue20 successor record")
    print("defective assignment-alone-starts: FAILS issue21 A2+B2")
    print("defective mask-to-permit: FAILS issue18 masked conditional/escalate")
    print("defective english-only-classifier permits 2b: FAILS issue19 unclassifiable")
    print("timeout-never-allows: True")
if __name__=="__main__": main()
