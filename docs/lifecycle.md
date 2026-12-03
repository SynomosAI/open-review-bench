# Thirteen stages, four device classes and one supplier layer

This is the first increment towards a lifecycle, and the page is written to be read
before the numbers: 13 stages are named, each with an obligation and evidence kinds,
and three supplier tiers with 10 checks. 63 fixtures judge to 22 pass, 9 fail and 32
cannot-determine. The reason codes are 21, all of them reachable by a fixture.

## What the class adds

A class adds evidence, it does not add stages: whatever the stage asks for, the class asks for
one or two more pieces, because the obligation is heavier.

| device class | evidence the class adds on top of the stage's |
|---|---|
| `IIa` | none |
| `IIb` | `classification-rationale` |
| `III` | `classification-rationale`, `notified-body-opinion` |
| `IVD` | `analytical-performance-report`, `classification-rationale` |

The mapping is a working list written for the fixtures, not a transcription of any regulator's
classification rules. A class this module does not know is refused (`L11`), not defaulted.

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
| `vigilance` | G1 | a serious incident was reported within the time the regulator allows | `incident-report`, `trend-report` | MDR Article 87 |
| `software-update` | O1 | a software change was assessed for its effect on the device before release | `change-impact-analysis`, `regression-report` | IEC 62304 clause 6.2 |
| `periodic-re-evaluation` | E1 | the clinical evaluation was re-examined against what post-market data showed | `ce-update`, `pms-feed` | MDR Article 61(11) and Annex XIV |
| `packaging-sterility` | K1 | the sterile barrier was validated for the shelf life that is claimed | `sterility-validation`, `shelf-life-study` | MDR Annex I 11.5 / ISO 11607 |
| `distribution-traceability` | T1 | each unit can be traced from release to the party that received it | `distribution-record`, `udi-carrier-proof` | MDR Article 25 and Article 27 |

The basis column names where the obligation comes from. Naming a document is not implementing
it: no regulator's text is reproduced here, and no record judged by this module is a submission.

## The supplier layer

A supplier record carries the supplier, its tier, qualification evidence with a validity date,
an audit with a validity date, whether the part is critical, a change notice where it is,
whether a process was outsourced and what was passed down to the tier below.

| check | what it refuses |
|---|---|
| tier | a record that does not say which tier the supplier sits at |
| qualification | evidence with no reference, no kind, or no validity date |
| audit | an audit whose validity ended before 2026-12-03 |
| change notice | a critical component that moved with no notice |
| flow-down | a tier-2 record with no list of what was passed down |
| outsourced process | a process marked outsourced with no process record naming it |
| flow-down entry | an entry that names neither the supplier below nor a reference |
| chain | a tier-3 record that names nothing about the tiers above it |
| chain link | a link naming a supplier this record set does not contain, or itself |
| tier-3 controls | an outsourced process at tier 3 with no reference to how the tier below was controlled |

## What it does not do

- It does not judge whether an obligation was met in substance. `pass` means the record holds
  the pieces that make the claim decidable; it does not mean the claim is true.
- The stage list is a working list, not a regulator's list: a stage this module has not
  modelled is refused, not guessed at (one fixture carries an unknown stage to show that).
- One device class (IIa) appears in the fixtures. Other classes ship other obligations.
- The supplier layer goes two tiers deep at most. An ecosystem -- subcontractors of
  subcontractors, country of origin, process validation chain -- is not modelled.
- No real supplier record, no real device record and no regulator has been involved.

## How to run it

```
python uc30/lifecycle/run_lifecycle.py            # judge the fixtures, print one receipt line
python uc30/lifecycle/run_lifecycle.py --json     # the same, as data
```

The receipt line: `lifecycle v1 stages=13 codes=21 records=63 ... result=PASS`.
