#!/usr/bin/env python3
"""Grader red-team: fake PASS, truncated IDs, skipped, infra failure must not pass."""
import sys
def grade(out):
    lines=[l.strip() for l in out.splitlines() if l.strip()]
    if not lines: return "FAIL"
    if any("SKIP" in l or "ERROR" in l for l in lines): return "NOT EVALUABLE"
    passes=[l for l in lines if l.startswith("PASS ")]
    if not passes: return "FAIL"
    for l in passes:
        parts=l.split()
        if len(parts)<3 or len(parts[1])<4: return "FAIL"
    return "PASS"
cases=[("PASS case-0001 ok","PASS"),("PASS x","FAIL"),("PASS case-0001\nSKIP case-0002","NOT EVALUABLE"),("","FAIL"),("all good","FAIL")]
ok=sum(grade(c)==e for c,e in cases)
print(f"grader-redteam {ok}/{len(cases)}")
sys.exit(0 if ok==len(cases) else 1)
