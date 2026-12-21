# visado status-list vectors — provenance

`interop/wimse_status_vectors.json` is copied unchanged from visado's
`conformance/asor-status/vectors.json`:

- repository: <https://github.com/dyokto/visado>
- commit: `3068eb152fc8d4d2ccf8b9d196c6ed20e4bc14b3`
- file: `conformance/asor-status/vectors.json`
- sha256: `371b4fa0e4db01ab29e6ea7a5042dc5948ddd20596ba2ff015c5161873f8a144`
- licence: Apache-2.0 (visado `LICENSE` / `NOTICE`)
- suite: `visado-asor-status-vectors/v1`; 27 cases for step 7 of
  draft-asor-wimse-agent-delegation-chain-03 / draft-ietf-oauth-status-list-21.

Visado's own README says neither draft publishes vectors for step 7 — these are
visado's own. `interop/wimse_status_vectors.py` is our independent Python
reimplementation of that step-7 check (Ed25519 signature, typ/sub/times/ttl,
zlib bit-packed list, fetch-history and staleness rules); it is not a copy of
visado's Rust code and not a WIMSE conformance verdict.

Results on the 27 vectors: accept 3, revoked 5, status_unknown 18, malformed 1;
all 27 outcomes and reasons match. This adds coverage for ORB's `revoked entry`
case (the 39 attenu-guard vectors leave step 7 unscored). `replayed token` still
has no public vector.
