# The inventory that describes itself, and the three attacks it does not yet stop

Every published manifest has one sentence it cannot write honestly: the sentence about itself. The
file that lists what the repository serves also has to list itself, and the moment it does, the blob
id it would have to name changes. This page records how this repository solves that, and how the
solutions in TUF, in-toto/SLSA and Sigstore compare — including the two attacks they stop and this
one does not.

中文版：[publish-chain.zh-CN.md](publish-chain.zh-CN.md)

## 1. What is checked here

`publish/inventory.json` holds one git blob id per published file, plus the commit those ids were
read from. Three checks stand behind it:

- **`publish_parity.py --check`** — every file in this checkout still hashes to the blob the
  inventory names, so a silent edit is caught before anything is published.
- **`publish/tarball_check.py --check`** — the inventory is compared, file by file, against what
  GitHub itself serves at the frozen commit. This is the one check that does not trust us: the
  tarball endpoint takes no token and knows nothing about this project.
- **`publish/tarball_check.py --check-chain`** — the inventory carries a `version` that steps
  forward by one and a `previous` pointer naming the bytes it replaced. A reader who kept yesterday's
  copy can tell whether the one in front of them is later, and a check refuses a file whose pointer
  does not name the bytes git holds one commit back.

The self-reference is resolved by rule, not by care: the entry for `publish/inventory.json` must be
the blob **the commit serves**, which is the file as it was before this edit, never the file on disk.
`--fill-self` writes that line from the commit so nobody has to copy a hash by hand. Before the rule
existed, a hand-edited `commit` field produced exactly one wrong path, and the check named it.

One more thing had to be learned the hard way, and it is stated here because it cost three red runs.
This repository is published through the REST API, which stamps its own committer and therefore
returns a commit id the local copy never had. A `previous` pointer judged by its commit id is
therefore only checkable on the host that created it. The check now judges the pointer by its **blob**
— a function of the bytes, identical on every host — and prints the differing id as a note:

```
NOTE 1f50604 names commit 01ae3a3 for bytes this copy holds at cf0bfb5; the blob matches, the id is the host's
```

Rollback is still refused, because a version that does not step forward by exactly one, or a pointer
whose blob is not the file one step back, fails. What is no longer claimed is that the host's id is
the project's id.

## 2. What TUF does, and why it is the right comparison

TUF is the system this repository is measured against, because it is the one that treats metadata as
the thing under attack rather than the artefacts alone. Its specification lists the attacks it must
survive, and four of them are about the manifest: rollback, indefinite freeze, mix-and-match, and
fast-forward (TUF spec v1.0.32, "Goals to protect against specific attacks").

It survives them with roles and with numbers. Root names the keys; targets lists files; snapshot
lists the version of every targets file; timestamp names the snapshot with its hash and version, and
is re-signed often. A client rejects a timestamp older than the one it trusts — that is the rollback
rule — and rejects metadata that has expired, which is the freeze rule
([TUF spec v1.0.32](https://theupdateframework.io/specification/v1.0.32/);
[Uptane 1.2.0, §5.4](https://uptane.org/docs/1.2.0/standard/uptane-standard)).

Compared on that axis:

| | TUF | in-toto / SLSA | Sigstore bundles | this repository |
|---|---|---|---|---|
| manifest describes files | yes (targets) | yes (subject digests) | yes | yes (one blob id per path) |
| manifest describes itself | yes (snapshot + timestamp) | no | via log entry, not self | yes, by the served-blob rule |
| rollback refused | yes (version must increase) | no | no | **partly** — version + `previous`, checked by git history |
| pointer judged by content, not by host id | n/a (no host ids) | yes (digest) | yes (digest) | yes — the blob decides, the commit id is a note |
| freeze refused | yes (expiry + fixed start time) | no | no (short log window) | **no** |
| thresholds / key separation | yes (role thresholds) | signatures, thresholds optional | yes (OIDC identity) | **no** — the trust root is git and GitHub |

## 3. What this repository is behind on, in its own words

- **No expiry.** Nothing here says "this inventory is stale". A frozen copy served forever would pass
  every check in this repository, which is exactly TUF's indefinite freeze. The `version` field makes
  staleness *visible* to a reader who kept an old copy; it does not make it *detectable by the tool*.
- **No signatures of our own on the inventory.** Its integrity rests on git blob ids and on GitHub's
  tree and tarball endpoints. That is a real third party, and it is not a key this project holds.
- **No thresholds.** One commit moves the inventory. TUF splits that authority across four roles for
  exactly this reason.

These three are written here rather than left to a reader to notice, because a page that lists only
what a system does is a page that cannot be checked against it.

## 4. Reproducing all of it

```
python3 publish_parity.py --check
python3 publish/tarball_check.py --selftest
python3 publish/tarball_check.py --check --git
python3 publish/tarball_check.py --check-chain
```

`--check-chain` needs history; in a shallow checkout it prints how many numbered versions it could
see and says that a shorter chain is not a pass.
