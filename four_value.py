"""Four-value receiver adjudication: ALLOW / REFUSE / NOT EVALUABLE / STALE.

Three-value schemes fold STALE into NOT EVALUABLE. The receiver's next
action differs: NOT EVALUABLE means supply missing evidence; STALE means
refresh evidence that was once valid. Priority: REFUSE > NOT EVALUABLE
> STALE > ALLOW. See FOUR_VALUE.md for the full matrix.
"""

def judge(identity, scope, revoked, fresh):
    # Strict booleans only: a truthy string like "false" or "fresh" is
    # malformed evidence, never a pass. Non-bool input is NOT EVALUABLE.
    if not all(isinstance(x, bool) for x in (identity, scope, revoked, fresh)):
        return "NOT EVALUABLE"
    if revoked:
        return "REFUSE"
    if not identity or not scope:
        return "NOT EVALUABLE"
    if not fresh:
        return "STALE"
    return "ALLOW"

CASES = [
    # (identity, scope, revoked, fresh, expected, example)
    (True, True, False, True, "ALLOW", "normal multi-hop chain, status checked 30s ago"),
    (True, True, True, True, "REFUSE", "parent grant revoked before actuation"),
    (True, True, True, False, "REFUSE", "revoked and stale: refusal is final"),
    (False, True, False, True, "NOT EVALUABLE", "missing agent identity"),
    (True, False, False, True, "NOT EVALUABLE", "missing scope"),
    (False, True, False, False, "NOT EVALUABLE", "missing identity and stale"),
    (True, True, False, False, "STALE", "status answer 5400s old under a 300s window"),
    ("yes", True, False, True, "NOT EVALUABLE", "string identity is malformed, not a pass"),
    (True, True, "false", True, "NOT EVALUABLE", "string revoked flag is malformed"),
    (True, True, False, "fresh", "NOT EVALUABLE", "string freshness is malformed, not a pass"),
    (None, True, False, True, "NOT EVALUABLE", "missing identity"),
    (1, 1, 0, 1, "NOT EVALUABLE", "integers are not booleans here"),
]

def selftest():
    bad = [c for c in CASES if judge(*c[:4]) != c[4]]
    for c in CASES:
        print("%s -> %s (%s)" % (c[5], judge(*c[:4]), c[4]))
    print("four_value self-test %d/%d" % (len(CASES) - len(bad), len(CASES)))
    return 1 if bad else 0

if __name__ == "__main__":
    import sys
    sys.exit(selftest() if "--selftest" in sys.argv else 0)
