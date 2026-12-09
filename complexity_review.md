# Complexity review

Measured on 2026-12-08, from `python complexity/complexity.py --check`. This page is rendered from `complexity/modules.json`, which `--scaffold` builds out of `requirements/requirements.json`; nothing here is described by hand.

| | count |
|---|---|
| packages and root scripts on disk | 92 |
| covered by at least one requirement | 53 |
| covered by no requirement (in the debt register) | 39 |
| core (three or more requirements depend on them) | 4 |
| requirements | 100 |

## Core modules, and the interface that may not drift

A module is core when three or more requirements run through it, so a change to its command surface is a change to several promises at once. Each one's command list is frozen by sha256 in `complexity/core_contracts.json`.

| module | requirements | commands |
|---|---|---|
| interop | R16, R17, R18, R45, R46 | 5 |
| publish | R14, R53, R54 | 3 |
| reports | R29, R32, R65 | 3 |
| uc30 | R19, R22, R23, R24, R25, R26, R27 | 7 |

## The gate a new part must pass

A part marked `new` in the register cannot be checked unless it answers eight questions, five words each, in its own entry:

| question | what a bad answer looks like |
|---|---|
| need | "users would probably like it" |
| existing | "nothing does exactly this" without naming what is close |
| testable | a claim only a demo can show |
| maintenance | "low", with no count behind it |
| adoption | "it makes the project look complete" |
| credibility | "more features means more trust" |
| security | "it only reads files" when it also writes |
| simpler | silence |

Two parts have answered it so far: architecture_decision_records, complexity, trust. The answers are in `modules.json` and are checked, not narrated here.

## Modules no requirement covers

These are not failures; they are parts that arrived before the requirement register did, or that serve a purpose the register has not yet stated. Each is listed in `technical_debt_registry.md` with a review date.

| module | kind |
|---|---|
| ambassador_review.py | script |
| ats | package |
| audit | package |
| auto_record.py | script |
| core_voice.py | script |
| docs | package |
| dossier | package |
| drift | package |
| examples | package |
| finance_probe.py | script |
| fitness_check.py | script |
| gap-cards | package |
| human_sign.py | script |
| import_plan.py | script |
| kit | package |
| lessons | package |
| locks.py | script |
| merge_records.py | script |
| outreach | package |
| outreach_check.py | script |
| outward | package |
| outward_probe.py | script |
| panorama | package |
| panorama.py | script |
| pins_fetch.py | script |
| probe.py | script |
| project-a | docs |
| publish_parity.py | script |
| requirements | package |
| roles | package |
| schema_check.py | script |
| schemas | package |
| seat_voice.py | script |
| security_check.py | script |
| seed_run_records.py | script |
| tools | package |
| twin_check.py | script |
| voice.py | script |
| zh_cover.py | script |

## What this review does not do

It does not judge whether a module is well written, whether its tests are good, or whether the repository should exist at all. It answers one question per part: which requirement asked for this, what command proves it runs, and if nothing did, when will someone look at it again. A part that answers all three can still be a bad idea; a part that answers none cannot be defended at all.
