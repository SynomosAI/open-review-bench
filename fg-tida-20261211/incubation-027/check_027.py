#!/usr/bin/env python3
"""INCUBATION-027 v0.1: freshness-gated provider selection (ADXT).

Question: may evidence gathered under a replaced provider be reused for
the new provider?  Four verdicts, priority REFUSE > NOT EVALUABLE >
STALE > ALLOW.  A known age over the budget is STALE (refresh evidence
that was once valid); an unknown age, a timestamp without a UTC offset,
an unknown chain state or an unknown ordering is NOT EVALUABLE (supply
what is missing).  The budget is inclusive: age <= budget may reuse.
Age is observation time minus evidence time, both UTC.  This is a
decision table over stated fields; it does not parse a discovery
protocol message, verify a signature, or prove the fields are true.
"""
import sys

def judge(c):
    budget = c.get("budget_hours")
    age = c.get("age_hours")            # None = unknown
    chain = c.get("chain")              # intact | broken | unknown
    order = c.get("order_known")
    offset = c.get("utc_offset_known", True)
    # strict types first: a bool is not a number, a string is not a bool
    if isinstance(budget, bool) or not isinstance(budget, (int, float)) or budget <= 0:
        return "NOT EVALUABLE"
    if age is not None and (isinstance(age, bool) or not isinstance(age, (int, float))):
        return "NOT EVALUABLE"
    if not isinstance(order, bool) or not isinstance(offset, bool):
        return "NOT EVALUABLE"
    if chain not in ("intact", "broken", "unknown"):
        return "NOT EVALUABLE"
    if chain == "broken":               # REFUSE outranks every unknown
        return "REFUSE"
    if chain == "unknown" or not order or not offset or age is None or age < 0:
        return "NOT EVALUABLE"
    if age > budget:
        return "STALE"
    return "ALLOW"

B = {"budget_hours": 24, "chain": "intact", "order_known": True}
CASES = [
    ({**B, "age_hours": 1}, "ALLOW", "age 1h, budget 24h, chain intact, order known"),
    ({**B, "age_hours": 25}, "STALE", "age 25h known and over budget: refresh, not missing"),
    ({**B, "age_hours": 24}, "ALLOW", "age exactly 24h: budget is inclusive"),
    ({**B, "age_hours": 24.001}, "STALE", "just over the inclusive boundary"),
    ({**B, "age_hours": 1, "chain": "broken"}, "REFUSE", "broken authority chain"),
    ({**B, "age_hours": 1, "order_known": False}, "NOT EVALUABLE", "unknown ordering"),
    ({**B, "age_hours": 1, "chain": "unknown"}, "NOT EVALUABLE", "chain state unknown is not broken"),
    ({**B, "age_hours": None}, "NOT EVALUABLE", "evidence time unknown"),
    ({**B, "age_hours": 1, "utc_offset_known": False}, "NOT EVALUABLE", "timestamp without UTC offset"),
    ({**B, "age_hours": -1}, "NOT EVALUABLE", "negative age: clocks disagree, do not reuse"),
    ({**B, "age_hours": True}, "NOT EVALUABLE", "boolean posing as an age"),
    ({**B, "age_hours": 1, "chain": "broken", "order_known": False}, "REFUSE",
     "composite: broken chain and unknown order, refusal is final"),
    ({**B, "age_hours": 99, "order_known": False}, "NOT EVALUABLE",
     "composite: stale and unknown order, missing outranks stale"),
    ({**B, "age_hours": 99, "chain": "broken"}, "REFUSE", "composite: stale and broken"),
    ({"budget_hours": 0.5, "chain": "intact", "order_known": True, "age_hours": 1}, "STALE",
     "budget read from the case, not hard-coded: 1h over a 0.5h class budget"),
    ({**B, "age_hours": 2, "chain": "unknown"}, "NOT EVALUABLE",
     "medical: supplier changed, sterilization evidence not enrolled, chain unknown"),
]

def run(fn, label):
    bad = 0
    for c, want, name in CASES:
        got = fn(c)
        bad += got != want
        print(f"{name} -> {got} ({want})")
    print(f"{label} {len(CASES)-bad}/{len(CASES)}")
    return bad

if __name__ == "__main__":
    if "--negative" in sys.argv:
        # Controls that must FAIL this suite: allow-everything, and the
        # three-value fold that reports STALE as NOT EVALUABLE.
        a = run(lambda c: "ALLOW", "always-ALLOW control")
        f = run(lambda c: "NOT EVALUABLE" if judge(c) == "STALE" else judge(c),
                "stale-folded-into-missing control")
        print(f"negative controls caught: always-ALLOW wrong on {a}, fold wrong on {f}")
        sys.exit(0 if a and f else 1)
    sys.exit(1 if run(judge, "check_027 self-test") else 0)
