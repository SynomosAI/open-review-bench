# Self-diagnosis

Generated at 2026-12-09T00:04:26+0800 by `python diagnose/diagnose.py --write`.

**7 of 10 checks pass; 3 open finding(s), 0 of them P0**

| check | result | what it found |
|---|---|---|
| core modules run | PASS | 5 core modules present, 2 self-tests exit 0 |
| audit matches the run | PASS | the audit names every station this run reached, with the same verdict |
| report follows the run | PASS | one case per station, summary recomputed |
| evidence chain unbroken | PASS | 1 citation(s) resolve to a blob that still hashes to its name |
| one rule version | PASS | every exhibit on file was judged under uc30-record/1.1 |
| schema and report agree | PASS | schema orb-report/1.0: every required field present; 1 extra field(s) declared here |
| nothing grants itself | PASS | no report or record claims an authorisation |
| coverage is honest | **FAIL** | requirements --check rc=2: FAIL R21: acceptance.py has changed since the review recorded its hash - re-sign with a reason or withdraw the verdict |
| pages agree with scripts | **FAIL** | repo: / acceptance stations defined (last run: `acceptance_report.md`) / 68 / |
| ledgers are growing | **GAP** | checkpoints.jsonl has 1 row: the checkpoint chain has never been extended; records/all.jsonl has 6 rows: every verdict here is the same afternoon; interop/filed.jsonl is empty: no outside filing has ever been received |

## What this cannot find

- a gap nobody wrote a check for: a missing check is invisible to a checker
- whether the checks themselves are the right ones -- they encode one maintainer's view
- whether anything outside this repository agrees
