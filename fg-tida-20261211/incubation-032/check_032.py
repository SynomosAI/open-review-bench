#!/usr/bin/env python3
"""INCUBATION-032 v0.1: bench input for WG2 D3, agent identity under
changing composition.

D3 assesses identity paths (design invariants, dependencies, further
paths) against D1.  A path cannot be assessed with prose alone: this
file is the fixture shape we propose the bench carry, and a reference
decision over it.  Each case states the registered invariant set, the
composition before and after a change, and whether the change was
recorded.  Verdicts: a declared invariant broken by the change is
REFUSE (the old identity may not simply continue); a component with no
registered identity, an unrecorded change, or an invariant nobody
declared is NOT EVALUABLE; composition evidence older than the class
window is STALE; a recorded change that keeps every invariant is
ALLOW.  Priority REFUSE > NOT EVALUABLE > STALE > ALLOW.  It decides
over stated sets; it does not attest a running agent or measure code.
"""
import sys

def judge(c):
    inv, after = c.get("invariants"), c.get("after")
    recorded, age, win = c.get("change_recorded"), c.get("evidence_age_s"), c.get("window_s", 3600)
    if not isinstance(inv, (list, tuple)) or not isinstance(after, dict):
        return "NOT EVALUABLE"
    if not isinstance(recorded, bool) or isinstance(age, bool) or not isinstance(age, (int, float)):
        return "NOT EVALUABLE"
    if not inv:
        return "NOT EVALUABLE"          # no invariant declared: nothing to be identical under
    broken = [k for k in inv if k in after and after[k] is False]
    if broken:
        return "REFUSE"
    if any(k not in after or after[k] is None for k in inv):
        return "NOT EVALUABLE"          # an invariant nobody checked
    if any(v == "unregistered" for v in c.get("components", {}).values()):
        return "NOT EVALUABLE"
    if not recorded:
        return "NOT EVALUABLE"          # composition changed off the record
    if age > win:
        return "STALE"
    return "ALLOW"

I = ["owner", "purpose", "authority-scope", "model-family"]
OK = {k: True for k in I}
B = {"invariants": I, "after": OK, "change_recorded": True, "evidence_age_s": 60,
     "components": {"planner": "registered", "tool-a": "registered"}}
CASES = [
    (B, "ALLOW", "tool swapped, change recorded, every invariant holds"),
    ({**B, "after": {**OK, "authority-scope": False}}, "REFUSE",
     "new component widens authority scope: old identity may not continue"),
    ({**B, "after": {**OK, "owner": False}}, "REFUSE", "owner changed under the same identifier"),
    ({**B, "components": {"planner": "registered", "tool-b": "unregistered"}}, "NOT EVALUABLE",
     "a component with no registered identity joined the composition"),
    ({**B, "change_recorded": False}, "NOT EVALUABLE", "composition changed, nothing recorded"),
    ({**B, "invariants": []}, "NOT EVALUABLE", "no invariant declared at registration"),
    ({**B, "after": {k: True for k in I[:3]}}, "NOT EVALUABLE",
     "model-family invariant never checked after the change"),
    ({**B, "evidence_age_s": 99999}, "STALE", "composition evidence far past the class window"),
    ({**B, "after": {**OK, "purpose": False}, "change_recorded": False}, "REFUSE",
     "composite: purpose broken and unrecorded, refusal is final"),
    ({**B, "evidence_age_s": 99999, "change_recorded": False}, "NOT EVALUABLE",
     "composite: unrecorded and old, missing outranks stale"),
    ({**B, "evidence_age_s": "recent"}, "NOT EVALUABLE", "string age is malformed"),
    ({**B, "components": {"planner": "registered"}}, "ALLOW",
     "component removed, recorded, invariants hold: shrinking is a change too"),
]

def run(fn, label):
    bad = 0
    for c, want, name in CASES:
        got = fn(c); bad += got != want
        print(f"{name} -> {got} ({want})")
    print(f"{label} {len(CASES)-bad}/{len(CASES)}")
    return bad

if __name__ == "__main__":
    if "--negative" in sys.argv:
        a = run(lambda c: "ALLOW", "always-ALLOW control")
        f = run(lambda c: "ALLOW" if c.get("change_recorded") else judge(c),
                "recorded-means-identical control")
        print(f"negative controls caught: always-ALLOW wrong on {a}, recorded-only wrong on {f}")
        sys.exit(0 if a and f else 1)
    sys.exit(1 if run(judge, "check_032 self-test") else 0)
