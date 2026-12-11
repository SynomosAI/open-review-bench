# -*- coding: utf-8 -*-
"""One command that runs everything a recipient needs, and prints one receipt line.

    python uc30/run.py                 # the checks in this directory
    python uc30/run.py <packet.zip>    # also verify a packet, as a stranger would

Every check's exit code is the verdict: 0 is pass. Nothing here reads a stored result and
calls it a run -- the JSON files it quotes are rewritten by this very invocation, so an
edited number would show up as a mismatch or as a failing check. The last line is the
receipt described in SCOPE.md; it is what a reader pastes back.
"""
import json, os, platform, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY = sys.executable

CHECKS = [
    ('self_test', [os.path.join(HERE, 'check_uc30.py'), '--self-test']),
    ('battery', [os.path.join(HERE, 'tools', 'contract_battery.py')]),
    ('coverage', [os.path.join(HERE, 'tools', 'code_coverage.py'), '--check']),
    ('sth', [os.path.join(HERE, 'tools', 'sth_sign.py'), '--selfcheck']),
    ('meta', [os.path.join(HERE, 'tools', 'metamorphic.py')]),
    ('consistency', [os.path.join(HERE, 'tools', 'consistency_selfcheck.py')]),
    ('replay', [os.path.join(HERE, 'check_uc30.py'), '--replay', os.path.join(HERE, 'uc30_receipt.json')]),
    ('signing', [os.path.join(HERE, 'tools', 'receipt_selfcheck.py')]),
]


def run(args):
    p = subprocess.run([PY] + args, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors='replace')
    return p.returncode, (p.stdout or '') + (p.stderr or '')


def commit():
    try:
        out = subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=ROOT,
                             capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
        return out.stdout.strip() if out.returncode == 0 else 'nogit'
    except Exception:
        return 'nogit'


def js(name):
    try:
        return json.load(open(os.path.join(HERE, 'tools', name), encoding='utf-8'))
    except Exception:
        return {}


def ratio(text, pattern):
    m = re.search(pattern, text)
    return '%s/%s' % (m.group(1), m.group(2)) if m else '-/-'


def main():
    try:
        import cryptography  # noqa: F401
    except ImportError:
        print('receipt v1 host=%s-%s python=%s commit=%s defects=1 result=FAIL'
              % (platform.system().lower(), platform.machine().lower(),
                 platform.python_version(), commit()))
        print('# missing dependency: cryptography. The battery and the tree-head '
              'selfcheck sign with Ed25519. Install: python -m pip install -r '
              'uc30/requirements.txt', file=sys.stderr)
        return 1
    codes, out = {}, {}
    for name, args in CHECKS:
        codes[name], out[name] = run(args)

    packet = 'skipped'
    if len(sys.argv) > 1:
        if not os.path.isfile(sys.argv[1]):
            print('packet=failed: no such file: %s' % sys.argv[1], file=sys.stderr)
            codes['packet'] = 2
            out['packet'] = ''
            packet = 'failed(no-such-file)'
        else:
            codes['packet'], out['packet'] = run([os.path.join(HERE, 'tools', 'verify_packet.py'), sys.argv[1]])
            packet = 'verified' if codes['packet'] == 0 else 'failed'

    b = js('contract_battery.json')
    c = js('code_coverage.json')
    m = js('metamorphic.json')

    defects = sum(1 for v in codes.values() if v != 0)
    signing = 'skip(cryptography)' if out.get('signing', '').startswith('SKIP') else 'ok'
    n_open = (len(b.get('cases', [])) - b.get('must_refuse', 0) - b.get('must_pass', 0)
              if isinstance(b.get('cases'), list) else '-')
    fields = [
        ('host', '%s-%s' % (platform.system().lower(), platform.machine().lower())),
        ('python', platform.python_version()),
        ('commit', commit()),
        ('self_test', ratio(out['self_test'], r'(\d+)/(\d+) as expected')),
        ('battery', '%s/%s+%s/%s+%sopen' % (b.get('refused', '-'), b.get('must_refuse', '-'),
                                            b.get('pass_kept', '-'), b.get('must_pass', '-'), n_open)),
        ('coverage', '%d/%d' % (len(c.get('seen') or []), len(c.get('defined') or []))),
        ('sth', ratio(out['sth'], r'(\d+)/(\d+) tree-head')),
        ('meta', '%d/%d' % (len(m.get('relations') or []), len(m.get('violations') or []))),
        ('consistency', 'ok' if codes['consistency'] == 0 else 'fail'),
        ('replay', 'true' if codes['replay'] == 0 else 'false'),
        ('signing', signing),
        ('packet', packet),
        ('defects', defects),
        ('result', 'PASS' if defects == 0 else 'FAIL'),
    ]
    print('receipt v1 ' + ' '.join('%s=%s' % kv for kv in fields))
    for name, code in codes.items():
        if code != 0:
            print('# %s failed with exit %d; last lines:' % (name, code), file=sys.stderr)
            print('\n'.join(out[name].strip().splitlines()[-4:]), file=sys.stderr)
    return 0 if defects == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
