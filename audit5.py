#!/usr/bin/env python3
F=["inventory","identity","data_classification","policy_version","integrity"]
def check(d): return all(d.get(f) for f in F)
if __name__=="__main__":
    assert check({f:1 for f in F}) and not check({})
    print("audit5 2/2")
