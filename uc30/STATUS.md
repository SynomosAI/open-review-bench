# STATUS — what is true, what is only claimed

Written 2026-12-02. Every number below is reproducible with the commands in the last section, offline, on the fixtures in this directory.

## Measured

| metric | value |
|---|---|
| fixtures | 66 (52 original, expectations unchanged, + 14 new) |
| fields per record | 20 |
| report slots | 66 × 20 = 1320 |
| verdicts | PASS 32 · FAIL 22 · NOT EVALUABLE 12 |
| field-level | fail 24 · ne 13 · na 217 · ok 1026 |
| reason codes exercised | 18 |
| `--metric` | decided 54 · cannot determine 12 (equals PASS+FAIL / NOT EVALUABLE) |
| digest_stable | `c86a33859996833d83d141052b0455467d55742d05176ac21a5bbe29ed1cd380` |
| contract battery | 28 / 28 refused · 4 / 4 legal kept · 2 open by design |
| mutation score | 92.6 % (25 killed / 27 valid; 2 invalid, 2 equivalent) |
| field coverage | 20 / 20 fields carry at least one non-N/A finding |
| reason codes | 38 defined, 38 reachable by a fixture or battery case |
| batch chaining | RFC 9162 consistency proof verified when `batch.prev` is present; 780 (m, n) pairs generated and verified |
| outsider packet | `tools/outward_packet.py` builds one zip; `tools/verify_packet.py` recomputes its manifest root and runs seven checks -- the seventh replays the packet's own receipt against the packet's own checker, no key needed -- printing a receipt a stranger can send back. No outsider has run it yet. |
| metamorphic | 6 relations over 66 fixtures (key order, unknown field, id spelling, uniform time shift, UTC notation, ordering): 0 violations |
| signed tree head | a `batch.prev.sth` is verified against a key the run is told to trust (`--sth-key`), and the head must name the key it came from (RFC 6962 3.2 key id); `tools/sth_sign.py` signs one over the RFC 6962 3.5 structure |
| receipt signature | sign/verify/envelope/replay mechanism tested 11/11; published receipt unsigned |
| receipt → checker | receipt carries `checker.sha256`; `--verify-receipt` refuses another build, a missing digest, and altered signature bytes |
| receipt replay | `--replay <receipt>` re-runs the suite with no key and compares checker bytes, semantics id, suite size, verdicts digest |
| external anchor | `uc30/uc30_anchor_20261203.txt` + `.ots`: **confirmed in block 978575, 2026-12-03 04:42 UTC** (second calendar: block 978577); the file states the digest and says an anchor proves existence, not correctness |

## Evidence level

**L1 — we ran it, with one date now fixed externally.** Nobody has re-run it.

- The **fingerprint** carries a confirmed external anchor: block 978575, 2026-12-03 04:42 UTC, via four public calendars and `BitcoinBlockHeaderAttestation(978575)` inside `uc30/uc30_anchor_20261203.txt.ots` (a second calendar committed the same digest in block 978577). That fixes *when* this digest existed. It says nothing about whether the verdicts are right, and it does not move L2 or L3.
- No outsider has re-derived a single expected value. The contract battery and the fixtures were written by the same author as the checker.
- No anchor covers the **batch root**, and a root recomputed over a forged leaf set still passes (battery cases C09, C11). The confirmed stamp is over a digest of the verdicts, which is a different object and does not close those two cases.
- The receipt is unsigned by design and says so.
- Anything stronger — L2 independent re-run, L3 outsider-written cases, L5 regulator/standards-body acknowledgement — has not happened and is not claimed. L4 is now true only in the narrow sense "a digest of these verdicts existed by 2026-12-03 04:42 UTC".

Being explicit about this is the point. A repository that prints "16/16" without saying who wrote the 16 is selling a number, not an assurance.

## Where this stands against the practices it borrows from

| practice | what the best version does | here | gap |
|---|---|---|---|
| SCITT (RFC 9943 / 9942) | signed statements, transparency service, receipt binds statement to log | verdict + `signed:false` receipt | no signature, no transparency service |
| Certificate transparency (RFC 9162) | tree hash, inclusion/consistency proofs, client verifies root against a trusted STH | tree hash + inclusion proofs, verified per leaf | no STH, no consistency proofs, no trusted root |
| Sigstore bundle | everything needed to verify travels with the artefact | fixtures self-contained; one JSON per record | no identity binding, no bundle format |
| SLSA / in-toto | verify signature and subject digest before predicate | digest binding and subject checks | no signature layer to verify |
| JSON Schema 2020-12 | `format-assertion` actually asserts dates | dates parsed to UTC in code; schema shipped for authors | schema not used as the gate (deliberate: keeps granular codes) |
| mutation testing | MSI ≥ 80 % on decision code, equivalents analysed | 92.6 %, two equivalents written up, and two dark branches closed by new fixtures | only relational operators; no statement/logical mutants |
| ReviewBench-style blind review | 200+ cases labelled by people who did not write them | 0 such cases | the single largest gap, and not one a script can close |
| held-out twin set | a second suite the author never sees | none | would need an outside custodian |

## Open, in priority order

1. **Outside eyes.** One reviewer who did not write the fixtures, re-deriving expected values from the written defect descriptions only. Until that happens, every "green" here is self-agreement.
2. **Anchor.** Done for the verdict digest: confirmed in block 978575. Still open for the **batch root** — C09/C11 stay open until a root a stranger recomputed is itself stamped.
3. **Key distribution.** A signed tree head can now be verified, but the key that makes it trustworthy is supplied by whoever runs the check. Nothing here says which key a FG-TIDA reader should hold, and the CLI will not fetch one.
4. **Signature verification.** The checker judges records; it does not verify who signed them. A record that asserts a signature is currently neither checked nor refused — worth a field.
5. **Real, de-identified records.** All 66 fixtures are synthetic. A single real record (de-identified, with consent) would test the taxonomy far harder than twelve invented edge cases.

## Reproduce

```
python check_uc30.py --self-test
python check_uc30.py --report
python check_uc30.py --metric
python check_uc30.py --stable-check
python check_uc30.py --receipt
python tools/contract_battery.py
python tools/mutation_score.py
```

Expected: `66/66 as expected`, 1320 slots, decided 54 / cannot determine 12, digest `c86a3385…d380`, `28/28` refusals with `4/4` legal and 2 open, `92.6 %`, `38/38` codes, `6/6` signed-head checks.

## Not done here, and why

Packaging, CI and publication are done (`ci_step.yml`, `docs/`, `publish/inventory.json`); this repository is public and its CI runs the packet build. **Not done**: the S0–S8 pre-publication gates, the AITB strict run and the daily standing check live on another machine and were not run here, so nothing in this repository is presented as having passed them. Publication of artefacts is not the same as an assurance claim.
