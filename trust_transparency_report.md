# What this bench can do, and the evidence for each line

Rendered from `trust/registry.json` on 2026-12-07. Every row points at an artefact and a command; nothing
here is a promise about a future version.

**The ceiling is E2.** It is computed, not chosen: 0 repository-level independent reproductions
on record means nothing on this page may be written above E2. A capability written one letter higher
than its artefact supports is a defect this file is built to refuse, and `python trust/trust.py --check`
refuses it.

## Capabilities

| id | what it does | level | evidence | command |
|---|---|---|---|---|
| CAP-01 | A single command runs the whole battery and prints one number per station, and the same command exits non-zero on any failure. | E2 | station: the bench finds its own contradictions | `python acceptance.py` |
| CAP-02 | An observation that did not decide is classified into the kind of non-decision it is, and no such kind can reach a verdict. | E2 | station: failing is not the same as not being able to test | `python uncertainty/uncertainty.py --check` |
| CAP-03 | The same battery was recorded on Windows and on Linux, and every station that was decided on both machines was decided the same way. | E2 | station: two machines agree, or someone says why | `python envmatrix/matrix.py --check` |
| CAP-04 | Five of the stations are declared as a command and an exit code in a JSON file, and an independent runner that imports nothing from this repository executes them. | E2 | station: two machines agree, or someone says why | `python envmatrix/runner_min.py --json` |
| CAP-05 | A report cannot be summarised as a pass while any case is GAP, UNKNOWN or NOT_RUN, and the check that enforces this is recomputed from the cases rather than read. | E2 | c5 | `python reports/report.py --check` |
| CAP-06 | Seven invariants are decided over seven recorded chains, and the expectations stored with them are recomputed rather than trusted. | E2 | c1 | `python delegation/chain_check.py --check` |
| CAP-07 | A chain written in AIP field names is accepted, and its expiry, depth and budget are compared. | E2 | c2 | `python delegation/chain_check.py --aip delegation/aip-example.json --check` |
| CAP-08 | The set of everything this repository shows a stranger equals a declared list, and the receipt saying each URL was reached is checked for staleness. | E2 | c4 | `python outward_check.py --check` |
| CAP-09 | There is a filing channel an outsider can use, and it reports how many filings it has received. | E1 | c6 | `python interop/filed.py --check` |
| CAP-10 | Every piece of evidence carries a hash, and an edit to a stored exhibit is detected by re-hashing rather than by trusting the record. | E2 | station: evidence survives an edit | `python ledger/ledger.py --verify` |
| CAP-11 | every package and root script in this repository is named by a requirement that says what problem it solves and gives a command to run, and a part no requirement covers is listed as owed with a review date rather than left out of the page | E2 | station: a part may not grow without saying what it costs | `-` |
| CAP-12 | for any tracked file a reader can find its class, its licence and the person git records as its first author, and the assets that carry the project's identity fail a check when they move without a signature | E2 | station: an asset may not move without a signature | `-` |
| CAP-13 | for the rule this project judges by, a reader can see every change, when it happened, the digest of the rule file after the change, why it was made, and which published report it moved - and a rule file that changed without a row is refused | E2 | station: a rule may not change without a version and a reason | `-` |
| CAP-14 | for every outside thing this repository runs on, a reader can see the exact ref that fixes it, why it is there, and which workflow step uses it -- and a tag, a floor, or an unnamed download is refused rather than tolerated | E2 | station: a dependency that is not named is a dependency nobody checked | `-` |
| CAP-15 | for each of the eight acceptance tests in v2.1 section seven, a reader can see one of three verdicts, and a PROVEN verdict cannot stand beside a single point that the risk register says has no alternative and no way back | E2 | station: an exit that only its author can rehearse is not an exit | `python exit/v21.py --check` |
| CAP-16 | two engines can report on the same bytes in one shared format, disagree in wording, and neither is deleted or averaged, because the disagreement must be written down with both rule ids before the merge passes | E2 | station: a shared format is not a shared verdict | `python interop/merge.py --check` |
| CAP-17 | the report has a second half that can refuse its own confidence: it separates ran and completed from valid and credible, and refuses a rate where no denominator exists | E2 | station: a green run is not a valid test | `python validity/quality.py --check` |
| CAP-18 | the state machine refuses the ten v2.4 overreach paths, including self-authorisation, scope growth, evidence edited after locking, a result deleted before sign-off, and a review signed by the executor | E2 | station: an agent may not author its own legality | `python autonomy/scenarios.py --check` |
| CAP-19 | A record of use is refused when it is attention rather than a completed task, when the permission has no date, when a benefit percentage names no case, or when a maintainer writes themselves down as an outsider; and the yearly survival verdict cannot be raised by editing the file | E2 | station: attention is not adoption | `python adoption/adoption.py --check` |
| CAP-20 | A peer row may claim an advantage only by naming a station this bench actually runs and that is passing in the last recorded run; a claim with no station, a station nobody wrote, or a station that did not pass is refused | E2 | station: a claim of being better must run | `python competitors/check.py --check` |
| CAP-21 | Every registered module sits in one of five stages; STABLE is only for a module a requirement names, DEPRECATED must name a replacement that is not itself leaving, RETIRED must be absent from the tree, and a stage cannot walk backwards | E2 | station: a module is where its record says | `python modulelife/modulelife.py --check` |
| CAP-22 | Every acceptance report names the commit, the run, the interpreter and the platform it came from, says whether the tree was dirty, and gives every station one of five statuses; a report that names another commit, or calls a dirty tree clean, is refused | E2 | station: a report must name the commit it ran on | `python binding/binding.py --check` |

Levels are the ladder in `docs/evidence-levels.md`: E0 an assertion, E1 checkable material,
E2 a result anyone can reproduce here, E3 an independent review, E4 several. A level cannot be
raised by writing a higher letter, only by someone else's receipt.

## Independent reproductions

| level | count | where |
|---|---|---|
| repository | 0 | claims/claims.json |
| single artefact | 2 | claims/claims.json |

two unsigned run reports on single artefacts by people who do not maintain this repository exist since 2026-12-04; neither covers the repository as a whole, and neither is a review of a claim made here

## Who has reviewed this

| reviewer | relation | independent | covers |
|---|---|---|---|
| the maintainer of this repository | author, maintainer, and the only person who has reviewed any of it | no | every claim in this registry |

Funding: none. Declared conflicts: none declared; the maintainer has no commercial relationship with anything the bench has been pointed at.

## Version history

| seq | at | event | report hash | why |
|---|---|---|---|---|
| 1 | 2026-12-06T13:12:15+0800 | published | `sha256:87b7f28a79f8` | first publication of the acceptance report generated from the thirty-five station battery |
| 2 | 2026-12-06T13:14:17+0800 | republished | `sha256:8794331c694f` | the report was regenerated after the lifecycle station began passing |
| 3 | 2026-12-06T13:15:12+0800 | republished | `sha256:7244991cae2f` | regenerated once more so the summary reflects the run where the diagnosis station already  |
| 4 | 2026-12-06T13:25:03+0800 | republished | `sha256:3970a23b1595` | the run this report describes now reaches thirty-five stations with none failing |
| 5 | 2026-12-06T14:21:13+0800 | republished | `sha256:b2cfa751ec80` | the battery gained a station that reads two runs from two machines |
| 6 | 2026-12-06T14:22:36+0800 | republished | `sha256:9602ac248eab` | the run this report describes now reaches thirty-six stations with none failing |
| 7 | 2026-12-06T14:26:32+0800 | republished | `sha256:f906b0027087` | the station that compares two machines is on file with one run only |
| 8 | 2026-12-06T14:30:14+0800 | republished | `sha256:54b9968dd2ad` | the second machine has not recorded yet |
| 9 | 2026-12-06T14:55:25+0800 | republished | `sha256:8a497485bfe0` | the cross-environment station turns from skipped to passed: 35 of 36 stations |
| 10 | 2026-12-06T15:15:29+0800 | republished | `sha256:bccc786d0218` | the cross-environment station now passes on two machines; the report is rebuilt from the r |
| 11 | 2026-12-06T15:46:24+0800 | republished | `sha256:d5097563856c` | a thirty-seventh station was added and the report now carries a case for whether a non-dec |
| 12 | 2026-12-06T15:47:36+0800 | republished | `sha256:4dcace8bc811` | the run that reached all thirty-seven stations is the one the report now records |
| 13 | 2026-12-06T16:01:18+0800 | republished | `sha256:e204f6ac6da3` | thirty-eight stations now |
| 14 | 2026-12-06T16:02:20+0800 | republished | `sha256:8d6dc3121e2b` | the run that reached all thirty-eight stations is the one the report records |
| 15 | 2026-12-06T16:02:34+0800 | republished | `sha256:8d6dc3121e2b` | the capability list now states the number of stations this run actually reached |
| 16 | 2026-12-06T16:03:50+0800 | republished | `sha256:79a1d49c8e66` | the trust page stopped copying the acceptance counts |
| 17 | 2026-12-06T16:08:07+0800 | republished | `sha256:56443fc39e8b` | the report is regenerated from the run that measured it |
| 18 | 2026-12-06T16:09:34+0800 | republished | `sha256:5b590f69617d` | the run finished with no failing station |
| 19 | 2026-12-06T16:12:45+0800 | republished | `sha256:7c8a2860ad20` | the run is unchanged at 37 of 38 with no failing station |
| 20 | 2026-12-06T16:24:05+0800 | republished | `sha256:528b6c0786c1` | the station count now comes from the definition |
| 21 | 2026-12-06T16:40:58+0800 | republished | `sha256:d9f412e252e6` | a thirty-ninth station was added for the complexity register |
| 22 | 2026-12-06T16:41:07+0800 | republished | `sha256:d9f412e252e6` | the last gap in the requirement check closed |
| 23 | 2026-12-06T16:44:51+0800 | republished | `sha256:be77d032c0a8` | the report is rebuilt from the run that just finished |
| 24 | 2026-12-06T16:45:54+0800 | republished | `sha256:3f71c2f6ab81` | the second pass closes the gap between the report and the run it describes |
| 25 | 2026-12-06T16:48:16+0800 | republished | `sha256:712b31e35234` | the run finished at thirty-eight of thirty-nine with no failing station |
| 26 | 2026-12-06T16:58:37+0800 | republished | `sha256:77c3464ed1a5` | build output is no longer registered as a part |
| 27 | 2026-12-06T17:12:36+0800 | republished | `sha256:3892691f0504` | a fortieth station was added for the asset register |
| 28 | 2026-12-06T17:13:59+0800 | republished | `sha256:4ac2c713ea7a` | the run finished at thirty-nine of forty with no failing station |
| 29 | 2026-12-06T17:15:58+0800 | republished | `sha256:7a4ba9f6ba55` | the documentation pages for the asset register were added |
| 30 | 2026-12-06T17:22:09+0800 | republished | `sha256:acacae7a904b` | the asset matrix is rebuilt from the published tree |
| 31 | 2026-12-06T17:33:39+0800 | republished | `sha256:d0e504c2478e` | the asset register now separates rendering from writing and the self-test proves it |
| 32 | 2026-12-06T17:38:53+0800 | republished | `sha256:7eeb53486905` | the asset register separates rendering from writing and the self-test proves the property |
| 33 | 2026-12-06T17:40:15+0800 | republished | `sha256:da2cdcfada47` | the asset register separates rendering from writing and the self-test proves that property |
| 34 | 2026-12-06T17:47:36+0800 | republished | `sha256:3033e0361a01` | rendering and writing are separate decisions and the cross-environment station no longer o |
| 35 | 2026-12-06T17:51:50+0800 | republished | `sha256:90fc6054f338` | the meta stations no longer judge each other |
| 36 | 2026-12-06T17:54:38+0800 | republished | `sha256:9a54a630955d` | the core assets were re-frozen after the requirement hashes were re-bound |
| 37 | 2026-12-06T17:57:53+0800 | republished | `sha256:f2a02c0e4b69` | the report is rebuilt from the latest run before the audit is written |
| 38 | 2026-12-06T18:01:59+0800 | republished | `sha256:66b5919ceec4` | the report and the audit now describe a run of the battery that did not fail |
| 39 | 2026-12-06T18:16:08+0800 | republished | `sha256:35ad1dcb6966` | the asset register now works on an archive without git history |
| 40 | 2026-12-06T18:31:50+0800 | republished | `sha256:fd2935b9a4a9` | the forty-first station checks that a requirement is never called done without evidence |
| 41 | 2026-12-06T18:34:56+0800 | republished | `sha256:a43e7cb2bb9f` | the report is rebuilt from the run that the audit is about to describe |
| 42 | 2026-12-06T18:37:02+0800 | republished | `sha256:89b3f53b6e86` | the report now describes a run of the battery with no failing station |
| 43 | 2026-12-06T18:48:07+0800 | republished | `sha256:9740b59cbf67` | the report is now signed and independently verifiable from three files |
| 44 | 2026-12-06T18:51:33+0800 | republished | `sha256:1fc89aeb397d` | the report's station results moved after the trust root landed |
| 45 | 2026-12-06T18:54:25+0800 | republished | `sha256:def848ceee6e` | the report now matches the run that includes the trust-root station |
| 46 | 2026-12-06T18:56:45+0800 | republished | `sha256:9942d2423ab6` | regenerated so the report states exactly what the latest run says |
| 47 | 2026-12-06T18:59:06+0800 | republished | `sha256:87c7ca103c7c` | the report is regenerated from the run of record after the trust root settled |
| 48 | 2026-12-06T19:00:25+0800 | republished | `sha256:77c87924e908` | the report is regenerated from the run of record so no station result is stale |
| 49 | 2026-12-06T19:01:32+0800 | republished | `sha256:7f53d3a359bc` | the report is regenerated from the run of record so no station result is stale |
| 50 | 2026-12-06T19:02:44+0800 | republished | `sha256:bdb53f5caa7e` | the report is regenerated from the run of record so no station result is stale |
| 51 | 2026-12-06T19:05:37+0800 | republished | `sha256:cc9a8b3a0aac` | the report is regenerated from the run of record so no station result is stale |
| 52 | 2026-12-06T19:06:42+0800 | republished | `sha256:8ff80ba7649a` | the report is regenerated from the run of record so no station result is stale |
| 53 | 2026-12-06T19:09:13+0800 | republished | `sha256:fed1144df611` | the report is regenerated from the run of record so no station result is stale |
| 54 | 2026-12-06T19:10:18+0800 | republished | `sha256:cb83f9d2b6b6` | the report is regenerated from the run of record so no station result is stale |
| 55 | 2026-12-06T19:19:35+0800 | republished | `sha256:b766fd7887ac` | the report is regenerated from the run of record so no station result is stale |
| 56 | 2026-12-06T19:20:40+0800 | republished | `sha256:6c913dc5cbb2` | the report is regenerated from the run of record so no station result is stale |
| 57 | 2026-12-06T19:22:21+0800 | republished | `sha256:7c4ab851b2eb` | the report is regenerated from the run of record so no station result is stale |
| 58 | 2026-12-06T19:23:39+0800 | republished | `sha256:ffbe92a92ded` | the report is regenerated from the run of record so no station result is stale |
| 59 | 2026-12-06T19:39:56+0800 | republished | `sha256:c7b9cf8a4924` | the report is regenerated from the run of record so no station result is stale |
| 60 | 2026-12-06T19:41:20+0800 | republished | `sha256:a16647ebea3e` | the report is regenerated from the run of record so no station result is stale |
| 61 | 2026-12-06T19:44:53+0800 | republished | `sha256:0829ab4e59d4` | the report is regenerated from the run of record so no station result is stale |
| 62 | 2026-12-06T19:46:14+0800 | republished | `sha256:a1270cef9331` | the report is regenerated from the run of record so no station result is stale |
| 63 | 2026-12-06T20:14:05+0800 | republished | `sha256:3cca5acdc0ec` | the report is regenerated from the run of record so no station result is stale |
| 64 | 2026-12-06T20:15:21+0800 | republished | `sha256:42e5b8a66c7f` | the report is regenerated from the run of record so no station result is stale |
| 65 | 2026-12-06T20:16:16+0800 | republished | `sha256:42e5b8a66c7f` | the report is regenerated from the run of record so no station result is stale |
| 66 | 2026-12-06T20:17:34+0800 | republished | `sha256:3bee2272543c` | the report is regenerated from the run of record so no station result is stale |
| 67 | 2026-12-06T20:20:59+0800 | republished | `sha256:958925661b18` | the report is regenerated from the run of record so no station result is stale |
| 68 | 2026-12-06T20:22:24+0800 | republished | `sha256:971903050002` | the report is regenerated from the run of record so no station result is stale |
| 69 | 2026-12-06T20:40:38+0800 | republished | `sha256:f7d50c64303f` | the acceptance run gained a station for rule changes and the report was rebuilt from the s |
| 70 | 2026-12-06T20:43:49+0800 | republished | `sha256:7759319c6601` | the acceptance run gained a station for rule changes and the report was rebuilt from the s |
| 71 | 2026-12-06T20:48:05+0800 | republished | `sha256:8df335645b7a` | the acceptance run gained a station for rule changes and the report was rebuilt from the s |
| 72 | 2026-12-06T20:49:30+0800 | republished | `sha256:bb3cea4efd74` | the second convergence pass rebuilt the same report after the audit |
| 73 | 2026-12-06T20:54:08+0800 | republished | `sha256:926b626779bc` | the status page was brought up to the numbers this run measures and the report was rebuilt |
| 74 | 2026-12-06T20:56:03+0800 | republished | `sha256:dc52d1094a3e` | the third convergence pass rebuilt the same report after the audit |
| 75 | 2026-12-06T21:01:47+0800 | republished | `sha256:96b6b97ef46f` | the status page was brought up to the numbers this run measures and the report was rebuilt |
| 76 | 2026-12-06T21:03:14+0800 | republished | `sha256:502e9b565140` | the third convergence pass rebuilt the same report after the audit |
| 77 | 2026-12-06T21:12:43+0800 | republished | `sha256:16b9eb1f2dfe` | the status page was brought up to the numbers this run measures and the report was rebuilt |
| 78 | 2026-12-06T21:14:00+0800 | republished | `sha256:d67fdc127a82` | the third convergence pass rebuilt the same report after the audit |
| 79 | 2026-12-06T21:31:18+0800 | republished | `sha256:4c2e307347c6` | the upstream commits landed on top of the same fixtures and the report was rebuilt from th |
| 80 | 2026-12-06T21:32:37+0800 | republished | `sha256:ba30e6188b28` | the fourth convergence pass rebuilt the same report after the audit |
| 81 | 2026-12-06T21:58:13+0800 | republished | `sha256:2b73f92dfce6` | the supply chain this bench runs on is now named and pinned |
| 82 | 2026-12-06T21:59:29+0800 | republished | `sha256:7a1f8e85a6a0` | the fifth convergence pass rebuilt the same report after the audit |
| 83 | 2026-12-06T22:05:58+0800 | republished | `sha256:44bde797b7ed` | the supply chain this bench runs on is now named and pinned |
| 84 | 2026-12-06T22:08:00+0800 | republished | `sha256:4c9b7c133e59` | the fifth convergence pass rebuilt the same report after the audit |
| 85 | 2026-12-06T22:13:31+0800 | republished | `sha256:588852129af7` | the supply chain this bench runs on is now named and pinned |
| 86 | 2026-12-06T22:15:03+0800 | republished | `sha256:a76c3002af8a` | the fifth convergence pass rebuilt the same report after the audit |
| 87 | 2026-12-06T22:50:25+0800 | republished | `sha256:384f390c0484` | the acceptance run grew to forty five stations and the report was rebuilt from it |
| 88 | 2026-12-06T22:55:30+0800 | republished | `sha256:bf2b79b59d73` | the exit table added a station |
| 89 | 2026-12-06T22:57:59+0800 | republished | `sha256:a3429dc33b19` | the second pass over the same run settles the station list and the pages that quote it |
| 90 | 2026-12-06T22:59:31+0800 | republished | `sha256:eda1ec19f27b` | the run is now clean |
| 91 | 2026-12-06T23:33:53+0800 | republished | `sha256:f6b05dd89265` | the exit table added a station and the report was rebuilt from the run that now passes |
| 92 | 2026-12-06T23:35:00+0800 | republished | `sha256:04cef81bdd2e` | the second pass over the same station list settles the audit and the pages that quote it |
| 93 | 2026-12-06T23:41:06+0800 | republished | `sha256:5aa309548afd` | the exit table added a station and the report was rebuilt from the run that now passes |
| 94 | 2026-12-06T23:42:14+0800 | republished | `sha256:df136c110a9a` | the second pass over the same station list settles the audit and the pages that quote it |
| 95 | 2026-12-06T23:43:20+0800 | republished | `sha256:ab04ad90eb90` | the third pass confirms the digest no longer moves when no station changed its verdict |
| 96 | 2026-12-06T23:44:28+0800 | republished | `sha256:bed82d47d765` | the fourth pass is the same run as the third and exists to prove the report is stable |
| 97 | 2026-12-06T23:49:04+0800 | republished | `sha256:0c8e6ef90943` | the exit table added a station and the report was rebuilt from the run that now passes |
| 98 | 2026-12-06T23:50:11+0800 | republished | `sha256:d5b7bfac43f9` | the second pass over the same station list settles the audit and the pages that quote it |
| 99 | 2026-12-06T23:51:19+0800 | republished | `sha256:2d049125d90d` | the third pass confirms the digest no longer moves when no station changed its verdict |
| 100 | 2026-12-06T23:52:27+0800 | republished | `sha256:8325d2455564` | the fourth pass is the same run as the third and exists to prove the report is stable |
| 101 | 2026-12-06T23:57:50+0800 | republished | `sha256:e61018b17914` | the exit table added a station and the report was rebuilt from the run that now passes |
| 102 | 2026-12-06T23:58:57+0800 | republished | `sha256:b85871f76079` | the second pass over the same station list settles the audit and the pages that quote it |
| 103 | 2026-12-07T00:16:28+0800 | republished | `sha256:758b4a2e2802` | the exit table added a station and the report was rebuilt from the run that now passes |
| 104 | 2026-12-07T00:17:32+0800 | republished | `sha256:fba81b0a8eef` | the second pass over the same station list settles the audit and the pages that quote it |
| 105 | 2026-12-07T00:18:38+0800 | republished | `sha256:387f82218f1d` | the third pass confirms the digest no longer moves when no station changed its verdict |
| 106 | 2026-12-07T00:19:43+0800 | republished | `sha256:d62d993a3366` | the fourth pass is the same run as the third and exists to prove the report is stable |
| 107 | 2026-12-07T01:34:04+0800 | republished | `sha256:bef260e0e1b9` | the exit table added a station and the report was rebuilt from the run that now passes |
| 108 | 2026-12-07T01:35:07+0800 | republished | `sha256:3dabd04f590f` | the second pass over the same station list settles the audit and the pages that quote it |
| 109 | 2026-12-07T01:36:11+0800 | republished | `sha256:00b11800233c` | the third pass confirms the digest no longer moves when no station changed its verdict |
| 110 | 2026-12-07T01:37:13+0800 | republished | `sha256:a3cbf0a84f1e` | the fourth pass is the same run as the third and exists to prove the report is stable |
| 111 | 2026-12-07T01:40:43+0800 | republished | `sha256:4ace70d22dbc` | the exit table added a station |
| 112 | 2026-12-07T01:42:58+0800 | republished | `sha256:4cb614311227` | the second pass over the same run settles the station list and the pages that quote it |
| 113 | 2026-12-07T04:55:10+0800 | republished | `sha256:6a457d62841d` | the exit table added a station |
| 114 | 2026-12-07T04:58:01+0800 | republished | `sha256:d4ac2e064336` | the second pass over the same run settles the station list and the pages that quote it |
| 115 | 2026-12-07T05:01:28+0800 | republished | `sha256:69df90097f23` | the exit table added a station |
| 116 | 2026-12-07T05:04:16+0800 | republished | `sha256:1cb69650c134` | the second pass over the same run settles the station list and the pages that quote it |
| 117 | 2026-12-07T05:19:40+0800 | republished | `sha256:d7c8b9d81f28` | the validity declaration added a station |
| 118 | 2026-12-07T05:22:06+0800 | republished | `sha256:ba30dfc7e881` | the second pass over the same run settles the station list and the pages that quote it |
| 119 | 2026-12-07T05:27:17+0800 | republished | `sha256:ff35b0b6155f` | the validity declaration added a station |
| 120 | 2026-12-07T05:29:34+0800 | republished | `sha256:3c84a34ccc0b` | the second pass over the same run settles the station list and the pages that quote it |
| 121 | 2026-12-07T05:46:01+0800 | republished | `sha256:a69e3f98aa2b` | the validity declaration added a station |
| 122 | 2026-12-07T05:48:21+0800 | republished | `sha256:f53e5186a0af` | the second pass over the same run settles the station list and the pages that quote it |
| 123 | 2026-12-07T05:53:54+0800 | republished | `sha256:d398f2dde046` | the validity declaration added a station |
| 124 | 2026-12-07T05:56:54+0800 | republished | `sha256:26a5ff9e25d3` | the second pass over the same run settles the station list and the pages that quote it |
| 125 | 2026-12-07T06:03:22+0800 | republished | `sha256:a6d8a894b0e6` | the validity declaration added a station |
| 126 | 2026-12-07T06:06:02+0800 | republished | `sha256:3bd4368354f3` | the second pass over the same run settles the station list and the pages that quote it |
| 127 | 2026-12-07T06:10:25+0800 | republished | `sha256:463ae131d2bb` | the validity declaration added a station |
| 128 | 2026-12-07T06:13:30+0800 | republished | `sha256:3644f2ce9948` | the second pass over the same run settles the station list and the pages that quote it |
| 129 | 2026-12-07T06:21:29+0800 | republished | `sha256:48470a5d8b75` | the validity declaration added a station |
| 130 | 2026-12-07T06:24:08+0800 | republished | `sha256:f51a3f580c3d` | the second pass over the same run settles the station list and the pages that quote it |
| 131 | 2026-12-07T06:29:32+0800 | republished | `sha256:7b638ad9c1c1` | the validity declaration added a station |
| 132 | 2026-12-07T06:32:42+0800 | republished | `sha256:2d7a902f55c2` | the second pass over the same run settles the station list and the pages that quote it |
| 133 | 2026-12-07T06:38:59+0800 | republished | `sha256:998c1ff4f210` | the validity declaration added a station |
| 134 | 2026-12-07T06:41:54+0800 | republished | `sha256:e574b65241ba` | the second pass over the same run settles the station list and the pages that quote it |
| 135 | 2026-12-07T06:47:26+0800 | republished | `sha256:5f878326afd9` | a final settle pass after a rebase; the station list and the pages that quote it moved tog |
| 136 | 2026-12-07T06:56:25+0800 | republished | `sha256:169d7aa2376c` | a final settle pass after a rebase; the station list and the pages that quote it moved tog |
| 137 | 2026-12-07T07:02:08+0800 | republished | `sha256:c929bf7c3ab2` | a final settle pass after a rebase; the station list and the pages that quote it moved tog |
| 138 | 2026-12-07T07:09:04+0800 | republished | `sha256:bf206b6ecda7` | a final settle pass after a rebase; the station list and the pages that quote it moved tog |
| 139 | 2026-12-07T07:14:14+0800 | republished | `sha256:e992b12593db` | a final settle pass after a rebase; the station list and the pages that quote it moved tog |
| 140 | 2026-12-07T07:21:50+0800 | republished | `sha256:455e8e598ecb` | a settle pass over pages another session moved; the station list and the pages that quote  |
| 141 | 2026-12-07T07:27:08+0800 | republished | `sha256:884403a97dd1` | a settle pass over pages another session moved; the station list and the pages that quote  |
| 142 | 2026-12-07T07:31:59+0800 | republished | `sha256:42caeb925496` | a settle pass over pages another session moved; the station list and the pages that quote  |
| 143 | 2026-12-07T07:36:18+0800 | republished | `sha256:121d890ff2c7` | a settle pass over pages another session moved; the station list and the pages that quote  |
| 144 | 2026-12-07T07:43:57+0800 | republished | `sha256:962766461cc4` | a settle pass over pages another session moved; the station list and the pages that quote  |
| 145 | 2026-12-07T07:48:22+0800 | republished | `sha256:23968d907298` | a settle pass over pages another session moved; the station list and the pages that quote  |
| 146 | 2026-12-07T09:03:45+0800 | republished | `sha256:e735106c7afc` | a settle pass over pages another session moved; the station list and the pages that quote  |
| 147 | 2026-12-07T09:06:56+0800 | republished | `sha256:ca2cc9c96c14` | a settle pass over pages another session moved; the station list and the pages that quote  |
| 148 | 2026-12-07T10:14:45+0800 | republished | `sha256:bc4de3549a1b` | a settle pass over pages another session moved; the station list and the pages that quote  |
| 149 | 2026-12-07T10:17:52+0800 | republished | `sha256:a6a41d05fc1f` | a settle pass over pages another session moved; the station list and the pages that quote  |
| 150 | 2026-12-07T10:22:38+0800 | republished | `sha256:fa2dc4b766b8` | a settle pass: the adoption and survival pages were added and every number that quotes the |
| 151 | 2026-12-07T10:24:54+0800 | republished | `sha256:163456a2d46a` | a settle pass: the adoption and survival pages were added and every number that quotes the |
| 152 | 2026-12-07T10:35:29+0800 | republished | `sha256:fb4bb3d21da7` | a settle pass: the adoption and survival pages were added and every number that quotes the |
| 153 | 2026-12-07T10:54:06+0800 | republished | `sha256:fc9e5a04ceef` | a settle pass: the adoption and survival pages were added and every number that quotes the |
| 154 | 2026-12-07T10:56:52+0800 | republished | `sha256:57f963c36b4a` | a settle pass: the adoption and survival pages were added and every number that quotes the |
| 155 | 2026-12-07T11:11:38+0800 | republished | `sha256:2505ebafddad` | a settle pass: the adoption and survival pages were added and every number that quotes the |
| 156 | 2026-12-07T11:14:28+0800 | republished | `sha256:5f7604d08688` | a settle pass: the adoption and survival pages were added and every number that quotes the |
| 157 | 2026-12-07T11:52:00+0800 | republished | `sha256:6d49911f4fde` | a settle pass: the adoption and survival pages were added and every number that quotes the |
| 158 | 2026-12-07T11:56:02+0800 | republished | `sha256:22fbbf91dd14` | a settle pass: the adoption and survival pages were added and every number that quotes the |
| 159 | 2026-12-07T12:01:56+0800 | republished | `sha256:efb176f41b2b` | a settle pass: the adoption and survival pages were added and every number that quotes the |
| 160 | 2026-12-07T12:04:43+0800 | republished | `sha256:1bb8f82610b1` | a settle pass: the adoption and survival pages were added and every number that quotes the |
| 161 | 2026-12-07T12:10:10+0800 | republished | `sha256:fcbc0ca95263` | a settle pass: the adoption and survival pages were added and every number that quotes the |
| 162 | 2026-12-07T12:12:51+0800 | republished | `sha256:f053f5721c98` | a settle pass: the adoption and survival pages were added and every number that quotes the |
| 163 | 2026-12-07T12:30:18+0800 | republished | `sha256:71d661330ce7` | a settle pass: the adoption and survival pages were added and every number that quotes the |
| 164 | 2026-12-07T12:33:16+0800 | republished | `sha256:6b7717edd78e` | a settle pass: the adoption and survival pages were added and every number that quotes the |
| 165 | 2026-12-07T12:37:53+0800 | republished | `sha256:042fbd98fdcc` | a settle pass: the adoption and survival pages were added and every number that quotes the |
| 166 | 2026-12-07T12:46:30+0800 | republished | `sha256:14623707c3fe` | a settle pass: the adoption and survival pages were added and every number that quotes the |
| 167 | 2026-12-07T12:52:11+0800 | republished | `sha256:c5a3a72bcaa3` | a settle pass: the adoption and survival pages were added and every number that quotes the |
| 168 | 2026-12-07T13:02:42+0800 | republished | `sha256:06a9e3ebce2e` | a settle pass: the adoption and survival pages were added and every number that quotes the |
| 169 | 2026-12-07T13:21:20+0800 | republished | `sha256:effa68ffa150` | a settle pass: the acceptance report now names the commit |
| 170 | 2026-12-07T13:28:42+0800 | republished | `sha256:9c43bee3022c` | a settle pass: the acceptance report now names the commit |
| 171 | 2026-12-07T13:45:07+0800 | republished | `sha256:f2059b7a9216` | a settle pass: the acceptance report now names the commit |
| 172 | 2026-12-07T13:53:27+0800 | republished | `sha256:633dad52b817` | a settle pass: the acceptance report now names the commit |
| 173 | 2026-12-07T14:06:16+0800 | republished | `sha256:192de200cbed` | a settle pass: the acceptance report now names the commit |
| 174 | 2026-12-07T14:14:05+0800 | republished | `sha256:e72a1be88942` | a settle pass: the acceptance report now names the commit |
| 175 | 2026-12-07T14:31:24+0800 | republished | `sha256:6795130e99d4` | a settle pass: the acceptance report now names the commit |
| 176 | 2026-12-07T14:39:56+0800 | republished | `sha256:2d1e69133a82` | a settle pass: the adoption and survival pages were added and every number that quotes the |
| 177 | 2026-12-07T15:19:18+0800 | republished | `sha256:6425d9e09059` | a settle pass: the adoption and survival pages were added and every number that quotes the |
| 178 | 2026-12-07T15:21:54+0800 | republished | `sha256:c43df2b40a6d` | a settle pass: the adoption and survival pages were added and every number that quotes the |
| 179 | 2026-12-07T15:28:46+0800 | republished | `sha256:4dc3e694cdc6` | the reconciled tree changed R21 and the interop format |
| 180 | 2026-12-07T15:36:33+0800 | republished | `sha256:fe9b65100a6d` | a settle pass: the adoption and survival pages were added and every number that quotes the |
| 181 | 2026-12-07T15:39:12+0800 | republished | `sha256:b6d3677ddbb0` | a settle pass: the adoption and survival pages were added and every number that quotes the |
| 182 | 2026-12-07T16:05:51+0800 | republished | `sha256:60f432b94970` | the report was rebuilt from a complete run on the tree the remote head carries |
| 183 | 2026-12-07T16:07:22+0800 | republished | `sha256:a3ca35c4140e` | rebuilt from the run just written |
| 184 | 2026-12-07T16:08:44+0800 | republished | `sha256:969a0603bc1f` | rebuilt from the run just written |
| 185 | 2026-12-07T16:10:06+0800 | republished | `sha256:ec6e39714bd6` | rebuilt from the run just written |
| 186 | 2026-12-07T16:44:11+0800 | republished | `sha256:e7e3c811ee2f` | rebuilt from the run just written |
| 187 | 2026-12-07T16:45:29+0800 | republished | `sha256:62851571574e` | rebuilt from the run just written |
| 188 | 2026-12-07T16:47:27+0800 | republished | `sha256:fb7c8d19403b` | rebuilt from the run just written |
| 189 | 2026-12-07T16:48:42+0800 | republished | `sha256:6df2842d0e7a` | rebuilt from the run just written |
| 190 | 2026-12-07T16:50:07+0800 | republished | `sha256:1378e3e7da3b` | rebuilt from the run just written |
| 191 | 2026-12-07T17:38:44+0800 | republished | `sha256:89d5fbd4900b` | rebuilt from the run just written |
| 192 | 2026-12-07T17:40:16+0800 | republished | `sha256:537bc6e9ece6` | rebuilt from the run just written |
| 193 | 2026-12-07T18:07:41+0800 | republished | `sha256:b75eba33e5a0` | rebuilt from the run just written |
| 194 | 2026-12-07T18:09:14+0800 | republished | `sha256:d7c0a1321ca9` | rebuilt from the run just written |
| 195 | 2026-12-07T18:12:34+0800 | republished | `sha256:d48274c8fe87` | rebuilt from the run just written |
| 196 | 2026-12-07T18:14:11+0800 | republished | `sha256:a4ab1a353d3d` | rebuilt from the run just written |
| 197 | 2026-12-07T18:15:43+0800 | republished | `sha256:b276db98ef7d` | rebuilt from the run just written |
| 198 | 2026-12-07T18:17:29+0800 | republished | `sha256:b0c4fc2e3705` | rebuilt from the run just written |
| 199 | 2026-12-07T18:19:00+0800 | republished | `sha256:44568c446c9d` | rebuilt from the run just written |
| 200 | 2026-12-07T18:35:53+0800 | republished | `sha256:738944c08499` | rebuilt from the run just written |
| 201 | 2026-12-07T18:37:26+0800 | republished | `sha256:a1a190957415` | rebuilt from the run just written |
| 202 | 2026-12-07T20:44:08+0800 | republished | `sha256:37773942af12` | v2.7 answered row by row |
| 203 | 2026-12-07T20:58:46+0800 | republished | `sha256:95dca761d672` | the report is regenerated against the run that now neighbours it |
| 204 | 2026-12-07T21:00:46+0800 | republished | `sha256:2c8be6d022b5` | the inventory names the commit this run stands on |
| 205 | 2026-12-07T21:02:48+0800 | republished | `sha256:7010158f3833` | the run this report cites now stands at 51 of 51 with every station carrying its id |
| 206 | 2026-12-07T21:14:09+0800 | republished | `sha256:2cf6cb03325b` | the requirement bindings are taken again over the checker that prints ids |
| 207 | 2026-12-07T21:16:37+0800 | republished | `sha256:7e62bde133cf` | the report is taken again over the green run and the re-bound requirements |
| 208 | 2026-12-07T21:42:03+0800 | republished | `sha256:50a269c05b13` | the asset freeze and the run beside it are taken again on the same commit |
| 209 | 2026-12-07T21:47:28+0800 | republished | `sha256:1b251df8b6ad` | pass 1: the run |
| 210 | 2026-12-07T21:50:20+0800 | republished | `sha256:9b587e834ac7` | pass 1: the run |
| 211 | 2026-12-07T22:15:28+0800 | republished | `sha256:ccde4dcbadb1` | rebuilt from the run just written |
| 212 | 2026-12-07T22:17:26+0800 | republished | `sha256:e24895a88270` | rebuilt from the run just written |
| 213 | 2026-12-07T22:44:05+0800 | republished | `sha256:496eede438dd` | rebuilt from the run just written |
| 214 | 2026-12-07T22:59:41+0800 | republished | `sha256:bc067834f693` | rebuilt from the run just written |
| 215 | 2026-12-07T23:01:26+0800 | republished | `sha256:1afbfae6d7cb` | rebuilt from the run just written |
| 216 | 2026-12-07T23:11:04+0800 | republished | `sha256:539aced3d5ae` | rebuilt from the run just written |
| 217 | 2026-12-07T23:13:41+0800 | republished | `sha256:ce635908bb05` | rebuilt from the run just written |
| 218 | 2026-12-07T23:15:32+0800 | republished | `sha256:56d8539d6494` | rebuilt from the run just written |
| 219 | 2026-12-07T23:25:25+0800 | republished | `sha256:cb08cfafe08b` | rebuilt from the run just written |
| 220 | 2026-12-07T23:27:11+0800 | republished | `sha256:d21e97be9e2c` | rebuilt from the run just written |
| 221 | 2026-12-08T00:54:51+0800 | republished | `sha256:0f36ce7e595c` | rebuilt from the run just written |
| 222 | 2026-12-08T00:56:38+0800 | republished | `sha256:dafcc8624224` | rebuilt from the run just written |
| 223 | 2026-12-08T02:42:54+0800 | republished | `sha256:a762136859d5` | rebuilt from the run just written |
| 224 | 2026-12-08T02:44:57+0800 | republished | `sha256:6b5e4c213940` | rebuilt from the run just written |
| 225 | 2026-12-08T02:45:56+0800 | republished | `sha256:39639e4d3f13` | described from the report CI wrote |
| 226 | 2026-12-08T02:46:05+0800 | republished | `sha256:39639e4d3f13` | described from the report CI wrote |
| 227 | 2026-12-08T02:49:10+0800 | republished | `sha256:39639e4d3f13` | described from the report CI wrote |
| 228 | 2026-12-08T02:49:18+0800 | republished | `sha256:39639e4d3f13` | described from the report CI wrote |
| 229 | 2026-12-08T03:03:38+0800 | republished | `sha256:06275a67b785` | settle 1: report |
| 230 | 2026-12-08T03:05:31+0800 | republished | `sha256:01f3c3f2aca5` | settle 2: report |
| 231 | 2026-12-08T03:09:11+0800 | republished | `sha256:6ef2bc9f94b3` | pass 1: the plan |
| 232 | 2026-12-08T03:16:03+0800 | republished | `sha256:d0eb5bf31431` | settle 1: report |
| 233 | 2026-12-08T03:18:05+0800 | republished | `sha256:05092feff42a` | settle 2: report |
| 234 | 2026-12-08T03:34:37+0800 | republished | `sha256:0e0fb3cecf2e` | settle 1: report |
| 235 | 2026-12-08T03:36:43+0800 | republished | `sha256:559d612cc342` | settle 2: report |
| 236 | 2026-12-08T03:46:37+0800 | republished | `sha256:0938ba5d3ddb` | settle 1: report |
| 237 | 2026-12-08T03:48:51+0800 | republished | `sha256:e0cb4e786d39` | settle 2: report |
| 238 | 2026-12-08T03:51:35+0800 | republished | `sha256:ecdff81e2f3f` | settle 1: report |
| 239 | 2026-12-08T03:53:48+0800 | republished | `sha256:7c2aac56f6b5` | settle 2: report |
| 240 | 2026-12-08T04:01:07+0800 | republished | `sha256:6fa8b2d2262b` | settle 1: report |
| 241 | 2026-12-08T04:02:58+0800 | republished | `sha256:7fcd1dac6d3a` | settle 2: report |
| 242 | 2026-12-08T04:05:52+0800 | republished | `sha256:e713a16ad0b1` | settle 1: report |
| 243 | 2026-12-08T04:07:50+0800 | republished | `sha256:0bd715ad814a` | settle 2: report |
| 244 | 2026-12-08T04:21:07+0800 | republished | `sha256:ea0e1392df91` | settle 1: report |
| 245 | 2026-12-08T04:23:01+0800 | republished | `sha256:682d5d68ab0f` | settle 2: report |
| 246 | 2026-12-08T04:55:00+0800 | republished | `sha256:75eb975fb6a2` | settle 1: report |
| 247 | 2026-12-08T04:57:17+0800 | republished | `sha256:f385887fe150` | settle 2: report |
| 248 | 2026-12-08T05:33:43+0800 | republished | `sha256:3c01d2867852` | settle: the report is taken again against the 51 stations this tree's audit was written fr |
| 249 | 2026-12-08T05:42:52+0800 | republished | `sha256:e7e328b3c9cb` | settle: the report is taken again against the 52 stations the workflow wrote |
| 250 | 2026-12-08T05:56:50+0800 | republished | `sha256:959345012d22` | the battery grew a station for the three marks |
| 251 | 2026-12-08T06:12:30+0800 | republished | `sha256:32bc3a47aaf2` | the battery grew a station for the three marks |
| 252 | 2026-12-08T06:18:45+0800 | republished | `sha256:f2d88e0a18c8` | the battery grew a station for the three marks and the run that carries it is the one this |
| 253 | 2026-12-08T06:24:34+0800 | republished | `sha256:8694fb25af66` | the report is rebuilt over the run that carries the three-marks station |
| 254 | 2026-12-08T07:01:15+0800 | republished | `sha256:c4361808abc1` | the run that carries the three-marks station is now the one this report describes |
| 255 | 2026-12-08T07:10:58+0800 | republished | `sha256:ab4b9db710b0` | the report in this tree is now the one the workflow wrote for bc0f5a67 |
| 256 | 2026-12-08T08:45:12+0800 | republished | `sha256:5afe7efdefc1` | the tree now carries the ledger station and its two pages |
| 257 | 2026-12-08T08:47:17+0800 | republished | `sha256:55df8a392bd0` | regenerated over the run that carries station 55 |
| 258 | 2026-12-08T08:49:55+0800 | republished | `sha256:804e968add99` | the run is green over 54 stations with the claim ledger in it |
| 259 | 2026-12-08T09:07:34+0800 | republished | `sha256:d931b55ced6f` | the tree now carries the report the workflow wrote for 7cd33e5 |
| 260 | 2026-12-08T09:30:06+0800 | republished | `sha256:669cc8d227c7` | the sixth round adds the deletion boundary: a station |
| 261 | 2026-12-08T09:35:10+0800 | republished | `sha256:70e733d7d4cb` | the sixth round adds the deletion boundary and every page is derived from the run that car |
| 262 | 2026-12-08T09:37:03+0800 | republished | `sha256:28f0fd187435` | 55 of 55 stations |
| 263 | 2026-12-08T09:43:14+0800 | republished | `sha256:e95ec5186fa8` | 55 of 55 after the merge |
| 264 | 2026-12-08T09:54:42+0800 | republished | `sha256:17c396c72f6c` | the dates in the deletion checker are parsed |
| 265 | 2026-12-08T10:06:33+0800 | republished | `sha256:f80dba61d555` | the requirement that governs the deletion checker names the committed bytes |
| 266 | 2026-12-08T10:16:26+0800 | republished | `sha256:315ac6729deb` | the workflow wrote this run; the tree carries the report the CI produced for 873f36c |
| 267 | 2026-12-08T10:39:00+0800 | republished | `sha256:1f052a0670d4` | the report was rebuilt after the retention station joined the battery |
| 268 | 2026-12-08T10:45:05+0800 | republished | `sha256:ff0ff3892c2a` | the report was rebuilt after the retention station joined the battery |
| 269 | 2026-12-08T10:47:15+0800 | republished | `sha256:255de9379652` | the report was rebuilt after the retention station joined the battery |
| 270 | 2026-12-08T11:03:47+0800 | republished | `sha256:ac0c7b2f8c56` | the report was rebuilt after the retention station joined the battery |
| 271 | 2026-12-08T11:06:13+0800 | republished | `sha256:c0facfa66a9b` | the report was rebuilt after the retention station joined the battery |
| 272 | 2026-12-08T11:13:06+0800 | republished | `sha256:34b724394897` | the report was rebuilt after the retention station joined the battery |
| 273 | 2026-12-08T11:28:04+0800 | republished | `sha256:bb9ded4804f9` | the report was rebuilt after the retention station joined the battery |
| 274 | 2026-12-08T11:32:24+0800 | republished | `sha256:6ea5837e148f` | the report was rebuilt after the retention station joined the battery |
| 275 | 2026-12-08T11:58:49+0800 | republished | `sha256:e18dc2bf9a94` | the report was rebuilt after the retention station joined the battery |
| 276 | 2026-12-08T12:18:48+0800 | republished | `sha256:e3b0b963da71` | the report was rebuilt after the retention station joined the battery |
| 277 | 2026-12-08T12:26:06+0800 | republished | `sha256:b1b77eac6be0` | the report was rebuilt after the retention station joined the battery |
| 278 | 2026-12-08T15:53:02+0800 | republished | `sha256:aa95e9f43c70` | local layer added: a jurisdiction file may tighten the core |
| 279 | 2026-12-08T16:24:30+0800 | republished | `sha256:1d3155682105` | the run the tree quotes is now the CI run on feb3198 |
| 280 | 2026-12-08T16:51:52+0800 | republished | `sha256:1a741f866e6b` | the tree quotes the CI run on e46d2d1 |
| 281 | 2026-12-08T17:10:01+0800 | republished | `sha256:38b0ae66399a` | station 59 added: a mapping says which clause |
| 282 | 2026-12-08T17:24:29+0800 | republished | `sha256:da8cea1611f3` | the tree now holds the CI report for 59 stations on f1ccbaf |
| 283 | 2026-12-08T17:54:15+0800 | republished | `sha256:26b5caa2e252` | the tree now holds the CI report for 60 stations on a855ab3 |
| 284 | 2026-12-08T18:14:58+0800 | republished | `sha256:727b763d17ce` | the tree now holds the CI report for 61 stations on 82641f1 |
| 285 | 2026-12-08T19:08:29+0800 | republished | `sha256:4cc5c2773894` | round 13: the report body moved with station 62 and the note converter |
| 286 | 2026-12-08T19:36:30+0800 | republished | `sha256:68a484160bca` | round 13: the report now names sixty-two stations |
| 287 | 2026-12-08T21:03:39+0800 | republished | `sha256:a09b2e47706a` | round 14: the report body now has a checked Chinese rendering beside it |
| 288 | 2026-12-08T21:36:30+0800 | republished | `sha256:0a4d7b3f1b0f` | round 14: the report now names sixty-three stations |
| 289 | 2026-12-08T21:57:16+0800 | republished | `sha256:20bd7d1761d2` | station 64 added; the report now carries the issuer block |
| 290 | 2026-12-08T21:58:05+0800 | republished | `sha256:20bd7d1761d2` | station 64 added; the report now carries the issuer block |
| 291 | 2026-12-08T22:12:53+0800 | republished | `sha256:30cd9a3da1bd` | station 64 added; the report now carries the issuer block |
| 292 | 2026-12-08T22:13:05+0800 | republished | `sha256:30cd9a3da1bd` | station 64 added; the report now carries the issuer block |
| 293 | 2026-12-08T22:44:56+0800 | republished | `sha256:95705f2e1459` | station 65 added; the report now covers the dataset export |
| 294 | 2026-12-08T22:51:17+0800 | republished | `sha256:9c69a743e0e4` | station 65 added; the report now covers the dataset export |
| 295 | 2026-12-08T23:12:33+0800 | republished | `sha256:4d39cd873cb8` | station 66 added; the report now counts institutions |
| 296 | 2026-12-08T23:34:11+0800 | republished | `sha256:3588e49a8d76` | station 66 added; the report now counts institutions |
| 297 | 2026-12-08T23:44:44+0800 | republished | `sha256:c778a0f1a308` | station 66 added; the report now counts institutions |
| 298 | 2026-12-09T00:05:20+0800 | republished | `sha256:37fb73c8eea6` | station 66 added; the report now counts institutions |
| 299 | 2026-12-09T00:22:21+0800 | republished | `sha256:8df04410064d` | station 66 added; the report now counts institutions |
| 300 | 2026-12-09T00:40:32+0800 | republished | `sha256:0dc47cb31cff` | station 68 added; the report now counts the citation anchor |
| 301 | 2026-12-09T01:29:19+0800 | republished | `sha256:18e002d8b4e2` | station 68 added; the report now counts the citation anchor |
| 302 | 2026-12-09T01:29:55+0800 | republished | `sha256:18e002d8b4e2` | station 68 added; the report now counts the citation anchor |
| 303 | 2026-12-09T03:10:44+0800 | republished | `sha256:78d84c424e3f` | the report was regenerated with the sixty-ninth station in it |
| 304 | 2026-12-09T03:20:58+0800 | republished | `sha256:233b9cb60b85` | republished again because the report was rebuilt from the sixty-nine station run of commit |
| 305 | 2026-12-09T03:25:56+0800 | republished | `sha256:0677cd9239fb` | republished because the report was rebuilt from the workflow report that the CI run 481316 |
| 306 | 2026-12-09T04:28:40+0800 | republished | `sha256:5aca79e8ece4` | round 22 regenerated the report from a workflow run that answers 70 stations |
| 307 | 2026-12-09T05:17:55+0800 | republished | `sha256:6bb55c160b47` | round 24 carried the workflow run 48162944039 report into the tree: 71 stations answered |
| 308 | 2026-12-09T05:56:36+0800 | republished | `sha256:7f239e5a5299` | round 26 rebuilt the report from CI run 48169989875 on commit 0d7407c and split the measur |
| 309 | 2026-12-13T02:14:29+0800 | republished | `sha256:bd6196612c4b` | the report was remade because the two stations the tree now asks had no case in it; the by |
| 310 | 2026-12-13T04:17:37+0800 | republished | `sha256:cfd835ec8c16` | round 103: the report is re-made from the run of the commit this round pushes (49020455913 |
| 311 | 2026-12-13T05:29:25+0800 | republished | `sha256:0f358444b796` | the bytes were measured under this tree's rules but by a run of an earlier commit; this ro |
| 312 | 2026-12-13T10:52:22+0800 | republished | `sha256:fa87089851fc` | the report in the tree now answers run 49058130301 |
| 313 | 2026-12-13T11:58:11+0800 | republished | `sha256:0dcb83e3ca2f` | the report now answers run 49063807476 |
| 314 | 2026-12-13T12:38:46+0800 | republished | `sha256:77dae8753538` | round 108 removes a citation kind that no reader could open |
| 315 | 2026-12-13T13:09:21+0800 | republished | `sha256:11e976d76a8a` | round 109 requires a reading sentence to carry a figure its citation holds; the report is  |
| 316 | 2026-12-13T13:39:43+0800 | republished | `sha256:2d3f13c747a3` | round 110 turns every record reading into a claim the check can falsify; the report is reb |
| 317 | 2026-12-13T14:10:46+0800 | republished | `sha256:3e1e56bd75cc` | round 111 fixes the claim field by the kind of record; the report is rebuilt from run 4907 |
| 318 | 2026-12-13T15:09:12+0800 | republished | `sha256:8ce91d2fec0f` | round 112: the register now compares the newest lifecycle line with the report file |
| 319 | 2026-12-13T15:43:18+0800 | republished | `sha256:b55bbc88b7da` | round 113: the report now answers for its own arithmetic against the run |
| 320 | 2026-12-18T11:37:37+0800 | republished | `sha256:f6fbcc3302cf` | regenerated from a fresh acceptance run on this branch and signed by the report signing ke |
| 321 | 2026-12-18T12:16:49+0800 | republished | `sha256:dfe731578159` | report regenerated from the final acceptance re-run so the bound run matches the on-disk a |

321 events, 321 of them publications. A publication without a reason is refused by
`reports/lifecycle.py --check`, which is why every row above has one.

## Disputes and corrections

None on record. That is a fact about the record, not a claim that the software is beyond
dispute; it means nobody outside has disputed anything yet, because nobody outside has
used it.

## Known issues

| id | priority | what | who can close it |
|---|---|---|---|
| GAP-8E750B | P1 | the ledgers are growing but the checkpoint chain has never been extended, and no outside filing has ever been received | outside |

The list is not curated here: `--check` requires it to equal the gaps in
`diagnose/self_diagnosis_report.json`, so an issue cannot be dropped by editing this page.

## What this page does not do

- It does not make the bench's claims true. It makes the size of each claim visible next to the
  artefact that would have to change for the claim to grow.
- It does not review anything. The one reviewer named above is the maintainer.
- It does not stay current by itself. The registry is edited by hand and the pages are rendered,
  and a page edited by hand fails `--check` on the next run.

Acceptance at the time of rendering lives in `acceptance_report.md`. This page does not copy its
numbers: a page that copies another page's counts goes stale by itself, and the three pages would
then disagree with each other instead of with the world.
