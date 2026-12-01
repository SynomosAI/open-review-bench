# Fourteen finance statements, and what the bench did with them

Written 2026-12-01, updated the same day after two fixes. Same probe, same cards an outsider's issue goes through — only the sentences are new: payments, lending, AML, custody, settlement, insurance, and passport-carrying stablecoin transfers. The point was not to look good in finance. The point was to find, before anyone else does, where the bench cannot answer.

Reproduce:
`python finance_probe.py` (writes `finance_report.md`, `finance_report.json`)
`python finance_probe.py --boundary` (8 paired cases, positive and negative)

## The one thing this is not

The bench does not generate a test plan. It answers one sentence at a time, in one of four shapes. What `finance_probe.py` adds is a fixed, versioned statement list plus an `expected` column — my judgement, written down before the run, so a wrong shape cannot be rationalised afterwards. The cards themselves are not generated: inventing a card to make a statement land somewhere is exactly the failure this bench exists to prevent.

## Result

| | Run 1 (before any fix) | Run 2 (alias pass) | Run 3 (boundary + subject aliases) |
|---|---|---|---|
| shape as expected | 4 / 14 | 9 / 14 | **12 / 14** |
| landed on a gap card | 2 | 5 | 6 |
| sent to a human | 12 | 9 | 7 |
| reached our own records (`SUBJECT`) | 0 | 0 | **1** |

The two remaining disagreements are both "no card exists" cases, not matching failures: a KYC certification claimed against a rule set (F01), and asset segregation vouched for by an operations signature (F08). Both stay open below rather than being papered over with an alias.

## Boundary pairs (8 cases, 0 failures)

Every topic gets a sentence that must land on it and a sentence that only looks like it. A negative landing on the card is a false positive, and fails the run.

| Pair | Must | Positive | Negative |
|---|---|---|---|
| B01 | `GAP-18` | passport travels with the transfer | "passporting costs are quoted per transfer" |
| B02 | `GAP-19` | verification provider enrolled, scope covers >10,000 | "verification of complaints is done by hand" |
| B03 | `GAP-08` | licence scope covers domestic retail deposits | "scope creep delayed delivery" |
| B04 | `SUBJECT 运转:CI` | "someone edited the approval record after the fact" | "we edited the marketing copy after launch" |

B01's negative is why alias matching is word-bounded: `passporting` is a payments term, and a substring match would have sent it to a passport card.

## Five findings, and what happened to them

1. **`SUBJECT` was unreachable from outside.** The branch that says *we hold records for this* fired only on internal subject strings (`运转:CI`, `骨架:核心不变量`, `FG-TIDA-WG0-056 / …`), which no outsider can type. Fixed with `SUBJECT_ALIASES`: ordinary phrases an outsider does write (`approval record`, `run record`, `core invariants`, `pacemaker`) now resolve to the record set we actually hold, and the reply still prints which set it means — so a wrong resolution is visible rather than silent.

2. **Matching was reading field names, not prose.** `passport_subject`, `verifier_declared`, `scope_covers_act`, `jurisdiction_evidence` never appear in a sentence a bank writes. Fixed with `EN_ALIASES` — the words people actually use mapped to the field they belong to, matched whole-word and plural-tolerant (`jurisdictions` counts, `passporting` does not).

3. **A false positive, found and removed.** *"The claim was paid because the policy covered it"* landed on `GAP-04 / claim`, because the token `claim` appeared. Here `claim` is an insurance claim, not an overreach assertion. Fixed two ways: field tokens now need word boundaries, and a short field name (`claim`, `order`, `scope`, `stage`) no longer scores enough on its own.

4. **Three finance-grade questions have no card at all**: a KYC certification claimed against a rule set, asset segregation vouched for by an operations signature, and — before fix 1 — tamper detection, which is the one thing the chain does best. A card is a coverage decision, not a code change, so it stays open instead of being patched by an alias.

5. **The static wall is honest, and it is high.** Seven of fourteen still go to `HUMAN`, and that is the right answer for questions about model quality, feed latency, policy coverage, or board independence. The risk is not that the bench says "a person has to look"; it is that a reader mistakes `HUMAN` for a verdict. The reply says so in its own words.

## What changed in this repository

- `probe.py`: `EN_ALIASES`, `SUBJECT_ALIASES`, word-boundary + plural-tolerant phrase matching, short-field scoring. All 9 self-checks still pass.
- `finance_probe.py`: the harness, the fixed 14-statement list, and 8 boundary cases; `--selftest` runs both.
- `finance_report.md`: the full table, per statement, with the card it landed on.

## Still open, written down rather than hidden

- no card for certification-against-a-rule (F01) or segregation-by-signature (F08);
- `SUBJECT_ALIASES` currently covers four record sets; every new record set needs its own alias or outsiders cannot reach it;
- the expected column is one person's judgement — a second reader disagreeing with it is the useful next test.
