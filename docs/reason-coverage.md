# Half the rules had never been run

`uc30/check_uc30.py` defines thirty-seven reason codes. The fixture set had sixty-six rows and every station was green. Counting which codes a fixture actually reaches gave nineteen.

Eighteen codes — slightly under half the rule set — had no fixture at all. A rule nobody walks into can be renamed, inverted or deleted and every check stays green, because nothing in the suite goes near it. The fixture station could not see this: it compares the checker against `EXPECTED.json`, and a code absent from both sides of that comparison is invisible on both.

## Three stations, three questions

| station | asks | failed to ask |
|---|---|---|
| uc30 fixtures | does the checker still agree with the rows? | whether a row exists for each rule |
| expectation basis | is each row tied to the line that produces it? | whether that line is ever reached |
| reason reach | has a fixture ever walked into each code? | whether the judgement at that line is right |

Each station's blind spot is the next one's question. That ordering is the finding of this round, more than any single number.

## The count, and the fifteen fixtures

`uc30/tools/code_reach.py` extracts the code set from the checker, the reached set from `EXPECTED.json`, and writes the difference to `uc30/fixtures/reason-coverage.json`. `--check` fails if a code that had a fixture loses it; `--strict` exits 3 while any code is unreached, so the target is stated without being faked.

Fifteen fixtures were then derived, each one edit away from a record that already existed:

| fixture | edit | code |
|---|---|---|
| fx_batch_root_absent | `batch.root` removed | BATCH_ROOT_ABSENT |
| fx_batch_root_mismatch | root set to 64 zeros | BATCH_ROOT_MISMATCH |
| fx_order_unstated | `produced_at` removed everywhere | ORDER_UNSTATED |
| fx_lifecycle_absent | `lifecycle` removed | LIFECYCLE_ABSENT |
| fx_kind_not_in_taxonomy | one `kind` set to `not-a-kind` | KIND_NOT_IN_TAXONOMY |
| fx_inclusion_proof_invalid | first proof element zeroed | INCLUSION_PROOF_INVALID |
| fx_claim_too_thin | one claim set to `x` | CLAIM_TOO_THIN |
| fx_lifecycle_na_unreasoned | `lifecycle.why` emptied | LIFECYCLE_NOT_APPLICABLE_UNREASONED |
| fx_consistency_unstated | `batch.prev` set to `{}` | CONSISTENCY_UNSTATED |
| fx_consistency_invalid | prev root set to `abc` | CONSISTENCY_INVALID |
| fx_structure_invalid | `batch` removed | STRUCTURE_INVALID |
| fx_sth_unverifiable | prev carries an empty `sth` | STH_UNVERIFIABLE |
| fx_sth_mismatch | head claims one leaf more | STH_MISMATCH |
| fx_predecessor_digest_missing | digest removed | PREDECESSOR_DIGEST_MISSING |
| fx_predecessor_digest_malformed | digest set to `abc` | PREDECESSOR_DIGEST_MALFORMED |

Reach went from 19 of 37 to **34 of 37**, and `EXPECTED.json` from 66 rows to 81. Each new row carries a `basis`, so the earlier station covers them too.

## The three that remain, and why each is different

- **STH_INVALID** and **STH_KEY_ID_MISMATCH** need a tree-head key to trust, supplied with `--sth-key`. With no key the judge takes the `STH_UNVERIFIABLE` branch by design — the code is not missing a test, it is unreachable without an input this run does not have. A fixture for them would have to ship a key, which would be a key we generated and then trusted, and that is exactly what a stranger cannot check.
- **EVIDENCE_TYPE_UNBOUND** is reachable but unbuilt: it needs a record whose stage requirement points at an item declaring no type, and the lifecycle records in the set do not have that shape yet. Building it means writing a new lifecycle record, not editing an existing one — more work than the fifteen above, and honestly not done.

## What the new fixtures broke, and what that showed

The first push failed in `uc30/tools/metamorphic.py`, a check that had been green for weeks. It walks every
`.json` in `fixtures/` and applies six transformations that must not change the verdict. It assumed every
record has a `batch`, so `fx_structure_invalid` — a record built precisely because its carrier is broken —
raised `KeyError` and took the whole run down.

Two defects came out of that, both older than this round:

- The metamorphic run had no notion of a record whose carrier is invalid. It now checks `structure()` first,
  skips those by name and prints how many it skipped, so a growing set of malformed fixtures stays visible.
- The relation "renaming item ids does not change the verdict" rebuilds the tree, because the id is part of
  the leaf hash. That rebuild repairs the four fixtures whose defect *is* the tree — a missing root, a wrong
  root, a broken proof, a batch that does not extend the one before. The relation cannot hold for them, and
  they are now listed as exempt with that sentence printed next to the count. Calling this an exemption is
  the honest word for it: the transformation removes the thing under test.

It also found the baseline file counted as a fixture: `fx()` took every `.json` except `EXPECTED.json`, so
`reason-coverage.json` was being transformed as a malformed record. It now takes `fx_*.json` only.

None of this was visible before a fixture with a deliberately broken carrier existed. That is the same
lesson one level up: coverage of rules is not coverage of the tools that inspect them.

## What this does not prove

A reached code is a branch that runs, nothing more. Fifteen one-edit fixtures prove the guards fire on the input they were built from; they do not prove the boundary is in the right place, and a wrong boundary can be reached as easily as a right one. The count is a measure of exposure, not of correctness — the same sentence that applies to the receipt applies here, one level down.

## Where it runs

The twenty-seventh station of `acceptance.py`, after "expectation basis". Bounded by R24; R21 re-signed because the battery changed. `python uc30/tools/code_reach.py --check` runs it alone; `--strict` shows what is left.