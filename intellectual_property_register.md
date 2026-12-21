# Intellectual property register

Rendered by `python ip/ip.py --render` from git history, `ip/classify.json` and `ip/dependencies.json`. The machine-readable form is `asset_ownership_matrix.json`; this page is the same facts for a reader.

| | |
|---|---|
| tracked files | 857 |
| class: generated | 44 |
| class: licence | 1 |
| class: manifest | 1 |
| class: original | 811 |
| licence | MIT, one licence for the whole tree |
| copyright holder | Steven Zhao |

## What is original, what is generated, what is someone else's

Every file is in one class, and the class decides what a reader may assume:

- **original** -- written for this repository, MIT, no third-party claim on it;
- **generated** -- written by a command in this repository; the matrix names the command, so a reader can regenerate rather than trust the copy;
- **licence** and **manifest** -- the licence text and the dependency manifest;
- **third_party** -- none today. The class exists so that the first one cannot arrive without a source and a licence recorded.

## Contributors

| name | role | terms |
|---|---|---|
| Steven Zhao | author and maintainer | DCO 1.1 style sign-off |
| zhaoxinghua09-cell | GitHub account of the same author and maintainer (not a separate contributor) | same holder as Steven Zhao; no separate copyright claim |
| SynomosAI | commit identity used by automation under the same holder | same holder as Steven Zhao |
| bench-record | commit identity used for records written by the bench itself | same holder as Steven Zhao |

Two of the three git identities on this repository belong to one person; the register says so rather than implying a team.

## External dependencies

| package | constraint | licence | used by | exit |
|---|---|---|---|---|
| cryptography | >=42.0 | Apache-2.0 OR BSD-3-Clause | human_sign.py (Ed25519 signing) | sign with a stdlib-only scheme, or accept unsigned records and say so on the report |
| opentimestamps-client | optional, binary `ots` | LGPL-3.0 | the external time anchor (optional) | a stamp that cannot be verified offline is dropped from the claim, not silently kept |
| asn1crypto | ==1.5.1 | MIT | release/stamp.py and offline_verifier/verify.py, to parse an RFC 3161 timestamp token and read the CMS signed attributes out of it | without it the offline verifier refuses to call the timestamp checked and says so in words, rather than passing a token it cannot read |
| attenu-guard | ==0.23.0 | Apache-2.0 | interop/wimse_upstream_check.py (WIMSE draft -02 upstream vectors plus the reference verifier); zero runtime dependencies | skip the upstream vector family only; ORB's own seven chains are unaffected and stay ABSENT |

## Core assets, frozen

These are the files whose change is a decision rather than an edit. Each carries a sha256 in `ip/core_assets.json`; `--check` fails when one moves.

One of them is hashed over what it claims rather than over its bytes: `requirements/requirements.json`. Re-signing a verdict rewrites that file's `sha256`, its dates and its history, and those are a second act on the file, not a change to the promises it records. Hashing the bytes made every re-sign move a core asset, which made this matrix stale, which cost a render — a whole extra pass every round for a signature.

| asset | sha256 | hashed by |
|---|---|---|
| LICENSE | `f8d6b50453ec0cf5` | bytes |
| acceptance.py | `dabd55eb8b90457f` | bytes |
| requirements/requirements.json | `c96caf2428bf1e4e` | claims |
| trust/registry.json | `d0c6ddad0ca6e958` | bytes |
| trust/keys/report-signing-2026.pub.pem | `b24e8cce3cf4923a` | bytes |
| uncertainty/state_machine.json | `de789a7ec4bcbb26` | bytes |
| ip/classify.json | `87bc4cd050beb6af` | bytes |
| trademark_usage_policy.md | `a461d2be7e5dad20` | bytes |

## What this register does not do

The matrix is computed from `git ls-files`, so it describes the published tree. Render it after the files are added and before the commit that publishes them; a matrix rendered on an unadded tree passes locally and fails in CI, which is how this page learned to say it.

It does not establish copyright; copyright exists because someone wrote the files, and a register that claimed to create it would be lying. It does not review whether a dependency's licence is compatible with MIT beyond naming it. It does not detect a copy of this work elsewhere. It records, per file, what a reader would otherwise have to guess.
