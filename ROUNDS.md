# Rounds

**[English](https://github.com/SynomosAI/open-review-bench/blob/main/ROUNDS.md)** · **[中文](https://github.com/SynomosAI/open-review-bench/blob/main/ROUNDS.zh-CN.md)** &nbsp;|&nbsp; [Open this page machine-translated into your language ↗](https://github-com.translate.goog/SynomosAI/open-review-bench/blob/main/ROUNDS.md?_x_tr_sl=en&_x_tr_tl=zh-CN&_x_tr_hl=zh-CN)


> A week-long review does not fail because one check is wrong. It fails because nobody knows **who is supposed to speak next**. So the bench runs in rounds, each with one owner and one exit condition.


---

## English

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
### The four rounds

| Round | Who acts | Triggered by | What comes out | Exit condition |
|---|---|---|---|---|
| **R0 · echo** | a deterministic script (`probe.py`) | someone opens an issue | a machine-stamped reply: which gap card you landed on, or which subject's dossier to pull | a reply exists (once per issue) |
| **R1 · seat** | one named AI seat (`seat_voice.py`) | a maintainer runs it, or a comment asks for it | a statement that quotes only computed readings, carrying `AI-AMBASSADOR` and `PASSPORT-PENDING` | the statement's numbers match a fresh run |
| **R2 · human** | the holder, with their own key | R1 exists and the holder decides | a signed record, or a refusal | signature verifies, or the reason is written down |
| **R3 · witness** | someone with no relationship to us | they volunteer | an independent signature | they sign; we never sign for them |

Rounds never skip. R0 can answer in a minute because it claims nothing; R1 may speak only facts it just computed; R2 is the only round that can turn anything into an approval; R3 is the only round that can call it verified.

### What each round may not do

- **R0** may not say a finding is valid, and may not create a record.
- **R1** may not approve, may not use a forbidden word, and may not speak without both stamps.
- **R2** may not sign for a seat, and may not sign an unreviewed diff.
- **R3** may not be played by us, and may not be replaced by a model reading the file.

### R0 has a name: Echo

The machine that answers in round R0 is called **Echo**, and it signs every reply that way. The name is a registration, not an honour:

| Field | Value |
|---|---|
| Seat id | `voice-echo` (no passport; not one of the nine) |
| Round | R0 only |
| May | read issues · post one comment per issue · read this repository |
| May not | approve · record · label · close · merge · speak as a person |
| Runs on | GitHub Actions, no model, no key - `probe.py` string match |
| Reply shape | one of four fixed shapes, spec in [FORMATS.md](FORMATS.md) |

Naming it makes one thing harder to do: blame "the system" for an answer. There is a specific thing that answered, it printed what it may and may not do, and you can rerun it with one command.
### Why rounds, and not one pipeline

A single pipeline can only report red or green. Rounds separate **"the machine answered"** from **"a person decided"** — which is exactly the distinction an outside reviewer cares about, and the one that is easiest to blur when everything runs in one job.

### What runs by itself

- R0 runs on GitHub, on every new issue, with no model and no key.
- The self-test suite runs on every push and every Monday (schedule) — a red run is visible without anyone logging in.
- Nothing in R1–R3 runs by itself. That is deliberate: a seat that speaks without being asked, or a human approval produced without a human, would be the one thing this bench exists to prevent.

---
