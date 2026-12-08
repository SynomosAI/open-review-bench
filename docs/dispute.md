# A dispute keeps the bytes and the rule that judged them

A report that says **PASS** and cannot say *which requirement, at which digest, judged this row* is a
report nobody can argue with. Not because it is right, but because the other side has nothing to aim
at: the rule has moved underneath the sentence, and the machine that produced it may be gone.

Row 4.10 of [GLOBAL.md](../GLOBAL.md) read **part** for nine rounds, with the reason written next to
it: *the evidence is kept; the applicable rule per row is not yet a field*. This page is the register
that closes that hole, and says exactly how much of it is closed.

## What a dispute is

It is not a verdict and not an appeal. It is a record, and it keeps two things together while people
argue:

- **the original evidence** — the report, its detached signature, and every file the disputant points
  at, each with the sha256 of the bytes as they stood. The checker recomputes every hash against the
  file on disk; an evidence list that cannot be recomputed is not evidence.
- **the rules that applied** — for every rule named, the id must be in
  [`requirements/requirements.json`](../requirements/requirements.json) and the digest must be the
  digest in force. If a rule has moved since, the row must carry `superseded` with the day it moved
  and both digests. A dispute that silently follows the newest rule argues about a document nobody
  was judged by.

And it may end in only one of three words: `open`, `answered`, `cannot be answered`. The answer text
may not say the evidence was **deleted**, **discarded**, **withdrawn**, **removed** or **erased** —
those words are refused, and the refusal quotes the word back. The one thing a dispute must never do
is end by making the record smaller.

## What it refuses

Twelve ways to be wrong, each refused with the sentence naming what broke:

| what the row does | what the checker says |
|---|---|
| no evidence at all | carries no evidence, so the argument has nothing to stand on |
| an evidence hash that is not the file | the bytes moved |
| a path that is not in the tree | not in the tree, so its hash names bytes nobody holds |
| a rule id the register does not have | not in the requirement register |
| a digest that is not in force, no day | a rule that moved needs the day it moved |
| a digest that is not in force, wrong day | the register says … |
| a claim under forty characters | too short to be a disagreement anybody can answer |
| no day | where the day it was raised belongs |
| an answer saying "deleted" | a dispute ends by being answered, not by making the record smaller |
| a report digest that is not the report | not the report's bytes |
| no signature beside the report | not the kept copy |
| the same claim about the same row twice | repeats line N: it counts twice |

## What it does not say

It does not say who is right. It records the disagreement, the bytes it is about and the rules that
judged them, so somebody else can decide — and so that deciding is not the same act as deleting.

It does not say the evidence is complete: only that every file named still hashes to what the record
says. It does not say a rule that moved moved for a good reason: the day is recorded, the argument is
not. And the register is **empty** — nobody outside this repository has disagreed in writing yet.

## Running it

```bash
python dispute/dispute.py --check      # every dispute, against the tree
python dispute/dispute.py --render     # writes dispute/DISPUTES.md from the data
python dispute/dispute.py --selftest   # fourteen cases, each one rule broken on purpose
```

The register is [`dispute/disputes.jsonl`](../dispute/disputes.jsonl) — one line per dispute. The rendered page
is [DISPUTES.md](../dispute/DISPUTES.md), and nothing on it is counted by hand.

This page is available in Chinese: [dispute.zh-CN.md](dispute.zh-CN.md).