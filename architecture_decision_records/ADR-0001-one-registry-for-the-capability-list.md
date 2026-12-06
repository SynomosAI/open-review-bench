# ADR-0001: one registry carries the public capability list

## Status

Accepted, 2026-12-06.

## Context

By round 25 the repository could state what it does in four places: `claims/claims.json`
(six claims and two refusals, each with an evidence level), `STATUS.md` (a table of
capabilities with links), `PANORAMA.md` (every page and script, for orientation), and the
requirement register (37 requirements, each bound to a deliverable and a command). Each was
true at the moment it was written and none was checked against another, so the cheapest way
to say something stronger than the evidence was to edit the page with the least checking --
and every page was the page with the least checking.

The task sheet asked for a public credibility system. The obvious reading was to write a
fourth document. That would have made the problem worse, because a fourth document is a
fourth place for a number to disagree with itself.

## Decision

One registry, `trust/registry.json`, holds the capabilities and the limitations. Two public
pages -- `trust_transparency_report.md` and `known_limitations.md` -- are rendered from it,
and `--check` compares them byte for byte against a fresh render, so editing a page by hand
fails on the next run instead of surviving until someone notices.

`STATUS.md` and `PANORAMA.md` remain, with a different job: STATUS explains the state of the
bench to a reader in prose, PANORAMA indexes what exists. Neither is allowed to carry a
capability statement that the registry does not, which is why both point at the registry
rather than restating it.

## Consequences

Adding a capability now means editing the registry, pointing it at a claim or a station that
must exist, and rendering. That is slower than typing a paragraph, which is the point. Two
classes of mistake became checkable and are checked: a level written above what the
reproductions support, and a limitation dropped because its paragraph was inconvenient.

The cost is a second structure to keep. It is paid by making the registry derivable in
principle -- every entry points at a claim or a station, and the numbers are compared with
the run rather than typed -- so the maintenance is one file, not one file per claim.

## Alternatives considered

- **Write a fourth document.** Rejected: it multiplies the disagreement surface.
- **Delete the other pages and keep only the registry.** Rejected: STATUS answers a different
  question (what works today, in prose) and PANORAMA answers another (what exists).
- **Generate everything, including STATUS, from the registry.** Attractive and out of scope:
  STATUS carries narrative judgements the registry has no field for, and a generated
  narrative is a worse narrative.