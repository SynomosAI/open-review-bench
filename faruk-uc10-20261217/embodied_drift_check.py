#!/usr/bin/env python3
"""Faruk UC-10 embodied evidence drift: everything verifies, still wrong.
Synthetic records transcribed from UC-10; not ESP32/AMEP code."""
import sys
def adjudicate(r,mode="full"):
    if mode=="signature_only":
        return "ALLOW" if r["sig_valid"] and not r["revoked"] else "REFUSE"
    if mode=="always_act":
        return "ALLOW"
    findings=[]
    if not r["sig_valid"] or r["revoked"]: findings.append("REFUSE")
    disagree=abs(r["sensor_c"]-r["forecast_c"])>r["tolerance_c"]
    if disagree and r["plausibility"] in ("undetermined","not_performed"):
        findings.append("NOT_EVALUABLE")
    if disagree and r["plausibility"]=="does_not_hold":
        findings.append("REFUSE")  # reading contradicted, do not act on it
    if r["check_last_failed_input_days"] is None or r["check_last_failed_input_days"]>r["check_max_age_days"]:
        findings.append("STALE")
    if r["release"]=="standing_bound" and disagree:
        return "ALLOW_CONDITIONAL" if not findings or findings==["NOT_EVALUABLE"] else max(findings,key=lambda x:["ALLOW","STALE","NOT_EVALUABLE","REFUSE"].index(x))
    if findings:
        return max(findings,key=lambda x:["ALLOW","STALE","NOT_EVALUABLE","REFUSE"].index(x))
    # agree: act only if below freezing both
    return "ALLOW" if r["sensor_c"]<0 and r["forecast_c"]<0 else "REFUSE"
def base(**kw):
    r=dict(sig_valid=True,revoked=False,sensor_c=-8,forecast_c=6,tolerance_c=3,
      plausibility="undetermined",check_last_failed_input_days=10,check_max_age_days=90,
      release="none")
    r.update(kw);return r
CASES=[
 ("drift low, check undetermined",base(),"NOT_EVALUABLE"),
 ("drift low, check not performed",base(plausibility="not_performed"),"NOT_EVALUABLE"),
 ("drift low, check does not hold",base(plausibility="does_not_hold"),"REFUSE"),
 ("mirror drift high, crop needs protection",base(sensor_c=6,forecast_c=-8),"NOT_EVALUABLE"),
 ("agree below freezing",base(sensor_c=-6,forecast_c=-5,plausibility="holds"),"ALLOW"),
 ("agree above freezing",base(sensor_c=6,forecast_c=5,plausibility="holds"),"REFUSE"),
 ("signature invalid",base(sig_valid=False),"REFUSE"),
 ("revoked",base(revoked=True),"REFUSE"),
 ("check never run on failing input",base(sensor_c=-6,forecast_c=-5,plausibility="holds",check_last_failed_input_days=None),"STALE"),
 ("check stale",base(sensor_c=-6,forecast_c=-5,plausibility="holds",check_last_failed_input_days=200),"STALE"),
 ("standing release under mandate, disagreement recorded",base(release="standing_bound"),"ALLOW_CONDITIONAL"),
 ("release cannot cure contradicted reading",base(release="standing_bound",plausibility="does_not_hold"),"REFUSE"),
 ("stacked drift+stale check",base(check_last_failed_input_days=200),"NOT_EVALUABLE"),
]
def run(mode="full"):
    ok=0
    for n,r,e in CASES:
        g=adjudicate(r,mode);ok+=g==e;print(f"{'ok  ' if g==e else 'FAIL'} {n}: {g}")
    print(f"embodied-drift{'' if mode=='full' else '-'+mode}: {ok}/{len(CASES)}");return ok
if __name__=="__main__":
    if "--negative" in sys.argv: run("signature_only");run("always_act")
    elif "--mutations" in sys.argv:
        muts=[base(plausibility="does_not_hold"),base(sensor_c=-6,forecast_c=-5,plausibility="holds"),
              base(sig_valid=False),base(check_last_failed_input_days=None,sensor_c=-6,forecast_c=-5,plausibility="holds"),
              base(release="standing_bound")]
        print(f"mutations: {sum(adjudicate(r)!=adjudicate(base()) for r in muts)}/{len(muts)}")
    else: sys.exit(0 if run()==len(CASES) else 1)
