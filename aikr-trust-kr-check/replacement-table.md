# Bare issue / pull-request references in report2026.html — replacement table

Source, not a scrape of the rendered page: `report2026.html` in
`w3c-cg/aikr-trust` (the repository carries `.nojekyll`, so this ReSpec HTML
is the source the editors edit), read 2026-12-11 through the GitHub read-only
connector at repository ref `c591b59f5a36374aefdb93d742882d47c8b0b578`,
blob `3fda139178cbfd7fa1761044ff566355a7a75640`, 39,321 bytes,
SHA-256 `6d48518340ca49dfe7538a80a8ccca58cad10f3ecd2eee4cb47c6cad49554a03` —
byte-identical to the live page measured the same day, so line numbers below
are source line numbers and the patch is against exactly these bytes.

The hrefs are all correct. What is bare is the printed text, and printed text
is what gets quoted, indexed and copied into other documents, where the href
does not travel with it.

Counts: 37 visible `#N` references in total. 2 already name their repository
(`aikr-trust #2`, line 247; `aikr-trust #1`, line 248). **35 are bare** —
32 linked, 3 in unlinked prose — covering 18 distinct numbers. Of the 35,
**20 occurrences / 9 distinct numbers (5, 7, 8, 9, 10, 11, 12, 13, 14)
already collide**: each of those numbers also exists in `w3c-cg/aikr-trust`
with an unrelated subject. The other 15 occurrences / 9 numbers
(15, 16, 19, 22, 25, 26, 27, 28, 29) do not collide yet; they are included
because aikr-trust keeps minting numbers, and #15 stops being unambiguous
the day that repository reaches 15. Fixing only today's nine would schedule
the same edit again.

Snippets are the visible text of the source line (tags removed, `·` marks a
table-cell boundary, `…` a truncation); an empty `()` is a link whose text
ReSpec fills in. "Colliding" is the set measured 2026-12-11.

| # | Line | Section | Context (visible text) | Printed | Actual href | Colliding | Suggested replacement |
|---|---|---|---|---|---|---|---|
| 1 | 111 | Open items | …consultation: an English summary of the answers in issue #5, the correction to Annex B of the note on… | `#5` | w3c-cg/aikr/issues/5 | **yes** | `aikr #5` |
| 2 | 111 | Open items | …5, the correction to Annex B of the note on did:moltrust (#9), KRT corrections (#19), the DNS and DID… | `#9` | w3c-cg/aikr/issues/9 | **yes** | `aikr #9` |
| 3 | 111 | Open items | …nnex B of the note on did:moltrust (#9), KRT corrections (#19), the DNS and DID note (#26, #27), an ind… | `#19` | w3c-cg/aikr/issues/19 | no | `aikr #19` |
| 4 | 111 | Open items | …ltrust (#9), KRT corrections (#19), the DNS and DID note (#26, #27), an independent rerun of the ATP de… | `#26` | w3c-cg/aikr/issues/26 | no | `aikr #26` |
| 5 | 111 | Open items | …t (#9), KRT corrections (#19), the DNS and DID note (#26, #27), an independent rerun of the ATP demonst… | `#27` | w3c-cg/aikr/issues/27 | no | `aikr #27` |
| 6 | 111 | Open items | …#26, #27), an independent rerun of the ATP demonstration (#29) and oversight records in KRT (PR #15). | `#29` | w3c-cg/aikr/issues/29 | no | `aikr #29` |
| 7 | 111 | Open items | …ATP demonstration (#29) and oversight records in KRT (PR #15). | `PR #15` | w3c-cg/aikr/pull/15 | no | `aikr PR #15` |
| 8 | 156 | Answers received | …ty and availability · public-agent-identity, 3 August; PR #7 | `PR #7` | w3c-cg/aikr/pull/7 | **yes** | `aikr PR #7` |
| 9 | 157 | Answers received | …ion and Truth Gate; all six questions, in Chinese · Issue #5, 3 August | `Issue #5` | w3c-cg/aikr/issues/5 | **yes** | `aikr Issue #5` |
| 10 | 158 | Answers received | …erification path · public-agent-identity, 6 August; Issue #9 | `Issue #9` | w3c-cg/aikr/issues/9 | **yes** | `aikr Issue #9` |
| 11 | 159 | Answers received | …erry-action-ref) · public-agent-identity, 7 August; Issue #10 | `Issue #10` | w3c-cg/aikr/issues/10 | **yes** | `aikr Issue #10` |
| 12 | 161 | Answers received | …Latency under call-chain depth; typed attributes · Issue #8, 12 August | `Issue #8` | w3c-cg/aikr/issues/8 | **yes** | `aikr Issue #8` |
| 13 | 162 | Answers received | …discovery registry; no identity scheme of its own · Issue #12, 27 September | `Issue #12` | w3c-cg/aikr/issues/12 | **yes** | `aikr Issue #12` |
| 14 | 167 | Answers received | …y also governs the evidence a trust decision reads (issue #10). | `issue #10` | (none — unlinked prose) | **yes** | `aikr issue #10` |
| 15 | 169 | Answers received | …h that resolves against Base on every verification; issue #9 adds that did:moltrust is registered in t… | `issue #9` | (none — unlinked prose) | **yes** | `aikr issue #9` |
| 16 | 175 | Answers received | …stops verifying without a connection to the chain; issue #9 notes that a single operator can make the… | `issue #9` | (none — unlinked prose) | **yes** | `aikr issue #9` |
| 17 | 245 | Contributions | …evidence resolution, in the KR model (§3.1 of the note) · #7 | `#7` | w3c-cg/aikr/pull/7 | **yes** | `aikr #7` |
| 18 | 246 | Contributions | …mparison semantics (§4.1 of the note) and its full text · #11 | `#11` | w3c-cg/aikr/pull/11 | **yes** | `aikr #11` |
| 19 | 247 | Contributions | …tion and tool-safety verdicts (); tracker of open items · #25, aikr-trust #2, #10, #16 | `#25` | w3c-cg/aikr/pull/25 | no | `aikr #25` |
| 20 | 247 | Contributions | …verdicts (); tracker of open items · #25, aikr-trust #2, #10, #16 | `#10` | w3c-cg/aikr/issues/10 | **yes** | `aikr #10` |
| 21 | 247 | Contributions | …icts (); tracker of open items · #25, aikr-trust #2, #10, #16 | `#16` | w3c-cg/aikr/issues/16 | no | `aikr #16` |
| 22 | 249 | Contributions | …on the six questions (); fixes to the DNS and DID note · #25, #12, #26 | `#25` | w3c-cg/aikr/pull/25 | no | `aikr #25` |
| 23 | 249 | Contributions | …he six questions (); fixes to the DNS and DID note · #25, #12, #26 | `#12` | w3c-cg/aikr/issues/12 | **yes** | `aikr #12` |
| 24 | 249 | Contributions | …x questions (); fixes to the DNS and DID note · #25, #12, #26 | `#26` | w3c-cg/aikr/issues/26 | no | `aikr #26` |
| 25 | 250 | Contributions | …Authority continuity: a formal model and proposed cases · #22 | `#22` | w3c-cg/aikr/pull/22 | no | `aikr #22` |
| 26 | 251 | Contributions | …tion dependency as a PACELC position (§3.2 of the note) · #8, #14 | `#8` | w3c-cg/aikr/issues/8 | **yes** | `aikr #8` |
| 27 | 251 | Contributions | …dependency as a PACELC position (§3.2 of the note) · #8, #14 | `#14` | w3c-cg/aikr/pull/14 | **yes** | `aikr #14` |
| 28 | 252 | Contributions | …field proposed for the trust record (the trust record) · #28 | `#28` | w3c-cg/aikr/issues/28 | no | `aikr #28` |
| 29 | 253 | Contributions | …Pointer to the Agent Conformance reporting format v0.1 · #13 | `#13` | w3c-cg/aikr/pull/13 | **yes** | `aikr #13` |
| 30 | 255 | Contributions | …review of the trust record for audit and accountability · #5 | `#5` | w3c-cg/aikr/issues/5 | **yes** | `aikr #5` |
| 31 | 256 | Contributions | …moltrust resolution · public-agent-identity, August 2026, #9 | `#9` | w3c-cg/aikr/issues/9 | **yes** | `aikr #9` |
| 32 | 258 | Contributions | …Trust KR Task Force and maintainer of w3c-cg/aikr-trust · #27, #29 | `#27` | w3c-cg/aikr/issues/27 | no | `aikr #27` |
| 33 | 258 | Contributions | …KR Task Force and maintainer of w3c-cg/aikr-trust · #27, #29 | `#29` | w3c-cg/aikr/issues/29 | no | `aikr #29` |
| 34 | 260 | Contributions | Andreas Ehstand · Oversight records in KRT (open) · #15 | `#15` | w3c-cg/aikr/pull/15 | no | `aikr #15` |
| 35 | 261 | Contributions | …RT, and glossary synonyms against EU AI Act definitions · #19 | `#19` | w3c-cg/aikr/issues/19 | no | `aikr #19` |

## The three unlinked ones are the only judgement calls

Rows 14–16 have no href to read the repository from, so the patch infers it
from the report's own table, and an editor should confirm rather than take it
on trust:

- Row 14, line 167, "(issue #10)" — the sentence is about Kenne Ives; the
  Answers table at line 159 gives Kenne Ives `Issue #10` linking to
  `w3c-cg/aikr/issues/10`.
- Rows 15–16, lines 169 and 175, "issue #9 adds / notes" — both sentences are
  about MolTrust and did:moltrust; line 158 gives Lars Kersten Kroehl
  (MolTrust) `Issue #9` linking to `w3c-cg/aikr/issues/9`.

Everything else in the table is read straight off the href in the same anchor,
so no subject-matter judgement is involved. Note row 20 in particular:
`#25, aikr-trust #2, #10, #16` in one cell — a reader who has just been told
"#2" is aikr-trust has no way to know the next two numbers switch back.

## Style, deliberately left to the editors

The patch is insertion-only (35 inserts of `aikr `, nothing deleted or
reworded), which keeps it reviewable at a glance but leaves two spots an
editor may want to smooth: line 111 reads "in issue aikr #5", and the Answers
table keeps its capital in "aikr Issue #5". Dropping the redundant word or
lower-casing it is a one-word edit either way; the lint accepts `aikr #5`,
`aikr issue #5`, `aikr PR #7`, `w3c-cg/aikr #5` and GitHub's `aikr#5`.
