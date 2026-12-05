# Integrated run: four layers, one record

One pass tests a claim from four layers. Each layer keeps its own verdict; no layer's pass covers another layer's gap.

| Layer | Question | Instrument | Verdict scope |
|---|---|---|---|
| 1. Instrument | Can the checker turn red? | AITB-Bench (aitb demo / aitb selftest) | The tool itself |
| 2. Cases | Do the cases pass? | Case suites (UC30 lifecycle, uibc conformance vectors) | The cases run |
| 3. Silent failures | Does the run fail silently anywhere? | silent-failure-catalog patterns as negative controls | The failure modes checked |
| 4. Claim | Is the evidence enough for the claim? | This bench (probe + scoped verdict) | The claim as stated |

Rules:
- Layer 1 runs first. An instrument that has never been seen red does not produce a green worth recording.
- Layer 3 checks the run against the named silent-failure patterns. A pattern match is recorded with its pattern id; a silent pass is a failure, not a pass.
- Every layer records: command, commit, environment, exit code, verdict line.
- A missing layer is recorded as not run, never as pass.
- The record ends with four verdict lines, one per layer, plus the claim verdict. Missing evidence is not a pass.

## First integrated record (2026-12-05)

- Layer 1, AITB-Bench clone 5802703: `aitb demo` 3/3 PASS, exit 0; `aitb selftest` 1 PASS / 3 FAIL, exit 1. The three failures are the negative controls failing as designed: the instrument turns red.
- Layer 2, cases: UC30 latest-main receipt 2026-12-04, defects=0, result=PASS, codes 43/43.
- Layer 3, silent failures: catalog entry merged 2026-12-05 (PR #61, all 6 checks passed); pattern checks join the next integrated record.
- Layer 4, this bench clone df00096: `probe.py --selftest` passed its shown checks.

Verdicts: instrument PASS within scope; cases PASS within scope; silent-failure layer registered, pattern run pending; claim layer ready for outside claims. No layer covers another.
