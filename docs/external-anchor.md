# External anchors: what is stamped, and what is still pending

A hash chain inside one repository proves order. It does not prove the repository existed before a certain date. An external stamp is the cheapest way to fix that — and until it confirms, we say so.

## Four stamped objects

| Object | sha256 | Stamp state |
|---|---|---|
| `dossier/out/core/dossier.json` | `73027c3d…19c8e3` | **pending** |
| `dossier/out/ops/dossier.json` | `7301b86f…5d98bb` | **pending** |
| `records/all.jsonl` | `78b86198…d11a5d` | **pending** |
| `uc30/uc30_anchor_20261203.txt` | `3108caf3…e20d` | **pending** (submitted 2026-12-03) |

Submissions were sent to the `eternitywall` and `catallaxy` calendars with the OpenTimestamps client. Nothing has confirmed yet.

The fourth file states what is being stamped rather than leaving it to a filename: checker `1.1.0`, semantics `uc30-record/1.1`, 66 × 20 slots, `32 / 22 / 12`, `digest_stable c86a3385…`, mutation 92.6 %, and the sentence that an anchor proves existence, not correctness. Its proof sits beside it as `uc30/uc30_anchor_20261203.txt.ots`; `ots verify` reads it, and today it answers *pending*.

A stamp covers bytes, so a checkout that rewrites line endings quietly invalidates it — the same failure class as the PDF. The first clone of this proof did exactly that: 894 bytes instead of the stamped 877, and `ots verify` said *File does not match original*. `.gitattributes` now pins the stamped file with `-text` as well as `*.ots`, and a fresh Windows clone reproduces sha256 `3108caf3…e20d` byte for byte. If you ever rewrite this pair, re-stamp rather than "fix" the file.

## Three sentences we are not allowed to write right now

1. "This existed before <date>." — pending is not confirmed.
2. "Independently timestamped." — an unconfirmed stamp is not a timestamp.
3. "Anchored to Bitcoin." — a calendar submission is not a block.

## What we can say

- The digests above are reproducible from the repository at any time, by anyone, with one command.
- If a later stamp confirms, the confirmation will be printed with its block height, and only then will the wording change.

## When the wording changes

| State | Permitted wording |
|---|---|
| pending | "submitted to a public calendar" |
| confirmed | "confirmed in block <height>, <date>" |
| failed / dropped | "the submission did not confirm; the digest itself is unchanged" |

The distinction is the whole point: a chain of hashes is a claim about order, and it stops being interesting once someone can rewrite history undetected.
