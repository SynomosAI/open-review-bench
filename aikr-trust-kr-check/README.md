# Trust KR draft report — recomputed review, onUnknown demo, and the fixes

One standard-library Python file, no login, no keys, written 2026-12-11 as
the runnable material behind a review comment on the W3C AI KR draft report
(https://w3c-cg.github.io/aikr-trust/report2026.html), plus the fixes offered
with that review. It is the reviewer's own work, same-operator: not the Trust
KR Task Force's checker, and nothing here claims the report or the group took
any of it. Whether any fix is taken is the task force's decision.

## Run it first — one file, an empty directory

Download `aikr_onunknown_check.py` from this directory into an empty
directory and run:

```
python3 aikr_onunknown_check.py
```

Expected summary lines (measured 2026-12-11, Linux, Python 3.12.3):

```
report checks 23/23
demo scenarios 10/10
negative controls 8/8
```

Then the bare-reference lint, which is meant to fail on the live report
today — that failure is the finding, printed line by line:

```
python3 aikr_onunknown_check.py --lint
```

Expected on the live report as measured 2026-12-11 (exit 1): 35 bare
occurrences covering 18 distinct numbers, 20 of them colliding across the
two repositories (9 numbers: 5, 7, 8, 9, 10, 11, 12, 13, 14), 2 qualified,
0 printed-versus-href mismatches, ending `LINT FAIL`. On
`report2026.patched.html` beside this file the same lint passes: 0 bare, 37
qualified, 0 mismatches, `LINT PASS`, exit 0.

`--demo` runs the demo offline; `--negative` runs only the controls;
`--allow-changed` downgrades the source-hash pins to warnings; `--lint`
also takes local files or URLs. Only `--lint` is a standing check. The
default mode is a hash-pinned receipt of the 2026-12-11 review, not CI:
once the editors change the report it will, correctly and loudly, report
the pages as changed.

## The fixes, ready to take

`SOLUTIONS.md` pairs each problem with a fix the editors can take as-is,
change, or drop: (1) the insertion-only patch
`report2026-bare-reference-prefixes.patch` (35 repository prefixes, no href
or wording changed), `replacement-table.md` with every occurrence by line
and context, `report2026.patched.html` for preview, and a one-line
anti-recurrence rule; (2) `onUnknown` wording in two sizes — one sentence,
or a paragraph, table and note, in markdown and in the report's own HTML
markup — with the credit where it belongs (Stephen D Smith's terminal
not-checked point; `REVOCATION_UNVERIFIABLE` from Kenne Ives's key and
evidence states set, taken up in Nicholas Templeman's trust-state
vocabulary); (3) the missing contributions-table row, with its merge date
said out loud, and four words to scope one sentence; (4) one maintenance
command before announcing, and the lint as the standing check.

## Part 1 — the report, recomputed from the public pages

Fetches the report, the trust layer page and the full landscape map, plus
the public GitHub issue list, and recomputes: 25 trust entries identical
row for row on both maps, tables of 9 / 11 / 18 rows, 34 issue and
pull-request links (32 printed bare plus 2 qualified; 3 further bare
references sit in unlinked prose, which is how 34 links and 35 bare
occurrences are both true), the nine bare old-repository numbers (5, 7, 8,
9, 10, 11, 12, 13, 14) that now also exist, with different subjects, in
aikr-trust, the exact `onUnknown` and staleness-bound cells, and the merged
aikr #35 the contributions table does not cite. Page hashes are pinned to
2026-12-11: if a page changes, that check FAILs loudly and the recomputed
counts still print, so a fix shows up as a visible difference, never a
silent pass. An earlier draft of the review said three collisions, because
it only looked at open issues; computing over every bare number gives nine.
That correction is why this file computes instead of remembering.

## Part 2 — onUnknown, in the report's own situation

A checking agent asks the trust layer maintainer to publish a [landscape]
correction. Authority arrives through five hops; the maintainer hop has two
parents, so its scope may not exceed the intersection of the co-leads'.
Evidence is cached material under a 3600-second staleness bound, judged at
a fixed evaluation instant, so two runs are byte-identical. Ten records:
clean chain; a middle hop whose revocation source is unreachable (printed
as REVOCATION_UNVERIFIABLE, the code above, used here more widely than its
owners' narrow meaning — SOLUTIONS.md flags that choice); one record that
is revoked, unreachable, colliding and stale at once; unreachable plus
stale; stale only; reference #5 resolving to two materials; scope widening
past the parents' intersection; cached evidence 3599 and 3601 seconds old;
and a revocation field absent entirely. Ages are computed from timestamps,
scopes are set operations, collisions are SHA-256 digests. Outcomes are the
reviewer's four — ALLOW, REFUSE, NOT EVALUABLE, STALE, priority REFUSE >
NOT EVALUABLE > STALE > ALLOW — offered as one runnable way to give
`onUnknown` a typed reason: a check that could not be completed is neither
a pass nor a refusal.

Negative controls: an always-ALLOW judge is wrong on 8/10 scenarios, a
missing-evidence-as-pass judge is caught on four, and six mutations of the
fetched pages must each break a check. The lint has its own controls in the
review record: a flipped prefix is caught as a mismatch, a removed prefix
as bare.

## Where the shape comes from

The fixes are one chain in my own work, stated so a reader can discount it:
a reference that points to one thing, evidence another person can recompute,
and a gate that judges instead of letting an unknown pass quietly. That is
LGD-I / LGD-II / LGD-III in
[§1 "The Doctrine — three laws"](https://github.com/zhaoxinghua09-cell/lgd-theory/blob/3288f40fbc29413ee2904e383a29c8bf0f85d85e/docs/LGD-Lifecycle-Governance-Doctrine-EN-v1.0.md#L21-L27)
of the Lifecycle Governance Doctrine (the three laws share that one section;
"one identifier, one thing" is my instantiation of LGD-I, not a quotation),
with the
[four outcomes as a bench profile](https://github.com/SynomosAI/open-review-bench/blob/f51ab9d10cf81513f694f5965254bd9a1e68d1f9/FOUR_VALUE.md#L5-L14)
— the theory's earlier four-state set is a different set, with no STALE.
This directory sits in that bench,
[SynomosAI/open-review-bench](https://github.com/SynomosAI/open-review-bench/tree/f51ab9d10cf81513f694f5965254bd9a1e68d1f9),
which has its own registration round still owed and is not claimed green.

## Limits

Record-level field adjudication only. The demo records carry no signatures,
so no signature is verified; key lineage, history digests and signing-time
checks belong to the key-evidence-states work the report already cites and
are not re-implemented here. The report check reads the three pages and the
issue list as of the run; it does not re-read the full technical note or the
zero-knowledge note, and it does not compare the two repositories' copies
of the DIF note. Three unlinked references in the patch are inferred from
the report's own Answers table and flagged for an editor. Network is needed
for Part 1 and for linting the live report; Part 2 and linting a local file
are offline.
