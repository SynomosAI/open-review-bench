# A result that holds on one machine is one observation

The plan's fourth book starts with the sentence that is hardest to fake: ORB's results must not hold only
in the official environment. Every repository can claim that. This one now has two run files and a checker
that will not publish a comparison they disagree about without a reason.

## What is on file

| run | machine | interpreter | commit | stations | result |
|---|---|---|---|---|
| `envmatrix/runs/windows-3.13.json` | Windows 11, AMD64 | CPython 3.13.18 | `258bef3` | 36 | 34 passed, 2 skipped, 0 failed |
| `envmatrix/runs/linux-3.12.json` | Ubuntu 22.04.5, x86_64 | CPython 3.12.11 | `4cf6d65` | 36 | 34 passed, 2 skipped, 0 failed |

**36 of 36 stations came out the same on both machines.** Not one station is DIFFER, and not one is MODE,
so there is nothing for an attribution file to explain: every station either passed on both machines or was
skipped on both for the same reason.

Different operating system, different Python minor version, same code, same result. The Linux run was
made from a clean zip of the branch, unpacked with no git history, so the run file names the commit from
`publish/inventory.json` rather than from `git rev-parse`: the tree is the published tree, and the record
says which published tree that is.

Both files were produced by `envmatrix/matrix.py --record` on the machine they describe, then compared by
`--compare`, and the comparison was recomputed again on the other machine: the summary is 36 stations, 36
agree, 0 mode, 0 differ, 0 with one run, and `--check` reports 0 problems on both sides. Agreement that
survives being recomputed somewhere else is worth more than agreement printed once.

**The order matters, and it is written down because it cost an afternoon.** A new run changes one line in
the report; the report changing makes the lifecycle ledger call it an unrecorded edit; the ledger failing makes
the independent runner fail one station; that failure moves the cross-environment station back to FAIL; and the
report is now different again. Five files each correctly refusing to trust the other four. The way out is a
fixed order -- record, compare, rewrite the report, republish with a reason, rewrite the audit, rewrite the
diagnosis, then run acceptance twice and require the same answer both times. A file that is satisfied only when
it is the last one written is not evidence; the second run is what makes it one.

**What this does not show.** Both runs were made by the same operator, on machines he controls, within the
same hour. That is a cross-environment record, not a third-party reproduction: the outside count is still
zero, and `envmatrix/attribution.json` does not exist because there is nothing to attribute. A second run
by someone else, on a machine neither of us provisioned, is the only thing that moves that number.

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