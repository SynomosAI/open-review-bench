# CHANGELOG — checker v1.1.0

Scope: `check_uc30.py` and the fixture set. The v1.0 numbers are kept so anyone can re-run both and see the delta.

## Measured before / after

| | v1.0 | v1.1 |
|---|---|---|
| fixtures | 52 | 66 |
| fields per record | 19 | 20 |
| report slots | 988 | 1320 |
| PASS / FAIL / NOT EVALUABLE | 26 / 19 / 7 | 32 / 22 / 12 |
| field-level fail | 21 | 24 |
| field-level ne | 7 | 13 |
| field-level na | — | 217 |
| distinct reason codes | 16 | 18 |
| `--metric` decided | 52 (wrong) | 53 |
| `--metric` cannot determine | 0 (wrong) | 12 |
| contract battery refusals | 0 / 9 | 28 / 28 |
| mutation score | not measured | 92.6 % (25/27) |
| digest_stable | `30e36d64…68d1f` | `c86a3385…d380` |

The PASS count went up (26 → 32) even though the checker got stricter: the new fixtures include four positive controls (a legal `+08:00` timestamp, an 8-character claim, a single-leaf batch, a batch that proves it extends an earlier tree head) plus the reasoning fixes below. The 19 v1.0 fail records stayed fail; no expected value was rewritten to make the new checker look good — the 52 original expectations were held fixed through every step of the rewrite, and only new fixtures carry new rows.

## Fixed (P0) — decisions that were wrong, not just untested

1. **Time compared as strings.** `expires_at` was matched lexicographically. `2026-12-10T13:00:00+08:00` (=05:00Z) passed a 09:00Z commit although it had already expired. Now every timestamp is parsed and compared in UTC.
2. **Missing lifecycle block read as seven oks.** Deleting the whole `lifecycle` section produced PASS. Now: absent → seven `ne`; `not-applicable` without `why` → `ne`; `not-applicable` with `why` → seven `na`, still PASS.
3. **Humans exempt from scope.** A named human producer with no scope shipped a release decision and passed. Scope is now checked for every producer, against the action its item kind implies.
4. **No binding between the batch and the claims.** An artefact in `leaves` that no claim referred to passed. `batch.root` now binds the leaf set; a changed or unclaimed leaf changes the root → `BATCH_ROOT_MISMATCH`.
5. **Stage requirements satisfied by the wrong kind of item.** `production/batch_record` accepted a `draft-deliverable`. Requirements are now bound to the item's own `declared_type`.
6. **A missing key crashed the checker** (`KeyError` → traceback, no verdict). Structure is now a precondition: `FAIL / STRUCTURE_INVALID`.
7. **`--metric` contradicted the report** (decided 52 / cannot determine 0 vs 7 NOT EVALUABLE). Counts now come from the report rows.
8. **Bad `predecessor_digest` and one-letter claims accepted.** Format and minimum length are now enforced.

## Added (P1)

- 20th field `structure`, evaluated before anything semantic.
- `uc30-record.schema.json` for authors and publishers (strict 2020-12); the checker keeps granular reason codes instead of a schema validator's single failure.
- RFC 9162 tree hash (`batch.root`) plus optional inclusion `proof` per leaf, verified with the RFC 9162 algorithm.
- Reason codes: `STRUCTURE_INVALID`, `LIFECYCLE_ABSENT`, `LIFECYCLE_NOT_APPLICABLE`, `LIFECYCLE_NOT_APPLICABLE_UNREASONED`, `BATCH_ROOT_ABSENT`, `BATCH_ROOT_MISMATCH`, `INCLUSION_PROOF_INVALID`, `EVIDENCE_TYPE_UNBOUND`, `STAGE_EVIDENCE_TYPE_MISMATCH`, `PREDECESSOR_DIGEST_MALFORMED`, `CLAIM_TOO_THIN`, `ORDER_UNSTATED`, `KIND_NOT_IN_TAXONOMY`.
- Versioning: `VERSION` and `SEMANTICS` inside the checker, echoed in the report and the receipt.
- `--receipt`: a machine-readable summary of a run, explicitly `signed: false`. See `docs/RECEIPT.md`.
- `tools/contract_battery.py` — 20 records in three buckets (must refuse / must keep / unverifiable without an anchor), 16/16 refusals, 2/2 legal records kept.
- `tools/mutation_score.py` — relational-operator mutation of the decision functions only, 92.6 % MSI.
- `batch.prev` — an RFC 9162 consistency proof, verified when a batch claims to extend the one before it; `tools/consistency_selfcheck.py` generates and verifies 780 `(m, n)` pairs and breaks five of them on purpose.
- `batch.prev.sth` — a signed tree head, signed over the RFC 6962 3.5 structure and verified against `--sth-key`, so the old root stops being something the record declares about itself; `tools/sth_sign.py --selfcheck` is 6/6.
- `tools/metamorphic.py` — six relations applied to all 66 fixtures (key order, an unknown publisher field, consistent id renaming with the root re-frozen, every timestamp moved a day, the same instants written at +00:00, claims and evidence reordered): 0 violations. The first run of the id relation failed on 42 fixtures — correctly, because the batch root binds item ids; the relation was fixed to re-freeze what binds them, which is the honest form of the test.
- `tools/outward_packet.py` / `tools/verify_packet.py` — one zip with the judge, fixtures and tools plus a Merkle manifest; `verify_packet.py` recomputes the root and runs seven checks (`receipt replays here` added last: the packet's own receipt is replayed against the packet's own checker and fixtures, no key needed), emitting a canonical receipt. The root proves intact transport, not authorship; no outsider has run it yet, and that is what it would take to move L1 evidence to L2.
- contract battery grown to 34 records: 28/28 refused, 4/4 legal kept, 2 open. A head must also name its signer: `key_id` is SHA-256 over the DER SPKI (RFC 6962 3.2), so a head cannot be re-attributed to a different key.
- 12 new fixtures, each with a written `why`: grantee not enrolled, scope absent, authority ref mismatch, unregistered stage, truly expired `+08:00` grant, legal `+08:00` production time, stage type mismatch, expiry == commit, claim exactly 8 characters, single-leaf batch, four-leaf batch with proofs for every leaf, produced exactly at commit.

## Added after the first merge (2026-12-03): the receipt names its checker

The 2026 portable-checked-result drafts bind a certificate to the artifact bytes, the predicate, the verdict, the evidence and **the exact checker implementation**. We had the first four and a version string for the fifth, which is not the same thing. Now:

- `uc30_receipt.json` carries `checker: {path, sha256, version}`, where `sha256` is over the checker's own bytes at import time.
- `checker` is inside the signed payload: `receipt_version`, `semantics`, `issued_at`, `subject`, `verdicts_digest`, `checker` — six fields.
- `--verify-receipt` compares `checker.sha256` with the bytes of the checker it is running, before it looks at the signature, and refuses:
  - a receipt produced by another build (`checker digest mismatch: …`);
  - a receipt with no checker digest at all.
- `tools/receipt_selfcheck.py` grew from 5 to 9 controls: a receipt from another checker build, validly re-signed with the same key, is still refused; a receipt with the `checker` block removed is refused; signature bytes altered in place are refused; editing commentary still does not break a receipt.

What this does not buy: an attacker who rebuilds the checker and the receipt together still passes, because both hashes then agree. The only thing that catches that is an external anchor on the root — unchanged, and still open.

`VERSION` stays `1.1.0`: no record is judged differently, so the record semantics and every fixture expectation are untouched. What changed is what a receipt says about the program that made it — and a receipt produced before this change will fail `--verify-receipt`, which is the intended answer.

## Added: `--replay` (2026-12-03)

A signature answers "who wrote this". It does not answer "is this still true here". `--replay <receipt>` re-runs the suite in front of the reader and compares four bindings — `checker_same_bytes`, `semantics_same_id`, `subject_same_size`, `verdicts_same_digest` — with **no key involved**, so a receipt signed by a stranger can be settled without trusting that stranger's key. `receipt_selfcheck.py` grew 9 → 11: a real receipt replays, and a receipt whose digest was edited does not. The negative control now covers three questions separately: who signed it, is it the same program, and is it still this result.

## Known, not fixed

- No signature verification: the receipt says `signed: false` and must not be read as an attestation.
- No external anchor: a root recomputed over a forged leaf set is indistinguishable from an honest one. That needs a transparency log or a published root, which is outside this repository's control.
- Three surviving mutants are equivalent at the verdict level: which detail item a malformed `state_version` names (`L277`), and two unreachable equality cases in the proof-verifier's bounds (`L121`). Written up in `docs/MUTATION.md`.
- Nobody outside this repository has re-derived the expected values. Every claim here is L1: we ran it. See `STATUS.md`.
