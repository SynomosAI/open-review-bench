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

| # | Before this page | After the fix below | Card | Right? |
| - | ---------------- | ------------------- | ---- | ------ |
| 1 | known-gap | known-gap | `GAP-21` receipt_size_binding | **no** — see below |
| 2 | HUMAN | known-gap | `GAP-07` scope_present | yes |
| 3 | HUMAN | HUMAN | — | **no**, too thin |
| 4 | HUMAN | HUMAN | — | **no**, too thin |

So of four real sentences from a neighbour: one wrong card, one fixed, two missed. `--concept-rate` on
our own case set stays at 7/7 with 0/4 false matches, because our case set is written in our own words.
That is exactly the weakness this run exposes, and the reason the number on the front page is labelled
as self-labelled.

## The wrong card, and why it is not fixed yet

Sentence 1 is about binding a signature to a decision and a timestamp. It landed on `receipt_size_binding`,
which is about a receipt not binding tree size and leaf index. The cause is mechanical: the matcher also
scores field names, and the word "receipt" appears in that card's field name. Any sentence containing
"receipt" therefore gets a fraction of that card for free.

The honest fix is to require a size or index word before that card can score. It is not done here because
the same field-name scoring runs across the 26 rows already published, and changing it silently would
move cards under rows that were quoted and checked against the old behaviour. That change needs its own
commit, its own before-and-after table, and a re-read of the affected rows — not a patch slipped in while
pinning a digest.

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