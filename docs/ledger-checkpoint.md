# A checkpoint someone else can check

The ledger at `records/all.jsonl` is a hash chain: each entry carries a `digest` computed from its own
content and the `prev` digest of the entry before it. A chain proves that nothing inside it was edited
without leaving a trace. It does not prove that the chain you are looking at is the whole chain, because
a prefix of a chain is still a valid chain — delete the last two entries and every remaining link still
verifies.

`records/ledger-lock.json` was written to make that visible, but only to the person holding this
repository: it records the head and the row count as of the last time the lock was written, and it lives
in the same commit as the ledger. Anyone who can edit one can edit the other.

The Allowly row in `COMPETITORS.md` (row 29) forced this page into existence. Its `receipt.checkpoint`
commits an issuer's whole day of receipts as one signed set, which lets a holder prove completeness
rather than assert it. Read honestly, that is a thing we did not have: a claim of completeness here
rested on a lock file we write ourselves.

## What the checkpoint contains

`records/checkpoints.jsonl`, one JSON object per line:

```text
{"seq": 1, "at": "2026-12-06T04:37:32+0800", "rows": 6,
 "head": "sha256:bde09fc5…", "prefix_sha256": "85af3c72…", "prev": null, "signed": false}
```

- `rows` — how many entries existed when this checkpoint was taken.
- `head` — the `digest` field of the last of those entries.
- `prefix_sha256` — sha256 over the first `rows` lines, byte for byte. This is the field that catches a
  deletion inside the range: the remaining chain still verifies, but the bytes changed.
- `prev` — the canonical sha256 of the checkpoint before it. Remove a checkpoint and the chain breaks;
  reorder two and it breaks at the same place.
- `signed: false` — every record says it. It is not a signature and claims nothing a signature would.

## What a holder can do with it

Keep one line. Paste it in an issue, an email, a release note. Later, holding the repository:

```
python records/checkpoints.py --verify
```

It recomputes all three numbers from the ledger bytes and refuses on any of: a prefix that no longer
hashes to the recorded value, a head that no longer matches, a `prev` that does not chain, a checkpoint
missing from the numbering, a ledger shorter than the last checkpoint says, or a ledger that grew after
the last checkpoint and was never sealed. The last one is deliberate: growth that nobody sealed is
exactly how a "complete" list stops being one.

A holder who kept the line can check it by hand, without our tools: the three numbers are a byte range,
a hash of that range, and the digest of its last line.

## What it does not establish

- **Not a signature.** Whoever can rewrite the ledger can rewrite the checkpoint file. The value is that
  a rewrite is loud to anyone holding an earlier line, not that a rewrite is impossible.
- **Not independent.** We seal our own ledger. An outside party sealing the same bytes would be a
  different and better artifact; none exists.
- **Not completeness against the world.** It says these six entries were all of them at that moment. It
  says nothing about whether six entries is a lot, whether the entries are honest, or whether the
  subjects were chosen fairly.

## Why this is not decoration

The step it answers is the one a reader actually has: *if you deleted the entry I care about, how would
I know?* Before this, the answer was "the lock file would change, and you would have to trust that we
kept the old lock file." After it, the answer is a 300-byte line a reader can keep themselves.

The checker refuses six kinds of quiet edit and the selftest builds each one: a deleted entry, a
rewritten entry, two entries swapped, an appended entry nobody sealed, a removed checkpoint, a forged
`prev`. That is twelve assertions in `--selftest`, and they run in CI before the lock step.