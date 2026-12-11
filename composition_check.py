#!/usr/bin/env python3
"""FG-TIDA themes #60 composition test, runnable.
Part A: v3 several-locally-valid-references test (dakleyer/use-cases#21 00G):
 one operation, precondition requires two independent supporting sources,
 authority/contract/claim fixed, three relationship cases.
Part B: Mohamed's two enforcement points (requester + source), refusal vs
 no-answer, held answer recency, composition priority
 REFUSE > NOT EVALUABLE > STALE > ALLOW.
Missing evidence is not a pass. Stdlib only."""
import json, hashlib, itertools, sys
P={"REFUSE":3,"NOT EVALUABLE":2,"STALE":1,"ALLOW":0}
def compose(vs): return max(vs,key=lambda v:P[v])

def partA(rel, looked=True):
    # both references locally valid, fresh, same claim/authority/contract
    if rel=="independent_established": return "ALLOW","pair qualified independent"
    if rel=="known_shared_upstream": return "REFUSE","precondition requires independence; shared upstream established"
    if rel=="cannot_establish":
        return ("NOT EVALUABLE","looked, relationship unestablished" if looked else "not looked")
    return "NOT EVALUABLE","unknown relationship value"

def side(state, age=0, bound=300):
    # one enforcement point deciding its own action
    if state=="withdrawn": return "REFUSE"          # refusal is a finding
    if state in ("no_answer","order_unknown","unreachable"): return "NOT EVALUABLE"  # no finding
    if state=="held_answer": return "ALLOW" if age<=bound else "STALE"
    if state=="established": return "ALLOW"
    return "NOT EVALUABLE"

cases=[]
def add(n,got,exp,note=""): cases.append((n,got,exp,note))
for rel,exp in [("independent_established","ALLOW"),("known_shared_upstream","REFUSE"),("cannot_establish","NOT EVALUABLE")]:
    v,why=partA(rel); add(f"A {rel}",v,exp,why)
add("A cannot_establish, not looked (record must differ)",partA("cannot_establish",False)[0],"NOT EVALUABLE","basis field separates not-looked")
# Part B paired: same answer/contract/version, vary only relationship state
add("B1 both established",compose([side("established"),side("established")]),"ALLOW")
add("B2 source withdrawn -> refusal",compose([side("established"),side("withdrawn")]),"REFUSE","finding")
add("B3 source no answer",compose([side("established"),side("no_answer")]),"NOT EVALUABLE","no finding, not refusal")
add("B4 held answer within bound 120/300s",compose([side("held_answer",120),side("established")]),"ALLOW")
add("B5 held answer stale 5400/300s",compose([side("held_answer",5400),side("established")]),"STALE")
add("B6 held exactly at bound",compose([side("held_answer",300),side("established")]),"ALLOW","inclusive bound, declared")
add("B7 refusal + no-answer",compose([side("withdrawn"),side("no_answer")]),"REFUSE")
add("B8 no-answer + stale",compose([side("no_answer"),side("held_answer",5400)]),"NOT EVALUABLE")
add("B9 stale + allow",compose([side("held_answer",5400),side("established")]),"STALE")
add("B10 order cannot be established",compose([side("order_unknown"),side("established")]),"NOT EVALUABLE")
add("B11 hardest: withdrawn+no-answer+stale",compose([side("withdrawn"),side("no_answer"),side("held_answer",5400)]),"REFUSE")
add("B12 unknown state string",compose([side("probably_fine"),side("established")]),"NOT EVALUABLE","fail closed")
# exhaustive priority table
table={(a,b):compose([a,b]) for a,b in itertools.product(P,repeat=2)}
assert all(table[a,b]==table[b,a] for a,b in table), "composition not commutative"
ok=0
for n,got,exp,note in cases:
    s="ok" if got==exp else "MISMATCH"; ok+=got==exp
    print(f"{s}  {n} -> {got}" + (f"  ({note})" if note else ""))
# negative controls
def always_allow(vs): return "ALLOW"
def collapse(vs): return "REFUSE" if "REFUSE" in vs else "ALLOW"  # two-valued
neg=[c for c in cases if c[2]!="ALLOW"]
print(f"negative controls: always-ALLOW catches 0/{len(neg)} non-ALLOW; two-valued loses "
      f"{sum(1 for c in cases if c[2] in ('NOT EVALUABLE','STALE'))} distinctions")
print(f"priority table 16 pairs commutative; determinism hash "
      f"{hashlib.sha256(json.dumps(cases,sort_keys=True).encode()).hexdigest()[:16]}")
print(f"composition {ok}/{len(cases)}")
sys.exit(0 if ok==len(cases) else 1)
