# Self-diagnosis: ten checks over what the repository already said

The plan's first task asks the bench to find its own gaps rather than only run tests someone wrote for it.
The distinction matters here, because the failure this repository kept repeating was not a failing test —
it was two documents disagreeing. Four consecutive CI runs went red for one reason: a page was rewritten,
and the numbers describing that page were not. Every individual checker passed. Nothing compared them.

So `diagnose/diagnose.py` does not re-run the battery. It reads what the battery left behind —
`acceptance_report.json`, `audit/`, `reports/`, `ledger/`, `requirements/` — and asks whether those agree.

```
python diagnose/diagnose.py --write     # the four artefacts the plan names
python diagnose/diagnose.py --check     # refuses a report that no longer follows from the files
python diagnose/diagnose.py --selftest  # 7 checks
```

## The ten checks

| check | the question it asks |
|---|---|
| core modules run | do the five modules this design rests on still execute? |
| audit matches the run | does `audit/` name every station the run reached, with the same verdict? |
| report follows the run | one case per station, and does the summary follow from them? |
| evidence chain unbroken | does every citation resolve to a blob that still hashes to its name? |
| one rule version | were all exhibits judged under the rule version the report names? |
| schema and report agree | does the report carry every field its own schema requires? |
| nothing grants itself | does any report or record claim an authorisation a test cannot give? |
| coverage is honest | does `coverage.json` count the scripts that exist? |
| pages agree with scripts | do the numbers on the pages match the scripts that own them? |
| ledgers are growing | are the ledgers that should accumulate actually accumulating? |

Each returns one of the seven results, plus — when it is not PASS — a remedy and a priority. The priority is
not taste:

- **P0** the evidence chain is broken, or one document contradicts another;
- **P1** the material is consistent but thin — a ledger with one row, a claim with no outside party;
- **P2** a capability the plan asks for that nobody has started.

## What it found on its first run

Three things, and the first two were bugs in the diagnosis itself:

1. The coverage check counted scripts with its own `os.walk` and got 91 where `requirements.py` said 93 —
   it skipped `uc30/`. A second counting rule is a second truth. It now calls `requirements.py` and
   parses the number from its output.
2. The audit check excluded the audit station from one side of the comparison and not the other, so it
   reported "1 station missing" on a healthy run.
3. Then the real gap: `checkpoints.jsonl` has one row, `records/all.jsonl` has six, `interop/filed.jsonl`
   is empty. The checkpoint chain has never been extended past its first link, so the mechanism that is
   supposed to prove the ledger grows has itself never grown. That is P1 and it needs someone outside,
   not a patch.

## What it cannot find

- **a gap nobody wrote a check for.** A missing check is invisible to a checker. The ten above are the ones
  a maintainer thought of.
- **whether these are the right ten.** They encode one person's view of what matters.
- **whether anyone outside agrees.** Every result here is E2.

The report prints these three lines rather than leaving them in a comment, because a diagnosis that hides
its own blind spots is the failure mode it was built to catch.

## Artefacts

- `diagnose/self_diagnosis_report.{json,md}` — the run, the ten results, what it cannot find;
- `diagnose/capability_gap_registry.json` — gaps only, with id, priority, evidence, remedy, who must act;
- `diagnose/improvement_backlog.md` — the same, ordered P0 first.

`--check` refuses a report whose results no longer match the files, and a backlog that has drifted from the
registry. It compares everything except the timestamp line — the one field that is supposed to differ.