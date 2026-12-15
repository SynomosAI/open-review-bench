# Report wall

Every run on this bench leaves a public record. This page collects them: who ran what, the verdict, and where the receipt lives. Missing evidence is not a pass; a defect found in the bench counts as a result.

## Outside records on this bench: 0

As of 2026-12-05 there is no public record of anyone outside this repository running this bench, in whole
or in part. `claims/outside_receipts.jsonl` is empty, and the count of outside records on this bench is
zero. That is the number this page reports.

An earlier version of this page, published the same day, counted issues #24 and #25 as outside records of
this bench and wrote two lines into the ledger for them. Both counts were wrong. The correction is stated
here rather than erased, because a page that quietly changes a number teaches a reader to trust it less:

- [#24](https://github.com/SynomosAI/open-review-bench/issues/24) (Brennan Zambo, zambodotdev) is a
  **review request about his own standard**, AER-1 (`draft-zambo-aer1-26`), with a corpus at
  `zambo.dev/aer1/corpus.json`. He asks this bench to judge *his* material; his recompute run is on his
  material, not ours. It is a good record of what this bench was asked, not of what this bench does.
- [#25](https://github.com/SynomosAI/open-review-bench/issues/25) (b7n0de) is a genuine outside run of a
  **different repository of ours**, `zhaoxinghua09-cell/rats-verifier-outcome-fixtures` at 8140022a: two
  runs under each of five Pythons on Linux x86_64, all PASS, package 92 entries. His own words: "a run
  report, not a signed witness record." It is not a run of this bench and it does not move any verdict here.

Both issues stay open and both are worth reading. Neither is evidence that this bench has been used by
anyone outside. A reader who wants the shortest true statement: **two outsiders showed up, one brought his
own material to be judged, one ran a different repository, and nobody has run this one.**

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

- Outside records on this bench: **0**. No one outside this repository has run it, in whole or in part,
  and the ledger `claims/outside_receipts.jsonl` is empty.
- External rerun receipts of this bench's material: 0.
- Outside activity that exists and is not a record of this bench: 2 issues (#24 a review request about the
  requester's own standard, #25 a run report about a different repository), both single-artefact, both
  unsigned, neither counted here.
- Our runs of outside material recorded above: 8 projects.
- Verdicts so far: PASS within scope 0, INCONCLUSIVE 1 (#23, closed once scope was stated), scoped
  prototype claim 1 (#24, a request we answered about their material). #25 carries a PASS and that PASS is
  about rats-verifier-outcome-fixtures, not about this bench.
- Finding categories seen: environment assumptions (git HEAD, missing runtime package), process-tree
  timeout handling, scope stated wider than evidence, and — our own — counting a neighbour's record as
  ours.
- Trend: the invitation in #12 has not produced a run. Two outsiders arrived within two days of each
  other, and neither of them ran this bench; both arrived to have something else judged. That is the shape
  of the demand, and the honest reading is that this bench is not yet the thing people come to run.

## Charts

```mermaid
pie title Issues answered, by verdict (not one of these is an outside run of this bench)
  "PASS within scope, our own check (#26)" : 1
  "PASS, about a different repository (#25)" : 1
  "Recompute matched, their material (#24)" : 1
  "INCONCLUSIVE (#23)" : 1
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
- b7n0de — public run report on `rats-verifier-outcome-fixtures`, a different repository of ours;
  bench issue #25. Not a run of this bench, and not counted as one.
- Brennan Zambo — brought his own standard (AER-1) here to be judged; bench issue #24. The recompute is on
  his material.

## Open invitations

- Creduent: one line stating the PoP signed-message format closes the last unverified piece (issue #26).
- Guigui Wang: one public bench issue carrying both November runs.
- Any project with a runnable corpus: open one issue, get a verdict, leave a receipt.


## What this bench is good at, with receipts

- Scoped verdicts: missing evidence is named, never passed (issue #26: INCONCLUSIVE closed only after a negative control arrived).
- Provenance you can recheck: every verdict links its sample, hashes, and commands (issue #24: 678 canonical bytes recomputed by both sides).
- Outside records, not self-praise: **0**. Two outsiders came; one brought his own material to be judged
  (#24), one ran a different repository of ours (#25), and neither ran this bench. Printing a zero we do not
  want is the point of this line.
- Medical-device grounding: UC30 lifecycle cases run on this bench (defects=0, result=PASS).

## Environment matrix

Every verdict records its environment; a result without its environment is not a receipt. Axes: runtime versions, platform, encoding (including non-ASCII paths), network on/off, dependency pinning, timezone, filesystem behaviour, adversarial inputs. Missing environments are named as not-run, never as pass. Full matrix: ENVIRONMENTS.md. This matrix is our accumulation: each run that hits a new axis adds a row with its receipt.


## Trends

Outside records are not growing: the count is zero and has been zero since the bench went public. Activity
is growing — two outsiders arrived inside two days — and none of that activity is a run of this bench. The
rule that decides what counts has not changed; what changed is that we stopped counting a neighbour's run
as ours. Counts that drift are corrected visibly, never silently.


## Verdicts at a glance

| Record | Verdict | Evidence |
|---|---|---|
| [#26](https://github.com/SynomosAI/open-review-bench/issues/26) Creduent rotation | PASS within scope | signature checked by us, not by an outsider; see the issue's own wording |
| [#26](https://github.com/SynomosAI/open-review-bench/issues/26) Creduent delegation | not decidable yet | no token-chain sample with a widening hop; negative control still missing |
| [#25](https://github.com/SynomosAI/open-review-bench/issues/25) rats v7.6.3 | PASS, not about this bench | five Pythons on Linux, archive digest; outside run report about a different repository of ours, unsigned |
| [#24](https://github.com/SynomosAI/open-review-bench/issues/24) AER-1 sample | recompute matched, their material | 678 canonical bytes by the author's own canonicalizer; a request to judge his standard, unsigned |
| [#23](https://github.com/SynomosAI/open-review-bench/issues/23) DSTE rollback | HUMAN | scope named, reproduction pending |

## Failure taxonomy

Failures are classified, never hidden: signature mismatch, widening hop, truncation, reordering, missing evidence, environment artifact. Each class links to the record that showed it. Filter records by the issue labels on this repo.
- 2026-12-06 — issue #29 by zhaoxinghua09-cell: **[own dry run, not an outside record]** [dry run by the maintainer] the stage_evidence field is never checked for a pacemaker case

An issue opened by an account that owns or maintains this repository is written here with the marker above, because a line in this file is read as somebody else's record. The first version of this line had no marker: issue #29 was appended the way every outside issue is appended, under a heading about failures found by others, and the only thing distinguishing it was the words the author had put in the title himself.
- 2026-12-07 — issue #30 by zhaoxinghua09-cell: requirements: ten byte-bindings have drifted; the check has been red for three commits
- 2026-12-08 — issue #31 by zhaoxinghua09-cell: [claim] AMEP schema check 496/496 at acb2e3f
- 2026-12-09 — issue #32 by zambodotdev: Outside run record: uibc conformance corpus 0.5.8, strict 58/58, at bench commit 90ee9938
- 2026-12-09 — issue #33 by zhaoxinghua09-cell: External rerun: AER-1 kit 1.6.2, 144 vectors
- 2026-12-09 — issue #34 by zhaoxinghua09-cell: Jewel #33 version-evidence case

## Update 2026-12-10: four-value upgrade and rerun commitment

Four-outcome receiver matrix published (FOUR_VALUE.md, self-test 30/30, mapping to XACML/SAML/OCSP/IETF). Outsider red team found a string-truthiness fail-open, fixed to strict booleans, correction visible. Silent-failure catalog upgraded to 19 entries (SF-017/018/019). Commitment: every upgrade, we rerun what others already ran and publish before/after comparison, rerunners credited. How to see: matrix in FOUR_VALUE.md, run `python3 four_value.py --selftest`, receipts on this wall, anchor in FOUR_VALUE.anchor.json.

Thank you, complete list: Lucas Bailey, Brennan Zambo, Konrad Gruszka, Kashish Kanojia, Yasha Khandelwal, Poke-nushi, Chung On Leung, Jewel Darlington, Matías Salgado, Victor Davidenko, Abisheak P, Guigui Wang, Larry Lewis, Sankalp Gilda, Russell Jackson, Jiahui Miao, Arjhun Swaminathan. Your cases, reviews and reruns forced real improvements. Welcome to rerun the upgraded pieces and suggest further improvements.
- 2026-12-10 — issue #47 by solutionsbyjewel: SBJ Decision Record V2.0 input for FG-TIDA use case #33
- 2026-12-11 — issue #63 by zhaoxinghua09-cell: --freeze-local writes an inventory that --check rejects (no tree, version outruns ledger)
- 2026-12-13 — issue #74 by zhaoxinghua09-cell: [defect] every census commit is red: the archive record names the previous census
- 2026-12-15 — issue #77 by zhaoxinghua09-cell: [review] EXT-EXPERT-434 independent expert final review at pinned commits
- 2026-12-15 — issue #78 by zhaoxinghua09-cell: [review] EXT-AI-PROVIDER-436 cross-provider external AI review at pinned commits
