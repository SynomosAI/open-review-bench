# ADR-0002: a page may not copy another page's counts

## Status

Accepted, 2026-12-06. It reversed a decision taken the same day, four hours earlier.

## Context

The transparency report ended with a line stating the acceptance result: 38 stations,
how many passed, how many were skipped, how many failed. It was written as a convenience
for a reader who wanted the number without opening another file.

It made the check unfixable. Acceptance changes the report; the page carried a copy of the
acceptance counts; so the page went stale whenever a run changed; `trust --check` compared
the page with a fresh render, found a difference, and failed; the failing station changed the
acceptance result; so the next run changed the page again. Four hours went into watching the
same two stations fail for a reason that had nothing to do with either of them.

The general shape is worth naming: a copy of a number is a second place for it to live, and
the second place always updates later than the first.

## Decision

The page states where the counts are and refuses to restate them:

> Acceptance at the time of rendering lives in `acceptance_report.md`. This page does not copy
> its numbers: a page that copies another page's counts goes stale by itself, and the three
> pages would then disagree with each other instead of with the world.

The same rule is now applied to the station total in the registry: the count is read from
`acceptance.py` (the definition) rather than from the last run (a copy of a measurement).

## Consequences

A reader needs two files instead of one to see a capability and its current result. That is
a real cost and it is accepted, because the alternative is a page that is wrong between runs
and a check that cannot tell a stale copy from a real regression.

The check became stable: two consecutive acceptance runs give the same page, so a failure in
`trust --check` now means something changed in the registry, not that a run happened.

## Alternatives considered

- **Exempt the count line from the byte comparison.** Rejected: an exemption is a hole, and
  the next thing to be exempted would be the count most worth checking.
- **Render the page after every acceptance run, automatically.** Rejected: it hides the
  staleness instead of removing it, and it makes a render a side effect of a check, which is
  how a check starts writing while it measures.
- **Keep the copy, accept a red check between runs.** Rejected: a check that is red when
  nothing is wrong trains everyone to ignore it.