# Self-diagnosis

Generated at 2026-12-18T12:17:52+0800 by `python diagnose/diagnose.py --write`.

**7 of 10 checks pass; 3 open finding(s), 0 of them P0**

| check | result | what it found |
|---|---|---|
| core modules run | PASS | 5 core modules present, 2 self-tests exit 0 |
| audit matches the run | PASS | the audit names every station this run reached, with the same verdict |
| report follows the run | PASS | one case per station, summary recomputed, 1 NOT_RUN kept as NOT_RUN |
| evidence chain unbroken | PASS | 1 citation(s) resolve to a blob that still hashes to its name |
| one rule version | PASS | every exhibit on file was judged under uc30-record/1.1 |
| schema and report agree | PASS | schema orb-report/1.0: every required field present; 3 extra field(s) declared here |
| nothing grants itself | PASS | no report or record claims an authorisation |
| coverage is honest | **FAIL** | requirements --check rc=2: FAIL checkers/check_cd4_intervals.py belongs to no requirement and is not declared out of scope |
| pages agree with scripts | **FAIL** | FAIL REPORTS.md: says '14 gaps', the table holds 23 |
| ledgers are growing | **GAP** | records/all.jsonl has 7 rows: every verdict here is the same afternoon; interop/filed.jsonl is empty: no outside filing has ever been received; outward/outside-runs.jsonl is empty: no run of the published file has come back from anyone who does not maintain this repository -- run `receipts/answer_receipt.py --outside-run ZIP --by your-login` and hand the line back |

## What this cannot find

- a gap nobody wrote a check for: a missing check is invisible to a checker
- whether the checks themselves are the right ones -- they encode one maintainer's view
- whether anything outside this repository agrees
