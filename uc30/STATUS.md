# STATUS — what is true, what is only claimed

Written 2026-12-02. Every number below is reproducible with the commands in the last section, offline, on the fixtures in this directory.

## Measured

| metric | value |
|---|---|
| fixtures | 64 (52 original, expectations unchanged, + 12 new) |
| fields per record | 20 |
| report slots | 64 × 20 = 1280 |
| verdicts | PASS 31 · FAIL 22 · NOT EVALUABLE 11 |
| field-level | fail 24 · ne 13 · na 217 · ok 1026 |
| reason codes exercised | 18 |
| `--metric` | decided 53 · cannot determine 11 (equals PASS+FAIL / NOT EVALUABLE) |
| digest_stable | `21a54ce488958dfdbe47f0e1d4c6dddb4d0080879e8592691ac0414f5cf856a4` |
| contract battery | 28 / 28 refused · 4 / 4 legal kept · 2 open by design |
| mutation score | 88.0 % (22 killed / 25 valid; 2 invalid, 3 equivalent) |
| field coverage | 20 / 20 fields carry at least one non-N/A finding |
| reason codes | 38 defined, 38 reachable by a fixture or battery case |
| batch chaining | RFC 9162 consistency proof verified when `batch.prev` is present; 780 (m, n) pairs generated and verified |
| outsider packet | `tools/outward_packet.py` builds one zip; `tools/verify_packet.py` recomputes its manifest root and runs six checks, printing a receipt a stranger can send back. No outsider has run it yet. |
| metamorphic | 6 relations over 64 fixtures (key order, unknown field, id spelling, uniform time shift, UTC notation, ordering): 0 violations |
| signed tree head | a `batch.prev.sth` is verified against a key the run is told to trust (`--sth-key`), and the head must name the key it came from (RFC 6962 3.2 key id); `tools/sth_sign.py` signs one over the RFC 6962 3.5 structure |
| receipt signature | sign/verify mechanism tested 5/5; published receipt unsigned |

## Evidence level

**L1 — we ran it.** Nothing here has been confirmed by a second party.

- No outsider has re-derived a single expected value. The contract battery and the fixtures were written by the same author as the checker.
- No external anchor exists: a root recomputed over a forged leaf set passes (battery cases C09, C11).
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
| mutation testing | MSI ≥ 80 % on decision code, equivalents analysed | 88.0 %, three equivalents written up | only relational operators; no statement/logical mutants |
| ReviewBench-style blind review | 200+ cases labelled by people who did not write them | 0 such cases | the single largest gap, and not one a script can close |
| held-out twin set | a second suite the author never sees | none | would need an outside custodian |

## Open, in priority order

1. **Outside eyes.** One reviewer who did not write the fixtures, re-deriving expected values from the written defect descriptions only. Until that happens, every "green" here is self-agreement.
2. **Anchor.** Publish `digest_stable` somewhere the record cannot rewrite, or get a timestamp proof; then C09/C11 stop being open by design.
3. **Key distribution.** A signed tree head can now be verified, but the key that makes it trustworthy is supplied by whoever runs the check. Nothing here says which key a FG-TIDA reader should hold, and the CLI will not fetch one.
4. **Signature verification.** The checker judges records; it does not verify who signed them. A record that asserts a signature is currently neither checked nor refused — worth a field.
5. **Real, de-identified records.** All 64 fixtures are synthetic. A single real record (de-identified, with consent) would test the taxonomy far harder than twelve invented edge cases.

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

Expected: `64/64 as expected`, 1280 slots, decided 53 / cannot determine 11, digest `21a54ce4…856a4`, `26/26`, `88.0 %`, `36/36`, `5/5`.

## Not done here, and why

Packaging and CI are done (`ci_step.yml`, `docs/`). **Publishing is not**: this machine has no GitHub credential (no `gh` login, no token, no vault entry for GitHub), so the commit could not be pushed from here. The S0–S8 pre-publication gates, the AITB strict run and the standing check all live on the home machine and were not run either. What exists is a package that is ready to be pushed, not a published claim.
