#!/usr/bin/env python3
"""INCUBATION-033 v0.1: mapping input for WG2 D4, intent-based security
policy beside legacy policy at one enforcement point.

D4 asks how policy stated as wanted and unwanted outcomes coexists
with legacy rules.  This file is the mapping we propose, in runnable
form: every intent statement must map to an enforcement outcome, and
the collision rows are stated, not left to an implementer's guess.
Rules: an outcome on the unwanted list is REFUSE even if a legacy rule
permits it; an intent with no mapping row, or an outcome nobody
classified, is NOT EVALUABLE (silence is not permission); a policy
bundle older than its class window is STALE; wanted, mapped, and not
denied by legacy policy is ALLOW; legacy denial of a wanted outcome is
REFUSE with the collision named, because the enforcement point must
not quietly pick a winner.  Priority REFUSE > NOT EVALUABLE > STALE >
ALLOW.  Decision table over stated rows; it does not parse a policy
language or infer intent from natural language.
"""
import sys

def judge(c):
    intent, legacy = c.get("intent"), c.get("legacy")
    mapped, age, win = c.get("mapping_row"), c.get("bundle_age_s"), c.get("window_s", 3600)
    if intent not in ("wanted", "unwanted", "unclassified", None):
        return "NOT EVALUABLE"
    if legacy not in ("permit", "deny", "silent", None) or not isinstance(mapped, bool):
        return "NOT EVALUABLE"
    if isinstance(age, bool) or not isinstance(age, (int, float)):
        return "NOT EVALUABLE"
    if intent == "unwanted":
        return "REFUSE"
    if intent == "wanted" and mapped and legacy == "deny":
        return "REFUSE"                 # named collision, escalate; do not pick silently
    if intent in (None, "unclassified") or not mapped or legacy is None:
        return "NOT EVALUABLE"
    if age > win:
        return "STALE"
    return "ALLOW"

B = {"intent": "wanted", "legacy": "permit", "mapping_row": True, "bundle_age_s": 60}
CASES = [
    (B, "ALLOW", "wanted outcome, mapping row present, legacy permits"),
    ({**B, "legacy": "silent"}, "ALLOW", "wanted and mapped, legacy silent: intent row governs"),
    ({**B, "intent": "unwanted"}, "REFUSE", "unwanted outcome a legacy rule still permits"),
    ({**B, "legacy": "deny"}, "REFUSE", "collision: wanted by intent, denied by legacy, named"),
    ({**B, "mapping_row": False}, "NOT EVALUABLE", "intent statement with no mapping row"),
    ({**B, "intent": "unclassified"}, "NOT EVALUABLE", "outcome on neither list: silence is not permission"),
    ({**B, "intent": None}, "NOT EVALUABLE", "no intent statement reaches the enforcement point"),
    ({**B, "legacy": None}, "NOT EVALUABLE", "legacy policy state unknown"),
    ({**B, "bundle_age_s": 99999}, "STALE", "policy bundle far past its class window"),
    ({**B, "intent": "unwanted", "mapping_row": False}, "REFUSE",
     "composite: unwanted and unmapped, refusal does not wait for the table"),
    ({**B, "mapping_row": False, "bundle_age_s": 99999}, "NOT EVALUABLE",
     "composite: unmapped and old, missing outranks stale"),
    ({**B, "bundle_age_s": "current"}, "NOT EVALUABLE", "string age is malformed"),
    ({**B, "intent": "probably-fine"}, "NOT EVALUABLE", "a value outside the stated vocabulary"),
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
        # The legacy-only defect: ignore intent, obey the old rule.
        f = run(lambda c: "REFUSE" if c.get("legacy") == "deny" else "ALLOW",
                "legacy-rule-only control")
        print(f"negative controls caught: always-ALLOW wrong on {a}, legacy-only wrong on {f}")
        sys.exit(0 if a and f else 1)
    sys.exit(1 if run(judge, "check_033 self-test") else 0)
