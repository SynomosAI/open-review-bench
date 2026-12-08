# Improvement backlog

Every item below comes from a check that did not pass. Nothing is listed that a check did not find.

| id | priority | what is wrong | what would fix it | who has to act |
|---|---|---|---|---|
| GAP-41FC6F | P0 | audit matches the run: 1 station(s) this run reached are not in the audit: a timestamp nobody walked is a claim about cryptography | run `python audit.py --write` after a complete run, then re-run the battery | self |
| GAP-423BC7 | P0 | report follows the run: 1 station(s) this run reached are missing from the report: a timestamp nobody walked is a claim about cryptography | regenerate with `python reports/report.py --make`; never hand-edit the summary | self |
| GAP-8E750B | P1 | ledgers are growing: checkpoints.jsonl has 1 row: the checkpoint chain has never been extended; records/all.jsonl has 6 rows: every verdict here is the same afternoon; interop/filed.jsonl is empty: no outside filing has ever been received | extend a checkpoint after the next real run; the chain has one link and proves nothing yet | outside |

`who has to act`: **self** = this repository can close it; **outside** = needs a person who is not
the maintainer; **approval** = needs a governance decision before any work starts.
