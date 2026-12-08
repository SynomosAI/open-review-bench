# Proving one entry without handing over the ledger

`records/checkpoints.py` commits to the ledger by hashing a prefix of its bytes. That is enough to make an edit loud, and it asks the reader to hold the lines. A person outside this repository usually does not want the lines. They want to know that one record — the one they were shown, the one quoted in a letter — was in the ledger at a stated size, and nothing else.

`records/merkle.py` answers that smaller question.

## The tree

Hashing follows RFC 6962, the tree Certificate Transparency uses, so a reader who knows that document does not have to learn a second convention:

- a leaf is `sha256(0x00 || line_bytes)`, where the line is the ledger entry exactly as it sits in `records/all.jsonl`
- a node is `sha256(0x01 || left || right)`
- a single leaf is its own root, and a level with an odd number of nodes carries the last one up unchanged

The last two rules are where hand-written Merkle code usually goes wrong. Both are in the self-test, which folds a proof for every position of every tree of size 1 to 8 rather than checking one convenient shape.

## The proof

    python records/checkpoints.py --prove 7

prints a leaf hash, an index, a tree size, the root, and the sibling path — and nothing else. A reader who has only that file runs:

    python records/merkle.py --check-proof proof.json

The verifier folds the path back to a root and compares. It does not read the ledger, and it cannot: the proof is the whole input. What it refuses, by name, is a doctored sibling, another entry's leaf, an index outside the tree, a root that does not match, a path that ends early, and a path with nodes left over.

## What the checkpoint carries

The second checkpoint, and every one after it, records `merkle_root` beside `prefix_sha256`. Both are about the same range of lines, so the two commitments cannot silently disagree:

- `prefix_sha256` catches an edit for a reader holding the lines
- `merkle_root` lets a reader holding one line prove it was inside, at that size

`--verify` recomputes the root for every checkpoint that carries one and refuses the file when a checkpoint's root is not the root of the range it claims. `--prove` refuses a checkpoint with no root (the first one has none, and saying so is better than proving against zeros) and refuses an index outside the sealed range.

## What this does not do

- It does not prove the checkpoint is the one anyone else saw. That is the anchor's job, and the anchor is a comment on a public issue, which is a weak object held deliberately.
- It does not prove the entry is true. It proves the entry was in the tree — the same distinction the timestamp page draws between a time and a truth.
- It does not give consistency between two checkpoints. That is still `prefix_sha256`: two prefixes of one ledger can be compared by hashing bytes, and a second proof system that folded the same fact would be one more thing to get wrong rather than one more thing to check.
- It does not make the ledger append-only. Someone who can rewrite every file can rewrite the tree too. What it buys is that a reader with one line and one proof can tell whether the ledger they are handed still contains it.