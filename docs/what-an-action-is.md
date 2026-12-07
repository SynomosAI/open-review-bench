# What an action is, here

The competitor table has said for months that our records and their audit rows are "close, not equal". That sentence was hiding a hole: we never defined what one action is in this repository, so there was nothing to be equal or unequal to. This page defines it, and shows one instance rather than a definition on its own.

## The definition

An action is **one command, its exit code, the digests of the files it read and the files it wrote, and one line saying what it saw**. Actions are chained: each carries the digest of the one before it, and its own digest covers every field except itself.

`records/actions_one_run.jsonl` holds five of them: three from a real run on 2026-12-07, and the two the competitor reading on 2026-12-08 wrote when it rewrote `competitors/rows.json` and then rendered the page from it:

| n | command | exit | read | wrote | saw |
|---|---|---|---|---|---|
| 1 | `python uc30/check_uc30.py uc30/fixtures/fx_md_class3_pacemaker_vigilance.json` | 1 | the fixture | stdout, stderr | FAIL STATE_VERSION_MISSING |
| 2 | the same command again | 1 | the fixture | stdout, stderr | stdout byte-identical to row 1 |
| 3 | `python competitors/check.py --check` | 0 | `competitors/rows.json` | - | the table agrees with its own rows |
| 4 | `python competitors/check.py --probe` | 0 | `competitors/rows.json`, as it was before | `competitors/rows.json`, `competitors/history.jsonl` | 29 rows read; 2 bodies moved, both quotations still stand |
| 5 | `python competitors/check.py --render` | 0 | `competitors/rows.json`, as row 4 left it | `COMPETITORS.md`, `COMPETITORS.zh-CN.md` | the page was rewritten from the rows |

The log ends at `sha256:eca8b95af83a80d3c25…`. Nothing in it is asserted: `competitors/check.py --check` recomputes every digest from the row's own fields, re-hashes every file named on either side, checks the `prev` links, and compares the stdout of rows 1 and 2 byte for byte. Edit a file this log names without leaving a row after the edit, and the check fails; delete the log, and it fails.

**Why rows 4 and 5 exist, and what it cost.** Row 3 read `competitors/rows.json`, and row 4 rewrote that file - the reading of a page is not something the table can hold still. A log whose every read had to match today's bytes could not outlive one legitimate edit of what it read; the only ways out would have been editing a row in place, which breaks the chain, or freezing the table, which stops the readings. So a digest may be outlived, on one condition: **a later row has to record the bytes the file has now**. The last row naming a path is the one that anchors it, so an edit with no row after it is still refused, and a later row cannot launder a change it does not name: it can only record the new bytes, not vouch for the old ones. The check refuses the first case, accepts the second, and refuses a later row that repeats the old digest; all three are fixtures.

**This rule covers both sides, and for one round it did not.** It was written for reads only, because reads were what had gone stale. Rows 4 and 5 also claim writes to the table and the page, which change on the next reading and the next render - so a read-only rule would have refused the first honest round after it was written. A rule that half-covers a log convicts the work it was written to protect.

**A determinism claim is set aside when the run ate its own output.** Rows 1 and 2 are the same command twice, and their stdout is compared byte for byte. But `--probe` reads the table and rewrites it, so a second probe cannot write the same bytes as the first without having read something else: the two are not the same experiment, and comparing them convicts a command for doing its job. So a pair whose later run read a file an earlier run of the same command wrote is not compared, and every skip is printed with the row and the command, so a comparison that did not happen cannot be mistaken for one that passed. What this costs: the determinism rule now covers fewer pairs than before, and the set it covers is decided by what a row read, not by what it was. A command that reads its own output is no longer evidence of determinism - it is evidence of a reading.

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
