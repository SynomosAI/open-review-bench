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
| 1 | `本台可以承接 W3C VC Data Model 2.0 的一致性测试套件` | `HUMAN` — the three-column ask (object / where the evidence sits / how far you can go), plus "this creates no record" | not wrong, but it exposes a real hole: no card is about *hosting or being judged by an upstream suite*, so every sentence like this must fall to `HUMAN`. The most common outward claim we make has nowhere to land. Written down, not fixed (it needs a new kind of object, not a keyword) | open, see below |
| 2 | subject `骨架:核心不变量`; asked whether the command it prints actually rebuilds that history | first rebuild printed `dossier.json sha256 7bfcefd2…`; a second rebuild printed `sha256 46e04c15…` — **the same history, two different digests** | yes, and it was our most load-bearing kind of wrong: the dossier stamped itself with the wall clock (`generated_at = now`), so every rebuild hashed differently. A digest nobody can reproduce is not evidence; "your numbers must match ours" was false for the one artefact that carries the numbers | **fixed in code, same day**: `generated_at` replaced by `as_of` = the newest record's own timestamp, so the file is a function of its contents only; `acceptance.py` now rebuilds twice and refuses to pass if any of `dossier.json` / `dossier.md` / `DOSSIER.sha256` differs by one byte |
| 3 | put the repository itself on the bench: took the public tarball as a stranger would, in an empty directory, and ran every command the front page tells a reader to run | the front page said `37 python scripts, 67 pages`; the copy a stranger gets has **29 scripts and 57 pages**, and `python panorama.py --check` failed there. Two smaller things fell out: `pins_fetch.py --fetch` gave up after one dropped connection, and the `--check` failure said nothing about *which* number was wrong | yes, and of a specific kind: the page was describing **our working copy**, not **what a reader receives** — scratch files (eight `_patch_*.py`, `out_demo/`, `import/report_*.md`, four local notes) were being counted. A front page that overstates the repository is the same failure as a digest nobody can reproduce, only easier to notice | **fixed, same day**: counts now ignore local-only folders (anything starting with `_` or `.`, plus `out*`, `imports`, `import`, `uc30`, `fixtures`), the imported-plan report no longer counts, `--check` now prints the disagreeing line and the live numbers, `pins_fetch.py` retries three times while the fingerprint stays the only acceptance condition. A 23rd CI step (`python panorama.py --check`) now runs in a fresh clone, which is where the drift was invisible before. CI 23/23 green at `f0628f0`; stranger copy 8/8 steps rc=0. Same day, later: the same test showed three English pages (`CONTRIBUTING.md`, `PRIVACY.md`, `ROUNDS.md`) existed locally in the **pre-split** versions — `d80c14f`/`02ddc52`/`ea21d28` had moved the Chinese out and shortened them, and our working copy had never been refreshed, which is how the counts drifted in the first place. Local copies replaced with the repository's; the outward list is now declared at 54 pages, 39 URLs, 48 commands, with CI refusing to pass when the two disagree |
| 4 | eight degenerate inputs through the matcher: empty, whitespace only, one word, a 120 000-character paste, a 120-link dump, control characters, a Chinese sentence with an emoji, a pasted yaml block | every case exited 0 and printed exactly one shape: `EMPTY` for empty and whitespace-only, `HUMAN` for the other six; slowest was the 120 KB paste at 0.66 s; no reply contains a verdict word | two things wrong, neither of them in the matcher itself. (a) The CLI prints an internal state (`unknown`, `unknown-empty`, `unknown-human`) while `reply.md` heads with a shape (`GAP`/`SUBJECT`/`HUMAN`/`EMPTY`), and no page said the two vocabularies differ - my first harness read stdout, found no shape in any of the eight answers, and would have reported eight failures. (b) `--out` defaulted to `.`, so a stranger running `python probe.py --text "..."` from the repo root got `reply.md` and `probe.json` dropped into the tree - the same class as day 3's "the tool writes into the tree". | fixed same day: both vocabularies and their mapping (`unknown-human` is `HUMAN`) are written in the docstring, `--out` now defaults to empty and writes nothing unless asked, and the harness reads the first line of `reply.md` instead of stdout. Re-run: 8/8 exactly one shape, worst case 0.66 s, no files left behind |
| 5 | read the front pages as a stranger: README, TRY, STATUS, FORMATS, PANORAMA, OUTREACH, docs/pins, docs/filing-a-worksheet | two claims I expected to be missing were present and correct - the Python floor (3.10+, tested 3.13) and the one optional dependency (`cryptography`, only for signing); what was missing was the status | two gaps. (a) The front page never said the bench is **in trial and not released**: `TRIAL.md` existed, but only PANORAMA mentioned it, as a bare code span, so a stranger reading README would believe this is an open service and that issues are answered as a service. (b) No page said where output goes or that `out*/` is disposable: a reader saw `--out dossier/out/core` and had to infer it. | fixed same day: README now opens with a dated status block in both languages (`in trial, not released ... days 1-4 logged, day 5 blank, no review requests taken on anyone's behalf`) linking TRIAL.md, and TRY now says outputs go only to the `--out` you name and that anything under `out/`, `out_nine/`, `out_demo/` is gitignored scratch. Exit condition of the week is met on paper: five rows filled, every `wrong? how` addressed by a commit or a written reason |
| 6 | close the last of AIP's four narrowing dimensions: make budget a finding instead of a note that says NOT CHECKED | does a chain whose money grows get caught, and does anything get caught that should not be? | two things wrong, one of them by design. (a) In AIP a budget is `{currency, ceiling}`, not a number; my first plan compared the ceilings and would have passed a hop that went from EUR 25000 to USD 9000 - a different currency is not a smaller budget. Fixed by counting such a pair as *not comparable* rather than guessing, and printing the count. (b) **Eight places in the repository said "six"**: the docs page title, the AIP table row, the JSON notes, `ats/ats.md`, `ats/pics.md`, the PDF generator's three sentences, the acceptance message and the CI step name. That is the fourth time a number owned by code went stale in prose, so the ledger entry is the pattern, not the number. | fixed same day: `budget_widens` added (ceiling rises, disappears under a parent that stated one, or changes currency), `aip-budget-widened` is the third AIP chain, selftest 21 -> 26 checks; every "six" re-read by grep rather than by memory; PDF rebuilt from the generator (`--check` identical) | same day, pushed, CI 26 steps green |

## Rules during the trial

1. **Every defect gets fixed before the next day's test**, not batched into a release. The point of a week is to leave no known defect behind.
2. **A defect we cannot fix in a day is written down here** with the reason, so the release decision is made with it visible.
3. **Nothing goes to an outsider until day 5 is clean** — including the outbound drafts, which stay unsent.
4. **Readership stays zero during the week**, and that is fine: this week is for finding our own breakage, not for looking popular.

## Defects carried, not fixed (rule 2)

| found on | defect | why it is not fixed | cost of releasing with it |
|---|---|---|---|
| day 1 | a sentence about *hosting or being judged by an upstream test suite* always returns `HUMAN`, because the 19 cards are about fields of an assurance case, not about capability claims | fixing it means a new object class (an asset claim) and that is a design decision, not a keyword edit | an outsider asking "can you take the W3C suite" gets a three-column ask instead of an answer; the bench looks like it does not know its own inventory |
| day 3 | the stranger-copy script we keep beside the repository runs eight commands, the workflow runs twenty-two; a defect that only shows up after the steps it skips (the import tool writing a report into the tree) was invisible to it and only CI caught it | closing it means running the whole workflow locally, which needs a Linux shell and the same pip step; on this machine that is a second toolchain to keep true | our "a stranger can run it" claim rests on a script that is a subset of CI, and the gap between the two is exactly where something can hide |

## Additions made inside the trial window (disclosed, not counted as clean)

The freeze below says this week adds no tools. That was broken four times, on this date, by
things this repository now ships:

| added | what it is | why it was not deferred |
|---|---|---|
| `delegation/chain_check.py` | four invariants on an AI-to-AI delegation record | the case came from a real conversation about agent-to-agent authorisation, and a bench with no answer for it was missing the case people actually ask about |
| `ats/` | test purposes, a PICS-style declaration, a two-page attachment | the delegation invariants needed a shape a laboratory could adopt |
| `interop/filed.py` + `FILING.md` | the channel an outsider files a line through | before it, `interop/filed.jsonl` was 0 bytes with no stated rules |
| `pins_fetch.py` | rebuilds the five pinned texts from public URLs and their hashes | the last `SKIP` in `acceptance.py` was only un-runnable for people who were not us |

The honest reading: the trial is running while the thing under trial keeps changing. That is a
weaker trial than the one described above, and the release decision should be read with it.

## Exit condition for release

- five log rows filled, every `wrong? how` cell addressed either by a commit or by a written reason;
- one full acceptance run (`python acceptance.py`, 22 stations) green on a clean copy of the repository,
  *including* the stations that need `python pins_fetch.py --fetch` first;
- the day-5 reading pass produces no "I would not have known this" note left unanswered.
