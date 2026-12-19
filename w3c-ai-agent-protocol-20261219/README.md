# W3C AI Agent Protocol CG PR #54 — auditability / settlement test run

PR: https://github.com/w3c-cg/ai-agent-protocol/pull/54

- head: `8427202d2836c19dd557c64ecaf24e768141a408`
  (`DingNova/ai-agent-protocol`, branch `tests-auditability-conformance-vectors`)
- ran: the PR's three test files (`tests/test_auditability_examples.py`,
  `tests/test_authorization_document.py`, `tests/test_identity_documents.py`)
  with the HTML documents and CONTRIBUTING.md / LICENSE.md they read, on
  Windows / Python 3.13.15.
- command (from the directory holding `tests/`):

```console
$ python -m unittest discover -s tests
...........................................................................................
Ran 27 tests in 0.026s
OK
```

The first run over an incomplete file set failed 2 checks because
CONTRIBUTING.md and LICENSE.md were absent; adding those two files from the
repository made all 27 pass. The run is a same-operator execution of the
proposed tests, not an independent implementation and not a conformance
claim. Output: `run.txt`.
