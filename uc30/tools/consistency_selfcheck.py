# -*- coding: utf-8 -*-
"""Can a batch prove it extends the batch before it?

RFC 9162 consistency proofs bind successive tree heads: given the old root, the
old size, the new root and the proof, a client checks that the first m leaves of
the new tree are exactly the old tree. This builds proofs, verifies them, and
tries to break them -- because a verifier that accepts a forged proof is worse
than no verifier at all.
"""
import importlib.util, json, os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
spec = importlib.util.spec_from_file_location('chk', os.path.join(ROOT, 'check_uc30.py'))
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)


def main():
    random.seed(20261203)
    checks = 0
    # 1. every proof generated for m in 1..n-1 over n in 2..40 must verify
    for n in range(2, 41):
        hs = [C.leaf_hash('d%d' % i, '%064x' % random.getrandbits(256)) for i in range(n)]
        new_root = C._root(hs)
        for m in range(1, n):
            old_root = C._root(hs[:m])
            proof = C._consistency(m, hs)
            assert C.verify_consistency(m, n, old_root, new_root, proof), (m, n)
            checks += 1
    print('generated proofs verify: %d (m, n) pairs' % checks)

    # 2. a rewritten leaf breaks the proof
    hs = [C.leaf_hash('d%d' % i, '%064x' % i) for i in range(8)]
    proof = C._consistency(5, hs)
    forged = hs[:]
    forged[2] = C.leaf_hash('d2', 'f' * 64)
    ok = C.verify_consistency(5, 8, C._root(hs[:5]), C._root(forged), proof)
    print('a changed leaf is caught:            %s' % ('ok' if not ok else 'FAILED'))
    assert not ok

    # 3. the wrong old root must fail
    ok = C.verify_consistency(5, 8, C._root(hs[:4]), C._root(hs), proof)
    print('a wrong old root is caught:          %s' % ('ok' if not ok else 'FAILED'))
    assert not ok

    # 4. an empty proof for m < n must fail
    ok = C.verify_consistency(5, 8, C._root(hs[:5]), C._root(hs), [])
    print('an empty proof is refused:           %s' % ('ok' if not ok else 'FAILED'))
    assert not ok

    # 5. m == n with the same root and no proof is the trivial extension
    ok = C.verify_consistency(8, 8, C._root(hs), C._root(hs), [])
    print('trivial extension accepted:          %s' % ('ok' if ok else 'FAILED'))
    assert ok

    # 6. m > n is not an extension
    ok = C.verify_consistency(9, 8, C._root(hs), C._root(hs), [])
    print('m > n is refused:                    %s' % ('ok' if not ok else 'FAILED'))
    assert not ok
    # 7. the boundaries of the inclusion verifier: an empty tree, an index at size, a negative index
    leaf = C.leaf_hash('d0', '0' * 64)
    one = C._root([leaf])
    assert C.verify_proof(0, 1, leaf, [], one)
    print('single-leaf tree accepted:           %s' % 'ok')
    assert not C.verify_proof(0, 0, leaf, [], one)
    print('an empty tree is refused:            %s' % 'ok')
    assert not C.verify_proof(1, 1, leaf, [], one)
    print('an index at size is refused:         %s' % 'ok')
    assert not C.verify_proof(-1, 1, leaf, [], one)
    print('a negative index is refused:         %s' % 'ok')
    print('6 consistency checks + 4 boundaries')
    return 0


if __name__ == '__main__':
    sys.exit(main())
