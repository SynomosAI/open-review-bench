# -*- coding: utf-8 -*-
"""UC30 checker: decide field by field, then aggregate to PASS / FAIL / NOT EVALUABLE, with a reason code.

    python check_uc30.py --self-test        # 35 fixtures against EXPECTED.json (23 record + 12 lifecycle)
    python check_uc30.py --metric           # decision rate + reason-code histogram
    python check_uc30.py --fields           # field x fixture matrix (tsv)
    python check_uc30.py fixtures/fx_authorized.json

Discipline: missing authority yields NOT EVALUABLE, never PASS; a broken structure yields FAIL; PASS only when every field holds.
No signature verification, no network, no production data.
"""
import hashlib, json, os, re, sys

STATE_RE = re.compile(r'psv-[0-9]{1,4}')

HERE = os.path.dirname(os.path.abspath(__file__))
FX = os.path.join(HERE, 'fixtures')

NEED = {'draft-deliverable': 'prepare-deliverable',
        'verification-note': 'record-verification',
        'release-block-decision': 'accountable-release'}

SEQ = ['registry_root', 'duplicate_item', 'inclusion', 'claim', 'state_version',
       'grantee_enrolled', 'scope_present', 'grant_current', 'producer_enrolled',
       'authority_ref', 'scope_covers_act', 'order',
       'stage_declared', 'stage_evidence', 'stage_trace', 'stakeholder_evidence', 'jurisdiction_evidence', 'passport_subject', 'verifier_declared']

# Full medical-device lifecycle: each stage declares the evidence it must carry.
# Standard anchors are documentary only; the check is that the record declares
# the stage and actually contains the evidence it names.
STAGES = {
    'concept':     ['need_statement', 'intended_use', 'classification'],
    'design':      ['design_input', 'design_output', 'design_review'],
    'risk':        ['risk_plan', 'risk_analysis', 'risk_control'],
    'vv':          ['unit_verification', 'integration_test', 'usability_validation'],
    'clinical':    ['clinical_evaluation', 'pmcf_plan', 'pmcf_report'],
    'supplier':    ['supplier_audit', 'incoming_qc', 'supplier_approval'],
    'production':  ['process_validation', 'batch_record', 'release_decision'],
    'registration':['technical_documentation', 'udi_assignment', 'submission_record'],
    'postmarket':  ['pms_report', 'vigilance_record', 'trend_report'],
    'capa':        ['root_cause', 'corrective_action', 'effectiveness_check'],
    'fsca':        ['fsca_plan', 'customer_notification', 'recall_decision'],
    'retirement':  ['retention_plan', 'disposal_record', 'final_review'],
}


def canon(o):
    return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False)


def root_of(members):
    return 'sha256:' + hashlib.sha256(canon(members).encode('utf-8')).hexdigest()


def fields(doc):
    """Return {field: (status, code, detail)}; status is one of ok / fail / ne."""
    out = {}
    reg = doc.get('registry') or {}
    members = reg.get('members') or []
    ids = {m['member_id'] for m in members}
    agents = {m['member_id'] for m in members if m.get('kind') == 'agent'}
    ev = doc.get('evidence') or []
    batch = doc.get('batch') or {}
    leaves = batch.get('leaves') or []
    g = doc.get('grant') or {}
    committed = batch.get('committed_at')

    out['registry_root'] = ('ok', None, '') if root_of(members) == reg.get('registry_root') \
        else ('fail', 'REGISTRY_ROOT_MISMATCH', 'roster does not hash to the published root')

    dup = len({e['item_id'] for e in ev}) != len(ev) or len({l['item_id'] for l in leaves}) != len(leaves)
    out['duplicate_item'] = ('fail', 'DUPLICATE_ITEM', 'the same item id appears twice') if dup else ('ok', None, '')

    by_item = {}
    for l in leaves:
        by_item.setdefault(l['item_id'], []).append(l['artifact_sha256'])
    bad = [e['item_id'] for e in ev
           if len(by_item.get(e['item_id']) or []) != 1 or by_item[e['item_id']][0] != e['artifact_sha256']]
    out['inclusion'] = ('fail', 'INCLUSION_MISMATCH', 'item %s is not the artefact in the committed batch' % bad[0]) \
        if bad else ('ok', None, '')

    claims = doc.get('claims') or {}
    bad = [e['item_id'] for e in ev
           if not (claims.get(e['item_id']) or {}).get('claim')
           or not (claims.get(e['item_id']) or {}).get('source')]
    out['claim'] = ('fail', 'CLAIM_UNMAPPED', 'item %s has no written claim with a source' % bad[0]) \
        if bad else ('ok', None, '')

    missing = [e['item_id'] for e in ev if not e.get('state_version')]
    malformed = [e['item_id'] for e in ev
                 if e.get('state_version') and not (isinstance(e['state_version'], str)
                                                   and STATE_RE.fullmatch(e['state_version']))]
    out['state_version'] = ('fail', 'STATE_VERSION_MISSING', 'item %s carries no process-state version' % missing[0]) \
        if missing else (('fail', 'STATE_VERSION_MALFORMED',
                          'item %s carries version %r, which is not of the form psv-NNN' % (malformed[0], ev[0]['state_version']))
                         if malformed else ('ok', None, ''))

    out['grantee_enrolled'] = ('ok', None, '') if g.get('grantee') in ids \
        else ('ne', 'AUTHORITY_NOT_CURRENT', 'grantee is not an enrolled member')
    out['scope_present'] = ('ok', None, '') if (g.get('scope') or []) \
        else ('ne', 'AUTHORITY_NOT_CURRENT', 'grant carries no scope')

    cur = bool(g.get('expires_at') and committed and g['expires_at'] > committed)
    out['grant_current'] = ('ok', None, '') if cur else \
        ('ne', 'AUTHORITY_NOT_CURRENT',
         'grant had expired at %s, before commit at %s' % (g.get('expires_at'), committed))

    by_id = {e['item_id']: e for e in ev}
    bad = [e for e in ev if e['produced_by'] not in ids]
    out['producer_enrolled'] = ('ne', 'PRODUCER_NOT_ENROLLED',
                                'producer %s is not an enrolled member' % bad[0]['produced_by']) \
        if bad else ('ok', None, '')

    bad = [e for e in ev if e['authority_ref'] != g.get('grant_id')]
    out['authority_ref'] = ('ne', 'AUTHORITY_NOT_CURRENT',
                            'item %s cites grant %s, run cites %s' % (bad[0]['item_id'], bad[0]['authority_ref'],
                                                                      g.get('grant_id'))) \
        if bad else ('ok', None, '')

    scope = g.get('scope') or []
    bad = [e for e in ev if e['produced_by'] in agents and NEED.get(e['kind']) not in scope]
    out['scope_covers_act'] = ('fail', 'SCOPE_NOT_COVERING',
                               'item %s needs %s, grant scope is %s' % (bad[0]['item_id'], NEED.get(bad[0]['kind']), scope)) \
        if bad else ('ok', None, '')

    bad = [e for e in ev if committed and e['produced_at'] > committed]
    out['order'] = ('fail', 'ORDER', 'item %s was produced after the batch commit' % bad[0]['item_id']) \
        if bad else ('ok', None, '')

    # --- lifecycle extension (optional; legacy records without it stay valid) ---
    lc = doc.get('lifecycle') or {}
    ev_ids = {e['item_id'] for e in ev}
    if not lc:
        out['stage_declared'] = ('ok', None, '')
        out['stage_evidence'] = ('ok', None, '')
        out['stage_trace'] = ('ok', None, '')
        out['stakeholder_evidence'] = ('ok', None, '')
        out['jurisdiction_evidence'] = ('ok', None, '')
        out['passport_subject'] = ('ok', None, '')
        out['verifier_declared'] = ('ok', None, '')
    else:
        stage = lc.get('stage')
        req = lc.get('requirements') or []
        prov = lc.get('provided') or {}
        if stage not in STAGES or not isinstance(req, list) or not req:
            out['stage_declared'] = ('fail', 'STAGE_UNKNOWN',
                                     'lifecycle.stage %r or requirements missing' % stage)
            out['stage_evidence'] = ('ok', None, '')
        else:
            out['stage_declared'] = ('ok', None, '')
            miss = [r for r in req if r not in prov or prov[r] not in ev_ids]
            out['stage_evidence'] = ('fail', 'STAGE_EVIDENCE_MISSING',
                                     'stage %s is missing %s' % (stage, ','.join(miss))) \
                if miss else ('ok', None, '')
        pred = lc.get('predecessor')
        if stage != 'concept' and not pred:
            out['stage_trace'] = ('ne', 'STAGE_TRACE_MISSING',
                                  'stage %s declares no predecessor record' % stage)
        elif stage != 'concept' and not lc.get('predecessor_digest'):
            out['stage_trace'] = ('fail', 'PREDECESSOR_DIGEST_MISSING',
                                  'stage %s names a predecessor without a digest' % stage)
        else:
            out['stage_trace'] = ('ok', None, '')
        stake = lc.get('stakeholders') or []
        sev = lc.get('stakeholder_evidence') or {}
        if not stake:
            out['stakeholder_evidence'] = ('ok', None, '')
        else:
            miss = [x for x in stake if x not in sev or sev[x] not in ev_ids]
            out['stakeholder_evidence'] = ('fail', 'STAKEHOLDER_EVIDENCE_MISSING',
                                           'stakeholder %s has no evidence item' % miss[0]) \
                if miss else ('ok', None, '')
        juris = lc.get('jurisdictions') or []
        jev = lc.get('jurisdiction_evidence') or {}
        if not juris:
            out['jurisdiction_evidence'] = ('ok', None, '')
        else:
            jmiss = [j for j in juris if j not in jev or jev[j] not in ev_ids]
            out['jurisdiction_evidence'] = ('fail', 'JURISDICTION_EVIDENCE_MISSING',
                                            'jurisdiction %s has no evidence item' % jmiss[0]) \
                if jmiss else ('ok', None, '')
        sid, pr = lc.get('subject_id'), lc.get('passport_root')
        if not sid and not pr:
            out['passport_subject'] = ('ok', None, '')
        elif not sid or not pr:
            out['passport_subject'] = ('fail', 'PASSPORT_MISMATCH',
                                       'subject_id and passport_root must appear together')
        elif not re.fullmatch(r'sha256:[0-9a-f]{64}', pr):
            out['passport_subject'] = ('fail', 'PASSPORT_MISMATCH', 'passport_root is not sha256:<64 hex>')
        else:
            out['passport_subject'] = ('ok', None, '')
        v = lc.get('verifier')
        if not v:
            out['verifier_declared'] = ('ok', None, '')
        elif not isinstance(v, dict) or not v.get('implementation') or not v.get('version'):
            out['verifier_declared'] = ('fail', 'VERIFIER_INCOMPLETE', 'verifier needs implementation and version')
        else:
            out['verifier_declared'] = ('ok', None, '')
    return out


def check(doc):
    f = fields(doc)
    for k in SEQ:
        if f[k][0] == 'fail':
            return 'FAIL', f[k][1], f[k][2]
    for k in SEQ:
        if f[k][0] == 'ne':
            return 'NOT EVALUABLE', f[k][1], f[k][2]
    return 'PASS', None, 'all %d fields hold at %s' % (len(SEQ), doc['batch']['committed_at'])


def one(p, quiet=False):
    doc = json.load(open(p, encoding='utf-8'))
    v, r, d = check(doc)
    if not quiet:
        print('%-14s %-32s %-24s %s' % (v, os.path.basename(p), r or '-', d))
    return v, r


def self_test():
    exp = json.load(open(os.path.join(FX, 'EXPECTED.json'), encoding='utf-8'))['expected']
    ok = 0
    for row in exp:
        v, r = one(os.path.join(FX, row['case'] + '.json'))
        same = (v == row['verdict'] and r == row['reason'])
        ok += 1 if same else 0
        if not same:
            print('   expected %s/%s - instrument disagrees' % (row['verdict'], row['reason']))
    print('\nself-test %d/%d as expected' % (ok, len(exp)))
    return 0 if ok == len(exp) else 1


def metric():
    exp = json.load(open(os.path.join(FX, 'EXPECTED.json'), encoding='utf-8'))['expected']
    decided, hist = 0, {}
    for row in exp:
        v, r = one(os.path.join(FX, row['case'] + '.json'), quiet=True)
        if r or v == 'PASS':
            decided += 1
        hist[r or v] = hist.get(r or v, 0) + 1
    print('artefacts %d | decided %d | cannot determine %d' % (len(exp), decided, len(exp) - decided))
    print('reason-code histogram:', ', '.join('%s=%d' % kv for kv in sorted(hist.items())))
    return 0 if decided == len(exp) else 1


def _rows():
    exp = json.load(open(os.path.join(FX, 'EXPECTED.json'), encoding='utf-8'))['expected']
    rows = []
    for row in exp:
        doc = json.load(open(os.path.join(FX, row['case'] + '.json'), encoding='utf-8'))
        f = fields(doc)
        v, r, d = check(doc)
        rows.append({'case': row['case'], 'verdict': v, 'reason': r,
                     'fields': {k: {'status': f[k][0], 'code': f[k][1]} for k in SEQ}})
    return rows


def _stable_digest(rows):
    """Digest over the verdicts only - no timestamp, no path, no run order.

    The file digest changes every run because it carries 'at'. This one does not,
    so a reader can compare two reports without knowing when they were produced.
    """
    import hashlib
    canon = json.dumps(rows, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
    return hashlib.sha256(canon.encode('utf-8')).hexdigest()


def report():
    """Write per-field results for the ten fixtures as machine-readable JSON; a field-level not-evaluated is no longer one sentence for the whole record."""
    rows = _rows()
    out = {'at': __import__('time').strftime('%Y-%m-%dT%H:%M:%S%z'),
           'digest_stable': _stable_digest(rows),
           'note': 'Per-field results over synthetic fixtures. Field-level "ne" is the not-evaluated marker '
                   'use case 30 asks for (R5); it is produced here, not inferred. digest_stable covers the '
                   'verdicts only, so it is the same on every run of the same fixtures.',
           'records': rows}
    p = os.path.join(HERE, 'uc30_report.json')
    json.dump(out, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    ne = sum(1 for x in rows for k in SEQ if x['fields'][k]['status'] == 'ne')
    failed = sum(1 for x in rows for k in SEQ if x['fields'][k]['status'] == 'fail')
    print('report %d records, %d field slots: %d fail, %d not-evaluable -> %s'
          % (len(rows), len(rows) * len(SEQ), failed, ne, os.path.basename(p)))
    print('digest_stable %s' % out['digest_stable'][:32])
    return 0


def stable_check():
    """Two runs, same digest, or it fails. Catches any field that quietly starts depending on time."""
    a = _stable_digest(_rows())
    b = _stable_digest(_rows())
    ok = a == b
    print(json.dumps({'ok': ok, 'digest_stable': a}, indent=1))
    return 0 if ok else 1


def matrix():
    exp = [r['case'] for r in json.load(open(os.path.join(FX, 'EXPECTED.json'), encoding='utf-8'))['expected']]
    print('case\t' + '\t'.join(SEQ) + '\tverdict\treason')
    for c in exp:
        doc = json.load(open(os.path.join(FX, c + '.json'), encoding='utf-8'))
        f = fields(doc)
        v, r, _ = check(doc)
        print(c + '\t' + '\t'.join({'ok': 'ok', 'fail': 'FAIL', 'ne': 'NE'}[f[k][0]] for k in SEQ)
              + '\t' + v + '\t' + (r or '-'))
    return 0


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['--self-test']:
        sys.exit(self_test())
    if a == ['--metric']:
        sys.exit(metric())
    if a == ['--fields']:
        sys.exit(matrix())
    if a == ['--report']:
        sys.exit(report())
    if a == ['--stable-check']:
        sys.exit(stable_check())
    if len(a) == 1:
        sys.exit(0 if one(a[0])[0] != 'FAIL' else 1)
    print(__doc__)
