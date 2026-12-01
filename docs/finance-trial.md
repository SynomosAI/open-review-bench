# Fourteen finance statements, and what the bench did with them

Written 2026-12-01. Same probe, same cards an outsider's issue goes through — only the sentences are new: payments, lending, AML, custody, settlement, insurance, and passport-carrying stablecoin transfers. The point was not to look good in finance. The point was to find, before anyone else does, where the bench cannot answer.

Reproduce: `python finance_probe.py` (writes `finance_report.md`, `finance_report.json`).

## The one thing this is not

The bench does not generate a test plan. It answers one sentence at a time, in one of four shapes. What `finance_probe.py` adds is a fixed, versioned statement list plus an `expected` column — my judgement, written down before the run, so a wrong shape cannot be rationalised afterwards. The cards themselves are not generated: inventing a card to make a statement land somewhere is exactly the failure this bench exists to prevent.

## Result

| | Run 1 (before fix) | Run 2 (after fix) |
|---|---|---|
| shape as expected | 4 / 14 | **9 / 14** |
| landed on a gap card | 2 | 5 |
| sent to a human | 12 | 9 |
| reached our own records (`SUBJECT`) | 0 | **0** |

The number that matters is the last row. It did not move, and it is not a matching problem.

## Five findings

1. **`SUBJECT` is unreachable from outside.** The branch that says *we hold records for this* fires only when the sentence contains an internal subject string (`骨架:核心不变量`, `运转:CI`, `FG-TIDA-WG0-056 / …`). No outsider can type those, so the most valuable branch is effectively closed to strangers — including on "someone edited the approval record after the fact; can you tell?", which is precisely what the chain does best.

2. **Matching was reading field names, not prose.** `passport_subject`, `verifier_declared`, `scope_covers_act`, `jurisdiction_evidence` never appear in a sentence a bank writes. Eight of fourteen statements fell to `HUMAN` for that alone. Fixed by adding `EN_ALIASES` — the words people actually use (`passport`, `verifier`, `scope covers`, `licence`, `enrolled`, `jurisdiction`, `sanctions list`) mapped to the field they belong to.

3. **A false positive, found and removed.** *"The claim was paid because the policy covered it"* landed on `GAP-04 / claim` — because the token `claim` appeared. Here `claim` means an insurance claim, not an overreach assertion. Fixed two ways: field tokens now need word boundaries, and a short field name (`claim`, `order`, `scope`, `stage`) no longer scores enough on its own.

4. **Three finance-grade questions have no card at all**: a KYC certification claimed against a rule set, asset segregation vouched for by an operations signature, and tamper detection on a ledger (finding 1 covers the last one). Writing a card is a coverage decision, not a code fix — so it stays open rather than being patched silently.

5. **The static wall is honest, and it is high.** Nine of fourteen still go to `HUMAN`, and that is the correct answer for questions about model quality, feed latency, policy coverage, or board independence. The risk is not that the bench says "a person has to look"; it is that a reader mistakes `HUMAN` for a verdict. The reply says so in its own words — this is a statement about our coverage, not a finding about the work.

## What changed in this repository

- `probe.py`: `EN_ALIASES`, word-boundary field matching, short-field scoring. Its 9 self-checks still pass, including the four-shape and table checks.
- `finance_probe.py`: the harness and the fixed 14-statement list, with a 4-check self-test.
- `finance_report.md`: the full table, per statement, with the card it landed on.

## Still open, written down rather than hidden

- subjects are internal codes; nothing lets an outsider name one;
- no card for certification-against-a-rule, segregation-by-signature, or tamper detection;
- the expected column is one person's judgement — a second reader disagreeing with it is the useful next test.
