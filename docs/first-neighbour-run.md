# First run of the bench against a neighbour's own words

Seen on 2026-12-06. This page records what happened when `probe.py` was pointed, not at our own cases,
but at four sentences written by other projects. It is the first time this bench judged material it did
not author, and the result is not flattering, which is why it is written down.

## What was run

```
python probe.py --text-file <one sentence>        # outcome only
python probe.py --text-file <one sentence> --out DIR   # with the card table
```

Four sentences, copied verbatim:

| # | Sentence | From |
| - | -------- | ---- |
| 1 | A valid receipt proves that the selected private key signed the exact recorded decision and timestamp for the recorded subject/action. | `@allowly/verifier` npm README |
| 2 | It does not independently prove when signing happened, that the action actually happened, that the user's authorization was informed. | Allowly spec §7.1, as summarised in the npm README |
| 3 | Allowly evaluates your rules before an action executes and signs a decision receipt as evidence. | a third-party summary |
| 4 | The journal covers Concord lifecycle operations, not every agent tool call. | softsensor.ai/concord |

## What came back

| # | Before this page | On this page | Card | Right? |
| - | ---------------- | ------------ | ---- | ------ |
| 1 | known-gap | HUMAN | — | **no match**, but no longer a wrong card |
| 2 | HUMAN | known-gap | `GAP-07` scope_present | yes |
| 3 | HUMAN | HUMAN | — | **no**, too thin |
| 4 | HUMAN | HUMAN | — | **no**, too thin |

So of four real sentences from a neighbour: one right, two unmatched, and the fourth unmatched instead of
wrongly carded. `--concept-rate` on our own case set stays at 7/7 with 0/4 false matches, because our case
set is written in our own words. That is exactly the weakness this run exposes, and the reason the number
on the front page is labelled as self-labelled.

## The wrong card, and the change that fixed it

Sentence 1 is about binding a signature to a decision and a timestamp. It landed on `receipt_size_binding`,
which is about a receipt not binding tree size and leaf index. The cause is mechanical: the matcher also
scores words taken from the card's own prose, and both "receipt" and "signed" sit in that card's text. Two
ordinary words were enough to reach the threshold, so the card was reached for free.

The first attempt was to cap the prose score at 1. That fixed sentence 1, and cost more than it bought:
across the 21 cards' own prose, 16 changed and most of them stopped matching any card at all. A long
paragraph about a card should still reach that card; that is what the prose words are for.

What shipped is a two-step: one distinct prose word scores 1, three distinct words score 2. Measured on the
same 21 paragraphs:

| | Count |
| - | ----- |
| still reaches its own card | 19 of 21 |
| loses a spurious extra card | 15 |
| no longer reaches its own card | 2 — `GAP-07` ("We require scope; this is not a gap") and `GAP-13` ("We have a stage field and can check that it is present") |

Both losses are our own summary lines rather than a stranger's sentence, and neither is a sentence a
reader would send in. The neighbour's sentence now returns `HUMAN`: it names no size, no index and no
field, so there is nothing deterministic to decide, and asking for a person is the answer this bench owes
when it cannot tell.

Two cards lost their own twin sentence under the new rule — `GAP-01` ("the registry root that the registry
authority signs under") and `GAP-16` ("stakeholder evidence from the notified body") — because each named
its field in two plain words without the underscore. Rather than loosen the score again, the two phrases
were added to the alias table, which is the place the repository keeps wording that must reach a card.
`twin_check.py` is back to 21 of 21, and the lookalikes still land nowhere.

A selftest case pins it: `a_neighbours_binding_sentence_does_not_reach_the_size_card`. Field names still
reach their cards (`field_name_reaches_its_card`, all 21), which is the guarantee the 26 published rows
depended on. 19 checks pass.

## The fix that was made

A document that names its own limit is making a scope statement, and scope statements are what `GAP-07`
is for. Only the "signed and verified" form was covered; "does not prove" was not, so sentence 2 fell to
`HUMAN`. One pattern was added:

```
("scope_present", r"\b(does not|doesn't|do not|cannot|can ?not)\b[^.]{0,90}\b(independently )?prove\b", 2)
```

Selftest 18 checks still pass; `--concept-rate` unchanged at 7/7 and 0/4. The sentence now lands on
`GAP-07`, whose card reads "We require scope; this is not a gap" — which is the correct answer for a
neighbour that says out loud what its evidence does not cover: they have the limit named, we have it as
a requirement, and there is nothing to fix on either side.

## What this run does not say

It does not say anything about whether Allowly's receipts work, whether Concord's journal is sound, or
how the projects compare. Four sentences out of a page are not a product. What it says is narrower and
checkable: our matcher, on material it did not write, answered one of four correctly and had to be
taught a second. Anyone reading a comparison table here should know that number first.

Reproduce: the four sentences are quoted above verbatim; the commands are two lines. No download, no key,
no account.