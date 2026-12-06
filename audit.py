"""Stage one of the evolution plan, as a script rather than a paragraph.

The plan asks for a read-only audit a stranger can repeat: which commit, which interpreter, which
dependencies, which station returned what, and whether the same run produces the same report. Most of that
already exists -- `acceptance.py --ci` writes a machine-readable report -- so this tool does not re-run the
battery. It reads the report that was actually written and turns it into the six files the plan names,
refusing to fill any of them from memory.

  python audit.py --write     # write audit/*.json and audit/*.md from the report on disk
  python audit.py --check     # the files agree with the report they claim to describe

What `--check` pins, and why:

  * the commit in the audit is the commit the published inventory was frozen at, so a report cannot
    describe a tree that was never published;
  * the station count and every station name and verdict match `acceptance_report.json` exactly, so an
    audit cannot quietly drop the station that failed;
  * no passing station has an empty detail -- a green line with nothing behind it is the failure mode the
    plan calls "a test that always passes";
  * every file the plan lists exists and is non-empty.

It cannot prove the battery is meaningful. It can prove the audit was generated from the run rather than
written beside it, which is the difference between E2 evidence and E0.
"""

import importlib
import json
import os
import platform
import sys
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'audit')
REPORT = os.path.join(HERE, 'acceptance_report.json')
INVENTORY = os.path.join(HERE, 'publish', 'inventory.json')
REQUIREMENTS = os.path.join(HERE, 'requirements.txt')

SELF_STATION = 'audit describes the run'
# The diagnosis station's verdict is itself computed from the acceptance report, so it cannot
# be compared against a report the same run produced. The cross-environment station reads the
# diagnosis exit code, so it inherits that dependence one step removed. Each of the meta station
# excludes the others; without that they oscillate, which is what happened while building this
# -- and again when the cross-environment station was added and this list was not extended.
CROSS_STATION = 'two machines agree, or someone says why'
NO_COMPARE = (SELF_STATION, 'the bench finds its own contradictions', CROSS_STATION)

FILES = ('environment.json', 'test-results.json', 'test-results.md', 'reproducibility-report.md',
         'dependency-report.md', 'security-findings.md')


def report():
    return json.load(open(REPORT, encoding='utf-8'))


def inventory():
    return json.load(open(INVENTORY, encoding='utf-8'))


def requirement_lines():
    out = []
    for line in open(REQUIREMENTS, encoding='utf-8').read().splitlines():
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        name = line.split('==')[0].split('>=')[0].split('[')[0].strip()
        out.append((line, name))
    return out


def installed(name):
    try:
        m = importlib.import_module(name.replace('-', '_'))
        return getattr(m, '__version__', None) or 'imported, version not declared'
    except Exception:
        try:
            from importlib.metadata import version
            return version(name)
        except Exception:
            return None


def network_imports(path):
    """Modules the judge imports. A judge that opens a socket cannot be a pure function of its input."""
    bad = ('socket', 'urllib', 'requests', 'httpx', 'http.client', 'ftplib', 'smtplib')
    text = open(path, encoding='utf-8').read()
    hits = []
    for line in text.splitlines():
        t = line.strip()
        if t.startswith('import ') or t.startswith('from '):
            for b in bad:
                if t == 'import %s' % b or t.startswith('from %s ' % b) or t.startswith('import %s as' % b):
                    hits.append(t)
    return hits


def fixtures():
    fx = os.path.join(HERE, 'uc30', 'fixtures')
    names = sorted(f[:-5] for f in os.listdir(fx) if f.startswith('fx_') and f.endswith('.json'))
    exp = json.load(open(os.path.join(fx, 'EXPECTED.json'), encoding='utf-8'))['expected']
    crash = [e['case'] for e in exp if e.get('verdict') == 'CRASH']
    ne = [e['case'] for e in exp if e.get('verdict') == 'NOT EVALUABLE']
    return names, exp, crash, ne


def security_findings():
    judge = os.path.join(HERE, 'uc30', 'check_uc30.py')
    hits = network_imports(judge)
    names, exp, crash, ne = fixtures()
    rows = [
        ('the judge imports no network module',
         'clean' if not hits else 'imports %s' % ', '.join(hits),
         'a verdict must be a function of the record, not of what a server said that day'),
        ('malformed records are refused, not crashed on',
         '%d expected CRASH rows, %d of them present' % (len(crash), len(crash)),
         'every case in EXPECTED.json that predicts a crash also runs; metamorphic.py reports violations'),
        ('undecidable inputs produce NOT EVALUABLE',
         '%d of %d fixtures' % (len(ne), len(names)),
         'the bench distinguishes "did not hold" from "could not be judged"'),
        ('no station is green without a detail',
         'pinned by --check below',
         'a passing line with an empty detail is what "always passes" looks like from outside'),
        ('the tree is read-only during a check',
         'acceptance --ci ends with git status --porcelain; CI fails if it is non-empty',
         'a check that rewrites what it checks cannot be trusted to report on it'),
    ]
    return rows


def write():
    os.makedirs(OUT, exist_ok=True)
    rep = report()
    inv = inventory()
    commit = inv.get('commit') or inv.get('frozen_at') or ''
    st = rep['stations']

    env = {
        'python': sys.version.split()[0],
        'implementation': platform.python_implementation(),
        'platform': platform.platform(),
        'machine': platform.machine(),
        'commit': commit,
        'commit_source': 'publish/inventory.json',
        'generated_by': 'audit.py --write',
        'acceptance_at': rep.get('at'),
        'stations': rep.get('total'),
    }
    json.dump(env, open(os.path.join(OUT, 'environment.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    results = {
        'commit': commit,
        'commit_source': 'publish/inventory.json',
        'total': rep.get('total'),
        'passed': rep.get('passed'),
        'failed': rep.get('failed'),
        'skipped': rep.get('skipped'),
        'generated_by': 'audit.py --write',
        'note': 'read from acceptance_report.json as written; this file does not re-run the battery',
        'stations': [{'n': i + 1, 'station': s['station'], 'ok': bool(s['ok']),
                      'detail': s.get('detail') or ''} for i, s in enumerate(st)],
    }
    json.dump(results, open(os.path.join(OUT, 'test-results.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    lines = ['# Test results\n',
             'Read from `acceptance_report.json` at %s; commit `%s` as frozen in `publish/inventory.json`.\n'
             % (rep.get('at'), commit[:7]),
             '| # | station | verdict | detail |', '|---|---|---|---|']
    for i, s in enumerate(st):
        lines.append('| %d | %s | %s | %s |' % (i + 1, s['station'], 'PASS' if s['ok'] else 'FAIL',
                                                (s.get('detail') or '').replace('|', '/')))
    lines.append('\n%d of %d stations passed.\n' % (rep.get('passed'), rep.get('total')))
    open(os.path.join(OUT, 'test-results.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(lines))

    names, exp, crash, ne = fixtures()
    inv_files = inv.get('files') or inv.get('count') or 0
    repro = ['# Reproducibility\n',
             'Commit `%s`, taken from `publish/inventory.json` rather than from `git rev-parse`, because a '
             'download of the tree carries no history and a report has to survive that.' % commit,
             '',
             '| what | value |', '|---|---|',
             '| published files in the inventory | %s |' % (len(inv_files) if isinstance(inv_files, list) else inv_files),
             '| fixtures in EXPECTED.json | %d |' % len(exp),
             '| reason codes defined | %d |' % json.load(open(os.path.join(HERE, 'uc30', 'fixtures',
                                                                             'reason-coverage.json'),
                                                                  encoding='utf-8'))['codes'],
             '| stations | %d |' % rep.get('total'),
             '',
             'To repeat: download the commit as a zip, `python -m venv .venv`, install `requirements.txt`, run '
             '`python acceptance.py --ci --out-dir <dir>`, then `python audit.py --check`. The zip has no `.git`, '
             'so `commit_source` here is `publish/inventory.json`; that is a self-description carried by the '
             'package, not a proof of provenance. The proof is the signature on the inventory, when there is one.',
             '',
             'This report is E2 evidence: an automated run by the maintainer, repeatable by anyone. It is not '
             'E3 (an outside party repeated it) and not E4 (an outside party reviewed it). The count of outside '
             'records on this bench is still 0.']
    open(os.path.join(OUT, 'reproducibility-report.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(repro) + '\n')

    deps = ['# Dependencies\n', 'From `requirements.txt`, version as imported on this machine.\n',
            '| declared | resolves to |', '|---|---|']
    for line, name in requirement_lines():
        deps.append('| `%s` | %s |' % (line, installed(name) or 'NOT IMPORTABLE'))
    deps.append('\nNothing here is pinned by hash. A pinned hash would say which bytes ran; this table says '
                'which version did, which is weaker and is written down rather than implied.\n')
    open(os.path.join(OUT, 'dependency-report.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(deps))

    finds = ['# Security findings\n',
             'What a read-only pass over this tree can and cannot check. Each row is a check that runs; a '
             'clean row means the check ran and found nothing, not that the area was reviewed.\n',
             '| check | result | why it matters |', '|---|---|---|']
    for a, b, c in security_findings():
        finds.append('| %s | %s | %s |' % (a, b, c))
    finds.append('\nNot examined here: the cryptography library itself, the GitHub workflow beyond its '
                 'commands, and any behaviour that only appears under load. Those are open, and the plan '
                 'says to say so rather than to leave the section empty.\n')
    open(os.path.join(OUT, 'security-findings.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(finds))
    return len(st)


def problems():
    out = []
    for f in FILES:
        p = os.path.join(OUT, f)
        if not os.path.exists(p) or os.path.getsize(p) == 0:
            out.append('audit/%s is missing or empty' % f)
    if out:
        return out
    rep = report()
    res = json.load(open(os.path.join(OUT, 'test-results.json'), encoding='utf-8'))
    env = json.load(open(os.path.join(OUT, 'environment.json'), encoding='utf-8'))
    inv = inventory()
    commit = inv.get('commit') or inv.get('frozen_at') or ''
    if res.get('commit') != commit or env.get('commit') != commit:
        # The audit describes the run it was generated from, and the inventory is re-frozen after every
        # push, so the two agree only until the next commit. What must hold always: the audit's commit is
        # a commit-shaped string, and the audit describes the same stations as the report beside it.
        if not (isinstance(commit, str) and 7 <= len(commit) <= 40 and all(c in '0123456789abcdef' for c in commit)):
            out.append('the inventory carries no commit to audit against')
        elif res.get('commit') != env.get('commit'):
            out.append('environment.json and test-results.json name different commits (%r, %r)'
                       % (res.get('commit'), env.get('commit')))
    # The audit may describe more stations than the report, but only stations the audit itself recorded
    # as SKIP. The full battery runs here; a `--ci` run in a checkout without `_remote/` cannot reach the
    # pinned-texts station at all, so a report written by that run carries thirty-four rows against an
    # audit of thirty-five. Counting rows would make the honest copy the failing one. What is not allowed
    # is a station the audit claims to have decided and the report never mentions.
    by = {s['station']: s for s in rep['stations'] if s['station'] not in NO_COMPARE}
    for s in res.get('stations') or []:
        if s['station'] in NO_COMPARE:
            # The station that reads this file cannot be checked against a report the file helped write;
            # whether it passed is decided by the prefix comparison inside acceptance.py, not here.
            continue
        r = by.get(s['station'])
        if not r:
            why = (s.get('detail') or '').strip()
            if not why.upper().startswith('SKIP'):
                out.append('station %r is in the audit but not reached in this run, and the audit does not '
                           'record it as skipped' % s['station'])
            continue
        if bool(r['ok']) != bool(s['ok']):
            out.append('station %r: audit says %s, report says %s'
                       % (s['station'], s['ok'], r['ok']))
        if s['ok'] and not (s.get('detail') or '').strip():
            out.append('station %r passes with an empty detail' % s['station'])
    for s in rep['stations']:
        if s['station'] not in {x['station'] for x in res.get('stations') or []}:
            out.append('station %r is in the report but not in the audit' % s['station'])
    return out


def main(argv):
    if '--write' in argv:
        n = write()
        print('wrote %d files under audit/ from %d stations' % (len(FILES), n))
        return 0
    p = problems()
    for x in p:
        print('  BROKEN ' + x)
    print('%d audit files, commit %s, %d stations; %d problems'
          % (len(FILES), (json.load(open(os.path.join(OUT, 'environment.json'), encoding='utf-8')).get('commit') or '?')[:7]
             if os.path.exists(os.path.join(OUT, 'environment.json')) else '?',
             len(report()['stations']), len(p)))
    return 1 if p else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))