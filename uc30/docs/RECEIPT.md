# The receipt, and what it is not

`python check_uc30.py --receipt` writes `uc30_receipt.json`:

```
{
  "receipt_version": "1.1.0",
  "semantics": "uc30-record/1.1",
  "issued_at": "2026-12-03T…Z",
  "subject": { "kind": "fixture-suite", "count": 66 },
  "verdicts_digest": "c86a3385…d380",            // digest_stable of this run
  "checker": {
    "path": "uc30/check_uc30.py",
    "sha256": "<sha256 of the checker's own bytes>",
    "version": "1.1.0"
  },
  "signed": false,
  "signature": null,
  "note": "UNSIGNED. … must not read it as an attestation …"
}
```

## Why it is unsigned, on purpose

A receipt that claims to be signed and is not would be worse than no receipt. So the file says `signed: false`, carries the warning in plain text, and the checker's docstring says the same: *a verdict here is a computation, not a record.*

The mechanism exists and is tested, though: `--sign-receipt <receipt> <key.pem>` signs the six fields that matter with an **external** Ed25519 key (the checker holds no key of its own), and `--verify-receipt <receipt> <pub.pem>` checks the signature against a key the reader already trusts *and* checks the receipt's `checker.sha256` against the bytes of the checker actually running. `--replay <receipt>` needs no key at all. `tools/receipt_selfcheck.py` is the negative control — eleven checks, 11/11:

```
sign                                              ok
a real signature verifies                         ok
editing a signed field is caught                  ok
a receipt replays against this suite              ok
a receipt whose digest does not match is not replayable ok
editing commentary does not break it              ok
the wrong public key is refused                   ok
a receipt from another checker build is refused   ok
...and the reason names a digest mismatch         ok
a receipt with no checker digest is refused       ok
altered signature bytes are refused               ok
```

Signed fields: `receipt_version`, `semantics`, `issued_at`, `subject`, `verdicts_digest`, `checker`. Everything else — the note, the signature itself — is commentary and is deliberately outside the signature, so correcting a typo in a warning does not invalidate a receipt, while editing a digest or a checker hash does.

## Why the checker's own bytes are now inside the receipt

A receipt that says "PASS 32 · FAIL 22 · NE 12" without saying which program produced those numbers can only be replayed by whoever holds the same build. The 2026 portable-checked-result drafts make this a first-class field: a certificate binds the artifact bytes, the predicate, the verdict, the evidence, **and the exact checker implementation**. We had five of six. With `checker.sha256` the statement is now falsifiable against a specific binary rather than against a claim about a version string, and `--verify-receipt` refuses a receipt whose checker does not match the file being run:

```
checker digest mismatch: the receipt was produced by 0f3a…, this is 9b21…;
a verdict cannot be replayed against a program other than the one that made it
```

This closes the one dimension where the field was unambiguously ahead of us. It does not make the receipt an attestation, and it does not help when both parties swapped the file: an attacker who rebuilds the checker and the receipt together is caught only by an external anchor on the root, not by this field.

## Replay: does the receipt still hold here?

A signature says who wrote a receipt. It does not say the receipt is still true on the machine in front of you. `--replay` is the other half, and it needs no key:

```
$ python check_uc30.py --replay uc30/uc30_receipt.json
{
 "ok": true,
 "checks": {
  "checker_same_bytes": true,
  "semantics_same_id": true,
  "subject_same_size": true,
  "verdicts_same_digest": true
 },
 "receipt": {"checker": "959222e151774ae1", "verdicts_digest": "c86a33859996833d"},
 "this_run": {"checker": "959222e151774ae1", "verdicts_digest": "c86a33859996833d", "records": 66}
}
```

Four bindings, each recomputed from the fixtures in front of the reader: the exact checker bytes, the semantics id, the suite size, and the verdict digest. A receipt that is correctly signed but describes a different suite, a different build, or a different result fails here. That is the difference between "someone signed this" and "this is still true" — and it is the case a reader can settle without trusting the signer's key at all.

## To become an attestation, three things this repository cannot supply by itself

1. **A signature** over the receipt by a key the reader already trusts — an HSM, a hardware token, or a CI OIDC identity bound to a short-lived certificate the way Sigstore does it. The signer must be outside the party being judged.
2. **An external anchor on the root.** A published root, a transparency-log inclusion, or an OpenTimestamps proof. Without one, a forger recomputes `batch.root` over a leaf set of their choosing and the checker agrees with them. RFC 9162 requires a client to verify the root against a signed tree head it trusts, never against the root the server handed it.
3. **A second party who re-derives the expected values.** Until someone who did not write these fixtures gets the same 32 / 22 / 12, "self-test green" only means the checker agrees with itself.

## How to use it

- Read it as evidence that *a* run happened, on *these* fixtures, with *this* checker build — reproducible offline by anyone, down to the checker hash.
- Do not read it as evidence that a real record was reviewed, that a regulator accepted it, or that an outsider agreed with the verdict.
- If you need an attestation, take the receipt to your own signer and log. Three fields pin everything worth pinning: `checker.sha256` (which program), `receipt_version` (which semantics), `verdicts_digest` (which result).

## Chain of custody, once signed

1. sign `{receipt_version, semantics, issued_at, subject, verdicts_digest, checker}`;
2. publish the signed receipt somewhere the relying party can fetch independently;
3. keep the checker file alongside: `--verify-receipt` now re-hashes it and refuses a mismatch, so a swapped checker is caught at verification time rather than by a reader noticing a version string;
4. when a record is judged, attach the per-record report row, not only the suite receipt.
