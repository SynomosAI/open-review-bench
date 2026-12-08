# Project A: second implementation pack

Implement a UIBC verifier from the specification alone. Do not read the
reference implementation first; that is the point of the exercise.

## What you get
- Specification text (UIBC/spec 00 draft)
- 58 conformance cases with expected verdicts
- Negative controls that must be rejected
- Receipt format for filing your record

## Acceptance
All cases match, negative controls rejected, record filed as an issue on
https://github.com/SynomosAI/open-review-bench with commit, command,
platform and toolchain. Missing evidence returns NOT EVALUABLE, never PASS.

## One-minute check of our side
python uc30/run.py (expected self_test=66/66, result=PASS)
UIBC: https://github.com/UIBC/uibc-core
