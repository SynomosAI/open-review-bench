# Improvement backlog

Every item below comes from a check that did not pass. Nothing is listed that a check did not find.

| id | priority | observed | what is wrong | what would fix it | who has to act |
|---|---|---|---|---|---|
| GAP-5ED1BD | P1 | 6 time(s), same wording since 2026-12-18 | coverage is honest: requirements --check rc=2: FAIL checkers/check_cd4_intervals.py belongs to no requirement and is not declared out of scope | recount with `python requirements/requirements.py --check` and update coverage.json to the number the tree has | self |
| GAP-8E750B | P1 | 94 time(s), same wording since 2026-12-12 | ledgers are growing: records/all.jsonl has 7 rows: every verdict here is the same afternoon; interop/filed.jsonl is empty: no outside filing has ever been received; outward/outside-runs.jsonl is empty: no run of the published file has come back from anyone who does not maintain this repository -- run `receipts/answer_receipt.py --outside-run ZIP --by your-login` and hand the line back | extend a checkpoint after the next real run; the chain has one link and proves nothing yet | outside |
| GAP-928C92 | P1 | 6 time(s) | pages agree with scripts: FAIL REPORTS.md: says '14 gaps', the table holds 23 | rerun `panorama.py`, `zh_cover.py --write`, `outward_check.py`, `docs/number_check.py`, then re-check | self |

**2 gap(s) have said the same thing for 6 report(s) or more**: GAP-5ED1BD, GAP-8E750B. A finding that does not move is either not being worked on or not being read, and the table could not tell that from one that had just appeared.

`observed` counts reports, not days: a round can write this report more than once, so the number is a lower bound on how long the finding has stood.

`who has to act`: **self** = this repository can close it; **outside** = needs a person who is not
the maintainer; **approval** = needs a governance decision before any work starts.
