# -*- coding: utf-8 -*-
"""Three boundary fixtures the mutation score said we were blind to."""
import copy, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import check_uc30 as C

FX = os.path.join(ROOT, 'fixtures')
AUTH = json.load(open(os.path.join(FX, 'fx_authorized.json'), encoding='utf-8'))


def save(doc):
    json.dump(doc, open(os.path.join(FX, doc['case'] + '.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)


def root_of(doc):
    hs = [C.leaf_hash(l['item_id'], l['artifact_sha256']) for l in doc['batch']['leaves']]
    doc['batch']['root'] = 'sha256:' + C._root(hs)


def main():
    new = []

    d = copy.deepcopy(AUTH)
    d['case'] = 'fx_boundary_expiry_equal'
    d['grant']['expires_at'] = d['batch']['committed_at']    # equal instant: expired, not current
    root_of(d)
    new.append((d, 'NOT EVALUABLE', 'AUTHORITY_NOT_CURRENT',
                'a grant that expires exactly at the commit is expired; equality is not currency'))

    d = copy.deepcopy(AUTH)
    d['case'] = 'fx_boundary_claim_len8'
    d['claims']['d1'] = {'claim': 'eightchr', 'source': 'note'}   # exactly 8 characters
    root_of(d)
    new.append((d, 'PASS', None,
                'a claim at the minimum length must pass; the boundary belongs to the record, not the checker'))

    d = copy.deepcopy(AUTH)
    d['case'] = 'fx_single_leaf'
    d['evidence'] = [e for e in d['evidence'] if e['item_id'] == 'd1']
    d['claims'] = {'d1': d['claims']['d1']}
    d['batch']['leaves'] = [l for l in d['batch']['leaves'] if l['item_id'] == 'd1']
    for l in d['batch']['leaves']:
        l.pop('proof', None)
    root_of(d)
    new.append((d, 'PASS', None, 'a one-leaf batch is a valid tree; the root must still bind it'))

    for doc, v, r, why in new:
        save(doc)
        print('authored', doc['case'])

    exp = json.load(open(os.path.join(FX, 'EXPECTED.json'), encoding='utf-8'))['expected']
    have = {x['case'] for x in exp}
    for doc, v, r, why in new:
        if doc['case'] not in have:
            exp.append({'case': doc['case'], 'verdict': v, 'reason': r, 'why': why})
    json.dump({'note': 'What each fixture must produce. The expected value is written from the '
                       'fixture\'s intended defect, not from the checker\'s output.',
               'semantics': C.SEMANTICS, 'expected': exp},
              open(os.path.join(FX, 'EXPECTED.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('expected rows', len(exp))


if __name__ == '__main__':
    main()
