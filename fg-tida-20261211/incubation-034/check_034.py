#!/usr/bin/env python3
"""INCUBATION-034 v0.1: revocation lag, decided on a timeline.

Three instants, all UTC epoch seconds: when the grant was revoked (or
None if no revocation is on record), when this receiver last obtained
standing, and when the queued action would execute.  Rules: an action
executing at or after a recorded revocation is REFUSE, even if it was
queued and authorised before it; a receiver whose standing predates
the execution by more than the declared lag bound cannot show it would
have seen a revocation, so the answer is STALE, not permission; a
missing standing check, or a revocation record whose time is unknown,
is NOT EVALUABLE.  Priority REFUSE > NOT EVALUABLE > STALE > ALLOW.
Decision table over stated instants; it does not observe a real
revocation feed and cannot bound a feed it has not measured.
"""
import sys

def judge(c):
    rev, seen, act = c.get("revoked_at"), c.get("standing_at"), c.get("act_at")
    lag, rev_known = c.get("lag_bound_s"), c.get("revocation_time_known", True)
    for v in (act, lag):
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            return "NOT EVALUABLE"
    for v in (rev, seen):
        if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float))):
            return "NOT EVALUABLE"
    if not isinstance(rev_known, bool) or lag < 0:
        return "NOT EVALUABLE"
    if rev is not None and rev_known and act >= rev:
        return "REFUSE"
    if seen is None or (rev is not None and not rev_known) or seen > act:
        return "NOT EVALUABLE"
    if act - seen > lag:
        return "STALE"
    return "ALLOW"

B = {"lag_bound_s": 300, "act_at": 10000, "standing_at": 9900, "revoked_at": None}
CASES = [
    (B, "ALLOW", "no revocation on record, standing 100s old"),
    ({**B, "revoked_at": 9950}, "REFUSE", "queued before, revoked at 9950, executes at 10000"),
    ({**B, "revoked_at": 10000}, "REFUSE", "revocation exactly at execution: at-or-after refuses"),
    ({**B, "revoked_at": 10100}, "ALLOW", "revocation recorded after this act: next act refuses"),
    ({**B, "standing_at": 9000}, "STALE", "standing 1000s old over a 300s lag bound"),
    ({**B, "standing_at": 9700}, "ALLOW", "standing exactly at the lag bound: inclusive"),
    ({**B, "standing_at": None}, "NOT EVALUABLE", "receiver never obtained standing"),
    ({**B, "revoked_at": 9950, "revocation_time_known": False}, "NOT EVALUABLE",
     "a revocation exists but its time is unknown: cannot place the act"),
    ({**B, "revoked_at": 9950, "standing_at": 1000}, "REFUSE",
     "composite: revoked and cache far past the bound, refusal is final"),
    ({**B, "standing_at": 10001}, "NOT EVALUABLE", "standing dated after the act: clocks disagree"),
    ({**B, "act_at": "now"}, "NOT EVALUABLE", "string instant is malformed"),
    ({**B, "revoked_at": 9950, "standing_at": 9940}, "REFUSE",
     "retry case: standing obtained 10s before the revocation does not carry the retry"),
    ({"lag_bound_s": 0, "act_at": 10000, "standing_at": 9999, "revoked_at": None}, "STALE",
     "zero-lag class: any cache at all is too old, stated rather than hidden"),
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
        # The classic defect: judge by queueing/standing time, not act time.
        def queued(c):
            d = dict(c)
            if isinstance(d.get("standing_at"), (int, float)):
                d["act_at"] = d["standing_at"]
            return judge(d)
        f = run(queued, "judged-at-queueing-time control")
        print(f"negative controls caught: always-ALLOW wrong on {a}, queueing-time wrong on {f}")
        sys.exit(0 if a and f else 1)
    sys.exit(1 if run(judge, "check_034 self-test") else 0)
