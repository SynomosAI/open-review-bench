"""Two notice models from FG-TIDA themes PR #61 (Anto, 2026-12-17),
encoded as rows. Model A: publication read at requester's next consultation.
Model B: delivery within a declared time to effect (CD-4 interval).
Verdicts are receiver-side: ALLOW / REFUSE / NOT EVALUABLE.
This is a transcription of the two stated models, not a conformance claim.
"""
# times in minutes; withdrawal effective 14:05 = 5 (base 14:00)
CASES = [
    # name, consults_at_act, act, reuse_bound_end, published, delivered, declared_effect_deadline, expected_A, expected_B
    ("consult-at-act, standing current (no withdrawal in force)", True, 3, 20, None, None, 15, "ALLOW", "ALLOW"),
    ("consult-at-act after withdrawal published", True, 10, 20, 6, None, 15, "REFUSE", "REFUSE"),
    ("held answer, act inside reuse bound, withdrawal published not delivered, deadline not reached", False, 10, 20, 6, None, 15, "ALLOW", "ALLOW"),
    ("held answer, act inside reuse bound, delivery deadline passed undelivered", False, 17, 20, 6, None, 15, "ALLOW", "NOT EVALUABLE"),
    ("held answer, notice delivered before act", False, 12, 20, 6, 11, 15, "ALLOW", "REFUSE"),
    ("held answer, act after reuse bound, no fresh consultation", False, 25, 20, 6, None, 15, "NOT EVALUABLE", "NOT EVALUABLE"),
    ("held answer, late delivery after act restating held finding", False, 17, 20, 6, 19, 15, "ALLOW", "NOT EVALUABLE"),
]
WITHDRAWAL_EFFECTIVE = 5

def model_a(consults, act, bound, published, delivered, deadline):
    if act <= WITHDRAWAL_EFFECTIVE:
        return "ALLOW"
    if consults:
        return "REFUSE" if published is not None and published <= act else "NOT EVALUABLE"
    if act > bound:
        return "NOT EVALUABLE"  # held answer expired; publication model needs a consultation
    return "ALLOW"  # no consultation at this act: publication has not been read

def model_b(consults, act, bound, published, delivered, deadline):
    if act <= WITHDRAWAL_EFFECTIVE:
        return "ALLOW"
    if consults:
        return "REFUSE" if published is not None and published <= act else "NOT EVALUABLE"
    if delivered is not None and delivered <= act:
        return "REFUSE"
    if act > bound:
        return "NOT EVALUABLE"
    if act > deadline:
        return "NOT EVALUABLE"  # declared delivery time passed; gap preserved, not restated
    return "ALLOW"

def main():
    ok = 0; diverge = []
    for name, c, act, bound, pub, dlv, dl, ea, eb in CASES:
        a, b = model_a(c, act, bound, pub, dlv, dl), model_b(c, act, bound, pub, dlv, dl)
        good = (a, b) == (ea, eb); ok += good
        if a != b: diverge.append(name)
        print(f"{'PASS' if good else 'FAIL'}  A={a:13s} B={b:13s}  {name}")
    print(f"total: {ok}/{len(CASES)}")
    print(f"models diverge on {len(diverge)} rows, all in the held-answer interval:")
    for d in diverge: print(" -", d)
    # negative control: always-ALLOW under both models
    wrong = sum(1 for *_, ea, eb in CASES if ea != "ALLOW" or eb != "ALLOW")
    print(f"negative control always-allow wrong on {wrong}/{len(CASES)} rows (counting a row wrong if either model refuses or cannot evaluate)")

if __name__ == "__main__":
    main()
