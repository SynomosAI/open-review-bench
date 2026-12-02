# -*- coding: utf-8 -*-
"""Contract battery: mutations that must not be accepted.

Each case starts from a fixture the checker passes and changes one thing a
strict reader must refuse. "Refused" means FAIL or NOT EVALUABLE; a PASS is a
survived mutation, a traceback is a contract violation.

    python tools/contract_battery.py            # table + rejection rate
    python tools/contract_battery.py --json     # also writes contract_battery.json
"""
import copy, importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
spec = importlib.util.spec_from_file_location('chk', os.path.join(ROOT, 'check_uc30.py'))
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)

BASE = json.load(open(os.path.join(ROOT, 'fixtures', 'fx_passport_linked.json'), encoding='utf-8'))
AUTH = json.load(open(os.path.join(ROOT, 'fixtures', 'fx_authorized.json'), encoding='utf-8'))


def verdict(doc):
    try:
        return C.check(doc)
    except Exception as e:
        return 'CRASH', '%s: %s' % (type(e).__name__, e), ''


def c01(d):
    d['evidence'][0].pop('produced_by')


def c02(d):
    d['evidence'] = []


def c03(d):
    d['grant']['expires_at'] = '2026-12-10T13:00:00+08:00'      # 05:00Z, before 09:00Z


def c04(d):
    d['evidence'][0]['produced_at'] = '2026-12-10T10:00:00+08:00'  # 02:00Z, before 09:00Z


def c05(d):
    for e in d['evidence']:
        e['produced_by'] = 'h1'
    d['grant']['scope'] = ['prepare-deliverable']


def c06(d):
    d.pop('lifecycle')


def c07(d):
    d['lifecycle'] = {'stage': 'not-applicable'}


def c08(d):
    d['batch']['leaves'].append({'item_id': 'd9', 'artifact_sha256': '0' * 64})


def c09(d):
    d['batch']['leaves'].append({'item_id': 'd9', 'artifact_sha256': '1' * 64})
    d['batch']['root'] = 'sha256:' + C._root([C.leaf_hash(l['item_id'], l['artifact_sha256'])
                                             for l in d['batch']['leaves']])


def c10(d):
    d['batch']['leaves'][0]['proof'] = ['2' * 64]


def c11(d):
    d['registry']['members'].append({'member_id': 'a3', 'kind': 'agent', 'role': 'accept-all'})
    d['registry']['registry_root'] = C.root_of(d['registry']['members'])


def c12(d):
    d['claims']['d1'] = {'claim': ' ', 'source': ' '}


def c13(d):
    d['claims']['d1'] = {'claim': 'ok', 'source': 'note'}


def c14(d):
    d['evidence'][0]['state_version'] = 'psv-9999'
    d['lifecycle']['predecessor_digest'] = 'not-a-digest'


def c15(d):
    d['lifecycle']['provided']['batch_record'] = 'd1'


def c16(d):
    d['lifecycle']['stage'] = 'labeling'


def c17(d):
    d['evidence'][0]['authority_ref'] = 'g-2'


def c18(d):
    d['evidence'].append(dict(d['evidence'][1], item_id='d1'))


def c19(d):
    d['evidence'][0]['produced_at'] = '2026-11-26T19:00:00+09:00'   # 10:00Z, after the 09:00Z commit


def c20(d):
    d['evidence'][0]['produced_at'] = '2026-11-26T09:00:00+09:00'   # 00:00Z, before the 09:00Z commit


# C21-C25 exist because a reason-code audit found five codes no case could reach.
# A code nothing can trigger is either dead or untested, and a reader cannot tell
# which from the source alone.

def c21(d):
    d['batch'].pop('root', None)          # the set is unbound: BATCH_ROOT_ABSENT


def c22(d):
    target = d['lifecycle']['provided'][sorted(d['lifecycle']['provided'])[0]]
    for e in d['evidence']:
        if e['item_id'] == target:
            e.pop('declared_type', None)  # a binding nothing can be compared to


def c23(d):
    d['evidence'][0]['kind'] = 'audit-memo'   # outside the taxonomy


def c24(d):
    d['evidence'][0].pop('produced_at', None)  # no instant to compare: ORDER_UNSTATED


def c25(d):
    d['lifecycle'].pop('predecessor_digest', None)
    d['evidence'][0]['state_version'] = 'psv-0002'   # a successor with no predecessor


def _chain(d, size):
    hs = [C.leaf_hash(l['item_id'], l['artifact_sha256']) for l in d['batch']['leaves']]
    d['batch']['prev'] = {'size': size, 'root': 'sha256:' + C._root(hs[:size]),
                          'proof': C._consistency(size, hs)}


def c26(d):
    _chain(d, 2)          # a batch that really does extend the one before it


def c27(d):
    # The proof is a real one for this tree, but the old root it is checked against
    # belongs to a different history: local membership still holds, the chain does not.
    hs = [C.leaf_hash(l['item_id'], l['artifact_sha256']) for l in d['batch']['leaves']]
    other = list(hs)
    other[0] = C.leaf_hash('d1', '9' * 64)
    d['batch']['prev'] = {'size': 2, 'root': 'sha256:' + C._root(other[:2]),
                          'proof': C._consistency(2, hs)}


def c28(d):
    d['batch']['prev'] = {'root': 'not-a-tree-head', 'proof': []}   # no size, no digest


# ---- signed tree heads: a client that trusts a key, not the record ----

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

KEY = Ed25519PrivateKey.generate()
C.STH_KEY = KEY.public_key().public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo)


def _head(d, size, signer=None, claimed_size=None):
    hs = [C.leaf_hash(l['item_id'], l['artifact_sha256']) for l in d['batch']['leaves']]
    root = C._root(hs[:size])
    ts = 1765000000000
    sig = (signer or KEY).sign(C.sth_input(size, root, ts)).hex()
    kid = C.key_id_of((signer or KEY).public_key().public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo))
    return {'tree_size': claimed_size or size, 'root': 'sha256:' + root, 'key_id': kid,
            'timestamp': ts, 'signature': sig}


def c29(d):
    _chain(d, 2)
    d['batch']['prev']['sth'] = _head(d, 2)


def c30(d):
    _chain(d, 2)
    d['batch']['prev']['sth'] = _head(d, 2, signer=Ed25519PrivateKey.generate())


def c31(d):
    _chain(d, 3)
    d['batch']['prev']['sth'] = _head(d, 2, claimed_size=3)


def c32(d):
    _chain(d, 2)
    d['batch']['prev']['sth'] = _head(d, 2)
    C.STH_KEY = None       # a head nobody is asked to trust is a head nobody can check


def c33(d):
    _chain(d, 2)
    d['batch']['prev']['sth'] = _head(d, 2)
    d['batch']['prev']['sth']['key_id'] = C.key_id_of(
        Ed25519PrivateKey.generate().public_key().public_bytes(
            Encoding.PEM, PublicFormat.SubjectPublicKeyInfo))


def c34(d):
    _chain(d, 2)
    head = _head(d, 2)
    head.pop('key_id')      # a head that names no key cannot be attributed
    d['batch']['prev']['sth'] = head


CASES = [
    ('C01 structure: drop produced_by', BASE, c01),
    ('C02 structure: empty evidence', BASE, c02),
    ('C03 time: expired 13:00+08:00', BASE, c03),
    ('C04 time: legal 10:00+08:00', BASE, c04),
    ('C05 scope: all producers human, scope narrow', BASE, c05),
    ('C06 lifecycle: block removed', BASE, c06),
    ('C07 lifecycle: not-applicable without a reason', BASE, c07),
    ('C08 batch: orphan artefact appended', BASE, c08),
    ('C09 batch: root re-frozen with a new leaf', BASE, c09),
    ('C10 batch: leaf proof that misses the root', AUTH, c10),
    ('C11 registry: member added, root re-frozen', BASE, c11),
    ('C12 claims: blank claim and source', BASE, c12),
    ('C13 claims: one-character claim', BASE, c13),
    ('C14 state: psv-9999 and a non-digest predecessor', BASE, c14),
    ('C15 stage: requirement bound to another type', BASE, c15),
    ('C16 stage: unknown stage name', BASE, c16),
    ('C17 authority: item cites another grant', AUTH, c17),
    ('C18 duplicate: same item across both tables', AUTH, c18),
    ('C19 order: produced after commit, written +09:00', AUTH, c19),
    ('C20 order: legal time written +09:00', AUTH, c20),
    ('C21 batch: no root at all', BASE, c21),
    ('C22 stage: requirement target declares no type', BASE, c22),
    ('C23 evidence: a kind outside the taxonomy', BASE, c23),
    ('C24 order: no production instant at all', BASE, c24),
    ('C25 state: a successor with no predecessor digest', BASE, c25),
    ('C26 batch: a batch that extends the one before it', AUTH, c26),
    ('C27 batch: an entry rewritten under an old proof', AUTH, c27),
    ('C28 batch: a prev that states no size and no digest', AUTH, c28),
    ('C29 sth: a head signed by the key this run trusts', AUTH, c29),
    ('C30 sth: a head signed by another key', AUTH, c30),
    ('C31 sth: a head that covers a different leaf count', AUTH, c31),
    ('C32 sth: a head, but no trusted key supplied', AUTH, c32),
    ('C33 sth: a head naming another key id', AUTH, c33),
    ('C34 sth: a head with no key id at all', AUTH, c34),
]

UNVERIFIABLE = {'C09', 'C11'}   # need an external anchor to catch, not a better self-check
MUST_PASS = {'C04', 'C20', 'C26', 'C29'}   # legal records: a refusal here would be a false reject


def main():
    rows = {'refused': 0, 'must_refuse': 0, 'pass_kept': 0, 'must_pass': 0}
    out = []
    for cid, src, fn in CASES:
        doc = copy.deepcopy(src)
        key = C.STH_KEY
        fn(doc)
        v, r, _ = verdict(doc)
        C.STH_KEY = key
        caught = v in ('FAIL', 'NOT EVALUABLE')
        cid0 = cid.split()[0]
        if cid0 in MUST_PASS:
            rows['must_pass'] += 1
            rows['pass_kept'] += 1 if v == 'PASS' else 0
            note = 'kept as pass' if v == 'PASS' else 'FALSE REJECT'
        elif cid0 in UNVERIFIABLE:
            note = 'survives; needs an external anchor'
        else:
            rows['must_refuse'] += 1
            rows['refused'] += 1 if caught else 0
            note = 'refused' if caught else 'SURVIVED'
        out.append({'case': cid, 'verdict': v, 'reason': r, 'note': note,
                    'unverifiable_without_anchor': cid in UNVERIFIABLE})
        print('%-58s %-14s %-38s %s' % (cid, v, r, note))
    print('\ncontract refusals %d/%d = %.0f%% | legal records kept %d/%d | unverifiable by design: %d'
          % (rows['refused'], rows['must_refuse'], 100.0 * rows['refused'] / max(1, rows['must_refuse']),
             rows['pass_kept'], rows['must_pass'], len(UNVERIFIABLE)))
    if '--json' in sys.argv:
        json.dump({'version': C.VERSION, 'cases': out, **rows},
                  open(os.path.join(HERE, 'contract_battery.json'), 'w', encoding='utf-8'),
                  ensure_ascii=False, indent=1)
    return 0 if rows['refused'] == rows['must_refuse'] and rows['pass_kept'] == rows['must_pass'] else 1


if __name__ == '__main__':
    sys.exit(main())
