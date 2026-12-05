"""Recompute the inputs root a second way, without importing the checker.

The receipt says "computed from these bytes" and gives one sha256. If the only
program that can recompute that number is the same program that wrote it, the
number is a claim about itself. This file re-derives it with nothing but
hashlib and os.listdir, and compares -- the way `sha256sum fixtures/* | sort`
would, which is why the receipt spells out that line format.

  python uc30/tools/inputs_root.py            # print the root and what it covers
  python uc30/tools/inputs_root.py --check    # exit 1 unless it equals the receipt
  python uc30/tools/inputs_root.py --selftest # five changes it must notice
"""

import hashlib
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
UC30 = os.path.dirname(HERE)
FX = os.path.join(UC30, 'fixtures')


def receipt_path():
    """The published receipt if there is one, so --check judges what was committed.

    A run in CI writes its receipt to a temporary directory; the question here is
    whether the receipt in the tree still describes the fixtures in the tree.
    """
    tracked = os.path.join(UC30, 'uc30_receipt.json')
    if os.path.exists(tracked):
        return tracked
    return os.path.join(os.environ.get('ORB_REPORT_DIR') or UC30, 'uc30_receipt.json')


def root(directory):
    """(hex, count) over '<sha256>  <name>' lines, sorted by name, joined by newlines."""
    lines = []
    for name in sorted(os.listdir(directory)):
        p = os.path.join(directory, name)
        if os.path.isfile(p):
            lines.append('%s  %s' % (hashlib.sha256(open(p, 'rb').read()).hexdigest(), name))
    return hashlib.sha256('\n'.join(lines).encode('utf-8')).hexdigest(), len(lines)


def main(argv):
    if '--selftest' in argv:
        tmp = tempfile.mkdtemp(prefix='inputs-root-')
        base, n = root(FX)
        cases = []

        def copy():
            d = tempfile.mkdtemp(dir=tmp)
            for name in os.listdir(FX):
                src = os.path.join(FX, name)
                if os.path.isfile(src):
                    shutil.copy2(src, os.path.join(d, name))
            return d

        cases.append(('same bytes, same root', root(FX), (base, n)))
        d = copy()
        victim = os.path.join(d, sorted(os.listdir(d))[0])
        b = bytearray(open(victim, 'rb').read())
        b[-1] = b[-1] ^ 0x01
        open(victim, 'wb').write(bytes(b))
        cases.append(('last byte of the first file flipped', root(d)[0] != base, True))
        d = copy()
        os.remove(os.path.join(d, sorted(os.listdir(d))[-1]))
        cases.append(('last file removed', root(d)[0] != base, True))
        d = copy()
        open(os.path.join(d, 'zzz.json'), 'w', encoding='utf-8').write('{}')
        r2 = root(d)
        cases.append(('a file added, count moves with it', (r2[0] != base and r2[1] == n + 1), True))
        d = copy()
        first = sorted(os.listdir(d))[0]
        os.rename(os.path.join(d, first), os.path.join(d, 'zz_' + first))
        cases.append(('a rename, bytes unchanged', root(d)[0] != base, True))

        good = 0
        for name, got, want in cases:
            if got == want:
                good += 1
            else:
                print('   FAIL %-40s expected %s, got %s' % (name, want, got))
        print('inputs root self-test %d/%d' % (good, len(cases)))
        return 0 if good == len(cases) else 1

    here, n = root(FX)
    rp = receipt_path()
    print(json.dumps({'root': here, 'files': n,
                      'how': "sha256 over '<sha256>  <name>' lines sorted by name",
                      'receipt': rp}, indent=1))
    if '--check' not in argv:
        return 0
    if not os.path.exists(rp):
        print('no receipt at %s: nothing to compare (this is not a pass)' % rp)
        return 2
    rec = json.load(open(rp, encoding='utf-8'))
    claimed = ((rec.get('policy') or {}).get('inputs') or {})
    same = claimed.get('tree_sha256') == here and claimed.get('count') == n
    print('receipt claims %s over %s files; recomputed %s over %s files; %s'
          % ((claimed.get('tree_sha256') or '-')[:16], claimed.get('count'),
             here[:16], n, 'same' if same else 'DIFFERENT'))
    return 0 if same else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))