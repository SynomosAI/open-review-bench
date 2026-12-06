# A report you can check without believing us

The claim this page exists to make honest: a reader should be able to decide whether a report is
intact without asking the project, opening an account, or being online.

Three files make that possible. The report. Its signature, an Ed25519 signature over the report's
exact bytes. The public key, one small file meant to be copied. `offline_verifier/verify.py` takes
those three and prints one line per fact -- the key matches, the digest matches, the signature holds,
the fields are present, every evidence reference carries an identifier and a digest, the commit and
the rule version are named. It exits non-zero when any one of them fails, and it says which.

The verifier is deliberately a second implementation. It imports nothing from this repository and
shares no code with the signer. Two implementations that share code agree about a bug; two that do
not, do not.

Editing one byte after signing breaks it, and so does changing `summary` from `GAP` to `PASS` -- both
are in the signing code's self-test, because both are the obvious thing to try.

So is a signature that is cryptographically valid but made with somebody else's key: the self-test
generates a second key, signs this report's exact bytes with it, and requires the verifier to refuse.
It refuses because the record names a key that is not the published one -- the case a naive verifier
passes, since every byte it checks is in order.

## What it still cannot do

The key is the maintainer's. A signature says this key signed these bytes; it does not say the
result is true, and it does not make the signer independent. Independence needs a second signer with
a different key over the same report. There is one signer today.

And a report that verifies is a report that was signed -- not a report that is current. Withdrawal
and supersession live in the lifecycle record; the signature answers a different question, on
purpose.
