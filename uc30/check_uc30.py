# -*- coding: utf-8 -*-
"""UC30 checker, second generation (v1.1.0).

    python check_uc30.py --self-test       # every fixture against EXPECTED.json
    python check_uc30.py --report          # full per-field report
    python check_uc30.py --metric          # decision rate, correctly counted
    python check_uc30.py --fields          # field x fixture matrix
    python check_uc30.py --stable-check    # same digest twice, or red
    python check_uc30.py --receipt         # UNSIGNED receipt over the run
    python check_uc30.py --replay <receipt>  # does this suite still produce that receipt
    python check_uc30.py fixtures/fx_authorized.json

What changed from v1.0 (see docs/CHANGELOG.md):
  * structure is validated before any semantic field is judged; a missing key
    is FAIL/STRUCTURE_INVALID, never a traceback;
  * every timestamp is parsed to UTC, never compared as a string;
  * an absent `lifecycle` block is NOT EVALUABLE, not seven silent oks;
  * scope is checked for every producer, human or agent;
  * `batch.root` binds the leaves (RFC 9162 tree hash), so an unclaimed artefact
    changes the root and is caught; inclusion proofs are verified when present;
  * a stage requirement must point at an item that declares that type;
  * the checker carries a version and a semantics id.

No signature verification, no network, no production data. A verdict here is a
computation, not a record: this checker does not sign and does not claim to.
"""
import hashlib, json, os, re, struct, sys
from datetime import datetime, timezone

VERSION = '1.1.0'
SEMANTICS = 'uc30-record/1.1'

STATE_RE = re.compile(r'psv-[0-9]{1,4}')
HEX64 = re.compile(r'[0-9a-f]{64}')

HERE = os.path.dirname(os.path.abspath(__file__))


def _out_dir():
    """Where a run writes its own reports. Default: beside the script, as before.

    ORB_REPORT_DIR exists so that CI can run every check against the tree and
    leave the tree exactly as it found it: a run that rewrites the artefact it
    is checking cannot be told apart from a real change in git status.
    """
    return os.environ.get('ORB_REPORT_DIR') or HERE
FX = os.path.join(HERE, 'fixtures')
SCHEMA = os.path.join(HERE, 'uc30-record.schema.json')

# The bytes of this file, so a receipt can name the exact build that produced it.
# A receipt is a statement about a computation; a statement that does not say which
# program computed it cannot be replayed by anyone who has a different copy.
CHECKER_PATH = 'uc30/check_uc30.py'
# Line endings are normalised before hashing: a Windows checkout with autocrlf
# rewrites CRLF into the file, and the same source must carry the same identity
# on every platform, or no receipt replays across machines.
CHECKER_SHA = hashlib.sha256(
    open(os.path.join(HERE, 'check_uc30.py'), 'rb').read().replace(b'\r\n', b'\n')
).hexdigest()

NEED = {'draft-deliverable': 'prepare-deliverable',
        'verification-note': 'record-verification',
        'release-block-decision': 'accountable-release'}

SEQ = ['structure', 'registry_root', 'duplicate_item', 'inclusion', 'claim', 'state_version',
       'grantee_enrolled', 'scope_present', 'grant_current', 'producer_enrolled',
       'authority_ref', 'scope_covers_act', 'order',
       'stage_declared', 'stage_evidence', 'stage_trace', 'stakeholder_evidence',
       'jurisdiction_evidence', 'passport_subject', 'verifier_declared']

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


# ---------- primitives ----------

def canon(o):
    return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False)


def sha256_hex(b):
    return hashlib.sha256(b).hexdigest()


def root_of(members):
    return 'sha256:' + sha256_hex(canon(members).encode('utf-8'))


def when(s):
    """Parse an RFC 3339 timestamp to UTC. Naive or unparseable input raises ValueError."""
    if not isinstance(s, str):
        raise ValueError('not a string')
    d = datetime.fromisoformat(s.replace('Z', '+00:00'))
    if d.tzinfo is None:
        raise ValueError('no timezone')
    return d.astimezone(timezone.utc)


def leaf_hash(item_id, digest):
    return sha256_hex(b'\x00' + (str(item_id) + ':' + str(digest)).encode('utf-8'))


def _h(a, b):
    return sha256_hex(b'\x01' + bytes.fromhex(a) + bytes.fromhex(b))


def _root(hs):
    if not hs:
        return None
    if len(hs) == 1:
        return hs[0]
    k = 1
    while k * 2 < len(hs):
        k *= 2
    return _h(_root(hs[:k]), _root(hs[k:]))


def _proof(i, hs):
    if len(hs) == 1:
        return []
    k = 1
    while k * 2 < len(hs):
        k *= 2
    if i < k:
        return _proof(i, hs[:k]) + [_root(hs[k:])]
    return _proof(i - k, hs[k:]) + [_root(hs[:k])]


def verify_proof(index, size, leaf, proof, root):
    """RFC 9162 style inclusion verification over an unordered-by-index leaf set."""
    if size <= 0 or index < 0 or index >= size:
        return False
    fn, sn, r = index, size - 1, leaf
    for p in proof:
        if sn == 0:
            return False
        if fn & 1 or fn == sn:
            r = _h(p, r)
            while not (fn & 1) and fn != 0:
                fn >>= 1
                sn >>= 1
        else:
            r = _h(r, p)
        fn >>= 1
        sn >>= 1
    return sn == 0 and r == root


def _consistency(m, hs, b=True):
    """RFC 9162 consistency proof: the first m leaves are a prefix of this tree."""
    n = len(hs)
    if m == n:
        return [] if b else [_root(hs)]
    k = 1
    while k * 2 < n:
        k *= 2
    if m <= k:
        return _consistency(m, hs[:k], b) + [_root(hs[k:])]
    return _consistency(m - k, hs[k:], False) + [_root(hs[:k])]


def verify_consistency(m, n, first, second, proof):
    """RFC 9162 §2.1.4.2: the tree of size n extends the one of size m."""
    if m > n or m == 0:
        return False
    if m == n:
        return not proof and first == second
    if not proof:
        return False
    path = list(proof)
    if m & (m - 1) == 0:          # exact power of two: the old root is a node of the new tree
        path = [first] + path
    fn, sn = m - 1, n - 1
    while fn & 1:
        fn >>= 1
        sn >>= 1
    fr = sr = path[0]
    for c in path[1:]:
        if sn == 0:
            return False
        if fn & 1 or fn == sn:
            fr = _h(c, fr)
            sr = _h(c, sr)
            while fn != 0 and not (fn & 1):
                fn >>= 1
                sn >>= 1
        else:
            sr = _h(sr, c)
        fn >>= 1
        sn >>= 1
    return sn == 0 and fr == first and sr == second


# ---------- signed tree head (RFC 6962 3.5) ----------

STH_KEY = None      # PEM bytes of the tree-head signer this run is told to trust


def sth_input(tree_size, root_hex, timestamp):
    """The exact bytes a tree head signs: version, signature type, time, size, root."""
    return (b'\x00\x01' + struct.pack('>Q', int(timestamp))
            + struct.pack('>Q', int(tree_size)) + bytes.fromhex(root_hex))


def key_id_of(key_pem):
    """RFC 6962 3.2: an log's id is SHA-256 over its public key as DER SPKI."""
    from cryptography.hazmat.primitives.serialization import load_pem_public_key, Encoding, PublicFormat
    return sha256_hex(load_pem_public_key(key_pem).public_bytes(
        Encoding.DER, PublicFormat.SubjectPublicKeyInfo))


def verify_sth(sth, key_pem):
    """True only if the signature over the RFC 6962 structure checks out."""
    if not key_pem:
        return None
    try:
        from cryptography.hazmat.primitives.serialization import load_pem_public_key
        from cryptography.exceptions import InvalidSignature
    except ImportError:
        return None
    try:
        key = load_pem_public_key(key_pem)
        root = str(sth['root'])
        root = root[7:] if root.startswith('sha256:') else root
        msg = sth_input(sth['tree_size'], root, sth['timestamp'])
        key.verify(bytes.fromhex(sth['signature']), msg)
        return True
    except (InvalidSignature, ValueError, TypeError, KeyError):
        return False


# ---------- structure ----------

def carrier(doc):
    """Carrier-level check only: is this a record at all?

    The strict JSON Schema (uc30-record.schema.json) is for authors and publishers.
    The judge must never collapse every defect into one code, so it checks the
    carrier here and gives each absent field its own reason code below. A broken
    carrier is a FAIL, never a traceback.
    """
    if not isinstance(doc, dict):
        return 'document is not an object'
    for k in ('batch', 'registry', 'claims', 'grant'):
        if not isinstance(doc.get(k), dict):
            return 'missing or wrong type: %s' % k
    if not isinstance(doc.get('evidence'), list) or not doc['evidence']:
        return 'missing or empty: evidence'
    if not isinstance(doc['registry'].get('members'), list) or not doc['registry']['members']:
        return 'missing or empty: registry.members'
    if not isinstance(doc['batch'].get('leaves'), list) or not doc['batch']['leaves']:
        return 'missing or empty: batch.leaves'
    for i, e in enumerate(doc['evidence']):
        if not isinstance(e, dict) or not isinstance(e.get('item_id'), str) or not e['item_id']:
            return 'evidence item %d has no item_id' % i
    for i, l in enumerate(doc['batch']['leaves']):
        if not isinstance(l, dict) or not isinstance(l.get('item_id'), str) or not l['item_id']:
            return 'batch leaf %d has no item_id' % i
    for e in doc['evidence']:
        if 'produced_at' in e:
            try:
                when(e['produced_at'])
            except Exception as ex:
                return 'evidence %s produced_at is not RFC3339 with a zone (%s)' % (e['item_id'], ex)
    for k in ('committed_at',):
        if k not in doc['batch']:
            return 'batch is missing %s' % k
    for k in ('grant_id', 'grantee', 'scope', 'expires_at'):
        if k not in doc['grant']:
            return 'grant is missing %s' % k
    if not isinstance(doc['grant']['scope'], list):
        return 'grant.scope is not an array'
    for k, where in (('committed_at', 'batch'), ('expires_at', 'grant'), ('issued_at', 'grant')):
        if where in doc and k in doc[where]:
            try:
                when(doc[where][k])
            except Exception as ex:
                return '%s.%s is not RFC3339 with a zone (%s)' % (where, k, ex)
    return None


def structure(doc):
    """Return (ok, detail)."""
    why = carrier(doc)
    return (False, why) if why else (True, 'carrier valid; strict schema applied separately')


# ---------- fields ----------

def sth_verdict(sth, m, prev_root):
    """A tree head the client is told to trust must cover the same root the record claims."""
    try:
        size, root, ts = int(sth['tree_size']), str(sth['root'])[7:], int(sth['timestamp'])
        sig = str(sth['signature'])
    except (KeyError, TypeError, ValueError):
        return ('ne', 'STH_UNVERIFIABLE', 'batch.prev.sth is not a tree head this judge can read')
    if size != m or root != prev_root:
        return ('fail', 'STH_MISMATCH',
                'the signed head covers %d leaves / %s, the record claims %d / %s'
                % (size, root[:12], m, prev_root[:12]))
    claimed_key = str(sth.get('key_id') or '')
    if not claimed_key:
        return ('ne', 'STH_KEY_ID_ABSENT',
                'the head does not name the key it came from, so it cannot be attributed to any one signer')
    ok = verify_sth({'tree_size': size, 'root': root, 'timestamp': ts, 'signature': sig},
                    STH_KEY)
    if ok is None:
        return ('ne', 'STH_UNVERIFIABLE',
                'no trusted key was supplied, or cryptography is unavailable: the head cannot be checked')
    if ok is False:
        return ('fail', 'STH_INVALID', 'the tree head signature does not verify under the supplied key')
    try:
        actual = key_id_of(STH_KEY)
    except Exception:
        actual = None
    if actual and claimed_key.lower() != actual.lower():
        return ('fail', 'STH_KEY_ID_MISMATCH',
                'the head names key %s, the key supplied is %s'
                % (claimed_key[:12], actual[:12]))
    return ('ok', None, 'signed head covers %d leaves; the chain is anchored to a key this run trusts' % m)


def fields(doc):
    """Return {field: (status, code, detail)}; status is ok / fail / ne."""
    out = {}
    ok, why = structure(doc)
    out['structure'] = ('ok', None, why) if ok else ('fail', 'STRUCTURE_INVALID', why)
    if not ok:
        for k in SEQ[1:]:
            out[k] = ('ne', 'STRUCTURE_INVALID', 'not judged: the carrier is broken')
        return out

    reg = doc['registry']
    members = reg['members']
    ids = {m.get('member_id') for m in members}
    ev = doc['evidence']
    batch = doc['batch']
    leaves = batch['leaves']
    g = doc['grant']
    committed = when(batch['committed_at'])

    out['registry_root'] = ('ok', None, '') if root_of(members) == reg.get('registry_root') \
        else ('fail', 'REGISTRY_ROOT_MISMATCH', 'roster does not hash to its declared root')

    dup = len({e['item_id'] for e in ev}) != len(ev) or len({l['item_id'] for l in leaves}) != len(leaves)
    out['duplicate_item'] = ('fail', 'DUPLICATE_ITEM', 'the same item id appears twice') if dup \
        else ('ok', None, '')

    # inclusion: the item's bytes must be the leaf's bytes, and the leaf must be under the declared root
    lh = [leaf_hash(l['item_id'], l.get('artifact_sha256') or '') for l in leaves]
    declared_root = batch.get('root')
    computed_root = ('sha256:' + _root(lh)) if lh else None
    says = {}
    for l in leaves:
        says.setdefault(l['item_id'], []).append(l.get('artifact_sha256') or '')
    bad = [e['item_id'] for e in ev
           if len(says.get(e['item_id']) or []) != 1 or says[e['item_id']][0] != (e.get('artifact_sha256') or '')]
    if bad:
        out['inclusion'] = ('fail', 'INCLUSION_MISMATCH',
                            'item %s is not the artefact in the committed batch' % bad[0])
    elif not declared_root:
        out['inclusion'] = ('ne', 'BATCH_ROOT_ABSENT',
                            'batch declares no root, so membership cannot be checked')
    elif declared_root != computed_root:
        out['inclusion'] = ('fail', 'BATCH_ROOT_MISMATCH',
                            'declared root is not the tree over the leaves (root binds the set)')
    else:
        idx = {l['item_id']: i for i, l in enumerate(leaves)}
        proofs = [l for l in leaves if 'proof' in l]
        broken = []
        for l in proofs:
            i = idx[l['item_id']]
            if not verify_proof(i, len(leaves), leaf_hash(l['item_id'], l.get('artifact_sha256') or ''),
                                l['proof'], declared_root[7:]):
                broken.append(l['item_id'])
        prev = batch.get('prev')
        if broken:
            out['inclusion'] = ('fail', 'INCLUSION_PROOF_INVALID',
                                'leaf %s has a proof that does not reach the root' % broken[0])
        elif isinstance(prev, dict):
            try:
                m = int(prev.get('size'))
                first = str(prev.get('root') or '')[7:]
                proof = list(prev.get('proof') or [])
            except (TypeError, ValueError):
                out['inclusion'] = ('ne', 'CONSISTENCY_UNSTATED',
                                    'batch.prev does not state a size, a root and a proof')
            else:
                if str(prev.get('root') or '')[:7] != 'sha256:':
                    out['inclusion'] = ('fail', 'CONSISTENCY_INVALID',
                                        'prev root is not a sha256 tree head')
                elif not verify_consistency(m, len(leaves), first, computed_root[7:], proof):
                    out['inclusion'] = ('fail', 'CONSISTENCY_INVALID',
                                        'this batch does not extend the one before it (m=%d, n=%d)'
                                        % (m, len(leaves)))
                else:
                    out['inclusion'] = ('ok', None, 'root matches the leaf set and extends %d leaves' % m)
                sth = prev.get('sth')
                if isinstance(sth, dict) and out['inclusion'][0] == 'ok':
                    out['inclusion'] = sth_verdict(sth, m, first)
        else:
            out['inclusion'] = ('ok', None, 'root matches the leaf set')

    claims = doc['claims']
    bad = [e['item_id'] for e in ev
           if not str((claims.get(e['item_id']) or {}).get('claim') or '').strip()
           or not str((claims.get(e['item_id']) or {}).get('source') or '').strip()]
    thin = [e['item_id'] for e in ev
            if (claims.get(e['item_id']) or {}).get('claim')
            and len(str(claims[e['item_id']]['claim']).strip()) < 8]
    if bad:
        out['claim'] = ('fail', 'CLAIM_UNMAPPED', 'item %s has no written claim with a source' % bad[0])
    elif thin:
        out['claim'] = ('fail', 'CLAIM_TOO_THIN',
                        'item %s carries a claim of fewer than 8 characters' % thin[0])
    else:
        out['claim'] = ('ok', None, '')

    missing = [e['item_id'] for e in ev if not e.get('state_version')]
    malformed = [e['item_id'] for e in ev
                 if e.get('state_version') and not (isinstance(e['state_version'], str)
                                                    and STATE_RE.fullmatch(e['state_version']))]
    if missing:
        out['state_version'] = ('fail', 'STATE_VERSION_MISSING',
                                'item %s carries no process-state version' % missing[0])
    elif malformed:
        item = next(e for e in ev if e['item_id'] == malformed[0])
        out['state_version'] = ('fail', 'STATE_VERSION_MALFORMED',
                                'item %s carries version %r, which is not of the form psv-NNN'
                                % (malformed[0], item['state_version']))
    else:
        out['state_version'] = ('ok', None, '')
    out['grantee_enrolled'] = ('ok', None, '') if g['grantee'] in ids \
        else ('ne', 'AUTHORITY_NOT_CURRENT', 'grantee is not an enrolled member')
    out['scope_present'] = ('ok', None, '') if g['scope'] else \
        ('ne', 'AUTHORITY_NOT_CURRENT', 'grant carries no scope')

    current = when(g['expires_at']) > committed
    out['grant_current'] = ('ok', None, '') if current else \
        ('ne', 'AUTHORITY_NOT_CURRENT',
         'grant expired at %s UTC, before commit at %s UTC'
         % (when(g['expires_at']).isoformat(), committed.isoformat()))

    bad = [e for e in ev if not e.get('produced_by') or e.get('produced_by') not in ids]
    out['producer_enrolled'] = ('ne', 'PRODUCER_NOT_ENROLLED',
                                'producer %r is not an enrolled member' % (bad[0].get('produced_by'),)) \
        if bad else ('ok', None, '')

    bad = [e for e in ev if e.get('authority_ref') != g['grant_id']]
    out['authority_ref'] = ('ne', 'AUTHORITY_NOT_CURRENT',
                            'item %s cites grant %r, run cites %s'
                            % (bad[0]['item_id'], bad[0].get('authority_ref'), g['grant_id'])) \
        if bad else ('ok', None, '')

    scope = g['scope']
    bad = [e for e in ev if NEED.get(e.get('kind')) and NEED[e.get('kind')] not in scope]
    unknown = [e for e in ev if NEED.get(e.get('kind')) is None]
    if bad:
        out['scope_covers_act'] = ('fail', 'SCOPE_NOT_COVERING',
                                   'item %s (%s) needs %s, grant scope is %s'
                                   % (bad[0]['item_id'], bad[0].get('produced_by'),
                                      NEED[bad[0].get('kind')], scope))
    elif unknown:
        out['scope_covers_act'] = ('ne', 'KIND_NOT_IN_TAXONOMY',
                                   'kind %r has no required act in this taxonomy' % (unknown[0].get('kind'),))
    else:
        out['scope_covers_act'] = ('ok', None, '')

    dated = [e for e in ev if e.get('produced_at')]
    undated = [e for e in ev if not e.get('produced_at')]
    bad = [e for e in dated if when(e['produced_at']) > committed]
    if bad:
        out['order'] = ('fail', 'ORDER', 'item %s was produced after the batch commit' % bad[0]['item_id'])
    elif undated:
        out['order'] = ('ne', 'ORDER_UNSTATED', 'item %s carries no produced_at' % undated[0]['item_id'])
    else:
        out['order'] = ('ok', None, '')

    # --- lifecycle (declared stages) ---
    lc = doc.get('lifecycle') or {}
    ev_ids = {e['item_id'] for e in ev}
    life_keys = ('stage_declared', 'stage_evidence', 'stage_trace',
                 'stakeholder_evidence', 'jurisdiction_evidence',
                 'passport_subject', 'verifier_declared')
    if not lc:
        for k in life_keys:
            out[k] = ('ne', 'LIFECYCLE_ABSENT',
                      'the record declares no lifecycle, so this field cannot be judged')
        return out
    if lc.get('stage') == 'not-applicable':
        if str(lc.get('why') or '').strip():
            for k in life_keys:
                out[k] = ('na', 'LIFECYCLE_NOT_APPLICABLE',
                          'declared not applicable: %s' % str(lc['why']).strip()[:80])
        else:
            for k in life_keys:
                out[k] = ('ne', 'LIFECYCLE_NOT_APPLICABLE_UNREASONED',
                          'declared not applicable without a reason')
        return out

    stage = lc.get('stage')
    req = lc.get('requirements') or []
    prov = lc.get('provided') or {}
    if stage not in STAGES or not isinstance(req, list) or not req:
        out['stage_declared'] = ('fail', 'STAGE_UNKNOWN',
                                 'lifecycle.stage %r or requirements missing' % stage)
        out['stage_evidence'] = ('ne', 'STAGE_UNKNOWN', 'not judged: stage is not declared')
    else:
        out['stage_declared'] = ('ok', None, '')
        miss, unbound, mismatch = [], [], []
        by_item = {e['item_id']: e for e in ev}
        for r in req:
            target = prov.get(r)
            if target not in ev_ids:
                miss.append(r)
                continue
            item = by_item[target]
            dt = item.get('declared_type')
            if not dt:
                unbound.append(r)
            elif dt != r:
                mismatch.append('%s->%s' % (r, dt))
        if miss:
            out['stage_evidence'] = ('fail', 'STAGE_EVIDENCE_MISSING',
                                     'stage %s is missing %s' % (stage, ','.join(miss)))
        elif mismatch:
            out['stage_evidence'] = ('fail', 'STAGE_EVIDENCE_TYPE_MISMATCH',
                                     'requirement bound to an item that declares another type: %s'
                                     % mismatch[0])
        elif unbound:
            out['stage_evidence'] = ('ne', 'EVIDENCE_TYPE_UNBOUND',
                                     'requirement %s points at an item that declares no type' % unbound[0])
        else:
            out['stage_evidence'] = ('ok', None, '')

    pred = lc.get('predecessor')
    dig = lc.get('predecessor_digest')
    if stage != 'concept' and not pred:
        out['stage_trace'] = ('ne', 'STAGE_TRACE_MISSING',
                              'stage %s declares no predecessor record' % stage)
    elif stage != 'concept' and not dig:
        out['stage_trace'] = ('fail', 'PREDECESSOR_DIGEST_MISSING',
                              'stage %s names a predecessor without a digest' % stage)
    elif dig and not re.fullmatch(r'sha256:[0-9a-f]{64}', str(dig)):
        out['stage_trace'] = ('fail', 'PREDECESSOR_DIGEST_MALFORMED',
                              'predecessor_digest is not sha256:<64 hex>')
    else:
        out['stage_trace'] = ('ok', None, '')

    stake = lc.get('stakeholders') or []
    sev = lc.get('stakeholder_evidence') or {}
    miss = [x for x in stake if x not in sev or sev[x] not in ev_ids]
    out['stakeholder_evidence'] = ('fail', 'STAKEHOLDER_EVIDENCE_MISSING',
                                   'stakeholder %s has no evidence item' % miss[0]) if miss \
        else ('ok', None, '')

    juris = lc.get('jurisdictions') or []
    jev = lc.get('jurisdiction_evidence') or {}
    jmiss = [j for j in juris if j not in jev or jev[j] not in ev_ids]
    out['jurisdiction_evidence'] = ('fail', 'JURISDICTION_EVIDENCE_MISSING',
                                    'jurisdiction %s has no evidence item' % jmiss[0]) if jmiss \
        else ('ok', None, '')

    sid, pr = lc.get('subject_id'), lc.get('passport_root')
    if not sid and not pr:
        out['passport_subject'] = ('ok', None, '')
    elif not sid or not pr:
        out['passport_subject'] = ('fail', 'PASSPORT_MISMATCH',
                                   'subject_id and passport_root must appear together')
    elif not re.fullmatch(r'sha256:[0-9a-f]{64}', str(pr)):
        out['passport_subject'] = ('fail', 'PASSPORT_MISMATCH', 'passport_root is not sha256:<64 hex>')
    else:
        out['passport_subject'] = ('ok', None, '')

    v = lc.get('verifier')
    if not v:
        out['verifier_declared'] = ('ok', None, '')
    elif not isinstance(v, dict) or not v.get('implementation') or not v.get('version'):
        out['verifier_declared'] = ('fail', 'VERIFIER_INCOMPLETE',
                                    'verifier needs implementation and version')
    else:
        out['verifier_declared'] = ('ok', None, '')
    return out


def check(doc):
    # A judge that raises on a malformed record has not refused it; it has stopped. A mutation run over
    # 330 field substitutions found 31 that escaped as TypeError or ValueError -- a proof that was a
    # string, a null where a list belonged -- because structure() checks the parts it knows about and
    # cannot anticipate every type. The wrapper is not a substitute for those checks: it is the promise
    # that whatever they miss, the verdict is still one of the four and never an exception. The message
    # says "could not be read", so a wrapper that hides a real bug is visible as a wrapper.
    try:
        return _check(doc)
    except Exception as ex:
        return 'FAIL', 'STRUCTURE_INVALID', 'the record could not be read: %s: %s' % (type(ex).__name__, ex)


def _check(doc):
    f = fields(doc)
    for k in SEQ:
        if f[k][0] == 'fail':
            return 'FAIL', f[k][1], f[k][2]
    for k in SEQ:
        if f[k][0] == 'ne':
            return 'NOT EVALUABLE', f[k][1], f[k][2]
    return 'PASS', None, 'all %d fields hold at %s' % (len(SEQ), doc['batch']['committed_at'])


def one(p, quiet=False):
    try:
        doc = json.load(open(p, encoding='utf-8'))
    except Exception as ex:
        v, r, d = 'FAIL', 'STRUCTURE_INVALID', 'not JSON: %s' % ex
    else:
        v, r, d = check(doc)
    if not quiet:
        print('%-14s %-32s %-32s %s' % (v, os.path.basename(p), r or '-', d))
    return v, r


def _exp():
    return json.load(open(os.path.join(FX, 'EXPECTED.json'), encoding='utf-8'))['expected']


def self_test():
    exp = _exp()
    ok = 0
    for row in exp:
        v, r = one(os.path.join(FX, row['case'] + '.json'), quiet=True)
        same = (v == row['verdict'] and r == row['reason'])
        ok += 1 if same else 0
        if not same:
            print('   %-40s expected %s/%s, got %s/%s' % (row['case'], row['verdict'], row['reason'], v, r))
    print('self-test %d/%d as expected' % (ok, len(exp)))
    b = boundaries()
    print('boundaries %d/%d held' % (b[0], b[1]))
    i = input_digest_cases()
    print('input digest %d/%d held' % (i[0], i[1]))
    return 0 if (ok == len(exp) and b[0] == b[1] and i[0] == i[1]) else 1


def boundaries():
    """The edges of the two proof verifiers, called directly.

    A record-level fixture can reach most of a proof check but not its degenerate cases:
    an empty tree, an index equal to the size, a negative index, m == n, m > n. Those are
    exactly where a verifier written on autopilot says yes. They are checked here, on the
    functions, because a fixture has to carry a batch to say anything at all.
    """
    hs = [leaf_hash('d%d' % i, '%064x' % i) for i in range(8)]
    leaf = hs[0]
    one = _root([leaf])
    cases = [
        ('a single-leaf tree verifies', verify_proof(0, 1, leaf, [], one), True),
        ('an empty tree is refused', verify_proof(0, 0, leaf, [], one), False),
        ('an index at the size is refused', verify_proof(1, 1, leaf, [], one), False),
        ('a negative index is refused', verify_proof(-1, 1, leaf, [], one), False),
        ('the trivial extension is accepted',
         verify_consistency(8, 8, _root(hs), _root(hs), []), True),
        ('m > n is refused', verify_consistency(9, 8, _root(hs), _root(hs), []), False),
        ('an empty consistency proof is refused',
         verify_consistency(4, 8, _root(hs[:4]), _root(hs), []), False),
        ('a proof from a shifted tree is refused',
         verify_consistency(4, 8, _root(hs[:4]), _root(hs[1:]), _consistency(4, hs)), False),
    ]
    good = 0
    for name, got, want in cases:
        if got == want:
            good += 1
        else:
            print('   boundary %-38s expected %s, got %s' % (name, want, got))
    return good, len(cases)


def input_digest_cases():
    """What the inputs root has to react to, built on copies so the real fixtures stay put.

    Four changes that a digest claiming to cover "the inputs" must notice: one byte
    inside a file, one file removed, one file added, one file renamed with its bytes
    unchanged. The last one is the interesting one: a root over contents alone would
    not move, and a reader could swap a fixture's name without the receipt noticing.
    """
    import shutil
    import tempfile
    tmp = tempfile.mkdtemp(prefix='uc30-inp-')
    base, n = _inputs_digest()
    cases = []

    same, n2 = _inputs_digest()
    cases.append(('the same bytes give the same root', (same == base and n2 == n), True))

    def fresh():
        d = tempfile.mkdtemp(dir=tmp)
        for name in os.listdir(FX):
            src = os.path.join(FX, name)
            if os.path.isfile(src):
                shutil.copy2(src, os.path.join(d, name))
        return d

    d = fresh()
    victim = os.path.join(d, sorted(os.listdir(d))[0])
    b = bytearray(open(victim, 'rb').read())
    b[0] = b[0] ^ 0x01
    open(victim, 'wb').write(bytes(b))
    cases.append(('one byte inside one file moves it', _inputs_digest(d)[0] != base, True))

    d = fresh()
    os.remove(os.path.join(d, sorted(os.listdir(d))[0]))
    cases.append(('a removed file moves it', _inputs_digest(d)[0] != base, True))

    d = fresh()
    open(os.path.join(d, 'zz_extra.json'), 'w', encoding='utf-8').write('{}')
    dd, nn = _inputs_digest(d)
    cases.append(('an added file moves it, and the count', (dd != base and nn == n + 1), True))

    d = fresh()
    first = sorted(os.listdir(d))[0]
    os.rename(os.path.join(d, first), os.path.join(d, 'aa_renamed_' + first))
    cases.append(('a rename with the same bytes moves it', _inputs_digest(d)[0] != base, True))

    good = 0
    for name, got, want in cases:
        if got == want:
            good += 1
        else:
            print('   inputs  %-44s expected %s, got %s' % (name, want, got))
    return good, len(cases)


def metric():
    rows = _rows()
    nd = sum(1 for x in rows if x['verdict'] == 'NOT EVALUABLE')
    hist = {}
    for x in rows:
        hist[x['reason'] or x['verdict']] = hist.get(x['reason'] or x['verdict'], 0) + 1
    print('artefacts %d | decided %d | cannot determine %d' % (len(rows), len(rows) - nd, nd))
    print('reason-code histogram:', ', '.join('%s=%d' % kv for kv in sorted(hist.items())))
    return 0


def _rows():
    rows = []
    for row in _exp():
        doc = json.load(open(os.path.join(FX, row['case'] + '.json'), encoding='utf-8'))
        f = fields(doc)
        v, r, d = check(doc)
        rows.append({'case': row['case'], 'verdict': v, 'reason': r,
                     'fields': {k: {'status': f[k][0], 'code': f[k][1]} for k in SEQ}})
    return rows

def _stable_digest(rows):
    """Digest over the verdicts only - no timestamp, no path, no run order."""
    return sha256_hex(canon(rows).encode('utf-8'))


def _inputs_digest(dirpath=None):
    """One root over the bytes the run was computed from.

    A receipt that names the checker and the verdict digest still leaves a reader
    unable to answer "computed from what?" -- two different fixture suites of the
    same size produce two different verdict digests, but nothing says which bytes
    the run in front of them used. This closes that: every file under the fixtures
    directory, sorted by name, one line '<sha256>  <name>', then hashed once.

    The line format is deliberate: `sha256sum` prints exactly this, so a reader can
    rebuild the list with two shell commands and compare.
    """
    d = dirpath or FX
    lines = []
    for name in sorted(os.listdir(d)):
        p = os.path.join(d, name)
        if os.path.isfile(p):
            lines.append('%s  %s' % (sha256_hex(open(p, 'rb').read()), name))
    return sha256_hex('\n'.join(lines).encode('utf-8')), len(lines)


def report(out_path=None):
    rows = _rows()
    verdicts = {k: sum(1 for x in rows if x['verdict'] == k)
                for k in ('PASS', 'FAIL', 'NOT EVALUABLE')}
    out = {'version': VERSION, 'semantics': SEMANTICS,
           'at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
           'records_count': len(rows), 'fields_count': len(SEQ),
           'slots': len(rows) * len(SEQ), 'seq': SEQ, 'verdicts': verdicts,
           'digest_stable': _stable_digest(rows),
           'signed': False,
           'note': 'Per-field results over synthetic fixtures. "ne" means the record does not '
                   'carry what a judgement would need; it is never converted into a pass. '
                   'digest_stable covers verdicts only, so two holders can compare reports.',
           'records': rows}
    p = out_path or os.path.join(HERE, 'uc30_report.json')
    d = os.path.dirname(os.path.abspath(p))
    if d and not os.path.isdir(d):
        os.makedirs(d)
    json.dump(out, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    ne = sum(1 for x in rows for k in SEQ if x['fields'][k]['status'] == 'ne')
    na = sum(1 for x in rows for k in SEQ if x['fields'][k]['status'] == 'na')
    failed = sum(1 for x in rows for k in SEQ if x['fields'][k]['status'] == 'fail')
    print('report %d records, %d field slots: %d fail, %d not-evaluable, %d not-applicable -> %s'
          % (len(rows), len(rows) * len(SEQ), failed, ne, na, os.path.basename(p)))
    print('digest_stable %s' % out['digest_stable'])
    return 0


def stable_check():
    a = _stable_digest(_rows())
    b = _stable_digest(_rows())
    ok = a == b
    print(json.dumps({'ok': ok, 'version': VERSION, 'digest_stable': a}, indent=1))
    return 0 if ok else 1


def _receipt_bytes(rec):
    """The fields a signature can be about. Anything else in the file --
    the note, the signature itself -- is commentary and must not be signed.

    `checker` is inside the signature on purpose: a receipt that does not bind
    the program that produced it can be replayed only against the same bytes.
    `policy` is inside for the same reason, one step further out: a signature over
    the verdicts of an unnamed input set signs a result without naming what it is
    a result about. A receipt written before `policy` existed simply has no such
    field, and the signature over the older field list still verifies."""
    head = {k: rec[k] for k in ('receipt_version', 'semantics', 'issued_at', 'subject',
                                'verdicts_digest', 'checker')}
    if 'policy' in rec:
        head['policy'] = rec['policy']
    return json.dumps(head, sort_keys=True, separators=(',', ':')).encode('utf-8')


def sign_receipt(path, key_path):
    """Sign a receipt with an Ed25519 key that is NOT this repository's.

    The checker signs nothing by itself: the key belongs to whoever is accountable,
    and this command only turns their key into the `signature` field.
    """
    try:
        from cryptography.hazmat.primitives import serialization
    except ImportError:
        print('cryptography is not installed; cannot sign (and that is not a pass)')
        return 2
    rec = json.load(open(path, encoding='utf-8'))
    key = serialization.load_pem_private_key(open(key_path, 'rb').read(), password=None)
    sig = key.sign(_receipt_bytes(rec))
    rec['signature'] = 'ed25519:' + __import__('base64').b64encode(sig).decode()
    rec['signed'] = True
    rec['note'] = ('Signed by an external key over receipt_version, semantics, issued_at, '
                   'subject, verdicts_digest, checker and (when present) policy. This is still '
                   'not an attestation: an attestation also needs an external anchor on the '
                   'batch root.')
    json.dump(rec, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('signed: %s' % os.path.basename(path))
    return 0


def verify_receipt(path, pub_path):
    """Check a receipt's signature against a public key the reader already trusts."""
    try:
        from cryptography.hazmat.primitives import serialization
    except ImportError:
        print('cryptography is not installed; cannot verify (and that is not a pass)')
        return 2
    rec = json.load(open(path, encoding='utf-8'))
    ck = rec.get('checker') or {}
    if not ck.get('sha256'):
        ok, why, rc = False, 'no checker digest in the receipt: it does not say which build produced it', 1
        return _say(rec, ok, why, rc)
    if ck['sha256'] != CHECKER_SHA:
        ok = False
        why = ('checker digest mismatch: the receipt was produced by %s, this is %s; '
               'a verdict cannot be replayed against a program other than the one that made it'
               % (ck['sha256'][:16], CHECKER_SHA[:16]))
        return _say(rec, ok, why, 1)
    sig = (rec.get('signature') or '')
    ok, why = False, 'no signature in the file'
    if sig.startswith('ed25519:'):
        pub = serialization.load_pem_public_key(open(pub_path, 'rb').read())
        try:
            pub.verify(__import__('base64').b64decode(sig[8:]), _receipt_bytes(rec))
            ok, why = True, 'signature matches the signed fields, and the checker digest matches this build'
        except Exception:
            ok, why = False, 'signature does not match: the receipt was altered, or the key is not the one that signed'
    return _say(rec, ok, why, 0 if ok else 1)


def _say(rec, ok, why, rc):
    print(json.dumps({'ok': ok, 'why': why, 'signed': bool(rec.get('signed')),
                      'checker': (rec.get('checker') or {}).get('sha256'),
                      'inputs': ((rec.get('policy') or {}).get('inputs') or {}).get('tree_sha256'),
                      'verdicts_digest': rec.get('verdicts_digest')}, indent=1))
    return rc


def receipt():
    rows = _rows()
    in_digest, in_count = _inputs_digest()
    out = {'receipt_version': VERSION, 'semantics': SEMANTICS,
           'issued_at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
           'subject': {'kind': 'fixture-suite', 'count': len(rows)},
           'verdicts_digest': _stable_digest(rows),
           'checker': {'path': CHECKER_PATH, 'sha256': CHECKER_SHA, 'version': VERSION},
           'policy': {'version': VERSION, 'semantics': SEMANTICS, 'checker_sha256': CHECKER_SHA,
                      'inputs': {'kind': 'fixtures', 'count': in_count, 'tree_sha256': in_digest,
                                 'how': 'sha256 over lines "<sha256>  <name>", sorted by name, '
                                        'as sha256sum prints them'}},
           'signed': False,
           'signature': None,
           'note': 'UNSIGNED. This is a statement about a computation, not a record, and it names '
                   'the exact checker bytes that computed it. A relying party must not read it as '
                   'an attestation; adding a signature and a transparency-log receipt is a '
                   'separate step (see docs/RECEIPT.md).'}
    p = os.path.join(_out_dir(), 'uc30_receipt.json')
    os.makedirs(os.path.dirname(p) or '.', exist_ok=True)
    json.dump(out, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('receipt written: %s (signed=%s)' % (os.path.basename(p), out['signed']))
    return 0


def replay(path):
    """Re-run the suite and ask whether the result still equals what the receipt says.

    A signature proves who wrote a receipt; it does not prove the receipt is still true
    here and now. This is the other half: four bindings, recomputed from the fixtures in
    front of the reader -- which checker, which semantics, which suite size, which result.
    It never needs the signer's key, so anyone can run it on a receipt signed by someone
    they have never met.
    """
    rec = json.load(open(path, encoding='utf-8'))
    rows = _rows()
    digest = _stable_digest(rows)
    in_digest, in_count = _inputs_digest()
    ck = rec.get('checker') or {}
    pol = rec.get('policy') or {}
    claimed = (pol.get('inputs') or {})
    checks = {
        'checker_same_bytes': ck.get('sha256') == CHECKER_SHA,
        'semantics_same_id': rec.get('semantics') == SEMANTICS,
        'subject_same_size': (rec.get('subject') or {}).get('count') == len(rows),
        'verdicts_same_digest': rec.get('verdicts_digest') == digest,
        'inputs_same_digest': claimed.get('tree_sha256') == in_digest,
    }
    print(json.dumps({'ok': all(checks.values()), 'checks': checks,
                      'receipt': {'checker': (ck.get('sha256') or '')[:16],
                                  'verdicts_digest': (rec.get('verdicts_digest') or '')[:16],
                                  'inputs': (claimed.get('tree_sha256') or '')[:16]},
                      'this_run': {'checker': CHECKER_SHA[:16], 'verdicts_digest': digest[:16],
                                   'inputs': in_digest[:16],
                                   'records': len(rows)}}, indent=1))
    return 0 if all(checks.values()) else 1


def matrix():
    print('case\t' + '\t'.join(SEQ) + '\tverdict\treason')
    for c in [r['case'] for r in _exp()]:
        doc = json.load(open(os.path.join(FX, c + '.json'), encoding='utf-8'))
        f = fields(doc)
        v, r, _ = check(doc)
        print(c + '\t' + '\t'.join({'ok': 'ok', 'fail': 'FAIL', 'ne': 'NE', 'na': 'N/A'}[f[k][0]] for k in SEQ)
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
    if len(a) == 2 and a[0] == '--report':
        sys.exit(report(a[1]))
    if a == ['--stable-check']:
        sys.exit(stable_check())
    if a == ['--receipt']:
        sys.exit(receipt())
    if len(a) == 3 and a[0] == '--sign-receipt':
        sys.exit(sign_receipt(a[1], a[2]))
    if len(a) == 3 and a[0] == '--verify-receipt':
        sys.exit(verify_receipt(a[1], a[2]))
    if len(a) == 2 and a[0] == '--replay':
        sys.exit(replay(a[1]))
    if len(a) == 3 and a[0] == '--sth-key':
        STH_KEY = open(a[2], 'rb').read()
        sys.exit(0 if one(a[1])[0] != 'FAIL' else 1)
    if len(a) == 1:
        sys.exit(0 if one(a[0])[0] != 'FAIL' else 1)
    print('v%s (%s)\n%s' % (VERSION, SEMANTICS, __doc__))
