# The invitation, followed as written

Seen on 2026-12-06. This page records one person following `outreach/review-request.md` from a clean
directory, doing nothing it does not say to do, and writing down where it went wrong. **It is not an
outside run.** The operator maintains this repository, so nothing here may be counted as the failing
receipt R7 needs; it is a same-operator dry run, and it is labelled as one everywhere it is referenced.

## What was followed

The letter as it stood on 2026-12-05: one command, `python linkcheck.py`, on the commit the reader first
sees, with a receipt written into `claims/outside_receipts.jsonl`.

Machine: Windows 10.0.19045, Python 3.13.18, directory under `%TEMP%`, nothing cached beforehand.

## Step 1 — get the repository

```
git clone --depth 1 https://github.com/SynomosAI/open-review-bench.git repo
```

Failed after 22 seconds: `fatal: unable to access ... Recv failure: Connection was reset`.

This is a property of this machine's route to `github.com:443`, not of the repository, and the same
operation succeeded from this machine over SSH minutes earlier when pushing. It is recorded because a
stranger on a filtered network meets the same wall, and the letter does not say what to do about it.

The zip route the letter implicitly allows worked:

```
https://codeload.github.com/SynomosAI/open-review-bench/zip/refs/heads/main
```

3.3 seconds, 959,153 bytes, expanded to a directory tree.

## Step 2 — run the command

```
python linkcheck.py
```

0.2 seconds. Five lines of output (`pages` is the count at the commit this run used; it grows with each page):

```json
{
  "ok": true,
  "broken": 0,
  "pages": 92
}
```

No network call was made. The tool's own docstring says so: "No network. Pure string and filesystem work,
so it can run in CI with no key."

## What the dry run found

**The letter described a different command.** It said the command "reads the outward URL list in the tree,
fetches each URL, and prints a line per URL". It does not fetch anything. Fetching is `outward_probe.py`,
a different file, and the letter never names it. A stranger following the letter would run a command that
printed a summary they were not told to expect, on a machine where the thing they were told to expect never
happens. Two ways to read that: careless writing, or a claim made without running the command. Either way
it was fixed rather than explained.

**The requirement said something the deliverable cannot do.** R7 read "every link on a public page answers
with a reachable status" — that is a statement about the network, and `linkcheck.py` opens no socket. The
requirement now says what the file does: every relative link in the tree resolves to a file that exists.
Network reachability stays where it is actually measured, in `outward_probe.py`, whose receipt lists 83
URLs.

**The ask is easier than the letter claimed, and that was never said.** Not needing the network is the
single best property this invitation has: it cannot fail because a host is blocked, a certificate expired
or a timeout fired. The old paragraph turned that advantage into a liability by promising network work.

## What changed because of it

- `outreach/review-request.md` and its Chinese page now describe the actual output, the actual time, and
  the fact that no socket is opened; both name this page and name what the earlier paragraph said.
- R7's requirement text and `review_scope` were rewritten and re-signed (`27a567189b09`), with the reason
  recorded in `requirements/requirements.json`. The deliverable did not change; the sentence about it did.
- The GitHub issue that carries the invitation was edited to match, so the copy a stranger reads is the
  corrected one.

## What this page does not establish

It does not make R7 `VERIFIED`. A verdict needs a person who does not maintain this repository, and one
operator running their own letter twice is one operator. What it establishes is narrower: the invitation as
published cannot be followed any more cheaply, the command it names runs offline in a fifth of a second on
a 959 KB download, and the two places where the letter and the code disagreed are now the same place.

Reproduce, in an empty directory:

```
curl -L -o orb.zip https://codeload.github.com/SynomosAI/open-review-bench/zip/refs/heads/main
unzip orb.zip && cd open-review-bench-main
python linkcheck.py
```