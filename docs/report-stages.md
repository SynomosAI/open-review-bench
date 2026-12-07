# Three marks, and who may write each

A report is written, and it is finished. Between those two moments there is a ladder, and until now the bench had no word for the steps on it: a report the machine wrote an hour ago and a report two independent readers had gone through looked the same in the tree — both a JSON file with a signature beside it.

    draft      a run wrote it. Nobody has recomputed anything.
    verified   a checker recomputed the report from the tree.
    reviewed   a named person read it and said what they read.

Each mark names different work and a different person, which is why they are not interchangeable and why one of them cannot be reached by trying harder.

## The log

`reports/stage_steps.jsonl` — one appended line per step, never edited:

```json
{"at": "2026-12-08T06:02:11+0800", "commit": "bad344…", "run": 47925114610,
 "from": "draft", "to": "verified", "by": "maintainer",
 "why": "the checker recomputed the four fields, the manifest hashed the list, the signature verifies",
 "evidence": {"report_sha256": "5784…", "manifest_digest": "sha256:…", "plan_hash": "sha256:…",
              "rule_version": "rules-…", "environment_fingerprint": "env-…",
              "manifest_names_this_report": true, "signature_present": true}}
```

The evidence block is recomputed when the step is taken and checked against the tree every time the ladder is read. A mark that quotes evidence nobody can reproduce is a claim about a tree that no longer exists.

## What the checker refuses

- a step that jumps a rung — **a report does not become reviewed by being written**;
- a step that goes backwards, or a chain whose `from` is not where the report already stood;
- a `verified` mark with no evidence, or whose report/plan/rules/machine are no longer the ones on disk;
- a manifest in the evidence that does not name this report's commit;
- a `reviewed` mark signed by an agent — the word list that catches `agents/run_all`, `model`, `bot` and the rest is in `publish/stages.py`, and it is a word list, not a proof;
- a `reviewed` mark that does not say what was read.

Eight cases in `--selftest`, and station 54 hands the same checker three broken logs on disk.

## Why an agent stops at verified

`verified` means a checker recomputed the report from the tree — same operator, different instrument. An agent can do that honestly, and this repository's report stands at exactly that mark: verified on `bad3443…`, not reviewed.

`reviewed` means a person whose name can be looked up read the thing and said so. An agent writing that line for its own report is the one failure mode the mark exists to prevent, so the checker refuses it by name rather than by convention.

## The honest limit

A `reviewed` line is a claim with a name on it, not proof of reading. What the ladder does is make each claim cost something traceable: a person, a date, the rung below it, and the list of what they said they read. Anyone can forge all three marks in a fork; what they cannot do is make the fork's line appear under the commit this repository names.

`reports/STAGES.md` is rendered from the log and states where the report stands right now, and what the next mark would cost.