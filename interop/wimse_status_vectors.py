#!/usr/bin/env python3
"""Independent Python check of visado's 27 step-7 (Token Status List) vectors.

The 39 attenu-guard vectors score neither step 6 (holder binding) nor step 7
(revocation). Visado (Rust, Apache-2.0) publishes 27 own status-list vectors for
draft-asor-wimse-agent-delegation-chain-03 section 6 step 7 with
draft-ietf-oauth-status-list-21. This file is our own Python reimplementation of
the step-7 check (not a copy of their Rust code) and runs those vectors:

    python3 interop/wimse_status_vectors.py --check
    python3 interop/wimse_status_vectors.py --selftest

It verifies the Status List Token's Ed25519 signature against the vector's
status_list_anchor, its typ/sub/times/ttl, zlib-decompresses the bit-packed
status_list, replays the fetch history (failures keep a held list, an earlier
list cannot replace a newer one), and evaluates each chain token's `status`
claim (status_list idx/uri) with the TTL/max_age staleness rules.

Boundary: the vectors are visado's own (no draft publishes step-7 vectors) and
this is an independent implementation scoring visado's vectors, not WIMSE
conformance and not a third-party review of ORB. It only adds `revoked entry`
coverage; `replayed token` still has no public vector.
"""
import argparse
import base64
import collections
import copy
import json
import os
import sys
import zlib

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

HERE = os.path.dirname(os.path.abspath(__file__))
VECTORS = os.path.join(HERE, "wimse_status_vectors.json")
VECTORS_SHA256 = "371b4fa0e4db01ab29e6ea7a5042dc5948ddd20596ba2ff015c5161873f8a144"
STATUS_LIST_TYPS = ("statuslist+jwt", "application/statuslist+jwt")
IAT_LEEWAY = 60


def b64d(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


class Err(Exception):
    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


def _int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def pub_from_jwk(jwk):
    return Ed25519PublicKey.from_public_bytes(b64d(jwk["x"]))


def verify_status_list(token, uri, fetched_at, anchors):
    """Return the verified status list record or raise Err(reason)."""
    if len(token) > 1024 * 1024:
        raise Err("status list token too large")
    parts = token.split(".")
    if len(parts) != 3:
        raise Err("status list is not a compact JWS")
    try:
        header = json.loads(b64d(parts[0]))
        claims = json.loads(b64d(parts[1]))
    except Exception:
        raise Err("status list header or claims are not a JSON object")
    if not isinstance(header, dict) or not isinstance(claims, dict):
        raise Err("status list header or claims are not a JSON object")
    if header.get("typ") not in STATUS_LIST_TYPS:
        raise Err("status list typ is not statuslist+jwt")
    if "crit" in header:
        raise Err("status list crit is not understood")

    alg = header.get("alg")
    if alg not in ("Ed25519", "ES256"):
        raise Err("status list signature does not verify under a trusted key")
    iss = claims.get("iss")
    if iss is not None and not isinstance(iss, str):
        raise Err("status list iss is not a string")
    kid = header.get("kid")
    kid = kid if (kid is not None and any(a.get("kid") == kid for a in anchors)) else None
    signed_ok = False
    signing_input = (parts[0] + "." + parts[1]).encode()
    sig = b64d(parts[2])
    for a in anchors:
        if kid is not None and a.get("kid") != kid:
            continue
        if a["jwk"].get("alg") != alg:
            continue
        if iss is not None and a.get("issuer") != iss:
            continue
        try:
            pub_from_jwk(a["jwk"]).verify(sig, signing_input)
            signed_ok = True
            break
        except InvalidSignature:
            pass
    if not signed_ok:
        raise Err("status list signature does not verify under a trusted key")

    sub = claims.get("sub")
    if not isinstance(sub, str):
        raise Err("status list sub is not a string")
    if sub != uri:
        raise Err("status list sub is not the uri")

    iat = claims.get("iat")
    if not _int(iat):
        raise Err("status list iat is not an integer")
    exp = claims.get("exp")
    if exp is not None and not _int(exp):
        raise Err("status list exp is not an integer")
    nbf = claims.get("nbf")
    if nbf is not None and not _int(nbf):
        raise Err("status list nbf is not an integer")
    ttl = claims.get("ttl")
    if ttl is not None and not _int(ttl):
        raise Err("status list ttl is not a positive integer")
    if ttl is not None and ttl <= 0:
        raise Err("status list ttl is not a positive integer")
    if (exp is not None and fetched_at >= exp) or (nbf is not None and fetched_at < nbf):
        raise Err("status list token expired or not yet valid")
    if iat > fetched_at + IAT_LEEWAY:
        raise Err("status list iat is in the future")

    sl = claims.get("status_list")
    if not isinstance(sl, dict):
        raise Err("status_list is not an object")
    bits = sl.get("bits")
    if not _int(bits) or bits not in (1, 2, 4, 8):
        raise Err("status_list.bits is not 1, 2, 4 or 8")
    lst = sl.get("lst")
    if not isinstance(lst, str):
        raise Err("status_list.lst is not base64url")
    try:
        raw = b64d(lst)
    except Exception:
        raise Err("status_list.lst is not base64url")
    try:
        data = zlib.decompress(raw)
    except Exception:
        raise Err("status_list.lst is not ZLIB data")
    if len(data) > 8 * 1024 * 1024:
        raise Err("status list token too large")
    return {"uri": uri, "bits": bits, "bytes": data, "issued_at": iat,
            "expires_at": exp, "ttl": ttl, "fetched_at": fetched_at}


def stale_at(lst, max_age):
    age = min(lst["ttl"], max_age) if lst["ttl"] is not None else max_age
    stale = lst["fetched_at"] + age
    if lst["expires_at"] is not None:
        return stale
    return min(stale, lst["issued_at"] + max_age)


def status_value(lst, idx):
    per_byte = 8 // lst["bits"]
    byte = idx // per_byte
    shift = (idx % per_byte) * lst["bits"]
    mask = (1 << lst["bits"]) - 1
    if byte >= len(lst["bytes"]):
        return None
    return (lst["bytes"][byte] >> shift) & mask


def check_reference(status, held, max_age, now):
    """None means VALID; else (outcome, reason)."""
    if not isinstance(status, dict) or not status:
        return ("malformed", "status is not a non-empty object")
    if "status_list" not in status:
        return ("status_unknown", "status mechanism not supported")
    sl = status["status_list"]
    if not isinstance(sl, dict):
        return ("malformed", "status_list is not an object")
    idx = sl.get("idx")
    if not _int(idx) or idx < 0:
        return ("malformed", "status_list.idx is not a non-negative integer")
    uri = sl.get("uri")
    if not isinstance(uri, str) or not uri:
        return ("malformed", "status_list.uri is not a non-empty string")
    ent = held.get(uri)
    if ent is None:
        return ("status_unknown", "no status list is configured for this uri")
    kind, val = ent
    if kind == "err":
        return ("status_unknown", val)
    lst = val
    if lst["expires_at"] is not None and now >= lst["expires_at"]:
        return ("status_unknown", "status list expired")
    if now >= stale_at(lst, max_age):
        return ("status_unknown", "status list outlived its time to live")
    v = status_value(lst, idx)
    if v is None:
        return ("status_unknown", "status index out of range")
    if v == 0:
        return None
    if v == 1:
        return ("revoked", "token is revoked")
    if v == 2:
        return ("revoked", "token is suspended")
    return ("status_unknown", "status value not understood")


def run_case(doc, case):
    """Return (outcome or None for accept, reason or None, token index or None)."""
    now = doc["now"]
    max_age = doc["max_age"]
    anchors = [doc["status_list_anchor"]]
    held = {}
    for f in case.get("lists", []):
        uri = f["uri"]
        fa = f["fetched_at"]
        tok = f.get("token")
        err = None
        lst = None
        if not tok:
            err = "status list could not be fetched"
        else:
            try:
                lst = verify_status_list(tok, uri, fa, anchors)
            except Err as e:
                err = e.reason
        if lst is not None:
            cur = held.get(uri)
            if cur is not None and cur[0] == "ok" and lst["issued_at"] < cur[1]["issued_at"]:
                continue
            held[uri] = ("ok", lst)
            continue
        if uri not in held:
            held[uri] = ("err", err)

    for i, tok in enumerate(case["chain"]):
        payload = json.loads(b64d(tok.split(".")[1]))
        if "status" not in payload:
            continue
        res = check_reference(payload["status"], held, max_age, now)
        if res is not None:
            return res[0], res[1], i
    return None, None, None


def load_vectors():
    import hashlib
    raw = open(VECTORS, "rb").read()
    got = hashlib.sha256(raw).hexdigest()
    if got != VECTORS_SHA256:
        raise SystemExit("FAIL interop/wimse_status_vectors.json sha256 %s != pinned %s"
                         % (got, VECTORS_SHA256))
    return json.loads(raw.decode("utf-8"))


def _results(doc):
    got = []
    for c in doc["cases"]:
        outcome, reason, idx = run_case(doc, c)
        got.append((c["name"], outcome or "accept", reason, idx))
    return got


def check():
    doc = load_vectors()
    got = _results(doc)
    bad = []
    for c, (name, outcome, reason, idx) in zip(doc["cases"], got):
        want = c.get("expect")
        want_reason = c.get("reason")
        if outcome != want or (want_reason is not None and reason != want_reason):
            bad.append((name, outcome, want, reason, want_reason, idx))
    cnt = collections.Counter(g[1] for g in got)
    print("status vectors=%d mismatch=%d outcomes=%s"
          % (len(got), len(bad), json.dumps(dict(cnt), sort_keys=True)))
    for b in bad[:20]:
        print("  MISMATCH", b)
    ok = len(got) == 27 and not bad and cnt.get("accept") == 3 and cnt.get("revoked") == 5
    print("ok=%s" % str(ok).lower())
    return 0 if ok else 2


def selftest():
    doc = load_vectors()
    got = _results(doc)
    cnt = collections.Counter(g[1] for g in got)
    c = {}
    c["all_27_status_vectors_match_outcome_and_reason"] = len(got) == 27 and all(
        (o == (case.get("expect"))) and (case.get("reason") in (None, r))
        for case, (_n, o, r, _i) in zip(doc["cases"], got))
    c["outcome_counts_are_3_accept_5_revoked_18_unknown_1_malformed"] = (
        cnt.get("accept") == 3 and cnt.get("revoked") == 5
        and cnt.get("status_unknown") == 18 and cnt.get("malformed") == 1)
    # bit packing / list lookup: a 2-bit list has four entries per byte.
    lst = {"bits": 2, "bytes": bytes([0xE4])}
    c["two_bit_entries_decode_lsb_first"] = (
        [status_value(lst, i) for i in range(4)] == [0, 1, 2, 3])
    c["index_past_the_list_returns_none"] = status_value(lst, 4) is None
    # Negative control: corrupt the signature of the valid list token and the
    # independent verifier must refuse it.
    valid = next(x for x in doc["cases"] if x["name"] == "valid")
    tok = valid["lists"][0]["token"]
    h, p, s = tok.split(".")
    bad_tok = h + "." + p + "." + ("A" if s[0] != "A" else "B") + s[1:]
    try:
        verify_status_list(bad_tok, valid["lists"][0]["uri"], valid["lists"][0]["fetched_at"],
                           [doc["status_list_anchor"]])
        tampered = False
    except Err as e:
        tampered = "signature" in e.reason
    c["a_changed_status_list_signature_is_refused"] = tampered
    # Negative control: a revoked index must not pass with the same valid list.
    tampered_case = copy.deepcopy(doc["cases"][0])
    payload = json.loads(b64d(tampered_case["chain"][0].split(".")[1]))
    payload["status"]["status_list"]["idx"] = 1
    # rebuild a token is not needed for run_case: it reads the payload from the
    # chain token; patch the token payload only for this in-memory check.
    tampered_case["chain"][0] = h_b64(payload)  # helper below replaces payload part
    c["a_revoked_index_is_detected"] = run_case(doc, tampered_case)[0] == "revoked"
    ok = all(c.values())
    print(json.dumps({"ok": ok, "checks": c}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


def h_b64(payload):
    """Rebuild a compact JWT with this payload and a dummy signature (the
    status_list signature on the chain token is not checked here; only the
    payload status claim is read)."""
    head = base64.urlsafe_b64encode(json.dumps({"alg": "Ed25519", "typ": "at+jwt"}).encode()).rstrip(b"=").decode()
    p = base64.urlsafe_b64encode(json.dumps(payload).encode()).rstrip(b"=").decode()
    return head + "." + p + ".AA"


def main(argv=None):
    argv = argv or sys.argv[1:]
    if "--selftest" in argv:
        return selftest()
    return check()


if __name__ == "__main__":
    raise SystemExit(main())
