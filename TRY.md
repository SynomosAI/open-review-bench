# Try it with one sentence

Three minutes, no account beyond the GitHub one you already have, nothing to install.

## Do this

1. You need a GitHub account (measured 2026-12-01: an anonymous visit is redirected to `github.com/login`). Any account will do.
2. Open **[a new review-request issue](https://github.com/SynomosAI/open-review-bench/issues/new?template=review-request.yml)**.
3. Write **one** sentence in the body — not in the title. Say what you want looked at.
4. Submit. Wait about a minute. You get one comment back.

## What comes back

The comment is one of four shapes, and it says which:

| You get | When | What it tells you |
|---|---|---|
| `GAP` | your sentence matches one of the 21 gaps we admit | the card, why we cannot decide, and who could close it |
| `SUBJECT` | your sentence names something we hold records for | one command that rebuilds that subject's whole history |
| `HUMAN` | it matched nothing | the three things a person needs from you |
| `EMPTY` | the body was blank | what to put there |

Outputs go to the `--out` directory you name. Anything under `out/`, `out_nine/` or
`out_demo/` is scratch: those paths are gitignored, no check reads them, and deleting them
changes nothing. No other command in this repository writes outside the directory you pass
it.

Each reply prints what the machine may and may not do, and how to rerun it yourself with `python probe.py --text "<your sentence>" --out out/x` (the reply goes to `out/x/reply.md`).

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
| Rerun a check | ten minutes, `pip install cryptography` | your own output, which you can paste back |
| Witness independently | nothing, but only you can do it | the only thing that can turn a record into a verified one |

Contact: post in the repo. We do not run a mailing list, and we do not claim endorsements from any organisation.
