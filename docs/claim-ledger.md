# The claim ledger

This repository makes claims about itself. It has done so since the first round, in one file —
`claims/claims.json` — and until now nothing read that file. It was written by hand, cited by the
readme, and left alone.

It drifted, and it drifted in the ordinary way. Its opening note said that two outside receipts
existed; `claims/outside_receipts.jsonl` was an empty file. One claim's own note said the same two
receipts were recorded there. Both sentences were false for two days. The file itself was right the
whole time — the prose around it was wrong, and no checker looked at either.

`claims/claims.py` now reads both files together.

## What the ledger holds

Two files, doing different jobs:

- `claims/claims.json` — the claims, each with the weakest honest level and the artefact that
  decides it; plus a `refused` block for claims deliberately not being made.
- `claims/outside_receipts.jsonl` — one line per receipt from outside this repository, naming who,
  where, when, what artefact and the hash of what was run.

`claims/CLAIMS.md` is rendered from those two by `--render`. **No count on that page is typed by
hand.** That is the point: a number in prose rots, a number computed from the file cannot.

## The four things it refuses

**A claim above E2 with no receipt named.** The ladder is in
[docs/evidence-levels.md](evidence-levels.md). E3 is the first level that means somebody outside
this repository looked. A level is not a feeling; if the claim is at E3, a receipt has to be named,
and that receipt has to be in the file.

**A receipt no claim points at.** A receipt kept on file that supports nothing is a receipt kept for
the look of it. Either name the claim it backs, or write down why it is unused.

**A receipt that is not from a person.** The same rule the report stages apply, for the same reason:
an instrument may not certify itself. A `who` containing agent, model, workflow, bot, automation,
assistant, script, pipeline or runner is refused, and so is a receipt with no place, date, artefact
or hash.

**A count written into the prose that disagrees with the file.** This is the exact shape of the drift
that started all this. The checker reads any number or number-word followed by "receipt(s)" — in
English or in Chinese ("两份外部回执") — and compares it to the real line count.

It also refuses a claim whose artefact or script is not in the tree, an id filed twice, and an id
filed both as claimed and as refused. A refused entry that names the receipt which would settle it,
at a moment when that receipt is on file, is refused too: keeping it there is the quiet way to
under-claim without ever saying so.

## What it found on the first run

```
the note says 'Two such receipts', and outside_receipts.jsonl holds 0 line(s)
```

One line. It was the sentence that had been false since 2026-12-06. The note and the claim's own
note were rewritten, the page is rendered from data, and the count that went wrong can no longer be
typed without the file agreeing.

## What this does not prove

- **It cannot catch a lie phrased any other way.** The count rule is deliberately narrow: it catches
  the one shape that actually happened. A sentence that implies receipts without counting them walks
  past it.
- **It does not verify the receipts.** A receipt line is a person's name and a hash. The hash proves
  the artefact has not changed since it was filed; it says nothing about whether the person really
  ran anything, or whether they are independent of this repository. That is why every claim here is
  at E2 or below, and why `claims/outside_receipts.jsonl` is still empty.
- **Zero outside receipts is the honest number.** Two issue threads (#24, #25) were once counted as
  receipts. They were not: #24 asked this bench to judge the requester's own standard, and #25 was a
  run report about a different repository. The file was corrected and the prose was not, which is the
  whole story of this page.

Station 55 in the acceptance battery runs the ledger's sixteen cases and then hands the checker four
broken ledgers on disk — an over-claim, a drifted count, an agent-signed receipt, and a receipt no
claim points at — and requires each refusal to say which rule it broke.