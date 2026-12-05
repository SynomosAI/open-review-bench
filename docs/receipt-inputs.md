# A receipt must say what it was computed from

Until today `uc30/uc30_receipt.json` named two things: the checker, by sha256, and the verdicts, by
digest. It named the suite only as a size — `{"kind": "fixture-suite", "count": 66}`.

That is enough to replay against *the same copy*. It is not enough to answer the question a reader
actually has: **which bytes?** Two fixture directories can both hold 66 records, differ in one field in
one record, and produce two different verdict digests. A reader holding the receipt and a copy of the
repository could see that the digests disagree, but neither number tells them what the disagreement is
about. The receipt was a statement about a computation that declined to name its input.

This is the gap that row 29 of [the competitor table](../COMPETITORS.md) named when it quoted Allowly's
own `what_we_lack` field as "which engine, over what input". We had the engine. We did not have the input.

## What the field says now

```json
"policy": {
  "version": "1.1.0",
  "semantics": "uc30-record/1.1",
  "checker_sha256": "2fb8f183…",
  "inputs": {
    "kind": "fixtures",
    "count": 67,
    "tree_sha256": "a6bf30952992a439…",
    "how": "sha256 over lines \"<sha256>  <name>\", sorted by name, as sha256sum prints them"
  }
}
```

`tree_sha256` is one sha256 over every file in `uc30/fixtures`: for each file, a line
`<sha256 of the bytes>  <name>`, lines sorted by name, then the whole block hashed once. `EXPECTED.json`
is included — it decides which cases run, so it is an input, not metadata.

The format is spelled out in the field itself because it is meant to be rebuilt without this repository's
code. `sha256sum uc30/fixtures/* | sort` prints those lines; one more `sha256sum` gives the root.

## And it is computed twice

`uc30/tools/inputs_root.py` recomputes the root with `hashlib` and `os.listdir` and imports nothing from
the checker. If the only program that can produce the number is the program that wrote it, the number is a
claim about itself.

```
python uc30/tools/inputs_root.py --check
receipt claims a6bf30952992a439 over 67 files; recomputed a6bf30952992a439 over 67 files; same
```

Five cases in `--selftest`, each built on a temporary copy so the real fixtures stay put: the same bytes
give the same root; one byte flipped inside one file moves it; a removed file moves it; an added file moves
it and the count with it; **a rename with the bytes unchanged moves it**. The last one is the reason the
name is part of the line — a root over contents alone would let a fixture be renamed without the receipt
noticing.

## It is inside the signature

`policy` is now part of the field list an Ed25519 signature covers, when the field is present. A signature
over the verdicts of an unnamed input set signs a result without naming what it is a result about. Receipts
written before this field existed still verify: the signature covers the fields that were there.

## What this does not settle

It does not make the fixture set authoritative. The set is still ours, labelled by us, and `inputs_root.py`
says nothing about whether these 66 records are the right ones to test against — only that a receipt and a
tree describe the same bytes.

Nor is the `policy_ref` half of Allowly's gap closed in their sense. Their field asks for an *immutable
version of the policy under which a decision was made, issued by someone*. Ours is a self-description:
a version string, a semantics id, the checker bytes and the input root, all computed here. Anyone can
recompute three of those four; the fourth (that this version is the one that was in force) rests on this
repository's own record, which is exactly the kind of claim that needs an outside holder to become
evidence.

**Outside records on this bench: still 0.**