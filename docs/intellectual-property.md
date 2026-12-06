# Assets: who owns each file, and what may not move quietly

An institution will not deploy a bench whose ownership it has to establish by email. That
is the whole reason `ip/` exists: not to create rights, which belong to whoever wrote the
files, but to make the answer to three questions exist in a file — what class is this, what
licence does it carry, who first committed it.

`python ip/ip.py --check` reads git history and `ip/classify.json` and refuses:

- a tracked file that matches no rule. There is no default class, because a default is how
  somebody else's code enters a repository without anyone noticing;
- a matrix on disk that no longer equals the matrix recomputed now, so a stale copy fails
  instead of describing last week;
- a class without a licence, and a third-party class without a source;
- an author in the matrix who has no contributor record with terms;
- a dependency that `requirements.txt` asks for and no record names, or a record with no
  licence, no user and no exit;
- a core asset whose sha256 no longer matches `ip/core_assets.json` — the licence, the
  acceptance run, the requirement file, the capability registry, the state machine, the
  classification rules, the trademark page. Moving one is a signed decision, not an edit;
- a trademark page that no longer forbids the words the capability registry forbids.

## The same words in both places

The trademark page and the capability registry both forbid *certified*, *accredited* and
similar. That is not a coincidence to be maintained by hand: the check fails if the two
lists stop sharing their wording, because two lists of forbidden claims drift into one list
and one decoration.

## What the numbers say

Every tracked file, four classes: original, generated, licence,
manifest. No third-party file today — and the class exists so the first one cannot arrive
without a source and a licence. One external dependency (`cryptography`, Apache-2.0 or
BSD-3-Clause) plus one optional one, each with a stated exit. Two contributor identities
for one person, said plainly rather than counted as a team.

## What this does not do

It does not establish copyright, review licence compatibility beyond naming it, or detect a
copy of this work elsewhere. A register that claimed any of those would be claiming more
than a file can hold. It records, per file, what a reader would otherwise have to guess — and
it fails when a file moves that the project's identity rests on.
## Why writing is a separate decision

`--render` is the only path that writes the matrix; `--check` and `--selftest` render into
memory and stop there. This was not always so, and the earlier shape cost a red build: the
self-test rendered twice to compare the bytes, and because rendering wrote the file, the
self-test silently rewrote the matrix it was checking. On CI the clone is shallow, so the
authorship column came out as "uncommitted" and the workflow's dirty-tree check fired.

The lesson generalises past this file: a test that shares an output path with the thing it
tests can pass by repairing its own input. The self-test now asserts that rendering leaves
the file's modification time untouched, so the property is checked rather than hoped for.

## When there is no history to ask

A downloaded archive has no `.git`. `git ls-files` returns nothing there, and an earlier version
of this register therefore reported that all 460 files had "gone" -- a failure in the one situation
that matters most, a third party running the battery on the archive they were given. The mirror of
this station failed there too, which is how it was found.

The walk now falls back to the filesystem, skipping `.git`, the build output, caches and the
scratch directories the acceptance run creates. Authorship cannot be recovered without history, so
the authorship check is applied only where the question can be answered, and this page says which
column is empty and why. A register that failed every file of a correct tree would be teaching
readers to ignore it.
