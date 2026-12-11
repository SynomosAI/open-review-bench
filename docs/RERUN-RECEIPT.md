# Rerun receipt — what a stranger sends back after running this bench

The bench's value is a number a stranger can reproduce. That only works if the receipt carries the
environment with it: the same commands on two machines give three different acceptance numbers
(65/71 Linux+clone, 61/71 Windows with the round applied, 60/71 Windows from a tarball), and a bare
number is a claim about one machine, not about the project.

Send one of these after a run. The issue form `rerun-receipt.yml` asks for the same fields.

## Fill these

| Field | Example | Why |
|---|---|---|
| repository + **pin** | `SynomosAI/open-review-bench @ aebad37b` | a branch name is not a version |
| command | `python converge.py --run` | so it can be rerun, not just believed |
| environment | `Windows 11, Python 3.13, git 2.56, node 24` | the number is conditional on it |
| `.git` present? | `yes (full clone)` / `no (tarball)` | `publish/freeze.py` needs history |
| result | `19 steps, 16 with a writer` / `acceptance 61/71` | both the step count and the station count |
| failures, by name | `order-of-render: AttributeError 'NoneType'.splitlines` | a count hides which one |
| **NOT EVALUABLE** | `e.g. signing steps, no cryptography installed` | an honest gap is worth more than a pass |
| output hash | `sha256:…` of the run report | lets someone diff two runs |

## Before you run

```
python tools/preflight_outsider.py --repo <clone>
```

Five checks: python >= 3.10, `git` actually executable (a `.CMD` shim is not), `node` on PATH, a `.git`
present, and console encoding. Each failure prints the fix. If it says "all checks passed", the round can
run on that machine.

## What the maintainers do with it

- a receipt from an outside login is filed as outside evidence; a maintainer's is filed as our own dry run;
- the environment goes **next to the number**, not in a footnote;
- a failed run is a finding, not a favour: it is recorded with the station name, and it does not become
  "not reproduced" by being summarised away.

## A round is two passes, not one

`audit.py --write` records the commit that `publish/inventory.json` names, and the inventory is written
while the tree is still uncommitted. Render before committing and the audit names the *previous* commit;
the station comparison then reports `0/70 stations agree` even though nothing is wrong with the data.

```
converge.py --run                       # render
git add -A && git commit               # first commit
python tools/round_after_commit.py      # re-record manifest + audit at the new HEAD
git add -A && git commit               # second commit
python publish/freeze.py --freeze --note "..."
```

`round_after_commit.py` does three things and prints each: `publish/manifest.py`, `audit.py --write`,
`audit.py --check`. It exits non-zero if the audit still disagrees, and it lists the files the second
commit should contain.

Measured on 2026-12-11 (Windows, Python 3.13): after the first pass the audit reported
`0/70 stations agree`; after the second pass, `6 audit files, 71 stations; 0 problems`, `audit --check
exit 0`. That is the whole difference between the two runs.

Why not fold it into `converge.py`: the second pass only makes sense *after* a commit, and `converge.py`
deliberately renders an uncommitted tree. A separate command keeps that ordering visible instead of
hiding it behind a flag.
