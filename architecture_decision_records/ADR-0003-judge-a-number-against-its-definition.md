# ADR-0003: judge a registry against the definition, not the last run

## Status

Accepted, 2026-12-06.

## Context

The capability registry states that the bench has 38 acceptance stations. The check compared
that number with `acceptance_report.json`'s total, which is what the last run actually walked.
Locally the total was 38 and the check passed. In CI the run deliberately drops the station
that needs inputs only a developer machine has, so the total was 37, and the same registry, on
the same commit, failed with:

> CAP-01 says 38 stations, the last run has 37

A clean copy of the published commit reproduced it. Nothing was wrong with the registry and
nothing was wrong with CI; the comparison had been written against a measurement whose value
depends on where it is taken.

## Decision

The number is compared with the definition: `complexity`-style, `trust/trust.py` counts the
stations registered in `acceptance.py` and requires the registry to match that count, on every
machine and in every mode.

The rule generalises: a stated number must be compared with the thing that makes it true, not
with the most recent observation of that thing. A station that is added to the bench without
the registry fails; a run that skips a station no longer does.

## Consequences

A self-check now proves the direction: the report is temporarily given a total of 37 and the
registry must stay clean; the file is restored byte for byte in a `finally` block, and the git
diff confirms the restore is exact.

The cost: the check can no longer catch "the registry says 38 but only 37 ran". That question
belongs to a different station -- the one that asks whether two machines agree -- and mixing
the two produced exactly the confusion this ADR removes.

## Alternatives considered

- **Accept either 37 or 38 in CI.** Rejected: a check that accepts two answers is not a check.
- **Have CI write a full 38-station report by faking the missing inputs.** Rejected: the
  station is skipped because the inputs are not there; inventing them would make the report
  describe a run that did not happen.
- **Drop the number from the registry.** Rejected: the number is the cheapest thing a reader
  can check against the tree, provided it means something stable.