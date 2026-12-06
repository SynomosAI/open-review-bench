# Correcting a report without erasing it

The plan's first task (v1.3) asks for something most repositories handle by force-push: a published report
that can be corrected, while the record of what it said stays. Ten requirements, and the sharpest one is a
separation — **the status of the document is not the result of the test**. A withdrawn report is not a
failed test. A passing test is not a valid report.

## Two fields, never one

`reports/ORB-REPORT-0001.json` says what the run found (`summary`: PASS, FAIL, GAP, UNKNOWN, HUMAN_REVIEW,
NOT_RUN, NOT_APPLICABLE). `reports/lifecycle.jsonl` says what has happened to the document. The second file
never contains a result, and `--check` refuses one that does.

```
python reports/lifecycle.py --publish  --report ORB-REPORT-0001 --why "..."
python reports/lifecycle.py --republish --report ORB-REPORT-0001 --why "..."
python reports/lifecycle.py --withdraw  --report ORB-REPORT-0001 --why "..."
python reports/lifecycle.py --status
python reports/lifecycle.py --check
python reports/lifecycle.py --selftest   # 12 checks
```

Statuses: ACTIVE, UNDER_REVIEW, CORRECTION_PENDING, SUPERSEDED, WITHDRAWN, DISPUTED. The status is derived
from the last event, never stored as a field, so it cannot drift from the history that justifies it.

## The six rules, each checked against the files

- **R1 — no silent edit.** `published` records the file's sha256. If the bytes move and the last event is
  not `republished` or `correction_published`, the report is **ALTERED**. Correcting is allowed; correcting
  quietly is not.
- **R2 — a withdrawn exhibit pulls its cites into review.** The ledger already knows which exhibits are
  retracted and which reports cite them. If a report cites a withdrawn exhibit and is still ACTIVE, that is
  a failure, not a note. **This is the rule that makes the ledger worth having**: without it, a withdrawn
  exhibit leaves every report that leaned on it looking untouched.
- **R3 — a status is not a result.** Writing `"status": "PASS"` is refused.
- **R4 — a reason under eight words is refused.** "fix" is not a reason.
- **R5 — withdrawal appends, never deletes.** The bytes of the report stay; the event says why.
- **R6 — a correction names what it supersedes.** Otherwise a "corrected" report is a second report with no
  relationship to the first.

## The rules run before the write, not after it

The first version of this tool wrote whatever it was given and let `--check` complain later. That is
backwards twice over: the event log is the history, so a bad line in it has to be repaired by hand, and a
person who has just run the command reads the command's silence as success.

Every rule that can be decided from the event alone is now decided by `refuse()` before the line is appended
— the event name, the required fields, the eight-word reason, the named supersession, the result dressed as
a status. The two rules that need other files (R1, bytes moved; R2, withdrawn exhibit) still run at `--check`,
because they are about the report and the ledger, not about the line being written.

The self-test covers both directions: each refusal is asserted at the write, and a malformed line pushed into
the file directly — as an older version might have left it — is still caught by `--check`. Twelve checks.

## Why R2 is the one that matters

The other five protect the document. R2 protects the reasoning chain. Suppose exhibit EV-0003 is found to be
wrong and withdrawn. Any report citing it is now standing on something that has been taken away, and the
honest state is UNDER_REVIEW — not ACTIVE, not WITHDRAWN, and above all not still passing.

The real ledger currently has one exhibit and no withdrawal, so R2 never fires on live data. The self-test
builds a ledger with a withdrawn exhibit and an ACTIVE report citing it, and requires the refusal. A rule
that has never fired on real data is the kind of claim this repository has spent twenty rounds learning to
distrust; that is why it is exercised on a fabricated one rather than described in prose.

## What this does not do

- It does not decide whether a correction was right — only that it was recorded, by whom, and why.
- It does not notify anyone. R2 changes the verdict of a check; a person still has to read it.
- It does not give the status any authority. ACTIVE means nobody objected yet, not that the report is
  believed.