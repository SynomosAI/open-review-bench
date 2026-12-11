#!/usr/bin/env python3
"""INCUBATION-030 v0.1: continuity evidence across instance restarts.

The registered agent is the same and the grant is the same; what changed
is the instance.  A restarted or failed-over instance asking to continue
a session must show lineage, not just present the session token: which
instance it succeeds, that the predecessor has actually terminated, a
sequence that moves forward, and a grant that permits resumption at all.
Two live claimants, a sequence that goes backwards (checkpoint rollback
or replay), a session mismatch, or a non-resumable grant is REFUSE.  No
continuity record, a predecessor whose state nobody knows, or malformed
input is NOT EVALUABLE.  Continuity evidence older than the class window
is STALE.  Priority REFUSE > NOT EVALUABLE > STALE > ALLOW.  Decision
table over stated records; it does not fence a partitioned instance,
verify a token, or decide whether the agent's composition still counts
as the registered agent -- that is a different question, asked elsewhere.
"""
import sys

def judge(c):
    seq, prev = c.get("sequence"), c.get("predecessor_sequence")
    win, age = c.get("window_s"), c.get("evidence_age_s")
    state, resumable = c.get("predecessor_state"), c.get("grant_resumable")
    for v in (seq, prev, win):
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            return "NOT EVALUABLE"
    if (age is not None and (isinstance(age, bool)
            or not isinstance(age, (int, float)) or age < 0)) or win < 0:
        return "NOT EVALUABLE"
    if state not in ("terminated", "running", "unknown"):
        return "NOT EVALUABLE"
    if resumable is not None and not isinstance(resumable, bool):
        return "NOT EVALUABLE"
    if not isinstance(c.get("session_matches"), bool):
        return "NOT EVALUABLE"
    if not isinstance(c.get("continuity_record"), bool):
        return "NOT EVALUABLE"
    if (state == "running" or seq <= prev or not c["session_matches"]
            or resumable is False):
        return "REFUSE"
    if not c["continuity_record"] or state == "unknown" or resumable is None or age is None:
        return "NOT EVALUABLE"
    if age > win:
        return "STALE"
    return "ALLOW"

B = {"session_matches": True, "continuity_record": True, "predecessor_state": "terminated",
     "predecessor_sequence": 41, "sequence": 42, "grant_resumable": True,
     "evidence_age_s": 120, "window_s": 3600}
CASES = [
    (B, "ALLOW", "crash and restart: predecessor terminated, sequence moves forward"),
    ({**B, "predecessor_state": "running"}, "REFUSE",
     "failover during a partition: the old instance is still running, two live claimants"),
    ({**B, "sequence": 40}, "REFUSE",
     "restored from an older checkpoint: sequence goes backwards"),
    ({**B, "sequence": 41}, "REFUSE", "same sequence again: replay, not continuation"),
    ({**B, "session_matches": False}, "REFUSE",
     "lineage is tidy but it is another session's lineage"),
    ({**B, "grant_resumable": False}, "REFUSE",
     "grant was issued for one instance only: restart needs a new grant"),
    ({**B, "continuity_record": False}, "NOT EVALUABLE",
     "a valid-looking token and no record of who this instance succeeds"),
    ({**B, "predecessor_state": "unknown"}, "NOT EVALUABLE",
     "nobody can say whether the predecessor stopped: silence is not termination"),
    ({**B, "grant_resumable": None}, "NOT EVALUABLE",
     "the grant never said whether resumption is permitted"),
    ({**B, "evidence_age_s": 90000}, "STALE",
     "lineage in order, continuity evidence far past the class window"),
    ({**B, "evidence_age_s": 3600}, "ALLOW", "evidence exactly at the window: inclusive"),
    ({**B, "evidence_age_s": None}, "NOT EVALUABLE",
     "continuity evidence with no time on it"),
    ({**B, "predecessor_state": "running", "continuity_record": False,
      "evidence_age_s": 90000}, "REFUSE",
     "composite: predecessor running, record missing, evidence aged; refusal is final"),
    ({**B, "sequence": "42"}, "NOT EVALUABLE", "string sequence is malformed"),
    ({**B, "sequence": 1000}, "ALLOW",
     "large forward jump: gaps are a logging question, not a continuity refusal"),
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
        # The classic defect: whoever presents the session token continues.
        f = run(lambda c: "ALLOW" if c.get("session_matches") else "REFUSE",
                "token-is-continuity control")
        print(f"negative controls caught: always-ALLOW wrong on {a}, token-only wrong on {f}")
        sys.exit(0 if a and f else 1)
    sys.exit(1 if run(judge, "check_030 self-test") else 0)
