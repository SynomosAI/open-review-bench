# Vocabulary mapping — two layers, kept apart

The specification and the bench do not use the same outcome set, and earlier
drafts of this pack blurred them. They answer different questions.

**Verification layer (spec draft-00, Section 5)** — *is this package intact
and attributable, from its bytes alone?* Three values per check and overall:
`PASS`, `FAIL`, `INCONCLUSIVE`. This is what the 58 cases score.

**Receiver layer ([../FOUR_VALUE.md](../FOUR_VALUE.md))** — *may I act on this
record now, and if not, what do I do next?* Four values: **ALLOW** (execute,
leave a receipt), **REFUSE** (do not execute; more material cannot cure it),
**NOT EVALUABLE** (evidence missing or malformed; supply it and judge again),
**STALE** (once valid, too old; refresh and judge again). Priority when
faults coincide: **REFUSE > NOT EVALUABLE > STALE > ALLOW**.

## Verification → receiver

| Verification | Receiver | Why, and where it is not one-to-one |
|---|---|---|
| `FAIL` (hash, signature, chain, structure broken) | **REFUSE** | Supplying more material does not un-break bytes. A corrected package is a new package with a new root. |
| `INCONCLUSIVE` (unsigned, HMAC without the owner key, missing optional evidence, check not implemented, unreadable state) | **NOT EVALUABLE** | Curable by supplying the key, the evidence or the implementation. Missing evidence is not a pass. |
| `PASS` | **not yet ALLOW** | Intact bytes say nothing about revocation, scope, audience or freshness. ALLOW needs identity bound, scope covering the act, status checked and fresh, chain complete. |
| — (no spec value) | **STALE** | Draft-00 has no freshness outcome. S19 is a replay marker and its own text forbids calling it rollback or freeze protection; timestamps are self-asserted until anchored. STALE lives in the receiver profile, not in the 58 cases. |
| Gate `DENY` / `REVOKED` / `MISMATCH` | **REFUSE** | Decision vectors, surface 2. |
| Gate `HOLD` / `UNVERIFIABLE` / `DISPUTED` | **NOT EVALUABLE** | "Cannot verify the revocation" is not "not revoked". |
| Gate `MALFORMED` | **NOT EVALUABLE**, unless the malformation is a broken commitment, then **REFUSE** | State which in your receipt; see KNOWN-AMBIGUITIES.md. |

Two consequences an implementer should not have to discover alone:

1. **You cannot score STALE on the 58 cases.** No case carries a freshness
   window, a status-check time or a clock. Any pack or receipt claiming
   four-value coverage from this corpus is overclaiming.
2. **`INCONCLUSIVE` is doing two jobs** in draft-00: "evidence absent" and
   "check not applicable / not implemented". The receiver profile separates
   the first as NOT EVALUABLE; the second must be said in `detail`.

## Peer vocabularies

Carried from the earlier pack, corrected to the four-value column. Peer terms
are as recorded in our mapping work; if a peer has renamed something, their
text wins and we want the correction.

| Receiver | UIBC verification | probityai done-receipt | APS | AMEP |
|---|---|---|---|---|
| ALLOW | `PASS` + authority and freshness established | supported | pass | PASS |
| REFUSE | `FAIL` | contradicted | fail | FAIL |
| NOT EVALUABLE | `INCONCLUSIVE` | not_established | skip (reason required) | INCONCLUSIVE |
| STALE | — | — | — | — |
| (blocked / skip / error in older drafts) | not spec values | no counterpart | skip | — |

`BLOCKED`, `SKIP` and `ERROR` appeared in an earlier version of this file.
They are **not** draft-00 outcomes and not receiver values; a verifier that
emits them will be scored as neither refusing nor accepting. Evidence-state
ES0–ES8 carries no verdict mapping.

Prior schemes (XACML, SAML, OCSP, IETF evaluation-state drafts) are mapped in
[../FOUR_VALUE.md](../FOUR_VALUE.md). We do not claim the four values are the
first of their kind; within our retrieval scope we found no identical
combination of outcomes, receiver next steps and priority.
