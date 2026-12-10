# Where a receipt goes, and what it is worth

This directory is the return path. `offline_verifier/check-answer.py` prints one line; this reads it
back, and says what that line does and does not prove.

## Try it

Two files and `python3`, on any machine:

```
python3 offline_verifier/check-answer.py --answer outward/answers/690ef959ec4c.json \
        --key trust/keys/report-signing-2026.pub.pem --receipt
```

What it should print, on the tree at the census this file was written in:

```
orb-answer-check v1 facts=10 refused=0 verdict=PASS key=ed25519:658a2ae150e0cbd5 \
answer_sha256=dcb48ba0e45bbf73 history=not-checked
```

Then open an issue with the **I checked an answer** form and paste that line. A workflow reads it and
replies with `ACCEPTED` or `REFUSED` and the reason for each check. Nothing in your issue is executed.

## What the machine checks

Six things, and no more:

1. the line has the exact shape our checker prints, fields in order;
2. the fact and refusal counts are plausible and the verdict agrees with them;
3. the line admits `history=not-checked` — a receipt that claims otherwise is claiming more than the
   checker can know;
4. the key id is one this repository published, computed from the PEMs in `trust/keys/`;
5. the answer hash is a file in `outward/answers/`, computed from the bytes here;
6. the login that submitted it is not a maintainer's — see `trust/maintainers.json`.

## What it cannot check

Whether you ran anything. A receipt is a line of text; anyone can type it. The machine checks that the
line could have come from a real run and that it is about something we actually shipped, and it says
so in its reply rather than implying a person was verified.

For the same reason, a maintainer's receipt is filed as **own dry run** and is never counted as
outside evidence — including the receipts this repository generates about itself while testing this
path. `trust/maintainers.json` is the list that decides this, and every outside receipt in this
repository is only worth as much as that list is honest.

## The ledger

`outward/answer-receipts.jsonl` starts empty. It gains a row when a receipt arrives from a login that
is not on that list, and the row records the login, the standing, the key id and the answer hash — not
a verdict about the person. Today it holds zero rows, which is the honest state of a door that has
just been built.

Every row also records **which version of the list judged it**: a digest of `trust/maintainers.json`
as it stood when the row was written. That is the one field that makes an edit visible, because a
login list is the whole difference between `outside` and `own dry run`, and a list that can be edited
without trace can turn our own dry run into a second opinion by deletion.

```
python3 receipts/answer_receipt.py --check-ledger
```

reads the ledger back and refuses a row that: is the older schema, names no digest, names a digest
this file has never had, records a standing its own receipt no longer supports, or was judged against
a list that has since changed — the last one is reported as *the list changed after the row was
written*, not as a lie, because an edit that flips nobody's standing is still an edit a reader has to
be told about. Zero rows passes: an empty ledger and an unreadable one are not the same thing, and the
program says which it is looking at.

## Where that check gets its history, and what it says when it cannot get any

Deciding whether a row named a list version this file ever had means knowing every version the file
has had. There are two sources, and the archive you are probably holding has only the second:

```
python3 receipts/answer_receipt.py --check-ledger                                  # reads git log
python3 receipts/answer_receipt.py --check-ledger --history outward/maintainers-history.json
python3 receipts/answer_receipt.py --write-history                                # rebuild the list
```

`outward/maintainers-history.json` is every version of `trust/maintainers.json` git knows about, with
its commit, its date, its digest, and the logins on it. It is written by the same program, and its
own header says what it is worth: you can rebuild it with `--write-history` from the public repository
and diff the two. A copy of the tree with no `.git` in it — every zip we ship — can then be checked
without git, and that is the only reason the file exists.

The third state matters more than either source. With no git and no published list, the program does
**not** decide that each row cites a version that never existed; it counts the rows as `unchecked`,
prints the number, and says no digest list could be read. A missing source is not a verdict. The
version of this program before round 76 got that wrong, and got it wrong exactly in the shipped
archive: the check accused every row of citing a digest the file never had, because the only history
it could see was the one in `.git`, and a zip has none.