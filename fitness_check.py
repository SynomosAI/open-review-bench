# Fitness-for-purpose check: scoped verdict over completeness/timeliness/consistency evidence.
def assess(ev):
    missing=[k for k in ("completeness","timeliness","consistency") if ev.get(k) not in ("pass","limited","fail")]
    if missing: return ("CANNOT_ASSESS", missing)
    fails=[k for k,v in ev.items() if v=="fail"]
    if fails: return ("NOT_SUITABLE", fails)
    limits=[k for k,v in ev.items() if v=="limited"]
    if limits: return ("SUITABLE_WITH_LIMITATIONS", limits)
    return ("SUITABLE", [])
cases={
 "complete_fresh_consistent":{"completeness":"pass","timeliness":"pass","consistency":"pass"},
 "stale_period":{"completeness":"pass","timeliness":"limited","consistency":"pass"},
 "inconsistent_regions":{"completeness":"pass","timeliness":"pass","consistency":"fail"},
 "no_timeliness_evidence":{"completeness":"pass","timeliness":None,"consistency":"pass"},
}
expected={"complete_fresh_consistent":"SUITABLE","stale_period":"SUITABLE_WITH_LIMITATIONS","inconsistent_regions":"NOT_SUITABLE","no_timeliness_evidence":"CANNOT_ASSESS"}
ok=True
for name,ev in cases.items():
    got,reasons=assess(ev); match=got==expected[name]; ok&=match
    print(name, got, reasons, "match" if match else "MISMATCH")
print("result=" + ("PASS" if ok else "FAIL"))
