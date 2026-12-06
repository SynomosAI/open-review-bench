# What this bench runs on

A repository is a claim plus a supply chain. The stations check the claim. Until this round, nothing
checked the chain: `requirements.txt` said `cryptography>=42.0`, which is any future version installed
without a digest; one workflow said `actions/checkout@v4`, which is a tag its owner can move; one
installed a package straight off a git branch. Each of those is fine until the ref moves — and then
every green run is green about bytes nobody here chose.

## Three rules, and what each one catches

`supply/dependencies.json` names every outside thing this repository runs on, one row each: what it
is, the exact ref, why it is there, which workflow step uses it. `supply/supply.py --check` refuses:

1. **A ref that is not a 40-hex commit** for an action or a `git+https://` install. A tag is a
   pointer in someone else's repository; `v4` means whatever its owner says today.
2. **A Python requirement that is not `name==version`.** A floor is a range. `>=42.0` installs 42.9
   or 51.0 or whatever ships next Tuesday, and the run that passed yesterday describes a program
   that no longer exists.
3. **An artifact whose digest is recorded but not verified where it is downloaded**, or one that is
   neither pinned nor named as known-unpinned with a reason and a closing condition.

It also refuses the reverse direction: a dependency a workflow uses with no row, and a row no
workflow uses. A ledger that only grows is a ledger of intentions.

Seven self-checks prove each refusal on a mutated copy in memory; acceptance station 44 adds the one
probe a self-test cannot make — a copy **on disk** whose action ref is set back to `v4` must be
refused by the real `--check` — and scans `requirements.txt` for any line without `==`.

## What actually moved, in this round

| before | after |
|---|---|
| `cryptography>=42.0` | `cryptography==51.0.1` |
| `actions/checkout@v4` | `actions/checkout@11d5960a326750d5838078e36cf38b85af677262` (v4.4.0) |
| `pip install git+https://github.com/AITB-Bench/aitb-bench` | the same, pinned to commit `5802703` |

None of the three was a live compromise. All three were a place where a compromise would have been
invisible: the run would have gone green, and the report would have named a commit that never
contained the code that produced it.

## Three things that stay unpinned, and why

- **The uibc conformance zip** is downloaded by filename version and not checked against a digest.
  The file name says `0.5.8`; nothing stops the same path from serving a different file. It closes
  when the digest is recorded and `sha256sum` runs before `unzip`.
- **Three shallow clones** in the integrated run follow `main` on purpose — the run is meant to
  describe the repository as it stands today. Only the silent-failure catalog is verified
  afterwards, by its own manifest.
- **The repository's own clone** in that run, for the same reason, with the commit printed before
  any layer reports anything.

Each of these carries a `closes_when` in the inventory. A limitation with a condition is different
from a limitation with an apology.

## What the outside does

**SLSA v1.0** asks for provenance: a statement, signed by the build platform, saying which source
and which builder produced an artifact. This repository has no builder of its own — GitHub's runner
is the builder, and its provenance is not something this tree can sign. `uc30/tools/packet_provenance.py`
already emits an in-toto statement in SLSA field names and says in its own docstring that the
statement is unsigned, so it certifies nothing on its own. That is the honest state: a shape, not a
guarantee.

**OpenSSF Scorecard** has a *Pinned-Dependencies* check that asks the same question this round asks,
across a much wider surface: Docker base images, pip installs, npm, GitHub Actions. It scores; this
refuses. A score of 8/10 on pinned dependencies is compatible with one unpinned download that runs;
an exit code is not.

**xz-utils (CVE-2024-3094)** is the case that shows what pinning does not buy. Jia Tan spent two
years becoming a maintainer, then shipped a backdoor inside a release tarball. No ref-pinning rule
catches that: the code was pinned, signed, and reviewed by the people who had been made to trust it.
What pinning buys is narrower and still worth having — it fixes *which bytes* you agreed to run, so
that the argument afterwards is about a specific artifact rather than about a moving target.

**tj-actions/changed-files (CVE-2025-30066)** is the case for rule 1. An action referenced by a tag
was retagged to a commit that dumped CI secrets into logs, across thousands of repositories that had
done nothing wrong except write `@v45` instead of a sha.

## What this does not do

- **No digest on the Python pin** (`LIM-12`). pip's hash mode requires every wheel for every
  platform to be listed; this machine can verify the two platforms it runs on and cannot vouch for
  the rest. A version pin narrows the window; it does not close it.
- **No build provenance that a third party can verify.** The statement is a shape; the signature is
  the maintainer's key, and there is one signer.
- **No coverage of transitive dependencies.** `cryptography`'s own dependencies are not in this
  inventory. Naming them without pinning them would be a longer list that answers the same question
  worse.
- **No protection against a maintainer who is the attacker.** Rules 1–3 assume the people behind the
  refs are honest and the refs are what moves. xz is the counter-example, and no file in this
  repository fixes it.