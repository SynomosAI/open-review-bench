# Candidate Issued Copy receiver vectors for recordweb/rwp #64

**Candidate only.** Not RWP test vectors, not adopted by anyone, not a VC
implementation, not eddsa-jcs-2022 conformance. Issue
[recordweb/rwp #64](https://github.com/recordweb/rwp/issues/64) opens a
discussion, before a Call for Consensus, on whether the Issued Copy
(Chapter 17.3) should be a W3C Verifiable Credential or a profile of one,
with six questions. These files offer the receiver judgements as artifacts
the editors can argue over, keep, change, or discard. The decisions stay
with the RWP editors and the CfC; every choice they have not made is a named
parameter in the vector file, not an answer baked into code.

## What changed from the model

`recordweb-issued-copy.py` (2026-12-11) judged eleven cases, but whether
proof or key material was present, the status and its age, embedding, and
signed origin were arguments to a Python function, the key was fresh every
run, and there was no Record DID field to swap. Here each case is a complete
JSON artifact the checker parses: embedded Version or hash reference, proof
or no proof, key material and its anchor or neither, status evidence with a
real `checked_at`, an unsigned Record DID finding aid, and the receiver
context. Signatures are real Ed25519 through OpenSSL, hashes are real
SHA-256, timestamps are fixed, and the test key is published on purpose so
anyone can regenerate the file byte for byte — or forge it, which is what
the anchor cases are about.

## Run it

```
python3 recordweb_candidate_check.py
python3 recordweb_candidate_redteam.py
python3 recordweb_candidate_generate.py
```

Standard library plus the `openssl` command, no network. Measured
2026-12-11 on Linux x86_64, Python 3.12.3, OpenSSL 3.0.13, same operator,
own expected values; no other platform tested.

- Eleven cases, **11/11** as expected: 1 ALLOW, 5 REFUSE, 4 NOT EVALUABLE,
  1 STALE. The five REFUSE cases are the negative controls; a checker that
  always says ALLOW scores **0/5** on them.
- A signature-only baseline — ALLOW iff the proof verifies — disagrees with
  the expected verdict on **5/11** cases (stale status, revoked issuance,
  revoked key, swapped unsigned DID with origin claimed, correctly signed
  hash-only reference). That gap is the whole argument: a valid signature
  shows who issued what, not whether it can be relied on now.
- Red team **11/11**: unanchored embedded key, an attacker re-signing an
  extended copy with a fresh key under the issuer's name, fresh status
  about a different Version, a duplicated wrapper date disagreeing with the
  signed one, status evidence from tomorrow, status never checked, the two
  priority collisions, and two parameter prices stated rather than hidden —
  the same signed copy at exactly `validUntil` is STALE under an exclusive
  reading and ALLOW under an inclusive one, and switching the anchor
  requirement off lets the unanchored copy pass.

## The undecided choices, as parameters

Executed by the checker, so flipping one changes a verdict you can see:
`valid_until_boundary`, `status_budget_hours` (receiver policy, not
specification), `key_anchor_required`, `origin_location`,
`subject_embedding_required_offline`, `duplicated_fields_must_equal_signed`.

Recorded in the vector file with the candidate used here and the
alternatives, because no receiver check can execute them: mandatory,
optional, or additional serialisation (no VC wrapper is built here at all,
so the cases survive any answer to question 1; a wrapper would need its
own proof over the credential and a verifier checking both); Chapter 11
StatusAssertions versus a `credentialStatus` pointer; whether `issuedTo`
may become `credentialSubject.id`; whether `issuedAt` really means
`validFrom`; the final proof construction; and the verdict names
themselves.

## Honest limits

The proof construction is named `candidate-eddsa-jcs-sha256-v0` — Ed25519
over SHA-256(proof configuration) concatenated with SHA-256(signed
document), base64 proof value — precisely so nobody mistakes it for
eddsa-jcs-2022, whose context handling and multibase encoding are not
implemented here. Canonicalisation covers strings, booleans, null, arrays
and objects with ASCII keys, and refuses numbers rather than guess at
RFC 8785 number formatting; it is not a full RFC 8785 implementation. The
Version shape is simplified (one primary representation, an issuance block,
parents, `versionHash`) and the `versionHash` input set is this candidate's,
not a claim about RWP's. Status evidence is one field standing in for
whichever mechanism the CfC picks, and it is not itself signed here — a
real profile would have to say who asserts status and how that assertion is
checked, and these vectors do not test it. Content is synthetic. Same
operator, own expected values: this shows the cases are executable and the
parameters bite, and nothing about any RWP or VC implementation.

## Where the shape comes from

The bench checks receiver-side judgements: what can the party holding a
record actually establish from it, with missing evidence never counting as
a pass and negative controls in every run. The three laws behind that habit
are in §1 of the Lifecycle Governance Doctrine — registry (LGD-I, who this
is: issuer, subject and addressee are different parties, and an unanchored
key names nobody), evidence (LGD-II, what was done and why: hashes that
recompute, a status check that carries when it happened, return what was
signed), and gates (LGD-III, who allowed it to change: reliance is judged
at the moment of use, and a revoked or stale copy does not pass because its
signature is beautiful):
https://github.com/zhaoxinghua09-cell/lgd-theory/blob/3288f40fbc29413ee2904e383a29c8bf0f85d85e/docs/LGD-Lifecycle-Governance-Doctrine-EN-v1.0.md#L21-L27

ALLOW / REFUSE / NOT EVALUABLE / STALE is this bench's profile, not a term
from that text and not RWP's:
https://github.com/SynomosAI/open-review-bench/blob/f51ab9d10cf81513f694f5965254bd9a1e68d1f9/FOUR_VALUE.md#L5-L14

If a case should judge differently under RWP's intent, that disagreement is
the useful output. Corrections in public are welcome, especially from the
editors; if the CfC settles a shape, these cases can be re-cut against the
real thing and the result left as a public record either way.
