# External anchors: what is stamped, and what is still pending

A hash chain inside one repository proves order. It does not prove the repository existed before a certain date. An external stamp is the cheapest way to fix that — and until it confirms, we say so.

## Four stamped objects

| Object | sha256 | Stamp state |
|---|---|---|
| `dossier/out/core/dossier.json` | `73027c3d…19c8e3` | **pending** |
| `dossier/out/ops/dossier.json` | `7301b86f…5d98bb` | **pending** |
| `records/all.jsonl` | `78b86198…d11a5d` | **pending** |
| `uc30/uc30_anchor_20261203.txt` | `3108caf3…e20d` | **confirmed** — block 978575, 2026-12-03 04:42 UTC (a second calendar committed it in 978577) |

Submissions for the first three were sent to the `eternitywall` and `catallaxy` calendars with the OpenTimestamps client; they have not confirmed. The fourth went to four calendars on 2026-12-03 and confirmed the same day.

The fourth file states what is being stamped rather than leaving it to a filename: checker `1.1.0`, semantics `uc30-record/1.1`, 66 × 20 slots, `32 / 22 / 12`, `digest_stable c86a3385…`, mutation 92.6 %, and the sentence that an anchor proves existence, not correctness. Its proof sits beside it as `uc30/uc30_anchor_20261203.txt.ots`; that proof now carries `BitcoinBlockHeaderAttestation(978575)` and `(978577)` instead of pending calendar attestations.

One limit worth stating plainly: this machine has no Bitcoin node, so `ots verify` here stops at *Could not connect to Bitcoin node* after accepting the file hash. The block attestations are in the proof and their heights are published; a reader with a node, or any OpenTimestamps verifier, can check them without asking us.

A stamp covers bytes, so a checkout that rewrites line endings quietly invalidates it — the same failure class as the PDF. The first clone of this proof did exactly that: 894 bytes instead of the stamped 877, and `ots verify` said *File does not match original*. `.gitattributes` now pins the stamped file with `-text` as well as `*.ots`, and a fresh Windows clone reproduces sha256 `3108caf3…e20d` byte for byte. If you ever rewrite this pair, re-stamp rather than "fix" the file.

## Three sentences we are still not allowed to write

The three older stamps remain pending, so those three sentences stay banned for them. For the UC30 file they are now true, and the wording below is the only form allowed.

1. "This existed before <date>." — pending is not confirmed. *(For `uc30/uc30_anchor_20261203.txt`: allowed, as "that file existed no later than block 978575, 2026-12-03 04:42 UTC".)*
2. "Independently timestamped." — an unconfirmed stamp is not a timestamp. *(Allowed for the UC30 file; four calendars are external parties.)*
3. "Anchored to Bitcoin." — a calendar submission is not a block. *(Allowed for the UC30 file, and only with the height attached: block 978575.)*

What the confirmed stamp still does not say: that the verdicts are correct, that anyone else reproduced `32 / 22 / 12`, or that a body accepted them. It fixes a date on a fingerprint, nothing more.

## What we can say

- The digests above are reproducible from the repository at any time, by anyone, with one command.
- The UC30 fingerprint can be checked against Bitcoin directly: block 978575's header commits, through the merkle path in the `.ots`, to sha256 `3108caf3…e20d`.

## When the wording changes

| State | Permitted wording |
|---|---|
| pending | "submitted to a public calendar" |
| confirmed | "confirmed in block <height>, <date>" |
| failed / dropped | "the submission did not confirm; the digest itself is unchanged" |

The distinction is the whole point: a chain of hashes is a claim about order, and it stops being interesting once someone can rewrite history undetected.
