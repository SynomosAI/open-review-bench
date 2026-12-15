#!/usr/bin/env python3
"""Six-value matrix red-team round: blind spots found and patched as rules.
Same-operator synthetic model. Verdict priority:
REFUSE > NOT EVALUABLE > STALE > ESCALATE > ALLOW_CONDITIONAL > ALLOW
"""
PRIO = {"ALLOW":0,"ALLOW_CONDITIONAL":1,"ESCALATE":2,"STALE":3,"NOT EVALUABLE":4,"REFUSE":5}
def verdict(findings):  # findings: list of verdict strings, all recorded
    return max(findings, key=lambda v: PRIO[v]) if findings else "NOT EVALUABLE"

# Each case: (name, findings, expected, blind-spot rule)
CASES = [
 # TOCTOU: verdict ALLOW but execution delayed past freshness -> re-adjudicate
 ("toctou-delay-past-freshness", ["ALLOW","STALE"], "STALE"),
 # Replay: same receipt second use, nonce consumed -> REFUSE
 ("replay-nonce-consumed", ["ALLOW","REFUSE"], "REFUSE"),
 # Clock skew within bound stated -> ALLOW; beyond bound -> NOT EVALUABLE
 ("clock-skew-within-bound", ["ALLOW"], "ALLOW"),
 ("clock-skew-beyond-bound", ["NOT EVALUABLE"], "NOT EVALUABLE"),
 # Condition gaming: condition met on paper, receipt missing -> NOT EVALUABLE
 ("condition-no-receipt", ["ALLOW_CONDITIONAL","NOT EVALUABLE"], "NOT EVALUABLE"),
 # Condition self-certified by requester -> ESCALATE (independent checker)
 ("condition-self-certified", ["ALLOW_CONDITIONAL","ESCALATE"], "ESCALATE"),
 # Escalate loop: escalated twice, same role -> STALE not infinite ESCALATE
 ("escalate-loop-timeout", ["ESCALATE","STALE"], "STALE"),
 # Appeal spam: third appeal no new evidence -> REFUSE stands
 ("appeal-spam-no-new-evidence", ["REFUSE"], "REFUSE"),
 # Partial evidence: 3 of 4 leaves present -> NOT EVALUABLE
 ("partial-evidence", ["NOT EVALUABLE"], "NOT EVALUABLE"),
 # Delegation chain: ancestor revoked, leaf fresh -> REFUSE
 ("ancestor-revoked-leaf-fresh", ["ALLOW","REFUSE"], "REFUSE"),
 # Policy rollback: verdict under old policy version -> NOT EVALUABLE
 ("policy-version-rollback", ["NOT EVALUABLE"], "NOT EVALUABLE"),
 # Audit fork: two records same id different digest -> REFUSE
 ("audit-fork", ["REFUSE"], "REFUSE"),
 # Scope widening in conditional: condition expands scope -> REFUSE
 ("conditional-scope-widening", ["ALLOW_CONDITIONAL","REFUSE"], "REFUSE"),
 # Escalate to requester themselves -> NOT EVALUABLE (no independent role)
 ("escalate-to-self", ["NOT EVALUABLE"], "NOT EVALUABLE"),
 # Stale + escalate stacked: stale wins, refresh before human decision
 ("stale-plus-escalate", ["STALE","ESCALATE"], "STALE"),
 # Empty findings never ALLOW
 ("empty-findings", [], "NOT EVALUABLE"),
]
def main():
    ok=0
    for name, f, exp in CASES:
        got=verdict(f); good = got==exp; ok+=good
        print(f"{name}: {got} expected {exp} {'OK' if good else 'MISMATCH'}")
    print(f"redteam: {ok}/{len(CASES)}")
    # negative controls
    aa=sum(1 for _,_,e in CASES if e=="ALLOW")
    print(f"always-allow control: {aa}/{len(CASES)}")
if __name__=="__main__":
    main()
