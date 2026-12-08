# A verifier is a person, and not the author

Row 2.5 of [GLOBAL.md](../GLOBAL.md) read **not yet** since the first round, with the reason beside
it: *there is no verifier field; a verifier would have to be a person, not a row.* That sentence is
the design brief, and it is also the oldest rule this repository has about evidence — a run performed
by the author's own script is a **dry run by the same operator**, and only an unrelated party can
verify.

So `verify/` is a register of verifications, and a verification is somebody else's signature over
their own words.

## What a record has to be

- **the report, pinned by its bytes** — the file and the sha256 of it. A verification of a report that
  has since changed is a verification of a report nobody can produce.
- **a name and an affiliation** — `unaffiliated` is an affiliation; a blank is not.
- **a published key** — the fingerprint must appear in [`verify/keys.json`](../verify/keys.json) with a name and
  the path to that person's public `.pem`. The checker re-derives the fingerprint from the file, so a
  key that is not the key its fingerprint names is caught.
- **their signature** — Ed25519 over a canonical statement: the report digest, the verdict, the day,
  the name, the affiliation, the fingerprint, and the scope. The signed bytes start with the domain
  tag `orb-verification/1`, so a signature cannot be moved to another purpose.
- **a verdict out of three** — `confirms`, `finds a problem`, `cannot decide`.
- **a scope of at least thirty characters** — what was actually checked, not that it "looked fine".

## The rule that makes it worth anything

The key that signs reports **cannot** verify one. The checker loads
[`trust/keys/report-signing-2026.pub.pem`](../trust/keys/report-signing-2026.pub.pem), derives its
fingerprint, and refuses any verification that carries it, with the sentence: *a verifier who is the
author is a row pretending to be a person*.

That is the whole point of the row. A table of verifications that the author can fill in is worse than
no table, because it looks like somebody checked.

## What it refuses

| what the record does | what the checker says |
|---|---|
| names a report that is not in the tree | names no report that is in the tree |
| pins a digest that is not the report | pins a report digest that is not the report's bytes |
| names no verifier | names no verifier, so the verdict has no one behind it |
| leaves the affiliation blank | 'unaffiliated' is an affiliation, a blank is not |
| carries a fingerprint nobody published | not a published verifier key |
| carries the author's fingerprint | a verifier who is the author is a row pretending to be a person |
| signs other words than it states | the signature does not hold over these words |
| gives a verdict outside the three | the only verdicts allowed are … |
| has no day | where the day belongs |
| states a scope under thirty characters | too short to say what was actually checked |
| verifies the same bytes twice with one key | repeats line N: it counts twice |

## The honest state

The register is **empty** and [`verify/keys.json`](../verify/keys.json) lists **no key**. Nobody outside holds
a key here, so nobody could have filed anything. That is a fact about the files, not a claim that
nobody has looked.

When someone does want to verify, they run this on their own machine with their own key:

```bash
python verify/verify.py --sign ~/mykey.pem --report reports/ORB-REPORT-0001.json \
  --verdict confirms --name "A. Reviewer" --affiliation "unaffiliated" \
  --scope "recomputed the inventory against git's tree and the ledger against the inventory bytes" \
  --on 2026-12-08
```

It prints one JSON line, signed by them. Send it with the public half of the key; the line goes into
`verify/verifications.jsonl` and the key into `verify/keys.json` — and the checker decides whether it
holds.

## What this page cannot say

It cannot say a verifier is independent in any sense beyond holding a key this repository does not:
independence of money, of interest and of instruction is not a field. It cannot say a verdict is
right — it says a named person signed those words about those bytes. And it cannot say the list is
complete: a verification that was never filed is indistinguishable from one that was never done.

This page is available in Chinese: [verify.zh-CN.md](verify.zh-CN.md).