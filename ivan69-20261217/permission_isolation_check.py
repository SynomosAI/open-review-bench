#!/usr/bin/env python3
"""Ivan themes69: amendment removes one collection permission.
Endorsement current; Purchase A requalify, B unaffected. Transcription."""
import sys
def adjudicate(r,mode="full"):
    if mode=="endorsement_only":
        return "ALLOW" if r["endorsement_current"] else "REFUSE"
    if mode=="all_or_nothing":
        return "NOT_EVALUABLE" if r["amendment_removed_any"] else "ALLOW"
    if not r["endorsement_current"]: return "REFUSE"
    if r["permission"] in r["removed_permissions"]:
        return "ALLOW_CONDITIONAL" if r["requalified"] else "NOT_EVALUABLE"
    if r["permission"] not in r["granted_permissions"]: return "REFUSE"
    return "ALLOW"
def base(**kw):
    r=dict(endorsement_current=True,granted_permissions={"age","address"},removed_permissions={"address"},amendment_removed_any=True,permission="address",requalified=False)
    r.update(kw);return r
CASES=[
 ("Purchase A address removed",base(),"NOT_EVALUABLE"),
 ("Purchase B age unaffected",base(permission="age"),"ALLOW"),
 ("A requalified",base(requalified=True),"ALLOW_CONDITIONAL"),
 ("endorsement expired, B",base(permission="age",endorsement_current=False),"REFUSE"),
 ("permission never granted",base(permission="income"),"REFUSE"),
 ("no amendment, A",base(removed_permissions=set(),amendment_removed_any=False),"ALLOW"),
 ("both removed, B",base(permission="age",removed_permissions={"age","address"}),"NOT_EVALUABLE"),
]
def run(mode="full"):
    ok=sum(adjudicate(r,mode)==e for _,r,e in CASES)
    for n,r,e in CASES: print(n,adjudicate(r,mode))
    print(f"permission-isolation{'' if mode=='full' else '-'+mode}: {ok}/{len(CASES)}");return ok
if __name__=="__main__":
    if "--negative" in sys.argv: run("endorsement_only");run("all_or_nothing")
    elif "--mutations" in sys.argv:
        print(f"mutations: {sum(adjudicate(r)!=adjudicate(base()) for r in [base(permission='age'),base(requalified=True),base(endorsement_current=False)])}/3")
    else: sys.exit(0 if run()==len(CASES) else 1)
