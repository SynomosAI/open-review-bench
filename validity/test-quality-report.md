# Test quality report: acceptance

This is part B of the v2.3 double report. Part A is `reports/ORB-REPORT-0001.json`, which states what the target did; this page states what the test is worth.

| what | value |
|---|---|
| suite version | acceptance.py as committed at the sha named in part A |
| part A, run at | 3aeca12 (PASS) |
| target | whether this bench's own sentences about itself hold when its checks are run |
| measured | forty-five station results, each one a refusal test over a script or a document in this repository |
| expected | a station passes when its script refuses what it should refuse and keeps what it should keep |

## The four successes, kept apart

| layer | state | basis |
|---|---|---|
| ran | PROVEN | acceptance.py --ci executed 45 stations on this machine and printed the count |
| completed | PROVEN | 45 of 45 stations passed, and the same count came out of a zip with no .git |
| valid | NOT_TESTABLE | validity would need a labelled sample drawn from a defined population; every fixture here was written by the person who wrote the checker, so the samples measure agreement with their author, not with the target |
| credible | NOT_REFERENCED | credibility would need an outside review receipt; claims/outside_receipts.jsonl has zero lines and this file may not invent one |

The first two are what a green run proves. The last two are not reachable from a run at all, and the line above says so in the same table rather than in a footnote.

## The ten quality items

| item | kind | value |
|---|---|---|
| coverage | measured | 44 of 108 scripts governed by a requirement |
| representativeness | unknown | UNKNOWN |
| stability | unknown | UNKNOWN |
| repeat_consistency | measured | 36 stations, 36 agree, 0 differ across 2 recorded runs |
| false_positive_rate | unknown | UNKNOWN |
| false_negative_rate | unknown | UNKNOWN |
| cost | unknown | UNKNOWN |
| environment_sensitivity | measured | windows and ubuntu compared on 36 stations with 0 disagreement; macOS, ARM, python 3.10 an |
| adversarial_robustness | unknown | UNKNOWN |
| external_reproduction | unknown | UNKNOWN |

3 of the ten are measured, 7 are UNKNOWN. An UNKNOWN here is not modesty; it is the only honest value when the denominator does not exist.

## Benchmarks

| kind | name | version | reproduce |
|---|---|---|---|
| normal | the acceptance run | 9261f34 | `python acceptance.py --ci` |
| adversarial | the refusal fixtures | 9261f34 | `python interop/merge.py --selftest` |
| boundary | two machines on the same stations | 9261f34 | `python envmatrix/matrix.py --compare` |
| regression | numbers retyped on pages | 9261f34 | `python docs/number_check.py --check` |

## Where this was run, and where it was not

Declared: windows, python 3.13.18 (local), ubuntu, python 3.12 (CI runner).

Not covered: macOS, ARM, python 3.10, a machine with no network.

## Known limits

- every fixture in this repository was written by the same maintainer as the code it tests
- no labelled population exists, so no false-positive or false-negative rate can be computed
- the two runs in the environment matrix were both executed by the same operator

Evidence level of part A: see `reports/ORB-REPORT-0001.json`. Outside receipts on file: 23.

