# Five minutes, three doors

This page is not about the bench. It is about the cost of being the first person who is not its
author. Everything else in this repository is finished enough that the only scarce thing left is
somebody disagreeing — so here is exactly what that costs, and exactly what happens afterwards.

Pick one door. Each is a single command, and each one changes a row on [GLOBAL.md](../GLOBAL.md) that has
been sitting still since the first round.

## Door 1 — say a row is wrong (about 5 minutes)

```bash
cp dispute/TEMPLATE.txt my-note.txt
# fill in eight lines in plain text; no JSON, no digests, nothing to hash by hand
python dispute/from_note.py my-note.txt          # it shows you the line it would file
python dispute/from_note.py my-note.txt --append # or this, to file it
```

You do not compute a sha256. The converter hashes every evidence file, looks up the digest of each
rule you name, pairs the report with its signature, and then hands the result to the same checker the
register has always used. If something is wrong it says which line, in your words.

**What happens then:** `dispute/disputes.jsonl` stops being empty. Module 80 stops being a mechanism
with no example. [GLOBAL.md](../GLOBAL.md) row 4.10 gets a second reader behind it, and — if you file
`answer: answered` — the first disagreement in this project's history that was closed by an answer
rather than by silence.

## Door 2 — sign your own verification (about 5 minutes, if you have Python)

```bash
python verify/verify.py --sign ~/mykey.pem \
  --report reports/ORB-REPORT-0001.json \
  --verdict confirms \
  --name "Your Name" --affiliation "unaffiliated" \
  --on 2026-12-08 \
  --scope "recomputed the inventory against git's tree and the ledger against the inventory bytes"
```

You need `cryptography` and an Ed25519 key (`openssl genpkey -algorithm ed25519 -out mykey.pem` makes
one). The command prints one JSON line and nothing else leaves your machine. Send the line and the
public half of your key.

**What happens then:** `verify/keys.json` gains its first key, `verify/verifications.jsonl` its first
line. Row 2.5 moves off *the register is empty*. And — this is the part that matters — the key that
signs reports is refused by fingerprint, so your line cannot be produced by me: it is the first piece
of evidence in this repository that I cannot manufacture.

## Door 3 — check a report without us (about 5 minutes, no trust required)

```bash
python offline_verifier/verify.py --report reports/ORB-REPORT-0001.json \
  --signature reports/ORB-REPORT-0001.json.sig \
  --key trust/keys/report-signing-2026.pub.pem
```

This recomputes the signature and the internal arithmetic with no network and no call back to anything
of mine. If it disagrees, say so through Door 1.

**What happens then:** nothing in the tree changes, and that is the point. Row 2.8 is about whether an
institution can re-check on its own; the answer only becomes yes when somebody who is not me has
already done it once.

## What I will not do to make this easier

- **I will not sign for you.** Door 2 exists in the shape it does because a verification signed by the
  author's key is refused by the checker, by fingerprint. There is no flag that turns that off.
- **I will not pre-fill a dispute.** The template has placeholder text and the converter will refuse
  it as written, because "your name here" is not a name and placeholder claims are too short.
- **I will not call a dry run a verification.** If a script of mine runs Door 1 or Door 2, the record
  says so: same operator, not an outside party. The distinction is enforced in
  [docs/verify.md](verify.md) and in `known_limitations.md`, not in a footnote.

## Why this is worth five minutes of your time

Because every number in this repository currently has one author. The station count, the freeze, the
archive, the signature — all of it is a claim I make about my own work, checked by code I wrote. That
is worth something: a claim that can be mechanically refused is better than a claim that cannot. But
it cannot become evidence about the world until somebody outside either confirms it or breaks it, and
right now either outcome would be an improvement.

This page is available in Chinese: [first-turn.zh-CN.md](first-turn.zh-CN.md).