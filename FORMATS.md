# Reply formats

One sentence in, one comment out. The comment has **one of four shapes**, and the shape never improvises. If a reply looks different from the template for its kind, that is a bug, not a style choice.

`Echo` writes these. Read [ROUNDS.md](ROUNDS.md) for why R0 is not allowed to say anything else.

---

## The four kinds

| Kind | When | First line |
|---|---|---|
| `GAP` | your sentence matches one of the 21 gap cards | ``### `GAP` — this lands on a gap we already admit`` |
| `SUBJECT` | your sentence names something we hold records for | ``### `SUBJECT` — we hold records for this`` |
| `HUMAN` | nothing matched | ``### `HUMAN` — nothing matched, a person has to look`` |
| `EMPTY` | nothing was written | ``### `EMPTY` — I read nothing`` |

Kind is always the second word of the first line, in backticks, so a reader can tell within one glance what they got.

## Fixed slots

Every reply is built from the same five slots, in this order:

| # | Slot | Rule |
|---|---|---|
| 1 | **kind line** | `### ` + backticked kind + ` — ` + one plain sentence |
| 2 | **meaning line** | one sentence of *what this means for you*, never what it means about the work |
| 3 | **table** | always present, 1 header row + 1+ body rows; cells never contain a newline, never contain a claim |
| 4 | **Next** | starts with `**Next:**`, names exactly one action, and links to it |
| 5 | **footer** | `**Echo** · machine reply · not a review, not a verdict`, then a collapsed `Echo — who this is` block with duties and permissions |

Nothing else. No greeting, no thanks, no "great question", no follow-up question.

## The four tables

**`GAP`** — one row per card, at most three.

| Gap | Field | Why we cannot decide | Who could close it | What we have |
|---|---|---|---|---|

**`SUBJECT`** — one row per subject, at most three; the command is in the row.

| Subject | Pull the whole history |
|---|---|

**`HUMAN`** — fixed, never varies; it is the form we ask a stranger to fill.

| What a human needs | Why | Example |
|---|---|---|

**`EMPTY`** — fixed, one row.

| What to put in | Example |
|---|---|

## Word rules

- Every sentence says what *we* cannot do, never what *you* did wrong.
- Banned inside a reply: `valid`, `invalid`, `pass`, `fail`, `certified`, `approved`, `verified`, `coverage achieved`. `probe.py --selftest` fails if a verdict phrase appears.
- A number may appear only if a command in the same reply prints it.
- At most 30 lines, footer excluded — if a topic cannot fit, it does not belong in R0.

## Why a table and not prose

Rounds 1–3 argue. R0 does not argue; it sorts. A table makes sorting visible: the row you landed in, the row that is empty, the column that says who can close it. Prose would let the machine sound like it has an opinion, which it does not have the right to hold.

## Live evidence, one issue per shape

| Kind | Issue | What was said |
|---|---|---|
| `GAP` | [#4](https://github.com/SynomosAI/open-review-bench/issues/4) | "`stage_evidence` 这个字段为什么你们判不了？" - replied GAP-14 |
| `SUBJECT` | [#5](https://github.com/SynomosAI/open-review-bench/issues/5) | asked for the full history of a subject we hold |
| `HUMAN` | [#6](https://github.com/SynomosAI/open-review-bench/issues/6) | a sentence that fits no card and no subject |
| `EMPTY` | [#10](https://github.com/SynomosAI/open-review-bench/issues/10) | a blank body - and the first two attempts (#8, #9) show a workflow bug, kept visible |

Each thread carries exactly one machine comment. Issues #8 and #9 exist because the workflow could not run at all - that failure is part of the record, not erased.
## Check it yourself

```bash
python probe.py --selftest                      # 9 checks, including "one shape per outcome"
python probe.py --text "<your sentence>" --out out/x   # writes out/x/reply.md
```

Then compare `out/x/reply.md` against this page. If the shape differs, the bug is ours.
