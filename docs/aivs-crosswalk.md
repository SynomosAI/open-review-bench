# AIVS, term by term, and one of its flows walked twice

The competitor table said of `draft-stone-aivs` that we had never walked one of its flows end to end - we compared field sets. This page is that walk. It maps the draft's own terms to the objects in this repository, and it traces one flow - verification - on both sides, step by step, so a reader can see where the two designs part.

The draft is `draft-stone-aivs-01`, published 4 September 2026, an individual submission with no IETF standing. We read it on 2026-12-07 and quote its own section numbers below.

## The terms

| AIVS (§2) | Our nearest object | Same thing? | Where it differs |
|---|---|---|---|
| Session - a bounded sequence of actions by one agent instance, keyed by `session_id` | a `subject` string in `records/all.jsonl`, which groups entries about one object of study | no | ours is a label a human writes; theirs is an identifier the format defines and a verifier can key on |
| Audit Row - one action with inputs, outputs, timestamp, cost, hash-chain fields (§4, 11 fields) | one line of `records/all.jsonl`, 12 fields; and the action log `records/actions_one_run.jsonl`, defined in docs/what-an-action-is.md | close, not equal | theirs carries per-action cost in cents and an `error` field; ours carries two lists saying what the entry does and does not establish. The action log is the closer object and is a command, not an operation |
| `row_hash` - SHA-256 over seven named fields (§3.1) | `digest` - `sha256:` over the canonical JSON of the whole entry | **no, and the difference is the point** | see the walk below: their seven fields exclude `inputs_json`, `outputs_json` and `error` |
| `prev_hash` | `prev` | yes | both are the previous row's hash, empty on the first row |
| Chain Hash - one SHA-256 over the concatenated row hashes (§3.4) | `head` in `records/ledger-lock.json` - the digest of the last entry | no | theirs combines every row hash into a new value; ours is the last entry's digest, which is only as strong as the chain behind it |
| `manifest.json` with `chain_hash`, `action_count`, `aivs_version` (§6.4) | `records/checkpoints.jsonl` - `rows`, `head`, `prefix_sha256`, `prev` | close | their manifest sits inside the bundle being verified and is itself only as good as the chain check; our checkpoint is the thing that catches a truncated ledger, which a valid remaining chain cannot |
| Ed25519 signature over the chain hash, `session_sig.txt` (§5) | `ORB-REPORT-0001.json.sig` over the report bytes, key `trust/keys/report-signing-2026.pub.pem` | yes in kind | theirs is optional and self-asserted; ours refuses to run without a revocation table beside the key |
| `verify.py`, stdlib only, inside the bundle (§6.7) | `offline_verifier/verify.py` | yes in kind | both run offline with no install; ours prints one line per fact and exits 0 only when every fact holds, theirs exits 0 on chain-plus-signature |
| AIVS-Micro - six fields, about 200 bytes, for one URL (§7) | nothing | **no** | we have no short form. The flow is built and verified below; the object still does not exist here |
| `previous_bundle_hash` bundle chaining (§6.8) and `merkle_tree.json` (§6.9) | nothing | **no** | built and broken below; we have no per-bundle chain and no per-page tree |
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

## The Micro flow, walked

The verification walk above reads their algorithm. This one runs: we built a Micro proof of the shape section 7.2 defines, signed the payload section 7.4 defines, and verified it, on 2026-12-07.

Six fields, and the payload they hash:

```
url                  https://datatracker.ietf.org/doc/html/draft-stone-aivs
dom_hash             sha256:d2d2dd52e79731014865840ccb47479977554bfe0ea92bbd145a5c26ab9fd188
timestamp            2026-12-07T09:41:00.000000000Z
scanner_version_hash sha256:<sha256 of offline_verifier/verify.py>
scan_origin          local
payload              url|dom_hash|timestamp|scanner_version_hash|scan_origin   (235 characters)
signature            ed25519:<base64 over the payload>
```

The key was generated for this walk; its public half is 64 hex characters, and anyone holding it can check the signature without our code. Four runs:

| What we did | Result |
|---|---|
| the proof as built | PASS |
| one nibble of `dom_hash` changed, signature untouched | FAIL |
| `signature` set to `unsigned` | SKIP |
| a URL containing a `|` | the payload splits into 6 parts instead of 5 |

Three things that only show up when you run it rather than read it.

**A skip is not a failure, and no exit code separates them.** Section 7.5 gives three outcomes - PASS, FAIL, SKIP - and section 8.3 defines exit codes only for full bundles. So a Micro proof that ships `unsigned` returns SKIP, and any caller that treats "not FAIL" as accepted will report an unsigned proof as verified. Their own field description says the value is `unsigned` "if no identity key is available", which is the common case for a badge rendered on demand.

**The pipe payload cannot be parsed back.** Section 7.4 joins five values with `|` and says all fields are used verbatim. A URL containing a literal pipe - rare, legal in a path - yields six parts. Verification from the JSON object is unaffected, because the verifier rebuilds the string from the fields; but anything that transports the string alone, which is what a DNS TXT record or an inline badge does, cannot split it back.

**What the signature covers is the DOM, not the score.** Section 7.1 lists an embedded score badge as a use case. The six fields bind a URL, a DOM hash, a time, a scanner version and an origin. They do not bind the number the badge displays. A reader of the badge is trusting the renderer, not the signature, for the score itself.

None of this is a defect in their design so much as the cost of a two-hundred-byte proof: it can carry five facts, and it carries exactly those five.

## The bundle chain, walked

Section 6.8 is one sentence of format and one of intent: each bundle may carry `previous_bundle_hash.txt`, the SHA-256 of the prior `.tar.gz`, and the series then forms "a tamper-evident sequence". We built two bundles to the section 6.1 layout, two rows each, chained the second to the first, and ran three things on 2026-12-07.

| What we did | Result |
|---|---|
| verify bundle 1 on its own (rows, chain hash, Ed25519) | PASS |
| verify bundle 2, whose `previous_bundle_hash` equals bundle 1's file hash | PASS, and the link matches |
| delete bundle 1, verify bundle 2 alone | PASS |
| re-pack bundle 1's identical contents with a different modification time, re-hash | **different hash** |

Two findings, and the second is the one that matters.

**The series can be truncated without a trace.** Delete the first bundle and the second still verifies: its rows, chain hash and signature are untouched, and `previous_bundle_hash` is a field nobody can check when the predecessor is gone. The draft's completeness claim in section 9.1 - no actions inserted or deleted - holds inside a bundle. Across a series it holds only if someone keeps the series, and the format gives no way to say how long it should have been. This is the same shape as the boundary the memory-integrity bench states about a lock stored beside the data it protects: the check is as good as the copy of the world you are handed.

**The link is a hash of a container, not of content.** `previous_bundle_hash` is the SHA-256 of the `.tar.gz` file. Gzip headers carry a modification time; tar headers carry one per entry. Re-packing the same audit log, the same manifest and the same signature reproduced a different hash in our run, so the link broke with nothing in the record changed. A recipient who re-packs what they were sent cannot recover the chain, and neither can an archive that normalises timestamps. Their section 6.8 is optional, so this costs nothing until someone relies on it - and then it costs the chain.

## What this walk did not do

We did not build a bundle with their reference implementation, and we did not run their `verify.py` on their artefacts. We read the draft and traced its algorithm against our own verifier's code. If a reader wants a stronger comparison than reading, the way to get it is to run their verifier on a bundle they produced and publish the output - and that receipt has to come from someone other than us.

All four of their components are now walked, and no closure is recorded for the `aivs` row. What the walk changed is what the gap says. It is no longer that we have not read them; it is that their unit is one action inside a session and ours is one instrument run on one case, and nothing in this table says what our equivalent of an action is. A crosswalk that stops at terms and flows leaves that unmapped, and that is the honest residue.

## The finest unit we can publish today

The previous section ended on a definition: `docs/what-an-action-is.md` says one action is one command, with its reads, its writes, its exit code and one line saying what was seen, chained by `prev`. Its instance, `records/actions_one_run.jsonl`, holds three such rows. One command per row is still coarser than one call: a command here decides twenty things.

`records/actions_one_evaluation.jsonl` is the same idea one level in. It holds 21 rows for the single case `fx_md_class3_pacemaker_vigilance`: one row per field the instrument decides, in the order the checker declares them (20), then one row for the verdict. Each row names the field, the status, the reason code where there is one, and the sentence the instrument gives for that field. Rows are chained by `prev` and each carries its own digest.

For this case the twenty field decisions are 13 `ok`, 1 `fail` (`state_version`, code `STATE_VERSION_MISSING`) and 6 `na` (the lifecycle extension does not apply to this fixture), and the verdict row says `FAIL` / `STATE_VERSION_MISSING`. The `na` rows are kept rather than dropped: a field that did not apply is a decision too, and a log that lists only the fields that spoke is a log that hides the ones that did not.

The log is not a copy of the report. `competitors/check.py` imports `uc30/check_uc30.py`, recomputes `fields()` and `check()` on the fixture, and requires the log to equal what the instrument decides today - same fields in the same order, same status and code, same verdict. Change one rule in the instrument and step 50 fails until the log is regenerated. That is the property that makes the log worth checking: it cannot drift from the thing it claims to show.

Two things it is still not, and both are the gap:

- **Their action is one call by one agent inside a session.** Ours is one decision inside one evaluation of one case. There is no agent, no session, no ordering across calls, and no cost.
- **The counts are not the same kind of number.** We publish 20 field decisions and 1 verdict for one case; they count calls made by an agent. Putting the two side by side would be arithmetic on two different units.

So the residue after this round is narrower and still real: the finest row we publish is one field decision, theirs is one tool call. No closure is recorded for the `aivs` row.

## The two units, made comparable

The previous section left an arithmetic objection: we publish a field decision, they count a call, and the two numbers are not the same kind of thing. Saying so is honest, but it left the relation asserted in prose rather than carried by the files.

`competitors/check.py` now compares the two logs against each other. The run log's rows that state a verdict for this fixture must agree with the evaluation log's verdict and with the exit code the instrument gives that verdict (`PASS` -> 0, `FAIL` -> 1), and the evaluation log must hold exactly one row per field the checker declares plus one verdict row. Change either log alone and step 50 fails.

What that buys is a sentence that a reader can check rather than trust:

- one command decides twenty fields and returns one verdict;
- one verdict is the joint result of those twenty decisions, thirteen of which were decided for this case and six of which were declared not applicable;
- calls: zero, because nothing here runs an agent.

So the relation between our unit and theirs is now stated in a form the repository enforces: our finest published unit is one field decision, twenty of which sit inside one command, one of which yields the verdict. Their finest unit is one call by one agent, and a call has no counterpart here at all - not a coarser one, none.

That is the residue after this round, and it is no longer an arithmetic problem. It is an object we do not have. A row claiming closure would have to point at a run in which an agent made calls that our instrument judged, and no such run exists.

Another walk, another honest non-closure for `aivs`.
