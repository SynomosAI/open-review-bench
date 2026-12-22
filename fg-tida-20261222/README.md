# FG-TIDA 2026-12-22 propagation — "published but not obtainable"

One question left open on `fg-tida-wg2/wg2-ibea-charter#24` by Nelson Trasatti:
whether the update was available to the service and went unread, or had been
published but could not be obtained at the required check. The first case has an
observation; the second needs its own.

This folder keeps the second case as a small rerunnable check, built on the
example already in `#21` (93 bytes, 30 s bound, statement issued at 14:06:55,
decision at 14:07:00).

Three situations, one of which is invisible from the receiver's output:

| | situation | decision | bytes | what the record can establish |
|---|---|---|---|---|
| S1 | change available, read at the decision | `block` | 0 | statement used was current — `pass` |
| S2 | change available, old answer reused | `permit` | 93 | statement used was **not** current — `fail`; no attempt on record — `fail` |
| S3 | change published, read attempted, nothing obtained | `block` | 0 | attempt on record — `pass`; whether the statement was current — **`not_evaluable`** |

S1 and S3 are identical from the receiver's side. A later reader can tell them
apart only by which claims the record carries, and one of those claims cannot be
decided by the receiver at all.

Three negative controls:

- **N1** filing the timeout as `revoked` — decision still `block`/0, but the record
  claims a fact about the publisher it cannot have (`fail` on that claim).
- **N2** collapsing "not attempted" into "indeterminate" — shows up as an illegal
  value, not as a verdict.
- **N3** letting a correct conservative action upgrade the unknown into `pass` —
  the decision was right; the claim is still not established.

Run:

    python3 propagation_check.py

Expected last line: `TIDA-20261222 propagation: 25/25 PASS`. The full row and
control tables print as JSON above it; the last line is the only pass/fail signal.

Scope: same-operator, synthetic transcription of one stated example, standard
library only. Not a conformance result, not adoption evidence, not a test of any
implementation. Vocabulary: `pass` / `fail` / `not_evaluated` / `not_evaluable` /
`stale` / `superseded`; the aggregate over claims is `fail` if any claim fails,
else `not_evaluable` if any is not evaluable, else `pass`, and it is reported
beside the decision, never in place of it.
