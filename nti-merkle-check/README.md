# nti.receipt.pq/4 merkle_root — what the written derivation determines

One standard-library Python script, no dependencies, no network:
[`nti_merkle_check.py`](nti_merkle_check.py).

It does **not** verify any NTI receipt. The derivation text it was built
from (2026-12-08) carried no generated receipt and no expected root — the
schema example uses elided values — so there were no NTI bytes to check
against, and this says nothing about NTI's code, which may already pin
every choice below. What it measures is what a second implementer can
determine from the text alone: four inputs in order (action object,
decision string, observed_status object, {receipt_id, issued_at}), each
canonicalised (RFC 8785), prefixed `nti-s5-leaf-v1:`, combined using
`nti-s5-node-v1:` for the tree nodes.

## Run it

```
python3 nti_merkle_check.py
```

Expected last line: "RESULT readings 8/8 distinct, tamper 8/8, always-accept 0/8, arity rejected 4/4"

Measured 2026-12-11, Linux, Python 3.12.3, same operator, own expected
values, run twice with identical output.

## What it shows, on one synthetic receipt

The synthetic receipt is built from the schema's own fields (Deny, revoked,
signer_id included, fixed digests).

- **Three choices the text leaves open** — tree shape (balanced
  ((1,2),(3,4)) or left fold), children fed to a node (raw 32 bytes or
  lowercase hex text), decision leaf (canonicalised as a JSON string,
  quotes included, or the bare word) — give 8/8 distinct roots on that one
  receipt. The derivation sentence also does not name the hash; SHA-256 was
  taken from the schema's `sha256:` prefix.
- **Once one reading is pinned** (balanced, raw children, decision as a
  JSON string), eight tamper cases are all caught — backdated issued_at,
  relabelled receipt_id, Deny flipped to Allow, revoked rewritten active,
  signer_id / payload_hash / response_digest swapped, capability_id
  widened — where an always-accept verifier scores 0/8 on the same cases.
  Test vector root:
  `sha256:3478a129f021a38a3bca4c1ef4b552f8438cd3edc91ecfe49a27ca5384feecfd`,
  full leaf values in the script output.
- **What the root does not bind:** replacing signing_key_id or the schema
  string leaves it unchanged, by construction. Only the signature's stated
  coverage can bind the key.
- **Boundaries:** odd-leaf duplicate-padding collides a three-leaf receipt
  with a genuine four-leaf one (the CVE-2012-2459 shape); the proposed
  exactly-four rule rejects 0, 1, 3 and 5 leaves outright. The leaf prefix
  carries no position or role — position enters only through tree shape;
  no attack is claimed from that here. Leaf/node domain separation held for
  the one payload tested, which is a check, not a proof.

## Limits, stated plainly

Every value in the synthetic receipt is a string and every key ASCII. The
canonicaliser covers that subset of RFC 8785 (sorted-key compact JSON,
UTF-8) and refuses numbers rather than guess at their formatting. If real
receipts carry numbers, that needs another sentence in the text and another
vector. Same-operator run with own expected values: a finding about what
the text determines, not a verdict on NTI, and not an outside receipt.

The open item this exists for: one generated receipt with its root, to
recompute byte-for-byte against the pinned reading — or against the
generator's own choices, if they differ. Corrections welcome in public,
especially from the schema's authors.
