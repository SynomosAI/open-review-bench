# SCITT RFC 9162 vector recheck

A separate verifier, written from RFC 9162 Sections 2.1.1 and 2.1.3.2,
standard library only, for the five test vectors in
ietf-wg-scitt/examples pull request 6 at commit
928af3c62e12761ccd2dfc6a398931f8b2b3a02e. The five vectors are embedded
verbatim from that commit's manifest.json, so the one file reruns
offline:

    python3 scitt_rfc9162_recheck.py

Expected output ends with: scitt-rfc9162-recheck: 5/5

What it checks, per vector: the stated formula SHA-256(leaf_input)
against digest_hex, the prefixed formula SHA-256(0x00 || leaf_input),
and the RFC 9162 inclusion fold with SHA-256(0x01 || left || right)
interior nodes, including the structural rejection when the loop ends
with sn != 0 (structural_reject_sn_ne_0). It also runs an always-accept
control, which is correct on 2/5, so the three fail-* vectors do
discriminate, and a leaf/node confusion case: without the prefixes a
64-byte leaf input made of left||right hashes to exactly the interior
node hash; with them, it does not.

Run record: run-20261216.txt, 2026-12-16, Linux x86_64, Python 3.12.3,
same-operator, double run byte-identical. Stated formula matches: 0/5.
Prefixed formula matches: 5/5. VALID accepted: 2/2. fail-* rejected:
3/3.

Limits: this is a same-operator recheck of the author's own vectors,
not a conformance claim about any implementation. The vectors are
embedded from the pinned manifest rather than fetched at run time, so
compare the embedded bytes against the manifest at the commit above if
that distinction matters to you.

Checker SHA-256:
215ce67f2b7208032d081a5aa3a532e398d0dd9888781a7e689bf359f4c14ae9
