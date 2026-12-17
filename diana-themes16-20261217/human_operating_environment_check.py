#!/usr/bin/env python3
"""Diana Baker themes #16 fourth layer: usable in the moment, or only on paper.
Synthetic records transcribed from the thread's distinctions; not WG code."""
import sys
def adjudicate(r, mode="full"):
    if mode=="paper":  # layers1-3 present => pass
        return "usable" if (r["controls"] and r["evidence_record"] and r["org_ready"]) else "not_usable"
    if mode=="hindsight":
        return "usable" if r["evidence_record"] else "not_usable"
    if not (r["controls"] and r["org_ready"]):
        return "not_usable"
    if r["evidence_at_commitment"]=="unknown":
        return "cannot_establish"
    if r["evidence_at_commitment"] in ("stale","unreachable"):
        return "present_not_usable"
    if r["window_s"] < r["orientation_s"]:
        return "present_not_usable"
    if r["decisive_fact_position"]>r["reviewable_items"]:
        return "present_not_usable"
    if r["authority_valid_until"] < r["commitment_at"]:
        return "present_not_usable"
    if r["instruction_conflict"]=="unresolved":
        return "cannot_establish"
    if r["decision_latency_s"] < r["orientation_s"]*0.2:
        return "present_not_usable"  # rubber-stamp: faster than orientation possible
    if r["effect_observed"]=="unknown":
        return "cannot_establish"
    if r["contestation_at"] is not None and r["contestation_at"]>r["commitment_at"] and r["irreversible"]:
        return "present_not_usable"
    if r["handoff_in_window"] and not r["orientation_transferred"]:
        return "present_not_usable"
    return "usable"
def base(**kw):
    r=dict(controls=True,evidence_record=True,org_ready=True,evidence_at_commitment="fresh",
      window_s=600,orientation_s=300,decisive_fact_position=3,reviewable_items=20,
      authority_valid_until=1000,commitment_at=500,instruction_conflict="none",
      decision_latency_s=320,effect_observed="yes",contestation_at=None,irreversible=True,
      handoff_in_window=False,orientation_transferred=True)
    r.update(kw);return r
CASES=[
 ("all four layers usable",base(),"usable"),
 ("window shorter than orientation",base(window_s=120),"present_not_usable"),
 ("salience inversion decisive fact buried",base(decisive_fact_position=200),"present_not_usable"),
 ("authority expires before commitment",base(authority_valid_until=400),"present_not_usable"),
 ("handoff without orientation transfer",base(handoff_in_window=True,orientation_transferred=False),"present_not_usable"),
 ("conflicting legitimate instructions",base(instruction_conflict="unresolved"),"cannot_establish"),
 ("evidence stale at commitment, complete after",base(evidence_at_commitment="stale"),"present_not_usable"),
 ("evidence freshness unknown at commitment",base(evidence_at_commitment="unknown"),"cannot_establish"),
 ("rubber-stamp latency",base(decision_latency_s=5),"present_not_usable"),
 ("effect unobserved",base(effect_observed="unknown"),"cannot_establish"),
 ("contestation after irreversible commitment",base(contestation_at=900),"present_not_usable"),
 ("stacked salience+expiry",base(decisive_fact_position=200,authority_valid_until=400),"present_not_usable"),
 ("stacked short window+conflict",base(window_s=60,instruction_conflict="unresolved"),"present_not_usable"),
 ("controls absent",base(controls=False),"not_usable"),
]
def run(mode="full"):
    ok=0
    for name,r,exp in CASES:
        got=adjudicate(r,mode);good=got==exp;ok+=good
        print(f"{'ok  ' if good else 'FAIL'} {name}: {got}")
    print(f"human-operating-environment{'' if mode=='full' else '-'+mode}: {ok}/{len(CASES)}")
    return ok
if __name__=="__main__":
    if "--negative" in sys.argv:
        run("paper");run("hindsight")
    elif "--mutations" in sys.argv:
        muts=[("window",base(window_s=120)),("salience",base(decisive_fact_position=200)),
              ("expiry",base(authority_valid_until=400)),("latency",base(decision_latency_s=5)),
              ("freshness",base(evidence_at_commitment="unknown")),("effect",base(effect_observed="unknown"))]
        moved=sum(adjudicate(r)!=adjudicate(base()) for _,r in muts)
        print(f"mutations: {moved}/{len(muts)}")
    else:
        sys.exit(0 if run()==len(CASES) else 1)
