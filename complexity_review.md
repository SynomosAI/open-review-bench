# Complexity review

Measured on 2026-12-13, from `python complexity/complexity.py --check`. This page is rendered from `complexity/modules.json`, which `--scaffold` builds out of `requirements/requirements.json`; nothing here is described by hand.

| | count |
|---|---|
| packages and root scripts on disk | 134 |
| covered by at least one requirement | 55 |
| covered by no requirement (in the debt register) | 79 |
| core (three or more requirements depend on them) | 12 |
| requirements | 167 |

## Core modules, and the interface that may not drift

A module is core when three or more requirements run through it, so a change to its command surface is a change to several promises at once. Each one's command list is frozen by sha256 in `complexity/core_contracts.json`.

| module | requirements | commands |
|---|---|---|
| cite | R70, R71, R75 | 3 |
| diagnose | R31, R151, R152 | 2 |
| governance | R42, R160, R161, R162, R163, R164, R165, R166, R167 | 2 |
| interop | R16, R17, R18, R45, R46 | 5 |
| offline_verifier | R40, R124, R125, R153 | 4 |
| preflight.py | R73, R157, R158, R159 | 2 |
| publish | R14, R53, R54, R81 | 4 |
| receipts | R126, R127, R128, R129, R130, R131, R132, R133, R134, R135, R137, R138, R139, R140, R142, R143, R144, R145, R146, R147, R148, R149, R150 | 18 |
| release | R79, R80, R82, R84, R85, R86, R87, R88, R89, R90, R91, R92, R93, R94, R95, R96, R97, R98, R99, R100, R101, R102, R103, R104, R105, R106, R107, R108, R109, R110, R111, R112, R113, R114, R115, R116, R117, R118, R119, R120, R121, R122, R123, R141 | 15 |
| reports | R29, R32, R65, R77 | 4 |
| stations | R58, R154, R155, R156 | 2 |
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
| acceptance_history | package |
| aikr-trust-kr-check | package |
| ambassador_review.py | script |
| angles.py | script |
| ats | package |
| audit | package |
| audit5.py | script |
| auto_record.py | script |
| composition_check.py | script |
| contamination.py | script |
| core_voice.py | script |
| deusproof_check.py | script |
| dossier | package |
| drift | package |
| evidence_record.py | script |
| examples | package |
| ezell-delegation-check | package |
| fg-tida-20261211 | package |
| fg-tida-20261216 | package |
| fg-tida-20261216-itu-replies | package |
| fg-tida-20261219 | package |
| fg-tida-geneva-terms | package |
| finance_probe.py | script |
| fitness_check.py | script |
| four_value.py | script |
| gap-cards | package |
| grader_redteam.py | script |
| human_sign.py | script |
| import_plan.py | script |
| jewel-fixtures.py | script |
| jewel47_mapping_check.py | script |
| jewel_fixture.py | script |
| kit | package |
| lag_tests.py | script |
| layers.py | script |
| lessons | package |
| locks.py | script |
| luna-aims-uc10-check | package |
| merge_records.py | script |
| nti-merkle-check | package |
| orie-trust-anchor-check | package |
| outreach | package |
| outreach_check.py | script |
| outward | package |
| outward_gate.py | script |
| outward_probe.py | script |
| panorama | package |
| panorama.py | script |
| pccp_monitor.py | script |
| pins_fetch.py | script |
| probe.py | script |
| project-a | package |
| publish_parity.py | script |
| receiver.py | script |
| recordweb-issued-copy.py | script |
| recordweb_candidate_check.py | script |
| recordweb_candidate_generate.py | script |
| recordweb_candidate_redteam.py | script |
| reliability.py | script |
| report_skeleton.py | script |
| requirements | package |
| rishabh_paired_fixture.py | script |
| roles | package |
| schema_check.py | script |
| schemas | package |
| seat_voice.py | script |
| security_check.py | script |
| seed_run_records.py | script |
| six-value-check | package |
| stacked-halt-check | package |
| tools | package |
| trajectory.py | script |
| twin_check.py | script |
| vc-data-integrity | package |
| voice.py | script |
| w3c-agent-identity-20261219 | package |
| w3c-ai-agent-protocol-20261219 | package |
| witness.py | script |
| zh_cover.py | script |

## What this review does not do

It does not judge whether a module is well written, whether its tests are good, or whether the repository should exist at all. It answers one question per part: which requirement asked for this, what command proves it runs, and if nothing did, when will someone look at it again. A part that answers all three can still be a bad idea; a part that answers none cannot be defended at all.
