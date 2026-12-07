# Who used it, and whether it survives next year

Two questions close the strategy: has anyone outside this project actually used the bench, and can it carry next year's cost. Both have a comfortable answer and a true one. The comfortable answer is a number of stars. The true answer here is zero external users, one holder behind four commit identities, no third-party implementation, and a survival verdict of **partly demonstrated, not sustainable**.

## What a record has to survive

A record of use goes into `adoption/ledger.jsonl` and is checked, not believed:

1. it is one of five kinds -- independent developer, open-source project, university group, enterprise team, third-party verifier;
2. it carries an authorisation with a name, a date and a scope; an authorisation with no date is a memory;
3. it names a task that was completed, not an interest that was expressed;
4. its evidence exists and still hashes to the digest recorded with it;
5. attention is not adoption: stars, views, downloads and mentions are refused as evidence and as the task;
6. a benefit claim names the case it was measured on;
7. a maintainer may not write themselves down as an outsider;
8. reuse counts agree with reuse dates, and one use is not a retained user.

The ledger today has zero lines. That is not an empty page waiting for a formality; it is the answer, and it is checked by `--check` rather than left out of the report.

## The yearly test

`adoption/survival.py` answers eight questions from named files, in three values only:

| question | where the answer comes from |
|---|---|
| real external users | accepted external records in the ledger |
| independent contributors | holders in `ip/contributors.json` other than the maintainer |
| third-party implementation | the `operator` field of `interop/engines/*.json` |
| a continuing maintainer | git log over 90 days, collapsed to holders by email |
| research output | claims carrying a doi or an external anchor |
| repeated use | records with more than one use |
| next year's cost | `adoption/funding.json` against a stated annual cost |
| still solving a real problem | a user **and** a second use |

UNKNOWN is never counted as YES, and "sustainable" requires eight yeses. On this tree the run prints 1 yes, 7 no.

## What money may not buy

`adoption/funding.json` records where the money comes from and what it is allowed to do. The check refuses a source that attaches strings to a verdict, a source that would close the protocol, and a single source above sixty percent of the total. Today there is no funding and no stated annual cost, which is why the cost question answers NO instead of UNKNOWN.

## What this page does not do

- It does not make a user appear. It makes the absence visible and refuses four ways of faking one.
- It does not prove a record is true because it has a digest; a digest proves the artefact did not change.
- It does not call the assessment independent: the same person wrote the questions and the answers, which is why every answer names a file.

---

*A translation of this page is available at [adoption-and-survival.zh-CN.md](adoption-and-survival.zh-CN.md).*