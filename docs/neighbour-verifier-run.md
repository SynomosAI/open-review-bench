# Their verifier, installed and run

Seen on 2026-12-06. `docs/first-neighbour-run.md` judged four sentences a neighbour wrote. This page is
the next step: the neighbour's own code, downloaded from PyPI, unpacked, run, and written down. It is a
record of what the package needs and what it did, not a verdict on whether the receipts it verifies are
good.

## What was downloaded

```
python -m pip download allowly-receipt-format==5.1.0 --no-deps -d .
```

| Field | Value |
| ----- | ----- |
| File | `allowly_receipt_format-5.1.0-py3-none-any.whl` |
| Bytes | 36,346 |
| sha256 | `a8488f7c53d200ebbfa3f556f64ec84c6b5d136d520a42f4599b844db31dfd16` |
| Licence | Apache-2.0 |
| Declared source | `github.com/Allowly-AI/allowly-receipt-format` (spec in `tree/main/spec`) |
| Runtime deps | `PyJWT[crypto]`, `cryptography>=50.0.2`, `rfc8785` |

The digest matches the one recorded on 2026-11-03 in `docs/adjacent-works.md`. The file served today is
byte for byte the file that was fingerprinted then.

## What is inside

Seven modules: `verifier.py` (50,344 bytes, the largest), `policy.py`, `seal.py`, `evidence.py`,
`__init__.py`, plus metadata. Two console entry points:

```
allowly-receipt-verify   = allowly_receipt_format.verifier:main
allowly-policy-replay    = allowly_receipt_format.policy:main
```

There is no signing function in the package. `seal.py` exposes `hash_seal_json`, `hash_seal_value`,
`verify_seal_json`, `verify_seal_value` — hash and verify, not sign. This is stated in its own metadata:
"Reference Python verifier for the Allowly Receipt Format". A reference *verifier*, not a reference
implementation of the producer.

Consequence for anyone trying to check it the way we check ours: **the package cannot produce a valid
receipt, and it ships no sample receipt.** Without a workspace id from Allowly and a real receipt there is
no end-to-end path. That is a fact about the package, not a criticism of it — a verifier that could also
mint receipts would be a worse verifier.

## What one verification needs

Read from the CLI's own usage text:

```
verifier.py --workspace-id WORKSPACE_ID --trusted-key-fingerprint sha256:HEX
            [--export FILE] [--authorization-id ID] [--checkpoint-evidence FILE] [paths ...]
```

- `--workspace-id` (required)
- at least one `--trusted-key-fingerprint`, `sha256:` plus 64 lowercase hex over the decoded 32-byte
  Ed25519 key (required; repeat the flag for each rotation key)
- a receipt (`receipt.json`) or an export (`chain.jsonl`, `chain.jsonl.gz`)
- a `keys.json` document: an object with a non-empty `workspace_id` and a `keys` array

Exit codes are stated: 0 valid, 1 invalid evidence/checkpoint/chain, 2 usage error.

So the trust anchor is supplied by the caller. The verifier checks that a receipt was signed by a key the
caller already trusts, inside a workspace the caller already names. It does not decide whether that key
had the right to sign that decision — it cannot, and it does not claim to. In this repository's language
that is `GAP-07` (scope) and `GAP-06` (who was enrolled), and it is the same limit their §7.1 states in
prose: the receipt proves the signature, not the authority.

## What it actually did here

Two runs, because without a real receipt there is nothing else to run.

Without arguments:

```
$ python -m allowly_receipt_format.verifier
verifier.py: error: the following arguments are required: --workspace-id, --trusted-key-fingerprint
```

With a receipt-shaped file and an empty key document:

```
$ python -m allowly_receipt_format.verifier --workspace-id ws_test \
    --trusted-key-fingerprint sha256:0000...0000 r.json k.json
INVALID  keys document: keys document must be an object with a non-empty 'workspace_id' and a 'keys' array
$ echo $?
1
```

Both are the correct behaviours: it refused usage it could not check, and it named what was wrong instead
of printing "invalid signature" and leaving the reader to guess. Our own probe refuses the same way, and
that is worth saying plainly: on the two things both tools can be asked to do without credentials —
reject an empty invocation, and name the defect in a malformed document — the neighbour behaved well.

## What this does not establish

It does not establish that Allowly's receipts verify, that their format is sound, or that our bench is
better. It establishes four narrow things a reader can re-run in a minute: the file on PyPI today is the
file fingerprinted in November; the package is a verifier with no producer; a verification needs four
inputs including a trust anchor the caller supplies; and on malformed input it exits 1 with a specific
reason.

Reproduce:

```
python -m pip download allowly-receipt-format==5.1.0 --no-deps -d .
python -m pip install allowly-receipt-format==5.1.0 --target ./site
PYTHONPATH=./site python -m allowly_receipt_format.verifier
```

No account, no key, no workspace. The two runs above are everything that can be done without one.