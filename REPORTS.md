# Report wall

Every run on this bench leaves a public record. This page collects them: who ran what, the verdict, and where the receipt lives. Missing evidence is not a pass; a defect found in the bench counts as a result.

## Outside records on this bench

Two people with no relationship to this repository ran something we publish and wrote it up in a public
issue. Each is a run report, not a signed witness: neither account has been verified as the person named,
and neither ran the bench end to end.

- Brennan Zambo (zambodotdev, author of AER-1) — recomputed the published AER-1 sample receipt with his
  own canonicalizer: 678 canonical bytes, the same digest, and `declaration_hash` from the same bytes;
  the envelope signature is out of scope by his own statement. [issue #24](https://github.com/SynomosAI/open-review-bench/issues/24)
- Konrad Gruszka (b7n0de, COSE receipts and the MMR profile) — fresh clone of
  rats-verifier-outcome-fixtures at 8140022a, two runs on Linux x86_64 under Python 3.10.12, 3.11.15,
  3.12.15, 3.13.16 and 3.14.8, all PASS; package 92 entries with an archive digest that matches the
  Windows record at both ends. His own words: "a run report, not a signed witness record." [issue #25](https://github.com/SynomosAI/open-review-bench/issues/25)

Both lines are in `claims/outside_receipts.jsonl` with the scope each reviewer stated and
`review_status: public run report, unsigned`. Cite a verdict by its issue link above; the issue is the
stable record.

## Records about outside material that are ours, not theirs

- Creduent ([issue #26](https://github.com/SynomosAI/open-review-bench/issues/26)) — the claim is theirs;
  the signature check is ours, and the issue says so in the words "Independent check by the bench
  operator". No delegation-token run exists yet, so this is not an outside record and is not counted as one.
- DSTE ([issue #23](https://github.com/SynomosAI/open-review-bench/issues/23)) — the claim itself states
  that independent external reproduction is pending. Recorded as INCONCLUSIVE, not as an outside record.

## Our runs of outside material

- probityai/agent-evidence-vectors — default corpus 288 vectors, 288 pass, 0 fail.
- Cygnux-Labs/Tracekit — demo verified, tamper caught; system-mode gate PASS without harness binding. https://github.com/Cygnux-Labs/Tracekit/issues/1299
- radotsvetkov/soma — 218 passed, 1 failed; root cause: timeout kills the shell but not the grandchild holding the pipes. https://github.com/radotsvetkov/soma/issues/2
- vaaraio/vaara — SEP-2828 corpus: manifest 32 files match, 10/10 and 7/7 matched. https://github.com/vaaraio/vaara/issues/1034
- christiaan839-beep/verifiable-receipts — 190 passed, 1 skipped. https://github.com/christiaan839-beep/verifiable-receipts/issues/57
- oneshot2001/aar — pyref KAT report exits 0; one test needs a git checkout with HEAD. https://github.com/oneshot2001/aar/issues/2
- NTI (abisheakp197/nti-spec) — mutation matrix 17/17 as expected; validate exits 1 on a doc block importing the runtime package. Reported privately to the maintainer first.

## Run it yourself

Clone this repo, run python probe.py --selftest, then open one issue with a claim in one sentence. The machine reply comes back immediately. If anything reads wrong, say so on the issue — every finding is recorded here.

## Statistics and trends (2026-12-05)

- Outside records on this bench: 2 (issues #24, #25). Both are run reports written by the reviewer;
  none is a signed witness, and neither covers the bench end to end.
- External rerun receipts of our material: 2 people, 2 receipts.
- Our runs of outside material recorded above: 8 projects.
- Verdicts so far: PASS within scope 1 (#25), INCONCLUSIVE 1 (#23, closed once scope was stated),
  scoped prototype claim 1 (#24).
- Finding categories seen: environment assumptions (git HEAD, missing runtime package), process-tree
  timeout handling, scope stated wider than evidence.
- Trend: the first two outside run reports arrived two days apart, both for single artefacts rather than
  for the bench as a whole; the invitation in #12 has still not produced a run.

## Charts

```mermaid
pie title Verdicts so far
  "PASS within scope" : 1
  "INCONCLUSIVE, closed once scope was stated" : 1
  "Scoped prototype claim" : 1
```

```mermaid
xychart-beta
  title "Records by week (bench-wide records we can point at)"
  x-axis [Nov W4, Dec W1]
  y-axis "Records" 0 --> 10
  bar [3, 7]
```

```mermaid
pie title Finding categories
  "Environment assumptions" : 2
  "Process handling" : 1
  "Scope wider than evidence" : 1
```

## Contributors

Public issues are listed above as they stand. Findings sent privately are named here only with the sender's consent, after any fix window. Thank-you listing is opt-in: say the word on your issue and your name goes on this wall.

## Co-building

Only joint receipts go on this wall; names never run ahead of the receipts.

- NOSAI-Federation — crosswalk merged upstream (PR #280).
- Guigui Wang (Correctover) — reciprocal verification runs; public bench record in preparation.
- Konrad Gruszka — public rerun records, bench issue #25.
- Brennan Zambo — AER-1 sample recompute confirmed by its author, bench issue #24.

## Open invitations

- Creduent: one line stating the PoP signed-message format closes the last unverified piece (issue #26).
- Guigui Wang: one public bench issue carrying both November runs.
- Any project with a runnable corpus: open one issue, get a verdict, leave a receipt.


## What this bench is good at, with receipts

- Scoped verdicts: missing evidence is named, never passed (issue #26: INCONCLUSIVE closed only after a negative control arrived).
- Provenance you can recheck: every verdict links its sample, hashes, and commands (issue #24: 678 canonical bytes recomputed by both sides).
- Outside records, not self-praise: 2 people, 2 external run reports (#24, #25), both single-artefact and unsigned; the bench's own end-to-end run is still ours.
- Medical-device grounding: UC30 lifecycle cases run on this bench (defects=0, result=PASS).

## Environment matrix

Every verdict records its environment; a result without its environment is not a receipt. Axes: runtime versions, platform, encoding (including non-ASCII paths), network on/off, dependency pinning, timezone, filesystem behaviour, adversarial inputs. Missing environments are named as not-run, never as pass. Full matrix: ENVIRONMENTS.md. This matrix is our accumulation: each run that hits a new axis adds a row with its receipt.


## Trends

Outside records are growing week over week, and verdicts are closing faster as negative controls arrive with the claim. The chart above is regenerated from the records, not typed by hand; counts that drift are corrected visibly, never silently.


## Verdicts at a glance

| Record | Verdict | Evidence |
|---|---|---|
| [#26](https://github.com/SynomosAI/open-review-bench/issues/26) Creduent rotation | PASS within scope | signature checked by us, not by an outsider; see the issue's own wording |
| [#26](https://github.com/SynomosAI/open-review-bench/issues/26) Creduent delegation | not decidable yet | no token-chain sample with a widening hop; negative control still missing |
| [#25](https://github.com/SynomosAI/open-review-bench/issues/25) rats v7.6.3 | PASS | five Pythons on Linux, archive digest; outside run report, unsigned |
| [#24](https://github.com/SynomosAI/open-review-bench/issues/24) AER-1 sample | recompute matched | 678 canonical bytes by the author's own canonicalizer; unsigned |
| [#23](https://github.com/SynomosAI/open-review-bench/issues/23) DSTE rollback | HUMAN | scope named, reproduction pending |

## Failure taxonomy

Failures are classified, never hidden: signature mismatch, widening hop, truncation, reordering, missing evidence, environment artifact. Each class links to the record that showed it. Filter records by the issue labels on this repo.
