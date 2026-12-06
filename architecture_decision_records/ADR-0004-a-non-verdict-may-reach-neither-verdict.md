# ADR-0004: a state that is not a verdict may reach neither answer

## Status

Accepted, 2026-12-05, recorded here on 2026-12-06 because the decision outlived the round
that made it and nothing had written it down as a decision.

## Context

The bench mixed up two failures: a subject that failed the test, and a bench that could not
run the test. Both produced a red line in the report. The result was that a tool fault, an
out-of-date piece of evidence or a request outside the scope was recorded against the subject,
which is the single easiest way for a testing instrument to be dishonest without anyone
intending it.

Round 24 introduced an eleven-state machine. The interesting part is not the states but the
transitions: each non-verdict state had to be forbidden from reaching **both** verdicts, and the
forbidding had to be mechanical, because a rule written in prose is a rule that will be
followed until it is inconvenient.

## Decision

`uncertainty/state_machine.json` lists eleven states and eighteen forbidden transitions. Every
state whose `kind` is not `decision` must carry two entries: forbidden to `PASS` and forbidden
to `FAIL`. `uncertainty/uncertainty.py --check` enforces it, and a state with only one entry
fails the check.

The classifier refuses rather than completes: a missing field produces `refused: true` naming
the field, never a default fitted from context.

## Consequences

A report can now say "I could not test this" as a first-class outcome, and the acceptance
station `failing is not the same as not being able to test` reads the machine and fails if a
non-verdict state can reach a verdict.

The cost is verbosity: eighteen transitions must be maintained, and adding a state means adding
its two prohibitions. That is the price of not having the alternative, which is a state that
silently behaves as a pass.

## Alternatives considered

- **One state named UNKNOWN with a note.** Rejected: the note is prose, and prose does not
  refuse anything.
- **Let the classifier infer the missing field.** Rejected in the strongest terms available:
  a completed report built on a guessed field is worse than a refusal, because it looks like
  evidence.
- **Keep the prose rule and rely on review.** Rejected: review is not present on the day the
  rule is broken.