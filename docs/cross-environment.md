# A result that holds on one machine is one observation

The plan's fourth book starts with the sentence that is hardest to fake: ORB's results must not hold only
in the official environment. Every repository can claim that. This one now has two run files and a checker
that will not publish a comparison they disagree about without a reason.

## What is on file

| run | machine | interpreter | commit | stations | result |
|---|---|---|---|---|
| `envmatrix/runs/windows-3.13.json` | Windows 11, AMD64 | CPython 3.13.18 | `5e0fc90` | 36 | 34 passed, 2 skipped, 0 failed |
| `envmatrix/runs/linux-3.12.json` | Ubuntu 22.04, x86_64 | CPython 3.12.11 | pending | -- | not recorded yet against this commit |

Different operating system, different Python minor version, same code. The Linux run is not on file yet: the
first attempt was made against a tree that predated the new requirement rows, and it produced one failing
station that would have been published as an environment difference. It was discarded. The comparison in
`envmatrix/cross_environment_matrix.json` is therefore **not published**, and the acceptance station that
reads it reports SKIP rather than a pass on a sample of one.

The skipped station is the same on both: `pinned theory texts` needs `_remote/`, which neither checkout has.
A station two machines both could not reach is not agreement about the system, and the matrix says so by
recording it as a SKIP on both sides rather than dropping it.

## Three verdicts, and what each forces

- **AGREE** -- both machines decided, the same way. Nothing to explain.
- **MODE** -- one machine decided, the other skipped or never reached it. Allowed, but it must carry an
  entry in `envmatrix/attribution.json` naming `environment` or `rule` plus at least eight words of reason.
- **DIFFER** -- PASS on one, FAIL on the other. Same requirement: somebody says which of the two it is.

That file is not decoration. `--check` recomputes the matrix from the run files, compares it to the
published copy, and fails on any MODE or DIFFER without an attribution. The distinction the plan asks for --
environment problem versus rule problem -- is therefore a field somebody had to fill in, not a paragraph
somebody had to write.

## No run is authoritative

`envmatrix/matrix.py` forbids the words `canonical`, `reference` and `authoritative` anywhere inside a run
file and fails if it finds them. That is not style policing. The moment one environment is the right answer,
the other environments stop being evidence and become deviations, and the matrix turns into a press release
with a table in it.

`--check` also refuses two runs that share one fingerprint: repeating the same interpreter on the same
machine is a repeat, not a cross-environment comparison, and calling it one would be the cheapest possible
way to pass this check.

## The mistake this section exists to prevent

The first Linux run was recorded against a tree that did not have the new requirement rows yet. It came back
with one station failing and would have been published as an environment difference. The honest reading was
worse and simpler: two different trees were being compared. The run was discarded and repeated against the
same commit.

That is the failure mode of every cross-environment matrix ever built: comparing machines when the difference
was in the code. The run file carries the commit for exactly this reason, and a comparison between two
commits is not a comparison of environments.

## The independent executor

`envmatrix/stations.json` declares five stations as a command and an exit code, each naming the acceptance
station it stands for. `envmatrix/runner_min.py` reads that file, runs the commands and prints one verdict
per station. It imports nothing from this repository -- no fixtures, no helpers, no parsing of another
program's prose. On both machines it reports 5 of 5.

That is a narrow claim and it is stated narrowly. Five of thirty-six stations fit this shape; the rest build
fixtures in a temporary directory or read artefacts another station wrote, and the file says so instead of
approximating them. What it does establish is that "run our tests" no longer means "run our program".

## What this does not prove

- Two environments are two environments, not a matrix. Nothing here covers macOS, ARM, Python 3.10, or a
  machine without network.
- Both runs were executed by the same person, on machines that person controls. This is one operator
  repeating himself on purpose -- not an outside reproduction, which is still zero.
- Zero differences is a good result and a weak sample. It says these thirty-five stations do not depend on
  the two things that differed; it says nothing about the ones that were skipped.
- The attribution path has not fired on real data yet. Its self-test fabricates a difference and requires
  the refusal, which is the same standard the rest of this repository is held to, and no better than that.