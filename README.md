# Open Review Bench

![gaps](https://img.shields.io/badge/gaps%20named-19-lightgrey) ![coverage](https://img.shields.io/badge/covered%202%20%C2%B7%20analogous%209%20%C2%B7%20out%20of%20scope%208-informational) ![reply](https://img.shields.io/badge/replies-4%20fixed%20shapes-blue) ![self-tests](https://img.shields.io/badge/self--tests-9%20checks-brightgreen)

**[English](https://github.com/SynomosAI/open-review-bench/blob/main/README.md)** · **[中文](https://github.com/SynomosAI/open-review-bench/blob/main/README.zh-CN.md)** &nbsp;|&nbsp; [Open this page machine-translated into your language ↗](https://github-com.translate.goog/SynomosAI/open-review-bench/blob/main/README.md?_x_tr_sl=en&_x_tr_tl=zh-CN&_x_tr_hl=zh-CN)


> **A bench, not a body.**
> A place where outside people review, recompute and sign. It issues no conformance verdicts,
> grants no certifications, and speaks for no organization.
> 这是一个"台子"，不是机构：不发合格证、不做认证、不代表任何组织。


---

## English

### What it is for

When a standard or a test case goes up for review, there are usually only two options: trust the platform's screenshot, or trust the author's own account. This bench offers a third one.

- **Anyone can rerun.** Verifier source, fixtures and expected values ship in the box. Your numbers must match ours.
- **Every statement is a computed fact.** A seat's statement may only quote readings it just computed. Hit a forbidden word and the draft refuses to land.
- **One dossier per subject.** `run / coverage / issue / fix / witness / vote / approval` are chained by `prev + digest` in time order. Break the chain and the dossier refuses to be written; a missing record class is named on the spot.
- **Signing is a human act.** The Ed25519 private key stays with the holder. A seat has no key, and signing on someone's behalf is refused in code.

### One line in, one answer out, without anyone watching

Open a review-request issue and state one thing. Within about a minute a workflow answers, with no model and no key involved:

- it matches your sentence against the 19 gap cards and the recorded subjects;
- a known gap → it replies with what we have, why we cannot decide, and who can close it;
- a known subject → it replies with the command that pulls that subject's whole history;
- nothing matched → it replies asking for three things (object, evidence location, what depth you can go to).

Every reply is stamped `machine reply`, says it is a string match rather than a review, and appears **once per issue**. A human reply, if any, comes separately. See issue #1–#3 in this repository for the three runs that proved it, one of which shows the second trigger being cancelled instead of answering twice.

```mermaid
flowchart LR
  IN["someone writes one sentence"] --> E{"R0 · Echo<br/>string match, no model"}
  E -->|"lands on a gap card"| G["GAP<br/>card · why undecidable · who can close"]
  E -->|"names a subject"| S["SUBJECT<br/>one command to pull the whole history"]
  E -->|"matches nothing"| H["HUMAN<br/>three things a person needs"]
  E -->|"empty"| M["EMPTY<br/>what to put in"]
  G --> S1["R1 · named seat<br/>statement of computed readings only"]
  H --> S1
  S --> S1
  S1 --> P["R2 · holder<br/>signs, or refuses in writing"]
  P --> W["R3 · independent witness<br/>the only round that may say verified"]
```
### Three parts

| Part | What it does | Entry point |
|---|---|---|
| `seats/` (nine named AI ambassadors) | Nine named AI seats, one domain each, producing a pre-review queue and statements; merged into one page, never a wall of text | `seat_voice.py`, `ambassadors.json` |
| `dossier/` (approval dossier) | Collects every record for a subject, refuses on a broken chain, names each missing required class | `dossier/approval_dossier.py` |
| `gap-cards/` (gap cards) | For each field we cannot decide: why not, who can, and the command to rerun once they do | `gap-cards/gap_cards.py` |

### Prerequisites

Python 3.10+ (tested on 3.13, Windows 10 and Linux). Everything ships in the repository — `ambassadors.json`, `records/all.jsonl` (6 sealed records) and the fixtures are all committed, so nothing has to be generated before the self-checks run. The standard library covers all checks; only signing needs one package:

```bash
python -m pip install -r requirements.txt   # cryptography, for human_sign.py only
```

Optional, only to re-stamp the time anchor: `pip install opentimestamps-client`. Verifying an existing `.ots` needs no network.

### Five minutes

Run these from the repository root, after git clone.

```bash
python -m pip install -r requirements.txt   # once; only human_sign.py needs it
python seat_voice.py --selftest                 # 7 checks: AI witness not counted, drift named, forbidden words refused
python gap-cards/gap_cards.py --selftest        # 19 gap cards, 7 checks
python human_sign.py selftest                   # 4 checks: seats cannot sign, tamper refused
python seat_voice.py --ambassadors ambassadors.json --records records/all.jsonl \
       --core-lock remote-pins.json --base-dir _remote --out out_nine
python dossier/approval_dossier.py --records records/all.jsonl --subject '骨架:核心不变量' --out dossier/out/core
```

### Status, measured 2026-12-01 (unpolished)

- **Seats: nine, all "passport pending (awaiting holder approval)".** Every statement therefore carries two seals: `AI-AMBASSADOR` (not a human spokesperson) and `PASSPORT-PENDING`.
- **Ledger: 6 records, sealed in a `prev + digest` chain.**
- **External time anchor: three files** (two dossiers plus the ledger) submitted to OpenTimestamps calendars. They are **pending**, i.e. waiting for Bitcoin confirmation — not "anchored".
- **Independent witnesses: 0.** No machine can fill this slot.
- **Coverage: of the 19 UC30 fields, 2 covered / 9 analogous / 8 undecidable.** Every undecidable one says so; see `gap-cards/gap_cards.md`.

### Limits

- Not a standards body; issues no certification; makes no compliance finding.
- Never records a same-operator dry run as an outside test, and never records an AI seat as an independent witness.
- Claims no adoption, endorsement or recognition by any organization.
- Medical material is recorded and process-checked only; not medical, legal or investment advice.

### Licence

- Code: MIT.
- Documents and text: CC BY 4.0 with attribution. Files under `_remote/` are local copies of other repositories' text; rights stay with the original repositories and are not relicensed here.

---
