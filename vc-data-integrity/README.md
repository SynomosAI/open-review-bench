# VC Data Integrity receiver checks (eddsa-jcs-2022)

Standalone receiver checks for W3C Verifiable Credentials Data Integrity 1.0
(https://www.w3.org/TR/vc-data-integrity/), prompted by Michael Herman's
UU Pando III review (2026-12-10) and its two live findings:

- w3c/vc-data-integrity#391 (opened 2026-12-03): §5.7 says the protected data
  is the transformed data, but the cryptosuite Verify Proof sections return
  the unsecuredDocument — a possible confusion attack when the two diverge.
- w3c/vc-data-integrity#390 (opened 2026-12-02): the 1.1 editor's draft
  dropped two @context-handling steps the JCS suites used to perform.

## What it runs

8 cases, four values with priority REFUSE > NOT EVALUABLE > STALE > ALLOW:

1. Valid eddsa-jcs-2022 proof — ALLOW
2. Tampered credentialSubject after signing — REFUSE
3. #391 confusion: signature valid over transformedData, returned
   unsecuredDocument differs — REFUSE
4. Missing verificationMethod / key — NOT EVALUABLE
5. VerificationMethod revoked — REFUSE
6. Stale proof (created 2024, 24h budget) — STALE
7. Unknown cryptosuite — NOT EVALUABLE
8. Legacy Ed25519Signature2020 shape, no cryptosuite — NOT EVALUABLE
   on the eddsa-jcs-2022 path

Negative controls: cases 2, 3, 5 are REFUSE — a verifier that always
answers ALLOW scores 0/3 on them.

## Run it

Requires Python 3 and OpenSSL (`openssl` on PATH). No bench code is
imported; only Python stdlib + the openssl CLI for Ed25519.

```
python3 vc_di_check.py
```

Expected: 8 cases — 1 ALLOW, 3 REFUSE, 3 NOT EVALUABLE, 1 STALE; exit 0.

## Honest limit

This models the eddsa-jcs-2022 proof shape with a freshly generated
Ed25519 key. It is not yet a run against published W3C DI-EdDSA test
vectors. The next step is to run the same four-value judgement against
the actual test vectors and file the result as a public bench record.
