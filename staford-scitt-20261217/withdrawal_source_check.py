#!/usr/bin/env python3
"""Staford scitt-rp-guidance PR2 5.4: withdrawal_source provenance only.
Synthetic records transcribed from 5.4/cases; not SCITT code."""
import sys
def adjudicate(r,mode="full"):
    if mode=="source_as_verdict":
        return ("refuses" if r["withdrawal_source"] in ("deployer","third-party") else "cannot_refuse", r["withdrawal_source"], "deployer_admitted_after_own_withdrawal" if r["withdrawal_source"]=="deployer" else "not_established")
    if mode=="absent_is_na":
        src=r["withdrawal_source"] or "not-applicable"
        return ("refuses" if r["withdrawal_on_file"] else "cannot_refuse", src, "deployer_admitted_after_own_withdrawal" if src=="deployer" else "not_established")
    gating="refuses" if r["withdrawal_on_file"] else "cannot_refuse"
    if not r["evaluated"]:
        src=None
    elif not r["withdrawal_on_file"]:
        src="not-applicable" if r["looked"] else None
    else:
        src=r["withdrawal_source"]
    blame="deployer_admitted_after_own_withdrawal" if (src=="deployer" and r["deployed_after_withdrawal"]) else "not_established"
    return (gating,src,blame)
def base(**kw):
    r=dict(withdrawal_on_file=True,withdrawal_source="deployer",evaluated=True,looked=True,deployed_after_withdrawal=True)
    r.update(kw);return r
CASES=[
 ("case3 deployer source",base(),("refuses","deployer","deployer_admitted_after_own_withdrawal")),
 ("case4 third-party source",base(withdrawal_source="third-party"),("refuses","third-party","not_established")),
 ("case8 none, looked",base(withdrawal_on_file=False,withdrawal_source=None),("cannot_refuse","not-applicable","not_established")),
 ("absent means not evaluated",base(evaluated=False),("refuses",None,"not_established")),
 ("none but nobody looked",base(withdrawal_on_file=False,withdrawal_source=None,looked=False),("cannot_refuse",None,"not_established")),
 ("deployer source, deployed before withdrawal",base(deployed_after_withdrawal=False),("refuses","deployer","not_established")),
 ("third-party, deployed after",base(withdrawal_source="third-party",deployed_after_withdrawal=True),("refuses","third-party","not_established")),
 ("gating works from any source",base(withdrawal_source="registry"),("refuses","registry","not_established")),
]
def run(mode="full"):
    ok=0
    for n,r,e in CASES:
        g=adjudicate(r,mode)
        if mode!="full": g=g+(e[2],) if False else g
        good=(g==e);ok+=good;print(f"{'ok  ' if good else 'FAIL'} {n}: {g}")
    print(f"withdrawal-source{'' if mode=='full' else '-'+mode}: {ok}/{len(CASES)}");return ok
if __name__=="__main__":
    if "--negative" in sys.argv: run("source_as_verdict");run("absent_is_na")
    elif "--mutations" in sys.argv:
        muts=[base(withdrawal_source="third-party"),base(evaluated=False),base(withdrawal_on_file=False,withdrawal_source=None),base(deployed_after_withdrawal=False)]
        print(f"mutations: {sum(adjudicate(r)!=adjudicate(base()) for r in muts)}/{len(muts)}")
    else: sys.exit(0 if run()==len(CASES) else 1)
