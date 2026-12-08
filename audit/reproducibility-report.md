# Reproducibility

Commit `f33773ace9f2cdb3f82427b5da6dc08daddedaf0`, taken from `publish/inventory.json` rather than from `git rev-parse`, because a download of the tree carries no history and a report has to survive that.

| what | value |
|---|---|
| published files in the inventory | 648 |
| fixtures in EXPECTED.json | 82 |
| reason codes defined | 37 |
| stations | 67 |

To repeat: download the commit as a zip, `python -m venv .venv`, install `requirements.txt`, run `python acceptance.py --ci --out-dir <dir>`, then `python audit.py --check`. The zip has no `.git`, so `commit_source` here is `publish/inventory.json`; that is a self-description carried by the package, not a proof of provenance. The proof is the signature on the inventory, when there is one.

This report is E2 evidence: an automated run by the maintainer, repeatable by anyone. It is not E3 (an outside party repeated it) and not E4 (an outside party reviewed it). The count of outside records on this bench is still 0.
