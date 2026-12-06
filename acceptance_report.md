# Acceptance run 2026-12-06T21:55:01+0800

| # | station | result | detail |
|---|---|---|---|
| 1 | environment | PASS | python 3.13.18, cryptography 51.0.1 |
| 2 | probe self-test | PASS | 19 checks |
| 3 | probe four shapes | PASS | 4/4 shapes render with their own header |
| 4 | seats self-test | PASS | 7 checks, 7 items |
| 5 | seats table build | PASS | table built, 9 voice files (rc=0) |
| 6 | gap cards | PASS | 23 cards, 3/11/9 |
| 7 | signing self-test | PASS | 4 checks incl. refusal path |
| 8 | records chain | PASS | 6 records, genesis + 5 chained |
| 9 | uc30 fixtures | PASS | 82 fixtures (82 expected rows, 82 report rows), digest_stable 279d5235216ab668 |
| 10 | expectation basis | PASS | 82 of 82 rows bound, selftest 5/5 |
| 11 | reason reach | PASS | 35 of 37 reason codes; 2 keyed, selftest 7/7 |
| 12 | what would make it a pass | PASS | 37 remedies for 37 codes; 0 problems; selftest 5/5 |
| 13 | garbage is refused, not thrown | PASS | 353 inputs (23 junk carriers, 330 field substitutions), 0 escapes, 0 verdicts outside the four; selftest 5/5 |
| 14 | packet provenance | PASS | 8 checks |
| 15 | lifecycle increment | PASS | 80 event(s) over 1 report(s); 0 problem; self-test 12/12 (silent edit, republish clears it, history kept, reason length, status as result, correction without supersedes, withdrawn exhibit under an ACTIVE report) |
| 16 | lifecycle field mutation | PASS | mutation v1 records_sha256=890cccd06f350dd8 blanks=738 moved=506 silent=2 silent_keys=status,supplier / reverse v1 recor |
| 17 | plan import | PASS | import self-test 7 checks |
| 18 | card twins | PASS | 23/23 cards survived their lookalike |
| 19 | interop table | PASS | 12 rows: 3 covered, 6 analogous, 3 absent -> interop-report.md |
| 20 | outside worksheet | PASS | worksheet 12 rows, 7 selftests, example dry-run ok, unfilled form refused |
| 21 | filing channel | PASS | filing channel: 7 selftests, 0 problems, still empty by others |
| 22 | outreach drafts | PASS | 4 draft(s), clean |
| 23 | roles and permissions | PASS | 9 contributions, 5 roles -> roles-report.md |
| 24 | format lock and schemas | PASS | locks 0 problems; formats ok |
| 25 | tamper and delete drills | PASS | 10 attack cases behaved as claimed |
| 26 | delegation chains | PASS | 7 chains, seven invariants, plus 3 chains written in AIP field names, all declared findings match; the two-page pdf is exactly what the script builds |
| 27 | page links | PASS | "broken": 0, |
| 28 | every python file parses | PASS | parses: tree clean, 17 self-checks (base64 in .py/.json/.md, truncation, non-UTF-8, jsonl per line, undeclared prose, tombstones) |
| 29 | the bench finds its own contradictions | **FAIL** | 10 checks, 5 gaps; 10 check(s), 5 gap(s); 7 problem; self-test 7/7 -- BROKEN audit matches the run: report says PASS, now FAIL; BROKEN report follows the run: report says PASS, now FAIL; BROKEN coverage is honest: report says PASS, now FAIL |
| 30 | evidence survives an edit | PASS | 2 evidence event(s); 0 problem; self-test 11/11 (edited blob, restored blob, retraction, citation after retraction, missing blob, orphan blob) |
| 31 | report keeps the results apart | PASS | 1 report(s) in reports/; 0 problems; self-test 6/6 (GAP under PASS, PASS without hashes, E4 under maintainer, empty limitations, NOT_RUN under GRANTED) |
| 32 | a report can be corrected without erasing it | PASS | 80 event(s) over 1 report(s); 0 problem; self-test 12/12 (silent edit, republish clears it, history kept, reason length, status as result, correction without supersedes, withdrawn exhibit under an ACTIVE report) |
| 33 | audit describes the run | **FAIL** | 6 audit files, commit 2abc4ad, 43 stations; 5 problems, 31/42 stations agree |
| 34 | two machines agree, or someone says why | **FAIL** | 2 run(s), 0 problem(s); self-test 8/8; independent runner rc=1  ] / }, 2 runs, 36 stations, 36 agree, 0 differ |
| 35 | failing is not the same as not being able to test | PASS | 11 states, 10 rules, 13 cases; 0 problem; self-test 14/14 |
| 36 | the capability list is not larger than the evidence | **FAIL** | 13 capabilities, 11 limitations, 1 issues, ceiling E2; 1 problem; self-test 10/12, ceiling E2 from 0 reproduction(s) |
| 37 | a part may not grow without saying what it costs | **FAIL** | 66 modules, 2 core, 38 uncovered, 41 debt; 1 problem; self-test 8/9; BROKEN supply is on disk and in no register entry |
| 38 | an asset may not move without a signature | **FAIL** | 492 files, 4 class(es), 8 core asset(s); 1 problem; self-test 10/11; BROKEN core asset acceptance.py changed since it was frozen; re-sign or restore it |
| 39 | a requirement may not be called done without evidence | PASS | 81 requirements over 10 briefs; 10 accepted; 0 problem; self-test 8/8, 0 unfrozen |
| 40 | a report that cannot be checked without us is not a credential | PASS | VERIFIED; signer self-test 10/10; one edited byte refused; a compromised key refused; a retirement dated later still lets the report stand |
| 41 | a rule may not change without a version and a reason | PASS | rule register, 7 self-checks, one semantics id in checker/register/report, and a moved digest refused |
| 42 | a dependency that is not named is a dependency nobody checked | PASS | 3 named dependenc(ies), 3 known-unpinned, 7 self-checks, a tag ref refused on disk, and no floor in requirements.txt |
| 43 | pinned theory texts | **SKIP** | SKIP: _remote/ is not in this checkout (it is gitignored). Run `python pins_fetch.py --fetch` first: remote-pins.json records a public URL and a sha256 for each text, so this station is runnable anywhere with network. |

36 of 43 stations passed, 1 skipped (local-only inputs), 6 failed.

## What this does not prove

- that a passing station is a good station: most of these check that a script still refuses what it should, not that the design is right;
- that the run is reproducible on another machine: Python version and OS are printed above, and a green run elsewhere is not this run;
- that a skipped station would pass if run: it needs inputs that are not in this checkout;
- that anything here was reviewed by a second person.
