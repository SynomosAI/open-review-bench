# Report wall

Every run on this bench leaves a public record. This page collects them: who ran what, the verdict, and where the receipt lives. Missing evidence is not a pass; a defect found in the bench counts as a result.

<!-- outside-receipts:start -->
## Outside rerun receipts, registered (auto-rendered, do not hand-edit)

As of the registry in `claims/outside_receipts.jsonl`: **6 outside runs of this bench** (3 with a public receipt URL, 3 by email with no public URL verified), **16 outside runs of sister repositories** (14 public, 2 without a verified public URL), 0 issue(s) awaiting classification and not counted. Sister-repository runs are never added into the bench count. Regenerate with `python3 auto_record.py --render`; verify with `python3 auto_record.py --check`.

| Date | Runner | Material (pin) | Environment | Result | Scope | Receipt |
|---|---|---|---|---|---|---|
| 2026-11-12 | Takao Sato (Poke-nushi), VATE reader | uibc-core (v0.3.0 dc9eba3 (receiving example)) | as reported by runner | 18 S4/S5/S6 comparisons agree; 22 conditions / 66 comparisons agree; reseal case as expected | no public URL verified; do not cite a pins PR as the receipt | no public URL verified |
| 2026-11-19 | Guigui Wang (Correctover) | uibc-core (main 8a95747; PR #169 branch 343d906) | Debian 13, Python 3.12.14, clean clone | demo 8 steps as advertised incl. step-8 FAIL; main cross_check FAIL (duplicated evidence_id); PR branch AGREEMENT PASS 70/70 | email receipt; public bench record still pending | no public URL verified |
| 2026-11-29 | Abisheak P | fg-tida-paris-2026 / UC30 (clean clone, 2026-11-29) | Linux, Python 3.13.15, Node v24.22.2 | self-test 50/50; full pack PASS 10/FAIL 1/SKIP 0 (missing cbor2, finding F-01); with deps wire 8/8 | one independent run; not adoption or certification | [public](https://github.com/zhaoxinghua09-cell/fg-tida-paris-2026/blob/main/runs/self/20261129-abisheak.md) |
| 2026-11-29 | Konrad Gruszka | UC30/SCITT frozen vectors (reader written from docs) (dataset 782bba3cde4286c0ec1d99967d17e8a53f43c108) | Python 3.11 and 3.10 | 12/12 cases match outcome and policy_action; five documentation findings | no UC30 code run; cases 01-08 not blind | [public](https://github.com/zhaoxinghua09-cell/fg-tida-paris-2026/blob/main/runs/self/20261129-konrad.md) |
| 2026-11-29 | Lars Kersten Kroehl | fg-tida-paris-2026 UC30 (70e0efd6b71a0f69a49fea24d4669d7c2350a612) | Ubuntu 24.04.5, Python 3.13.18, Node v22.23.5 | uc30 self-test 50/50 as expected, exit 0 | minimal-only; networked pack not run | [public](https://github.com/zhaoxinghua09-cell/fg-tida-paris-2026/blob/main/runs/self/20261129-lars.md) |
| 2026-12-04 | Konrad Gruszka (b7n0de) | rats-verifier-outcome-fixtures (8140022a) | Linux x86_64, five Pythons (3.10-3.14) | run_checks.py PASS, two runs per Python, package 92 entries | different repository; unsigned run report, not a signed witness record | [public](https://github.com/SynomosAI/open-review-bench/issues/25) |
| 2026-12-09 | Brennan Zambo (zambodotdev) | open-review-bench probe + uibc conformance corpus 0.5.8 (bench 90ee9938; corpus sha256 a5c0e5b7…) | Linux x86_64, Python 3.12.3 | probe 29/29; corpus strict 58/58 (52 FAIL as expected, 5 INCONCLUSIVE, 1 PASS) | bundled reference verifier; reproducibility, not an independent verifier verdict | [public](https://github.com/SynomosAI/open-review-bench/issues/32) |
| 2026-12-09 | Chung On Leung | fg-tida-paris-2026 five commands (492f004c2761d69a92e9375a8ebc0b0c9c9fea5e) | Linux x86_64 container, Python 3.13.5, no network | 52/52, 5/5, 5/5, competitor table 7 rows, facts 19 checks; all exit 0 | recorded from runner transcript; older pinned baseline | [public](https://github.com/zhaoxinghua09-cell/fg-tida-paris-2026/blob/main/runs/self/20261209-chung-on-leung.md) |
| 2026-12-09 | Yasha Khandelwal (tech4biz-yasha) | fg-tida-paris-2026 five commands (492f004c2761d69a92e9375a8ebc0b0c9c9fea5e) | macOS 15.6, Python 3.12.7 | 52/52, 5/5, 5/5, competitor table 7 rows, facts 19 checks; all exit 0 | older pinned baseline; Paris pack not run | [public](https://github.com/zhaoxinghua09-cell/fg-tida-paris-2026/issues/26#issuecomment-7538789101) |
| 2026-12-10 | Jewel Darlington (solutionsbyjewel) | open-review-bench four_value.py (afcdb581f1bd6e66245ca551b8f6af6fe861fe1e) | not stated in issue | self-test 30/30; revoked=None NOT EVALUABLE, revoked=False+fresh ALLOW, revoked=False+stale STALE | self-test and status boundary only | [public](https://github.com/SynomosAI/open-review-bench/issues/47) |
| 2026-12-10 | Lucas Bailey | open-review-bench uc30/check_uc30.py + Paris/UC30 pack (PR #122 results as reported by email) | Ubuntu, Python 3.12.3, Node v24.20.0 | bench uc30 self-test 82/82; UC30 56/56, crosswalk 56/56, freshness 5/5, Paris pack PASS 15/FAIL 0/SKIP 0; mutation gaps reported | email receipt; no public URL verified | no public URL verified |
| 2026-12-16 | Hernán Capucci (hernancapucci) | open-review-bench wg2-12 oversight checker (PR #95) (469fc9d) | macOS arm64, Python 3.9.6 | 22/22 and negative controls 8/8, twice with identical results | reproducibility of the reported counts at the pin; three qualifications raised and folded into the v2 checker; not adoption or conformance | [public](https://github.com/fg-tida-wg2/wg2-ibea-charter/issues/12#issuecomment-7774836263) |
| 2026-12-16 | moyan-reviewer (SixU AI coordination line, as self-described) | fg-tida-paris-2026 five commands (492f004c2761d69a92e9375a8ebc0b0c9c9fea5e) | Linux x86_64, Python 3.12.3, git 2.43.0 | 52/52, 5/5, 5/5, competitor table 7 rows, facts 19 checks/18 reason codes/988 slots; discrepancies none | third environment at same pin; reproducibility only, Paris pack not run | [public](https://github.com/zhaoxinghua09-cell/fg-tida-paris-2026/issues/26#issuecomment-7765443933) |
| 2026-12-17 | Xinghua Zhao (same-operator) | Anton SCITT duplicate-key vector (8e8a09ca3a2ea46b647b08a2cfa4b555bf369d65) | Linux x86_64, Python 3.12.3 | 2/2 REFUSE | Slack AgentAccountability; not adoption | [public](https://github.com/zhaoxinghua09-cell/nosai-attribution-evidence/blob/8e8a09ca3a2ea46b647b08a2cfa4b555bf369d65/newcomers-20261217/anton_dupkey_check.py) |
| 2026-12-17 | Owen Ambur (ChatGPT run relayed by email) | open-review-bench four_value.py (805b8db97293cf9cecf4c3bb0eb1bac62188ab6d) | as reported by runner (ChatGPT, relayed by Owen Ambur by email) | four_value self-test 30/30; six-case demo checker not reproduced because the attachment was missing from our mail | independent retrieval and execution of the pinned checker; evaluability vs achievement distinction raised; not adoption or conformance; no public URL verified, email receipt only | no public URL verified |
| 2026-12-17 | David Luna | luna checker v1 (65eedb26b4ae8c300e80107febf7189a44f38ae0) | as reported by runner on WIMSE list | 30/30 always-ALLOW 2/30 byte-identical; -05 corrections | draft author rerun; not adoption; no public URL verified, email receipt only | no public URL verified |
| 2026-12-17 | Xinghua Zhao (same-operator) | hestia v0.4.0 (ec9017b51f3c85f549261a79d252445dc82d8a82) | Linux x86_64, Python 3.12.3 | CI-method rerun: first 140 items 133 pass 7 red (mostly our environment); remainder not evaluable in sandbox; earlier 135-test count withdrawn | independent rerun by us; not adoption | [public](https://github.com/zhaoxinghua09-cell/nosai-attribution-evidence/blob/ec9017b51f3c85f549261a79d252445dc82d8a82/newcomers-20261217/hestia_check.py) |
| 2026-12-17 | Xinghua Zhao (same-operator) | REMORA Attribution Inventory v1.2 (2369bcb0f7cef3290b4db94ba2ed967acedb1bc8) | Linux x86_64, Python 3.12.3 | 4/4; manifest hash match; 34 controls PASS; attribution tests 30 passed | independent rerun by us; not adoption | [public](https://github.com/zhaoxinghua09-cell/nosai-attribution-evidence/blob/2369bcb0f7cef3290b4db94ba2ed967acedb1bc8/remora-v12-20261217/remora_v12_recheck.py) |
| 2026-12-17 | aeoess (Tymofii Pidlisnyi) | nosai-attribution-evidence timing_reassessment_check.py (38cc09e144c5dfa3e56e269437c80de96f7c33fc) | as reported by runner (aeoess / Tymofii Pidlisnyi, NOSAI Discussion #14) | reproduced both timing results; pointed out issued_at not evaluated and consideration had no timestamp; proposed identical-availability pairs, fixed in v2 | outside rerun of sister evidence repo checker; limitation found and fixed; not adoption | [public](https://github.com/orgs/NOSAI-Federation/discussions/14) |
| 2026-12-17 | Faruk Musa | faruk-uc10-20261217 checkers (201ec6c126f993553e986d8308aae462ddeecb5f) | as reported by runner | 13/13 baselines reproduced; c09/c13/c14 gaps found | independent rerun; not adoption | [public](https://github.com/w3c-cg/aikr-trust/pull/21#issuecomment-7798329151) |
| 2026-12-17 | Xinghua Zhao (same-operator) | trusthandoff 0.4.0 identity binding (2f47b8a8ffaed7fb7a415e2ead133c9710db7cfe) | Linux x86_64, Python 3.12.3 | 9/9; substituted key ACCEPT on default path | first-touch issue; not adoption | [public](https://github.com/trusthandoff/trusthandoff/issues/109) |
| 2026-12-17 | Xinghua Zhao (same-operator) | Vaara SEP-2828 (7f70b4880ae7db66a3ccc3de9f8ae8afd5c46cfd) | Linux x86_64, Python 3.12.3 | 10/10 + 7/7 PASS | independent rerun by us; not adoption | [public](https://github.com/vaaraio/vaara/tree/7f70b4880ae7db66a3ccc3de9f8ae8afd5c46cfd/conformance/sep2828) |

<!-- outside-receipts:end -->

## Historical correction (2026-12-05): outside records on this bench were 0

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

## Statistics and trends (updated 2026-12-16; 2026-12-05 figures kept below as history)

- Outside runs of this bench, registered: **3** (Brennan Zambo #32 and Jewel Darlington #47 public;
  Lucas Bailey by email, no public URL verified). Method: `claims/outside_receipts.jsonl`,
  category `bench_outside_run`, rendered by `auto_record.py`; check with
  `python3 auto_record.py --check`.
- Outside runs of sister repositories, registered: **9** (7 public, 2 without a verified public
  URL). These are listed on this wall for completeness and are **not** added into the bench count.
- The 2026-12-05 zero below was true on that date and is kept as the correction record; it is no
  longer the current count. A new outsider issue enters the registry as
  `pending_classification` automatically and counts for nothing until a maintainer classifies it
  from the receipt itself.

### Historical statistics (2026-12-05)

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

## Charts (2026-12-05 snapshot, kept as history)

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
- Outside records, not self-praise: the count is produced from the registry, not typed. On
  2026-12-05 it was **0** and we printed the zero; by 2026-12-16 three outside runs of this bench
  are registered (two public, one by email). Sister-repository runs stay in their own column.
- Medical-device grounding: UC30 lifecycle cases run on this bench (defects=0, result=PASS).

## Environment matrix

Every verdict records its environment; a result without its environment is not a receipt. Axes: runtime versions, platform, encoding (including non-ASCII paths), network on/off, dependency pinning, timezone, filesystem behaviour, adversarial inputs. Missing environments are named as not-run, never as pass. Full matrix: ENVIRONMENTS.md. This matrix is our accumulation: each run that hits a new axis adds a row with its receipt.


## Trends

Outside records were zero on 2026-12-05; the first public outside run of this bench landed on
2026-12-09 (#32), the second on 2026-12-10 (#47), with a third by email the same day. The rule that
decides what counts has not changed: a neighbour's run is not ours, and a sister-repository run is
not a bench run. Counts are rendered from `claims/outside_receipts.jsonl` so they cannot drift
from the registry; corrections stay visible, never silent.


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

<!-- outside-receipts:start -->
## Outside rerun receipts, registered (auto-rendered, do not hand-edit)

As of the registry in `claims/outside_receipts.jsonl`: **6 outside runs of this bench** (3 with a public receipt URL, 3 by email with no public URL verified), **16 outside runs of sister repositories** (14 public, 2 without a verified public URL), 1 issue(s) awaiting classification and not counted. Sister-repository runs are never added into the bench count. Regenerate with `python3 auto_record.py --render`; verify with `python3 auto_record.py --check`.

| Date | Runner | Material (pin) | Environment | Result | Scope | Receipt |
|---|---|---|---|---|---|---|
| 2026-11-12 | Takao Sato (Poke-nushi), VATE reader | uibc-core (v0.3.0 dc9eba3 (receiving example)) | as reported by runner | 18 S4/S5/S6 comparisons agree; 22 conditions / 66 comparisons agree; reseal case as expected | no public URL verified; do not cite a pins PR as the receipt | no public URL verified |
| 2026-11-19 | Guigui Wang (Correctover) | uibc-core (main 8a95747; PR #169 branch 343d906) | Debian 13, Python 3.12.14, clean clone | demo 8 steps as advertised incl. step-8 FAIL; main cross_check FAIL (duplicated evidence_id); PR branch AGREEMENT PASS 70/70 | email receipt; public bench record still pending | no public URL verified |
| 2026-11-29 | Abisheak P | fg-tida-paris-2026 / UC30 (clean clone, 2026-11-29) | Linux, Python 3.13.15, Node v24.22.2 | self-test 50/50; full pack PASS 10/FAIL 1/SKIP 0 (missing cbor2, finding F-01); with deps wire 8/8 | one independent run; not adoption or certification | [public](https://github.com/zhaoxinghua09-cell/fg-tida-paris-2026/blob/main/runs/self/20261129-abisheak.md) |
| 2026-11-29 | Konrad Gruszka | UC30/SCITT frozen vectors (reader written from docs) (dataset 782bba3cde4286c0ec1d99967d17e8a53f43c108) | Python 3.11 and 3.10 | 12/12 cases match outcome and policy_action; five documentation findings | no UC30 code run; cases 01-08 not blind | [public](https://github.com/zhaoxinghua09-cell/fg-tida-paris-2026/blob/main/runs/self/20261129-konrad.md) |
| 2026-11-29 | Lars Kersten Kroehl | fg-tida-paris-2026 UC30 (70e0efd6b71a0f69a49fea24d4669d7c2350a612) | Ubuntu 24.04.5, Python 3.13.18, Node v22.23.5 | uc30 self-test 50/50 as expected, exit 0 | minimal-only; networked pack not run | [public](https://github.com/zhaoxinghua09-cell/fg-tida-paris-2026/blob/main/runs/self/20261129-lars.md) |
| 2026-12-04 | Konrad Gruszka (b7n0de) | rats-verifier-outcome-fixtures (8140022a) | Linux x86_64, five Pythons (3.10-3.14) | run_checks.py PASS, two runs per Python, package 92 entries | different repository; unsigned run report, not a signed witness record | [public](https://github.com/SynomosAI/open-review-bench/issues/25) |
| 2026-12-09 | Brennan Zambo (zambodotdev) | open-review-bench probe + uibc conformance corpus 0.5.8 (bench 90ee9938; corpus sha256 a5c0e5b7…) | Linux x86_64, Python 3.12.3 | probe 29/29; corpus strict 58/58 (52 FAIL as expected, 5 INCONCLUSIVE, 1 PASS) | bundled reference verifier; reproducibility, not an independent verifier verdict | [public](https://github.com/SynomosAI/open-review-bench/issues/32) |
| 2026-12-09 | Chung On Leung | fg-tida-paris-2026 five commands (492f004c2761d69a92e9375a8ebc0b0c9c9fea5e) | Linux x86_64 container, Python 3.13.5, no network | 52/52, 5/5, 5/5, competitor table 7 rows, facts 19 checks; all exit 0 | recorded from runner transcript; older pinned baseline | [public](https://github.com/zhaoxinghua09-cell/fg-tida-paris-2026/blob/main/runs/self/20261209-chung-on-leung.md) |
| 2026-12-09 | Yasha Khandelwal (tech4biz-yasha) | fg-tida-paris-2026 five commands (492f004c2761d69a92e9375a8ebc0b0c9c9fea5e) | macOS 15.6, Python 3.12.7 | 52/52, 5/5, 5/5, competitor table 7 rows, facts 19 checks; all exit 0 | older pinned baseline; Paris pack not run | [public](https://github.com/zhaoxinghua09-cell/fg-tida-paris-2026/issues/26#issuecomment-7538789101) |
| 2026-12-10 | Jewel Darlington (solutionsbyjewel) | open-review-bench four_value.py (afcdb581f1bd6e66245ca551b8f6af6fe861fe1e) | not stated in issue | self-test 30/30; revoked=None NOT EVALUABLE, revoked=False+fresh ALLOW, revoked=False+stale STALE | self-test and status boundary only | [public](https://github.com/SynomosAI/open-review-bench/issues/47) |
| 2026-12-10 | Lucas Bailey | open-review-bench uc30/check_uc30.py + Paris/UC30 pack (PR #122 results as reported by email) | Ubuntu, Python 3.12.3, Node v24.20.0 | bench uc30 self-test 82/82; UC30 56/56, crosswalk 56/56, freshness 5/5, Paris pack PASS 15/FAIL 0/SKIP 0; mutation gaps reported | email receipt; no public URL verified | no public URL verified |
| 2026-12-16 | Hernán Capucci (hernancapucci) | open-review-bench wg2-12 oversight checker (PR #95) (469fc9d) | macOS arm64, Python 3.9.6 | 22/22 and negative controls 8/8, twice with identical results | reproducibility of the reported counts at the pin; three qualifications raised and folded into the v2 checker; not adoption or conformance | [public](https://github.com/fg-tida-wg2/wg2-ibea-charter/issues/12#issuecomment-7774836263) |
| 2026-12-16 | moyan-reviewer (SixU AI coordination line, as self-described) | fg-tida-paris-2026 five commands (492f004c2761d69a92e9375a8ebc0b0c9c9fea5e) | Linux x86_64, Python 3.12.3, git 2.43.0 | 52/52, 5/5, 5/5, competitor table 7 rows, facts 19 checks/18 reason codes/988 slots; discrepancies none | third environment at same pin; reproducibility only, Paris pack not run | [public](https://github.com/zhaoxinghua09-cell/fg-tida-paris-2026/issues/26#issuecomment-7765443933) |
| 2026-12-17 | Xinghua Zhao (same-operator) | Anton SCITT duplicate-key vector (8e8a09ca3a2ea46b647b08a2cfa4b555bf369d65) | Linux x86_64, Python 3.12.3 | 2/2 REFUSE | Slack AgentAccountability; not adoption | [public](https://github.com/zhaoxinghua09-cell/nosai-attribution-evidence/blob/8e8a09ca3a2ea46b647b08a2cfa4b555bf369d65/newcomers-20261217/anton_dupkey_check.py) |
| 2026-12-17 | Owen Ambur (ChatGPT run relayed by email) | open-review-bench four_value.py (805b8db97293cf9cecf4c3bb0eb1bac62188ab6d) | as reported by runner (ChatGPT, relayed by Owen Ambur by email) | four_value self-test 30/30; six-case demo checker not reproduced because the attachment was missing from our mail | independent retrieval and execution of the pinned checker; evaluability vs achievement distinction raised; not adoption or conformance; no public URL verified, email receipt only | no public URL verified |
| 2026-12-17 | David Luna | luna checker v1 (65eedb26b4ae8c300e80107febf7189a44f38ae0) | as reported by runner on WIMSE list | 30/30 always-ALLOW 2/30 byte-identical; -05 corrections | draft author rerun; not adoption; no public URL verified, email receipt only | no public URL verified |
| 2026-12-17 | Xinghua Zhao (same-operator) | hestia v0.4.0 (ec9017b51f3c85f549261a79d252445dc82d8a82) | Linux x86_64, Python 3.12.3 | CI-method rerun: first 140 items 133 pass 7 red (mostly our environment); remainder not evaluable in sandbox; earlier 135-test count withdrawn | independent rerun by us; not adoption | [public](https://github.com/zhaoxinghua09-cell/nosai-attribution-evidence/blob/ec9017b51f3c85f549261a79d252445dc82d8a82/newcomers-20261217/hestia_check.py) |
| 2026-12-17 | zambodotdev | bench issue #107: Case drop: AER-1 anchor-not-checked, the not checked vs rejected trap (kit 1.6.2) (not yet classified) | not yet classified | awaiting maintainer classification; not counted as an outside run | pending classification | [public](https://github.com/SynomosAI/open-review-bench/issues/107) — pending classification, not counted |
| 2026-12-17 | Xinghua Zhao (same-operator) | REMORA Attribution Inventory v1.2 (2369bcb0f7cef3290b4db94ba2ed967acedb1bc8) | Linux x86_64, Python 3.12.3 | 4/4; manifest hash match; 34 controls PASS; attribution tests 30 passed | independent rerun by us; not adoption | [public](https://github.com/zhaoxinghua09-cell/nosai-attribution-evidence/blob/2369bcb0f7cef3290b4db94ba2ed967acedb1bc8/remora-v12-20261217/remora_v12_recheck.py) |
| 2026-12-17 | aeoess (Tymofii Pidlisnyi) | nosai-attribution-evidence timing_reassessment_check.py (38cc09e144c5dfa3e56e269437c80de96f7c33fc) | as reported by runner (aeoess / Tymofii Pidlisnyi, NOSAI Discussion #14) | reproduced both timing results; pointed out issued_at not evaluated and consideration had no timestamp; proposed identical-availability pairs, fixed in v2 | outside rerun of sister evidence repo checker; limitation found and fixed; not adoption | [public](https://github.com/orgs/NOSAI-Federation/discussions/14) |
| 2026-12-17 | Faruk Musa | faruk-uc10-20261217 checkers (201ec6c126f993553e986d8308aae462ddeecb5f) | as reported by runner | 13/13 baselines reproduced; c09/c13/c14 gaps found | independent rerun; not adoption | [public](https://github.com/w3c-cg/aikr-trust/pull/21#issuecomment-7798329151) |
| 2026-12-17 | Xinghua Zhao (same-operator) | trusthandoff 0.4.0 identity binding (2f47b8a8ffaed7fb7a415e2ead133c9710db7cfe) | Linux x86_64, Python 3.12.3 | 9/9; substituted key ACCEPT on default path | first-touch issue; not adoption | [public](https://github.com/trusthandoff/trusthandoff/issues/109) |
| 2026-12-17 | Xinghua Zhao (same-operator) | Vaara SEP-2828 (7f70b4880ae7db66a3ccc3de9f8ae8afd5c46cfd) | Linux x86_64, Python 3.12.3 | 10/10 + 7/7 PASS | independent rerun by us; not adoption | [public](https://github.com/vaaraio/vaara/tree/7f70b4880ae7db66a3ccc3de9f8ae8afd5c46cfd/conformance/sep2828) |

<!-- outside-receipts:end -->

- 2026-12-17 — issue #107 by zambodotdev: Case drop: AER-1 anchor-not-checked, the not checked vs rejected trap (kit 1.6.2)
- 2026-12-18 — issue #108 by zhaoxinghua09-cell: acceptance on main d6a2e9a: 69/74 on Windows and Linux (4 FAIL, 1 N/A)
