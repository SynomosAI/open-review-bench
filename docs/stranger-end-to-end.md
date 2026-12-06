# A stranger's path, followed to the end

The dry run in [stranger-dry-run](stranger-dry-run.md) stopped at the first command: the tree could be
fetched and `linkcheck.py` answered. That is the whole of what the letter asks, so stopping there was
faithful to the letter. It was not faithful to the question behind it — *can someone who is not us get this
whole bench to run?*

On 2026-12-06 I followed the path further, in a directory with nothing in it, on a machine that had never
held this repository. **This is still not an outside run**: the operator maintains the repository, so
nothing here counts toward R7 or any other row. It is a same-operator walk of the path an outsider would
take, and the thing it produced is a defect that path had been hiding.

## The steps, with what they cost

Machine: Windows 10.0.19045, Python 3.13.18, empty `%TEMP%` directory.

| Step | Command | Took | Result |
| --- | --- | --- | --- |
| fetch | `codeload.github.com/SynomosAI/open-review-bench/zip/refs/heads/main` | 3.8 s | 997,963 bytes, sha256 `bdc7c61298c1e5bd…`, 351 files |
| unpack | `Expand-Archive` | 3.6 s | one directory, no `.git` |
| isolate | `python -m venv .venv` | 6.2 s | Python 3.13.18 |
| install | `.venv\Scripts\python -m pip install -r requirements.txt` | 5.0 s | `cryptography` 51.0.1 |
| run | `.venv\Scripts\python acceptance.py --ci --out-dir ..\acc` | 41.5 s | **24 of 25 stations passed** |

Twenty-four out of twenty-five is the interesting number. The letter says the zip route is fine; a reader
who took it would have hit a red station on the first full run and would have had no way to tell whether the
bench or their copy was at fault.

## The station that failed, and why

`packet provenance` — `a_fresh_statement_for_a_file_passes` came back false. The tool builds an in-toto
statement about a packet; the statement records the commit it was built from via `git rev-parse HEAD`.
A codeload zip has no `.git`, so that command prints nothing, the statement carries an empty commit, and the
tool's own validator refuses it: *"no commit is recorded"*.

The tool was right to refuse. The statement was wrong to be unbuildable. Nothing in that check was about
correctness of the bench — the bench was fine — and everything about the assumption that a copy of this
repository is a git checkout.

## The fix, and what it costs in honesty

`commit_id()` now returns a pair: the commit, and where it came from. If the checkout has git, the answer is
`git`, as before. If it does not, the commit is read from `publish/inventory.json` — a file that ships inside
the tree, frozen at publish time — and the statement says `commit_source: "publish/inventory.json"`.

That second source is a self-description carried by the copy, not a fact read out of the copy's own history.
The two are not equal, which is why the field exists rather than being quietly filled in: a reader can see
which one they are looking at. The validator refuses any `commit_source` it does not know by name, so the
distinction cannot be dropped by a later edit.

Two selftest cases were added: a statement whose commit came from the shipped file passes, and a statement
that names some other source is refused. The acceptance station's expected count went from 6 to 8.

## Re-run

Same directory, two files replaced, nothing else touched:

```
25 of 25 stations passed -> ...\acc2\acceptance_report.md
```

So the path holds end to end: a 998 KB zip, five seconds of installing, forty-one seconds of computing, no
network during the run, no git anywhere. That is now what the letter's optional second ask can be.

## And then from the published copy

The run above used two files I had edited by hand in an unpacked copy, which proves the fix but not the
published tree. So after pushing, I downloaded the zip again and did the same five steps from nothing:

| | |
| --- | --- |
| zip | 1,003,931 bytes, sha256 `6cf31423ce2a495d…`, 353 files |
| download and unpack | 11.5 s and 2.7 s |
| `pip install -r requirements.txt` | quiet, no output |
| `acceptance.py --ci --out-dir …` | 45.1 s |
| result | **25 of 25 stations passed** |
| `.git` present | no |

This is the version of the claim that matters: what a reader downloads today, unpacked, runs to green
without a git checkout. Nothing in that directory came from this machine's working tree.

## What this still is not

It is not evidence that someone else can run this. It is evidence that a copy without a git checkout is not
a second-class copy, which was false an hour ago and is true now. The failing receipt the letter asks for is
still the one nobody has sent: **outside records on this bench remain 0.**

One reader running the same five steps on a machine we have never seen would turn this page from a
description into a check. That reader is what `outreach/review-request.md` is for.

## After this page was written: a twenty-sixth station

The counts above are what the battery said on the day, 25 stations, and they are left as they were. A
later round added one station — "expectation basis", which ties each fixture row to the line of the
checker it is an expectation about (`docs/expect-basis.md`). The battery therefore reports **26**. The
zip route was walked again the same way to keep this page true: same clean directory, same five steps,
26 of 26. A round later one more station was added ("reason reach", docs/reason-coverage.md), so a
current zip reports 27; this page keeps 26 in the paragraph above and says here that it moved.

That the number is written down twice, and the older number kept, is deliberate. A page that silently
updates its own history is the defect this bench exists to find.