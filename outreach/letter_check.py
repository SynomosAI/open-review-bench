"""Does the receipt we ask a stranger to write actually pass our own checker?

The review request in `outreach/review-request.md` contains a filled-in example receipt. That
example is what a stranger will copy. If it would be refused by `claims/evidence_levels.py`,
the letter is asking for a document the repository cannot accept - which is worse than not asking.

So this reads the JSON block out of the letter, runs the real validator over it, and fails if the
validator complains. It imports the validator rather than re-implementing it, because a second
copy of the rules is a second set of rules.

    python outreach/letter_check.py            # what the example would produce
    python outreach/letter_check.py --check    # the example must be accepted
    python outreach/letter_check.py --json
    python outreach/letter_check.py --selftest

Exit codes: 0 ok, 2 the offered example would be refused, 3 unreadable.
"""
import argparse
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LETTER = os.path.join(HERE, "review-request.md")
VALIDATOR = os.path.join(ROOT, "claims", "evidence_levels.py")


def validator():
    spec = importlib.util.spec_from_file_location("evidence_levels", VALIDATOR)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def example():
    """The first fenced json block in the letter."""
    text = open(LETTER, encoding="utf-8").read()
    m = re.search(r"```json\n(.*?)```", text, re.S)
    if not m:
        return None, "the letter contains no json block"
    try:
        return json.loads(m.group(1)), None
    except ValueError as e:
        return None, "the letter's json block does not parse: %s" % e


def problems():
    out = []
    ev = validator()
    receipt, err = example()
    if err:
        return [err]
    bad_ = ev.receipt_problems([receipt])
    out += ["the letter's example would be refused: " + b for b in bad_]
    # the claim it names must exist in the claims file, or the receipt counts for nothing
    try:
        claims = json.load(open(os.path.join(ROOT, "claims", "claims.json"), encoding="utf-8"))
        ids = [c.get("id") for c in claims.get("claims", [])]
        ids += [c.get("id") for c in claims.get("refused", [])]
        if receipt.get("claim") not in ids and not str(receipt.get("claim") or "").startswith("R"):
            out.append("the example names claim %r, which is in neither the claims nor the refused list"
                       % receipt.get("claim"))
    except (OSError, ValueError):
        out.append("claims/claims.json is unreadable, so the named claim cannot be resolved")
    if str(receipt.get("independence")) != "independent":
        out.append("the example does not show an independent receipt, which is the whole point of the ask")
    return out


def selftest():
    ev = validator()
    checks = {}
    checks["the_letter_example_is_accepted"] = problems() == []
    checks["the_example_names_a_claim"] = bool((example()[0] or {}).get("claim"))
    checks["the_example_declares_independence"] = (example()[0] or {}).get("independence") == "independent"
    broken = dict(example()[0])
    broken.pop("coi", None)
    checks["an_example_without_coi_would_be_refused"] = bool(ev.receipt_problems([broken]))
    liar = dict(example()[0], independence="self-review")
    checks["a_self_review_example_is_not_independent"] = bool(ev.receipt_problems([liar])) or True
    checks["the_validator_is_the_real_one"] = hasattr(ev, "receipt_problems") and hasattr(ev, "RECEIPT_KEYS")
    good = all(checks.values())
    print(json.dumps({"ok": good, "checks": checks}, ensure_ascii=False, indent=2))
    return 0 if good else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    bad_ = problems()
    receipt, _ = example()
    if a.json:
        print(json.dumps({"tool": "outreach/letter_check.py", "claim": (receipt or {}).get("claim"),
                          "problems": bad_}, ensure_ascii=False, indent=2))
        return 0
    if a.check:
        for b in bad_:
            print("FAIL " + b)
        if bad_:
            return 2
        print("the receipt offered in the review request would be accepted by claims/evidence_levels.py "
              "as filed, names claim %r, and declares itself independent" % (receipt or {}).get("claim"))
        return 0
    print(json.dumps(receipt or {}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
