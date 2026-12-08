# A stranger's run

This repository makes claims about itself. The claims that matter are the ones a person who did
not write the code can recompute. This folder is the whole of that, and it is short on purpose.

## What you need

- `git`
- python 3.9 or newer, nothing else (no pip install)

## What to do

```
git clone -c core.autocrlf=false https://github.com/SynomosAI/open-review-bench.git orb
cd orb
python3 kit/stranger_check.py --repo . \
    --who "Your Name" --where "Your organisation, city" --out receipt.json
```

`core.autocrlf=false` is not optional on Windows. The repository's fingerprints are taken over the
bytes git stores, not over the bytes a Windows checkout rewrites; with the default setting a good
tree looks like fourteen changed files, and that is a line ending, not a lie. If you cloned before
reading this, run `git config core.autocrlf false` inside the clone before the check.

It takes under a minute, and it makes one network call you did not ask for: if your clone is one
commit deep and the commit the inventory names is the one before it, it asks `origin` for two more
commits, because otherwise the tree check would fail for a reason that is about your clone and not
about the repository. It prints that it did so. After that it writes one file: `receipt.json`.

## What it checks

It recomputes, from bytes, the four things the repository says about itself:

1. `publish/inventory.json` names a commit, a version and a file count.
2. That commit's tree is in your clone, and **each** inventory entry equals that tree's blob id for
   that path — file by file, not by counting files.
3. `publish/ledger.jsonl`'s last row names these inventory bytes (sha256), this version, this
   commit and this file count. This is the row that keeps the version number from being decoration.
4. Every `.py` file in that commit parses.

Then it runs four of the repository's own checks in your clone and prints each exit code:
`publish_parity.py --check`, `publish/manifest.py --check`, `claims/claims.py --check`,
`stations/ledger.py --check`.

## What it does not do

- It does not decide whether the claims are *right*. It decides whether the tree agrees with
  itself. That is the part a script can do; the reading is yours.
- It does not trust any summary a document gives about itself. Every number it prints is recomputed.
- It changes nothing in the clone and sends nothing anywhere.

## Why this is not a script agreeing with itself

It could be, if it compared the inventory with the inventory. It does not: every entry is compared
with `git ls-tree <commit>`, and a commit id is a hash over its tree. A list that lied about a file
would have to name a different commit, and that different commit is not the one you checked out —
`git cat-file` would say so, and the check would be red. The two `.py` named files it skips are not
skipped silently: their names are printed, and each is listed with a one-line reason in
`publish_parity.py` in the clone you are holding.

## What to send back

`receipt.json`, unchanged. It carries `who`, `where`, `when`, `artefact`, `sha256` and the id
`R-<first 12 of the sha>`; that is exactly what `claims/outside_receipts.jsonl` asks for, so it can
be filed without editing what you signed.

If something is red, that is a finding about this repository, not a failure of yours. Send it as
you saw it, with the failing line, and the maintainers will fix it and ask again.
