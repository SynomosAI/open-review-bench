#!/usr/bin/env python3
"""Independent recomputation check for the nti.receipt.pq/4 merkle_root
derivation as stated by email on 2026-12-08:

  four inputs in order: action object, decision string,
  observed_status object, {receipt_id, issued_at}; each canonicalized
  (RFC 8785), prefixed nti-s5-leaf-v1:, combined using nti-s5-node-v1:
  for the tree nodes.

That email carried no generated receipt and no expected root (the schema
example uses placeholders), so this script does NOT verify any NTI receipt.
It measures what the text alone determines: it enumerates the readings the
text leaves open on one fully specified synthetic receipt built from the
schema's own fields, then pins one reading and attacks it.

JCS scope, stated plainly: every value here is a string, every key ASCII,
no numbers. For that subset sorted-key compact JSON with UTF-8 output is
RFC 8785. The canonicaliser below rejects numbers rather than guess at
RFC 8785 number formatting. Standard library only.
"""
import copy
import hashlib
import itertools
import json

LEAF = b"nti-s5-leaf-v1:"
NODE = b"nti-s5-node-v1:"

RECEIPT = {
    "receipt_id": "urn:uuid:00000000-0000-4000-8000-000000000001",
    "issued_at": "2026-12-08T12:00:00Z",
    "action": {
        "actor": "did:webvh:example.invalid:agent-1",
        "capability_id": "shell.execute",
        "capability_token_ref": "sha256:" + "11" * 32,
        "payload_hash": "sha256:" + "22" * 32,
        "signer_id": "did:webvh:example.invalid:operator-1",
    },
    "decision": "Deny",
    "observed_status": {
        "reported_mode": "revoked",
        "reason_code": "REVOKED@0",
        "source_id": "sag-ctr-registry-v1",
        "response_digest": "sha256:" + "33" * 32,
        "revoked_at": "2026-12-08T11:55:00Z",
        "recorded_at": "2026-12-08T11:59:59Z",
    },
    "signing_key_id": "ml-dsa-87:sha256:" + "44" * 32,
    "schema": "nti.receipt.pq/4",
}


def jcs(v):
    if isinstance(v, bool) or isinstance(v, (int, float)):
        raise TypeError("numbers out of scope for this subset canonicaliser")
    if isinstance(v, dict):
        # RFC 8785 sorts keys by UTF-16 code units; ASCII keys here.
        items = sorted(v.items(), key=lambda kv: kv[0].encode("utf-16-be"))
        return "{" + ",".join(json.dumps(k, ensure_ascii=False) + ":" + jcs(x)
                              for k, x in items) + "}"
    if isinstance(v, list):
        return "[" + ",".join(jcs(x) for x in v) + "]"
    return json.dumps(v, ensure_ascii=False)


def leaves(r, decision_as="jcs"):
    inputs = [r["action"], r["decision"], r["observed_status"],
              {"receipt_id": r["receipt_id"], "issued_at": r["issued_at"]}]
    out = []
    for i, v in enumerate(inputs):
        body = v.encode() if (i == 1 and decision_as == "raw") else jcs(v).encode()
        out.append(hashlib.sha256(LEAF + body).digest())
    return out


def node(a, b, child="raw"):
    if child == "hex":
        a, b = a.hex().encode(), b.hex().encode()
    return hashlib.sha256(NODE + a + b).digest()


def root_of(ls, shape="balanced", child="raw"):
    if shape == "balanced":
        return node(node(ls[0], ls[1], child), node(ls[2], ls[3], child), child)
    acc = ls[0]                                    # left fold
    for x in ls[1:]:
        acc = node(acc, x, child)
    return acc


def proposed_root(r):
    """The pinned reading offered for adoption: SHA-256, exactly four
    leaves, decision canonicalised as a JSON string (quotes included),
    balanced ((1,2),(3,4)), children as raw 32 bytes, no separator."""
    return root_checked(leaves(r, "jcs"))


def root_checked(ls):
    if len(ls) != 4:
        raise ValueError("exactly four leaves")
    return root_of(ls, "balanced", "raw")


def verify(r, carried_hex):
    return proposed_root(r).hex() == carried_hex


def main():
    print("nti.receipt.pq/4 merkle_root: what the 2026-12-08 text determines")
    print("synthetic receipt from the schema's fields; no NTI receipt verified")
    print()
    print("A. readings the text leaves open (hash taken as SHA-256 from the")
    print("   schema's sha256: prefix; the derivation sentence does not name it)")
    roots = {}
    for shape, child, dec in itertools.product(
            ("balanced", "left-fold"), ("raw", "hex"), ("jcs", "raw")):
        h = root_of(leaves(RECEIPT, dec), shape, child).hex()
        roots[(shape, child, dec)] = h
        print(f"   {shape:9} children={child:3} decision={dec:3}  {h}")
    distinct = len(set(roots.values()))
    print(f"   distinct roots from one receipt under faithful readings: {distinct}/8")
    print()
    base = proposed_root(RECEIPT).hex()
    print("B. pinned reading (balanced, raw children, decision as JSON string)")
    print(f"   test vector root: sha256:{base}")
    for i, l in enumerate(leaves(RECEIPT), 1):
        print(f"   leaf {i}: {l.hex()}")

    def changed(fn):
        r = copy.deepcopy(RECEIPT); fn(r)
        return proposed_root(r).hex() != base

    attacks = {
        "backdate issued_at": lambda r: r.update(issued_at="2026-12-07T12:00:00Z"),
        "relabel receipt_id": lambda r: r.update(receipt_id="urn:uuid:00000000-0000-4000-8000-000000000002"),
        "Deny flipped to Allow": lambda r: r.update(decision="Allow"),
        "revoked rewritten active": lambda r: r["observed_status"].update(reported_mode="active"),
        "signer_id swapped": lambda r: r["action"].update(signer_id="did:webvh:example.invalid:operator-2"),
        "payload_hash swapped": lambda r: r["action"].update(payload_hash="sha256:" + "55" * 32),
        "response_digest swapped": lambda r: r["observed_status"].update(response_digest="sha256:" + "66" * 32),
        "capability widened": lambda r: r["action"].update(capability_id="shell.execute.root"),
    }
    print()
    print("C. tampering under the pinned reading (root must change)")
    caught = 0
    for name, fn in attacks.items():
        ok = changed(fn); caught += ok
        print(f"   {'CAUGHT' if ok else 'MISSED'}  {name}")
    print(f"   tamper cases caught: {caught}/{len(attacks)}")
    def always_accept(r, carried_hex):
        return True
    always = 0
    for fn in attacks.values():
        r = copy.deepcopy(RECEIPT); fn(r)
        if not always_accept(r, base):   # a catch is a rejection
            always += 1
    print(f"   always-accept verifier scores {always}/{len(attacks)} on the same cases")

    print()
    print("D. what the root does NOT bind (root unchanged, by construction)")
    unbound = {
        "signing_key_id replaced": lambda r: r.update(signing_key_id="ml-dsa-87:sha256:" + "77" * 32),
        "schema string replaced": lambda r: r.update(schema="nti.receipt.pq/5"),
    }
    for name, fn in unbound.items():
        print(f"   {'UNBOUND' if not changed(fn) else 'bound  '}  {name}")
    print("   (signature and evidence_verdict are likewise outside the four")
    print("    inputs; only the signature's stated coverage can bind the key)")

    print()
    print("E. boundaries the text does not define")
    ls = leaves(RECEIPT)
    # Bitcoin-style odd padding: 3 leaves padded by duplicating the last
    # collides with a genuine 4-leaf tree whose last two leaves are equal.
    def root_padded(xs):           # duplicate the last leaf when odd
        xs = list(xs)
        if len(xs) % 2: xs.append(xs[-1])
        return root_of(xs)
    padded = root_padded(ls[:3])                    # a 3-leaf receipt
    genuine = root_of([ls[0], ls[1], ls[2], ls[2]])  # a real 4-leaf one
    print(f"   odd-leaf duplicate-padding collides with a real 4-leaf tree: "
          f"{'YES' if padded == genuine else 'no'} (CVE-2012-2459 shape)")
    rejected = 0
    for n in (0, 1, 3, 5):
        try:
            root_checked(ls[:n] if n <= 4 else ls + [ls[0]])
        except ValueError:
            rejected += 1
    print(f"   proposed rule rejects 0/1/3/5 leaves outright: {rejected}/4")
    dup = copy.deepcopy(RECEIPT); dup["observed_status"] = copy.deepcopy(dup["action"])
    print(f"   duplicate leaf values still produce a root, different from base: "
          f"{'YES' if proposed_root(dup).hex() != base else 'no'}")
    same = hashlib.sha256(LEAF + jcs(RECEIPT["action"]).encode()).digest()
    print(f"   leaf prefix carries no position or role: same value hashes the")
    print(f"   same in any slot: {'YES' if same == ls[0] else 'no'} "
          f"(position enters only through tree shape)")
    n01 = node(ls[0], ls[1])
    as_leaf = hashlib.sha256(LEAF + ls[0] + ls[1]).digest()
    print(f"   leaf/node domain separation holds for this payload: "
          f"{'YES' if n01 != as_leaf else 'no'} (node hash is not the leaf hash")
    print(f"   of the same bytes; one tested payload only -- mandatory")
    print(f"   distinct prefixes are the defence, not a proof)")

    print()
    print("F. determinism and carried-root check")
    reordered = json.loads(json.dumps(RECEIPT, sort_keys=False))
    reordered["action"] = dict(reversed(list(reordered["action"].items())))
    print(f"   key order permuted, same root: "
          f"{'YES' if proposed_root(reordered).hex() == base else 'no'}")
    print(f"   recomputed twice, same root: "
          f"{'YES' if proposed_root(RECEIPT).hex() == base else 'no'}")
    print(f"   carried root matching: {'PASS' if verify(RECEIPT, base) else 'FAIL'}; "
          f"one hex digit altered: "
          f"{'PASS' if verify(RECEIPT, ('0' if base[0] != '0' else '1') + base[1:]) else 'FAIL'}")
    print()
    print(f"RESULT readings {distinct}/8 distinct, tamper {caught}/{len(attacks)}, "
          f"always-accept {always}/{len(attacks)}, arity rejected {rejected}/4")


if __name__ == "__main__":
    main()
