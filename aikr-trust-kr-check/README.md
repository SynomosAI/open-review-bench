# Trust KR draft report — recomputed review + onUnknown demo

One standard-library Python file, no login, no keys, written 2026-12-11 as
the runnable material behind a review comment on the W3C AI KR draft report
(https://w3c-cg.github.io/aikr-trust/report2026.html). It is the reviewer's
own work, same-operator: not the Trust KR Task Force's checker, and nothing
here claims the report or the group adopted any of it.

## Run it

```
python3 aikr_onunknown_check.py
```

Expected summary lines (measured 2026-12-11, Linux, Python 3.12.3):

```
report checks 23/23
demo scenarios 10/10
negative controls 8/8
```

`--demo` runs the demo offline; `--negative` runs only the controls;
`--allow-changed` downgrades the source-hash pins to warnings.

## Part 1 — the report, recomputed from the public pages

Fetches the report, the trust layer page and the full landscape map, plus
the public GitHub issue list, and recomputes: 25 trust entries identical
row for row on both maps, tables of 9 / 11 / 18 rows, 34 issue and
pull-request links, the nine bare old-repository numbers (5, 7, 8, 9, 10,
11, 12, 13, 14) that now also exist, with different subjects, in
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
clean chain; a middle hop whose revocation source is unreachable
(REVOCATION_UNVERIFIABLE in Nicholas Templeman's trust-state vocabulary);
one record that is revoked, unreachable, colliding and stale at once;
unreachable plus stale; stale only; reference #5 resolving to two
materials; scope widening past the parents' intersection; cached evidence
3599 and 3601 seconds old; and a revocation field absent entirely. Ages
are computed from timestamps, scopes are set operations, collisions are
SHA-256 digests. Outcomes are the reviewer's four — ALLOW, REFUSE,
NOT EVALUABLE, STALE, priority REFUSE > NOT EVALUABLE > STALE > ALLOW —
offered as one runnable way to give `onUnknown` a typed reason: a check
that could not be completed is neither a pass nor a refusal.

Negative controls: an always-ALLOW judge is wrong on 8/10 scenarios, a
missing-evidence-as-pass judge is caught on four, and six mutations of the
fetched pages must each break a check.

## Limits

Record-level field adjudication only. The demo records carry no signatures,
so no signature is verified; key lineage, history digests and signing-time
checks belong to the key-evidence-states work the report already cites and
are not re-implemented here. The report check reads the three pages and the
issue list as of the run; it does not re-read the full technical note or the
zero-knowledge note. Network is needed for Part 1; Part 2 is offline.
