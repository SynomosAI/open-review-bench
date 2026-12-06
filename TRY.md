# Try it with one sentence

Three minutes, no account beyond the GitHub one you already have, nothing to install.

## Do this

1. You need a GitHub account (measured 2026-12-01: an anonymous visit is redirected to `github.com/login`). Any account will do.
2. Open **[a new review-request issue](https://github.com/SynomosAI/open-review-bench/issues/new?template=review-request.yml)**.
3. Write **one** sentence in the body — not in the title. Say what you want looked at.
4. Submit. A machine comment comes back. When we timed our own issue on 2026-12-06 it landed in 4 seconds; nobody has timed a stranger's, so we do not print an average.

## What comes back

The comment is one of four shapes, and it says which:

| You get | When | What it tells you |
|---|---|---|
| `GAP` | your sentence matches one of the 23 gaps we admit | the card, why we cannot decide, and who could close it |
| `SUBJECT` | your sentence names something we hold records for | one command that rebuilds that subject's whole history |
| `HUMAN` | it matched nothing | the three things a person needs from you |
| `EMPTY` | the body was blank | what to put there |

Outputs go to the `--out` directory you name. Anything under `out/`, `out_nine/` or
`out_demo/` is scratch: those paths are gitignored, no check reads them, and deleting them
changes nothing. No other command in this repository writes outside the directory you pass
it.

Each reply prints what the machine may and may not do, and how to rerun it yourself with `python probe.py --text "<your sentence>" --out out/x` (the reply goes to `out/x/reply.md`).

## What you can say to reach a card

The matcher is a table, and the table has two vocabularies: the field name as we spell it
(`stage_evidence`), and ordinary phrases mapped onto it ("stage evidence", "reason code"). Measured
2026-12-07 with `python probe.py --vocab`: **all 23 cards can be reached without typing a field name**, and
all 70 listed phrases were run through the matcher and each landed on the card it is listed for, and on no
other card: the table is narrow, one phrase to one card.

Two days ago the same command said 20 of 23. The three that could only be reached by typing the field were
`inclusion`, `policy_eval` and `policy_ref`, and the six plain sentences we wrote for them all fell through to
`HUMAN`. Those six sentences are now three of the phrases the table carries, and a self-test keeps them landing:

| Sentence | Card |
|---|---|
| "we cannot show that our result was included in their ledger" | GAP-03 `inclusion` |
| "nothing proves the item was taken into the register" | GAP-03 `inclusion` |
| "the rule was checked against the policy in force that day" | GAP-22 `policy_eval` |
| "we cannot show which policy version judged the request" | GAP-22 `policy_eval` |
| "the record does not name the policy it was decided under" | GAP-23 `policy_ref` |
| "we cite a policy but never say which one" | GAP-23 `policy_ref` |

The price of adding words is a false hit, not a miss, so eight sentences that must match nothing were written
**before** the words went in - about a policy being published, a register of companies, a registered domain, a
software version - and a self-test holds all eight to matching nothing.

None of this measures how people talk. It counts phrases we chose, so a phrase we listed can be one nobody
would say, and a card with six phrases is not six times easier to find than a card with one.

## Examples that work

| Sentence | Likely answer |
|---|---|
| "the `stage_evidence` field is never checked for a pacemaker case" | `GAP` → GAP-14 |
| "show me everything you hold on the invariant backbone" | `SUBJECT` |
| "our vendor sends us a PDF and we trust it" | `HUMAN` — it will ask for the object, the location, and how far you can go |

## What this will not do

- It will not tell you whether your work is good. It has no verdict to give.
- It will not create a record. Nothing you write here becomes evidence until a person signs it.
- It will not answer twice. One issue, one machine comment; a human reply, if any, comes separately.
- It will not improve by being asked nicely. The matcher is a table, not a model.

## If the answer is wrong

That is the most useful thing you can send us. Open the issue and say "this should have been #<card>" — the mismatch is a real defect in the card list, and the fix is a commit anyone can read.

## If you want to go further

| Level | What it costs you | What it produces |
|---|---|---|
| Say one sentence | a minute | a machine reply |
| Rerun a check | ten minutes, `git` and Python only | your own output, which you can paste back - the three commands, the outputs, and what counts as a receipt are on [docs/outsider-run.md](docs/outsider-run.md) |
| Witness independently | nothing, but only you can do it | the only thing that can turn a record into a verified one |

Contact: post in the repo. We do not run a mailing list, and we do not claim endorsements from any organisation.
