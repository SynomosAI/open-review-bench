# FG-TIDA 2026-12-19 hard rows — tiny transcription

Three rows proposed in FG-TIDA on 2026-12-19, kept as one small rerunnable
check:

1. `fg-tida-wg2/wg2-ibea-charter#7` — a revised finding arrives while a
   request is queued. Does the change affect a condition for *this* outgoing
   copy? Copy B contains the boarding instruction and omits the resident's
   assessment. The stated pair is `escalate` / 0 sends for the boarding
   condition, `permit` / 1 send when only the assessment changes; an explicit
   refusal is `block`.
2. `fg-tida-wg2/wg2-ibea-charter#21` — the 32-second statement and the bytes
   P2 actually receives. A fresh statement still covers → 93 bytes; a
   statement 32 s old at decision with a 30 s bound → `indeterminate`, 0.
   Arrival time does not replace issue time.
3. `FG-TIDA/themes#23` — the fourth row: privilege stays active, the resident
   books the same trip by phone, the original carrier booking stays active,
   and the agent sends no new dispatch request. A duplicate the carrier
   rejects is still a new outbound request. Human intervention stays
   `NOT_ESTABLISHED` without separate evidence.

Run:

    python3 hard_rows_check.py

Expected last line: `TIDA-20261219 hard rows: 11/11`.
The always-permit control matches only 1/8 decision rows (the one genuine
permit row) — printed for inspection, not a verdict.

Scope: same-operator, synthetic transcription of the stated rows; not a
conformance result, not adoption evidence, not a test of any implementation.
Only the decision words of D1 §8.2 are used (`permit` / `remediate` / `block`
/ `escalate` / `indeterminate`).
