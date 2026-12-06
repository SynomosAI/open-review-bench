# AIVS, term by term, and one of its flows walked twice

The competitor table said of `draft-stone-aivs` that we had never walked one of its flows end to end - we compared field sets. This page is that walk. It maps the draft's own terms to the objects in this repository, and it traces one flow - verification - on both sides, step by step, so a reader can see where the two designs part.

The draft is `draft-stone-aivs-01`, published 4 September 2026, an individual submission with no IETF standing. We read it on 2026-12-07 and quote its own section numbers below.

## The terms

| AIVS (§2) | Our nearest object | Same thing? | Where it differs |
|---|---|---|---|
| Session - a bounded sequence of actions by one agent instance, keyed by `session_id` | a `subject` string in `records/all.jsonl`, which groups entries about one object of study | no | ours is a label a human writes; theirs is an identifier the format defines and a verifier can key on |
| Audit Row - one action with inputs, outputs, timestamp, cost, hash-chain fields (§4, 11 fields) | one line of `records/all.jsonl`, 12 fields including `digest`, `prev`, `proves`, `does_not_prove` | close, not equal | theirs carries per-action cost in cents and an `error` field; ours carries two lists saying what the entry does and does not establish, which is a different job |
| `row_hash` - SHA-256 over seven named fields (§3.1) | `digest` - `sha256:` over the canonical JSON of the whole entry | **no, and the difference is the point** | see the walk below: their seven fields exclude `inputs_json`, `outputs_json` and `error` |
| `prev_hash` | `prev` | yes | both are the previous row's hash, empty on the first row |
| Chain Hash - one SHA-256 over the concatenated row hashes (§3.4) | `head` in `records/ledger-lock.json` - the digest of the last entry | no | theirs combines every row hash into a new value; ours is the last entry's digest, which is only as strong as the chain behind it |
| `manifest.json` with `chain_hash`, `action_count`, `aivs_version` (§6.4) | `records/checkpoints.jsonl` - `rows`, `head`, `prefix_sha256`, `prev` | close | their manifest sits inside the bundle being verified and is itself only as good as the chain check; our checkpoint is the thing that catches a truncated ledger, which a valid remaining chain cannot |
| Ed25519 signature over the chain hash, `session_sig.txt` (§5) | `ORB-REPORT-0001.json.sig` over the report bytes, key `trust/keys/report-signing-2026.pub.pem` | yes in kind | theirs is optional and self-asserted; ours refuses to run without a revocation table beside the key |
| `verify.py`, stdlib only, inside the bundle (§6.7) | `offline_verifier/verify.py` | yes in kind | both run offline with no install; ours prints one line per fact and exits 0 only when every fact holds, theirs exits 0 on chain-plus-signature |
| AIVS-Micro - six fields, about 200 bytes, for one URL (§7) | nothing | **no** | we have no short form; this is one of the two flows still unmapped |
| `previous_bundle_hash` bundle chaining (§6.8) and `merkle_tree.json` (§6.9) | nothing | **no** | the other unmapped flow; our chain has no per-page tree |
| Exit codes 0 and 1 (§8.3) | 0 and non-zero | close | theirs collapses "signature library missing" and "signature wrong" into pass and fail; ours has a third outcome and says which fact failed |

## One flow, both sides: §8, verification

Their algorithm, in their order:

1. Read `audit_log.jsonl`, ordered by `id`.
2. For each row, recompute the hash over the seven fields of §3.1 and compare with `row_hash`; on a mismatch, FAIL at that row.
3. Compare the resulting chain hash with the one in `manifest.json`; if `aivs_version` says a pre-1.1 bundle, apply the older serialization instead.
4. Verify the Ed25519 signature over the chain hash; SKIP if the key is 64 zeros or the library is absent.
5. Exit 0 or 1.

Our nearest flow, in the order `offline_verifier/verify.py` runs it:

1. Read the file you named, and nothing else.
2. Recompute the digest and compare.
3. Check the signature against the key you named.
4. Look for the revocation table beside that key; if it is missing, stop - not a pass, not a fail, but "you cannot tell whether this key still counts".
5. Print one line per fact, then the verdict; exit 0 only when every line is ok.

Walking the two side by side gives three findings, and only the first is in our favour.

**Theirs checks less of each row than the name suggests.** Section 4.3 says so in its own words: only the seven fields of §3.1 enter the hash, and `inputs_json`, `outputs_json` and `error` are "informational" and "NOT part of the hash chain", because that lets them truncate outputs and redact inputs without breaking the chain. The stated purpose is privacy, and it is a defensible trade. The consequence is stated less plainly: the record of what the agent actually did - the URL, the form values, the page it got back - can be replaced wholesale, and every row hash still verifies. Their §9.2 admits fabrication at origin; this is narrower and sits inside the bundle format itself. Our digest covers the whole entry, including the sha256 of the evidence file, so the same edit moves the digest.

**Their version gate is a thing we do not have.** `aivs_version` selects which serialization a verifier must apply, so a bundle written under the older rule can still be read. Our digest rule has no selector: if the canonical form ever changes, an old verifier silently disagrees with a new entry and cannot tell a format change from tampering. We name this here rather than fixing it in the same breath, because changing the digest rule is a change to every record already written.

**Their signature is optional and their key is self-asserted.** §5.5 says a bundle may ship without a signature, and §9.2 says the public key is self-asserted with no PKI. We land on the opposite side of the same trade: our verifier will not report ok without a revocation table, and will not report ok if the key has been revoked before the signing time. Neither design is free - ours cannot verify anything from a sender who has not published a revocation table.

## What this walk did not do

We did not build a bundle with their reference implementation, and we did not run their `verify.py` on their artefacts. We read the draft and traced its algorithm against our own verifier's code. If a reader wants a stronger comparison than reading, the way to get it is to run their verifier on a bundle they produced and publish the output - and that receipt has to come from someone other than us.

No closure is recorded for the `aivs` row on this page. Two of its flows - Micro proofs and per-bundle chaining - are still only read, not walked, and the table says so.
