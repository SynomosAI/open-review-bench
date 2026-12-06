# What the test is worth

A green run answers a narrower question than it looks like it answers. v2.3 names four successes and
says plainly that the first two may not be passed off as the last two:

| layer | what it says | state here | on what basis |
|---|---|---|---|
| ran | the program executed without an error | PROVEN | `acceptance.py --ci` ran 45 stations and printed the count |
| completed | the stipulated steps finished | PROVEN | 45 of 45 passed, and the same count came out of a zip with no `.git` |
| valid | the test measured the capability it claimed | NOT_TESTABLE | no labelled sample from a defined population exists; every fixture was written by the person who wrote the checker |
| credible | the conclusion survived an independent look | NOT_REFERENCED | `claims/outside_receipts.jsonl` holds 0 lines |

Only the first two are things a run can prove. The other two are not reachable by running anything,
and putting them in the same table as the first two — rather than in a footnote — is the point.

## The ten quality items, with the holes left open

`validity/acceptance.validity.json` states all ten. Three are measured; seven are `UNKNOWN`, and the
tool refuses a number attached to an `UNKNOWN`.

| item | kind | value |
|---|---|---|
| coverage | measured | 44 of 109 scripts governed by a requirement |
| repeat_consistency | measured | 36 stations, 36 agree, 0 differ, across 2 recorded runs |
| environment_sensitivity | measured | windows and ubuntu compared; macOS, ARM, python 3.10, offline machines not |
| representativeness | UNKNOWN | no population was defined, so no sample can represent one |
| stability | UNKNOWN | no repeated sampling, so no variance exists to report |
| false_positive_rate | UNKNOWN | no denominator of known-good cases |
| false_negative_rate | UNKNOWN | no denominator of known-bad cases with ground truth |
| cost | UNKNOWN | wall time is printed but never recorded, so a figure would be remembered |
| adversarial_robustness | UNKNOWN | fixture counts are printed per script and never aggregated |
| external_reproduction | UNKNOWN | zero outside parties; both matrix runs were the same operator |

A quality section that reports ten numbers is usually reporting nine of them from memory. Seven
`UNKNOWN`s is the honest shape of this repository today, and it will stay that shape until someone
outside draws a sample this project did not draw.

## Benchmarks, four kinds, each with a version and a way to re-run

| kind | name | reproduce |
|---|---|---|
| normal | the acceptance run | `python acceptance.py --ci` |
| adversarial | the refusal fixtures | `python interop/merge.py --selftest` |
| boundary | two machines on the same stations | `python envmatrix/matrix.py --compare` |
| regression | numbers retyped on pages | `python docs/number_check.py --check` |

Each one is versioned by the commit it ran at, and each names a command a reader can run without
asking us anything.

## The seven v2.3 targets, one by one

| target | state | why |
|---|---|---|
| a test case has a stated expectation | PROVEN | every station prints what it expects and what it got |
| a negative sample finds the expected problem | PROVEN | station 47 re-runs three broken declarations on disk and requires each refusal |
| a planted defect is identified | PARTIAL | the defects are planted by the same maintainer who writes the detector |
| a rule change can be regression-tested | PROVEN | every re-sign re-binds a sha256 and the number sweep re-reads the pages |
| results reproduce in the declared environment | PARTIAL | windows and ubuntu agree on 36 stations; both runs one operator |
| an outside person can review the method | BLOCKED | the method is public and unread: 0 outside reviews on file |
| low quality refuses a high-confidence conclusion | PROVEN | part B cannot print `credible` while the receipt file is empty |

Four proven, two partial, one blocked. The blocked one is the one the whole document is about.

## What this does not prove

It does not prove that a station's expectation is the right expectation. Expectation and check were
written by the same hand, and no second hand has read either. It also does not turn `E2` into `E3`:
the report still says `NOT_GRANTED`, and the counter of outside records still says 0.

The sentence to keep: a report that cannot state what its own test is worth is asking to be trusted
rather than read.