#!/usr/bin/env python3
"""Daev GNAP agent_operations -02: shared ceilings across replicas/tokens.
Synthetic transcription; not GNAP code."""
import sys
def run_scenario(calls,mode="full"):
    # calls: list of dicts replica, token, op, outcome known/unknown
    ceiling=10; used=0; per_replica={}; per_token={}
    out=[]
    for c in calls:
        if mode=="per_replica":
            n=per_replica.get(c["replica"],0)
            ok=n<ceiling; per_replica[c["replica"]]=n+(1 if ok else 0)
        elif mode=="per_token":
            n=per_token.get(c["token"],0)
            ok=n<ceiling; per_token[c["token"]]=n+(1 if ok else 0)
        elif mode=="refund_unknown":
            ok=used<ceiling
            if ok and c["outcome"]=="known": used+=1
        else:
            ok=used<ceiling
            if ok: used+=1  # reserve before dispatch; unknown stays counted
        out.append("ALLOW" if ok else "REFUSE")
    return out
def scenario():
    calls=[]
    for i in range(12):
        calls.append(dict(replica=f"r{i%3}",token=f"t{i%2}",op="comment",outcome="unknown" if i==9 else "known"))
    return calls
EXPECTED=["ALLOW"]*10+["REFUSE","REFUSE"]
def run(mode="full"):
    got=run_scenario(scenario(),mode)
    ok=sum(g==e for g,e in zip(got,EXPECTED))
    print(f"shared-ceiling{'' if mode=='full' else '-'+mode}: {ok}/12  {got}")
    return ok
if __name__=="__main__":
    if "--negative" in sys.argv:
        for m in ("per_replica","per_token","refund_unknown"): run(m)
    elif "--mutations" in sys.argv:
        base=run_scenario(scenario())
        print(f"mutations: {sum(run_scenario(scenario(),m)!=base for m in ('per_replica','per_token','refund_unknown'))}/3")
    else: sys.exit(0 if run()==12 else 1)
