"""Which reason codes has a fixture ever reached?

The checker defines thirty-seven reason codes. A code no fixture reaches is a rule nobody has run:
it can be renamed, inverted or deleted and every check stays green, because nothing walks into it.
That is not a hypothetical -- the first run of this tool found eighteen such codes out of thirty-seven,
slightly under half of the rule set.

This does not fix that. It makes it countable and refuses to let the number fall quietly.

  python uc30/tools/code_reach.py --write      # record the current reach in fixtures/reason-coverage.json
  python uc30/tools/code_reach.py --check      # exit 1 if a code that was reached no longer is
  python uc30/tools/code_reach.py --strict     # exit 3 while any code has no fixture (the goal, not the state)
  python uc30/tools/code_reach.py --selftest   # four ways the count can lie

A code that becomes reachable is printed as news, not as a pass: the file has to be rewritten in a
commit that says which fixture did it.
"""

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
UC30 = os.path.dirname(HERE)
CHECKER = os.path.join(UC30, 'check_uc30.py')
EXPECTED = os.path.join(UC30, 'fixtures', 'EXPECTED.json')
BASELINE = os.path.join(UC30, 'fixtures', 'reason-coverage.json')

CODE_RE = re.compile(r"\('(?:fail|ne)',\s*'([A-Z][A-Z0-9_]+)'")


def defined(src=None):
    src = src if src is not None else open(CHECKER, encoding='utf-8').read()
    return sorted(set(CODE_RE.findall(src)))


def exercised(exp=None):
    exp = exp if exp is not None else json.load(open(EXPECTED, encoding='utf-8'))['expected']
    return sorted({e['reason'] for e in exp if e.get('reason')})


def build():
    d, u = defined(), exercised()
    return {'codes': len(d), 'exercised': len(u),
            'unexercised': [c for c in d if c not in u],
            'note': 'A code here with no fixture is a rule no test has walked into. '
                    'Rewriting fixtures/reason-coverage.json is part of the change that adds the fixture.'}


def compare(old, new):
    """Report what moved; return problems that must fail the check."""
    problems, news = [], []
    lost = [c for c in old['unexercised'] if c not in new['unexercised']]
    gained = [c for c in new['unexercised'] if c not in old['unexercised']]
    if gained:
        problems.append('a code lost its only fixture: %s' % ', '.join(gained))
    if lost:
        news.append('newly reached: %s (rewrite the baseline)' % ', '.join(lost))
    if new['codes'] < old['codes']:
        problems.append('the code set shrank from %d to %d without the baseline being rewritten'
                        % (old['codes'], new['codes']))
    return problems, news


def selftest():
    base = {'codes': 3, 'exercised': 2, 'unexercised': ['C']}
    checks = {}
    checks['an unchanged run is quiet'] = compare(base, dict(base)) == ([], [])
    p, n = compare(base, {'codes': 3, 'exercised': 3, 'unexercised': []})
    checks['a newly reached code is news, not a failure'] = (not p) and bool(n)
    p, n = compare(base, {'codes': 3, 'exercised': 1, 'unexercised': ['B', 'C']})
    checks['a code losing its fixture fails'] = any('lost its only fixture' in x for x in p)
    p, n = compare(base, {'codes': 2, 'exercised': 2, 'unexercised': ['C']})
    checks['a shrunken code set fails too'] = any('shrank' in x for x in p)
    for name, ok in checks.items():
        print('  %s %s' % ('ok  ' if ok else 'FAIL', name))
    print('code-reach self-test %d/%d' % (sum(1 for v in checks.values() if v), len(checks)))
    return 0 if all(checks.values()) else 1


def main(argv):
    if '--selftest' in argv:
        return selftest()
    new = build()
    if '--write' in argv:
        json.dump(new, open(BASELINE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        open(BASELINE, 'a', encoding='utf-8').write('\n')
        print('wrote baseline: %d of %d codes exercised, %d without a fixture'
              % (new['exercised'], new['codes'], len(new['unexercised'])))
        return 0
    if not os.path.exists(BASELINE):
        print('no baseline at %s; run --write in a commit that explains it' % BASELINE)
        return 1
    old = json.load(open(BASELINE, encoding='utf-8'))
    problems, news = compare(old, new)
    for x in news:
        print('  NEWS ' + x)
    for x in problems:
        print('  BROKEN ' + x)
    print('%d of %d reason codes have at least one fixture; %d do not'
          % (new['exercised'], new['codes'], len(new['unexercised'])))
    if '--strict' in argv and new['unexercised']:
        print('  (strict) unreached: ' + ', '.join(new['unexercised']))
        return 3
    if '--check' in argv:
        return 1 if problems else 0
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))