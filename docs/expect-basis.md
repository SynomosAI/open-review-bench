# Every expectation now names its rule

`uc30/fixtures/EXPECTED.json` has sixty-six rows saying what each fixture should be judged. Until this round, fifty-four of them said nothing about why, and the twelve that did said it in prose no program could read. The station called "uc30 fixtures" compared the checker's verdicts against those rows — our file agreeing with our program.

That comparison is worth having: it catches a fixture that stops being handled. It cannot catch the more common failure, where the rule is rewritten and the expectation quietly follows, because nothing in the repository says which line of the checker a row is an expectation *about*.

## The binding

Each row now carries a `basis`:

```json
{"case": "fx_authority_ref_mismatch", "verdict": "NOT EVALUABLE", "reason": "AUTHORITY_NOT_CURRENT",
 "basis": {"rule": "AUTHORITY_NOT_CURRENT",
           "at": "uc30/check_uc30.py:446",
           "line_sha256": "b79b45b0397feaa2"}}
```

Three things are pinned. The rule name must equal the row's expected reason code. The line at that number must still be a line that returns that code — not merely a line that mentions it, so a comment or a table entry named in passing will not satisfy the check. And the hash is over the stripped text of that line, so moving the rule, renaming its code, or changing the condition it tests breaks the binding.

`PASS` rows have no rule to point at. They are bound to `def check(` — an honest pointer at "no field failed", not a claim to have a rule of their own.

## What the check refuses

Five selftest cases, run on a scratch copy:

| case | expected |
|---|---|
| a row written straight from the checker | passes |
| `basis.rule` disagrees with the row's reason | caught |
| `basis.at` points past the end of the file | caught |
| the line's hash no longer matches | caught |
| a row with no `basis` at all | caught |

And `--check` over the real file reports `82 of 82 rows bound` (it reported `66 of 66` when this page was written; the fixture set has grown since, see reason-coverage.md).

## What this proves, and what it does not

It proves each expectation is an expectation about a specific piece of code, and that the two have not drifted. When someone edits a rule, the row that depends on it goes red and has to be re-read. That is the point: the cheap way to keep the suite green — edit the expectation whenever the rule changes — now costs a decision instead of a keystroke.

It does not prove the judgement is right. A row bound to a wrong rule is still bound to a wrong rule. Nor does it prove the rule matches any standard outside this repository: the binding runs between two files we wrote, and the case set remains author-labelled. Only a reader who disagrees with an expectation, and says so, can change that.

## Where it runs

The twenty-sixth station of `acceptance.py`, between "uc30 fixtures" and "packet provenance". Bounded by requirement R23; R21 re-signed because the battery changed. `python uc30/tools/expect_basis.py --check` runs the same comparison alone.

## The first push was red, and the reason is worth keeping

Locally the battery reported 26 of 26. The CI run on that commit failed one step earlier, in `uc30/tools/inputs_root.py --check`: the receipt still named input root `a6bf3095…` while the files hashed to `45219414…`. Thirty rows had gained a `basis` field, so the bytes of `EXPECTED.json` changed, so the root over them changed — and the receipt did not, because nothing told it to follow.

This is the same shape as the defect that page was written about, one level up. A report that names its inputs is exactly as good as the willingness to regenerate it when those inputs move. The battery did not catch it because the battery does not run the receipt's own input check; CI does, in a different step. Two checks, two scopes, and the difference is the point: a green run proves what its stations ask, and nothing more.

The fix was to regenerate the receipt — 67 files, root `45219414…`, verdicts digest unchanged, since no verdict moved — and to let the inventory freeze follow. CI `47595067180` on `fd07ca5` is green. The zip was then downloaded again, 1,012,997 bytes, sha256 `37097af2…`, 356 files, no `.git`: 26 of 26 in 43.0 s, and the input root recomputed equal.