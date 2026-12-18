# Acceptance run 2026-12-18T12:04:11+0800

tested commit `470fcacc51ebf5a6af955fd2cd74495499c16dd8`, tree dirty, run `local-2026-12-18T11:54:54+0800`, python 3.12.11 on linux.

plan `sha256:1c927f288cd7c8cf`, rules `rules-360849be`, environment `env-ac4aadbf`.

| # | id | station | status | detail |
|---|---|---|---|---|
| 1 | `st-c6e454` | environment | PASS | python 3.12.11, cryptography 51.0.1, asn1crypto 1.5.1 |
| 2 | `st-990201` | probe self-test | PASS | 28 checks |
| 3 | `st-a79c73` | probe four shapes | PASS | 4/4 shapes render with their own header |
| 4 | `st-8bbb62` | seats self-test | PASS | 7 checks, 7 items |
| 5 | `st-c391c6` | seats table build | PASS | table built, 9 voice files (rc=0) |
| 6 | `st-5c765d` | gap cards | PASS | 23 cards, 3/11/9 |
| 7 | `st-7b2e27` | dossier rebuild + tamper refusal | PASS | core+ops rebuilt twice, byte-identical; tampered record refused |
| 8 | `st-b096f3` | signing self-test | PASS | 4 checks incl. refusal path |
| 9 | `st-946983` | records chain | PASS | 7 records, genesis + 6 chained |
| 10 | `st-a705e8` | uc30 fixtures | PASS | 82 fixtures (82 expected rows, 82 report rows), digest_stable 279d5235216ab668 |
| 11 | `st-b31277` | expectation basis | PASS | 82 of 82 rows bound, selftest 5/5 |
| 12 | `st-d71f44` | reason reach | PASS | 35 of 37 reason codes; 2 keyed, selftest 7/7 |
| 13 | `st-11df5b` | what would make it a pass | PASS | 37 remedies for 37 codes; 0 problems; selftest 5/5 |
| 14 | `st-0056db` | garbage is refused, not thrown | PASS | 353 inputs (23 junk carriers, 330 field substitutions), 0 escapes, 0 verdicts outside the four; selftest 5/5 |
| 15 | `st-3ed506` | packet provenance | PASS | 8 checks |
| 16 | `st-521dd3` | lifecycle increment | PASS | 320 event(s) over 1 report(s); 0 problem; self-test 12/12 (silent edit, republish clears it, history kept, reason length, status as result, correction without supersedes, withdrawn exhibit under an ACTIVE report) |
| 17 | `st-2756c0` | lifecycle field mutation | PASS | mutation v1 records_sha256=890cccd06f350dd8 blanks=738 moved=506 silent=2 silent_keys=status,supplier / reverse v1 recor |
| 18 | `st-8cb322` | plan import | PASS | import self-test 7 checks |
| 19 | `st-56d91f` | card twins | PASS | 23/23 cards survived their lookalike |
| 20 | `st-d447d6` | interop table | PASS | 12 rows: 3 covered, 6 analogous, 3 absent -> interop-report.md |
| 21 | `st-381cbf` | outside worksheet | PASS | worksheet 12 rows, 7 selftests, example dry-run ok, unfilled form refused |
| 22 | `st-31a6c7` | filing channel | PASS | filing channel: 7 selftests, 0 problems, still empty by others |
| 23 | `st-f75b2d` | outreach drafts | PASS | 4 draft(s), clean |
| 24 | `st-4a7e2e` | roles and permissions | PASS | 9 contributions, 5 roles -> roles-report.md |
| 25 | `st-ed8dc7` | format lock and schemas | PASS | locks 0 problems; formats ok |
| 26 | `st-f81448` | tamper and delete drills | PASS | 10 attack cases behaved as claimed |
| 27 | `st-b68fe1` | delegation chains | PASS | 7 chains, seven invariants, plus 3 chains written in AIP field names, all declared findings match; the two-page pdf is exactly what the script builds |
| 28 | `st-476d3f` | page links | PASS | "broken": 0, |
| 29 | `st-f569a3` | every python file parses | PASS | parses: tree clean, 17 self-checks (base64 in .py/.json/.md, truncation, non-UTF-8, jsonl per line, undeclared prose, tombstones) |
| 30 | `st-935533` | the bench finds its own contradictions | PASS | 10 checks, 3 gaps; 10 check(s), 3 gap(s); 0 problem; self-test 19/19 |
| 31 | `st-410127` | evidence survives an edit | PASS | 2 evidence event(s); 0 problem; self-test 11/11 (edited blob, restored blob, retraction, citation after retraction, missing blob, orphan blob) |
| 32 | `st-ffda5b` | report keeps the results apart | PASS | 1 report(s) in reports/; 0 problems; self-test 9/9 (GAP under PASS, PASS without hashes, E4 under maintainer, empty limitations, NOT_RUN under GRANTED, the census commit offered as the measured one, no census_commit at all, a run the acceptance report never produced) |
| 33 | `st-0654b9` | a report can be corrected without erasing it | PASS | 320 event(s) over 1 report(s); 0 problem; self-test 12/12 (silent edit, republish clears it, history kept, reason length, status as result, correction without supersedes, withdrawn exhibit under an ACTIVE report) |
| 34 | `st-b7e103` | audit describes the run | PASS | 6 audit files, commit 89b87fd, 74 stations; 0 problems, 32/73 stations agree |
| 35 | `st-75ec34` | two machines agree, or someone says why | **FAIL** | 2 run(s), 0 problem(s); self-test 8/8; independent runner rc=1  ] / }, 2 runs, 36 stations, 36 agree, 0 differ |
| 36 | `st-77d5f2` | failing is not the same as not being able to test | PASS | 11 states, 10 rules, 13 cases; 0 problem; self-test 14/14 |
| 37 | `st-018ab7` | the capability list is not larger than the evidence | **FAIL** | 22 capabilities, 21 limitations, 1 issues, ceiling E2; 3 problem; self-test 10/12, ceiling E2 from 0 reproduction(s) |
| 38 | `st-9ba000` | a part may not grow without saying what it costs | **FAIL** | 130 modules, 12 core, 75 uncovered, 86 debt; 2 problem; self-test 8/9; BROKEN checkers is on disk and in no register entry / BROKEN GAP-928C92 is an open diagnosis gap and is not in the debt register |
| 39 | `st-f38411` | an asset may not move without a signature | PASS | 822 files, 4 class(es), 8 core asset(s); 0 problem; self-test 13/13 |
| 40 | `st-e67a9c` | a requirement may not be called done without evidence | PASS | 81 requirements over 10 briefs; 10 accepted; 0 problem; self-test 8/8, 0 unfrozen |
| 41 | `st-0608e3` | a report that cannot be checked without us is not a credential | PASS | VERIFIED; signer self-test 10/10; one edited byte refused; a compromised key refused; a retirement dated later still lets the report stand |
| 42 | `st-1f1ebf` | a rule may not change without a version and a reason | PASS | rule register, 7 self-checks, one semantics id in checker/register/report, and a moved digest refused |
| 43 | `st-7194bf` | a dependency that is not named is a dependency nobody checked | PASS | 3 named dependenc(ies), 3 known-unpinned, 7 self-checks, a tag ref refused on disk, no floor in requirements.txt, and 5 workflow(s) with no untrusted expression in a run block, no writing token without a written reason and no push without a write-back note |
| 44 | `st-a62198` | an exit that only its author can rehearse is not an exit | **FAIL** | TimeoutExpired: Command '['/opt/python3.12/bin/python3', 'exit/exit_test.py', '--check']' timed out after 180 seconds |
| 45 | `st-26d859` | a shared format is not a shared verdict | PASS | 2 engines on one shape (0 outside, both self and both saying so), 7 + 13 self-checks, a merge with the written reason removed refused, a merge that dropped an engine refused, an explanation with two possible subjects not moved to whichever came first, and the check left merged.json, merged.md and the history byte-identical |
| 46 | `st-a1be44` | a green run is not a valid test | PASS | part B declares 4 layers (ran and completed PROVEN, valid NOT_TESTABLE, credible NOT_REFERENCED), 3 of 10 items measured and 7 UNKNOWN, and refuses a number on an unknown, a measured item with no source, and credibility with 0 receipts |
| 47 | `st-aad411` | an agent may not author its own legality | PASS | 10 of 10 overreach scenarios refused by the state machine, 8 fixtures, and four broken result files refused on disk; powers separated: false, operator self, receipts 0 |
| 48 | `st-95281d` | attention is not adoption | PASS | four fake users refused on disk, a raised verdict refused, twelve ledger rules and six survival rules self-tested; verdict partly demonstrated, not sustainable, 1 yes of 8; external users 0, third-party implementations 0, reuse 0 |
| 49 | `st-b8b786` | a claim of being better must run | **FAIL** | on 'two machines agree, or someone says why', which is not passing in the last run (False); sing_its_verdict_row_is_caught": true,
    "findings_are_read_from_the_module": true
  }
}; dropped=True; invented=True; notpassing=True |
| 50 | `st-ea8b87` | a module is where its record says | PASS | 130 entries, 35 STABLE and 95 EXPERIMENTAL, and three broken records were refused on disk; 6 of 6 fixtures refused |
| 51 | `st-512acf` | a report must name the commit it ran on | PASS | the report names 470fcacc51eb, tree dirty, run local-2026-12-18T11:18:40+0800, judged against a checkout; five status words, five broken copies and a plan that does not describe its stations refused |
| 52 | `st-e5a069` | the evidence a run stands on is one hashable list | PASS | 30 files (9 input, 19 output, 2 log) hashed as one list, the list hashed in turn; a dropped row and a manifest about another plan refused on disk; 7 cases in the selftest; the tree's own manifest is compared to the tree before the battery, not after it, because the battery rewrites what it lists |
| 53 | `st-62ae0e` | a report does not become reviewed by being written | PASS | 42 step(s) on file, the report at verified; a jump to reviewed, a verified mark with no evidence and a review signed by an agent all refused on disk; 11 cases in the selftest |
| 54 | `st-5b771c` | a claim is only as strong as the receipt it names | PASS | 6 claim(s), 2 refused, 22 receipt(s); 0 problem(s); a claim above E2 with no receipt, a hand-written count that disagrees with the file, a receipt signed by an agent and a receipt no claim points at all refused on disk; 16 cases in the selftest |
| 55 | `st-0da4cd` | a deletion is a record, not an absence | PASS | 4 on the floor, 0 tombstone(s), 0 retraction(s); 0 problem(s); a floor file buried, a tombstone with no authorising decision, one signed by a workflow and a published path gone with nothing said all refused on disk; 20 cases in the selftest |
| 56 | `st-5b3a3b` | a period nobody checks is a sentence | PASS | 16 class(es), 0 renewal(s); every file in the tree is covered; 0 problem(s); the floor on a clock, a class with no basis, a policy that leaves files undecided and a class that came due all refused on disk; 18 cases in the selftest |
| 57 | `st-5e82d3` | a local rule may tighten the core, never loosen it | **FAIL** | th no sentence saying why is refused
  FAIL the core in this tree passes its own probes
13/14 checks; core rule core.report.names_commit is not true of this tree: binding.workflow = None
1 problem(s); loosen=True; short=True; source=True; scope=True; control=False |
| 58 | `st-476533` | a redaction is a record, not an absence | PASS | 0 record(s), 0 problem(s); a marker still present, a hash that matches nothing, a signature over the old bytes, a kept list missing the reason, a citation not in this tree and a redacted report all refused on disk, and the control accepted; 12 cases in the selftest |
| 59 | `st-976b7b` | a mapping says which clause, never that we comply | PASS | 1 mapping(s), 0 problem(s); no version, a pin that is not the quote's digest, a rule we do not have, 'complies', 'satisfies', no basis, no clause, no day and the same clause twice all refused on disk, and both controls accepted; 13 cases in the selftest |
| 60 | `st-32c25b` | a dispute keeps the bytes and the rule that judged them | PASS | 0 dispute(s), 0 problem(s); no evidence, evidence that moved, evidence not in the tree, a rule the register does not have, a stale digest with no day and with the wrong day, a claim too short, no day, an answer that says 'deleted', a report digest that is not the report, a missing signature and the same claim twice all refused on disk, and both controls accepted; 14 cases in the selftest |
| 61 | `st-e4794b` | a verifier is a person, and not the author | PASS | 0 verification(s), 0 problem(s); a report whose bytes moved, an unpublished key, a signature over other words, no affiliation, no name, a verdict outside the three, no day, a scope too short and the same key twice all refused on disk, and one control accepted; the key that signs reports is refused by fingerprint inside the selftest; 12 cases |
| 62 | `st-0a53e4` | a plain note becomes a dispute, and the rules do not move | PASS | 10/10 checks; a note with no row, an unknown rule, a file that is not in the tree, no report beside a signature and a claim too short all refused before anything is written; an answer saying 'deleted' refused; one note converted with its digests filled in; the shipped template still holds its placeholders and writes nothing; 10 cases |
| 63 | `st-daab4b` | the report body speaks a second language and carries the same facts | PASS | 9 self-test cases; the page in the tree agrees with the JSON on all 74 stations; a dropped station, an invented one, a flipped result, a digest in no field and a page that does not say which document wins are each refused by name |
| 64 | `st-7311aa` | a report names who issued it, and says nobody checked that | PASS | 13 self-test cases; the declaration in the tree agrees with the report; a blank name, a name that could be a person, a basis other than self-declared, a statement that does not admit it, an accredited word with no receipt, a registration number with no registry and a report that disagrees with the register are each refused by name |
| 65 | `st-99593c` | a dataset somebody else can load, and a card that says what it cannot prove | PASS | 13 self-test cases; the tables in the tree pass their own check; a sixth status word, a dropped row, a stale hash, a renamed column, a manifest with no commit, a drifting count, a card without its limits section, a card that claims a use and a receipt with no entry are each refused by name |
| 66 | `st-4e6c11` | a claim of two institutions needs two of them | PASS | 0 seats in the register and --status says so in one line; the maintainer key filed as a seat, one key filed twice, a seat that ran nothing, a seat with no jurisdiction, a seat with no scope, the maintainer under a second hat, VERIFIED with no receipt and a register that claims two institutions while holding one are each refused by name; two distinct institutions pass; selftest 13/13 |
| 67 | `st-b29fea` | nothing crosses a border unless somebody wrote it down | PASS | 14 rows over 18 scanned sites, 10 cross a border, 3 into a country nobody here can name, 1 loopback; an undeclared site, a row with no site, a site claimed twice, a site not in the tree, a destination with no country, an unknown country with no reason, a border typed instead of computed, a conclusion in the basis, a read row whose site can write, a write row with no log and a register with no source jurisdiction are each refused by name; an unknown country with a written reason passes; selftest 15/15 |
| 68 | `st-660dca` | a citation is a claim with a time on it | **FAIL** | tree_passes=False; status_names_anchor=True; no_title=True; no_author=True; half_author=True; no_version=True; no_date=True; wrong_licence=True; no_commit=True; other_commit=True; how_without_digest=True; how_without_version=True; doi_without_registration=True; moved_report=True; anchor_gone=True; unrendered=True; selftest=False; pages_already_agreed=True |
| 69 | `st-d71e92` | a timestamp nobody walked is a claim about cryptography | **FAIL** | refusals missing: tree_passes, selftest_passes; the walk ends at DigiCertTrustedRootG4.crt (552f7bdcf1a7), the signer is CN=DigiCert SHA256 RSA4096 Timestamp Respond, the EKU is 1.3.6.1.5.5.7.3.8 only; 9 of 11 doctored inputs refused by name; selftest 9/9 |
| 70 | `st-46c7fb` | one entry can be proved to a stranger who does not hold the ledger | PASS | 2 checkpoint(s), root 245b8fa8e8d53e7a, 7 ledger entries; merkle self-test 0, checkpoint self-test 0, chain 0 problem; every doctored proof and checkpoint refused by name |
| 71 | `st-83b4d2` | the order the derived files are rendered in is written down, not remembered | **FAIL** | a step disagrees with the tree: not run: trust, ip, dataset, engines, merge, quality, number_check, loop, explain, reread, recompute, dispute, manifest -- the plan stops at the first disagreement |
| 72 | `st-70f9be` | an age can be recomputed, and the count it cannot reach is printed | PASS | self-test 21/21; verdict PARTIAL on a record of 5, count declared out of reach; a copy with its digests replaced was refused |
| 73 | `st-a625b0` | a run's report can be carried into the tree, and a shorter one cannot | PASS | self-test 23/23; a log without its markdown half is refused by name; a report answering fewer stations than this tree asks is refused in those words; a report with one station that did not pass is refused and that station is named; a report naming rules its commit does not hash to is refused |
| 74 | `st-9bf846` | pinned theory texts | **SKIP** | SKIP: _remote/ is not in this checkout (it is gitignored). Run `python pins_fetch.py --fetch` first: remote-pins.json records a public URL and a sha256 for each text, so this station is runnable anywhere with network. |

64 of 74 stations passed, 1 skipped (local-only inputs), 9 failed.

## What this does not prove

- that a passing station is a good station: most of these check that a script still refuses what it should, not that the design is right;
- that the run is reproducible on another machine: the fingerprint above names this one, and an equal fingerprint elsewhere would be a coincidence of strings rather than a re-run;
- that a skipped station would pass if run: it needs inputs that are not in this checkout;
- that anything here was reviewed by a second person.
