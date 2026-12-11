# -*- coding: utf-8 -*-
"""Can a receipt be signed and can a reader tell when it was altered?

This is the negative control for --sign-receipt / --verify-receipt: an ephemeral
key signs a copy of the receipt, the signature verifies, editing a signed field
breaks it, and editing only the commentary does not. The key is thrown away --
nothing here suggests the published receipt is signed.
"""
import base64, importlib.util, json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CHECK = os.path.join(ROOT, 'check_uc30.py')


def run(*args):
    return subprocess.run([sys.executable, CHECK] + list(args), capture_output=True, text=True, encoding="utf-8", errors="replace")


def main():
    try:
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    except ImportError:
        # A missing module is scored, not hidden: the receipt says which one and what was
        # not run, and the rest of the suite still runs without it.
        print('SKIP: cryptography is not installed, so this one demonstration '
              '(tools/receipt_selfcheck.py) did not run. Everything else needs only '
              'the standard library. Install it with: python -m pip install cryptography')
        return 0

    tmp = tempfile.mkdtemp(prefix='uc30-receipt-')
    key = Ed25519PrivateKey.generate()
    priv = os.path.join(tmp, 'key.pem')
    pub = os.path.join(tmp, 'key.pub.pem')
    open(priv, 'wb').write(key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption()))
    open(pub, 'wb').write(key.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))

    rec = os.path.join(tmp, 'receipt.json')
    published = os.path.join(os.environ.get('ORB_REPORT_DIR') or ROOT, 'uc30_receipt.json')
    keep = open(published, 'rb').read() if os.path.exists(published) else None
    run('--receipt')                                   # writes ROOT/uc30_receipt.json
    data = open(published, encoding='utf-8').read()
    open(rec, 'w', encoding='utf-8').write(data)
    if keep is not None:                               # a demonstration must not rewrite what we publish
        open(published, 'wb').write(keep)

    checks = []
    r = run('--sign-receipt', rec, priv)
    checks.append(('sign', r.returncode == 0))
    r = run('--verify-receipt', rec, pub)
    checks.append(('a real signature verifies', r.returncode == 0))

    d = json.load(open(rec, encoding='utf-8'))
    d['verdicts_digest'] = '0' * 64
    bad = os.path.join(tmp, 'altered.json')
    json.dump(d, open(bad, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    r = run('--verify-receipt', bad, pub)
    checks.append(('editing a signed field is caught', r.returncode != 0))

    # Replay needs no key at all: it re-runs the suite and compares four bindings.
    r = run('--replay', rec)
    checks.append(('a receipt replays against this suite', r.returncode == 0))
    r = run('--replay', bad)
    checks.append(('a receipt whose digest does not match is not replayable', r.returncode != 0))

    d = json.load(open(rec, encoding='utf-8'))
    d['note'] = d['note'] + ' (commentary is not covered by the signature)'
    note = os.path.join(tmp, 'note.json')
    json.dump(d, open(note, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    r = run('--verify-receipt', note, pub)
    checks.append(('editing commentary does not break it', r.returncode == 0))

    other = Ed25519PrivateKey.generate()
    wrong = os.path.join(tmp, 'wrong.pub')
    open(wrong, 'wb').write(other.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
    r = run('--verify-receipt', rec, wrong)
    checks.append(('the wrong public key is refused', r.returncode != 0))

    # Envelope cases the 2026 portable-checked-result drafts care about: a receipt that
    # names another build, a receipt that names no build, and a receipt whose signature
    # is byte-altered. The first two are refused before the signature is even looked at.
    d = json.load(open(rec, encoding='utf-8'))
    d['checker'] = dict(d['checker'], sha256='0' * 64)
    foreign = os.path.join(tmp, 'foreign.json')
    json.dump(d, open(foreign, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    run('--sign-receipt', foreign, priv)               # validly re-signed, still the wrong build
    r = run('--verify-receipt', foreign, pub)
    checks.append(('a receipt from another checker build is refused', r.returncode != 0))
    checks.append(('...and the reason names a digest mismatch', 'checker digest mismatch' in r.stdout))

    d = json.load(open(rec, encoding='utf-8'))
    d.pop('checker')
    naked = os.path.join(tmp, 'naked.json')
    json.dump(d, open(naked, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    r = run('--verify-receipt', naked, pub)
    checks.append(('a receipt with no checker digest is refused', r.returncode != 0))

    d = json.load(open(rec, encoding='utf-8'))
    sig = d['signature']
    d['signature'] = sig[:-4] + ('AAAA' if sig[-4:] != 'AAAA' else 'BBBB')
    d['signed'] = True
    envelope = os.path.join(tmp, 'envelope.json')
    json.dump(d, open(envelope, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    r = run('--verify-receipt', envelope, pub)
    checks.append(('altered signature bytes are refused', r.returncode != 0))

    ok = all(v for _, v in checks)
    for name, v in checks:
        print('%-42s %s' % (name, 'ok' if v else 'FAILED'))
    print('%d/%d receipt signature checks' % (sum(1 for _, v in checks if v), len(checks)))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
