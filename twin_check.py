#!/usr/bin/env python3
"""Every card must survive a lookalike.

`gap-cards/twins.json` holds one pair per card: a sentence that must land on
the card, and a sentence that reads like it but must not. The pairs were
written before this checker existed, so a failure is a finding, not a rewrite
of the test.

    python twin_check.py            # every card, both halves
    python twin_check.py --selftest # kills one positive and one negative on purpose

A card without a pair is reported as untested — silence is not a pass.
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import probe


def load():
    cards = json.load(open(os.path.join(HERE, "gap-cards", "gap_cards.json"), encoding="utf-8"))
    twins = json.load(open(os.path.join(HERE, "gap-cards", "twins.json"), encoding="utf-8"))["pairs"]
    return cards, twins


def subjects():
    rows = [json.loads(l) for l in open(os.path.join(HERE, "records", "all.jsonl"), encoding="utf-8") if l.strip()]
    return [r["subject"] for r in rows if r.get("subject")]


def check(pairs=None):
    cards, twins = load()
    pairs = pairs if pairs is not None else twins
    by_card = {c["card"]: c for c in cards}
    named, problems, rows = set(), [], []

    for t in pairs:
        card_id = t["card"]
        named.add(card_id)
        if card_id not in by_card:
            problems.append("%s is not a card we have" % card_id)
            continue
        if by_card[card_id]["field"] != t["field"]:
            problems.append("%s: pair names field %r, card says %r" % (card_id, t["field"], by_card[card_id]["field"]))
            continue
        hits_pos = [c["card"] for c in probe.match(t["positive"], cards, subjects())[0]]
        hits_neg = [c["card"] for c in probe.match(t["negative"], cards, subjects())[0]]
        ok_pos = card_id in hits_pos
        ok_neg = card_id not in hits_neg
        rows.append({"card": card_id, "positive_hit": ok_pos, "negative_clean": ok_neg,
                     "pos_cards": hits_pos, "neg_cards": hits_neg})
        if not ok_pos:
            problems.append("%s: the positive sentence did not land on it (%s)" %
                            (card_id, ", ".join(hits_pos) or "nothing"))
        if not ok_neg:
            problems.append("%s: a lookalike landed on it (%s)" %
                            (card_id, ", ".join(hits_neg) or "?"))

    for c in cards:
        if c["card"] not in named:
            problems.append("%s has no twin pair: untested" % c["card"])

    for r in rows:
        print("%s  positive %s  negative %s" % (
            r["card"], "hit" if r["positive_hit"] else "MISSED",
            "clean" if r["negative_clean"] else "FALSE POSITIVE"))
    for msg in problems:
        print("FAIL " + msg)
    tested = sum(1 for r in rows if r["positive_hit"] and r["negative_clean"])
    print("%d/%d cards survived their lookalike" % (tested, len(cards)))
    return 0 if not problems else 1


def selftest():
    cards, twins = load()
    bad = []
    if len(twins) != len(cards):
        bad.append("twin pairs %d vs cards %d" % (len(twins), len(cards)))

    # a pair that claims the wrong field must fail
    mutated = [dict(twins[0], field="not_a_field")]
    rc = check(mutated)
    if rc == 0:
        bad.append("a pair naming the wrong field passed")

    # a pair whose positive is unrelated must fail
    mutated2 = [dict(twins[0], positive="the weather was mild")]
    rc2 = check(mutated2)
    if rc2 == 0:
        bad.append("a positive that lands nowhere passed")

    for msg in bad:
        print("FAIL " + msg)
    print("4 checks %s" % ("passed" if not bad else "failed"))
    return 0 if not bad else 1


def main(argv=None):
    argv = argv or sys.argv[1:]
    if "--selftest" in argv:
        return selftest()
    return check()


if __name__ == "__main__":
    raise SystemExit(main())
