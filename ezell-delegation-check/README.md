# Ezell delegation interop NEG checker

Runnable model of draft-ezell-wimse-delegation-interop-profile-00
Section 7 negative matrix NEG-01..12, plus freshness boundary cases,
one stacked case, extra candidate cases, A4 cycle-key table and A6
evidence table. Stdlib only.

Run: `python3 ezell_neg_check.py`
Expected last lines: `NEG+boundary+extra: 25/25` and
`always-ALLOW control correct on 5/25`.

Two BND-03 companions were added on 2026-12-19 (Mikhail Sergeev's request,
acknowledged by Abisheak P): with the cache age at max+1 and the other checks
fixed, a refresh that times out is NOT EVALUABLE / 503 /
`revocation_unreachable` (the findings also keep `revocation_stale`), and a
refresh that returns a list that is still too old is STALE / 503 /
`revocation_stale`. A successful refresh returning current, non-revoked
status remains ALLOW / 200.

Honest limits: synthetic tokens, HMAC test keys standing in for TDA
signatures, same-operator, own expected values. NEG-08 wire behaviour
(503, zero downstream) matches the draft; the checker splits the
reason into revocation_stale vs revocation_unreachable as a proposal,
where the draft Table 1 uses the single code revocation_stale.
Not a conformance claim about any implementation.
