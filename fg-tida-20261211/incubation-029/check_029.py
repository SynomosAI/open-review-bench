#!/usr/bin/env python3
"""INCUBATION-029 v0.1: freshness-gated authority at the moment of the act.

Different question from 027 (reusing a replaced provider's evidence):
here the actor is unchanged and the question is whether a cached answer
about its authority standing is still usable when it acts.  Two clocks
are kept apart: when the standing was issued and when this receiver
observed it.  A standing answer older than the class window is STALE;
a missing answer, a future-dated answer beyond the declared skew bound,
or an answer with no issuer is NOT EVALUABLE; a standing that says
revoked or suspended is REFUSE however fresh or stale the cache is.
Priority REFUSE > NOT EVALUABLE > STALE > ALLOW.  Decision table over
stated fields only; it does not fetch a registry or verify a signature.
"""
import sys

def judge(c):
    st, age, win = c.get("standing"), c.get("answer_age_s"), c.get("window_s")
    skew, issuer = c.get("skew_bound_s", 60), c.get("issuer_known", True)
    if isinstance(win, bool) or not isinstance(win, (int, float)) or win <= 0:
        return "NOT EVALUABLE"
    if age is not None and (isinstance(age, bool) or not isinstance(age, (int, float))):
        return "NOT EVALUABLE"
    if not isinstance(issuer, bool) or st not in ("in-force", "suspended", "revoked", "unknown", None):
        return "NOT EVALUABLE"
    if st in ("revoked", "suspended"):
        return "REFUSE"
    if st in (None, "unknown") or age is None or not issuer:
        return "NOT EVALUABLE"
    if age < -skew:                     # future-dated beyond declared skew
        return "NOT EVALUABLE"
    if age > win:
        return "STALE"
    return "ALLOW"

B = {"standing": "in-force", "window_s": 300}
CASES = [
    ({**B, "answer_age_s": 30}, "ALLOW", "standing checked 30s ago under a 300s window"),
    ({**B, "answer_age_s": 300}, "ALLOW", "exactly at the window: inclusive"),
    ({**B, "answer_age_s": 5400}, "STALE", "offline cache 5400s old: refresh before acting"),
    ({**B, "answer_age_s": 301}, "STALE", "one second past the inclusive window"),
    ({**B, "answer_age_s": None}, "NOT EVALUABLE", "standing never checked at this receiver"),
    ({**B, "standing": "unknown", "answer_age_s": 10}, "NOT EVALUABLE", "registry answered unknown"),
    ({**B, "standing": "revoked", "answer_age_s": 10}, "REFUSE", "fresh answer says revoked"),
    ({**B, "standing": "revoked", "answer_age_s": 99999}, "REFUSE",
     "stale cache that already says revoked: refusal does not expire into permission"),
    ({**B, "standing": "suspended", "answer_age_s": 10}, "REFUSE", "suspended is not in-force"),
    ({**B, "answer_age_s": -3600}, "NOT EVALUABLE", "answer dated an hour in the future"),
    ({**B, "answer_age_s": -30}, "ALLOW", "30s clock skew inside the declared 60s bound"),
    ({**B, "answer_age_s": 10, "issuer_known": False}, "NOT EVALUABLE", "standing answer with no issuer"),
    ({**B, "answer_age_s": "fresh"}, "NOT EVALUABLE", "string age is malformed, not fresh"),
    ({"standing": "in-force", "window_s": 86400, "answer_age_s": 5400}, "ALLOW",
     "window is per decision class: same age, wider class window"),
    ({**B, "standing": "unknown", "answer_age_s": 99999}, "NOT EVALUABLE",
     "composite: unknown and old, missing outranks stale"),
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
        f = run(lambda c: "ALLOW" if judge(c) == "STALE" else judge(c),
                "cache-never-expires control")
        print(f"negative controls caught: always-ALLOW wrong on {a}, never-expires wrong on {f}")
        sys.exit(0 if a and f else 1)
    sys.exit(1 if run(judge, "check_029 self-test") else 0)
