# Security findings

What a read-only pass over this tree can and cannot check. Each row is a check that runs; a clean row means the check ran and found nothing, not that the area was reviewed.

| check | result | why it matters |
|---|---|---|
| the judge imports no network module | clean | a verdict must be a function of the record, not of what a server said that day |
| malformed records are refused, not crashed on | 0 expected CRASH rows, 0 of them present | every case in EXPECTED.json that predicts a crash also runs; metamorphic.py reports violations |
| undecidable inputs produce NOT EVALUABLE | 20 of 82 fixtures | the bench distinguishes "did not hold" from "could not be judged" |
| no station is green without a detail | pinned by --check below | a passing line with an empty detail is what "always passes" looks like from outside |
| the tree is read-only during a check | acceptance --ci ends with git status --porcelain; CI fails if it is non-empty | a check that rewrites what it checks cannot be trusted to report on it |

Not examined here: the cryptography library itself, the GitHub workflow beyond its commands, and any behaviour that only appears under load. Those are open, and the plan says to say so rather than to leave the section empty.
