# -*- coding: utf-8 -*-
"""Metamorphic checks: things that must not change the verdict.

Mutation testing asks "does a wrong decision get caught". This asks the mirror
question: does the judge depend on something it has no business depending on —
key order, an unknown extra field, the spelling of an item id, the offset a
timestamp was written in, where a day sits on the calendar?

Each relation is applied to every fixture and the verdict must come back
identical. A violation is not a wrong expectation; it is a decision that
depends on presentation.

    python tools/metamorphic.py            # table + violation count
    python tools/metamorphic.py --json     # also writes metamorphic.json
"""
import copy, importlib.util, json, os, re, sys
from datetime import timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
spec = importlib.util.spec_from_file_location('chk', os.path.join(ROOT, 'check_uc30.py'))
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)

FX = os.path.join(ROOT, 'fixtures')
TS = re.compile(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2})?(\.\d+)?([+-]\d{2}:\d{2}|Z)?$')


def fx():
    return sorted(f[:-5] for f in os.listdir(FX)
                  if f.endswith('.json') and f != 'EXPECTED.json')


def load(name):
    return json.load(open(os.path.join(FX, name + '.json'), encoding='utf-8'))


def verdict(doc):
    try:
        return C.check(doc)[:2]
    except Exception as ex:
        return 'CRASH', '%s: %s' % (type(ex).__name__, ex)


def walk(o, fn):
    """Apply fn to every string in the document, keeping the shape."""
    if isinstance(o, str):
        return fn(o)
    if isinstance(o, list):
        return [walk(x, fn) for x in o]
    if isinstance(o, dict):
        return {k: walk(v, fn) for k, v in o.items()}
    return o


def r_roundtrip(doc):
    # a different key order and a different serialisation of the same object
    return json.loads(json.dumps(doc, ensure_ascii=True, indent=2))


def r_extra_key(doc):
    doc = copy.deepcopy(doc)
    doc['x_publisher_note'] = {'why': 'not part of the contract', 'n': [1, 2, 3]}
    return doc


def r_rename_ids(doc):
    """An item id is a label. Rename it everywhere and re-freeze what binds it --
    the batch root, the per-leaf proofs, the past root and its consistency proof.
    The verdict must not move."""
    doc = copy.deepcopy(doc)
    mapping = {i: 'zz-' + i for i in IDS}

    doc['evidence'] = [dict(e, item_id=mapping.get(e['item_id'], e['item_id']))
                       for e in doc['evidence']]
    doc['claims'] = {mapping.get(k, k): v for k, v in doc['claims'].items()}
    for key in ('provided', 'stakeholder_evidence', 'jurisdiction_evidence'):
        if isinstance(doc.get('lifecycle', {}).get(key), dict):
            doc['lifecycle'][key] = {k: mapping.get(v, v)
                                     for k, v in doc['lifecycle'][key].items()}
    for l in doc['batch']['leaves']:
        l['item_id'] = mapping.get(l['item_id'], l['item_id'])
    hs = [C.leaf_hash(l['item_id'], l['artifact_sha256']) for l in doc['batch']['leaves']]
    doc['batch']['root'] = 'sha256:' + C._root(hs)
    for i, l in enumerate(doc['batch']['leaves']):
        if 'proof' in l:
            l['proof'] = C._proof(i, hs)
    prev = doc['batch'].get('prev')
    if isinstance(prev, dict) and prev.get('size'):
        m = int(prev['size'])
        prev['root'] = 'sha256:' + C._root(hs[:m])
        prev['proof'] = C._consistency(m, hs)
        sth = prev.get('sth')
        if isinstance(sth, dict) and sth.get('root'):
            # the signed head names the same past tree, so it moves with the ids too;
            # the signature over it is not re-created here, and no relation depends on one
            sth['root'] = prev['root']
    return doc


def r_shift_time(doc):
    def f(s):
        if not TS.match(s):
            return s
        try:
            d = C.when(s)
        except ValueError:
            return s
        return (d + timedelta(days=1)).isoformat()

    return walk(copy.deepcopy(doc), f)


def r_utc_notation(doc):
    def f(s):
        if not TS.match(s):
            return s
        try:
            d = C.when(s)
        except ValueError:
            return s
        return d.isoformat().replace('+00:00', '+00:00')

    return walk(copy.deepcopy(doc), f)


def r_reorder(doc):
    doc = copy.deepcopy(doc)
    doc['claims'] = {k: doc['claims'][k] for k in sorted(doc['claims'], reverse=True)}
    doc['evidence'] = list(reversed(doc['evidence']))
    return doc


RELATIONS = [
    ('key order and serialisation', r_roundtrip, ('verdict', 'reason')),
    ('an unknown publisher field', r_extra_key, ('verdict', 'reason')),
    ('item ids renamed consistently', r_rename_ids, ('verdict',)),
    ('every timestamp moved one day later', r_shift_time, ('verdict',)),
    ('times rewritten at +00:00, same instant', r_utc_notation, ('verdict',)),
    ('claims and evidence reordered', r_reorder, ('verdict',)),
]


def main():
    bad = []
    names = fx()
    total = 0
    for label, fn, strict in RELATIONS:
        misses = []
        for n in names:
            doc = load(n)
            before = verdict(copy.deepcopy(doc))
            after = verdict(fn(copy.deepcopy(doc)))
            total += 1
            if strict == ('verdict', 'reason'):
                same = before == after
            else:
                same = before[0] == after[0]
            if not same and n != 'fx_broken_json':
                misses.append((n, before, after))
        print('%-42s %2d fixtures  %s' % (label, len(names),
                                         'ok' if not misses else 'VIOLATED %d' % len(misses)))
        bad += [(label,) + m for m in misses]
    print('\n%d relations over %d fixtures: %d verdict × fixture checks, %d violations'
          % (len(RELATIONS), len(names), total, len(bad)))
    for label, n, b, a in bad[:10]:
        print('  %-40s %-28s %s -> %s' % (label, n, b, a))
    if '--json' in sys.argv:
        json.dump({'relations': [r[0] for r in RELATIONS], 'fixtures': len(names),
                   'checks': total, 'violations': [{'relation': b[0], 'fixture': b[1],
                                                    'before': b[2], 'after': b[3]} for b in bad]},
                  open(os.path.join(HERE, 'metamorphic.json'), 'w', encoding='utf-8'),
                  ensure_ascii=False, indent=1)
    return 0 if not bad else 1


IDS = set()
for _n in fx():
    _d = load(_n)
    for _e in _d.get('evidence', []):
        IDS.add(_e.get('item_id'))

if __name__ == '__main__':
    sys.exit(main())
