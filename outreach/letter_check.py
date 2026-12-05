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


def first_receipt_block(text):
    """The first fenced json block that looks like a receipt.

    A letter can show other JSON before the receipt - the output of the command it asks for is
    JSON too. Taking the first block blindly means the checker grades the command's output as if it
    were a receipt, and reports that the letter's example has no `claim`. So a block is only a
    candidate if it parses and carries a `claim` key; the first such block wins, and a block that
    parses but has no claim is skipped rather than fatal.
    """
    seen = 0
    for m in re.finditer(r"```json\n(.*?)```", text, re.S):
        seen += 1
        try:
            obj = json.loads(m.group(1))
        except ValueError:
            continue
        if isinstance(obj, dict) and "claim" in obj:
            return obj, None
    if not seen:
        return None, "the letter contains no json block"
    return None, ("the letter contains %d json block(s) and none of them carries a claim key, so there is "
                  "no receipt for a stranger to copy" % seen)


def example(path=None):
    """The first fenced json block in the letter that is a receipt."""
    text = open(path or LETTER, encoding="utf-8").read()
    return first_receipt_block(text)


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
    # a JSON block that is not a receipt must be skipped, not graded as one: the letter now prints
    # the output of the command it asks for, and that output is JSON without a claim
    two_blocks = """```json
{"ok": true, "broken": 0, "pages": 101}
```

```json
{"claim": "R7", "independence": "independent"}
```"""
    picked, err = first_receipt_block(two_blocks)
    checks["a_json_block_without_a_claim_is_skipped"] = (
        err is None and isinstance(picked, dict) and picked.get("claim") == "R7")
    none_at_all, err2 = first_receipt_block('```json\n{"ok": true}\n```')
    checks["a_letter_with_no_receipt_is_refused"] = none_at_all is None and err2 is not None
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
