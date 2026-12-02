# -*- coding: utf-8 -*-
"""A tree head a client can hold on to, and check later.

The judge can verify a consistency proof, but the old root it checks against is
declared by the record itself -- a forger can be perfectly consistent with his
own past. A signed tree head moves that root out of the record's hands: the
client keeps the head, and the proof is checked against it.

    python tools/sth_sign.py --make record.json --size 2 --key sth.pem --out record.sth.json
    python tools/sth_sign.py --verify record.sth.json --key sth.pub.pem
    python tools/sth_sign.py --selfcheck          # generate, sign, verify, then break it

The signed bytes are the RFC 6962 3.5 structure (version, signature type,
timestamp, tree size, root), not a JSON serialisation: a JSON canonical form is
easy to disagree about and impossible to audit from outside.
"""
import importlib.util, json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
spec = importlib.util.spec_from_file_location('chk', os.path.join(ROOT, 'check_uc30.py'))
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)


def leaves_of(doc):
    return [C.leaf_hash(l['item_id'], l['artifact_sha256']) for l in doc['batch']['leaves']]


def make(doc, size):
    hs = leaves_of(doc)
    root = C._root(hs[:size])
    return {'tree_size': size, 'root': root, 'timestamp': int(time.time() * 1000)}


def sign(head, key_path):
    from cryptography.hazmat.primitives.serialization import load_pem_private_key, Encoding, PublicFormat
    key = load_pem_private_key(open(key_path, 'rb').read(), None)
    msg = C.sth_input(head['tree_size'], head['root'], head['timestamp'])
    out = dict(head)
    out['root'] = 'sha256:' + head['root']
    out['key_id'] = C.key_id_of(key.public_key().public_bytes(
        Encoding.PEM, PublicFormat.SubjectPublicKeyInfo))
    out['signature'] = key.sign(msg).hex()
    return out


def verify(sth, pub_path):
    return C.verify_sth(sth, open(pub_path, 'rb').read())


def selfcheck():
    import tempfile
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat, PrivateFormat, NoEncryption
    k = Ed25519PrivateKey.generate()
    dirp = tempfile.mkdtemp()
    kp = os.path.join(dirp, 'k.pem')
    pp = os.path.join(dirp, 'k.pub.pem')
    open(kp, 'wb').write(k.private_bytes(Encoding.PEM, PrivateFormat.PKCS8, NoEncryption()))
    open(pp, 'wb').write(k.public_key().public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo))

    doc = json.load(open(os.path.join(ROOT, 'fixtures', 'fx_authorized.json'), encoding='utf-8'))
    head = sign(make(doc, 2), kp)
    checks = []
    checks.append(('a real head verifies', verify(head, pp) is True))
    bad = dict(head, tree_size=3)
    checks.append(('a different size is refused', verify(bad, pp) is False))
    tampered = dict(head, root='sha256:' + '0' * 64)
    checks.append(('a swapped root is refused', verify(tampered, pp) is False))
    truncated = dict(head, signature=head['signature'][:32])
    checks.append(('a truncated signature is refused', verify(truncated, pp) is False))
    other = Ed25519PrivateKey.generate()
    checks.append(('the wrong key is refused', C.verify_sth(
        head, other.public_key().public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo)) is False))
    checks.append(('the head names the key that signed it',
                   head['key_id'] == C.key_id_of(open(pp, 'rb').read())))
    for name, ok in checks:
        print('%-34s %s' % (name, 'ok' if ok else 'FAILED'))
    print('%d/%d tree-head checks' % (sum(1 for _, ok in checks if ok), len(checks)))
    return 0 if all(ok for _, ok in checks) else 1


def main():
    a = sys.argv[1:]
    if a == ['--selfcheck']:
        return selfcheck()
    if len(a) == 8 and a[0] == '--make':
        doc = json.load(open(a[1], encoding='utf-8'))
        head = sign(make(doc, int(a[3])), a[5])
        doc['batch']['prev'] = {'size': int(a[3]),
                                'root': C._root(leaves_of(doc)[:int(a[3])]),
                                'proof': C._consistency(int(a[3]), leaves_of(doc)),
                                'sth': head}
        json.dump(doc, open(a[7], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('wrote %s with a signed head over %s leaves' % (a[7], a[3]))
        return 0
    if len(a) == 4 and a[0] == '--verify':
        head = json.load(open(a[1], encoding='utf-8'))
        head = head.get('sth', head)
        ok = verify(head, a[3])
        print('tree head %s' % ('verifies' if ok else 'does not verify'))
        return 0 if ok else 1
    print(__doc__)
    return 0


if __name__ == '__main__':
    sys.exit(main())
