# -*- coding: utf-8 -*-
"""Check a packet built by tools/outward_packet.py, then run every check in it.

    python tools/verify_packet.py dist/uc30-packet-XXXXXXXX.zip

Exit 0 means: the manifest recomputes to the root the packet carries, and the
judge, fixtures, battery, reason-code coverage, tree head, metamorphic relations,
consistency proofs, and the replay of the receipt against the checker inside this
packet all behave as claimed -- on this machine, from files that were not taken on
trust from the sender.

The last two checks are the ones a recipient can settle without trusting anyone:
the receipt must name the checker bytes in this zip (so the receipt cannot
describe a different program), and re-running the suite must reproduce the
receipt's verdicts digest (so the receipt cannot describe a different result).

The last line is a canonical receipt. It is what a stranger pastes back. It is
not a signature, and this script cannot know whether the person running it is
independent; that part is not something a program can supply.
"""
import hashlib, json, os, subprocess, sys, tempfile, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))


def sha(b):
    return hashlib.sha256(b).hexdigest()


def leaf(path, digest):
    return sha(b'\x00' + (path + ':' + digest).encode('utf-8'))


def node(a, b):
    return sha(b'\x01' + bytes.fromhex(a) + bytes.fromhex(b))


def merkle(hs):
    if not hs:
        return sha(b'')
    if len(hs) == 1:
        return hs[0]
    k = 1
    while k * 2 < len(hs):
        k *= 2
    return node(merkle(hs[:k]), merkle(hs[k:]))


CHECKS = [
    ('judge self-test', ['uc30/check_uc30.py', '--self-test']),
    ('contract battery', ['uc30/tools/contract_battery.py']),
    ('reason-code coverage', ['uc30/tools/code_coverage.py', '--check']),
    ('signed tree head', ['uc30/tools/sth_sign.py', '--selfcheck']),
    ('metamorphic relations', ['uc30/tools/metamorphic.py']),
    ('consistency proofs', ['uc30/tools/consistency_selfcheck.py']),
    # The receipt in this zip must describe this zip's checker and this zip's result.
    # A stranger needs no key for either: both are recomputed from the files they hold.
    ('receipt replays here', ['uc30/check_uc30.py', '--replay', 'uc30/uc30_receipt.json']),
]


def main(path):
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        man = json.loads(z.read('MANIFEST.json').decode('utf-8'))
        d = tempfile.mkdtemp()
        z.extractall(d)
    bad = []
    for rel, digest in man['files'].items():
        p = os.path.join(d, rel)
        if not os.path.isfile(p) or sha(open(p, 'rb').read()) != digest:
            bad.append(rel)
    root = merkle([leaf(k, man['files'][k]) for k in sorted(man['files'])])
    print('files %d, manifest root %s' % (len(man['files']), 'matches' if root == man['root'] else 'MISMATCH'))
    if bad:
        print('altered or missing:', ', '.join(bad[:5]))
        return 1
    if root != man['root']:
        return 1

    results = {}
    for label, cmd in CHECKS:
        r = subprocess.run([sys.executable] + [os.path.join(d, cmd[0])] + cmd[1:],
                           cwd=d, capture_output=True, text=True, encoding="utf-8", errors="replace")
        results[label] = r.returncode == 0
        print('%-24s %s' % (label, 'ok' if results[label] else 'FAILED'))
        if not results[label]:
            print((r.stdout + r.stderr).strip()[-400:])

    ok = all(results.values())
    receipt = {'packet_root': 'sha256:' + man['root'], 'checks': results,
               'verdict': 'PASS' if ok else 'FAIL',
               'note': 'unsigned, single operator: a stranger running this turns it into independent evidence'}
    print('\n' + json.dumps(receipt, sort_keys=True))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
