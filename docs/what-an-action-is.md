# What an action is, here

The competitor table has said for months that our records and their audit rows are "close, not equal". That sentence was hiding a hole: we never defined what one action is in this repository, so there was nothing to be equal or unequal to. This page defines it, and shows one instance rather than a definition on its own.

## The definition

An action is **one command, its exit code, the digests of the files it read and the files it wrote, and one line saying what it saw**. Actions are chained: each carries the digest of the one before it, and its own digest covers every field except itself.

`records/actions_one_run.jsonl` holds three of them, taken from a real run on 2026-12-07:

| n | command | exit | read | wrote | saw |
|---|---|---|---|---|---|
| 1 | `python uc30/check_uc30.py uc30/fixtures/fx_md_class3_pacemaker_vigilance.json` | 1 | the fixture | stdout, stderr | FAIL STATE_VERSION_MISSING |
| 2 | the same command again | 1 | the fixture | stdout, stderr | stdout byte-identical to row 1 |
| 3 | `python competitors/check.py --check` | 0 | `competitors/rows.json` | - | the table agrees with its own rows |

The log ends at `sha256:81580b88daf43cf9939…`. Nothing in it is asserted: `competitors/check.py --check` recomputes every digest from the row's own fields, re-hashes every file named on either side, checks the `prev` links, and compares the stdout of rows 1 and 2 byte for byte. Edit a file this log names, and the check fails; delete the log, and it fails.

One convention, because CI taught it to us: digests are taken with CRLF folded to LF. A Windows checkout and a CI checkout hold different bytes for the same text file, and a digest that disagrees with itself across two checkouts of one commit is not evidence. The cost is written down rather than hidden - a change that only flips line endings is invisible to this log.

That last property is the point. A definition of "action" that lives in prose can drift from the tree, and ours would have. This one is read back out of the tree every time the table is checked.

## Against their Audit Row

Their section 4 lists eleven fields. Ours has seven. Field by field:

| Their field | Ours | Same? |
|---|---|---|
| `id` | `n` | yes |
| `session_id` | nothing | no - we have no session object; `records/all.jsonl` groups by subject, which a human writes |
| `action_type` | nothing | partly - the nearest is `kind` in `records/all.jsonl`, on a different object |
| `tool_name` | `command` | close - theirs names a call, ours a shell command line |
| `inputs_json` | `reads` | no - we bind digests, not the content, and their inputs are excluded from their hash |
| `outputs_json` | `writes` | no - same difference, in the other direction |
| `cost_cents` | nothing | no - we have never recorded a cost |
| `error` | `exit_code` plus `saw` | close |
| `timestamp` | `at` | yes |
| `prev_hash` | `prev` | yes |
| `row_hash` | `digest` | yes, over different content |

Four of eleven have no counterpart, and two of those - the session and the cost - are things we simply do not have.

## What this does not fix

**A row here can cover a whole evaluation.** Their format would write one row per tool call; ours writes one per command, and `uc30/check_uc30.py` on one fixture decides 82 artefacts inside a single row. So the granularity gap from the crosswalk page is now named precisely and still open: we have commands, they have operations, and nothing here counts operations inside a run.

**The two rows that look identical are the weakest evidence in the log.** Rows 1 and 2 are the same command run twice by the same operator, which shows determinism and nothing about correctness. The row that carries the verdict - FAIL, STATE_VERSION_MISSING - is the instrument's word, and the instrument has no outside reader.

## Repairing a log has a name

An action log records what it read. Some of what it reads is edited every round - the table of
competitors is the obvious case - so the log goes stale on purpose, not by accident. For three
rounds I repaired that by hand: recompute a digest, re-time a row, re-chain the file. It worked,
and it was the wrong shape. A repair done inside a fix-up cannot be told apart from a forgery by
anyone reading the result, and the act that should be declared ends up hidden inside the act that
fixes a failure.

`python competitors/check.py --restamp` is that repair with a name. It re-reads the files the logs
name, rewrites only the digests that moved, re-times only the rows it touched, re-chains both logs,
and prints what it replaced: log, row, path, old digest prefix, new digest prefix. It does not
touch what a row says it saw, and it refuses to invent - a file that is not on disk is reported as
missing and exits 2 rather than being skipped. Two self-checks hold it: with one digest corrupted
in a scratch copy it reports exactly that one path and nothing else; run twice it changes nothing
and leaves the file byte-identical.

What it still does not do: decide whether a read *should* have been made. That is the day-74
question and this round does not answer it; it only stops the answer being delivered by
hand-editing. The row that reads the competitor table will go stale again next round, and the
record of that will now be a command anyone can re-run rather than an edit nobody can audit.
