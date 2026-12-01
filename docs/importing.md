# Importing someone else's plan

Feature asked for on 2026-12-01: we need to be able to take in another party's preset or plan. Built as `import_plan.py`, and built deliberately narrow, because the interesting risk here is not file formats — it is a stranger's checklist quietly becoming our policy.

## What import does

It records that a plan exists, in one given form, and it classifies every check in it against the cards we already publish.

`python import_plan.py --file plan.json` — import, append one ledger row, write a report.
`python import_plan.py --file plan.json --dry-run` — same report, ledger untouched.
`python import_plan.py --selftest` — 7 checks, no network.

## What import does not do

- it does not create a gap card;
- it does not change `gap_cards.json` (the self-test checks the file digest before and after);
- it does not mark anything covered, and it does not touch the records chain;
- it does not assume the author agrees with our classification;
- it does not fetch the plan from a URL. A file you hand it is a file you vouched for.

## The plan shape

```json
{
  "author": "who wrote it",
  "title": "what it is",
  "source": "url or file it came from",
  "checks": [
    {"id": "P01", "field": "passport_subject", "question": "does the passport name its subject?"}
  ]
}
```

Only `checks` is required to be meaningful; other keys are kept as given. A sample sits in `examples/plan_sample.json` — labelled as an example, not a third party, so it cannot later be mistaken for evidence of outside interest.

## Three verdicts, and no fourth

| Verdict | Meaning | What happens next |
|---|---|---|
| `mapped` | the field already has a card; the card's own status (`covered` / `analogous` / `out_of_scope`) is printed beside it | nothing automatic — their check now has a name |
| `proposal` | the field is new to us | a human decides whether it becomes a card; import creates nothing |
| `unreadable` | no id or no question | counted and shown, never guessed at |

## Why the ledger

Every real import appends one row to `imports.jsonl`: the plan's sha256, who and where it came from, the three counts, and two lists — what the import proves (that this plan existed in this form on that date) and what it does not (that any check is a card, that the author agrees, that anything is covered). The sha256 is the dedupe key: importing the same file twice writes nothing the second time, and says so.

## Limits, stated

- JSON only. CSV or a slide deck has to be transcribed into this shape first, by hand, so that a human has read it.
- The classification is a field-name lookup plus a word-count on the question; a plan whose fields are described in prose will land in `proposal`, which is the correct place for "we do not have a card for this".
- Importing says nothing about whether their checks are good. That judgement is a review, and reviews need people.
