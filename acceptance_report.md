# Acceptance run 2026-12-05T23:14:24+0800

| # | station | result | detail |
|---|---|---|---|
| 1 | environment | PASS | python 3.13.18, cryptography 51.0.1 |
| 2 | probe self-test | PASS | 18 checks |
| 3 | probe four shapes | PASS | 4/4 shapes render with their own header |
| 4 | seats self-test | PASS | 7 checks, 7 items |
| 5 | seats table build | PASS | table built, 9 voice files (rc=0) |
| 6 | gap cards | PASS | 21 cards, 2/11/8 |
| 7 | dossier rebuild + tamper refusal | PASS | core+ops rebuilt twice, byte-identical; tampered record refused |
| 8 | signing self-test | PASS | 4 checks incl. refusal path |
| 9 | records chain | PASS | 6 records, genesis + 5 chained |
| 10 | uc30 fixtures | PASS | 66 fixtures (66 expected rows, 66 report rows), digest_stable c86a33859996833d |
| 11 | packet provenance | PASS | 6 checks |
| 12 | lifecycle increment | PASS | lifecycle v1 stages=13 classes=4 codes=49 records=113 graded=113 ungraded=0 records_sha256=890cccd06f350dd8 set_complete |
| 13 | lifecycle field mutation | PASS | mutation v1 records_sha256=890cccd06f350dd8 blanks=738 moved=506 silent=2 silent_keys=status,supplier / reverse v1 recor |
| 14 | plan import | PASS | import self-test 7 checks |
| 15 | card twins | PASS | 21/21 cards survived their lookalike |
| 16 | interop table | PASS | 12 rows: 3 covered, 6 analogous, 3 absent -> interop-report.md |
| 17 | outside worksheet | PASS | worksheet 12 rows, 7 selftests, example dry-run ok, unfilled form refused |
| 18 | filing channel | PASS | filing channel: 7 selftests, 0 problems, still empty by others |
| 19 | outreach drafts | PASS | 4 draft(s), clean |
| 20 | roles and permissions | PASS | 9 contributions, 5 roles -> roles-report.md |
| 21 | format lock and schemas | PASS | locks 0 problems; formats ok |
| 22 | tamper and delete drills | PASS | 10 attack cases behaved as claimed |
| 23 | delegation chains | PASS | 7 chains, seven invariants, plus 3 chains written in AIP field names, all declared findings match; the two-page pdf is exactly what the script builds |
| 24 | page links | PASS | "broken": 0, |
| 25 | every python file parses | PASS | parses: tree clean, 17 self-checks (base64 in .py/.json/.md, truncation, non-UTF-8, jsonl per line, undeclared prose, tombstones) |

25 of 25 stations passed.

## What this does not prove

- that a passing station is a good station: most of these check that a script still refuses what it should, not that the design is right;
- that the run is reproducible on another machine: Python version and OS are printed above, and a green run elsewhere is not this run;
- that a skipped station would pass if run: it needs inputs that are not in this checkout;
- that anything here was reviewed by a second person.
