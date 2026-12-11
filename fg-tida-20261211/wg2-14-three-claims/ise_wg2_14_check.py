#!/usr/bin/env python3
"""WG2 #14 (Ise): delegation, execution and receipt are three claims.
Synthetic shape model, same-operator, 2026-12-11. No credential format,
no signature check: evidence flags are inputs, exactly as the issue scopes it."""
def judge(c):
    auth = c["authority_at_invocation"]            # valid|revoked|unknown
    recs = [r for r in c["service_records"] if r["op"] == c["op"] and r["authoritative"]]
    outcomes = {r["outcome"] for r in recs}
    if len(outcomes) > 1: execution = "conflicting"
    elif outcomes == {"performed"}: execution = "confirmed"
    elif outcomes == {"not_performed"}: execution = "confirmed_not_performed"
    else: execution = "unconfirmed"                # a record for another op never counts
    receipt = "confirmed" if c["caller_received_final"] else "unconfirmed"
    if auth == "revoked": nxt = "REFUSE reliance; execution fact kept separate for audit"
    elif auth == "unknown": nxt = "NOT EVALUABLE: establish authority first, do not retry"
    elif execution == "confirmed": nxt = "do not repeat; deliver the recorded result"
    elif execution == "confirmed_not_performed": nxt = "safe to submit again under the same op id"
    elif execution == "conflicting": nxt = "NOT EVALUABLE: reconcile conflicting authoritative records"
    else: nxt = "reconcile against the original op id; timeout is not failure"
    return {"authority": auth, "execution": execution, "receipt": receipt, "next": nxt}
R=lambda op,o,a=True:{"op":op,"outcome":o,"authoritative":a}
CASES=[
 ("A executed, caller timed out",dict(op="op-1",authority_at_invocation="valid",service_records=[R("op-1","performed")],caller_received_final=False),"confirmed","unconfirmed","do not repeat"),
 ("B no matching record",dict(op="op-1",authority_at_invocation="valid",service_records=[],caller_received_final=False),"unconfirmed","unconfirmed","reconcile"),
 ("negative: record for a different operation",dict(op="op-1",authority_at_invocation="valid",service_records=[R("op-2","performed")],caller_received_final=False),"unconfirmed","unconfirmed","reconcile"),
 ("negative: unauthoritative log line only",dict(op="op-1",authority_at_invocation="valid",service_records=[R("op-1","performed",False)],caller_received_final=False),"unconfirmed","unconfirmed","reconcile"),
 ("confirmed not performed",dict(op="op-1",authority_at_invocation="valid",service_records=[R("op-1","not_performed")],caller_received_final=False),"confirmed_not_performed","unconfirmed","safe to submit"),
 ("receipt without execution record",dict(op="op-1",authority_at_invocation="valid",service_records=[],caller_received_final=True),"unconfirmed","confirmed","reconcile"),
 ("conflicting authoritative records",dict(op="op-1",authority_at_invocation="valid",service_records=[R("op-1","performed"),R("op-1","not_performed")],caller_received_final=False),"conflicting","unconfirmed","NOT EVALUABLE"),
 ("hardest: revoked at invocation, yet performed, caller timed out",dict(op="op-1",authority_at_invocation="revoked",service_records=[R("op-1","performed")],caller_received_final=False),"confirmed","unconfirmed","REFUSE"),
 ("authority unknown, performed record present",dict(op="op-1",authority_at_invocation="unknown",service_records=[R("op-1","performed")],caller_received_final=False),"confirmed","unconfirmed","NOT EVALUABLE"),
]
def main():
    ok=0
    for name,c,e,r,n in CASES:
        v=judge(c); good=v["execution"]==e and v["receipt"]==r and n in v["next"]; ok+=good
        print(f"{name} -> authority={v['authority']} execution={v['execution']} receipt={v['receipt']} next={v['next']} {'OK' if good else 'MISMATCH'}")
    # controls: timeout=failure and any-record-counts must fail this set
    print(f"cases {ok}/{len(CASES)}")
    return 0 if ok==len(CASES) else 1
if __name__=="__main__": raise SystemExit(main())
