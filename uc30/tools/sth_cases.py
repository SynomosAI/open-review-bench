"""The two tree-head codes that need a key: prove they are reachable, and that they refuse.

STH_INVALID and STH_KEY_ID_MISMATCH sit behind `--sth-key`. With no key the judge takes the
STH_UNVERIFIABLE branch by design, which is why no fixture ever reached them: a fixture would have to
ship a key we generated and then trusted, and a reader cannot check a key we both made and believe.

This tool closes that the honest way: it generates a throwaway key in a temporary directory, signs a
head over a real fixture, and then asks the same judge four questions --

  * a correctly signed head over the right tree            -> PASS
  * the same head with one signature character changed     -> STH_INVALID
  * a valid signature whose key_id names another key        -> STH_KEY_ID_MISMATCH
  * no trusted key at all                                   -> STH_UNVERIFIABLE

The key never leaves the temporary directory and is not committed. What is committed is the claim that
these four answers were produced, and the tool that produces them, so anyone can run it again.

  python uc30/tools/sth_cases.py             # run, print json
  python uc30/tools/sth_cases.py --write     # also record reach in fixtures/reason-coverage-key.json
"""

import json
import os
import sys
import tempfile
import time
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
UC30 = os.path.dirname(HERE)
sys.path.insert(0, HERE)

spec = importlib.util.spec_from_file_location('ck', os.path.join(UC30, 'check_uc30.py'))
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)

spec2 = importlib.util.spec_from_file_location('ss', os.path.join(HERE, 'sth_sign.py'))
SS = importlib.util.module_from_spec(spec2)
spec2.loader.exec_module(SS)

FIXTURE = os.path.join(UC30, 'fixtures', 'fx_authorized.json')
RECORD = os.path.join(UC30, 'fixtures', 'reason-coverage-key.json')


def make_key(dirp):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives.serialization import (Encoding, PublicFormat,
                                                             PrivateFormat, NoEncryption)
    k = Ed25519PrivateKey.generate()
    kp = os.path.join(dirp, 'k.pem')
    pp = os.path.join(dirp, 'k.pub.pem')
    open(kp, 'wb').write(k.private_bytes(Encoding.PEM, PrivateFormat.PKCS8, NoEncryption()))
    open(pp, 'wb').write(k.public_key().public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo))
    return kp, pp


def doc_with(sth):
    d = json.load(open(FIXTURE, encoding='utf-8'))
    d['batch']['prev'] = {'size': len(d['batch']['leaves']),
                          'root': d['batch']['root'], 'proof': [], 'sth': sth}
    return d


def verdict(doc):
    v, r, _ = C.check(doc)
    return v, r


def run():
    dirp = tempfile.mkdtemp(prefix='sth-cases-')
    kp, pp = make_key(dirp)
    d0 = json.load(open(FIXTURE, encoding='utf-8'))
    head = {'tree_size': len(d0['batch']['leaves']),
            'root': d0['batch']['root'][7:],
            'timestamp': int(time.time() * 1000)}
    good = SS.sign(head, kp)

    cases = []

    def ask(label, sth, key_pem, expect):
        C.STH_KEY = key_pem
        v, r = verdict(doc_with(sth))
        cases.append({'case': label, 'verdict': v, 'reason': r, 'expected': expect,
                      'ok': (v, r) == expect})

    ask('signed head over the right tree', good, open(pp, 'rb').read(), ('PASS', None))

    sig = good['signature']
    bad = dict(good)
    bad['signature'] = ('0' if sig[0] != '0' else '1') + sig[1:]
    ask('one signature character changed', bad, open(pp, 'rb').read(),
        ('FAIL', 'STH_INVALID'))

    other = dict(good)
    other['key_id'] = 'f' * 64
    ask('valid signature under another key_id', other, open(pp, 'rb').read(),
        ('FAIL', 'STH_KEY_ID_MISMATCH'))

    ask('no trusted key supplied', good, None, ('NOT EVALUABLE', 'STH_UNVERIFIABLE'))

    C.STH_KEY = None
    return cases


def main(argv):
    cases = run()
    ok = all(c['ok'] for c in cases)
    reach = {'codes': ['STH_INVALID', 'STH_KEY_ID_MISMATCH', 'STH_UNVERIFIABLE'],
             'by': 'uc30/tools/sth_cases.py',
             'how': 'a throwaway Ed25519 key generated in a temporary directory; the key is not committed',
             'note': 'these codes need --sth-key; without one the judge takes STH_UNVERIFIABLE by design'}
    if '--write' in argv and ok:
        json.dump(reach, open(RECORD, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        open(RECORD, 'a', encoding='utf-8').write('\n')
    print(json.dumps({'ok': ok, 'cases': cases, 'reach': reach}, ensure_ascii=False, indent=1))
    for c in cases:
        print('  %s %-40s %s/%s' % ('ok  ' if c['ok'] else 'FAIL', c['case'],
                                    c['verdict'], c['reason']))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))