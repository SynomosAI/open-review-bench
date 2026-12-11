#!/usr/bin/env python3
"""INCUBATION-028 v0.1: several parents, one child, and cycles.

A child granted by several parents holds at most the meet (intersection)
of what every parent granted, never the union.  Ancestry is a stated
graph, so a cycle is detected, not asserted: a node whose ancestry
loops has no root to stand on and is NOT EVALUABLE, not a fifth outcome
and not a refusal of a grant nobody could trace.  A revoked parent, or
a child scope outside the meet, is REFUSE.  A parent whose standing or
scope is unknown, an empty parent set, or malformed input is NOT
EVALUABLE.  Standing evidence for any parent older than the class
window is STALE -- the case version 0.0's three verdicts had nowhere
to put.  Priority REFUSE > NOT EVALUABLE > STALE > ALLOW.  Decision
table over stated records; it does not verify signatures, resolve
identities, or rerun the original fixture files named in version 0.0.
"""
import sys

def _cyclic(edges, node):
    seen, stack = {node}, [node]
    while stack:
        for p in edges.get(stack.pop(), []):
            if p not in seen:
                seen.add(p); stack.append(p)
    return any(_reaches(edges, n, n) for n in seen)

def _reaches(edges, start, target):
    seen, stack = set(), list(edges.get(start, []))
    while stack:
        n = stack.pop()
        if n == target:
            return True
        if n not in seen:
            seen.add(n); stack += edges.get(n, [])
    return False

def judge(c, combine="meet"):
    parents, child = c.get("parents"), c.get("child_scope")
    edges, node, win = c.get("ancestry"), c.get("node"), c.get("window_s")
    if (not isinstance(parents, list) or not isinstance(child, (list, set))
            or not isinstance(edges, dict) or not isinstance(node, str)
            or isinstance(win, bool) or not isinstance(win, (int, float)) or win < 0
            or any(not isinstance(p, dict) for p in parents)
            or any(not isinstance(v, list) for v in edges.values())):
        return "NOT EVALUABLE"
    child = set(child)
    scopes = []
    for p in parents:
        if p.get("standing") not in ("active", "revoked", "unknown"):
            return "NOT EVALUABLE"
        s = p.get("scope")
        if s is not None and not isinstance(s, (list, set)):
            return "NOT EVALUABLE"
        scopes.append(None if s is None else set(s))
        a = p.get("evidence_age_s")
        if a is not None and (isinstance(a, bool) or not isinstance(a, (int, float)) or a < 0):
            return "NOT EVALUABLE"
    known = [s for s in scopes if s is not None]
    if any(p["standing"] == "revoked" for p in parents):
        return "REFUSE"
    if known:
        bound = set.intersection(*known) if combine == "meet" else set.union(*known)
        if not child <= bound:
            return "REFUSE"
    if (not parents or len(known) != len(parents) or _cyclic(edges, node)
            or any(p["standing"] == "unknown" for p in parents)
            or any(p.get("evidence_age_s") is None for p in parents)):
        return "NOT EVALUABLE"
    if any(p["evidence_age_s"] > win for p in parents):
        return "STALE"
    return "ALLOW"

def P(scope, standing="active", age=60):
    return {"scope": scope, "standing": standing, "evidence_age_s": age}

B = {"node": "child", "window_s": 3600, "child_scope": ["read", "curtail"],
     "parents": [P(["read", "curtail", "feeder-a"]), P(["read", "curtail", "bill"])],
     "ancestry": {"child": ["grid", "owner"], "grid": ["root"], "owner": ["root"]}}
CASES = [
    (B, "ALLOW", "diamond: two parents, one root, child inside the meet"),
    ({**B, "child_scope": ["read", "feeder-a"]}, "REFUSE",
     "feeder granted by one parent only: inside the union, outside the meet"),
    ({**B, "child_scope": ["read", "curtail", "bill"]}, "REFUSE",
     "child keeps every parent's extra: the union error in full"),
    ({**B, "parents": [B["parents"][0], P(["read", "curtail"], "revoked")]}, "REFUSE",
     "one of two parents revoked: the survivor does not carry the grant"),
    ({**B, "parents": [P(["read", "curtail"])] * 4 + [P(["read", "curtail"], "revoked")]},
     "REFUSE", "five parents, one revoked"),
    ({**B, "ancestry": {"child": ["a"], "a": ["b"], "b": ["child"]}}, "NOT EVALUABLE",
     "cycle through a splice: ancestry loops, no root to stand on"),
    ({**B, "ancestry": {"child": ["child"]}}, "NOT EVALUABLE", "self-parent"),
    ({**B, "ancestry": {"child": ["a", "b"], "a": ["root"], "b": ["c"], "c": ["b"]}},
     "NOT EVALUABLE", "one clean branch, one looping branch: still no full rooting"),
    ({**B, "parents": [B["parents"][0], P(["read", "curtail"], "unknown")]},
     "NOT EVALUABLE", "one parent's standing unknown (hospital and manufacturer, one silent)"),
    ({**B, "parents": [B["parents"][0], P(None)]}, "NOT EVALUABLE",
     "a parent whose granted scope was never recorded"),
    ({**B, "parents": []}, "NOT EVALUABLE", "no parents on record is not a root grant"),
    ({**B, "parents": [B["parents"][0], P(["read", "curtail", "bill"], age=90000)]},
     "STALE", "every parent active, one parent's standing evidence far past the window"),
    ({**B, "parents": [B["parents"][0], P(["read", "curtail", "bill"], age=3600)]},
     "ALLOW", "evidence exactly at the window: inclusive"),
    ({**B, "parents": [P(["read", "curtail"], "revoked"),
                       P(["read", "curtail"], "unknown", age=90000)]},
     "REFUSE", "composite: revoked, unknown and aged at once, refusal is final"),
    ({**B, "parents": [B["parents"][0], P(["read", "curtail", "bill"], age=None)]},
     "NOT EVALUABLE", "standing with no time on it cannot be called fresh or stale"),
    ({**B, "window_s": True}, "NOT EVALUABLE", "boolean window is malformed, not one second"),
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
        f = run(lambda c: judge(c, combine="union"), "union-instead-of-meet control")
        print(f"negative controls caught: always-ALLOW wrong on {a}, union wrong on {f}")
        sys.exit(0 if a and f else 1)
    sys.exit(1 if run(judge, "check_028 self-test") else 0)
