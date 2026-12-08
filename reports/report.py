"""A test report with seven results, and the rule that forbids the easy upgrade.

Every other check in this repository answers "does the record hold". This one answers a different
question: when the bench writes down what happened, does the document keep the difference between
"passed", "we have no evidence", "we could not tell" and "we never ran it". Those four collapse into
one another the moment a summary is written by hand, and a collapsed summary is how a bench reports
health it does not have.

  python reports/report.py --make --out reports/ORB-REPORT-0001.json
  python reports/report.py --check
  python reports/report.py --selftest

`--make` reads the acceptance report on disk and writes one case per station. `--check` refuses:

  * a suite summarised PASS while any case is GAP, UNKNOWN or NOT_RUN;
  * a case marked PASS with no input or output hash, which is a green line with nothing behind it;
  * evidence level E4 under a reviewer who is the maintainer, or who does not declare independence;
  * a missing limitations list -- a report that admits nothing is a claim, not a report.

The level is not a field anyone may raise by typing. `--make` writes E2 and there is no flag to write
E4: an independent review is a fact about a person, and a generator cannot invent one.
"""

import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCHEMA = os.path.join(HERE, 'report_schema.json')
ACCEPTANCE = os.path.join(ROOT, 'acceptance_report.json')
INVENTORY = os.path.join(ROOT, 'publish', 'inventory.json')
ISSUER = os.path.join(ROOT, 'issuer', 'issuer.json')


def issuer():
    """The entity the report is issued by, as declared in issuer/issuer.json.

    A key id says which arithmetic signed the report. It does not say who is answerable for it, and a
    report whose only author is a fingerprint leaves a reader with nobody to ask. The block is copied
    rather than derived, and issuer/issuer.py refuses one that is not honest about being a
    self-declaration.
    """
    try:
        return json.load(open(ISSUER, encoding='utf-8'))
    except (OSError, ValueError):
        return None


def schema():
    return json.load(open(SCHEMA, encoding='utf-8'))


def sha(*parts):
    h = hashlib.sha256()
    for p in parts:
        h.update(str(p).encode('utf-8'))
    return 'sha256:' + h.hexdigest()


def summarise(cases):
    results = [c['result'] for c in cases]
    if not results:
        return 'NOT_RUN'
    if 'FAIL' in results:
        return 'FAIL'
    if 'GAP' in results:
        return 'GAP'
    if 'UNKNOWN' in results:
        return 'UNKNOWN'
    if 'HUMAN_REVIEW' in results:
        return 'HUMAN_REVIEW'
    if all(r == 'NOT_RUN' for r in results):
        return 'NOT_RUN'
    if 'NOT_RUN' in results:
        return 'GAP'
    return 'PASS'


LEDGER = os.path.join(ROOT, 'ledger', 'evidence.jsonl')


def ledger_state():
    """id -> taken / retracted. A report may cite evidence; the citation has to still point at something."""
    st = {}
    if not os.path.exists(LEDGER):
        return st
    for line in open(LEDGER, encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        try:
            ev = json.loads(line)
        except Exception:
            continue
        i = ev.get('id')
        if not i:
            continue
        d = st.setdefault(i, {})
        d[ev.get('event')] = ev
    return st


def commits():
    """The commit the cases were measured at, and the commit the report is a census of.

    These are two facts and for two rounds the report carried one field for both of them. The cases
    come out of a CI run, and a run happens on one commit; the census in publish/inventory.json is
    frozen on another, because freezing it is a commit of its own. Round 24 noticed that
    `commit_sha` (36a2ee7) and the acceptance report's `tested_commit_sha` (fe296ec) disagreed, and
    nothing in the repository said which one the cases belonged to. They belong to the run: a case
    result is a statement about the tree the station ran on, not about the tree that was afterwards
    counted. So `commit_sha` is now the measured commit, taken from the acceptance report rather
    than from the inventory, and the census commit is written beside it instead of standing in for
    it. A report that cannot name the commit its cases ran on is not written at all.
    """
    rep = json.load(open(ACCEPTANCE, encoding='utf-8'))
    inv = json.load(open(INVENTORY, encoding='utf-8'))
    b = rep.get('binding') or {}
    measured = str(b.get('tested_commit_sha') or '').strip()
    if not measured:
        raise SystemExit('the acceptance report names no tested_commit_sha, so no case in it can be '
                         'tied to a tree; refusing to write a report that would have to guess')
    return measured, str(inv.get('commit') or '').strip(), str(b.get('run_id') or '')


def make(out):
    rep = json.load(open(ACCEPTANCE, encoding='utf-8'))
    measured, census, run = commits()
    commit = measured
    cases = []
    for s in rep['stations']:
        if s['ok'] is True:
            r = 'PASS'
        elif s['ok'] is False:
            r = 'FAIL'
        else:
            r = 'NOT_RUN'
        detail = s.get('detail') or ''
        cases.append({
            'test_case_id': s['station'],
            'result': r,
            'test_input_hash': sha('station', s['station']),
            'test_output_hash': sha('detail', detail),
            'limitations': [] if r == 'PASS' else ['see the detail text above'],
        })
    doc = {
        'report_id': 'ORB-REPORT-%04d' % 1,
        'project_id': 'SynomosAI/open-review-bench',
        'commit_sha': commit,
        'census_commit': census,
        'run_id': run,
        'test_suite': 'acceptance',
        'test_engine_version': 'acceptance.py as committed at %s' % commit[:7],
        'rule_version': 'uc30-record/1.1',
        'execution_environment': {'python': sys.version.split()[0], 'platform': sys.platform},
        'evidence_level': 'E2',
        'authorization_status': 'NOT_GRANTED',
        'timestamp': rep.get('at'),
        'limitations': [
            'a maintainer ran this; E3 needs an outside party to repeat it and E4 needs an outside review, '
            'and the count of outside records on this bench is 0',
            'a case result says the station held, not that the check is the right check',
        ],
        'reviewer': {'kind': 'maintainer', 'independent': False, 'name': 'Steven Zhao'},
        'issuer': issuer(),
        'summary': summarise(cases),
        'cases': cases,
        'evidence_refs': [
            {'id': i, 'sha256': v.get('taken', {}).get('sha256', ''),
             'state': 'withdrawn' if v.get('retracted') else 'held'}
            for i, v in sorted(ledger_state().items()) if v.get('taken') and v.get('cited')
        ],
    }
    json.dump(doc, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    open(out, 'a', encoding='utf-8').write('\n')
    return doc


def problems(doc):
    sc = schema()
    out = []
    for k in sc['required']:
        if k not in doc:
            out.append('missing field %r' % k)
    if out:
        return out
    if doc['evidence_level'] not in sc['evidence_enum']:
        out.append('evidence_level %r is not one of %s' % (doc['evidence_level'], sc['evidence_enum']))
    rv = doc.get('reviewer') or {}
    if doc['evidence_level'] == 'E4':
        if not rv.get('independent'):
            out.append('E4 with a reviewer who does not declare independence')
        if (rv.get('kind') or '').lower() in ('maintainer', 'author'):
            out.append('E4 with reviewer kind %r: the maintainer cannot review his own bench' % rv.get('kind'))
    st = ledger_state()
    for r in doc.get('evidence_refs', []):
        i = r.get('id')
        if i not in st or 'taken' not in st[i]:
            out.append('cites %r, which the ledger has never taken' % i)
        elif 'retracted' in st[i]:
            out.append('cites %r, which was withdrawn on %s' % (i, st[i]['retracted'].get('at', '?')))
        elif r.get('sha256') and r['sha256'] != st[i]['taken'].get('sha256'):
            out.append('cites %r at a hash the ledger does not hold' % i)
    if not isinstance(doc.get('limitations'), list) or not doc['limitations']:
        out.append('no limitations: a report that admits nothing is a claim')
    cases = doc.get('cases') or []
    if not cases:
        out.append('no cases')
    for c in cases:
        for k in sc['case_required']:
            if k not in c:
                out.append('%s: missing %r' % (c.get('test_case_id', '?'), k))
        if c.get('result') not in sc['result_enum']:
            out.append('%s: result %r is not one of %s'
                       % (c.get('test_case_id', '?'), c.get('result'), sc['result_enum']))
        if c.get('result') == 'PASS' and not (c.get('test_input_hash') and c.get('test_output_hash')):
            out.append('%s: PASS with no input or output hash' % c.get('test_case_id', '?'))
    if cases and doc.get('summary') != summarise(cases):
        out.append('summary %r does not follow from the cases (%r)'
                   % (doc.get('summary'), summarise(cases)))
    try:
        measured, census_now, run_now = commits()
    except (OSError, ValueError, SystemExit):
        measured, census_now, run_now = '', '', ''
    if measured and doc.get('commit_sha') != measured:
        out.append('the report names commit %r, and the acceptance report on disk was measured at %r: '
                   'a case result belongs to the tree the station ran on'
                   % (doc.get('commit_sha'), measured))
    if run_now and str(doc.get('run_id') or '') != run_now:
        out.append('the report names run %r, and the acceptance report on disk is run %r: the cases '
                   'in this document were not the ones that run produced'
                   % (doc.get('run_id'), run_now))
    cc = str(doc.get('census_commit') or '')
    if not cc:
        out.append('no census_commit: the commit the report counts is not the commit it measured, '
                   'and one field for both is how a reader comes to believe they are the same')
    elif len(cc) != 40 or any(c not in '0123456789abcdef' for c in cc):
        out.append('census_commit %r is not a commit id' % cc)
    for c in cases:
        if c.get('result') in ('GAP', 'UNKNOWN', 'NOT_RUN') and doc.get('authorization_status') == 'GRANTED':
            out.append('%s: %s cannot sit under an authorised report'
                       % (c.get('test_case_id', '?'), c.get('result')))
    return out


def all_reports():
    return sorted(f for f in os.listdir(HERE) if f.startswith('ORB-REPORT-') and f.endswith('.json'))


def check():
    out = []
    files = all_reports()
    if not files:
        return ['no report in reports/']
    for f in files:
        try:
            doc = json.load(open(os.path.join(HERE, f), encoding='utf-8'))
        except Exception as ex:
            out.append('%s: not JSON (%s)' % (f, ex))
            continue
        for p in problems(doc):
            out.append('%s: %s' % (f, p))
    return out


def selftest():
    base = make(os.path.join(HERE, '.selftest.json'))
    os.remove(os.path.join(HERE, '.selftest.json'))
    checks = {}
    checks['the generated report passes'] = problems(base) == []
    d = json.loads(json.dumps(base))
    d['summary'] = 'PASS'
    d['cases'][0]['result'] = 'UNKNOWN'
    checks['a GAP case under a PASS summary is refused'] = any('summary' in x for x in problems(d))
    d = json.loads(json.dumps(base))
    d['cases'][0]['test_input_hash'] = ''
    checks['a PASS case with no input hash is refused'] = any('no input or output hash' in x for x in problems(d))
    d = json.loads(json.dumps(base))
    d['evidence_level'] = 'E4'
    checks['E4 under a maintainer is refused'] = any('cannot review his own bench' in x for x in problems(d))
    d = json.loads(json.dumps(base))
    d['limitations'] = []
    checks['an empty limitations list is refused'] = any('no limitations' in x for x in problems(d))
    d = json.loads(json.dumps(base))
    d['authorization_status'] = 'GRANTED'
    d['cases'][0]['result'] = 'NOT_RUN'
    d['summary'] = 'NOT_RUN'
    checks['a NOT_RUN case under an authorised report is refused'] = any('cannot sit under' in x for x in problems(d))
    d = json.loads(json.dumps(base))
    d['commit_sha'] = d.get('census_commit')
    checks['a report naming the census commit as the measured one is refused'] = any(
        'belongs to the tree the station ran on' in x for x in problems(d))
    d = json.loads(json.dumps(base))
    d['census_commit'] = ''
    checks['a report with no census_commit is refused'] = any('no census_commit' in x for x in problems(d))
    d = json.loads(json.dumps(base))
    d['run_id'] = '0'
    checks['a report naming a different run from the acceptance report is refused'] = any(
        'were not the ones that run produced' in x for x in problems(d))
    for name, ok in checks.items():
        print('  %s %s' % ('ok  ' if ok else 'FAIL', name))
    print('report self-test %d/%d' % (sum(checks.values()), len(checks)))
    return 0 if all(checks.values()) else 1


def main(argv):
    if '--selftest' in argv:
        return selftest()
    if '--make' in argv:
        out = os.path.join(HERE, 'ORB-REPORT-0001.json')
        if '--out' in argv:
            out = argv[argv.index('--out') + 1]
        doc = make(out)
        print('wrote %s: %d cases, summary %s, level %s'
              % (os.path.basename(out), len(doc['cases']), doc['summary'], doc['evidence_level']))
        return 0
    p = check()
    for x in p:
        print('  BROKEN ' + x)
    n = len(all_reports())
    print('%d report(s) in reports/; %d problems' % (n, len(p)))
    return 1 if p else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))