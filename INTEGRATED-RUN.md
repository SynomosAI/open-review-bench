# Integrated run: every layer, one record

## Entry

Start here: open a review-request issue with one sentence of claim and its evidence: https://github.com/SynomosAI/open-review-bench/issues/new/choose

The integrated run answers with one record: seven verdict lines, one per layer. To run the layers yourself, start with `aitb demo` and `aitb selftest` (AITB-Bench), then the case suites, then `probe.py --selftest` in this repo.

One pass tests a claim from every layer we have. Each layer keeps its own verdict; no layer's pass covers another layer's gap. A missing layer is recorded as not run, never as pass. Missing evidence is not a pass.

| Layer | Question | Instrument | Verdict scope |
|---|---|---|---|
| 0. Provenance | Is this the artifact claimed? | Commit SHA, digest, DOI, environment fingerprint | Identity of the artifact |
| 1. Instrument | Can the checker turn red? | AITB-Bench (`aitb demo`, `aitb selftest`) | The tool itself |
| 2. Cases | Do the cases pass? | UC30 lifecycle suite; uibc conformance corpus (58 cases); PCCP-Bench when its second annotator lands | The cases run |
| 3. Silent failures | Does anything fail silently? | silent-failure-catalog patterns SF-001 to SF-016 as negative controls | The failure modes checked |
| 4. Claim | Is the evidence enough for the claim? | This bench: probe plus scoped verdict, 13-field report | The claim as stated |
| 5. External rerun | Does it hold on a machine we do not control? | Independent rerunner, public issue record | Reproducibility |
| 6. Release surface | Does the published surface match? | Registry version, provenance, lab bundle, logged-out link check | The published artifact |

Rules:
- Layer 0 runs first: no verdict attaches to an unidentified artifact.
- Layer 1 runs before any green is recorded: an instrument never seen red does not produce a green worth recording.
- Layer 3 records a pattern match with its SF id; a silent pass is a failure, not a pass.
- Every layer records: command, commit, environment, exit code, verdict line.
- The record ends with one verdict line per layer, then the claim verdict. Verdict words stay PASS, FAIL, INCONCLUSIVE, each with its scope.

## Known gaps (recorded, not hidden)

- No second implementation yet: cross-implementation agreement cannot be claimed until Project A lands (target 2027-01-31).
- No independent witness or external timestamp in the loop yet (bench R2/R3).
- PCCP-Bench has no second annotator yet; its layer stays not run.
- silent-failure patterns do not each have a runnable check yet.
- AITB-Bench has no uibc-core preset and is not on PyPI yet.
- This bench still matches some evidence at string level.

## First integrated record (2026-12-05, re-measured 2026-12-05 23:1x on DESKTOP-IGJBTUB)

- Layer 0: bench clone db31ef5 (this commit's parent); AITB-Bench at `D:\Workbuddy\00-总控台\bench`; silent-failure-catalog main 4026213.
- Layer 1: `aitb selftest` 4 PASS / 0 FAIL, exit 0, run `20261205T231221_selftest` (three negative controls turned red as designed, the real pass stayed green). `aitb demo` **does not run**: `demo` is not a preset name (`FileNotFoundError: 找不到 preset 'demo'`), so the command printed on this page was wrong until today and is now recorded as wrong rather than quietly deleted.
- Layer 2: both suites **executed here on 2026-12-05**, not quoted. UC30: `python uc30/run.py` -> `receipt v1 host=windows-amd64 python=3.13.18 commit=db31ef5 self_test=66/66 battery=28/28+4/4+2open coverage=38/38 sth=6/6 meta=6/0 consistency=ok replay=true signing=ok packet=skipped defects=0 result=PASS`. uibc conformance corpus 0.5.8: fetched `conformance/uibc-conformance-0.5.8.zip` (389,203 bytes, 462 entries, archive sha256 `a5c0e5b703ee8dd9293844d759df9cf2fad2b865c9271c98c7548393ddf71ffc`), ran `python run.py` against the bundled verifier -> `strict 58/58`, cases 58, verifier 0.5.8, manifest `fc2b5782f6ec`, at 2026-12-05T15:41:27Z, Windows-10-10.0.19045, Python 3.13.18; the run wrote `receipt.json`, and that receipt says in its own words that it is a run record, not a certification and not an independent audit. The workflow now runs both suites as steps and fails the build if either `strict 58/58` or the UC30 checks do not hold, so these two numbers can no longer drift away from the code. The archive digest is pinned here so a re-download that differs is visible, not silently accepted.
- Layer 3: catalog entry merged 2026-12-05 (PR #61, all 6 checks passed); per-pattern run pending.
- Layer 4: `probe.py --selftest` 18/18, including seven paraphrase cases and two negative controls. `probe.py --concept-rate` reports the number the paraphrase cases are for: 7 of 7 paraphrases reach their card, 0 of 4 negative controls are matched, false-match rate 0.000 on that set — and the file prints its own weakness beside the number, that one negative control had to be reworded after it matched a field name (`receipt` appears in `receipt_size_binding`), which is exactly the weakness a field-and-pattern matcher has. The set is small and self-labelled, so the number bounds optimism rather than measuring understanding.
- Layer 5: outside records stand at **zero**, and the number on this line is now produced by the workflow from `claims/outside_receipts.jsonl` rather than typed. Two outsiders came inside two days and neither ran this bench (#24 a review request about the requester's own standard, #25 a run report about `rats-verifier-outcome-fixtures`); an earlier record on this page said "2 people, 2 run reports", which was our error and is corrected in REPORTS.md.
- Layer 6: uibc-core 0.5.8 is on PyPI; provenance and lab bundle still open, recorded as such; `publish_parity.py --selftest` 13/13.

Verdicts: provenance PASS; instrument PASS within scope (`selftest` only, `demo` unavailable); cases PASS for UC30 (66/66) and PASS for the uibc corpus (strict 58/58, run under the corpus's own bundled verifier); silent-failure layer registered, pattern run pending; claim layer ready; external rerun NONE (zero outside runs of this bench; two visitors, neither ran it); release surface FAIL until provenance and lab bundle land. No layer covers another.

Reproduce layer 2 without an account or a package install:

```bash
curl -sSLo uibc.zip https://github.com/zhaoxinghua09-cell/uibc-core/raw/main/conformance/uibc-conformance-0.5.8.zip
mkdir uibc-conf && cd uibc-conf && unzip -q ../uibc.zip && python run.py   # expect: strict 58/58
```


## Reuse in your own repo

Call the workflow from your own repository; no issue here is required:

```yaml
jobs:
  integrated:
    uses: SynomosAI/open-review-bench/.github/workflows/integrated-run.yml@main
```

Security: the workflow is public and runs in your repository with your token. It needs no secrets and asks only for contents: read and issues: write. Pin a commit SHA instead of main if you want the code frozen.

Records: a reused run writes its record in your repository. Nothing is sent here automatically. To put the record on the public wall, open a review-request issue here with the run link; the record then stands in both places.


## Questions people ask

- Is it safe to run? The workflow is public, runs in your repo with your token, needs no secrets, and asks only for contents: read and issues: write. Pin a commit SHA if you want the code frozen.
- Does my code leave my repo? No. A reused run stays in your repo; nothing is sent here unless you file the run link on the wall yourself.
- What does PASS mean? It means the evidence covers the claim as stated, within the named scope. It is not a certificate and not a promise about anything outside that scope.
- What if it says HUMAN or INCONCLUSIVE? That means the evidence is not enough to decide. Missing evidence is not a pass; add the missing piece and run again.
- What does it cost? The bench is free. A reused run uses your own GitHub Actions minutes.
- Can I use it on a private repo? Yes. The record stays private with your repo until you choose to file a public link.
- Who owns the record? You do. Filing it on the wall lists it publicly with your link; not filing keeps it yours alone.
- What if the bench is wrong? Say so on the issue. A defect found in the bench counts as a result and is recorded on the wall.
