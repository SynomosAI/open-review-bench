# M — AIMS #191 and FG-TIDA #21, evidence of time itself
Massimiliano Brighindi — research method M, AI-assisted local verification
19 December 2026

Original source: https://github.com/SynomosAI/open-review-bench/blob/a6644c742a81abcc5707ceef4c003b581e37f537/fg-tida-20261219/hard_rows_check.py
Exact Git blob SHA-1: 77c85f60bc772f088d6267eedc26ee6d55bb3660 (verified).
Original 11/11 reproduced independently (synthetic cases, not conformance).

Discussion: https://github.com/ietf-wg-wimse/draft-ietf-wimse-aims/issues/191#issuecomment-7868230026
Fixture: https://github.com/fg-tida-wg2/wg2-ibea-charter/issues/21#issuecomment-7764134016

The original time inputs already represent age at decision and its policy
maximum is 30 s. It is not defective for its explicitly idealized rows.
Extending the environment brings an additional requirement: the age needs
a reliable time basis, not merely a timestamp or a clock reading.
If the estimated age is 29 s and the combined, established uncertainty
of the age is +/-2 s, the available interval reaches 31 s. It cannot
establish eligibility under a strict 30 s maximum. A certified 1 s bound
would instead put the upper endpoint at exactly 30 s and permit (all other
conditions met), avoiding needless refusal. The uncertainties are chosen
test inputs only, not a proposed IETF tolerance.
A recent signed statement may also describe an earlier underlying observation;
if the local policy requires fresh underlying state, its authenticated as-of
time must be established separately, unless the source already guarantees
that issuance represents a current observation. No such added requirement
is assumed for the original fixture.

Run Python 3 hard_rows_check.py and Python 3 check_m.py. The added cases
derive expected outcomes from the stated example policy before comparing
two implementations. The original source is unchanged. The local extension
is intentionally limited to the time/evidence boundary, and does not
replace source authentication, anti-replay, scope, revocation checking,
actual enforcement, or receiver-side observation. All bytes in these
programs are modeled counts, not measurements on a real service.

Preserve a confirmed revocation as a distinct enforcement fact; these
new uncertainty controls do not establish that a previously enforced
revocation is no longer applicable.

No protocol requirement or specific clock uncertainty is proposed.

## Source license and reuse
The unchanged `hard_rows_check.py` is distributed under the upstream MIT license in `LICENSE.upstream.txt`. Credit to Xinghua Zhao and SynomosAI/open-review-bench. The 12-case extension is contributed by Massimiliano Brighindi (M, AI-assisted), for inclusion as optional synthetic rows in ORB, retaining attribution and scope. This directory is a separate application case; it does not change the frozen runtime or claim conformance or live measurements.
