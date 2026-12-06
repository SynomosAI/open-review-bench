# When the answer is "I cannot tell", and which kind

A bench that only knows two words — pass and fail — will eventually report its own downtime as someone else's
defect. A missing input becomes a failed test. A harness that raises becomes a product that fails. A rule that
cannot decide becomes a finding. None of those is a lie anyone told on purpose; each is what happens when the
only place to put a bad result is the failure column.

This page is the precedence that stops it. One observation goes in; one state comes out; the state names who
has to act before anything moves.

## The states

| state | report word | who has to act | may retry |
|---|---|---|---|
| OUT_OF_SCOPE | NOT_APPLICABLE | the requester, who asked for something this bench does not test | no |
| INCOMPLETE_OBSERVATION | NOT_RUN | the party that recorded the observation, who left a required field empty | yes |
| UNVERIFIABLE_CLAIM | UNKNOWN | the party that made the claim, who owes a check that can be run | yes |
| EVIDENCE_CONFLICT | HUMAN_REVIEW | a reviewer who is not the person who produced either exhibit | no |
| EVIDENCE_STALE | GAP | whoever can re-take the evidence, because the copy on file has aged out | yes |
| EVIDENCE_THIN | GAP | whoever can supply a second exhibit, because one is not enough here | yes |
| TOOL_FAULT | NOT_RUN | the maintainer of the harness that raised, not the owner of the object under test | yes |
| RULE_DEFECT | NOT_RUN | the author of the rule, who has to change the rule before it can decide anything | yes |
| NO_INPUT | NOT_RUN | the party that owes the input the test declares it needs | yes |
| DECIDED_FAIL | FAIL | the owner of the object under test | no |
| DECIDED_PASS | PASS | nobody, unless a reviewer disagrees | no |

The order is the precedence, and it is not cosmetic. An out-of-scope request beats a pass. A conflict beats a
clean reading. An incomplete record beats everything except scope, because nothing here is allowed to fill a
missing field in — the classifier refuses and says which field is empty rather than guessing what it would have
been.

**NOT_RUN is doing four different jobs** and the state, not the report word, is what tells them apart: absent
input, broken harness, defective rule, and a record too incomplete to read. A report that only printed NOT_RUN
would be as unhelpful as one that only printed FAIL. The state travels with it.

## What may never happen

Eighteen transitions are barred. The ones that matter are the seven non-decision states, each barred from
**both** verdicts:

- a harness fault may not become a pass, and may not become a fail;
- a rule defect may not become either;
- an absent input may not become either;
- thin evidence, stale evidence and conflicting evidence may not become either;
- an unverifiable claim may not become either;
- an out-of-scope request may not become either.

`--check` enforces this mechanically: every state whose `kind` is not `decision` must appear in the forbidden
list against `DECIDED_PASS` **and** `DECIDED_FAIL`, or the check fails. That is the whole point — the failure
mode this guards against is not a wrong answer, it is a bench that quietly turns "I could not tell" into "it
did not work", which reads as diligence and is actually a fabricated finding.

## The four confusions, named

The task book asks for four distinctions. Each is a pair of states that people merge by accident:

1. **A test that failed vs a test that could not run.** `DECIDED_FAIL` vs `NO_INPUT` / `TOOL_FAULT` / `RULE_DEFECT`.
2. **Evidence too thin vs the object failing.** `EVIDENCE_THIN` vs `DECIDED_FAIL`.
3. **A tool fault vs the object's fault.** `TOOL_FAULT` vs `DECIDED_FAIL` — the classic false negative, and the
   one that makes a bench look strict while it is only broken.
4. **A rule defect vs the object's defect.** `RULE_DEFECT` vs `DECIDED_FAIL` — a rule that could not decide has
   not judged anything.

Two more are named because they were already in the report vocabulary and had no owner: conflicting evidence
goes to a person (`HUMAN_REVIEW`), and evidence past its own validity is marked for review (`GAP`) rather than
counted.

## Not filling in the gaps

`INCOMPLETE_OBSERVATION` exists because the obvious helpfulness — supply the missing field from context — is
exactly what produces a report that looks complete and is not. The classifier returns `refused: true`, names the
missing field, and stops. Thirteen cases in `uncertainty/tests/cases.json` exercise the branches, including two
that are simply malformed input, and `--check` requires that every state be reached by at least one case so no
sentence sits there untested.

## What this does not do

- It does not decide whether a threshold is the right threshold. A rule can be perfectly executed and still be
  a bad rule; this page only guarantees that a rule which *cannot* decide is reported as that, not as a verdict.
- It does not resolve conflicts. It routes them to a person, and a person can still get it wrong.
- It does not stop a caller from reporting the state however they like downstream. It makes the state available
  and testable; using it is a separate act.
- The precedence itself is a judgement. Someone could reasonably put scope last instead of first. The
  self-test pins the order that is written down, not the only defensible order.

Eleven states, eighteen barred transitions, ten rules, thirteen cases, fourteen self-checks:
`python uncertainty/uncertainty.py --check`.