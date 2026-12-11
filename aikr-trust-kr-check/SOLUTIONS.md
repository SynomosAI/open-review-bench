# AI KR trust report — four problems, four ready-to-take fixes

Offered 11 December 2026 by Xinghua Zhao, the reviewer, alongside a review
comment on the draft report (https://w3c-cg.github.io/aikr-trust/report2026.html).
Everything here is offered wording and material for the editors and task
force to accept, change or drop. Nothing has been sent to the group's
repository, no pull request has been opened there, and no name, term or
outcome label is proposed as settled. Whether any of it is taken is the task
force's decision. The runnable evidence is `aikr_onunknown_check.py` beside
this file (see the README for the commands); this file is the fixes.

## Fix 1 — Bare reference numbers that now point at two things

**Problem, one line:** the report links correctly but prints 35 issue and
pull-request numbers without naming the repository, and 20 of those
occurrences (9 numbers: 5, 7, 8, 9, 10, 11, 12, 13, 14) already mean
something unrelated in `w3c-cg/aikr-trust`.

The counts reconcile like this, measured 2026-12-11: 37 visible `#N`
references in total — 2 already qualified (`aikr-trust #1`, `aikr-trust #2`),
35 bare (32 linked, 3 in unlinked prose), covering 18 distinct numbers.
That is also why the checker counts 34 issue and pull-request links
(32 bare-linked plus the 2 qualified), every printed number matching its
href: the hrefs are right, the printed text is what does not identify its
material, and printed text is the part that gets quoted and indexed.

**Ready to take:**

- `report2026-bare-reference-prefixes.patch` — all 35 fixes as a patch
  against `report2026.html` blob `3fda139178cbfd7fa1761044ff566355a7a75640`
  (SHA-256 `6d48518340ca49dfe7538a80a8ccca58cad10f3ecd2eee4cb47c6cad49554a03`).
  Insertion-only: 35 inserts of `aikr `, 23 lines touched, no href, wording
  or number changed. Tested 2026-12-11: `git apply` and `patch -p1` both
  apply cleanly on a clean copy and give byte-identical results. If the
  report has moved since, `git apply` will say so and the table still gives
  every edit by line and context.
- `replacement-table.md` — all 35 occurrences: source line, section,
  verbatim context, printed text, actual href, colliding or not, suggested
  replacement.
- `report2026.patched.html` — the patched file, for editors who would rather
  diff or preview than apply.
- The anti-recurrence rule, one line: every printed issue or pull-request
  number names its repository — `aikr #5` / `aikr-trust #5`, never a bare
  `#5`, linked or not — because a number is only unique inside one
  repository; `--lint` passes before merge.

`python3 aikr_onunknown_check.py --lint` on the live report fails today
(exit 1: 35 bare occurrences, 20 of them colliding, 2 qualified, 0
printed-versus-href mismatches); on the patched copy it passes (0 bare, 37
qualified, 0 mismatches). It fails on any bare number, not only today's
nine: a lint keyed to the current collision set goes green the day before
aikr-trust mints a new number and red only after the ambiguity is published.
A prefix that disagrees with its own href also fails.

**Where this comes from, in my own work:** LGD-I, the registry law in
[§1 "The Doctrine — three laws"](https://github.com/zhaoxinghua09-cell/lgd-theory/blob/3288f40fbc29413ee2904e383a29c8bf0f85d85e/docs/LGD-Lifecycle-Governance-Doctrine-EN-v1.0.md#L23) of the Lifecycle Governance
Doctrine — every entity registered with identity, creator, governance owner
and records. "One identifier, one thing" is my instantiation of that law for
document references, not a quotation from it; the law as printed does not
discuss reference numbers.

**Honest limits:** three unlinked prose references (rows 14–16 of the table)
have no href to read the repository from; the patch infers it from the
report's own Answers table, and those three are flagged there as editor
judgement to confirm, not to take on trust. The lint knows the two
repositories by name and judges printed references, not whether the linked
issue still says what the sentence claims. Insertion-only also leaves two
spots an editor may want to smooth ("in issue aikr #5", "aikr Issue #5").

## Fix 2 — `onUnknown`: a typed reason, a stated priority, a next action

**Problem, one line:** the report has the right term for an unknown outcome,
but does not yet say how several problems combine when they are true of one
record at once, so each implementer picks an order.

The report's term, verbatim: **Policy for unknown** — "What the relying party
does when a check cannot be completed and the outcome is unknown"
(`onUnknown`, introduced by "Chair, from use case S1"). The gap the texts
below address is only what happens when several problems are true of one
record at once, and what the relying party does next in each case.

A note on labels, before either version: REFUSE / NOT EVALUABLE / STALE /
ALLOW are the reviewer's working names from the demo, offered so there is
something concrete to edit. Replace them with the task force's own vocabulary
freely — for example Nicholas Templeman's trust-state names, if those already
settle the combination. What is actually being proposed is a typed reason, a
stated priority, and a stated next action, in whatever names the group prefers.
"Must" below can be softened to "should" throughout if the editors judge
normative language premature for this draft; the substance does not depend on it.

### 1(a). Minimal — one sentence

Paste-ready, e.g. appended to the `onUnknown` cell or as one sentence after
the terms table:

> When a check cannot be completed, the relying party records the outcome as
> unknown — neither a pass nor a refusal — together with a typed reason
> naming which check could not be completed and why, does not proceed as if
> the check had passed, and never upgrades that record afterwards: supplied
> or refreshed evidence is judged in a new evaluation, at a new evaluation
> instant.

That sentence deliberately decides almost nothing: no outcome names, no
priority, no staleness rule beyond the report's existing staleness bound. It
only closes the two silent failures — unknown read as pass, and unknown
quietly upgraded later.

### 1(b). Full — paragraph, table and note

> **Combining outcomes.** A single record can fail in several ways at once:
> an authority in the chain may be known to be revoked, another check may
> not be completable at all, and the cached material may be older than its
> staleness bound — the longest interval during which a revoked item can
> still pass verification. If the vocabulary does not say how these combine,
> each implementer picks an order, and the same record reads differently in
> every tool. One workable rule is four outcomes with a stated priority —
> a known refusal outranks an unknown, an unknown outranks staleness, and
> proceeding is what remains when none of the three is present — provided
> the record still names every finding underneath the headline outcome, so
> the priority hides nothing. A check that was not performed is recorded as
> not performed, with a typed reason, and that record is terminal: it is
> never later read as, or upgraded into, a pass. New or refreshed evidence
> gets a new evaluation at a stated evaluation instant, not an edit to the
> old one.

| Outcome (names replaceable) | When | What the relying party does next |
|---|---|---|
| REFUSE | A completed check gives a known negative: an authority is revoked, a scope is wider than the one it was delegated from, the action is outside the granted scope | **Stop.** Do not proceed on this record. Record the decisive field; a different, authorised record is a new request, not a repair of this one |
| NOT EVALUABLE | A required check cannot be completed: a revocation entry does not verify, a revocation source cannot be reached, a required field is absent, a reference resolves to more than one material | **Supply evidence.** Do not proceed, and do not guess. Record the typed reason (which check, why it could not be completed); when the missing material is supplied, judge it in a new evaluation |
| STALE | Every check that could be completed was clean, but the conveyed or cached material is older than its staleness bound at the evaluation instant | **Refresh.** Do not proceed on the cached material. Re-resolve or re-check the material, then judge the refreshed record in a new evaluation |
| ALLOW | Every required check was completed, none gave a known negative, and the material is within its staleness bound | **Proceed, and keep the receipt.** Record the evaluation instant, which checks were performed, the staleness bound and the age of the material, so a third party can re-judge the same record |

> Priority, stated once: **REFUSE > NOT EVALUABLE > STALE > ALLOW**. A known
> revocation is not softened by anything unknown around it; an unknown is
> not cured by refreshing a cache, so it outranks staleness; and ALLOW is
> never a default — it is only what is left when the other three have each
> been checked for and not found. Whichever outcome headlines, the record
> carries all the findings and their typed reasons.
>
> *Note.* The pieces of this are already in the group's work, and the credit
> belongs there. Stephen D Smith registered the implementation point that
> where a check was not performed, the record should say so and that outcome
> should be terminal, because a "not checked" result that can later be read
> as, or upgraded into, a pass makes any later comparison unreliable exactly
> where it matters
> ([aikr-trust #5](https://github.com/w3c-cg/aikr-trust/issues/5),
> 7 December 2026). Nicholas Templeman's trust-state vocabulary carries
> `REVOCATION_UNVERIFIABLE` — could-not-determine, for a revocation entry
> that does not verify — added in v0.1 of that vocabulary on 1 December 2026
> ([public-aikr, 1 December 2026](https://lists.w3.org/Archives/Public/public-aikr/2026Dec/0001.html)),
> taking up the code Kenne Ives pointed to in the key and evidence states
> set. The staleness bound and verification from conveyed or cached material
> are the report's own terms above. What this note adds is only a stated way
> to combine them when several are true at once, with a runnable instance:
> ten records of one landscape correction — clean, unreachable revocation
> source, unreachable and stale, stale only, a reference resolving to two
> materials, scope wider than the delegating intersection, cache just inside
> and just past the bound, a missing revocation field, and one record with a
> revocation, an unreachable source, a colliding reference and a stale cache
> all at once — each judged field by field at a stated evaluation instant.
> If the trust-state vocabulary already settles the combination, this note
> should point at that row instead of restating it.

Two editorial choices left explicitly to the task force, not decided here:

1. **`REVOCATION_UNVERIFIABLE` scope.** As Nicholas and Kenne use it, it is
   narrow: a revocation entry that does not verify. The demo also used it
   for a revocation source that cannot be reached at all. Those may deserve
   two typed reasons rather than one stretched code; the table above lists
   them as separate examples for that reason.
2. **Where the text lives.** The terms table cell, a short subsection after
   the terms, or the trust-state vocabulary file with a pointer from the
   report — all work. Version 1(a) fits the cell; 1(b) does not.

#### 1(b) as HTML, in the report's own markup style

The report is hand-written ReSpec HTML: bare `<table>`, one
`<thead><tr><th>…` line, `<tbody>`, one `<tr>` per line, `<code>` for term
names, no classes or inline styles. The block below follows that, so it can
be pasted into `report2026.html` as-is. It is the same wording as above.

```html
<p><strong>Combining outcomes.</strong> A single record can fail in several ways at once: an authority in the chain may be known to be revoked, another check may not be completable at all, and the cached material may be older than its staleness bound — the longest interval during which a revoked item can still pass verification. If the vocabulary does not say how these combine, each implementer picks an order, and the same record reads differently in every tool. One workable rule is four outcomes with a stated priority — a known refusal outranks an unknown, an unknown outranks staleness, and proceeding is what remains when none of the three is present — provided the record still names every finding underneath the headline outcome, so the priority hides nothing. A check that was not performed is recorded as not performed, with a typed reason, and that record is terminal: it is never later read as, or upgraded into, a pass. New or refreshed evidence gets a new evaluation at a stated evaluation instant, not an edit to the old one.</p>
<table>
<thead><tr><th>Outcome (names replaceable)</th><th>When</th><th>What the relying party does next</th></tr></thead>
<tbody>
<tr><td>REFUSE</td><td>A completed check gives a known negative: an authority is revoked, a scope is wider than the one it was delegated from, the action is outside the granted scope</td><td><strong>Stop.</strong> Do not proceed on this record. Record the decisive field; a different, authorised record is a new request, not a repair of this one</td></tr>
<tr><td>NOT EVALUABLE</td><td>A required check cannot be completed: a revocation entry does not verify, a revocation source cannot be reached, a required field is absent, a reference resolves to more than one material</td><td><strong>Supply evidence.</strong> Do not proceed, and do not guess. Record the typed reason (which check, why it could not be completed); when the missing material is supplied, judge it in a new evaluation</td></tr>
<tr><td>STALE</td><td>Every check that could be completed was clean, but the conveyed or cached material is older than its staleness bound at the evaluation instant</td><td><strong>Refresh.</strong> Do not proceed on the cached material. Re-resolve or re-check the material, then judge the refreshed record in a new evaluation</td></tr>
<tr><td>ALLOW</td><td>Every required check was completed, none gave a known negative, and the material is within its staleness bound</td><td><strong>Proceed, and keep the receipt.</strong> Record the evaluation instant, which checks were performed, the staleness bound and the age of the material, so a third party can re-judge the same record</td></tr>
</tbody>
</table>
<p>Priority, stated once: <strong>REFUSE &gt; NOT EVALUABLE &gt; STALE &gt; ALLOW</strong>. A known revocation is not softened by anything unknown around it; an unknown is not cured by refreshing a cache, so it outranks staleness; and ALLOW is never a default — it is only what is left when the other three have each been checked for and not found. Whichever outcome headlines, the record carries all the findings and their typed reasons.</p>
<p><em>Note.</em> The pieces of this are already in the group's work, and the credit belongs there. Stephen D Smith registered the implementation point that where a check was not performed, the record should say so and that outcome should be terminal, because a "not checked" result that can later be read as, or upgraded into, a pass makes any later comparison unreliable exactly where it matters (<a href="https://github.com/w3c-cg/aikr-trust/issues/5">aikr-trust #5</a>, 7 December 2026). Nicholas Templeman's trust-state vocabulary carries <code>REVOCATION_UNVERIFIABLE</code> — could-not-determine, for a revocation entry that does not verify — added in v0.1 of that vocabulary on 1 December 2026 (<a href="https://lists.w3.org/Archives/Public/public-aikr/2026Dec/0001.html">public-aikr, 1 December 2026</a>), taking up the code Kenne Ives pointed to in the key and evidence states set. The staleness bound and verification from conveyed or cached material are the report's own terms above. What this note adds is only a stated way to combine them when several are true at once. If the trust-state vocabulary already settles the combination, this note should point at that row instead of restating it.</p>
```

(The HTML note drops the ten-record demo inventory to keep the report text
short; keep that sentence from the markdown version if the editors want the
runnable instance cited in the report itself, with the checker's pinned link
from the review comment.)

**Where this comes from, in my own work, stated so you can discount it
accordingly:** LGD-III, the gates law in [§1 of the Lifecycle Governance
Doctrine](https://github.com/zhaoxinghua09-cell/lgd-theory/blob/3288f40fbc29413ee2904e383a29c8bf0f85d85e/docs/LGD-Lifecycle-Governance-Doctrine-EN-v1.0.md#L27), with the evidence gate in §3 of its companion text — if
a clause is false or unverifiable the transition is blocked, with no silent
fallback to "allow"
(https://github.com/zhaoxinghua09-cell/lgd-theory/blob/3288f40fbc29413ee2904e383a29c8bf0f85d85e/Evidence-Gated_AI_Lifecycle_Governance.md#L64-L85)
— and the [four outcomes written out as a bench profile](https://github.com/SynomosAI/open-review-bench/blob/f51ab9d10cf81513f694f5965254bd9a1e68d1f9/FOUR_VALUE.md#L5-L14), because the
receiver's next action differs for each. The gate blocking is the theory;
splitting "blocked" into refuse, supply evidence, and refresh is the bench
profile, and neither is proposed as KRT's vocabulary. The theory's own
earlier four-state set is a different set with no STALE, so the four outcomes
here should not be quoted as theory text.

**Honest limits:** the demo is a record-level field model written by me,
same-operator; its records carry no signatures, so none are checked. The
checker prints `REVOCATION_UNVERIFIABLE` also for a source that cannot be
reached and for a missing field, which is wider than the narrow meaning its
owners use (a revocation entry that does not verify) — the table above lists
these as separate typed reasons and leaves the choice to the task force. I
read the 1 December covering mail, not the trust-state vocabulary attachment
itself; if that vocabulary already settles the combination, point me at the
row and I will rerun the demo against it.

## Fix 3 — The record: one missing table row, and one sentence to scope

**Problem, one line:** one merged contribution is missing from the
contributions table, and the "no implementation reports" sentence reads
wider than its stated scope.

The sentence first, because it is four words: if, in scope, it means no
implementation reports *of the KRT terms*, saying those four extra words
stops a hostile reader quoting the sentence without the contributions table
in the same document, which lists expected-results sets and a demonstration
package. The editors know which reading they mean; this only asks that the
printed sentence carry its scope.

**This contribution is the reviewer's own, so the editors should judge its
scope, and a decision either way is fine.** Two facts cut in opposite
directions and both belong on the table: the comments were written at the
chair's request during the consultation window, but the pull request was
merged on 8 December 2026, after the consultation's stated close of
1 December 2026 — so excluding it as post-consultation, or adding a line that
the table covers the consultation only, would both be defensible editorial
calls. The row is offered so that including it, if the editors choose to,
costs no drafting work.

Verified first-hand from the GitHub record, 11 December 2026:

- `w3c-cg/aikr` pull request #35, title "DIF note: comments received from an
  implementation (gateway conformance)", author `zhaoxinghua09-cell`
  (Xinghua Zhao), created 20 November 2026, **merged 8 December 2026,
  05:33:04 UTC** (`merged: true`, merged by the account `Starborn`), base
  `main`, 1 file changed, 20 additions, 2 commits.
- The pull request body states it adds a "Comments received" section to
  `trust/DIFdelegateauth.md` "as requested by the chair", with six comments
  from implementation work (a conformance harness and an A2A gateway
  adapter); comments 2 and 4 concern the DIF scorecard rather than the
  mapping note, with routing to that report's editors still pending.
- The merged diff adds "## Comments received / ### From an implementation of
  a gateway conformance harness (21 November 2026)", contributed by Xinghua
  Zhao, six numbered comments: (1) attenuation needs a per-request runtime
  record of claimed scope, effective scope and basis; (2) confused deputy is
  content-mediated as well as policy-mediated; (3) revocation under partition
  can start from pass / fail / could-not-determine plus a bound on the age of
  the last successful check; (4) "locally verifiable" can hide a resolution
  dependency — one column for what must be reachable at verification time;
  (5) the independently-reproduced evidence level exists, what is missing is
  the record of who ran it, at which commit or hash, from which vantage
  point; (6) the policy-and-caveats layer needs a vocabulary before a format.
- One drift fact worth knowing before citing it: as read on 11 December, the
  copy of `trust/DIFdelegateauth.md` in `w3c-cg/aikr-trust` is still the
  pre-merge blob (`01ce0ff…`), while `w3c-cg/aikr` carries the merged text
  (`a8c7349…`). So the row links the aikr pull request, and should not claim
  the comments are in the aikr-trust copy of the note until that copy is
  refreshed.

Table format, exact: the Contributions appendix table has three columns —
**Contributor | Contribution | Pull request** — 18 body rows, one `<tr>` per
line, contribution described in one clause with links inline, the third cell
a link (bare `#7` style for old-repository references, `aikr-trust #2` where
prefixed). The row below writes `aikr #35` rather than bare `#35`, following
the review's own item 1 (nine bare numbers now collide across the two
repositories); drop the prefix if the editors prefer the table's current
style until that item is decided.

### HTML, paste-ready (one line, report markup)

```html
<tr><td>Xinghua Zhao</td><td>Six comments on the DIF delegated-authority note, from gateway conformance implementation work, written at the chair's request: a per-request record for attenuation, content-mediated confused deputy, revocation under partition, resolution dependencies hidden by "locally verifiable", the record around the independently-reproduced evidence level, and a vocabulary for policy and caveats (merged 8 December 2026, after the consultation closed)</td><td><a href="https://github.com/w3c-cg/aikr/pull/35">aikr #35</a></td></tr>
```

### Markdown, same row

```markdown
| Xinghua Zhao | Six comments on the DIF delegated-authority note, from gateway conformance implementation work, written at the chair's request: a per-request record for attenuation, content-mediated confused deputy, revocation under partition, resolution dependencies hidden by "locally verifiable", the record around the independently-reproduced evidence level, and a vocabulary for policy and caveats (merged 8 December 2026, after the consultation closed) | [aikr #35](https://github.com/w3c-cg/aikr/pull/35) |
```

The parenthetical date is there so the row cannot be misread as consultation
input; the editors may cut it if the table's scope line covers it. If the row
is accepted, the editors may also notice the ReSpec header's Contributors
list — that is their call entirely, and nothing here asks for it. In the other
direction, unchanged from the review: the reviewer's gateway-delegation
vectors in aikr-trust PR #10 are not merged and should not be counted.

**Where this comes from:** a contributions table is a record, and LGD-II, the
evidence law in [§1](https://github.com/zhaoxinghua09-cell/lgd-theory/blob/3288f40fbc29413ee2904e383a29c8bf0f85d85e/docs/LGD-Lifecycle-Governance-Doctrine-EN-v1.0.md#L25) — claims carry source, records are replayable —
is why I check records against the repository rather than against memory.
That is method, not an argument for including my own row; the scope call
above stands on its own.

**Honest limits:** the row is mine, merged 8 December 2026 after the
consultation closed on 1 December 2026, and the aikr-trust copy of the note
was still the pre-merge text when read on 11 December, so the row links the
aikr pull request only. Excluding it, or adding a line that the table covers
the consultation only, would both settle it.

## Fix 4 — Maintenance: one command before announcing, a lint that stands

**Problem, one line:** counts, links and copies drift quietly after a report
is written, and nothing currently fails loudly when they do.

Offered to whoever is keeping the trust layer aligned, with Larry Lewis and
Nicholas Templeman as task-force co-leads — one file, standard library only,
no login, no keys, nothing to install.

**One command, before announcing any release or update of the report or the
landscape pages** (after the Pages build has published, because the checker
recomputes from the public pages themselves — it checks what a reader
actually sees, not a branch):

```
python3 aikr_onunknown_check.py
```

Its `--lint` mode (fix 1 above) is the text-level standing check: `python3 aikr_onunknown_check.py --lint report2026.html` exits nonzero on any bare reference. It prints one
`PASS`/`FAIL` line per check with the recomputed numbers, and exits non-zero
if anything failed. What it recomputes today: entry counts on the trust page
and the full map and that the two agree row for row, duplicate labels, the
report's table row counts, that every in-page link resolves, that every
issue/pull-request link's printed number matches its href, which bare
old-repository numbers now also exist, differently, in aikr-trust, the exact
`onUnknown` and staleness-bound cells, and the merged-contribution citation —
followed by the ten-scenario demo and negative controls that must each be
caught.

**A loud FAIL is the check working, not the check breaking.** Page hashes and
counts are pinned to what was measured on 11 December 2026, so the first
legitimate edit will make it fail on purpose. Read the failing lines, then:

| What failed | What it means | What to do |
|---|---|---|
| A page hash (`CHANGED, measured …`) | The published page is not the bytes that were measured. Expected after any edit | Look at the counts printed underneath. If they are the change you intended, update the pin in the same pull request as the edit; if you cannot explain the change, stop and find out what published |
| A count (entries, table rows, links, collisions) | The report and the pages no longer say the same thing — an entry was added, a row landed, a reference started or stopped colliding | **Update the report, or update the checker's pin — never silence the check.** Decide which of the two is wrong, fix that one, and let the diff show the decision |
| A verbatim cell (`onUnknown`, staleness bound) | A term was reworded | Fine if deliberate: update the pinned text with the edit, so the next rewording is also visible. Not fine if a find-and-replace did it unnoticed |
| A demo scenario or a negative control | The checker itself, not the pages, has broken — or the outcome rule was changed without updating the scenarios | Do not release on it. A control that stops being caught means the check can now pass something it used to catch |

The one rule that makes this worth anything: **counts changed means the
report or the pin changes in the open, in the same pull request — the check
is never edited just to go green, and `--allow-changed` (which downgrades
only the hash pins to warnings, for a quick look at new counts) is never the
release run.** That is the whole discipline; there is no dashboard, no
service and no dependency to maintain. The honest cost, stated plainly: the
pins are hard-coded, so every legitimate change to a counted thing is a
two-line pin update alongside the edit. That friction is the point — it is
the moment someone looks at the number — but if the task force finds it
heavier than the drift it prevents, drop it and keep only the lint.

**Optional CI, as an offer — the lint only.** The default mode is a hash-pinned
receipt, not CI: it is pinned to 11 December 2026 and will fail, correctly,
when the pages change, so it belongs in a person's hands after the Pages
build and before an announcement. The standing check that can run unattended
is `--lint`, and only if the task force chooses to keep a copy of the checker
in the repository (say `tools/aikr_onunknown_check.py`) — a workflow should
never fetch an unpinned file from someone else's repository:

```yaml
name: bare-reference lint
on: [pull_request, workflow_dispatch]
jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: python3 tools/aikr_onunknown_check.py --lint report2026.html
```

A red lint then names the bare reference and its line, and the fix is the
repository prefix in the same pull request. If a check becomes noise the
group stops reading, delete it and keep the manual command — a check nobody
reads is worse than no check, because it looks like coverage.

**Where this comes from:** LGD-II applied to documents — claims carry source,
and records are replayable ([§1](https://github.com/zhaoxinghua09-cell/lgd-theory/blob/3288f40fbc29413ee2904e383a29c8bf0f85d85e/docs/LGD-Lifecycle-Governance-Doctrine-EN-v1.0.md#L25)). A pre-release checker is an
implementation of that law, not text in §1: here, every number in the report
recomputed from the public pages by whoever is about to announce a release,
instead of trusted because it was true when written.

**Honest limits:** the checker fetches the live published pages, so it cannot
check a pull-request branch before merge; "before release" means after Pages
publishes, before announcing. Its pins are hard-coded to 11 December 2026,
so legitimate edits fail it until the pins move. It does not compare the two
repositories' copies of the DIF note, so it would not have caught that drift
in fix 3. The demo inside it is my record-level model, not the task force's
checker.

## Why these fixes hang together

These fixes are one chain, not separate patches. A reference first needs an
identity that points to one thing only; otherwise a checker cannot say what
it checked. The check then needs evidence another person can recompute, run
before release rather than after. Finally, someone has to judge at the gate:
allow, refuse, ask for missing evidence, or ask for a refresh, instead of
letting an unknown pass quietly. That is the
[registered–evidenced–gated sequence in the theory](https://github.com/zhaoxinghua09-cell/lgd-theory/blob/3288f40fbc29413ee2904e383a29c8bf0f85d85e/docs/LGD-Lifecycle-Governance-Doctrine-EN-v1.0.md#L21-L27), with the
[four outcomes written as a bench profile](https://github.com/SynomosAI/open-review-bench/blob/f51ab9d10cf81513f694f5965254bd9a1e68d1f9/FOUR_VALUE.md#L5-L14). Whether to adopt any of it
is the task force's decision.

Corrections are welcome in public, and I am glad to rerun any of this against
the task force's own vocabulary or a harder case.
