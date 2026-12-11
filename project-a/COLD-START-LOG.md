# Cold-start log — 2026-12-11

A fresh agent was given only this pack (six files, before the supplement
existed) and the pinned draft-00, and asked to implement the 58-case verifier
on paper. It did not read uibc-core source, the reference implementation,
`uibc_core.pyz`, case bytes, the manifest, the runner or bench code, and
executed nothing.

**Contamination, stated by the tester itself:** the pack it was given included
CASES.md, whose table is the answer key, so the run was not blind in the
pack's own sense; and it was denied the case bytes a real implementer would
have. Seeing field shapes is not being told semantics, and inferring
requiredness by comparing 58 packages is corpus archaeology, not a clean
second implementation.

## Verdict

> I could implement a credible core verifier — structure, identity
> agreement, evidence hashes, evidence root, strict JSON pre-scan, and some
> timestamp/identifier checks — but I could not honestly implement the seal,
> checkpoint, index-metadata digest, or several optional-evidence checks as
> specified, because the pack and specification do not define the bytes,
> schemas, applicability rules, or check attribution needed to decide them.

> Several gaps are named accurately and then the acceptance text, scoring
> rule, and "blind" procedure proceed as if naming a gap were enough to make
> the exercise decidable. It is not.

Check by check: **none** of S1–S19 implementable exactly as specified without
qualification; S1, S2 in part, S4, S5, S11, S12, S14 (if fields identified)
and probably S18 implementable with a stated ruling; **S3, S6, S7, S8, S9,
S10, S13, S15, S16, S17, S19 not implementable in full** from that material.
Expected honest score as the pack then stood: 38–47/58 default rule with case
bytes and no answer-key tuning, case 06 not honestly `PASS`, near-certain
losses 17, 22, 32, 34, 36 and strict 06; likely losses 26, 29, 33 and the
Merkle set 18–21/55/56; coin flips by attribution rather than detection on
39, 43, 44, 46. Safest scoring strategy was perverse: strict on hashes, timid
on everything optional.

## 128 questions, by group

The tester recorded 128 numbered questions: exercise/blindness/authority
(1–10, incl. which document wins, whether ambiguity rulings are normative,
whether comparative case inspection is allowed); pins/downloads/layout
(11–19, direct URLs, archive layout, per-case digest algorithm, reference run
at a different commit); adapter interface (20–30, duplicate check rows,
internal-error verdict, resource limits); scoring/composition (31–44, what
acceptance is, runner crediting `INCONCLUSIVE` + `FAIL` check against spec
Section 5, extra FAIL checks, dependent checks, undefined "roots-only" stub);
package layout/schemas (45–56, maximal tree, top-level shapes,
required/optional, symlinks, path bases); canonicalisation (57–64, JCS or not,
numbers, key order, BOM, which files S11 scans); identity/lifecycle/time
(65–78, vocabularies, state machine, sequence base, seal `"created_at":
"fixture"`, uniqueness scope); evidence/root/metadata/checkpoint (79–88);
seal and keys (89–100, signed bytes, domain separator, key location, whether
an in-package key can support `PASS`); Merkle/base64/anchors/chain/policies/
closure (101–114, leaf commitment, anchor proofs inside the package versus
Section 8.4, S10 "not verified" yet scored); freshness and other surfaces
(115–122, S19 subject and state format, `root_true` echo risk); receipt and
publication (123–128, anonymity versus a GitHub account, source publication,
adjudication process).

## Contradictions and unsupported claims found

Cold-start log listed in README before it existed; blindness instructed and
undermined by the same bundle; acceptance blurred with partial credit;
`INCONCLUSIVE` doing at least five jobs; runner rewarding output the spec
forbids; S10 both verifying and not; S15 case 29 `FAIL` against the
never-invent-a-fact rule; anchor proofs forbidden inside the package and
present as evidence; "exactly five" false, and Section 2's five JSON files
versus Section 3's four; S19/S9/S16 excluded by the interface; stale stub
scores (0.5.6) and reference run at a non-pinned commit; unpinned one-minute
check; `../FOUR_VALUE.md` outside the pack; blob URL instead of a direct
download; peer vocabularies without sources; "documented 55/58" optimistic.

## What was fixed in response, and what was not

Fixed in the pack: IMPLEMENTER-SUPPLEMENT.md (schemas, byte recipes,
applicability/attribution matrix, author-side and labelled as such);
acceptance separated from partial credit with exposure labels; direct download
URL; pinned one-minute check; STATUS.md location; runner-versus-spec leniency
stated; non-pinned reference and stub runs flagged as debts rather than proof.

Not fixed, and not claimed: no blind/scoring bundle split yet (the answer
table is still in CASES.md, behind a warning); no non-corpus example package;
no held-out cases; no pinned-commit reference rerun or stub remeasurement in
this pack; no worked receipt; disagreement adjudication is described only in
the receipt template; spec defects (Section 3 fields, S10 wording, Section
7.5 citation, Appendix D sequence) remain in draft-00 until a revision.

Closing judgement of the tester, kept because it is the point of the exercise:
honesty about gaps is not the same as readiness for a second implementation.
