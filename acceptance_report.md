# Acceptance run 2026-12-02T06:37:43+0800

| # | station | result | detail |
|---|---|---|---|
| 1 | environment | PASS | python 3.13.18, cryptography 45.0.7 |
| 2 | probe self-test | PASS | 9 checks |
| 3 | probe four shapes | PASS | 4/4 shapes render with their own header |
| 4 | seats self-test | PASS | 7 checks, 7 items |
| 5 | seats table build | PASS | table built, 9 voice files (rc=0) |
| 6 | gap cards | PASS | 19 cards, 2/9/8 |
| 7 | dossier rebuild + tamper refusal | PASS | core+ops rebuilt twice, byte-identical; tampered record refused |
| 8 | signing self-test | PASS | 4 checks incl. refusal path |
| 9 | records chain | PASS | 6 records, genesis + 5 chained |
| 10 | uc30 fixtures | PASS | 52 fixtures, digest_stable 30e36d64ac9c28a3 |
| 11 | plan import | PASS | import self-test 7 checks |
| 12 | card twins | PASS | 19/19 cards survived a lookalike |
| 13 | interop table | PASS | 12 rows: 3 covered, 6 analogous, 3 absent -> interop-report.md |
| 14 | outside worksheet | PASS | worksheet 12 rows, 7 selftests, example dry-run ok, unfilled form refused |
| 15 | filing channel | PASS | filing channel: 7 selftests, 0 problems, still empty by others |
| 16 | outreach drafts | PASS | 3 draft(s), clean |
| 17 | roles and permissions | PASS | 9 contributions, 5 roles -> roles-report.md |
| 18 | format lock and schemas | PASS | locks 0 problems; formats ok |
| 19 | tamper and delete drills | PASS | 10 attack cases behaved as claimed |
| 20 | delegation chains | PASS | 7 chains, six invariants, declared findings match, including a three-hop agent-to-agent-to-agent chain; the two-page pdf is exactly what the script builds |
| 21 | page links | PASS | "broken": 0, |
| 22 | pinned theory texts | PASS | 5 public texts checked, 0 problems |

22 of 22 stations passed.

## What this does not prove

- that a passing station is a good station: most of these check that a script still refuses what it should, not that the design is right;
- that the run is reproducible on another machine: Python version and OS are printed above, and a green run elsewhere is not this run;
- that a skipped station would pass if run: it needs inputs that are not in this checkout;
- that anything here was reviewed by a second person.
