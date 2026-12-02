# The receipt, and what it is not

`python check_uc30.py --receipt` writes `uc30_receipt.json`:

```
{
  "receipt_version": "1.1.0",
  "semantics": "uc30-record/1.1",
  "issued_at": "2026-12-02T15:51:39Z",
  "subject": { "kind": "fixture-suite", "count": 64 },
  "verdicts_digest": "21a54ce4…856a4",   // digest_stable of this run
  "signed": false,
  "signature": null,
  "note": "UNSIGNED. … must not read it as an attestation …"
}
```

## Why it is unsigned, on purpose

A receipt that claims to be signed and is not would be worse than no receipt. So the file says `signed: false`, carries the warning in plain text, and the checker's docstring says the same: *a verdict here is a computation, not a record.*

The mechanism exists and is tested, though: `--sign-receipt <receipt> <key.pem>` signs the five fields that matter with an **external** Ed25519 key (the checker holds no key of its own), and `--verify-receipt <receipt> <pub.pem>` checks it against a key the reader already trusts. `tools/receipt_selfcheck.py` is the negative control — five checks, 5/5:

```
sign                                       ok
a real signature verifies                  ok
editing a signed field is caught           ok
editing commentary does not break it       ok
the wrong public key is refused            ok
```

Signed fields: `receipt_version`, `semantics`, `issued_at`, `subject`, `verdicts_digest`. Everything else — the note, the signature itself — is commentary and is deliberately outside the signature, so correcting a typo in a warning does not invalidate a receipt, while editing a digest does.

To become an attestation the receipt still needs three things this repository cannot supply by itself:

1. **A signature** over the receipt by a key the reader already trusts — an HSM, a hardware token, or a CI OIDC identity bound to a short-lived certificate the way Sigstore does it. The signer must be outside the party being judged.
2. **An external anchor on the root.** A published root, a transparency-log inclusion, or an OpenTimestamps proof. Without one, a forger recomputes `batch.root` over a leaf set of their choosing and the checker agrees with them. RFC 9162 requires a client to verify the root against a signed tree head it trusts, never against the root the server handed it.
3. **A second party who re-derives the expected values.** Until someone who did not write these fixtures gets the same 31 / 22 / 11, "self-test green" only means the checker agrees with itself.

## How to use it

- Read it as evidence that *a* run happened, on *these* fixtures, with *this* checker version — reproducible offline by anyone.
- Do not read it as evidence that a real record was reviewed, that a regulator accepted it, or that an outsider agreed with the verdict.
- If you need an attestation, take the receipt to your own signer and log. The two fields worth signing are `receipt_version` + `verdicts_digest`: together they pin the code version and the result, and a signature over them cannot be silently re-used for a different suite.

## Chain of custody, once signed

1. sign `{receipt_version, semantics, verdicts_digest, issued_at}`;
2. publish the signed receipt somewhere the relying party can fetch independently;
3. keep the checker file alongside, so `checker_sha256` in the report can be re-checked;
4. when a record is judged, attach the per-record report row, not only the suite receipt.
