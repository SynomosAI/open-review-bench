# Who else has run this bench

`GLOBAL.md` said, for a long time, that multi-institution testing was `not yet`, and gave the reason in
seven words: one operator, one machine, two platforms. That reason is not a gap in the software. It is a
fact about who has run it, and no amount of code changes it.

`institutions/institutions.json` is the register of that fact. It holds **one row per institution that has run the
full battery on its own machine**, and it is currently empty. `python institutions/institutions.py --status` prints
exactly one line about it, because the honest state deserves one line and not a paragraph that reads
like a near-miss:

```
0 seats: one institution has run this bench, and it is the one that wrote it
```

## What a row is

A row is not a sentence somebody typed about themselves. Each row carries `institution`, `key` (a
fingerprint), `jurisdiction`, `first_run` (the commit), `stations_run`, `scope` (what was and was not
run) and optionally `receipt` (a line in `claims/outside_receipts.jsonl`). A row without those fields is
refused, because a row that cannot be argued with is decoration.

## What the checker refuses

- A row that files this repository's maintainer key. The author answering for the author is not a second institution, whatever the row is called.
- The same key filed twice. Two rows with one key are one seat.
- The same institution and key filed twice.
- A row whose `stations_run` is zero or not a number. A seat that ran nothing ran nothing.
- A row with no `jurisdiction`, or with a one-character one that cannot be looked up.
- A row with `role: maintainer` — the maintainer wearing a second hat is still the maintainer.
- A row that says `VERIFIED` with no `receipt`. Independence is a fact about the world; a verdict without a receipt is the beneficiary grading its own work.
- A row naming a `receipt` that `claims/outside_receipts.jsonl` does not hold.
- A register whose `claims_two_institutions` flag is true while it holds fewer than two distinct institutions.

`--selftest` is 13/13: one case for each refusal, plus two that must pass — two distinct institutions,
and an empty register, which is not an error.

## What this cannot do

It cannot make an institution run the bench. It cannot tell whether a key belongs to the institution
named beside it — that is what `receive/identity.py` and `claims/outside_receipts.jsonl` are for, and
what a receipt's own signature is for. What it can do is make "two institutions" a countable fact
instead of an adjective: the moment a second row is written, `--status` changes, and until then every
page that says this bench is single-operator is telling the truth.

## Reproducing it

```
python institutions/institutions.py --status
python institutions/institutions.py --check
python institutions/institutions.py --selftest
```

Chinese page: [institutions.zh-CN.md](institutions.zh-CN.md).