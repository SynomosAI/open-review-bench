# -*- coding: utf-8 -*-
"""Which reason codes can this suite actually produce?

A checker that defines a code but no case can reach it has a vocabulary larger
than its evidence: the code is either dead or untested, and either way a reader
cannot tell which. This walks the codes out of the source, then asks the fixtures
and the contract battery which ones they have produced.

    python tools/code_coverage.py          # report
    python tools/code_coverage.py --check  # exit 1 if any code is unreachable
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'check_uc30.py')

CODE_RE = re.compile(r"'([A-Z][A-Z0-9_]{4,})'")

# Codes that are not verdict reasons and must not be counted as one.
# ORB_REPORT_DIR is the environment variable a run reads to write its reports
# outside the tree; the pattern above picks up any quoted upper-case name, and
# an environment variable is not a reason code.
NOT_A_REASON = {'UTF_8', 'SHA_256', 'ORB_REPORT_DIR'}


def main(argv):
    text = open(SRC, encoding='utf-8').read()
    defined = sorted({m.group(1) for m in CODE_RE.finditer(text)} - NOT_A_REASON)

    seen = {}
    rep = os.path.join(ROOT, 'uc30_report.json')
    if os.path.exists(rep):
        for r in json.load(open(rep, encoding='utf-8'))['records']:
            for k, v in r['fields'].items():
                if v.get('code'):
                    seen.setdefault(v['code'], set()).add(r['case'])
            if r.get('reason'):
                seen.setdefault(r['reason'], set()).add(r['case'] + ' (verdict)')
    bat = os.path.join(HERE, 'contract_battery.json')
    if os.path.exists(bat):
        for c in json.load(open(bat, encoding='utf-8'))['cases']:
            if c.get('reason'):
                seen.setdefault(c['reason'], set()).add(c['case'])

    dead = [c for c in defined if c not in seen]
    print('reason codes defined %d, reached %d, unreachable %d'
          % (len(defined), len(defined) - len(dead), len(dead)))
    for c in defined:
        who = sorted(seen.get(c, []))
        print('  %-38s %2d  %s' % (c, len(who), ', '.join(who[:2]) + (' …' if len(who) > 2 else '')))
    if dead:
        print('\nunreachable:', ', '.join(dead))

    out = os.path.join(os.environ.get('ORB_REPORT_DIR') or HERE, 'code_coverage.json')
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    json.dump({'defined': defined, 'seen': {k: sorted(v) for k, v in seen.items()},
               'unreachable': dead},
              open(out, 'w', encoding='utf-8'), indent=1)
    return 1 if ('--check' in argv and dead) else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
