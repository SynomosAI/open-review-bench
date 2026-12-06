# Run it yourself in ten minutes, and keep the output

This page exists because every number on this repository is currently measured by us. The `verified_by`
column on all 29 competitor rows still says `us`. A measurement we made cannot become somebody else's check
by being written down well, so the only useful thing this page can do is make your run cheap and make its
result recordable.

So far this page has produced **zero** outside receipts. The one end-to-end walk recorded in `TRIAL.md`
(day 60) was the maintainer's own issue, and it is labelled that way wherever it appears.

## Three steps

You need `git`, Python 3.11 or newer, and nothing else. No account, no key, no installation.

1. **Get the tree.**

   ```
   git clone --depth 1 https://github.com/SynomosAI/open-review-bench.git
   cd open-review-bench
   ```

2. **Ask it your sentence.** Write the one thing you want looked at. It does not have to be about our work.

   ```
   python probe.py --text "the stage_evidence field is never checked for a pacemaker case" --out out/x
   ```

   Expected: the first line printed is one of `known-gap`, `known-subject`, `unknown`, `unknown-empty`, and
   `out/x/reply.md` holds the comment you would have received on an issue. The reply should end with a line
   saying what your sentence did not bring (an evidence line, a negative control) - that line is there
   whether or not you supplied them.

3. **Run the guards.** These are the checks behind the claims on the pages.

   ```
   python docs/number_check.py --check
   python docs/number_check.py --sweep
   python gap-cards/gap_cards.py --selftest
   python probe.py --selftest
   ```

   Expected: `--check` prints `23 retyped facts agree with the scripts that own them`; `--sweep` prints the
   number of card-count statements it found and an empty `problems` list; both self-tests end with `"ok": true`.

## What counts as a receipt

Paste back, in an issue: the **exact commands**, the **exit codes**, and the **output you saw** - including
the parts that failed. A run that reproduces the numbers is a receipt for the numbers. A run that disagrees
is worth more, because it is the only kind of evidence that can move a row off `us`.

What we will not do: edit your paste, summarise it into a PASS, or quote it as an endorsement. Your paste
goes into the record beside the row it touches, with your handle on it, or it does not go in at all.

## What this does not settle

- A green run here says the checks reproduce, not that what they check is the right thing to check.
- It does not move any row to `verified` on its own: that needs a person to sign, and we cannot sign for you.
- The matcher is a table. Until 2026-12-06 three of the 23 cards could only be reached by typing the field
  name as we spell it; the six plain sentences we tried for those three fell through to `HUMAN`, so those
  words were added and the sentences now land. See `TRY.md` and `python probe.py --vocab`.
