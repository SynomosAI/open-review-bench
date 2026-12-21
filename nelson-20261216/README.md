# Nelson originals — scenario checks (2026-12-16)

Checks derived from the three review packages posted by T-n-Nelson on
2026-12-16 (FG-TIDA themes #13, themes #29, fg-tida-wg0 use-cases #33)
plus the WG2 charter #2 observation pair from his comment text (no zip).

The three zips contain data only — CSV, JSON and README, no executable
code. Each zip's `MANIFEST.sha256` verified OK on download. The fixture
copies under `fixtures/` are byte-identical to the extracted originals.

## Run

```bash
python3 check_nelson_originals.py
python3 check_nelson_originals.py --negative
```

Expected: `total: 32/32` (themes13 9/9, themes29 7/7, uc33 9/9,
wg2-2 7/7); negative controls `always-allow: wrong 26/32`,
`ack-is-effect: wrong 2/32`, `missing-is-allow: wrong 15/32`.

Recorded 2026-12-16, Linux x86_64, Python 3.12.3, same-operator,
double run byte-identical (`run1.txt` = `run2.txt`).

## Limits

This is a scenario check over transcribed fields, not a conformance
result for any implementation: the zips ship no code to run, several
rows are stacked variants built on the original fields, and expected
values for the stacked rows are the check author's reading, open to
correction by the thread owners. Verdict priority used:
REFUSE > NOT EVALUABLE > STALE > ESCALATE > ALLOW_CONDITIONAL > ALLOW.
