# Trust-anchor check for a hash-envelope receipt

Synthetic, same-operator model, prepared 2026-12-15 for a reply about
RFC 9942 / SCITT trust anchors. It recomputes a SHA-256 payload hash
over a small ASCII JSON object (sorted keys, compact separators; not
a full JCS implementation) and then models the receiver-side question
a hash cannot answer by itself: is the signing key registered, still
active, and backed by trust evidence the receiver can evaluate?

Verdicts: ALLOW / REFUSE / NOT EVALUABLE / STALE, priority
REFUSE > NOT EVALUABLE > STALE > ALLOW. Missing trust evidence is
NOT EVALUABLE, never a pass. No signature is checked; key status is
modelled as registry data, not cryptography. This says nothing about
any real receipt, log, or implementation.

Run:

    python3 orie_trust_anchor_check.py

Expected last lines:

    trust-anchor check: 6/6
    always-accept control: 1/6

Cases: hash match with a registered active key (ALLOW), hash
mismatch (REFUSE), unregistered key (NOT EVALUABLE), revoked key
(REFUSE), trust evidence missing (NOT EVALUABLE), stale registry
snapshot (STALE). The always-accept control is the negative control:
it is right only on the ALLOW case.

Run record: 2026-12-15, Linux x86_64, Python 3.12.3, same-operator,
double run byte-identical.
