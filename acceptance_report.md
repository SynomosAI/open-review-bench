# Acceptance run 2026-12-07T14:26:49+0800

tested commit `1612eb5c19a2c24d5a25c3786e39d299c2cc1fc7`, tree dirty, run `local-2026-12-07T14:25:27+0800`, python 3.13.18 on win32.

| # | station | status | detail |
|---|---|---|---|
| 1 | environment | PASS | python 3.13.18, cryptography 51.0.1 |
| 2 | probe self-test | PASS | 28 checks |
| 3 | probe four shapes | PASS | 4/4 shapes render with their own header |
| 4 | seats self-test | PASS | 7 checks, 7 items |
| 5 | seats table build | PASS | table built, 9 voice files (rc=0) |
| 6 | gap cards | PASS | 23 cards, 3/11/9 |
| 7 | dossier rebuild + tamper refusal | PASS | core+ops rebuilt twice, byte-identical; tampered record refused |
| 8 | signing self-test | PASS | 4 checks incl. refusal path |
| 9 | records chain | PASS | 6 records, genesis + 5 chained |
| 10 | uc30 fixtures | PASS | 82 fixtures (82 expected rows, 82 report rows), digest_stable 279d5235216ab668 |
| 11 | expectation basis | PASS | 82 of 82 rows bound, selftest 5/5 |
| 12 | reason reach | PASS | 35 of 37 reason codes; 2 keyed, selftest 7/7 |
| 13 | what would make it a pass | PASS | 37 remedies for 37 codes; 0 problems; selftest 5/5 |
| 14 | garbage is refused, not thrown | PASS | 353 inputs (23 junk carriers, 330 field substitutions), 0 escapes, 0 verdicts outside the four; selftest 5/5 |
| 15 | packet provenance | PASS | 8 checks |
| 16 | lifecycle increment | PASS | 174 event(s) over 1 report(s); 0 problem; self-test 12/12 (silent edit, republish clears it, history kept, reason length, status as result, correction without supersedes, withdrawn exhibit under an ACTIVE report) |
| 17 | lifecycle field mutation | PASS | mutation v1 records_sha256=890cccd06f350dd8 blanks=738 moved=506 silent=2 silent_keys=status,supplier / reverse v1 recor |
| 18 | plan import | PASS | import self-test 7 checks |
| 19 | card twins | PASS | 23/23 cards survived their lookalike |
| 20 | interop table | PASS | 12 rows: 3 covered, 6 analogous, 3 absent -> interop-report.md |
| 21 | outside worksheet | PASS | worksheet 12 rows, 7 selftests, example dry-run ok, unfilled form refused |
| 22 | filing channel | PASS | filing channel: 7 selftests, 0 problems, still empty by others |
| 23 | outreach drafts | PASS | 4 draft(s), clean |
| 24 | roles and permissions | PASS | 9 contributions, 5 roles -> roles-report.md |
| 25 | format lock and schemas | PASS | locks 0 problems; formats ok |
| 26 | tamper and delete drills | PASS | 10 attack cases behaved as claimed |
| 27 | delegation chains | PASS | 7 chains, seven invariants, plus 3 chains written in AIP field names, all declared findings match; the two-page pdf is exactly what the script builds |
| 28 | page links | PASS | "broken": 0, |
| 29 | every python file parses | PASS | parses: tree clean, 17 self-checks (base64 in .py/.json/.md, truncation, non-UTF-8, jsonl per line, undeclared prose, tombstones) |
| 30 | the bench finds its own contradictions | **FAIL** | 10 checks, 2 gaps; 10 check(s), 2 gap(s); 4 problem; self-test 7/7 -- BROKEN coverage is honest: report says PASS, now FAIL; BROKEN the gap registry no longer matches the checks; BROKEN self_diagnosis_report.md is stale |
| 31 | evidence survives an edit | PASS | 2 evidence event(s); 0 problem; self-test 11/11 (edited blob, restored blob, retraction, citation after retraction, missing blob, orphan blob) |
| 32 | report keeps the results apart | PASS | 1 report(s) in reports/; 0 problems; self-test 6/6 (GAP under PASS, PASS without hashes, E4 under maintainer, empty limitations, NOT_RUN under GRANTED) |
| 33 | a report can be corrected without erasing it | PASS | 174 event(s) over 1 report(s); 0 problem; self-test 12/12 (silent edit, republish clears it, history kept, reason length, status as result, correction without supersedes, withdrawn exhibit under an ACTIVE report) |
| 34 | audit describes the run | PASS | 6 audit files, commit aa3ce27, 51 stations; 0 problems, 32/50 stations agree |
| 35 | two machines agree, or someone says why | **FAIL** | 2 run(s), 0 problem(s); self-test 8/8; independent runner rc=1  ] / }, 2 runs, 36 stations, 36 agree, 0 differ |
| 36 | failing is not the same as not being able to test | PASS | 11 states, 10 rules, 13 cases; 0 problem; self-test 14/14 |
| 37 | the capability list is not larger than the evidence | PASS | 22 capabilities, 21 limitations, 1 issues, ceiling E2; 0 problem; self-test 12/12, ceiling E2 from 0 reproduction(s) |
| 38 | a part may not grow without saying what it costs | PASS | 72 modules, 2 core, 37 uncovered, 41 debt; 0 problem; self-test 9/9 |
| 39 | an asset may not move without a signature | **FAIL** | 549 files, 4 class(es), 8 core asset(s); 3 problem; self-test 10/11; BROKEN core asset acceptance.py changed since it was frozen; re-sign or restore it / BROKEN core asset requirements/requirements.json changed since it was frozen; re-sign or restore it / BROKEN core asset trust/registry. |
| 40 | a requirement may not be called done without evidence | PASS | 81 requirements over 10 briefs; 10 accepted; 0 problem; self-test 8/8, 0 unfrozen |
| 41 | a report that cannot be checked without us is not a credential | PASS | VERIFIED; signer self-test 10/10; one edited byte refused; a compromised key refused; a retirement dated later still lets the report stand |
| 42 | a rule may not change without a version and a reason | PASS | rule register, 7 self-checks, one semantics id in checker/register/report, and a moved digest refused |
| 43 | a dependency that is not named is a dependency nobody checked | PASS | 3 named dependenc(ies), 3 known-unpinned, 7 self-checks, a tag ref refused on disk, and no floor in requirements.txt |
| 44 | an exit that only its author can rehearse is not an exit | PASS | 8 v2.1 tests answered (4 proven / 3 not testable / 1 refuted, 0 contradictions), 9 self-checks, 59 portable commands, a PROVEN rewrite refused on disk, and a one-word edit to the report failed verification |
| 45 | a shared format is not a shared verdict | PASS | 2 engines on one shape (0 outside, both self and both saying so), 7 + 5 self-checks, a merge with the written reason removed refused, a merge that dropped an engine refused, and the check left merged.json, merged.md and the history byte-identical |
| 46 | a green run is not a valid test | PASS | part B declares 4 layers (ran and completed PROVEN, valid NOT_TESTABLE, credible NOT_REFERENCED), 3 of 10 items measured and 7 UNKNOWN, and refuses a number on an unknown, a measured item with no source, and credibility with 0 receipts |
| 47 | an agent may not author its own legality | PASS | 10 of 10 overreach scenarios refused by the state machine, 8 fixtures, and four broken result files refused on disk; powers separated: false, operator self, receipts 0 |
| 48 | attention is not adoption | PASS | four fake users refused on disk, a raised verdict refused, twelve ledger rules and six survival rules self-tested; verdict partly demonstrated, not sustainable, 1 yes of 8; external users 0, third-party implementations 0, reuse 0 |
| 49 | a claim of being better must run | **FAIL** | on 'two machines agree, or someone says why', which is not passing in the last run (False); sing_its_verdict_row_is_caught": true,
    "findings_are_read_from_the_module": true
  }
}; dropped=True; invented=True; notpassing=True |
| 50 | a module is where its record says | PASS | 72 entries, 35 STABLE and 37 EXPERIMENTAL, and three broken records were refused on disk; 6 of 6 fixtures refused |
| 51 | a report must name the commit it ran on | **FAIL** | irtiness_disagrees_with_the_report_beside_it refused
7 of 7 refusals, and 2 of 2 agreements accepted; 51 station(s) on c331e3ff25a8, tree dirty, run local-2026-12-07T14:12:42+0800; 0 problem(s); sha=True; dirty=True; word=True |

46 of 51 stations passed.

## What this does not prove

- that a passing station is a good station: most of these check that a script still refuses what it should, not that the design is right;
- that the run is reproducible on another machine: Python version and OS are printed above, and a green run elsewhere is not this run;
- that a skipped station would pass if run: it needs inputs that are not in this checkout;
- that anything here was reviewed by a second person.
