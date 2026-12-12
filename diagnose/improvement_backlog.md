# Improvement backlog

Every item below comes from a check that did not pass. Nothing is listed that a check did not find.

| id | priority | observed | what is wrong | what would fix it | who has to act |
|---|---|---|---|---|---|
| GAP-8E750B | P1 | 5 time(s) | ledgers are growing: records/all.jsonl has 7 rows: every verdict here is the same afternoon; interop/filed.jsonl is empty: no outside filing has ever been received; outward/outside-runs.jsonl is empty: no run of the published file has come back from anyone who does not maintain this repository -- run `receipts/answer_receipt.py --outside-run ZIP --by your-login` and hand the line back | extend a checkpoint after the next real run; the chain has one link and proves nothing yet | outside |

`observed` counts reports, not days: a round can write this report more than once, so the number is a lower bound on how long the finding has stood.

`who has to act`: **self** = this repository can close it; **outside** = needs a person who is not
the maintainer; **approval** = needs a governance decision before any work starts.
