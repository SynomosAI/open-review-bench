# Formats, one per thing we hand over

Written 2026-12-01. A format nobody can check is a preference; these are checkable. `python schema_check.py` validates every artifact that ships, and `--selftest` proves the checker still refuses a document that should fail.

## The table

| Artifact | What it is | Format | Checked by |
|---|---|---|---|
| a plan from someone else | their checklist, imported | JSON: `author` / `title` / `source` / `checks[]` | `import_plan.py`, `schemas/plan.json` |
| a gap card | one thing we cannot decide | JSON item: `card` / `field` / `status` / equivalents / `proves` / `does_not_prove` | `schema_check.py` |
| a ledger record | who did what, hash-chained | JSONL row: `subject` / `kind` / `actor` / `at` / `prev` / `digest` | `schema_check.py`, `locks.py` |
| a seat | one voice and its permissions | JSON item: `id` / `slug` / `passport` / `duty` / `may` / `may_not` | `schema_check.py` |
| a report | what a run found | Markdown with a title, a table, and a **What this does not prove** section | `schema_check.py` |
| a reply | the answer to one sentence | Markdown: kind line, meaning line, one table, one Next, signature | `probe.py --selftest` (9 checks) |
| offtake numbers | a stable digest for a run | `<field>_stable` canonical sha256, never the file hash | `uc30/check_uc30.py --stable-check` |

## The report shape, which is the one people argue about

A report is a run written down, so it has exactly five parts and no sixth:

1. a title whose first line starts with `# `;
2. a table — the rows are the findings, not the narrative;
3. counts, in a table, of what was checked and what disagreed;
4. a heading **What this does not prove**, with at least one `- ` bullet;
5. the next action, if any.

Four verdict words are refused in a report on sight: `approved`, `passed review`, `certified`, `verified by us`. A report states what a run did; a verdict is a person's signature and lives in a signed record instead.

`import/report_*.md` follows the same five parts: the plan's digest, three counts, the per-check table, the blocking statement that importing changed nothing.

## The plan shape

```json
{"author": "who", "title": "what", "source": "where it came from",
 "checks": [{"id": "P01", "field": "passport_subject", "question": "…"}]}
```

`checks[]` is the only part with teeth: each check is `mapped` (a card exists), `proposal` (a new field a human must decide) or `unreadable` (no id or no question). Import never writes a card, and the self-test checks the cards file's digest before and after.

## Rules that keep formats from drifting

1. A schema change lands in a commit that says which artifact drifted and why — the same commit, not a later one.
2. `schema_check.py` runs in CI on every push; a red run is not "cosmetic".
3. Any change to the 19 cards must run `python locks.py --write cards` in that same commit (and say so). Any new ledger row: `--write records`.
4. A format may be stricter than its data was yesterday; it may never be looser to make a run pass.

## Not standardised yet, on purpose

- the dossier JSON (`dossier/out/*/dossier.json`): it is derived from the ledger, and its shape is still moving — a schema now would freeze a draft;
- the `OUTREACH` drafts: prose, not an interchange format;
- the Chinese pages (`*.zh-CN.md`): mirror pages, checked for links, not for structure.

## What this does not prove

- that a document following the format is a good document — a well-formed table can still be a wrong claim;
- that every artifact is checked: the three listed above are not;
- that the schemas are right, only that they are enforced.
