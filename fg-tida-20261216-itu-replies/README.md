# FG-TIDA ITU reply checkers, 2026-12-16

Public, pinned copies of the two checkers behind two FG-TIDA thread
replies prepared on 2026-12-16, so any reader can rerun the exact rows
those replies cite.

## What this is, and what it is not

- `connection_decision_check.py` transcribes FG-TIDA-INCUBATION-036
  v0.2, "The connection decision: interface requirements" (Anto
  Budiardjo), sections 4.1/4.2 and CD-1..CD-9, for FG-TIDA/themes#29:
  https://tida-datatracker.org/doc/fg-tida-contribution-160/
  Findings are derived from raw inputs (times, quantities, delivery
  receipts, ordering evidence, per-source findings). Four defective
  variants (consultation-only, silent channel read as no change,
  timestamp-only ordering, always-in-force) are executed and scored.
- `wg2_true_compute_check.py` is an executable transcription of the
  FG-TIDA WG2 thread cases in fg-tida-wg2/wg2-ibea-charter issues
  17/20/21/22, rewritten after review pointed out that the earlier
  per-thread script (`wg2_entry_check.py`, in `fg-tida-20261216/`)
  received findings as inputs and printed its defective-variant and
  timeout lines as literals. That criticism was correct. Here every
  finding is derived from raw inputs, and the defective variants are
  executed rather than printed.
- Both are same-operator synthetic transcriptions. Neither document
  names an implementation to test against, and there is no WG2 code
  to execute, so neither is a conformance result and neither is
  adoption evidence. Corrections to the transcriptions are welcome
  in the original threads.

## Rerun

    python3 connection_decision_check.py
    python3 wg2_true_compute_check.py

Expected: `total: 27/27` with `controls executed: 4` for the first;
`total: 24/24` for the second, last line
`timeout-never-allows: True over 2 computed timeout cases`.

Recorded run: 2026-12-16, Linux x86_64, Python 3.12.3,
same-operator, each checker run twice with byte-identical output;
outputs saved as `anto-run.txt` and `wg2-run.txt`. File hashes are
in `SHA256SUMS`.
