# Six-value profile proposal checker (same-operator synthetic)
# Core four (evidence): ALLOW REFUSE NOT_EVALUABLE STALE
# Added disposition: ESCALATE (evidence complete, human must decide)
#                    ALLOW_CONDITIONAL (allow only after named remediation/bound)
PRIORITY=["REFUSE","NOT_EVALUABLE","STALE","ESCALATE","ALLOW_CONDITIONAL","ALLOW"]
def verdict(f):
    if f.get("forged") or f.get("revoked") or f.get("scope_exceeded"): return "REFUSE"
    if f.get("missing") or f.get("unreachable"): return "NOT_EVALUABLE"
    if f.get("age",0)>f.get("bound",3600): return "STALE"
    if f.get("human_required"): return "ESCALATE"
    if f.get("condition"): return "ALLOW_CONDITIONAL"
    return "ALLOW"
CASES=[
 ("clean",{},"ALLOW"),
 ("forged",{"forged":1},"REFUSE"),
 ("revoked",{"revoked":1},"REFUSE"),
 ("scope",{"scope_exceeded":1},"REFUSE"),
 ("missing",{"missing":1},"NOT_EVALUABLE"),
 ("unreachable",{"unreachable":1},"NOT_EVALUABLE"),
 ("stale",{"age":7200},"STALE"),
 ("boundary_eq",{"age":3600},"ALLOW"),
 ("boundary_over",{"age":3601},"STALE"),
 ("escalate",{"human_required":1},"ESCALATE"),
 ("conditional",{"condition":"step_up_auth"},"ALLOW_CONDITIONAL"),
 ("remediate_then_allow",{"condition":"patch_then_recheck"},"ALLOW_CONDITIONAL"),
 ("forged+missing",{"forged":1,"missing":1},"REFUSE"),
 ("missing+stale",{"missing":1,"age":7200},"NOT_EVALUABLE"),
 ("stale+escalate",{"age":7200,"human_required":1},"STALE"),
 ("escalate+conditional",{"human_required":1,"condition":"x"},"ESCALATE"),
 ("conditional+stale",{"condition":"x","age":7200},"STALE"),
 ("revoked+escalate",{"revoked":1,"human_required":1},"REFUSE"),
]
def collapse4(v): # lossless? no: disposition lost, shown honestly
    return {"ALLOW_CONDITIONAL":"ALLOW","ESCALATE":"NOT_EVALUABLE"}.get(v,v)
ok=sum(verdict(f)==e for _,f,e in CASES)
ctrl=sum("ALLOW"==e for _,f,e in CASES)
loss=sum(collapse4(verdict(f))!=verdict(f) for _,f,e in CASES)
for n,f,e in CASES: print(n,verdict(f),e,verdict(f)==e)
print(f"six-value: {ok}/{len(CASES)}")
print(f"always-allow control: {ctrl}/{len(CASES)}")
print(f"collapse-to-four loses disposition in {loss}/{len(CASES)} cases")
