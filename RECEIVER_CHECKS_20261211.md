# Receiver checks added 2026-12-11

Two standalone, rerunnable models. Four values throughout:
ALLOW / REFUSE / NOT EVALUABLE / STALE, priority
REFUSE > NOT EVALUABLE > STALE > ALLOW. Missing evidence is never a pass.
No keys or secrets are included; the RecordWeb model generates a fresh
Ed25519 key locally at run time.

## `jewel-fixtures.py` — version evidence at commit (bench #34)

Per-branch fixtures for FG-TIDA use-cases #33 (upstream model update
invalidates derived payment authority mid-chain). Each of ten synthetic
cases carries submission, model update, commit, grant/model versions,
issuer status at commit, and the receiver decision — including an update
that arrives after commit, where the lawful commit-time decision is
preserved. The verdict function replicates `four_value.py`; the
event-record layer around it is new fixture code proposed for #34, not
something the bench already had. It tests the receiver's decision given
the evidence, not how a suspension signal reaches the receiver.

```bash
python3 jewel-fixtures.py          # expect: fixtures 10/10, exit 0
python3 jewel-fixtures.py --json   # full records
```

Stdlib only. Negative controls executed in the script: always-ALLOW 3/10,
submission-time-only 5/10, retroactive 4/10. Determinism: 100 runs, one
output hash `088afe8dd5b115f13815a42697b755a97b70a5643297e4addaa38b54c721df12`.
Script SHA-256 `aa37b333d78897f2e65faa9134379d8aa223f7ddf17559244fa3ddeb0af21320`.

## `recordweb-issued-copy.py` — RecordWeb RWP Chapter 17 Issued Copy

Receiver checks for an Issued Copy as a VC 2.0 profile (recordweb/rwp#64):
the issued Version kept unchanged, `contentHash` and `versionHash`
recomputed, an eddsa-jcs-2022-shaped Ed25519 proof verified with OpenSSL,
and `validUntil`/status freshness judged separately from the signature.

Honest limit: a model of the Chapter 17 shape with a fresh key and a JCS
approximation for string/bool documents — not a run against published RWP
or DI-EdDSA test vectors, and the `versionHash` input set is simplified.

```bash
python3 recordweb-issued-copy.py   # needs openssl; expect 11 cases
```

Expected: 1 ALLOW, 5 REFUSE, 4 NOT EVALUABLE, 1 STALE; five negative
controls, so an always-ALLOW checker scores 0/5 on them. Signed-bytes
SHA-256 `19b84f4b6f8cd80afe8ec144cb070f29bb1aadb93750b0d6f5fed994f6e82a5f`
(deterministic; verdicts are not key-dependent).
Script SHA-256 `42d200ab31a5e8d79059db2bce2914ea3ca63407f0417410449d0d2877e259ef`.

Counterexamples welcome in public, especially any case where the priority
order gives the wrong next action.
