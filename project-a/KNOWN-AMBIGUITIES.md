# Known ambiguities — what draft-00 does not decide

> Update 2026-12-11: IMPLEMENTER-SUPPLEMENT.md now documents, author-side, the schemas and byte recipes this page found missing (S6/S7/S8/S10/S13/S15/S17 decidable; 17 code-vs-spec disagreements). A5/A6/A9 below describe draft-00 alone; the supplement governs the exercise, and the spec debts remain debts.

Read this before you start, not after you diverge. Each item says what the
specification says, what it leaves open, and either our ruling for this
exercise or **undecided**. Where it is undecided, choose, write the choice in
your receipt, and you will have improved the specification more than another
green run would.

Spec pins are in [README.md](README.md). Line references are to
`draft-zhao-uibc-evidence-chain-00.md` at `0f59859e`.

## A1. Canonical form is one line

Section 4: "UTF-8, keys sorted, no insignificant whitespace, no normalization
of string values." That is the whole definition. Undecided: number spelling
(`1`, `1.0`, `1e2`, `-0`, integers past 2^53), string escaping (`/` , control
characters, non-ASCII as UTF-8 or `\uXXXX`, lone surrogates), key sort order
(code point, UTF-8 bytes, or UTF-16 code units — these differ above the BMP),
duplicate member names before canonicalisation, and whether this is RFC 8785
(JCS) or merely resembles it. **It is not declared to be JCS.** An independent
implementer of a sibling format hit exactly this gap in December 2026 and had
to guess sorted keys, compact separators and unescaped UTF-8.

Ruling for the 58: the evidence root canonicalises a **sorted list of hex
strings**, so numbers, keys and unicode do not arise there. Sort the
`content_hash` strings lexicographically by ASCII, keep duplicates if two
entries share a hash, encode as a compact JSON array with no spaces, UTF-8,
and SHA-256 that. Anywhere else you must canonicalise an object (seal, chain,
checkpoint), state your form in the receipt. No canonical-form test vectors
exist yet; that is our debt, listed at the end.

## A2. "Exactly" five files, and then the optional ones

Section 3 says a package contains exactly five things and that undeclared
root entries are an S1 failure. The corpus packages also carry
`signatures/seal.json`, `evidence/merkle.json`, `evidence/chain.json`,
`evidence/anchors.json`, `evidence/policies.json` and `evidence/policies/…`,
none of which Section 3 lists or schemas. Their field shapes are observable
in the case bytes; their semantics are only sketched by the check table.

Ruling: those six locations are declared-by-the-format, not undeclared.
Anything else at the root is S1. Field-level semantics beyond the check table
are **undecided** — record what you assumed.

## A3. Field names in the spec and in the bytes differ

Section 3 gives `evidence/index.json` entries as `path`, `media_type`,
`content_hash`, `recorded_at`, `action_type`. The corpus entries carry
`evidence_id`, `type`, `path`, `content_hash`, `created_at`, `media_type`,
`note`. `manifest.json` and `identity.json` also carry `schema` and
`created_at` beyond the table. **The bytes win for this exercise**; the spec
table is stale and we know it. Unknown extra fields: undecided whether they
are ignored, or a strictness failure. We recommend ignoring unknown fields
and saying so, because refusing them makes every forward-compatible package
unverifiable.

## A4. Enums, types and formats are named, not enumerated

`status`, `agent_type`, `type`, lifecycle `event_type` and `actor` have no
value lists; "enum fields valid" (S2) and "actors authorised" (S3) therefore
cannot be implemented from the text. One of the six non-cases is precisely a
status token outside the vocabulary, where no check fired. Timestamps:
RFC 3339 is referenced, S12 wants real calendar dates and lowercase UUIDs,
and a case breaks the `Z` form — but offsets, fractional seconds, leap
seconds and lower-case `t`/`z` are undecided. Hashes: lower-case hex is
implied by cases 47/48, never stated.

Ruling: enforce what a case demonstrates (real calendar instant, `Z` form,
lower-case UUID, lower-case 64-hex digest), do not invent enum lists, and
list every value you accepted.

## A5. The seal: what exactly is signed?

Section 6: Ed25519 "over canonical package state", HMAC-SHA256 with the owner
key. The canonical state is never defined — which files, which fields, in
what order, with the seal file itself excluded how. Corpus seals carry
`algorithm`, `key_id`, `signed`, `signature`, `created_at`, and one fixture
says `"signed": "identity+manifest"` and `"created_at": "fixture"`.

This is the largest single gap in the pack. **Undecided, and we will not
pretend otherwise.** Consequences you should plan for: case 06 (`PASS`), case
17 (tampered seal) and case 36 (one bit flipped in an Ed25519 signature) may
not be decidable from the spec alone. If you cannot derive the signed bytes,
report S6 `INCONCLUSIVE` with that detail and file the receipt anyway — a
documented 55/58 with this named is a better result for the specification
than a guessed 58/58. Two of the six non-cases live here too: deleting the
seal and cutting the signature in half fired no check in the reference, which
means an absent seal and a truncated one are currently indistinguishable from
an unsigned package. We consider that a defect to fix, not a behaviour to
copy.

Key custody is clearer: a public key read out of the package under test proves
internal consistency only. Say in your receipt where your key came from.

## A6. Merkle, chain, anchors, policies, checkpoint, closure

S13–S18, S7, S8 and S10 are one line each. Undecided in the text: leaf and node
domain separation for the package tree (the transparency-log surface states
`SHA-256(0x00 ‖ bytes)` and RFC 9162 order; the package tree does not say it
is the same), what a leaf commits to, odd-node handling, `prev_digest` over
what bytes, the closing entry's shape, anchor resolution without a network,
policy digest scope, checkpoint head composition, and what S10 records when
it "does not verify" declarations.

Ruling: implement what the bytes make checkable (proof folding, digest
recomputation, continuity, sequence from 1), report the rest `INCONCLUSIVE`
with detail, and list each assumption. Case 29 — an anchor to a root we
cannot recompute — must not become `PASS` by omission.

## A7. S19 baseline defect, and what S19 is not

Sections 7.5–7.6 are the most precise part of the draft and still describe a
defect: the reference verifier at 0.5.0 records a freshness baseline for
packages whose overall outcome is `FAIL`, which Section 7.6 forbids. Whether
current code still does this is not established by this pack. **Implement the
text, not the defect:** only an accepted package sets a baseline; a marker is
never replaced by a head that cannot be placed; an unreadable state record is
not "no prior observation". S19 answers "have I accepted this exact head
before?" — not rollback, not freeze. No 58-case row scores it.

## A8. Check count and check identity

Draft-00 says nineteen checks in the abstract and lists nineteen in Section 5
(S1–S19, out of numeric order, S11 first because it runs before any parse).
STATUS.md records that this was closed on 2026-11-25 after S19 had no sentence
anywhere. Still open: the corpus exercises sixteen check IDs; S9, S16 and S19
have no expected row; Appendix D reserves error codes that the reference did
not emit at 0.5.0, so `detail` text is not a contract; and nothing says
whether a verifier may emit additional check IDs. Ruling: emit S1–S19 only,
put anything else in `detail`.

Ordering matters in one place: S11 runs before parsing. A duplicate member
name (case 12) that your JSON library silently collapses is a failure of the
library choice, not of the case. Most standard parsers collapse duplicates by
default — plan for a strict pre-scan.

## A9. Composition versus not-applicable

Section 5: any `FAIL` → `FAIL`; otherwise any `INCONCLUSIVE` →
`INCONCLUSIVE`; only all-`PASS` → `PASS`. Taken literally with S9/S16/S19
reported `INCONCLUSIVE` for want of inputs, nothing can ever `PASS`, including
case 06. The spec has no not-applicable value.

Ruling for this exercise, ours to defend or withdraw: checks whose triggering
material is absent from the package **and** was not supplied by the caller are
reported `INCONCLUSIVE` in the rows but excluded from composition; checks
whose material is present but unverifiable (unsigned seal, HMAC without the
key, unresolvable anchor) do compose. If you choose the literal reading,
say so — your case 06 will differ and that difference is the finding.

## A10. Root algorithm provisional; status page stale

STATUS.md (2026-11-25) calls the root algorithm provisional, says PyPI 0.5.0,
external nodes 0 and third-party receipts 0. Some of that has moved since
(PyPI 0.5.8; external reruns of other corpora exist), and the page has not
been updated. Do not cite it for current counts. The root being provisional
means a future revision may change it; your receipt is pinned to the hashes in
README.md, so it stays true about what you ran.

Also unreconciled: Section 7 gate outcomes (`REVOKED`, `DISPUTED`, `MISMATCH`,
`MALFORMED`, `UNVERIFIABLE`) versus the decision vectors' `ALLOW`/`DENY`/`HOLD`
versus the four-value profile. MAPPING.md is our current reconciliation, not a
spec amendment.

## A11. What is not checked at all

No behavioural evaluation; self-asserted timestamps until anchored; truncation
undetectable without an out-of-band head; key substitution undetectable
without an out-of-band key; **signing-key revocation and rotation are not in
draft-00 and not wired into the reference verifier as of 2026-12-11** — a
package sealed with a revoked key still verifies. Do not claim lifecycle
tamper-proofing from this exercise, and do not let us claim it either.

## Our debts, in the order they hurt an implementer

1. Define the signed bytes for S6, with vectors.
2. Canonical-form vectors: numbers, unicode, duplicate members, key order.
3. Schemas for the six optional locations; correct Section 3 field names.
4. Enum lists, or drop "enum fields valid".
5. A not-applicable rule in the spec, not only in this pack.
6. Cases for the six non-firing attacks, or a written decision that each is
   deliberately not a check.
7. Held-out cases, so a public corpus is not the whole test.
8. S9/S16/S19 fixtures with their out-of-band inputs.
