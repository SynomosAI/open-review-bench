# A check must not edit what it checks

For several rounds, running the acceptance battery here left two files changed: `uc30/uc30_report.json`
and `acceptance_report.{json,md}`. Both were written by the run itself. The effect is small and the
damage is not: after every local run, `git status` was dirty, so a real change and a run’s leftovers
looked the same, and commits had to start with `git checkout -- uc30/uc30_report.json` to get a clean
diff. Twice that habit was the difference between noticing a real defect and not.

The root of it is one line in `uc30/check_uc30.py`: the report was always written next to the script.
That is a reasonable default for a person, and the wrong default for a check.

## What changed

- `python uc30/check_uc30.py --report <path>` writes the report where it is told. With no path it still
  writes beside the script, so existing habits keep working.
- `python acceptance.py --ci --out-dir <dir>` writes both report files to `<dir>`. The default is still
  the repository root, because `acceptance_report.md` is a published artefact someone may want to commit.
- The acceptance station that used to read `uc30/uc30_report.json` now reads the copy it just wrote to a
  temporary directory, so the tree’s copy is never touched by a run.

## The assertion that keeps it that way

CI runs the battery into `$RUNNER_TEMP` and then refuses if anything in the checkout changed:

```
git status --porcelain
```

Non-empty output fails the step with the list of paths. This is deliberately blunt. A narrower check
(“these two files may change”) would have passed for seven rounds while the actual problem — a checker
quietly rewriting its own evidence — went unexamined.

What it catches, beyond the two files above: any future step that writes a cache, a probe file or a
report into the tree without meaning to. What it does not catch: a script that writes and then restores
the same bytes, which leaves mtimes changed but no diff. That one is not worth a mechanism; it is not a
class of failure that has produced a problem here.

## The rest of the writing, found by the assertion

Adding the check to the end of the workflow found four more writers that the acceptance battery alone
never touched, because they run in CI and not in `acceptance.py`:

| what the workflow ran | what it wrote |
| --- | --- |
| `python finance_probe.py` | `finance_report.json`, `finance_report.md` |
| `python uc30/tools/mutation_score.py` | `uc30/tools/mutation_score.json` |
| `python uc30/check_uc30.py --receipt` | `uc30/uc30_receipt.json` |
| `python import_plan.py --selftest` | an `import/` directory, and the ledger path |

Each of them now reads `ORB_REPORT_DIR` and, when it is set, writes there instead of beside the script.
CI sets it once for the whole job, so a fork that runs the workflow gets a tree it can still diff. With
the variable unset, every script behaves exactly as before — the default is unchanged on purpose, since
`acceptance_report.md` and `uc30/uc30_receipt.json` are published artefacts that a person may deliberately
commit.

What this exposed is worth stating plainly: the CI that checks this repository had been quietly editing
it on every push for as long as those steps existed. Had anyone committed from a CI checkout, they would
have committed a report as if it were a change.

## Two more defects the change exposed

Neither was in the report-writing code; both were in what the new variable touched.

**The workflow ran zero jobs.** Putting `ORB_REPORT_DIR` in a job-level `env:` with
`${{ runner.temp }}` produced a run that started and finished in the same second with no jobs at all —
PyYAML parses it, GitHub does not. The variable is now appended to `$GITHUB_ENV` by the first step, which
is where `runner.temp` actually exists. The tell is worth remembering: a run whose name is displayed as the
file path `.github/workflows/selftest.yml` instead of the workflow's own name failed before any job existed.

**An environment variable was counted as a reason code.** `uc30/tools/code_coverage.py` collects every
quoted upper-case name in `check_uc30.py` and treats it as a reason code, so `ORB_REPORT_DIR` came out
`unreachable` and the step went red. It is now listed in `NOT_A_REASON` beside `UTF_8` and `SHA_256`, with
the reason written down. That check did its job: a string that looks like a code but is never produced by
a record is exactly the kind of thing it exists to notice.

**And the published receipt had to be regenerated.** The packet check compares the receipt inside the
archive with the checker that builds it; changing the checker changed its sha256, so
`uc30/uc30_receipt.json` and `uc30/uc30_report.json` were rebuilt. The digest over the verdicts did not
move — only the identity of the program that computed them. That is the correct kind of change to make
deliberately and in the open rather than to leave stale.

## Why this is a rule and not a chore

The sentence to keep is: **a check that rewrites what it checks cannot be relied on to report on it.** A
report file that the run regenerates is not evidence of what the tree contains — it is evidence of what
the run computed, and the two are only the same while nothing else has drifted. Making the run write
elsewhere is what makes the committed copy mean something.

Same reason the checkpoint work in this repository exists, one level up: an artefact that the party being
checked can silently replace is not a check on that party.

This is now requirement R21, bound to `acceptance.py` at the bytes reviewed today. Like every other row
here it carries the verdict `UNVERIFIED`: the evidence is our own run, by one operator, and no one outside
has repeated it.

## The run now reads back what it wrote

Writing the report elsewhere settled what a committed copy means. It did not settle whether the report
is *internally true*: one run printed a table of fifty-one PASS rows and, underneath it, the sentence
"1 of 51 stations passed". Both came from the same list and disagreed, because the table asked a
station's answer whether it was truthy and the count asked whether it was `True`. Nothing noticed,
because the run never read its own output.

`verify_report()` now does, twice. The JSON goes back through `binding/binding.py --structure-only` — an
independent reader with its own fixtures — and the markdown is compared with the JSON cell by cell: every
row's mark against that station's status, the row count against the station list, and the `N of M` in the
summary against `passed` and `total`. A disagreement fails the run after the summary is printed, with the
reader's own words quoted, so the contradiction lands in the log rather than in a file somebody quotes six
weeks later.

The point is not that markdown can be parsed. It is that a writer which never reads its own output has no
way to notice that its two halves describe different runs — and any reader who does notice has to choose
which half to believe. Four fixtures check the reader: a finished pair accepted, a summary number left
behind refused, a flipped mark refused, a row missing from the table refused.

## The report in the tree is the one a workflow wrote

For most of this repository's life the report at the root was whatever the last run on somebody's
laptop had produced. It named a commit no workflow had tested, it said the tree was dirty, and it
named no workflow at all. Two stations quoted it as evidence, and neither could tell.

Adding a station that reads it would have deadlocked: a station that requires this report to be
clean cannot pass until a clean run writes it, and writing it makes the tree dirty, so the next run
that writes it is not clean. A report from a laptop can never satisfy the condition, and a report
from CI cannot be produced on the machine that has to commit it.

So the report is now the bytes of a workflow's own run. CI prints them with their digest at the end
of the acceptance step; a later commit carries them and re-renders the page with
``acceptance.py --render-report``, which uses the same writer the run used rather than a second
implementation. The digest is printed beside the bytes so the transcription can be checked rather
than trusted: it was, and the carried file hashes to the value in the log.

``binding/binding.py --archived`` asks the three questions a stranger could ask of a file: a clean
tree, a workflow run, and a commit this repository carries. The last one needs history, so the
workflow deepens its clone before asking. A shallow clone cannot answer it and says so instead of
passing.
