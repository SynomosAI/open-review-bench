# Reproducibility

Commit `32b40f4a81d4b9162c2d1c870d857306978b3e01`, taken from `publish/inventory.json` rather than from `git rev-parse`, because a download of the tree carries no history and a report has to survive that.

| what | value |
|---|---|
| published files in the inventory | 846 |
| fixtures in EXPECTED.json | 82 |
| reason codes defined | 37 |
| stations | 73 |

To repeat: download the commit as a zip, `python -m venv .venv`, install `requirements.txt`, run `python acceptance.py --ci --out-dir <dir>`, then `python audit.py --check`. The zip has no `.git`, so `commit_source` here is `publish/inventory.json`; that is a self-description carried by the package, not a proof of provenance. The proof is the signature on the inventory, when there is one.

This report is E2 evidence: an automated run by the maintainer, repeatable by anyone. It is not E3 (an outside party repeated it) and not E4 (an outside party reviewed it). The count of outside records on this bench is still 0.
