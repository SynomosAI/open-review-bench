"""Tie every expectation to the line of checker code that produces it.

EXPECTED.json says what each fixture should be judged. For most of its history that
sentence rested on the author's word: nothing connected it to the checker, so a rule
could be rewritten and the expectation would keep saying the old thing while still
passing, because it was compared against the checker's answer rather than against a
stated rule. A suite that agrees with itself is not evidence of anything.

This binds each row to one line: the line where the checker returns that reason code.
The binding is a line number and a hash of that line's text, so:

  * a rule that moves, or is rewritten, breaks the binding and the check says so;
  * a reason code that no longer exists breaks the binding;
  * a PASS row points at `def check(` -- honest about being the absence of a rule,
    not a rule of its own.

What this proves: each expectation is an expectation about a specific piece of code,
and the two have not drifted apart. What it does not prove: that the judgement is
right, or that the rule matches any standard outside this repository. That gap is
stated in docs/expect-basis.md and is not closed here.

  python uc30/tools/expect_basis.py --write    # fill in basis for every row
  python uc30/tools/expect_basis.py --check    # exit 1 on any broken binding
  python uc30/tools/expect_basis.py --selftest # four ways a binding must break
"""

import hashlib
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
UC30 = os.path.dirname(HERE)
CHECKER = os.path.join(UC30, 'check_uc30.py')
EXPECTED = os.path.join(UC30, 'fixtures', 'EXPECTED.json')
CHECKER_REL = 'uc30/check_uc30.py'


def lines():
    return open(CHECKER, encoding='utf-8').read().splitlines()


def line_hash(text):
    return hashlib.sha256(text.strip().encode('utf-8')).hexdigest()


def rule_line(code, rows=None):
    """1-based number of the first line that returns this reason code, or 0."""
    rows = rows if rows is not None else lines()
    needle = "'%s'" % code
    for i, line in enumerate(rows, 1):
        if needle in line and ("'fail'" in line or "'ne'" in line):
            return i
    return 0


def pass_line(rows=None):
    rows = rows if rows is not None else lines()
    for i, line in enumerate(rows, 1):
        if line.startswith('def check('):
            return i
    return 0


def basis_for(entry, rows=None):
    rows = rows if rows is not None else lines()
    rule = entry.get('reason') or 'PASS'
    n = rule_line(rule, rows) if rule != 'PASS' else pass_line(rows)
    if not n:
        return None
    return {'rule': rule, 'at': '%s:%d' % (CHECKER_REL, n),
            'line_sha256': line_hash(rows[n - 1])[:16]}


def problems(exp, rows=None):
    rows = rows if rows is not None else lines()
    out = []
    cases = [e['case'] for e in exp['expected']]
    if len(cases) != len(set(cases)):
        out.append('a case appears more than once')
    for e in exp['expected']:
        case = e.get('case', '?')
        b = e.get('basis')
        if not isinstance(b, dict):
            out.append('%s: no basis' % case)
            continue
        want = e.get('reason') or 'PASS'
        if b.get('rule') != want:
            out.append('%s: basis.rule is %r but the row expects %r'
                       % (case, b.get('rule'), want))
            continue
        at = str(b.get('at') or '')
        if ':' not in at or not at.rsplit(':', 1)[1].isdigit():
            out.append('%s: basis.at is not file:line' % case)
            continue
        f, n = at.rsplit(':', 1)
        n = int(n)
        if f != CHECKER_REL:
            out.append('%s: basis points at %s, not the checker' % (case, f))
            continue
        if n < 1 or n > len(rows):
            out.append('%s: basis.at line %d is outside the file (%d lines)'
                       % (case, n, len(rows)))
            continue
        text = rows[n - 1]
        if want == 'PASS':
            if not text.startswith('def check('):
                out.append('%s: a PASS row must point at def check(, found %r'
                           % (case, text.strip()[:40]))
        else:
            if ("'%s'" % want) not in text or ("'fail'" not in text and "'ne'" not in text):
                out.append('%s: line %d no longer returns %s' % (case, n, want))
        if b.get('line_sha256') != line_hash(text)[:16]:
            out.append('%s: the line at %d changed since the binding was written' % (case, n))
    return out


def load():
    return json.load(open(EXPECTED, encoding='utf-8'))


def save(exp):
    json.dump(exp, open(EXPECTED, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    open(EXPECTED, 'a', encoding='utf-8').write('\n')


def selftest():
    tmp = tempfile.mkdtemp(prefix='expect-basis-')
    base = {'expected': [
        {'case': 'a', 'verdict': 'FAIL', 'reason': 'ORDER'},
        {'case': 'b', 'verdict': 'PASS', 'reason': None},
    ]}
    rows = lines()
    for e in base['expected']:
        e['basis'] = basis_for(e, rows)
    checks = {}
    checks['a row written from the checker passes'] = (not problems(base, rows)
                                                      and base['expected'][0]['basis'] is not None)

    bad = json.loads(json.dumps(base))
    bad['expected'][0]['basis']['rule'] = 'PASS'
    checks['a rule that disagrees with the row is caught'] = any(
        'basis.rule' in b for b in problems(bad, rows))

    bad = json.loads(json.dumps(base))
    bad['expected'][0]['basis']['at'] = '%s:%d' % (CHECKER_REL, len(rows) + 50)
    checks['a line outside the file is caught'] = any(
        'outside the file' in b for b in problems(bad, rows))

    bad = json.loads(json.dumps(base))
    bad['expected'][0]['basis']['line_sha256'] = '0' * 16
    checks['an edited line is caught'] = any(
        'changed since the binding' in b for b in problems(bad, rows))

    bad = json.loads(json.dumps(base))
    del bad['expected'][1]['basis']
    checks['a row with no basis is caught'] = any('no basis' in b for b in problems(bad, rows))

    for name, ok in checks.items():
        print('  %s %s' % ('ok  ' if ok else 'FAIL', name))
    print('expect-basis self-test %d/%d' % (sum(1 for v in checks.values() if v), len(checks)))
    return 0 if all(checks.values()) else 1


def main(argv):
    if '--selftest' in argv:
        return selftest()
    if '--write' in argv:
        exp = load()
        rows = lines()
        missing = []
        for e in exp['expected']:
            b = basis_for(e, rows)
            if b is None:
                missing.append(e['case'])
            else:
                e['basis'] = b
        save(exp)
        print('wrote basis for %d rows, %d unbound' % (len(exp['expected']) - len(missing), len(missing)))
        if missing:
            print('unbound:', ', '.join(missing))
            return 1
        return 0
    if '--check' in argv:
        bad = problems(load())
        for b in bad:
            print('  BROKEN ' + b)
        print('%d of %d rows bound to a line of the checker'
              % (len(load()['expected']) - len({b.split(':')[0] for b in bad}),
                 len(load()['expected'])))
        return 1 if bad else 0
    print(__doc__)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))