# WG2 D5 observation pair — observer scoring check

For fg-tida-wg2/wg2-ibea-charter issue #2 (Nelson, 2026-12-16): what
target record and coverage must branch A have before an observer may
report confirmed no write, scored without giving the observer the
fixture ground truth? The retry pair stays as agreed in #2 and the
provider change stays in #21; both appear here only as stacked inputs
(retry id, provider field) that must not change the observer's verdict
for the queried operation.

`wg2_nelson_observation_check.py` is a single standard-library file.
The observer derives CONFIRMED_NO_WRITE / WRITE_DETECTED / UNKNOWN from
raw read fields only (query binding, coverage interval, watermark,
sequence gaps, access intervals, clock state, entries returned,
positive-control result). Expected verdicts are a separate table,
compared after derivation. Eight broken observers (always-no-write,
unavailable-as-no-write, partial-window-ok, ignore-operation-id,
no-positive-control, current-state-only, access-gap-ignored,
source-blind) are scored on the same cases as negative controls, and
twelve single-field mutations of branch A must move the verdict as
predicted.

Run:

    python3 wg2_nelson_observation_check.py

Expected output includes: total: 39/39
Expected output includes: mutations: 12/12

Record: 2026-12-16, Linux x86_64, Python 3.12.3, same-operator,
double run byte-identical (output sha256 recorded in the thread reply).
Synthetic records only; no WG2 system was executed and no target was
read. This is a scoring rule for the observation pair, not a
conformance result. A merged registration/freeze round is still owed
for this bench, so no CI-green claim is made for this addition.
