# Trial: we use it ourselves for a week before inviting anyone

Decision on 2026-12-01: this is not released to outsiders yet. It gets used by us first, for five working days, and every day's use is written down. A bench that breaks on its own first ten sentences has no business asking a stranger for theirs.

## The week, one action per day

| Day | What we do | What we want to see |
|---|---|---|
| 1 | Take one real thing we cannot fully evidence, write it as one sentence, open an issue | does `Echo` land on a card we agree with, or say `HUMAN`? If `HUMAN`, is the three-column ask correct? |
| 2 | Ask for a subject we know exists (`骨架:核心不变量`, `运转:CI`) | does the command it prints actually rebuild that history, unchanged? |
| 3 | Write a sentence that should be caught and is not | is the miss a keyword gap (a card fix) or a limit of string matching (a wording fix)? |
| 4 | Try to break it: blank body, one word, a huge pasted text, a link dump | does it still answer once, and never invent a verdict? |
| 5 | Read every page as if we had never seen it: README, TRY, STATUS, FORMATS, docs | where do we have to already know something the page never says? |

## The log (one row per day, in this file)

| Day | sentence used | what came back | wrong? how | fixed? commit |
|---|---|---|---|---|
| 1 |  |  |  |  |
| 2 |  |  |  |  |
| 3 |  |  |  |  |
| 4 |  |  |  |  |
| 5 |  |  |  |  |

## Rules during the trial

1. **Every defect gets fixed before the next day's test**, not batched into a release. The point of a week is to leave no known defect behind.
2. **A defect we cannot fix in a day is written down here** with the reason, so the release decision is made with it visible.
3. **Nothing goes to an outsider until day 5 is clean** — including the outbound drafts, which stay unsent.
4. **Readership stays zero during the week**, and that is fine: this week is for finding our own breakage, not for looking popular.

## Exit condition for release

- five log rows filled, every `wrong? how` cell addressed either by a commit or by a written reason;
- one full acceptance run (`python acceptance.py`, 12 stations) green on a clean clone;
- the day-5 reading pass produces no "I would not have known this" note left unanswered.
