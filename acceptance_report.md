# Acceptance run 2026-12-06T10:12:34+0800

| # | station | result | detail |
|---|---|---|---|
| 1 | environment | PASS | python 3.13.18, cryptography 51.0.1 |
| 2 | probe self-test | PASS | 19 checks |
| 3 | probe four shapes | PASS | 4/4 shapes render with their own header |
| 4 | seats self-test | PASS | 7 checks, 7 items |
| 5 | seats table build | PASS | table built, 9 voice files (rc=0) |
| 6 | gap cards | PASS | 23 cards, 3/11/9 |
| 7 | dossier rebuild + tamper refusal | PASS | core+ops rebuilt twice, byte-identical; tampered record refused |
| 8 | signing self-test | PASS | 4 checks incl. refusal path |
| 9 | records chain | PASS | 6 records, genesis + 5 chained |
| 10 | uc30 fixtures | PASS | 66 fixtures (66 expected rows, 66 report rows), digest_stable c86a33859996833d |
| 11 | expectation basis | PASS | 66 of 66 rows bound, selftest 5/5 |
| 12 | packet provenance | PASS | 8 checks |
| 13 | lifecycle increment | PASS | lifecycle v1 stages=13 classes=4 codes=49 records=113 graded=113 ungraded=0 records_sha256=890cccd06f350dd8 set_complete |
| 14 | lifecycle field mutation | PASS | mutation v1 records_sha256=890cccd06f350dd8 blanks=738 moved=506 silent=2 silent_keys=status,supplier / reverse v1 recor |
| 15 | plan import | PASS | import self-test 7 checks |
| 16 | card twins | PASS | 23/23 cards survived their lookalike |
| 17 | interop table | PASS | 12 rows: 3 covered, 6 analogous, 3 absent -> interop-report.md |
| 18 | outside worksheet | PASS | worksheet 12 rows, 7 selftests, example dry-run ok, unfilled form refused |
| 19 | filing channel | PASS | filing channel: 7 selftests, 0 problems, still empty by others |
| 20 | outreach drafts | PASS | 4 draft(s), clean |
| 21 | roles and permissions | PASS | 9 contributions, 5 roles -> roles-report.md |
| 22 | format lock and schemas | PASS | locks 0 problems; formats ok |
| 23 | tamper and delete drills | PASS | 10 attack cases behaved as claimed |
| 24 | delegation chains | PASS | 7 chains, seven invariants, plus 3 chains written in AIP field names, all declared findings match; the two-page pdf is exactly what the script builds |
| 25 | page links | PASS | "broken": 0, |
| 26 | every python file parses | PASS | parses: tree clean, 17 self-checks (base64 in .py/.json/.md, truncation, non-UTF-8, jsonl per line, undeclared prose, tombstones) |

26 of 26 stations passed.

## What this does not prove

- that a passing station is a good station: most of these check that a script still refuses what it should, not that the design is right;
- that the run is reproducible on another machine: Python version and OS are printed above, and a green run elsewhere is not this run;
- that a skipped station would pass if run: it needs inputs that are not in this checkout;
- that anything here was reviewed by a second person.
