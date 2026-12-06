# Interoperability table

One row per requirement taken from a published text. Verdicts are `covered`, `analogous`, `absent`. A citation is a reference, not an endorsement: none of the bodies named here has seen this bench.

| row | source | where it comes from | verdict | what we have | why |
| --- | --- | --- | --- | --- | --- |
| `ITU-1` | ITU-T X.1254 | clause 8 (8.1 enrolment, 8.2 credential management, 8.3 entity authentication) | **covered** | interop/phase-map.json | All 19 of our cards are assigned to one of the three phases; the checker refuses a card with no phase. We state what we hold per phase and what we do not. |
| `ITU-2` | ITU-T X.1254 | clause 8.1, and the rule that the achieved level is the level of the weakest phase | **analogous** | gap-cards/gap_cards.json | We do not compute a level. We name the field that is missing at the phase where it is missing, and print no number that could be compared. This is the deliberate difference: a level hides which phase is short; a card does not. |
| `ITU-3` | ITU-T X.1254 | clause 6.6 mapping and 6.7 exchanging results | **analogous** | interop/conformance.json | This file is a mapping table, not a mapping engine: each row says covered / analogous / absent and why. It is a place to record disagreements about a mapping, which is what a mapping claim needs in order to be argued with. |
| `ITU-4` | ITU-T X.1254 | clause 10 threats and controls | **analogous** | security_check.py | We enumerate ten concrete attacks (edit a card, delete a card, truncate, rewrite a row, inject an instruction, flood, oversized plan, path-shaped field, restore from copy, lookalike script) and show the expected detection. These are attacks on our artifacts, not on a credential exchange; we do not cover authenticator compromise. |
| `VC-1` | W3C Verifiable Credentials Data Model 2.0 | clause 1.3 Conformance | **absent** | none | We are not a VC verifier and do not claim conformance to this specification. Our probe reads one English sentence, not a credential document, and its output is a shape (GAP / SUBJECT / HUMAN / EMPTY), not an error set. |
| `VC-2` | W3C Verifiable Credentials Data Model 2.0 | clause 4.9 Securing Mechanisms | **absent** | human_sign.py | We sign our own records and dossiers, and we do not sign credentials. The rule we took from this clause is structural: identify the mechanism in the artifact rather than assume it, so a record says demo key or holder key and a reader can tell which. |
| `VC-3` | W3C Verifiable Credentials Data Model 2.0 | clause 7.1 Verification algorithm, clause A.8 Status | **analogous** | probe.py | Our matcher is a written algorithm with no model and no key, and it returns a shape and never a verdict. Status: GAP-08 checks that a grant-current statement exists, it does not perform a revocation check. We took the sentence 'verification is not truth' as a design rule and print it on every reply. |
| `VC-4` | W3C Verifiable Credentials Data Model 2.0 | clause 8.11 Correlation during verification | **covered** | probe.py | The probe makes no network call, holds no identifier of the asker, and writes only the local output files the operator names. There is nothing in it that can tell a third party that a check happened. |
| `DID-1` | W3C Decentralized Identifiers | clause 5.4 Verification Methods (embedded or referenced, MUST carry id / type / controller) | **analogous** | gap-cards/gap_cards.json | GAP-19 asks whether a verifier was declared, and GAP-06/GAP-09 ask whether the grantee or producer was enrolled. We check the declaration exists; we do not resolve a DID document and do not validate key material. |
| `DID-2` | W3C Decentralized Identifiers | clauses 7.1 Resolution and 7.2 Dereferencing | **absent** | none | We have no resolver and no dereferencer. GAP-01 asks whether a registry root exists; that is a question about a missing object, not a resolution implementation. |
| `SCITT-1` | IETF RFC 9943 An Architecture for Trustworthy and Transparent Digital Supply Chains | section 5, roles: Issuer, Transparency Service, Relying Party; Receipt as proof of registration | **analogous** | locks.py | records/ledger-lock.json holds a row count, a head digest and per-row digests, so a replay detects truncation and in-place edits; that is a receipt-like artifact. We are not a Transparency Service and issue no COSE receipt; nothing here is registered with a third party. |
| `SCITT-2` | IETF RFC 9943 An Architecture for Trustworthy and Transparent Digital Supply Chains | section 1, content-agnostic statements | **covered** | probe.py | The matcher has no vocabulary of its own beyond the 19 fields it admits; anyone can add a check through import_plan.py without a new content type. This is a structural parallel, not an implementation of the RFC. |

| verdict | rows |
| --- | --- |
| covered | 3 |
| analogous | 6 |
| absent | 3 |
| total | 12 |

## The 19 fields by phase

| phase | cards | count |
| --- | --- | --- |
| enrolment | `GAP-01` registry_root, `GAP-02` duplicate_item, `GAP-03` inclusion, `GAP-06` grantee_enrolled, `GAP-09` producer_enrolled, `GAP-16` stakeholder_evidence | 6 |
| credential management | `GAP-04` claim, `GAP-05` state_version, `GAP-07` scope_present, `GAP-08` grant_current, `GAP-10` authority_ref, `GAP-11` scope_covers_act, `GAP-23` policy_ref | 7 |
| entity authentication | `GAP-12` order, `GAP-13` stage_declared, `GAP-14` stage_evidence, `GAP-15` stage_trace, `GAP-17` jurisdiction_evidence, `GAP-18` passport_subject, `GAP-19` verifier_declared, `GAP-20` independent_replay, `GAP-21` receipt_size_binding, `GAP-22` policy_eval | 10 |

## The theory difference, in one sentence

A standard gives a level number; we give the name of a missing field. A number hides which stage was short; a name does not. This is the `ITU-2` row, said once. Until 2026-12-02 the sentence was on the Chinese page only.

## What this does not prove

- `VC-1` is absent, so nothing here stands in for clause 1.3 Conformance.
- `VC-2` is absent, so nothing here stands in for clause 4.9 Securing Mechanisms.
- `DID-2` is absent, so nothing here stands in for clauses 7.1 Resolution and 7.2 Dereferencing.
- A citation is not a review. No working group, study group or editor named here has read this repo, and none of them would call this an implementation of their text.
- `analogous` means the shape is similar. It is not evidence of equivalence, and we have not run any conformance test suite.
- The mapping is ours. A reader who disagrees with a row should say which row and why; that is the intended use.

## Reproduce

```
python interop/conformance.py
```
