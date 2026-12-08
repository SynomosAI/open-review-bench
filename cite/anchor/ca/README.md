# The pinned roots

Two DER certificates, kept as bytes, downloaded on 2026-12-09 from `https://cacerts.digicert.com/`:

| file | subject | sha256 fingerprint | not after |
| --- | --- | --- | --- |
| `DigiCertTrustedRootG4.crt` | CN=DigiCert Trusted Root G4 | `552f7bdcf1a7af9e6ce672017f4f12abf77240c78e761ac203d1d9d20ac89988` | 2038-01-15 |
| `DigiCertTrustedG4RSA4096SHA256TimeStampingCA.crt` | CN=DigiCert Trusted G4 TimeStamping RSA4096 SHA256 2025 CA1 | `281734d4592d1291d27190709cb510b07e22c405d5e0d6119b70e73589f98acf` | 2037-03-22 |

`cite/chain.py` ends a walk only at a certificate in this directory, and it matches the root by fingerprint
as well as by subject, so a file swapped under the same name does not pass.

The token in this tree chains through **the intermediate carried inside the token**, not through the second
file above: that file is pinned because a later token from the same authority may chain through it, and
pinning only what today's token needed would make the next walk fail for the wrong reason. The record
`ORB-REPORT-0001.anchor.json` says which root the walk actually ended at.

What pinning here does not establish: that DigiCert is trustworthy, or that this fingerprint is the one the
world relies on. It establishes that the walk ends at a named, fingerprinted certificate that is committed,
so a reader who disagrees can say exactly which byte they disagree with.

`openssl` is not installed on the machine that produced this walk; the verification is `cite/chain.py`'s own
DER reader and RSA check. Where `openssl` exists, `python cite/chain.py --selftest` cross-checks with it and
says so; here it records `openssl is not on PATH here` and the walk stands on its own arithmetic.