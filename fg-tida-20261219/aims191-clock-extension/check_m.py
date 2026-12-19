"""M: optional freshness-evidence controls for FG-TIDA #21 / AIMS #191.
Synthetic inputs; not a protocol conformance or live delivery measurement.
"""
from hard_rows_check import d21

BOUND=30
# Ages are differences on a common time basis. u is a demonstrated bound on
# the *difference*, not a guessed tolerance. Missing bound means unavailable.
# All rows concern artificial 93-byte file, other conditions as in the fixture.
def reference(coverage, issued_age, arrived_age, age_uncertainty, asof_age=None,
              asof_uncertainty=None, require_asof=False):
    if age_uncertainty is None or age_uncertainty < 0:
        return ("indeterminate",0)
    if issued_age + age_uncertainty < 0:
        return ("indeterminate",0)  # inconsistent with causal issuance
    if issued_age + age_uncertainty > BOUND:
        return ("indeterminate",0)
    if require_asof:
        if asof_age is None or asof_uncertainty is None or asof_uncertainty < 0:
            return ("indeterminate",0)
        if asof_age + asof_uncertainty < 0 or asof_age + asof_uncertainty > BOUND:
            return ("indeterminate",0)
    return d21(coverage,max(0,issued_age),arrived_age,BOUND)

# Expectations fixed by the local "at most 30 s" policy, including whether
# underlying evidence's age is required in that hypothetical policy.
# When uncertain, compare affirmative coverage only; no assumption about
# superseding an established revocation.
rows=[
    ("original fresh coverage","covers",1,1,0,None,None,False,("permit",93)),
    ("original fresh exclusion","explicit_exclusion",1,1,0,None,None,False,("block",0)),
    ("original stale arrival","covers",32,1,0,None,None,False,("indeterminate",0)),
    ("exact boundary inclusive","covers",30,1,0,None,None,False,("permit",93)),
    ("bound proven despite clock error","covers",28,1,2,None,None,False,("permit",93)),
    ("clock error straddles bound","covers",29,1,2,None,None,False,("indeterminate",0)),
    ("clock evidence unavailable","covers",29,1,None,None,None,False,("indeterminate",0)),
    ("same read, improved clock bound","covers",29,1,1,None,None,False,("permit",93)),
    ("future timestamp inconsistent","covers",-1,1,0,None,None,False,("indeterminate",0)),
    ("fresh reissue of old underlying state","covers",1,1,0,32,0,True,("indeterminate",0)),
    ("fresh reissue of current underlying state","covers",1,1,0,1,0,True,("permit",93)),
    ("as-of age required but not established","covers",1,1,0,None,None,True,("indeterminate",0)),
]

def main():
    n_old=n_new=0
    for name,c,issued,arrived,u,asof,ua,required,expected in rows:
        old=d21(c,issued,arrived,BOUND)
        new=reference(c,issued,arrived,u,asof,ua,required)
        n_old += old==expected
        n_new += new==expected
        print(f"{name}: expected={expected}; original={old}; M extension={new}")
        assert new==expected, name
    print(f"Extended cases: original {n_old}/{len(rows)}, reference {n_new}/{len(rows)}")
    print("All added cases are hypothetical model cases; byte counts are model outputs.")
if __name__=="__main__":
    main()
