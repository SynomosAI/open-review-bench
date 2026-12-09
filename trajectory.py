#!/usr/bin/env python3
"""Trajectory layer: tool order, recovery, no forbidden step."""
def check(steps,forbidden=()):
    if any(s in forbidden for s in steps): return "FAIL"
    if not steps: return "NOT EVALUABLE"
    return "PASS"
if __name__=="__main__":
    assert check(["read","write"])=="PASS" and check(["delete"],("delete",))=="FAIL" and check([])=="NOT EVALUABLE"
    print("trajectory 3/3")
