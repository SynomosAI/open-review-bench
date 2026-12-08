# Deletion, and where it stops

Rendered by `python deletion/deletion.py --render`. Nothing on this page is counted by hand.

**4 file(s) on the floor, 0 tombstone(s), 0 retraction(s).**

## The floor

A report is four things: the body, the signature over it, the manifest that names the hashes it was computed over, and the claim ledger it answers to. Any one of them can be removed, and the report stops being evidence while still looking like a file. So none of them is deletable. A report that turns out to be wrong is retracted, not deleted: the original stays, and a row in retractions.jsonl says what replaced it.

| path | may be deleted |
| --- | --- |
| `reports/ORB-REPORT-0001.json` | no, never |
| `reports/ORB-REPORT-0001.json.sig` | no, never |
| `publish/evidence-manifest.json` | no, never |
| `claims/claims.json` | no, never |

Everything not on this list may be deleted, once a tombstone says so.

## Tombstones

None. Nothing that was once published has been removed, or nothing has yet been written down. Both readings are the same file, which is the point of the record.

## Retractions

None. No report has been withdrawn.

---

The rule this page exists to state: a file that was published and is now gone, with no row here, did not get deleted. It vanished, and vanishing is not an operation this bench recognises.
