# What counts as evidence here, in five levels

**English** · 中文

A bench that grades other people's claims has to grade its own first. This page defines the only
five levels we use, and the repository holds the same definition in machine form:
`claims/claims.json` lists every positive claim we make about ourselves, and
`claims/evidence_levels.py` refuses any claim whose declared level is not supported by what
actually exists.

| level | what it means | what makes it true |
|---|---|---|
| E0 | an assertion with nothing behind it | nothing. It is the level of a sentence in a strategy document |
| E1 | checkable material exists | a file, a template or a page a reader can open |
| E2 | a result anyone can reproduce here | a stored artefact **and** a command that recomputes it. Both are required: a path without a command is a screenshot, a command without an artefact is a promise |
| E3 | independent review | an entry in `claims/outside_receipts.jsonl` whose `reviewer` does not maintain this repository. Self-review, a second run by us, or an AI reading the code is **not** a receipt |
| E4 | several independent reviews, or evidence from a deployment we did not run | two or more distinct outside reviewers, or a record of someone else running this on their own system |

## The one rule that matters

**A level cannot be raised by writing a higher letter.** `--check` fails if a claim at E2 has no
command, if a claim at E3 has no receipt, or if a claim listed in `refused` has quietly become
supportable — the last case means the page is now out of date and the claim should be promoted
rather than left apologising.

## What we actually claim today

Six claims, all at E0–E2. Two claims sit in the `refused` block, which is where an honest bench
keeps the sentences it would like to say and cannot:

- **E3, refused:** "someone outside this repository has read a chain and disagreed with the
  answer." `claims/outside_receipts.jsonl` is empty, so the level is refused by construction. The
  moment a real reviewer files one, `--check` will tell us to promote it.
- **E2, refused:** "a second implementation of this checker produces the same findings." No second
  implementation exists. One implementation cannot be its own comparison.

`--json` publishes the same numbers, including `independent_receipts: 0`. That zero is the most
important number on this page.

## What this does not do

- It does not check that a claim is *interesting* or *useful* — only that its level is no higher
  than its evidence.
- It does not verify a receipt is genuine. A receipt is a name and a date in a file we host; a
  forged one would pass. That is why a receipt is not an accreditation, and why this page does not
  use that word.
- It does not stop anyone writing an E4 sentence in a slide. It only stops this repository from
  shipping one.
