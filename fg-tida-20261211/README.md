# FG-TIDA checkers, 2026-12-11

Ten small, standard-library-only Python checkers that accompany contributor
material for ITU-T FG-TIDA. Each one turns a decision question — what should a
receiver decide when authority, evidence or identity is incomplete, old, or
known bad? — into stated cases with stated expected verdicts, so a reader can
run the cases, disagree with a row, and say exactly which row.

These are contributor inputs for discussion. Nothing here is a working-group
position, and the Focus Group has not agreed any of it. Every result below is
a same-operator run: the author ran the author's own cases on 2026-12-11,
Linux x86_64, Python 3.12.3, twice with identical output. That shows each
table is internally consistent and deterministic. It is not external
validation, and a rerun or a harder case from anyone else is worth more than
another run by the author.

## How to run

No installation, no network, no account. Download one script (or this folder)
and run it with Python 3:

    python3 incubation-027/check_027.py

The eight incubation checkers also take a `--negative` flag, which runs
deliberately wrong checkers against the same cases — one that allows
everything, and one carrying the specific defect the revision fixes — and
prints how many cases each gets wrong. A suite a wrong checker can pass proves
nothing, so the controls are in the same file as the cases:

    python3 incubation-027/check_027.py --negative

## What is here, and the expected last line

| Folder | Question | Expected last line |
|---|---|---|
| `incubation-027/` | Freshness-gated provider selection: may evidence gathered under a replaced provider be reused? | `check_027 self-test 16/16` |
| `incubation-028/` | Several parents, one child, and cycles: the meet of all parents, never the union | `check_028 self-test 16/16` |
| `incubation-029/` | Freshness-gated authority at the moment of the act: how old may a standing answer be? | `check_029 self-test 15/15` |
| `incubation-030/` | Continuity evidence across instance restarts: lineage, not just a session token | `check_030 self-test 15/15` |
| `incubation-031/` | One delegation chain, several hops: authority only narrows, the parent is the bound | `check_031 self-test 16/16` |
| `incubation-032/` | Bench input for WG2 D3: agent identity under changing composition | `check_032 self-test 12/12` |
| `incubation-033/` | Mapping input for WG2 D4: intent-based policy beside legacy policy at one enforcement point | `check_033 self-test 13/13` |
| `incubation-034/` | Revocation lag, decided on a stated timeline | `check_034 self-test 13/13` |
| `wg2-hardest-case/` | Three-hop delegation where everything is wrong at once: widening, expiry, a timed-out revocation lookup and an old cache, with times computed from timestamps | `total: 12/12 matched expected, 0 mismatched` |
| `wg2-14-three-claims/` | Delegation, execution and receipt as three claims that fail independently (WG2 charter issue 14 shape) | `cases 9/9` |

The WG2 hardest-case fixture prints its negative controls in the normal run
(an always-allow checker matches only 2 of its 12 cases, and removing the
scope widening flips the stacked case back). The three-claims script carries
its negative cases in the case list itself: a record for a different
operation, and an unauthoritative log line, must not confirm execution.

## Verdicts

Most of these use four verdicts in a stated priority: REFUSE (known bad)
outranks NOT EVALUABLE (evidence missing or malformed), which outranks STALE
(evidence known and too old), which outranks ALLOW. Missing evidence is never
a quiet pass, and an age that is known and too old is not missing evidence —
the receiver's next action differs, so the record should too. The names are a
stated profile; a group that prefers other names can rename them and the cases
still separate the situations.

## Limits, plainly

These are decision tables and small models over stated fields. They do not
parse a protocol message, do not verify a signature, do not perform a real
revocation or status lookup, and cannot show that a stated age, chain state
or record is true. Budget, window and lag values in the cases are examples for
a group to set, not findings and not proposed values. "Authoritative" in the
three-claims script is a flag in the fixture, not something the checker
establishes. Passing these cases shows a decision rule agrees with the stated
rows; it says nothing about a real implementation's behaviour in the field.

## Disagreeing usefully

The most useful response is a case one of these tables decides wrongly, or a
row whose expected verdict you would set differently, with the reason. Open an
issue on this repository with the case; it will be run, the data returned, and
the table revised in the open where the case is right.

Xinghua Zhao, FG-TIDA contributor.
