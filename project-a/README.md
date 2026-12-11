# Project A: second implementation pack

Implement a UIBC package verifier from the specification and this pack,
without reading the reference implementation first. That separation is the
point: a second implementation that copied the first proves only that the
code can be copied.

**Status, honestly (2026-12-11): this pack is assembled and cold-start
tested, but no outsider has been invited yet and no second implementation
exists.** The specification is a local, non-normative draft-00. It is not an
Internet-Draft, not a standard, and not submitted anywhere. Several things
an implementer needs are under-specified; they are listed, not hidden, in
[KNOWN-AMBIGUITIES.md](KNOWN-AMBIGUITIES.md). If you hit one, that is a
finding about our specification, and we want it in your receipt.

## Pinned inputs — the target does not move

| Input | Pin |
|---|---|
| Specification | https://github.com/UIBC/spec/blob/0f59859e9adf14baa62e224dec243088de9e8d1b/spec/draft-zhao-uibc-evidence-chain-00.md |
| Spec commit | `0f59859e9adf14baa62e224dec243088de9e8d1b` (UIBC/spec, 2026-11-25 line) |
| Spec file SHA-256 | `3eb71bfada239e128d3454071d71110b70dc6508f77804c89f591999c6587725` (17,114 bytes, 347 lines) |
| Spec STATUS.md | https://github.com/UIBC/spec/blob/0f59859e9adf14baa62e224dec243088de9e8d1b/STATUS.md — SHA-256 `1fe848840e087ee0e939095cdb3023f8eea2d14de0253a872a0b5dc5d5e28b8b` — read it; its gap rows are part of the exercise |
| 58-case corpus | `conformance/cases/` + `conformance/manifest.json` in UIBC/uibc-core at `c3d9a4bcbeeef1e2e3274a1fa914bb625d2c933a`; manifest SHA-256 `fc2b578242f6ec064db8de687d5b380c4a41d4bea7c7013091c5cd094e070af7` |
| 58-case archive | https://raw.githubusercontent.com/UIBC/uibc-core/c3d9a4bcbeeef1e2e3274a1fa914bb625d2c933a/conformance/uibc-conformance-0.5.8.zip (direct download; a GitHub blob page is HTML, not the zip) — SHA-256 `a5c0e5b703ee8dd9293844d759df9cf2fad2b865c9271c98c7548393ddf71ffc` |
| Larger archive (separate corpus, do not conflate) | `uibc-conformance-0.7.0.zip`, **200 cases**, SHA-256 `fbdb7b80d341f9fd7761b201175fdcfde40b3f227f1426f95184730865604602` |
| Runner | `tools/run_conformance.py` at the same uibc-core commit, SHA-256 `2b480b3b82def57c618f4f1417d5aa265d0eac4d2626918d8eb205008b676916` |
| Four-value profile | [../FOUR_VALUE.md](../FOUR_VALUE.md), mapped in [MAPPING.md](MAPPING.md) |

Verify a hash before you build on it: `sha256sum <file>`. If a hash does not
match, stop and tell us — do not implement against a moving target.

### Blindness warning about the archives

Both archives contain `uibc_core.pyz`, the reference verifier, so the suite
can run on a machine with nothing installed. **If you want your run recorded
as blind, do not open, extract, decompile or read that file, and do not read
`uibc_core/` in the repository.** Extract only `cases/`, `manifest.json` and
the runner. State in your receipt exactly what you had and had not seen; both
answers are recorded as you state them, and a non-blind run is still useful —
it is just labelled differently.

Note also that `manifest.json` carries expected verdicts and expected check
IDs. A run that tuned against the expectations is not blind either. The
cleanest order is: implement from the spec and the case bytes, freeze your
verifier, then score.

## What you implement

A command that takes one package directory and prints one JSON object:

```json
{"result": "FAIL", "checks": [{"id": "S4", "result": "FAIL"}]}
```

`result` is `PASS`, `FAIL` or `INCONCLUSIVE` (the spec's three values;
[MAPPING.md](MAPPING.md) says how they sit in the four-value receiver
profile, and why they are not the same layer). Full interface, exit codes
and the second, transparency-log surface: [ADAPTER-PROTOCOL.md](ADAPTER-PROTOCOL.md).

Scope for this exercise: the 58 package cases. Checks that need material the
corpus does not supply (an out-of-band head for S9, an RFC 3161 token for
S16, a freshness state record for S19) cannot be scored here and must report
`INCONCLUSIVE`, never `PASS`. The 7 decision vectors and the 200-case
archive are follow-on corpora, named in [CASES.md](CASES.md), not silently
folded into the 58.

## Acceptance, and what is not acceptance

Acceptance for the title "second implementation" is all of the list below.
A partial receipt is welcome, published and credited, but it is recorded as
partial — the cold-start log is right that blurring the two helps nobody.
Labels: **blind** (spec + supplement + example, no source, no answer key
before freezing), **bytes-assisted**, **recipe-assisted**, **non-blind**,
**partial**, **corpus-tuned**. State yours; we record it as stated.


- All 58 cases scored by the pinned runner, default rule **and** verdicts
  reported per case (see CASES.md: the default rule cannot tell three stubs
  apart, so per-case verdicts are required in the receipt).
- The 6 correct packages not refused; the 52 mutated ones refused with at
  least one expected check named.
- Negative controls in your own receipt: what an always-`PASS` and an
  always-`FAIL` stub score on your setup.
- Every ambiguity you had to resolve, listed with the ruling you chose.
- Receipt filed as an issue on
  https://github.com/SynomosAI/open-review-bench using
  [RECEIPT-TEMPLATE.md](RECEIPT-TEMPLATE.md), with commit, command, platform
  and toolchain. Missing evidence is `INCONCLUSIVE` / NOT EVALUABLE, never a
  pass.

Partial implementations are welcome and recorded as partial. A verifier that
does S1/S4/S5/S11/S12 well and says so teaches us more than a claim of 58/58
with no rows.

## Toolchain rules

- Any language. A language different from the reference (Python) is worth
  more, because shared library behaviour — JSON parsing above all — is
  exactly where silent agreement hides.
- Same-author implementations do not count as the second implementation.
  Neither does an AI run operated by us. An AI implementation operated by
  you counts as yours, if you state the model and what it was given.
- No network at verification time. Anything needing a live endpoint is not a
  vector here.
- Held-out cases: none exist yet. All 58 are public and can be overfitted,
  which is why the receipt asks for your ambiguity rulings and why we will
  say plainly, in any record, that the corpus was public.

## One-minute check of our side

```bash
git clone https://github.com/SynomosAI/open-review-bench && cd open-review-bench && git checkout b51c710c54f1c50d8fe665cad80a52eb73a3d294
python3 four_value.py --selftest   # expect: four_value self-test 30/30
```

UC30 medical line, measured 2026-12-11 (fresh clone, Python 3.12.3, Linux,
`cryptography` installed): `self_test 82/82`, battery 28/28 + 4/4, coverage
38/38. Without `cryptography` it fails and says so. Bench acceptance was
65/71 on 2026-12-11 — a registration round is owed, so we do not call the
bench all-green. UIBC: https://github.com/UIBC/uibc-core

## Files in this pack

| File | What |
|---|---|
| [CASES.md](CASES.md) | the 58 cases, expected verdict and checks per case, scoring rules, stubs |
| [ADAPTER-PROTOCOL.md](ADAPTER-PROTOCOL.md) | exact command/JSON interface, both surfaces |
| [MAPPING.md](MAPPING.md) | spec three values ↔ four-value receiver profile ↔ peer vocabularies |
| [KNOWN-AMBIGUITIES.md](KNOWN-AMBIGUITIES.md) | what the spec does not decide, with our ruling or "undecided" |
| [RECEIPT-TEMPLATE.md](RECEIPT-TEMPLATE.md) | the record to file, field by field |
| [IMPLEMENTER-SUPPLEMENT.md](IMPLEMENTER-SUPPLEMENT.md) | schemas, byte recipes and attribution matrix, author-side, written after the cold start |
| [COLD-START-LOG.md](COLD-START-LOG.md) | our own cold-start test of this pack and every question it raised |
