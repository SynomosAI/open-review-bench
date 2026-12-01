# Roles and permissions

Generated from `roles/role-map.json`. One artifact has one owner; a role that may draft may not approve.

## Contributions

| id | contribution | tier | owner | artifacts | may speak | status |
| --- | --- | --- | --- | --- | --- | --- |
| `C1` | Trust lifecycle framework | P0 | theory (`zhaoxinghua09-cell`) | `interop/phase-map.json`, `gap-cards/gap_cards.json` | holder, seat | active |
| `C2` | Assessment criteria and benchmarks | P0 | eval (`LGD-Eval`) | `acceptance.py`, `twin_check.py`, `finance_probe.py`, `interop/conformance.json`, `interop/worksheet.json` | holder, seat, echo | active |
| `C3` | Behavioural trust signals and silent failures | P0 | eval (`LGD-Eval`) | `probe.py`, `security_check.py` | holder, seat, echo | active |
| `C4` | Terminology package | P0 | theory (`zhaoxinghua09-cell`) | `FORMATS.md` | holder, seat | active |
| `C5` | Security gap analysis of open-source agents | P1 | eval (`LGD-Eval`) | none | holder | in progress: not citable as a result until the evaluation run finishes |
| `C6` | Human oversight integration | P1 | eval (`LGD-Eval`) | `human_sign.py`, `seat_voice.py`, `records/ledger-lock.json` | holder, seat, echo | active |
| `C7` | Machine-readable trust metadata | P1 | eval (`LGD-Eval`) | `schemas/gap_card.json`, `schemas/record.json`, `schemas/plan.json`, `schemas/seat.json`, `schemas/report.json` | holder, echo | active |
| `C8` | Use case: medical-device compliance toolchain | P2 | product (`stevenzhao07`) | none | holder | evidence not held in this environment; not citable until it is |
| `C9` | A runnable mapping instrument (this bench as an SDO input) | proposed | unassigned | `outreach/FG-TIDA-input-draft.md` | nobody yet | decision pending: fold into C2, or register as C9 under one account |

## Roles

| role | who | passport | can | cannot |
| --- | --- | --- | --- | --- |
| `holder` | Steven Zhao, the one person who holds the signing key | yes | sign, publish, cite, speak for contribution, approve | be replaced by an assistant, delegate the key |
| `seat` | the nine named domain seats | no | cite, draft | sign, publish, approve, speak for a contribution it does not sit in, close an issue on behalf of a person |
| `echo` | the R0 machine voice, voice-echo | no | cite, classify, answer with one of four shapes | sign, publish, approve, be the source of an external document, speak for a contribution |
| `outsider` | anyone outside this project | no | file a worksheet, cite, dispute a row | file under another party's name, be counted as a reviewer without a filing |
| `reviewer` | a third party who has actually run one check and said so in writing | no | cite, dispute a row, be counted | exist without a filing |

## What the map does not decide

- The host organisation (`SynomosAI`) hosts the repository and is not a source of any contribution. Hosting is not authorship, and no contribution is signed by the host.
- `C9` is the bench itself as an SDO input. It is unassigned on purpose: folding it into `C2` or registering it separately is a decision for the holder, and until then nothing may be filed under it.
- A role with `passport: no` cannot become a reviewer by being described as one; the reviewer role exists only when a filing exists.
