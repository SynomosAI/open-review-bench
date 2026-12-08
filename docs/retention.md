# Retention

`docs/deletion.md` says how something may leave this tree, and where leaving stops. This page says how
long it stays. Neither half works alone: a deletion boundary with no retention never asks whether
anything should have gone, and a retention period with no deletion boundary loses the record of it
going.

The roadmap carried `a stated retention period` as **not yet** since the first round, with the reason
written next to it: *retention is the repository's own history, which is not a policy*. A git history
keeps everything, which sounds like retention and is really the absence of a decision — nobody chose how
long a report lives, so nothing can ever be wrong about it.

`retention/policy.json` makes the decision, and `retention/retention.py` checks that the tree obeys it.

## One class per kind of evidence

Each class states four things: what it covers, how long it is kept, why that long, and — where it
applies — that it is never deleted at all. **First match wins, top to bottom**, so the four floor
classes come first: they are the most specific promises in the file.

| What | Kept | Why that long |
| --- | --- | --- |
| the report, its signature, the evidence manifest, the claim ledger, the floor list itself | never | these are what a report is; a period here would contradict `deletion/floor.json` |
| `claims/*` — the ledger and any outside receipts | never | a receipt is proof that somebody outside looked, and that does not stop being true with age |
| `deletion/*.jsonl` — tombstones and retractions | never | they are the only record that something left; a record that expires makes the deletion an absence again |
| `reports/*` | 10 years | matches how long a supervisory file is kept in the jurisdictions this bench cites |
| `ledger/`, `audit/`, `diagnose/`, `interop/`, `publish/` | 3 years | one supervisory cycle and some; all of it is recoverable from the commit a report names |
| `docs/` and everything else | 1 year | documents describe the design as it stands and are rewritten, not accumulated |

The last row is a catch-all on purpose. A file that no class covers is a file nobody decided about, and
that is the state this page exists to end — so the checker refuses an uncovered file by name.

## The four refusals

**A class that states a period without saying why.** "1095 days" with no sentence behind it is a
number, not a policy. The basis has to be long enough to be an argument — the checker requires more than
a token.

**A class that protects nothing.** A match string that hits no file in the tree is a promise about an
empty set, and it will stay empty without anyone noticing. A class whose files are all buried under
tombstones counts as having hit something: that is the designed exit, not an oversight.

**The floor on a clock.** Any class covering a file in `deletion/floor.json` must keep it forever. A
retention period that expires the report is a deletion with a schedule.

**A file no class covers.** Refused, with the first few named.

## Coming due is an event, not a footnote

A class that has passed its date, with files still in the tree, is a refusal until one of two things is
written down: a renewal in `retention/renewals.jsonl` — who, until when, why — or tombstones for the
files under it. A renewal that does not actually move the date forward, that is signed by an agent or a
workflow, or that tries to renew something the policy keeps forever, is refused.

`python retention/retention.py --due` prints the date each class falls on, so that the question is
answerable before it is asked.

## What this does not prove

- **It does not enforce deletion.** When a class comes due the checker fails; it does not remove the
  files. Removal is a decision with a person's name on it, and it goes through `deletion/deletion.py`
  with a tombstone.
- **The dates are only as good as the clock that starts them.** One `from` date governs every class, so
  a class added later is measured from the policy's start, not from its own first file. That is
  conservative — it can only make a class fall due earlier — and it is stated here rather than hidden.
- **It says nothing about copies.** A clone, a fork, a downloaded zip keeps whatever its holder keeps.
  This governs the tree this bench publishes.
- **No class has come due yet, so nothing has been renewed.** `retention/renewals.jsonl` is empty. The
  earliest date is 2027-12-08, and the file will have to be read for the first time then.

Station 57 in the acceptance battery runs the eighteen cases, then hands the checker four policies that
break the rules on disk — the floor on a clock, a class with no basis, a policy that leaves files
undecided, and one whose clock started in 2015 so a class has come due — and requires each refusal to
name the rule it broke.