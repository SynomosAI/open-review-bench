# The trust root: what you need in order not to believe us

v2.0 asks for something narrower and harder than "be trustworthy": a reader should be able to check
a key result without trusting the project at all. That is a property of artefacts, not of intentions,
so this page names the artefacts and the exact command that checks them.

## The three objects

| object | file | what it is |
|---|---|---|
| the report | `reports/ORB-REPORT-0001.json` | one run: identifier, commit, engine version, rule version, evidence level, cases, evidence references |
| the signature | `reports/ORB-REPORT-0001.json.sig` | Ed25519 over the report's exact bytes, with the digest, the key id and the date |
| the public key | `trust/keys/report-signing-2026.pub.pem` | the half that is meant to be copied |

Nothing else is required. Not a clone, not an account, not a network connection, not this project's
code.

## The command

```
python offline_verifier/verify.py \
    --report ORB-REPORT-0001.json \
    --sig    ORB-REPORT-0001.json.sig \
    --key    report-signing-2026.pub.pem
```

It prints one line per fact, then `VERIFIED` or `NOT_VERIFIED`, and exits non-zero on the second.
`--json` prints the same thing as one object. It opens no socket; a self-check in the signing code
scans for the modules that would let it.

## Why the verifier is a second implementation

It shares no code with `reports/sign.py`. If they shared it, one bug would appear on both sides and
the two would agree about a false thing, which is worse than one of them being wrong. The verifier
parses the report itself, recomputes the digest itself, and has its own list of the fields a reader
needs.

## What the check can fail on, by name

- the signature names a key other than the one you were given;
- the digest in the signature is not the digest of these bytes;
- the signature does not hold over these bytes;
- a field the report needs is missing;
- an evidence reference carries no identifier or no digest;
- the report names no commit, or no rule version;
- the authorization status is a word this project does not use.

Each of these is printed with the reason. A check that says only "failed" makes the reader do the
work the check was supposed to do.

## What this does not solve

The key belongs to the maintainer. A signature proves that this key signed these bytes; it does not
prove the bytes are true, and it does not make the maintainer independent of the project. The one
thing that would: a second signer, holding a different key, whose signature covers the same report.
There is exactly one signer today, and that is a fact about the trust root, not a detail.

Reports withdrawn or superseded keep their signatures. A withdrawn report that still verifies is
still a report that was signed -- the lifecycle says what it is now, and the verifier says what it
was. The two answers are different on purpose.