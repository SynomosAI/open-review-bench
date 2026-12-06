"""Does the judge refuse garbage, or does it fall over?

The plan asks it plainly: are invalid and boundary inputs rejected, and are exceptions refused rather than
thrown. Before this tool the answer was no for 31 of 330 field substitutions -- a proof written as a string,
a null where a list belonged -- each escaping as TypeError or ValueError. A judge that raises has not
refused the record; it has stopped, and a caller that catches nothing gets a traceback instead of a verdict.

Everything here is deterministic: a fixed seed, a fixed list of junk carriers, and every field path in one
real record replaced by each of six wrong values. Two runs over the same commit produce the same counts.

  python uc30/tools/robust.py            # run, print counts, exit 1 on any escape
  python uc30/tools/robust.py --selftest

What a clean run means: every one of these inputs produced PASS, FAIL or NOT EVALUABLE with a reason from
the checker's own set. What it does not mean: that the verdict was the right one. A proof that is a string
and one that is a wrong hash can both land on STRUCTURE_INVALID; only the first is a type error, and this
tool cannot tell you which of the two the boundary should have caught.
"""

import copy
import importlib.util
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
UC30 = os.path.dirname(HERE)
BASE = os.path.join(UC30, 'fixtures', 'fx_authorized.json')

spec = importlib.util.spec_from_file_location('ck', os.path.join(UC30, 'check_uc30.py'))
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)

spec2 = importlib.util.spec_from_file_location('cr', os.path.join(HERE, 'code_reach.py'))
CR = importlib.util.module_from_spec(spec2)
spec2.loader.exec_module(CR)


def junk():
    return [None, {}, [], 'x', 3, {'batch': None}, {'batch': {}}, {'batch': []},
            {'batch': {'leaves': 'x'}}, {'batch': {'leaves': [None]}},
            {'batch': {'leaves': [{}]}}, {'batch': {'leaves': [], 'root': 5}},
            {'evidence': [{}]}, {'evidence': 'x'}, {'lifecycle': 'x'},
            {'registry': []}, {'registry': {'members': None}},
            {'claims': [None]}, {'claims': [{'text': 5}]}, {'grant': []}, {'grant': {}},
            {'items': [{}]}, {'items': None}]


def paths(o, pre=()):
    if isinstance(o, dict):
        for k, v in o.items():
            yield pre + (k,)
            yield from paths(v, pre + (k,))
    elif isinstance(o, list) and o:
        yield pre + (0,)
        yield from paths(o[0], pre + (0,))


REPLACEMENTS = (None, 'x', 0, [], {}, True)


def mutations():
    base = json.load(open(BASE, encoding='utf-8'))
    out = []
    for p in sorted(paths(base)):
        for repl in REPLACEMENTS:
            d = copy.deepcopy(base)
            cur = d
            ok = True
            for k in p[:-1]:
                try:
                    cur = cur[k]
                except Exception:
                    ok = False
                    break
            if not ok:
                continue
            try:
                cur[p[-1]] = copy.deepcopy(repl)
            except Exception:
                continue
            out.append(('%s=%r' % ('.'.join(str(x) for x in p), repl), d))
    return out


def run(runner=None):
    """Return (cases, escapes, bad_verdicts)."""
    runner = runner or C.check
    codes = set(CR.defined())
    cases = [('junk:%d' % i, j) for i, j in enumerate(junk())] + mutations()
    escapes, bad = [], []
    for label, doc in cases:
        try:
            v, r, d = runner(copy.deepcopy(doc))
        except Exception as ex:
            escapes.append((label, type(ex).__name__ + ': ' + str(ex)[:80]))
            continue
        if v not in ('PASS', 'FAIL', 'NOT EVALUABLE') or (r is not None and r not in codes):
            bad.append((label, v, r))
    return cases, escapes, bad


def selftest():
    cases, escapes, bad = run()
    checks = {}
    checks['the input set is not empty'] = len(cases) > 300
    checks['a judge that raises is counted as an escape'] = len(run(lambda d: 1 / 0)[1]) == len(cases)
    checks['a verdict outside the four is counted'] = any(
        x[0] == 'junk:0' for x in run(lambda d: ('OK', None, ''))[2])
    checks['a reason outside the code set is counted'] = any(
        x[0] == 'junk:0' for x in run(lambda d: ('FAIL', 'MADE_UP', ''))[2])
    checks['the real judge escapes on nothing'] = not escapes
    for name, ok in checks.items():
        print('  %s %s' % ('ok  ' if ok else 'FAIL', name))
    print('robust self-test %d/%d' % (sum(checks.values()), len(checks)))
    return 0 if all(checks.values()) else 1


def main(argv):
    if '--selftest' in argv:
        return selftest()
    cases, escapes, bad = run()
    for label, msg in escapes[:10]:
        print('  ESCAPED %s -> %s' % (label, msg))
    for label, v, r in bad[:10]:
        print('  ODD %s -> %s/%s' % (label, v, r))
    print('%d inputs (%d junk carriers, %d field substitutions), %d escapes, %d verdicts outside the four'
          % (len(cases), len(junk()), len(cases) - len(junk()), len(escapes), len(bad)))
    return 1 if (escapes or bad) else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))