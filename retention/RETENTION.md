# Retention

Rendered by `python retention/retention.py --render`. Nothing on this page is counted by hand.

**16 class(es), 0 renewal(s), clock started 2026-12-08.**

The other half of [docs/deletion.md](../docs/deletion.md): that page says how something may leave, this one says how long it stays. A deletion boundary with no retention never asks whether anything should have gone; a retention period with no deletion boundary loses the record of it going.

| class | covers | kept for | why that period |
| --- | --- | --- | --- |
| `floor-report` | `reports/ORB-REPORT-0001.json*` | never deleted | the signed report and its signature are what this bench exists to produce; deletion/floor.json already says they do not go, and a period here would contradict it |
| `floor-manifest` | `publish/evidence-manifest.json` | never deleted | the manifest names the hashes the report was computed over; without it the report is a sentence about nothing in particular |
| `floor-claims` | `claims/claims.json` | never deleted | the claim ledger is the report's own account of what it does and does not claim; a claim that expires becomes a claim nobody made |
| `floor-design` | `deletion/floor.json` | never deleted | the floor list itself is the boundary; if the list can expire, the boundary it describes expires with it |
| `claims` | `claims/*` | never deleted | a receipt is evidence that somebody outside looked, and evidence of an outside look does not stop being true with age; both files are kept whole |
| `deletion-records` | `deletion/*.jsonl` | never deleted | a tombstone and a retraction are the only record that something left; a record with an expiry is how a deletion becomes an absence again |
| `reports` | `reports/*` | 3650 days | ten years matches how long a supervisory file is kept in the jurisdictions this bench cites, and there is no reason for a signed artefact to live less long than the file it sits in |
| `ledger` | `ledger/*` | 1095 days | three years covers a supervisory cycle and then some; beyond that the blobs are recoverable from the commit the report names |
| `audit` | `audit/*` | 1095 days | the audit describes one run of one commit, and that commit is recoverable; three years is longer than any dispute over a run has lasted here |
| `diagnose` | `diagnose/*` | 1095 days | the self-diagnosis is a snapshot of what the bench could not see about itself on a day; keeping it three years keeps the honest record of that blindness |
| `interop` | `interop/*` | 1095 days | engine reports and merges are derived from the run's own report, so they are reproducible; three years is generous for a derived artefact |
| `publish` | `publish/*` | 1095 days | the inventory and the stage ledger say what was published when; three years covers the window in which anyone asks, and the commits outlive it |
| `retention` | `retention/*` | 1095 days | the policy is rewritten in place rather than accumulated, so its history belongs to git and only the current text needs keeping |
| `deletion-code` | `deletion/*` | 1095 days | the checker and its pages are code, and code is kept as long as the thing it checks; the records beside it are the ones kept forever |
| `docs` | `docs/*` | 365 days | documents describe the design as it stands and are rewritten rather than accumulated; a year is long enough for a reader to have read them |
| `default` | `*` | 365 days | everything else is code, schema or test fixture that the commit holds; a year is long enough for the tree to be reproducible without this class, and the catch-all exists so that no file is left undecided |

First match wins, top to bottom: the floor sits first because it is the most specific promise in the file.

## Renewals

None. No class has been extended, because none has come due.

---

A period nobody checks is a sentence. The checker reads every class against the tree: a class that covers nothing, a file that no class covers, and a floor file put on a clock are all refusals, and a class that comes due is a refusal until it is renewed in writing or its files are buried with a tombstone.
