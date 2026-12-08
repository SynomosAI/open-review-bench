# Deletion, and where it stops

Every bench in this neighbourhood can produce a signed report. Almost none of them can tell you what
happens to it afterwards. The roadmap has carried that gap as one row since the first round, marked
**not yet**, with the reason written next to it: *a signed report that can be deleted proves nothing,
and the boundary has not been written*.

This page writes the boundary. `deletion/deletion.py` checks that the tree obeys it.

## The floor

Four files may never be deleted:

- `reports/ORB-REPORT-0001.json` — the report body;
- `reports/ORB-REPORT-0001.json.sig` — the signature over it;
- `publish/evidence-manifest.json` — the list of hashes the report was computed over;
- `claims/claims.json` — the ledger of what this repository claims about itself.

Remove any one of them and the report stops being evidence while still looking like a file. A
withdrawal dressed up as housekeeping is the quietest way to make a bad result disappear, and it is
the one this bench will not do. The list is in `deletion/floor.json`, with the reason, so that
changing it is a visible edit rather than a judgement made in passing.

## The tombstone

Everything else may go, but not silently. A deleted file leaves a row in
`deletion/tombstones.jsonl`:

```json
{"path": "docs/old.md", "sha256": "…", "deleted_on": "2026-12-07",
 "by": "Zhao Xinghua", "why": "superseded by docs/old.zh-CN.md", "auth": "ADR-0009"}
```

Six fields, and each one is refused when it is missing or wrong: the path, the hash the file had when
it went, the day, the person, the reason, and the decision that authorised it. The person rule is the
same one the report stages and the claim ledger apply — an agent, model, workflow, bot, script or
pipeline in the `by` field is refused, because an instrument may not certify its own housekeeping
either.

Two consequences follow, and they are the reason the record exists:

**A published path that is simply gone is refused.** `publish/inventory.json` names every file this
bench once stood behind. If one of them is not in the tree and no tombstone says who removed it and
why, the checker fails with *was published and is gone, and no tombstone says who removed it or why*.
That file did not get deleted. It vanished, and vanishing is not an operation this bench recognises.

**A tombstone for a file that is still there is a replacement, not a deletion.** It is accepted only
when the row also says what replaced it. Otherwise the record is a claim about the tree that the tree
contradicts.

## Withdrawal is not deletion

A report that turns out to be wrong is not deleted and is not quietly rewritten. It is retracted, in
`deletion/retractions.jsonl`, naming the report, the day, the person, the reason, and what replaces
it. The original stays where it is, and the retraction is refused if the report file it points at no
longer exists — because that is a deletion wearing the word "retracted".

## What this does not prove

- **The record can be edited.** Anyone with commit access to this repository can delete a file and,
  in the same commit, write a tombstone that lies about who did it and why. What the record changes is
  that the lie has to be written down, in a file, in a form a reader can compare against
  `publish/inventory.json` and the git history. Absence is easy to miss; a false row is not.
- **Nothing outside this repository is covered.** A clone, a fork, or a copy of the zip is outside the
  checker's reach, and always will be. This governs the tree the bench publishes, not every copy of it.
- **The floor is four files because the report is one report.** When a second report exists, the floor
  has to grow with it, and the list is the place that happens — visibly.
- **Zero tombstones is the honest number today.** Nothing that was once published has been removed
  from this tree, so the file is empty. An empty record and a missing one look the same on disk; the
  difference is that this one is read.

Station 56 in the acceptance battery runs the checker's twenty cases, then hands it four records that
break the boundary on disk — a floor file buried, a tombstone with no authorising decision, one signed
by a workflow, and a published path gone with nothing said — and requires each refusal to name the
rule it broke.