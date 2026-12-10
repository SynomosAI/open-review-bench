# Reproducibility

Commit `7863c1f0d4eedc394544730ab751f25eb95b5729`, taken from `publish/inventory.json` rather than from `git rev-parse`, because a download of the tree carries no history and a report has to survive that.

| what | value |
|---|---|
| published files in the inventory | 740 |
| fixtures in EXPECTED.json | 82 |
| reason codes defined | 37 |
| stations | 71 |

To repeat: download the commit as a zip, `python -m venv .venv`, install `requirements.txt`, run `python acceptance.py --ci --out-dir <dir>`, then `python audit.py --check`. The zip has no `.git`, so `commit_source` here is `publish/inventory.json`; that is a self-description carried by the package, not a proof of provenance. The proof is the signature on the inventory, when there is one.

This report is E2 evidence: an automated run by the maintainer, repeatable by anyone. It is not E3 (an outside party repeated it) and not E4 (an outside party reviewed it). The count of outside records on this bench is still 0.
