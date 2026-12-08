#!/usr/bin/env python3
"""A Merkle tree over the ledger, so one entry can be proved to a holder who does not have the ledger.

`records/checkpoints.py` commits to a prefix of the ledger by hashing its bytes. That is enough to
catch an edit, but it asks the reader to hold every line: to check that entry 4 is inside checkpoint 2,
you need the first `rows` lines and nothing less. This module is the smaller claim: a leaf, a path of
sibling hashes, and the root the checkpoint already publishes.

Hashing follows RFC 6962, the tree Certificate Transparency uses, because a stranger who has read that
document should not have to learn a second convention to check this one:

    leaf  = sha256(0x00 || line_bytes)
    node  = sha256(0x01 || left || right)

A tree with one leaf has that leaf as its root; an odd node is carried up unchanged. The last two rules
are where hand-written Merkle code usually goes wrong, so both are in the self-test.

    python records/merkle.py --root                 # the root over every ledger line
    python records/merkle.py --prove 3              # inclusion proof for ledger entry 3 (1-based)
    python records/merkle.py --check-proof FILE     # verify a proof without the ledger
    python records/merkle.py --selftest

What a proof establishes: this line was in the tree whose root is R, at position i, in a tree of size n.
What it does not establish: that R is the root anyone else saw, that the line says something true, or
that the ledger was not rewritten before the checkpoint was taken. Those are the checkpoint's job and
the anchor's job, in that order.
"""
import argparse
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LEDGER = os.path.join(HERE, "all.jsonl")


def _h(b):
    return hashlib.sha256(b).digest()


def leaf_hash(data):
    return _h(b"\x00" + data)


def node_hash(left, right):
    return _h(b"\x01" + left + right)


def leaves_from_bytes(raw):
    return [leaf_hash(l) for l in raw.split(b"\n") if l.strip()]


def root_of(leaves):
    """The RFC 6962 Merkle root of a list of leaf hashes (hex). Empty tree has no root."""
    if not leaves:
        return None
    level = list(leaves)
    while len(level) > 1:
        nxt = []
        for i in range(0, len(level) - 1, 2):
            nxt.append(node_hash(level[i], level[i + 1]))
        if len(level) % 2:
            nxt.append(level[-1])
        level = nxt
    return level[0].hex()


def audit_path(leaves, index):
    """Sibling hashes from the leaf up, each as hex, in the order a verifier folds them."""
    if not (0 <= index < len(leaves)):
        raise ValueError("index %d is outside a tree of %d leaves" % (index, len(leaves)))
    level = list(leaves)
    idx = index
    path = []
    while len(level) > 1:
        nxt = []
        for i in range(0, len(level) - 1, 2):
            nxt.append(node_hash(level[i], level[i + 1]))
        if len(level) % 2:
            nxt.append(level[-1])
        sibling = idx ^ 1
        if sibling < len(level):
            path.append(level[sibling].hex())
        idx //= 2
        level = nxt
    return path


def verify_inclusion(leaf_hex, index, size, path, root_hex):
    """Fold a proof back to a root. Returns (ok, why)."""
    if size < 1:
        return False, "a tree of size %d has no leaves to prove against" % size
    if not (0 <= index < size):
        return False, "index %d is outside a tree of size %d" % (index, size)
    if not root_hex:
        return False, "no root was given"
    cur = bytes.fromhex(leaf_hex)
    i = index
    n = size
    pos = 0
    while n > 1:
        unpaired = (i % 2 == 0 and i == n - 1)
        if unpaired:
            # an odd level carries its last node up unchanged; there is no sibling to fold in
            pass
        else:
            if pos >= len(path):
                return False, "the proof ran out at level %d" % n
            sib = bytes.fromhex(path[pos])
            pos += 1
            cur = node_hash(sib, cur) if i % 2 == 1 else node_hash(cur, sib)
        i //= 2
        n = (n + 1) // 2
    if pos != len(path):
        return False, "the proof has %d unused node(s), so it is longer than the tree" % (len(path) - pos)
    if cur.hex() != root_hex.lower():
        return False, "the proof folds to %s, the root is %s" % (cur.hex()[:16], root_hex[:16])
    return True, "entry %d of %d is under the root" % (index + 1, size)


def ledger(path=None):
    return leaves_from_bytes(open(path or LEDGER, "rb").read())


def selftest():
    checks = {}

    def raw(rows):
        return b"".join(("row-%d\n" % r).encode() for r in rows)

    def tree(rows):
        return leaves_from_bytes(raw(rows))

    for n in range(1, 9):
        lv = tree(list(range(n)))
        for i in range(n):
            p = audit_path(lv, i)
            ok, _ = verify_inclusion(lv[i].hex(), i, n, p, root_of(lv))
            checks["inclusion_%d_of_%d" % (i + 1, n)] = ok

    lv = tree([0, 1, 2, 3, 4])
    r = root_of(lv)
    fl = bytearray(lv[2])
    fl[0] ^= 0xFF
    checks["a_swapped_leaf_is_refused"] = not verify_inclusion(bytes(fl).hex(), 2, 5,
                                                              audit_path(lv, 2), r)[0]
    bad_path = list(audit_path(lv, 2))
    bad_path[0] = "00" * 32
    checks["a_doctored_sibling_is_refused"] = not verify_inclusion(lv[2].hex(), 2, 5, bad_path, r)[0]
    checks["a_wrong_root_is_refused"] = not verify_inclusion(lv[2].hex(), 2, 5,
                                                            audit_path(lv, 2), "11" * 32)[0]
    checks["an_index_past_the_end_is_refused"] = not verify_inclusion(lv[2].hex(), 9, 5,
                                                                     audit_path(lv, 2), r)[0]
    short = audit_path(lv, 2)[:-1]
    checks["a_short_proof_is_refused"] = not verify_inclusion(lv[2].hex(), 2, 5, short, r)[0]
    checks["a_proof_for_a_different_position_is_refused"] = not verify_inclusion(
        lv[2].hex(), 3, 5, audit_path(lv, 2), r)[0]

    ok = all(checks.values())
    print(json.dumps({"ok": ok, "checks": checks}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", action="store_true")
    ap.add_argument("--prove", type=int, help="1-based ledger entry to prove")
    ap.add_argument("--size", type=int, help="tree size; defaults to the whole ledger")
    ap.add_argument("--check-proof")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--ledger")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    lv = ledger(a.ledger)
    size = a.size if a.size else len(lv)
    if size < 1 or size > len(lv):
        print("FAIL the ledger holds %d entries; size %d is not a tree here" % (len(lv), size))
        return 3
    if a.root:
        print(root_of(lv[:size]))
        return 0
    if a.prove:
        i = a.prove - 1
        try:
            p = audit_path(lv[:size], i)
        except ValueError as e:
            print("FAIL " + str(e))
            return 3
        proof = {"leaf": "sha256:" + lv[i].hex(), "index": i, "size": size,
                 "root": "sha256:" + root_of(lv[:size]), "path": p,
                 "how": "python records/merkle.py --check-proof <this file>",
                 "does_not_prove": ["that this root is the one the checkpoint carries",
                                    "that the entry says something true"]}
        print(json.dumps(proof, ensure_ascii=False, indent=1))
        return 0
    if a.check_proof:
        d = json.load(open(a.check_proof, encoding="utf-8"))
        leaf = str(d.get("leaf", "")).split(":")[-1]
        root = str(d.get("root", "")).split(":")[-1]
        ok, why = verify_inclusion(leaf, d.get("index"), d.get("size"), d.get("path") or [], root)
        print(("ok " if ok else "FAIL ") + why)
        return 0 if ok else 3
    ap.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())