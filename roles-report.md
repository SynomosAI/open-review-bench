# Roles and permissions

Generated from `roles/role-map.json`. One artifact has one owner; a role that may draft may not approve; a contribution names one working group and, once issued, one `FG-TIDA-WGx-nnn` number.

## Working groups

| group | name | what it takes |
| --- | --- | --- |
| WG0 | Use cases | submissions and the submission template |
| WG1 | CDRA - Continuous and Dynamic Remote Attestation for Agentic AI | attestation evidence, lifecycle, measurement of a claim |
| WG2 | IBEA - Identity, Behaviour and Enforcement for AI Agents | behaviour, signals, enforcement and human control |
| Incubation | Incubation | ideas not yet owned by a WG |

## Contributions

| id | group number | WG | contribution | tier | owner | artifacts | may speak | status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `C1` | not issued | WG1 | Trust lifecycle framework | P0 | theory (`zhaoxinghua09-cell`) | `interop/phase-map.json`, `gap-cards/gap_cards.json` | holder, seat | active |
| `C2` | not issued | WG1 | Assessment criteria and benchmarks | P0 | eval (`LGD-Eval`) | `acceptance.py`, `twin_check.py`, `finance_probe.py`, `interop/conformance.json`, `interop/worksheet.json` | holder, seat, echo | active |
| `C3` | not issued | WG2 | Behavioural trust signals and silent failures | P0 | eval (`LGD-Eval`) | `probe.py`, `security_check.py` | holder, seat, echo | active |
| `C4` | not issued | WG1 | Terminology package | P0 | theory (`zhaoxinghua09-cell`) | `FORMATS.md` | holder, seat | active |
| `C5` | not issued | WG1 | Security gap analysis of open-source agents | P1 | eval (`LGD-Eval`) | none | holder | in progress: not citable as a result until the evaluation run finishes |
| `C6` | not issued | WG2 | Human oversight integration | P1 | eval (`LGD-Eval`) | `human_sign.py`, `seat_voice.py`, `records/ledger-lock.json` | holder, seat, echo | active |
| `C7` | not issued | WG1 | Machine-readable trust metadata | P1 | eval (`LGD-Eval`) | `schemas/gap_card.json`, `schemas/record.json`, `schemas/plan.json`, `schemas/seat.json`, `schemas/report.json` | holder, echo | active |
| `C8` | not issued | WG0 | Use case: medical-device compliance toolchain | P2 | product (`stevenzhao07`) | none | holder | evidence not held in this environment; not citable until it is |
| `C9` | not issued | Incubation | A runnable mapping instrument (this bench as an SDO input) | proposed | unassigned | `outreach/FG-TIDA-input-draft.md` | nobody yet | decision pending: file into a WG, or keep as Incubation material under one account |

## Numbers already issued to sibling packages

| package | number |
| --- | --- |
| c45-skill-metrics | `FG-TIDA-WG0-004` |
| use case 30 | `FG-TIDA-WG0-056` |
| a28-behavioural-signals | `FG-TIDA-WG1-005` |
| a18-skill-supply-chain | `FG-TIDA-WG1-006` |

## Roles

| role | who | passport | can | cannot |
| --- | --- | --- | --- | --- |
| `holder` | Steven Zhao, the one person who holds the signing key | yes | sign, publish, cite, speak for contribution, approve, file into a working group | be replaced by an assistant, delegate the key |
| `seat` | the nine named domain seats | no | cite, draft | sign, publish, approve, speak for a contribution it does not sit in, file into a working group, close an issue on behalf of a person |
| `echo` | the R0 machine voice, voice-echo | no | cite, classify, answer with one of four shapes | sign, publish, approve, be the source of an external document, speak for a contribution, file into a working group |
| `outsider` | anyone outside this project | no | file a worksheet, cite, dispute a row | file under another party's name, be counted as a reviewer without a filing |
| `reviewer` | a third party who has actually run one check and said so in writing | no | cite, dispute a row, be counted | exist without a filing |

## What the map does not decide

- The host organisation (`SynomosAI`) hosts the repository and is not a source of any contribution. Hosting is not authorship, and no contribution is signed by the host.
- `C9` is the bench itself as an SDO input. It is unassigned on purpose: folding it into `C2` or registering it separately is a decision for the holder, and until then nothing may be filed under it.
- A role with `passport: no` cannot become a reviewer by being described as one; the reviewer role exists only when a filing exists.
