# Improvement backlog

Every item below comes from a check that did not pass. Nothing is listed that a check did not find.

| id | priority | what is wrong | what would fix it | who has to act |
|---|---|---|---|---|
| GAP-5ED1BD | P1 | coverage is honest: requirements --check rc=2: FAIL R21: acceptance.py has changed since the review recorded its hash - re-sign with a reason or withdraw the verdict | recount with `python requirements/requirements.py --check` and update coverage.json to the number the tree has | self |
| GAP-8E750B | P1 | ledgers are growing: checkpoints.jsonl has 1 row: the checkpoint chain has never been extended; records/all.jsonl has 6 rows: every verdict here is the same afternoon; interop/filed.jsonl is empty: no outside filing has ever been received | extend a checkpoint after the next real run; the chain has one link and proves nothing yet | outside |
| GAP-928C92 | P1 | pages agree with scripts: repo: | acceptance stations defined (last run: `acceptance_report.md`) | 68 | | rerun `panorama.py`, `zh_cover.py --write`, `outward_check.py`, `docs/number_check.py`, then re-check | self |

`who has to act`: **self** = this repository can close it; **outside** = needs a person who is not
the maintainer; **approval** = needs a governance decision before any work starts.
