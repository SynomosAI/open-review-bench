# Panorama — read this before anything else

One page. If a later page disagrees with this page, this page is the one to fix.

## What this is, in one sentence

You write one sentence about an assurance case; a matcher with no model in it answers with
the named field that cannot be closed, or says a human must look.

That is the whole product. Everything else in the repository either supports that sentence or
is evidence that it is true.

## The three doors

| you want to | do this | what you get |
|---|---|---|
| try one sentence | `python probe.py --text "…" --out out/x` | one of four shapes, and the card it lands on |
| know whether the bench is honest | `python acceptance.py` | every station, pass or fail, no summary that hides a failure |
| argue with a row as an outsider | fill `interop/worksheet.json`, then `python interop/file_worksheet.py --file interop/worksheet.json` | one line in `interop/filed.jsonl` (rules: [interop/FILING.md](interop/FILING.md)) |

Nothing else is needed to start. The other sixty-odd scripts exist for the day someone asks
"why should I believe you", not for the first day.

<!-- counts:start -->
| thing | count |
| --- | --- |
| python scripts in the repository | 194 |
| markdown pages | 289 |
| gap cards, each with a lookalike pair | 23 / 23 pairs |
| sealed records | 7 |
| rows in the interoperability table | 12 (3 covered, 6 analogous, 3 absent) |
| outside filings (someone who is not us) | **0** |
| acceptance stations registered (all modes) | 74 — `--ci` runs 73; `pinned theory texts` is local-only |
| cards that illustrate a claim on the theory page | 15 of 23 (5 on §1 phase, 7 on §2 no-trust, 3 on §3 unit-of-interop; 8 on no claim) |
| contribution packages, assigned | 9, 8 assigned |
| directories the counts skip, declared with reasons in `panorama/ignored.json` | 10 |
<!-- counts:end -->

## The four layers, and what each is load-bearing for

| layer | what is in it | why it exists | may grow? |
|---|---|---|---|
| **core** | `probe.py`, `gap-cards/`, `records/`, `twin_check.py`, `acceptance.py` | answers the one sentence, and proves the answer is reproducible | no, only repaired |
| **evidence** | `locks.py`, `security_check.py`, `finance_probe.py`, `uc30/`, `dossier/`, `seat_voice.py`, `human_sign.py`, `pins_fetch.py` | turns "trust us" into "run this"; `pins_fetch.py` rebuilds the five pinned theory texts from public URLs, so the last `SKIP` is one command ([docs/pins.md](docs/pins.md)) | no, only repaired |
| **interface** | `interop/`, `interop/filed.jsonl`, `roles/`, `outreach/` | the only place an outsider can write something | **yes, this is the growth area** |
| **scaffolding** | `schemas/`, `linkcheck.py`, `panorama.py`, `import_plan.py` | keeps the other three layers honest about their own shape | no |

## What this is not

Not the only bench in this project's toolchain. There is one internal gate — the Assurance
Instrument Test Bench, 试真台 — and it judges the opposite thing from this one: our own drafts,
corpora, implementations and channels, before they go out. It needs credentials, network probes
and unpublished material, so it cannot live here: if this repository acquired those, the answer
would stop being recomputable by a stranger, which is the only property it has.

Two benches, two objects. A result from the gate is never a result from this bench. This is the
only one meant for outsiders.

## If you feel lost, that is the design failing, not you

Between 2026-11-28 and 2026-12-01 ten instruments were added: locks, ten drills, five schemas,
a finance list, a plan importer, nineteen lookalike pairs, a twelve-row mapping table, an
outsider worksheet, a role map, a draft input document. Each was defensible on its own. Together
they outgrew one person's memory, and no front page was written until now. That is a defect of
this repository, and this page is the repair.

**Freeze, until `TRIAL.md` has five days of entries:** no new instrument. The allowed work is
fixing what exists, and listening when the first outsider writes in `interop/filed.jsonl`.

## What is the actual state, without adjectives

- Outside reviewers: **0**. Every expected value was written by the same hand as the matcher.
- Holder's real key: **not created**. Every signature present is a labelled demonstration key.
- Time anchors: pending, not confirmed.
- Contributions: nine packages, one unassigned (`C9`), none holding a `FG-TIDA-WGx-nnn` number of
  its own. Sibling packages of the same source do hold numbers; those are examples, not this
  bench's numbers.
- Readership: 0 views, 0 clones.

## Order of work, if you only have an hour

1. Run `python acceptance.py`. If any station fails, that is the hour.
2. If all pass, read `interop-report.md`'s "what this does not prove" section, and check that you
   agree with every line of it.
3. If you agree, the next hour is not in this repository: it is finding one person who will run
   one command and write one line in `interop/filed.jsonl`.
