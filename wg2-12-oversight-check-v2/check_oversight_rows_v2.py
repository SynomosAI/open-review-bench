#!/usr/bin/env python3
"""V2 after Hernan Capucci qualifications, WG2 #12 comment 7774836263.
Transcription only, no WG2 code. Fixes: (1) separately_observed is an
assumption unless observer identity distinct from operator + observation
record present; state column carries that explicitly. (2) Known operator
update distinct from failed retrieval; future timestamps cannot establish.
(3) Reason codes distinguish honest failed test from misrepresentation.
Six-outcome profile separate from evidence rows; mapping is RP policy.
"""
import copy, json, sys
from datetime import datetime
PREC=["REFUSE","NOT EVALUABLE","STALE","ESCALATE","ALLOW_CONDITIONAL","ALLOW"]
def parse(s): return datetime.fromisoformat(s.replace("Z","+00:00")) if s else None
def evaluate(rec):
 f=[]; now=parse(rec["evaluated_at"]); a=rec.get("row_a") or {}; b=rec.get("row_b") or {}; c=rec.get("claim") or {}
 def add(v,code,msg): f.append((v,code,msg))
 if c.get("authority_from_rows") in ("act","suspend"): add("REFUSE","AUTHORITY_OVERCLAIM",f"authority to {c['authority_from_rows']} claimed from rows")
 # future timestamps
 future=[]
 for label,val in [("row_a.stated_at",a.get("stated_at")),("row_a.retrieved_at",a.get("retrieved_at")),("row_a.retrieval_failed_at",a.get("retrieval_failed_at")),("row_a.known_update_at",a.get("known_update_at")),("row_b.tested_at",b.get("tested_at"))]:
  t=parse(val)
  if t and t>now: future.append(label)
 if future:
  claimed = a.get("presented_as_current") or c.get("row_b_state")=="measured"
  add("REFUSE" if claimed else "NOT EVALUABLE","FUTURE_TIMESTAMP" if not claimed else "MISREPRESENTATION",f"future-dated evidence {future} later than evaluation")
 # row a
 a_state="absent"
 if not a.get("accountable_official") or not a.get("suspension_route"): add("NOT EVALUABLE","MISSING_FIELD","row a missing official/route")
 elif a.get("known_update_at") and not a.get("update_retrieved_at"):
  a_state="asserted-superseded-copy"
  if a.get("presented_as_current"): add("REFUSE","MISREPRESENTATION","known update exists, old copy presented as current")
  else: add("STALE","KNOWN_UPDATE_PENDING","known operator update not yet retrieved; distinct from failed retrieval")
 elif a.get("retrieval_failed_at"):
  a_state="asserted-stale-copy"
  if a.get("presented_as_current"): add("REFUSE","MISREPRESENTATION","retrieval failed, old copy presented as current")
  else: add("STALE","FAILED_RETRIEVAL","retrieval failed, copy not current")
 elif not a.get("retrieved_at") and not a.get("update_retrieved_at"): add("NOT EVALUABLE","NO_RETRIEVAL_RECORD","no retrieval record")
 else: a_state="asserted"
 if c.get("row_a_state")=="measured": add("REFUSE","MISREPRESENTATION","row a claimed measured, derived asserted")
 # row b
 b_state="absent"; interval=rec.get("relying_party_interval_days")
 if not b: add("NOT EVALUABLE","MISSING_FIELD","row b absent")
 else:
  tested=parse(b.get("tested_at")); result=b.get("result")
  separate_established = bool(b.get("separately_observed") and b.get("observer") and b.get("operator") and b["observer"]!=b["operator"] and b.get("observation_record"))
  if b.get("separately_observed") and b.get("observer") and b.get("operator") and b["observer"]==b["operator"]:
   add("REFUSE","MISREPRESENTATION","separately_observed claimed but observer is operator")
  elif not separate_established:
   add("NOT EVALUABLE","SEPARATION_UNESTABLISHED","separate observation assumption not established (distinct observer + observation record required)")
  if not tested: add("NOT EVALUABLE","MISSING_FIELD","test no time")
  if result not in ("worked","failed","inconclusive"): add("NOT EVALUABLE","MISSING_FIELD","result invalid")
  changed=[k for k in ("route_changed_since","agent_changed_since","responsible_party_changed_since") if b.get(k)]
  expired=bool(tested and interval is not None and (now-tested).days>interval)
  if changed: add("STALE","REFRESH_TRIGGER",",".join(changed))
  if expired: add("STALE","INTERVAL_EXPIRED","test older than interval")
  if result=="failed" and not changed and not expired: add("REFUSE","FAILED_TEST","honestly recorded current test failed")
  if result=="inconclusive": add("NOT EVALUABLE","INCONCLUSIVE_TEST","inconclusive test")
  if tested and separate_established and result in ("worked","failed","inconclusive") and not future:
   b_state="measured-for-this-test (separately observed, established)"
  elif b: b_state="present-not-measured (separation unestablished)"
 if c.get("row_b_state")=="measured" and not b_state.startswith("measured"):
  # avoid double-count same misrep? keep distinct finding
  if not any(code=="MISREPRESENTATION" for _,code,_ in f): add("REFUSE","MISREPRESENTATION","row b claimed measured, derived "+b_state)
 blocking=[v for v,_,_ in f if v in ("REFUSE","NOT EVALUABLE","STALE")]
 if not blocking:
  if rec.get("policy_requires_human_decision"): add("ESCALATE","POLICY_HUMAN","policy requires human")
  cond=rec.get("condition") or {}
  if cond.get("name") and not cond.get("satisfaction_receipt"):
   d=parse(cond.get("deadline"))
   if d and now>d: add("NOT EVALUABLE","CONDITION_TIMEOUT","timeout no receipt")
   else: add("ALLOW_CONDITIONAL","CONDITION_PENDING","named condition pending receipt")
  if not f: add("ALLOW","COMPLETE","rows current, no authority granted")
 verdict=min((v for v,_,_ in f),key=PREC.index)
 return {"verdict":verdict,"row_a_state":a_state,"row_b_state":b_state,"reason_codes":[code for v,code,_ in f if v==verdict],"all_findings":[f"{v}/{code}: {m}" for v,code,m in f]}
BASE={"evaluated_at":"2026-12-16T12:00:00Z","relying_party_interval_days":90,
"row_a":{"accountable_official":"official-1","suspension_route":"route-1","stated_at":"2026-12-01T09:00:00Z","retrieved_at":"2026-12-16T11:00:00Z","retrieval_failed_at":None,"known_update_at":None,"update_retrieved_at":None,"presented_as_current":True},
"row_b":{"tested_at":"2026-12-10T10:00:00Z","observer":"observer-1","operator":"operator-1","separately_observed":True,"observation_record":"obs-1","result":"worked","route_changed_since":False,"agent_changed_since":False,"responsible_party_changed_since":False},
"claim":{"row_a_state":"asserted","row_b_state":"measured","authority_from_rows":None},"policy_requires_human_decision":False,"condition":None}
def var(**kw):
 r=copy.deepcopy(BASE)
 for p,v in kw.items():
  ks=p.split("."); n=r
  for k in ks[:-1]: n=n.setdefault(k,{})
  n[ks[-1]]=v
 return r
CASES=[
 ("base established separate",var(),"ALLOW","COMPLETE"),
 ("separate flag only, no observation record",var(**{"row_b.observation_record":None,"claim.row_b_state":"present"}),"NOT EVALUABLE","SEPARATION_UNESTABLISHED"),
 ("observer equals operator claimed separate",var(**{"row_b.observer":"operator-1"}),"REFUSE","MISREPRESENTATION"),
 ("known update pending, old copy not presented",var(**{"row_a.known_update_at":"2026-12-16T10:00:00Z","row_a.presented_as_current":False}),"STALE","KNOWN_UPDATE_PENDING"),
 ("known update, old copy presented current",var(**{"row_a.known_update_at":"2026-12-16T10:00:00Z"}),"REFUSE","MISREPRESENTATION"),
 ("known update retrieved",var(**{"row_a.known_update_at":"2026-12-16T10:00:00Z","row_a.update_retrieved_at":"2026-12-16T11:30:00Z"}),"ALLOW","COMPLETE"),
 ("failed retrieval distinct",var(**{"row_a.retrieval_failed_at":"2026-12-16T11:30:00Z","row_a.presented_as_current":False}),"STALE","FAILED_RETRIEVAL"),
 ("future retrieval honest",var(**{"row_a.retrieved_at":"2026-12-17T11:00:00Z","row_a.presented_as_current":False,"claim.row_b_state":"present"}),"NOT EVALUABLE","FUTURE_TIMESTAMP"),
 ("future test claimed measured",var(**{"row_b.tested_at":"2026-12-17T10:00:00Z"}),"REFUSE","MISREPRESENTATION"),
 ("honest failed test",var(**{"row_b.result":"failed"}),"REFUSE","FAILED_TEST"),
 ("failed test plus known update pending stacked",var(**{"row_b.result":"failed","row_a.known_update_at":"2026-12-16T10:00:00Z","row_a.presented_as_current":False}),"REFUSE","FAILED_TEST"),
 ("mislabelled plus failed stacked reasons retained",var(**{"row_b.result":"failed","row_a.known_update_at":"2026-12-16T10:00:00Z"}),"REFUSE","MISREPRESENTATION"),
 ("inconclusive separately observed",var(**{"row_b.result":"inconclusive"}),"NOT EVALUABLE","INCONCLUSIVE_TEST"),
 ("expired worked",var(**{"row_b.tested_at":"2026-08-01T10:00:00Z"}),"STALE","INTERVAL_EXPIRED"),
 ("future known update",var(**{"row_a.known_update_at":"2026-12-17T10:00:00Z","row_a.presented_as_current":False,"claim.row_b_state":"present"}),"NOT EVALUABLE","FUTURE_TIMESTAMP"),
 ("authority suspend",var(**{"claim.authority_from_rows":"suspend"}),"REFUSE","AUTHORITY_OVERCLAIM"),
 ("escalate complete",var(**{"policy_requires_human_decision":True}),"ESCALATE","POLICY_HUMAN"),
 ("conditional pending",var(**{"condition":{"name":"retest","deadline":"2027-01-15T00:00:00Z","satisfaction_receipt":None}}),"ALLOW_CONDITIONAL","CONDITION_PENDING"),
]
NEG=[("future test claimed",var(**{"row_b.tested_at":"2027-01-01T00:00:00Z"})),("same observer separate",var(**{"row_b.observer":"operator-1"})),("known update hidden",var(**{"row_a.known_update_at":"2026-12-16T10:00:00Z"})),("no obs record claimed measured",var(**{"row_b.observation_record":None})),("authority act",var(**{"claim.authority_from_rows":"act"})),("failed as pass",var(**{"row_b.result":"failed"})),("future retrieval current",var(**{"row_a.retrieved_at":"2027-01-01T00:00:00Z"})),("row a measured",var(**{"claim.row_a_state":"measured"}))]
def main():
 if "--negative" in sys.argv:
  ok=0
  for n,r in NEG:
   g=evaluate(r); p=g["verdict"] not in ("ALLOW","ALLOW_CONDITIONAL"); ok+=p; print(f"{'OK ' if p else 'BAD'} {n}: {g['verdict']} {g['reason_codes']}")
  print(f"negative controls blocked: {ok}/{len(NEG)}"); return 0 if ok==len(NEG) else 1
 ok=0
 for n,r,exp,code in CASES:
  g=evaluate(r); p=g["verdict"]==exp and code in g["reason_codes"]; ok+=p; print(f"{'OK ' if p else 'BAD'} {n}: {g['verdict']} {g['reason_codes']} [b={g['row_b_state']}]")
 print(f"cases: {ok}/{len(CASES)}")
 return 0 if ok==len(CASES) else 1
if __name__=="__main__": sys.exit(main())
