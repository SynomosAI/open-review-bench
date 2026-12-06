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

Reach went from 19 of 37 to **34 of 37**, and `EXPECTED.json` from 66 rows to 81 (82 after the next section). Each new row carries a `basis`, so the earlier station covers them too.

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

## The two behind a key, reached on purpose

The previous count stopped at 34, and the note left for the remaining three said two of them need
`--sth-key` and are unreachable without one. That was true and it was also an excuse: with no key the judge
takes `STH_UNVERIFIABLE` and never touches the two guards that matter, so `STH_INVALID` and
`STH_KEY_ID_MISMATCH` had never been executed. An unexecuted guard is a guess with a name.

The obstacle was real. A fixture would have to ship a key, and a key this bench generated and then trusted
is one a reader cannot check — the same defect the bench objects to elsewhere.

`uc30/tools/sth_cases.py` gets around it without pretending: it generates a throwaway Ed25519 key in a
temporary directory, signs a head over a real fixture, and asks the same judge four questions.

| input | verdict | reason |
|---|---|---|
| correctly signed head over the right tree | PASS | — |
| one signature character changed | FAIL | `STH_INVALID` |
| valid signature, `key_id` naming another key | FAIL | `STH_KEY_ID_MISMATCH` |
| no trusted key supplied | NOT EVALUABLE | `STH_UNVERIFIABLE` |

The key is never written to the tree. What is committed is the tool and the claim that these four answers
came out of it, so anyone can regenerate a key and watch the same four lines. The first row matters as
much as the other three: a guard that rejects everything is as wrong as one that accepts everything.

`code_reach.py` now counts these apart from fixtures — `34 exercised`, `2 with a key`, `1 by neither` — and
the baseline refuses to let a keyed code drop out silently. The two are counted separately on purpose: a
fixture runs in every check, a keyed tool runs only where a key is made, and adding them into one number
would hide that difference.

What is left is `EVIDENCE_TYPE_UNBOUND`. It can be reached by a record, not by a key: the lifecycle would
have to name an evidence item whose type it declares but which no required act binds. That needs a new
record rather than a one-line edit to an existing one, and it is not written.

## The last one was one field away

The previous section said `EVIDENCE_TYPE_UNBOUND` "needs a new record rather than a one-line edit". It
needed one line: `declared_type` is a field of its own. Deleting it from an evidence item keeps `kind`
intact, so the taxonomy check passes, the scope check passes, and the stage check finds a requirement
pointing at an item that declares no type. `fx_lc_type_unbound` is that edit.

I had read `kind` and assumed the unbound test looked at it; the taxonomy check looks at `kind`, and the
stage check looks at `declared_type`. Two fields, two codes, and the guess cost a round. This is the same
failure the bench is built to catch, one level up: a claim about what the code does, made without running
it.

The count is now **35 of 37 by fixture and 2 more by key, none by neither**, so `code_reach.py --strict`
exits zero: every reason code has a route that executes it. That is the end of this line of work, not the
end of the question -- see "What this does not prove" above.

## What each code asks for

Reaching a code is the first half; the second is that the reader knows what to change. `docs/remedies.md` carries one sentence per code, English and Chinese, rendered from `uc30/remedies.json` by `uc30/tools/remedies.py --render`, and the twenty-eighth station fails when a code arrives without its sentence.
