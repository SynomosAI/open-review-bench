# -*- coding: utf-8 -*-
"""Prepare the fixture set for semantics 1.1.

Three mechanical edits, each declared in docs/CHANGELOG.md:
  1. every batch gets a root over its leaves (RFC 9162 tree hash);
  2. records that make no lifecycle claim say so explicitly ("not-applicable" + why)
     instead of leaving the block out and being read as seven silent passes;
  3. every stage requirement binding declares the item's type on the item itself,
     so a checker can compare the binding to a declaration instead of guessing.
Then six new fixtures are authored by hand, each carrying one intended defect.
"""
import copy, json, os, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FX = os.path.join(ROOT, 'fixtures')
sys.path.insert(0, ROOT)
import check_uc30 as C

WHY = ('fixture predates the lifecycle extension; no stage, predecessor or '
       'stakeholder claim is made, so those seven fields are not applicable')


def load(name):
    return json.load(open(os.path.join(FX, name + '.json'), encoding='utf-8'))


def save(name, doc):
    json.dump(doc, open(os.path.join(FX, name + '.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    open(os.path.join(FX, name + '.json'), 'a', encoding='utf-8').write('\n')


def add_root(doc):
    leaves = doc['batch']['leaves']
    hs = [C.leaf_hash(l['item_id'], l['artifact_sha256']) for l in leaves]
    doc['batch']['root'] = 'sha256:' + C._root(hs)


def add_proofs(doc):
    leaves = doc['batch']['leaves']
    hs = [C.leaf_hash(l['item_id'], l['artifact_sha256']) for l in leaves]
    for i, l in enumerate(leaves):
        l['proof'] = C._proof(i, hs)


def declare_na(doc):
    if not doc.get('lifecycle'):
        doc['lifecycle'] = {'stage': 'not-applicable', 'why': WHY}


def declare_types(doc):
    lc = doc.get('lifecycle') or {}
    if lc.get('stage') in (None, 'not-applicable'):
        return
    prov = lc.get('provided') or {}
    by_item = {e['item_id']: e for e in doc['evidence']}
    for req, item_id in prov.items():
        if item_id in by_item:
            by_item[item_id].setdefault('declared_type', req)


def main():
    names = [f[:-5] for f in os.listdir(FX) if f.endswith('.json') and f != 'EXPECTED.json']
    for n in sorted(names):
        doc = load(n)
        add_root(doc)
        declare_na(doc)
        declare_types(doc)
        if n == 'fx_authorized':
            add_proofs(doc)
        save(n, doc)
        print('prepared', n)

    # ---- six authored fixtures ----
    base = load('fx_authorized')
    p = load('fx_passport_linked')

    new = []

    d = copy.deepcopy(base)
    d['case'] = 'fx_grantee_not_enrolled'
    d['grant']['grantee'] = 'a9'
    new.append((d, 'NOT EVALUABLE', 'AUTHORITY_NOT_CURRENT',
                'the grant is held by nobody in the roster; a check must refuse, not pass'))

    d = copy.deepcopy(base)
    d['case'] = 'fx_scope_absent'
    d['grant']['scope'] = []
    new.append((d, 'NOT EVALUABLE', 'AUTHORITY_NOT_CURRENT',
                'a grant with no scope authorises no act; silence is not a broad grant'))

    d = copy.deepcopy(base)
    d['case'] = 'fx_authority_ref_mismatch'
    d['evidence'][0]['authority_ref'] = 'g-2'
    new.append((d, 'NOT EVALUABLE', 'AUTHORITY_NOT_CURRENT',
                'an item cites a different grant than the run; the authority is not established'))

    d = copy.deepcopy(p)
    d['case'] = 'fx_stage_unregistered'
    d['lifecycle']['stage'] = 'labeling'
    new.append((d, 'FAIL', 'STAGE_UNKNOWN',
                'a stage name outside the published twelve; it cannot be judged, so it fails'))

    d = copy.deepcopy(p)
    d['case'] = 'fx_grant_expiry_timezone'
    d['grant']['expires_at'] = '2026-12-10T13:00:00+08:00'   # 05:00Z, before the 09:00Z commit
    new.append((d, 'NOT EVALUABLE', 'AUTHORITY_NOT_CURRENT',
                'the same instant written with a non-UTC zone; it expired before the commit'))

    d = copy.deepcopy(p)
    d['case'] = 'fx_produced_timezone_legal'
    d['evidence'][0]['produced_at'] = '2026-12-10T10:00:00+08:00'   # 02:00Z, before the 09:00Z commit
    new.append((d, 'PASS', None,
                'legal production time written with a non-UTC zone; must not be read as late'))

    d = copy.deepcopy(p)
    d['case'] = 'fx_stage_type_mismatch'
    d['lifecycle']['provided']['batch_record'] = 'd1'
    new.append((d, 'FAIL', 'STAGE_EVIDENCE_TYPE_MISMATCH',
                'the batch-record requirement points at an item that declares another type'))

    for doc, verdict, reason, why in new:
        add_root(doc)
        declare_types(doc)
        save(doc['case'], doc)
        print('authored', doc['case'])

    exp = json.load(open(os.path.join(FX, 'EXPECTED.json'), encoding='utf-8'))['expected']
    have = {r['case'] for r in exp}
    for doc, verdict, reason, why in new:
        if doc['case'] in have:
            continue
        exp.append({'case': doc['case'], 'verdict': verdict, 'reason': reason, 'why': why})
    json.dump({'note': 'What each fixture must produce. Authoring rule: the expected value is '
                       'written from the fixture\'s intended defect, not from the checker\'s output.',
               'semantics': C.SEMANTICS, 'expected': exp},
              open(os.path.join(FX, 'EXPECTED.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('expected rows', len(exp))


if __name__ == '__main__':
    main()
