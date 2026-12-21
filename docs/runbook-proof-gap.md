# Runbook: run the proof-gap measurement yourself

**What this is.** One file, one command, no network, no keys, no third-party packages. It answers two
questions about `interop/proof_gap.py`:

1. how many hops in this repository's own delegation vectors carry any proof material;
2. whether a verifier built here catches a changed byte, a stale proof and a wrong key - and whether
   it still accepts a chain that widens its scope.

**What you need.** `python3` (3.10 or newer). Nothing else. The script imports
`interop/wimse_vectors.py` from the same tree and reads nothing outside it.

## The command

    python3 interop/proof_gap.py --check

## Expected output

The five lines below are the stable ones; the JSON above them is diagnostic and may gain keys.

<!-- expected output:begin -->
hops=22
proof material=0
structural cases=7 of 7
cryptographic cases=0 of 7
ok=true
<!-- expected output:end -->

## What each line means

- `hops=22` - baseline plus the seven adversarial cases, counted in hops.
- `proof material=0` - a hop counts as carrying proof material if it has a `sig`, `signature`, `mac`,
  `proof`, `jws`, `cose` or `keystream` field. Zero is the reason signature verification is not a task
  we skipped here: our records are not tokens.
- `structural cases=7 of 7` - each of the seven categories the WIMSE appendix names is rejected by the
  shape rules, for that category's own reason.
- `cryptographic cases=0 of 7` - no category is decided by cryptography, because there is nothing to
  cryptographically decide.
- `ok=true` - the six verifier facts and the runbook itself agree.

## When it fails

| what you see | look at |
|---|---|
| `proof material` not 0 | a vector in `interop/wimse_vectors.py` gained a proof-shaped field; the count is derived, so something changed in the fixtures |
| `our_mac_breaks_on_one_changed_number` false | `tamper()` edited a chain after proof attachment instead of before; the test is meaningless in that order |
| `a_widened_chain_carries_a_valid_mac` false | the widened chain is no longer structurally widened, so the demonstration lost its subject |
| `the runbook's expected output is ...` | this file's marked block is stale; regenerate it from the run, do not hand-edit the numbers |
| `docs/runbook-proof-gap.md is missing` | the runbook was deleted or renamed; the gate treats that as a failure, not a skip |

## Watch a fault happen

Five things can go wrong, and each can be provoked on a copy without touching the tree:

    python3 interop/proof_gap.py --fault

Expected output:

<!-- fault output:begin -->
material -> proof material=3
tamper-order -> our_mac_breaks_on_one_changed_number=false
widened -> and_still_fails_the_structural_checks=false
runbook -> the runbook's expected output is ['hops=22', 'proof material=0', 'structural cases=7 of 7', 'cryptographic cases=0 of 7', 'ok=true'], this run printed ['hops=23', 'proof material=0', 'structural cases=0 of 7', 'cryptographic cases=0 of 7', 'ok=true']
missing-runbook -> docs/runbook-proof-gap.md is missing, so a stranger has no expected output
<!-- fault output:end -->

Read them as: the left is what was broken, the right is what the gate then says. `crafted` is not among
them, because a fault we could stage by editing a file is not a fault a stranger can verify.

## Bring your own bad chain

The five faults above are ours. To bring yours, write a JSON file with a `chain` (a list of hops, each
with `issuer`, `subject`, `ops`, `ceiling`, `expires`, `parent`, `revoked`, `nonce`) and, optionally, the
`expect` name you think our rules should report. An example to start from:

    python3 interop/proof_gap.py --example-fault > my-chain.json
    python3 interop/proof_gap.py --fault-file my-chain.json

Expected output for that example:

<!-- foreign output:begin -->
chain hops=2
rejections=exceeded ceiling; widened scope
caught=widened scope
<!-- foreign output:end -->

Exit code 0 means your chain was caught under the name you stated. Exit 2 with "your chain was not
caught under the name ..." means our rules disagree with you about what is wrong with it - which is the
interesting case, and the one worth writing down: it is either a hole in our rules or a misunderstanding
on your side, and both are findings.

A missing field is reported by name before any judgement is made, so a broken file cannot be mistaken
for a chain our rules failed to catch. And the block above is compared on every run: change the example
in the script and the runbook fails until it matches again.

## What this does not prove

- That anyone else ran it. The run is ours, in our CI; `verification_method` in R18 says so.
- Anything about the draft's own test vectors. This file never fetches them and never claims to.
- That a signature is worthless. It shows the opposite in one direction - a valid proof over an
  unauthorized chain - which is the reason the table keeps the two questions apart.

## Per-case and per-hop proof coverage register

`interop/proof_coverage.py` turns the same 22 hops into a register: for each of the seven WIMSE-shaped
cases it records the expected proof type, the input object, the material (all four kinds `ABSENT`),
the verifier (none for the draft's format), the expected result, the structural result actually
observed, and the missing item; for each of the 22 hops it records the proof-shaped fields present
(none). It also lists the negative controls from the task list: tamper payload and wrong key were run
against our own HMAC construction and passed; wrong issuer, expired timestamp, wrong subject/scope
and replayed nonce are `NOT_RUN` because there is nothing to verify.

    python3 interop/proof_coverage.py --selftest
    python3 interop/proof_coverage.py --check

The `claim_gate` in `interop/proof_coverage.json` is **REFUSE**: while proof material is ABSENT and
no verifier for the draft's format exists, the register refuses any claim that the seven cases are
cryptographically verified. A proof-shaped field added to a fixture is counted, but it does not
raise `cryptographic_cases_verified` (still 0) or the gate.

## Upstream draft -02 vectors — a separate family, not our seven chains

The draft's Appendix B publishes a reference implementation and offline-verification vectors
(attenu-guard, Apache-2.0). `requirements.txt` pins `attenu-guard==0.23.0`. We replay the -02 set
and cross-check its cryptographic layers with our own standard-library HS256 verification:

    python3 interop/wimse_upstream_check.py --selftest
    python3 interop/wimse_upstream_check.py --check

Measured on 2026-12-21 (upstream commit 61fa604a, 39 vectors): the reference verifier agrees with
all 39 expectations; our independent checks confirm all 6 accept vectors carry valid HS256
signatures and matching par_hash, detect both par_hash_mismatch vectors, find the one
signature_invalid vector is an alg-not-accepted (HS256 not in its accepted_algs), and agree on the
3 expired vectors. `malformed` (17) and `not_narrower` (8) are only recorded as the reference
verifier sees them — we did not reimplement scope subsumption. Steps 6 (holder binding) and 7
(status list) are not scored by these vectors, and the HS256 keys are public test fixtures.

This does **not** promote ORB's seven own `interop/wimse_vectors.py` chains: they remain unsigned,
`interop/proof_coverage.json` still records all 7 ABSENT, `cryptographic_cases_verified` 0 and
`claim_gate` REFUSE. It is a separate upstream evidence family with its own result file
`interop/wimse_upstream_result.json`.

## Step 7 / revoked entry: visado's 27 status-list vectors

The 39 attenu-guard vectors score neither step 6 (holder binding) nor step 7 (revocation). Visado
(Rust, Apache-2.0) publishes 27 own status-list vectors for draft -03 §6 step 7 with
draft-ietf-oauth-status-list-21: accept 3, revoked 5, status_unknown 18, malformed 1.
`interop/wimse_status_vectors.json` is a copy of their `conformance/asor-status/vectors.json`
(commit `3068eb15…`; see `interop/WIMSE-STATUS-VECTORS-NOTICE.md`). Our independent Python
reimplementation checks the Ed25519 signature, typ/sub/times/ttl, the zlib bit-packed list, the
fetch history and the staleness rules:

    python3 interop/wimse_status_vectors.py --selftest
    python3 interop/wimse_status_vectors.py --check

All 27 outcomes and reasons match. This adds coverage for ORB's `revoked entry` case.
For the ASOR delegation chain `replayed token` still has no public vector, and step 6 has no vector
either. These are visado's own vectors, so this is an independent implementation scoring them —
not WIMSE conformance and not an outside review.

## Adjacent material: ezell interop-profile fixtures (not ASOR coverage)

A different WIMSE-adjacent draft, `draft-ezell-wimse-delegation-interop-profile` -01, does have
executable fixtures. Its working repo is
<https://github.com/webMethodMan/wimse-delegation-interop-profile> (23 JSON fixtures: 7 positive,
16 negative). Its reference verifier Citadel (<https://github.com/webMethodMan/citadel-protocol>)
ships a conformance test that runs a 22-fixture snapshot (4 positive, 16 negative, 2 retry) and
asserts every expected verdict. On 2026-12-21 that suite passed in a Rust 1.88 container
(`cargo test -p citadel-verifier --test wimse_interop_01`: 5 tests passed, including 22 seed
fixtures, 3 EMILIA stop cases and 3 concurrency/recovery tests; the newer 23-fixture set was not
re-run).

Those fixtures do exercise **DPoP holder binding** (POS-01, NEG-06 holder mismatch, NEG-07 ath
mismatch, NEG-08a, RUN-D replayed proof) and **single-use jti replay** (NEG-10a committed replay →
`grant-replayed`, RUN-D replayed proof → 401, NEG-10b/c in-flight and ambiguous retry), plus
revocation (NEG-11) and stale status (NEG-12). But they belong to the ezell profile — grant chain
and single-use jti semantics, not the `draft-asor-wimse-agent-delegation-chain` JWT chain — and
come from the same author family. They are therefore **not counted** in
`interop/proof_coverage.json` and do not change ORB's seven ABSENT chains. Using them would need
an adapter or an independent Python check of their semantics.
