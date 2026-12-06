# Tamper detection report

Generated at 2026-12-06T12:26:42+0800 by `python ledger/ledger.py --report`.

| | |
|---|---|
| verdict | **INTACT** |
| evidence taken | 1 |
| citations | 1 |
| retracted | 0 |
| problems | 0 |

No blob changed, no citation dangles, nothing was removed without a record.

## What this proves

- each blob still hashes to the name it is filed under
- no citation points at an evidence id that was never taken
- no citation was added after its exhibit was retracted
- nothing was deleted without a retracted event on record

## What it does not prove

- that the bytes came from the source named in the index
- that the rule version that judged them was the right one
- that anyone outside this repository has seen them
