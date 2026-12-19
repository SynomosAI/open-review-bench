# W3C Agent Identity CG PR #8 — delegation continuity, 34-vector run

Source: https://github.com/w3c-cg/agent-identity/pull/8

- vector branch: `delegation-continuity-folder` at
  `d6faa04dcd826e09de6f000ed3977f5badd58120` (stafordtituss/agent-identity)
- verifier: stafordtituss/amep `main` at
  `3ad0bc890422ff4549dde94d93f3aef183be0924`
- environment: Windows, Python 3.13.15, cryptography 50.0.1, Node 24.22.3

From the AMEP checkout:

```console
$ python verifier/python/amep_verifier.py --check <...>/test-materials/delegation-continuity
python verifier agrees with expected outcomes on 34/34 vectors (from disk)
exit 0

$ node verifier/typescript/amep_verifier.mjs <...>/test-materials/delegation-continuity
node verifier agrees with expected outcomes on 34/34 vectors
exit 0
```

The directory has 8 `positive/`, 24 `must-reject/` and 2 `from-the-model/`
vectors. This is a same-operator run of the two reference verifiers on the
proposed vectors — it shows both agree with the vectors' own expected
outcomes. It is not an independent implementation and not a conformance
claim. The JS verifier was run directly with Node (its source says "no
dependencies"); `npx` was not installed on this machine.

Outputs: `run-python.txt`, `run-node.txt`.
