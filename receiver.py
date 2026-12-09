#!/usr/bin/env python3
def decide(identity_ok,scope_ok,revoked):
    if revoked: return "REFUSE"
    if not identity_ok or not scope_ok: return "NOT EVALUABLE"
    return "ALLOW"
if __name__=="__main__":
    assert decide(1,1,0)=="ALLOW" and decide(1,1,1)=="REFUSE" and decide(0,1,0)=="NOT EVALUABLE"
    print("receiver 3/3")
