# One baseline, seven statuses

Ten briefs arrived in a single day. v1.0 set the stages, v1.1 added the evidence ledger, v1.2 the
self-diagnosis, v1.3 the correction path, v1.4 cross-environment validity, v1.5 uncertainty, v1.6
public credibility, v1.7 complexity, v1.8 asset protection, v1.9 the demand that all of it be
merged. Each one restated what came before it, in slightly different words, and none of them
superseded anything on its own.

The practical result was that "is it done" had ten answers. The answer that got used was the
convenient one: the commit landed, the build went green, so it must be done. A project that
answers that way cannot be adopted, because an adopter needs the unflattering answer.

## What now exists

`spec/master_specification.json` holds one row per numbered section of every brief: an identifier,
the brief and section it came from, a priority, an owner, an acceptance condition, one of seven
statuses, and the evidence named beside it. `spec/sources/` holds the ten briefs as received, so a
row's section can be checked against the text rather than taken on trust.

`spec/master_spec.py` checks the baseline and refuses four things by name:

- an identifier that repeats, or a status outside the seven;
- a section that no longer exists in the brief it names -- the text is the authority;
- a section that became neither a requirement nor an exclusion, which is how a ten-document brief
  quietly becomes a three-document one;
- a requirement marked ACCEPTED whose evidence does not resolve to a file in this tree or a station
  that runs in `acceptance.py`.

`spec/baseline.json` freezes the identifier set and the statuses. Adding a requirement or moving
one to ACCEPTED after the freeze needs an amendment carrying the eight answers the brief asks for,
with an approver named. That is the whole of the "no new core requirement without approval" rule:
not a promise, a file that fails.

## The seven statuses, and what they are not

EXISTING, PARTIAL, NOT_IMPLEMENTED, NOT_TESTED, FAILED, BLOCKED, ACCEPTED. ACCEPTED is the only
one that makes a claim about the world, and it is the only one that requires evidence to resolve.
A green build is not evidence of anything here; the station that enforces this reads the row, not
the workflow.

Three requirements are BLOCKED and will stay blocked until someone outside this repository acts:
an outside reproduction, an independent verifier network, and the authority levels that need the
project owner to fix the boundary of what counts as exceeding authority in writing.

## What this does not do

It does not make the project mature. Ten of eighty-one requirements are accepted; the rest are
counted as they are. A baseline is a way of not lying about that, not a way of fixing it.
