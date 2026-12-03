# Eight stages and one supplier layer

This is the first increment towards a lifecycle, and the page is written to be read
before the numbers: 8 stages are named, each with an obligation and two evidence kinds,
and one supplier layer with five checks. 19 fixtures judge to 5 pass, 3 fail and 11
cannot-determine. The reason codes are 14, all of them reachable by a fixture.

## What it asks a record to hold

| stage | obligation | what the stage asks for | evidence the record must carry | basis named |
|---|---|---|---|---|
| `design-input` | D1 | what the device is for, and what it must do, stated before it is built | `intended-use-statement`, `design-input-list` | MDR Annex II 1.1 |
| `risk-management` | R1 | each identified hazard has a control and a residual-risk decision | `hazard-log`, `risk-control-record` | ISO 14971 clause 4-7 |
| `verification-validation` | V1 | the requirements were verified against outputs, and validated against the intended use | `verification-report`, `validation-report` | IEC 62304 clause 5.5-5.7 |
| `clinical-evaluation` | C1 | clinical evidence supports the intended use, or its absence is justified | `clinical-evaluation-report`, `literature-review` | MDR Annex XIV Part A |
| `manufacturing-transfer` | M1 | the process that makes the device is specified, and the transfer to it is recorded | `process-specification`, `transfer-record` | ISO 13485 clause 7.5.1 |
| `labelling-udi` | U1 | the label and the unique device identifier match what was registered | `label-proof`, `udi-record` | MDR Article 27 |
| `post-market-surveillance` | P1 | events after release are collected, and the plan for collecting them is current | `pms-plan`, `event-log` | MDR Article 83-86 |
| `change-control` | X1 | a change to the device or its process was assessed before it took effect | `change-request`, `impact-assessment` | ISO 13485 clause 7.3.9 |

The basis column names where the obligation comes from. Naming a document is not implementing
it: no regulator's text is reproduced here, and no record judged by this module is a submission.

## The supplier layer

A supplier record carries the supplier, its tier, qualification evidence with a validity date,
an audit with a validity date, whether the part is critical, a change notice where it is, and
a flow-down list when the tier is above one.

| check | what it refuses |
|---|---|
| tier | a record that does not say which tier the supplier sits at |
| qualification | evidence with no reference, no kind, or no validity date |
| audit | an audit whose validity ended before 2026-12-03 |
| change notice | a critical component that moved with no notice |
| flow-down | a tier above one with no list of what was passed down |

## What it does not do

- It does not judge whether an obligation was met in substance. `pass` means the record holds
  the pieces that make the claim decidable; it does not mean the claim is true.
- Vigilance (incident reporting) is not a stage here. The fixtures carry an unknown-stage
  record on purpose, so a stage this module has not modelled is refused rather than guessed at.
- One device class (IIa) appears in the fixtures. Other classes ship other obligations.
- The supplier layer is one tier deep. An ecosystem -- subcontractors of subcontractors,
  outsourced processes, country of origin -- is not modelled.
- No real supplier record, no real device record and no regulator has been involved.

## How to run it

```
python uc30/lifecycle/run_lifecycle.py            # judge the fixtures, print one receipt line
python uc30/lifecycle/run_lifecycle.py --json     # the same, as data
```

The receipt line: `lifecycle v1 stages=8 codes=14 records=19 ... result=PASS`.
