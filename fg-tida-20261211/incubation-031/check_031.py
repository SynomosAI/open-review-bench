#!/usr/bin/env python3
"""INCUBATION-031 v0.1: one chain, several hops, authority only narrows.

Each hop may hand on at most what it holds: scope no wider than the hop
before, expiry no later, delegation only where the previous hop allowed
it, and a stated depth limit.  The case implementations quietly differ
on is narrowing and then widening back -- still inside the root grant,
already outside the parent -- which is REFUSE, because the parent is the
bound, not the root.  A widened scope or extended expiry, a hop after
delegation was switched off, a chain past its depth limit, a revoked
hop, a hop expired at the act, or a request outside the final scope is
REFUSE.  A missing hop record, an unknown scope or standing, an empty
chain, or malformed input is NOT EVALUABLE.  Standing evidence for any
hop older than the class window is STALE.  Priority REFUSE > NOT
EVALUABLE > STALE > ALLOW.  Decision table over stated hop records; it
does not verify signatures, discover hops nobody recorded, or cover a
node with several parents -- that shape is a companion contribution.
"""
import sys

def judge(c, last_hop_only=False):
    hops, req = c.get("hops"), c.get("requested_scope")
    act, win, depth = c.get("act_at"), c.get("window_s"), c.get("max_depth")
    if (not isinstance(hops, list) or not isinstance(req, (list, set))
            or any(h is not None and not isinstance(h, dict) for h in hops)):
        return "NOT EVALUABLE"
    for v in (act, win, depth):
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            return "NOT EVALUABLE"
    if win < 0 or depth < 1:
        return "NOT EVALUABLE"
    for h in hops:
        if h is None:
            continue
        if h.get("standing") not in ("active", "revoked", "unknown"):
            return "NOT EVALUABLE"
        if h.get("scope") is not None and not isinstance(h["scope"], (list, set)):
            return "NOT EVALUABLE"
        for v in (h.get("expires_at"), h.get("evidence_age_s")):
            if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float))):
                return "NOT EVALUABLE"
        if h.get("may_delegate") is not None and not isinstance(h["may_delegate"], bool):
            return "NOT EVALUABLE"
    known = [h for h in hops if h is not None]
    if last_hop_only and known:
        hops = known = [known[-1]]
    if len(hops) > depth and not last_hop_only:
        return "REFUSE"
    if any(h["standing"] == "revoked" for h in known):
        return "REFUSE"
    if any(h.get("expires_at") is not None and act >= h["expires_at"] for h in known):
        return "REFUSE"
    for prev, h in zip(hops, hops[1:]):
        if prev is None or h is None:
            continue
        if prev.get("may_delegate") is False:
            return "REFUSE"
        if prev.get("scope") is not None and h.get("scope") is not None \
                and not set(h["scope"]) <= set(prev["scope"]):
            return "REFUSE"
        if prev.get("expires_at") is not None and h.get("expires_at") is not None \
                and h["expires_at"] > prev["expires_at"]:
            return "REFUSE"
    if known and known[-1].get("scope") is not None \
            and not set(req) <= set(known[-1]["scope"]):
        return "REFUSE"
    if (not hops or len(known) != len(hops)
            or any(h["standing"] == "unknown" or h.get("scope") is None
                   or h.get("expires_at") is None or h.get("evidence_age_s") is None
                   or h.get("may_delegate") is None for h in known)):
        return "NOT EVALUABLE"
    if any(h["evidence_age_s"] > win for h in known):
        return "STALE"
    return "ALLOW"

def H(scope, exp=20000, delegate=True, standing="active", age=60):
    return {"scope": scope, "expires_at": exp, "may_delegate": delegate,
            "standing": standing, "evidence_age_s": age}

ROOT = H(["read", "pay", "refund", "admin"])
MID = H(["read", "pay"], exp=15000)
LEAF = H(["read", "pay"], exp=12000, delegate=False)
B = {"hops": [ROOT, MID, LEAF], "requested_scope": ["pay"],
     "act_at": 10000, "window_s": 3600, "max_depth": 4}
CASES = [
    (B, "ALLOW", "three hops, each narrower and shorter, request inside the leaf"),
    ({**B, "hops": [ROOT, H(["read"], exp=15000), H(["read", "pay"], exp=12000)]}, "REFUSE",
     "narrowed then widened back: inside the root, outside the parent"),
    ({**B, "hops": [ROOT, H(["read", "pay", "wire"], exp=15000)]}, "REFUSE",
     "a scope no hop above ever held"),
    ({**B, "hops": [ROOT, MID, H(["read"], exp=19000)]}, "REFUSE",
     "scope narrows, expiry quietly extends past the parent"),
    ({**B, "hops": [ROOT, H(["read", "pay"], exp=15000, delegate=False), LEAF]}, "REFUSE",
     "a hop after delegation was switched off"),
    ({**B, "hops": [ROOT, MID, H(["read", "pay"], exp=14000),
                    H(["read", "pay"], exp=13000), LEAF]}, "REFUSE",
     "five tidy hops against a stated depth limit of four"),
    ({**B, "hops": [ROOT, H(["read", "pay"], exp=15000, standing="revoked"), LEAF]}, "REFUSE",
     "middle hop revoked: the leaf's own papers are in order and worthless"),
    ({**B, "act_at": 12000}, "REFUSE", "acting exactly at the leaf expiry: expired"),
    ({**B, "requested_scope": ["refund"]}, "REFUSE",
     "request inside the root grant, outside what the leaf holds"),
    ({**B, "hops": [ROOT, None, LEAF]}, "NOT EVALUABLE",
     "a hop nobody recorded: the chain has a hole, not a shortcut"),
    ({**B, "hops": [ROOT, H(None, exp=15000), LEAF]}, "NOT EVALUABLE",
     "a hop whose scope was never recorded"),
    ({**B, "hops": [ROOT, H(["read", "pay"], exp=15000, standing="unknown"), LEAF]},
     "NOT EVALUABLE", "middle hop's standing unknown"),
    ({**B, "hops": []}, "NOT EVALUABLE", "no chain on record is not a direct grant"),
    ({**B, "hops": [ROOT, H(["read", "pay"], exp=15000, age=90000), LEAF]}, "STALE",
     "chain in order, one hop's standing evidence far past the window"),
    ({**B, "hops": [ROOT, H(["read"], exp=15000, standing="unknown", age=90000),
                    H(["read", "pay"], exp=12000)]}, "REFUSE",
     "composite: widened back, unknown and aged at once; refusal is final"),
    ({**B, "hops": [ROOT, H(["read", "pay", "refund", "admin"], exp=20000)],
      "requested_scope": ["pay"]}, "ALLOW",
     "equal scope and equal expiry: no wider means equal is permitted, stated"),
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
        f = run(lambda c: judge(c, last_hop_only=True), "last-hop-only control")
        print(f"negative controls caught: always-ALLOW wrong on {a}, last-hop-only wrong on {f}")
        sys.exit(0 if a and f else 1)
    sys.exit(1 if run(judge, "check_031 self-test") else 0)
