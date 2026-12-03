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
| external anchor | `uc30/uc30_anchor_20261203.txt` + `.ots`: submitted to four public calendars 2026-12-03, **pending Bitcoin confirmation**; the file states the digest and says an anchor proves existence, not correctness |

## Evidence level

**L1 — we ran it.** Nothing here has been confirmed by a second party.

- No external anchor has **confirmed**: a digest of the 2026-12-03 verdicts was submitted to four public OpenTimestamps calendars and the proof is in the repository, but it is pending Bitcoin confirmation. Until it confirms, the permitted wording is "submitted to a public calendar", not "timestamped" and not "anchored to Bitcoin" (`docs/external-anchor.md`).
- No outsider has re-derived a single expected value. The contract battery and the fixtures were written by the same author as the checker.
- No anchor covers the **batch root**, and a root recomputed over a forged leaf set still passes (battery cases C09, C11). The pending stamp is over a digest of the verdicts, which is a different object and does not close those two cases.
- The receipt is unsigned by design and says so.
- Anything stronger — L2 independent re-run, L3 outsider-written cases, L4 external anchor, L5 regulator/standards-body acknowledgement — has not happened and is not claimed.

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
2. **Anchor.** Publish `digest_stable` somewhere the record cannot rewrite, or get a timestamp proof; then C09/C11 stop being open by design.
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

Packaging and CI are done (`ci_step.yml`, `docs/`). **Publishing is not**: this machine has no GitHub credential (no `gh` login, no token, no vault entry for GitHub), so the commit could not be pushed from here. The S0–S8 pre-publication gates, the AITB strict run and the standing check all live on the home machine and were not run either. What exists is a package that is ready to be pushed, not a published claim.
