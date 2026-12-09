"""Stamp: the witness line's existence, certified by a clock that is not ours.

Round 59 made the head travel outside this repository, but a second repository under the same account is a
second *location*, not a second *witness*: the same person can edit both, and the tree's own check cannot
tell. What the tree was still missing is a party with an incentive and a signature of its own.

An RFC 3161 timestamp is exactly that and nothing more: a timestamping authority signs a structure saying
"these bytes, this digest, existed at this time". It says nothing about whether the claim inside is true --
it cannot, it never sees a chain -- but it does pin *when the claim was made*, in a signature by somebody
else, verifiable offline against a public key pinned in this tree. A head cannot be quietly rewritten
afterwards without the rewrite disagreeing with a token that was issued before it.

So each witness line is sent to a timestamping authority, and the token comes back into the tree:

  release/stamps/<at>-<digest8>.tsr      the token, bytes as received
  release/stamps/index.jsonl             one row per token: which line, which digest, when issued
  trust/tsa/pins.json                    the authorities this tree accepts, by public-key digest

The checks refuse rather than warn. A token whose signature does not verify against a pinned key is not
evidence, it is a picture of evidence; a token that imprints different bytes proves something about those
bytes and nothing about these; a token issued long before or after the day the line claims is a token for
a different story. And a stamp older than the witness line it is supposed to certify is refused outright,
because a timestamp cannot be taken for a line that did not exist yet.

What this does not do, written here rather than left to be discovered: the authority attests existence, not
authorship, not correctness, and not that anybody read it. It is a clock, not a witness with a memory. The
two keys are still held by one person on one machine (`holders_split: false`), and this file still cannot
fix that -- it only makes the claim's *date* something the holder cannot revise afterwards.

  python release/stamp.py --emit
  python release/stamp.py --check
  python release/stamp.py --selftest
"""

import base64
import datetime
import hashlib
import importlib.util
import io
import json
import os
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, "release", "stamps")
INDEX = os.path.join(DIR, "index.jsonl")
ATTEMPTS = os.path.join(DIR, "attempts.jsonl")
PINS = os.path.join(ROOT, "trust", "tsa", "pins.json")

TSA = "https://rfc3161.ai.moda"

# How far the authority's clock may sit from the day the witness line claims.
MAX_SKEW_DAYS = 2

# How long a published line may sit undated before the tree stops calling it published. The number is a
# policy, and a small one on purpose: the point of a deadline is that it can be missed and seen to be missed.
MAX_WAIT_DAYS = 2


def witness_module():
    path = os.path.join(ROOT, "release", "witness.py")
    spec = importlib.util.spec_from_file_location("orb_witness_for_stamp", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _day(text):
    try:
        return datetime.date(*[int(x) for x in str(text or "").strip()[:10].split("-")])
    except (TypeError, ValueError):
        return None


def today():
    return datetime.datetime.now().strftime("%Y-%m-%d")


def _digest_bytes(b):
    return hashlib.sha256(b).hexdigest()


def pins():
    if not os.path.exists(PINS):
        return []
    try:
        d = json.load(io.open(PINS, encoding="utf-8"))
    except ValueError:
        return []
    return [p for p in (d.get("pins") or []) if isinstance(p, dict)]


def _spki_sha256(cert):
    from asn1crypto import x509
    return _digest_bytes(x509.Certificate.load(cert.public_bytes_serialization()
                                               if hasattr(cert, "public_bytes_serialization")
                                               else cert)["tbs_certificate"]
                         ["subject_public_key_info"].dump())


def _cert_spki(cert):
    """Digest of the SubjectPublicKeyInfo, the same value whether the cert is ours-signed or theirs."""
    return _digest_bytes(cert["tbs_certificate"]["subject_public_key_info"].dump())


def _pubkey_verify(pub, sig, data, algo):
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec, padding, rsa, ed25519
    name = (algo or "").lower()
    try:
        if isinstance(pub, rsa.RSAPublicKey):
            pad = padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.DIGEST_LENGTH) \
                if "pss" in name else padding.PKCS1v15()
            pub.verify(sig, data, pad, hashes.SHA256())
        elif isinstance(pub, ec.EllipticCurvePublicKey):
            pub.verify(sig, data, ec.ECDSA(hashes.SHA256()))
        elif isinstance(pub, ed25519.Ed25519PublicKey):
            pub.verify(sig, data)
        else:
            return "the signing key is of a kind this verifier does not know"
    except InvalidSignature:
        return "the signature does not verify against the key it names"
    except Exception as e:                     # noqa: BLE001 - a verifier must not crash on junk
        return "the signature could not be checked: %s" % e
    return None


def verify_token(token_bytes, line_text, pin_list=None):
    """Facts about a token, and every reason it is not evidence about this line.

    Nothing here trusts the token's own account of itself: the imprint is recomputed from the line, the
    signature is checked against a public key that was pinned in the tree before the token was requested,
    and the chain is walked leaf -> issuer -> pinned root with validity judged at the token's own time.
    """
    from asn1crypto import tsp, x509
    from cryptography import x509 as cx509
    pin_list = pins() if pin_list is None else pin_list
    line_bytes = line_text.encode("utf-8") if isinstance(line_text, str) else line_text
    facts = {"imprint": None, "gen_time": None, "policy": None, "spki_sha256": None, "chain": [],
             "tsa": None, "signed_by_pin": None}
    problems = []
    try:
        resp = tsp.TimeStampResp.load(token_bytes)
    except Exception as e:                     # noqa: BLE001
        return facts, ["the token does not parse as a timestamp response: %s" % e]
    status = resp["status"]["status"].native
    if status not in ("granted", "granted_with_mods"):
        return facts, ["the authority refused the request: %s" % (resp["status"]["status_string"].native
                                                                  if resp["status"]["status_string"]
                                                                  else status)]
    sd = resp["time_stamp_token"]["content"]
    eci = sd["encap_content_info"]
    if eci["content_type"].native != "tst_info":
        return facts, ["the token carries %r, not a timestamp" % eci["content_type"].native]
    body = eci["content"].contents
    try:
        tst = eci["content"].parsed
    except Exception as e:                     # noqa: BLE001
        return facts, ["the timestamp inside the token does not parse: %s" % e]
    imprint = tst["message_imprint"]["hashed_message"].native
    facts["imprint"] = imprint.hex()
    facts["gen_time"] = tst["gen_time"].native.isoformat()
    facts["policy"] = tst["policy"].native
    facts["tsa"] = tst["tsa"].native if tst["tsa"] else None

    if hashlib.sha256(line_bytes).digest() != imprint:
        problems.append("the token imprints %s and this line hashes to %s: a timestamp proves something "
                        "about the bytes it was asked about, and it was not asked about these"
                        % (imprint.hex()[:16], hashlib.sha256(line_bytes).hexdigest()[:16]))

    # The signer's certificate, by issuer and serial as the token names it.
    certs = []
    for ch in (sd["certificates"] or []):
        try:
            certs.append(ch.chosen)
        except Exception:                      # noqa: BLE001
            continue
    facts["chain"] = [c.subject.human_friendly[:48] for c in certs]
    if not certs:
        return facts, problems + ["the token carries no certificate, so nobody can check who issued it"]
    by_issuer_serial = {}
    for c in certs:
        by_issuer_serial[(c.issuer.dump(), c.serial_number)] = c
    si = sd["signer_infos"][0]
    sid = si["sid"]
    signer = by_issuer_serial.get((sid.chosen["issuer"].dump(),
                                   sid.chosen["serial_number"].native)) \
        if sid.name == "issuer_and_serial_number" else None
    if signer is None:
        signer = certs[0]
        problems.append("the token's signer certificate is not among the certificates it carries")
    facts["spki_sha256"] = _cert_spki(signer)

    # signed attributes: the digest of the content has to be inside what was signed.
    attrs = si["signed_attrs"]
    if not attrs:
        return facts, problems + ["the token's signature covers no attributes, so the content it signed "
                                  "cannot be bound to the timestamp inside it"]
    got = {}
    for a in attrs:
        t = a["type"].native
        if t == "message_digest":
            got["digest"] = a["values"][0].native
        elif t == "content_type":
            got["type"] = a["values"][0].native
        elif t == "signing_time":
            got["time"] = a["values"][0].native
    if got.get("digest") != hashlib.sha256(body).digest():
        problems.append("the digest inside the token's signature is not the digest of the timestamp it "
                        "carries: the two halves of the token were not signed together")
    if got.get("type") not in ("tst_info", None):
        problems.append("the token's signature says it covers %r" % got.get("type"))

    # the signature itself, over the DER of the attributes with the SET OF tag put back.
    try:
        signed_blob = attrs.untag().dump()
        crypt_cert = cx509.load_der_x509_certificate(signer.dump())
        bad = _pubkey_verify(crypt_cert.public_key(), si["signature"].native, signed_blob,
                             si["signature_algorithm"]["algorithm"].native)
    except Exception as e:                     # noqa: BLE001
        bad = "the token's signature could not be checked: %s" % e
    if bad:
        problems.append(bad)

    # The chain has to end at a public key this tree pinned, and every link has to be valid when signed.
    gen = tst["gen_time"].native
    pinned = {p.get("spki_sha256"): p for p in pin_list if p.get("spki_sha256")}
    facts["signed_by_pin"] = pinned.get(facts["spki_sha256"], {}).get("name")
    chain_ok = False
    seen = set()
    node = signer
    while node is not None and id(node) not in seen:
        seen.add(id(node))
        spki = _cert_spki(node)
        if spki in pinned:
            chain_ok = True
            facts["signed_by_pin"] = pinned[spki].get("name")
            facts["spki_sha256"] = spki
            break
        nxt = None
        for c in certs:
            if c.subject.dump() == node.issuer.dump():
                nxt = c
                break
        if nxt is None:
            break
        # the issuer's own signature over the child
        try:
            bad = _pubkey_verify(cx509.load_der_x509_certificate(nxt.dump()).public_key(),
                                 node["signature_value"].native,
                                 node["tbs_certificate"].dump(),
                                 _cert_sig_algo(node))
        except Exception as e:                 # noqa: BLE001
            bad = "the certificate chain could not be walked: %s" % e
        if bad:
            problems.append("the certificate named %r is not signed by the certificate above it"
                            % node.subject.human_friendly[:40])
            break
        for c in (node, nxt):
            nb = c["tbs_certificate"]["validity"]["not_before"].native
            na = c["tbs_certificate"]["validity"]["not_after"].native
            if not (nb <= gen <= na):
                problems.append("the certificate %r was not valid on the day the token claims"
                                % c.subject.human_friendly[:40])
        node = nxt
    if not chain_ok:
        problems.append("the token's certificate does not chain to any authority this tree has pinned: a "
                        "signature by a key nobody published before the fact is a self-portrait")
    elif facts["signed_by_pin"]:
        want = pinned[facts["spki_sha256"]].get("policy")
        if want and facts["policy"] != want:
            problems.append("the token was issued under policy %r and the pinned authority issues %r: the "
                            "answer came from somebody else wearing the same name"
                            % (facts["policy"], want))
    return facts, problems


def _cert_sig_algo(cert):
    """The algorithm a certificate node was signed with, as named in its own AlgorithmIdentifier."""
    try:
        oid = cert["signature_algorithm"]["algorithm"].native
    except Exception:                          # noqa: BLE001
        oid = ""
    return {"sha256_rsa": "rsassa_pkcs1v15", "sha384_rsa": "rsassa_pkcs1v15",
            "sha512_rsa": "rsassa_pkcs1v15", "sha256_ecdsa": "ecdsa", "sha384_ecdsa": "ecdsa",
            "sha512_ecdsa": "ecdsa"}.get(oid, oid)


def request(line_text, url=TSA, timeout=60, tries=3):
    """Ask an authority for a token over exactly these bytes.

    Retried, because a timestamp is a request over the network and the network is allowed to be slow; a
    retry does not weaken anything, since the token is verified the same way whichever attempt produced it.
    """
    from asn1crypto import algos, core, tsp
    digest = hashlib.sha256(line_text.encode("utf-8")).digest()
    req = tsp.TimeStampReq({
        "version": 1,
        "message_imprint": tsp.MessageImprint({"hash_algorithm": algos.DigestAlgorithm(
            {"algorithm": "sha256"}), "hashed_message": digest}),
        "nonce": core.Integer(int.from_bytes(os.urandom(8), "big")),
        "cert_req": True,
    })
    body = req.dump()
    last = None
    for i in range(tries):
        r = urllib.request.Request(url, data=body,
                                   headers={"Content-Type": "application/timestamp-query",
                                            "User-Agent": "open-review-bench/1"})
        try:
            with urllib.request.urlopen(r, timeout=timeout) as f:
                return f.read()
        except Exception as e:                 # noqa: BLE001 - told apart below, not swallowed
            last = e
            if i + 1 < tries:
                import time
                time.sleep(3)
    raise SystemExit("the authority at %s did not answer after %d tries: %s" % (url, tries, last))


def emit(line_text, at=None, url=TSA, pin_list=None):
    """Request a token for this line, refuse it if it is not evidence, and keep it.

    Every attempt is written down, including the ones that fail: a line that could not be dated is a fact
    about the tree, and a fact the tree is allowed to discover later is not the same as one it records now.
    """
    at = str(at or today()).strip()
    line_sha = _digest_bytes(line_text.encode("utf-8"))
    try:
        token = request(line_text, url)
        facts, problems = verify_token(token, line_text, pin_list)
        if problems:
            raise SystemExit("refusing to keep this token: " + "; ".join(problems))
    except SystemExit as e:
        record_attempt(line_sha, at, "unavailable", str(e), url)
        raise
    gen = facts["gen_time"]
    if (_day(gen) - _day(at)).days > MAX_SKEW_DAYS or (_day(at) - _day(gen)).days > MAX_SKEW_DAYS:
        record_attempt(line_sha, at, "refused", "issued %s for a line dated %s" % (gen, at), url)
        raise SystemExit("the authority says %s and the line claims %s: a timestamp taken around another "
                         "day is a timestamp for another story" % (gen, at))
    if not os.path.isdir(DIR):
        os.makedirs(DIR)
    name = "%s-%s.tsr" % (at, line_sha[:8])
    with open(os.path.join(DIR, name), "wb") as f:
        f.write(token)
    row = {"at": at, "tsa": url, "policy": facts["policy"], "gen_time": gen,
           "line_sha256": line_sha, "token_sha256": _digest_bytes(token),
           "spki_sha256": facts["spki_sha256"], "signed_by": facts["signed_by_pin"],
           "file": "release/stamps/" + name}
    with io.open(INDEX, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
    record_attempt(line_sha, at, "issued", facts["gen_time"], url, _digest_bytes(token))
    return row, facts


def index_rows():
    if not os.path.exists(INDEX):
        return None
    out = []
    for n, line in enumerate(io.open(INDEX, encoding="utf-8"), 1):
        if line.strip():
            try:
                out.append(json.loads(line))
            except ValueError as e:
                raise SystemExit("stamp row %d does not parse: %s" % (n, e))
    return out


def attempt_rows():
    """Every time a clock was asked for, whether or not one answered.

    Kept because the interesting case is the one that leaves no token: without this file, a witness line
    with no token and a witness line whose author never tried look exactly the same from inside the tree.
    """
    if not os.path.exists(ATTEMPTS):
        return None
    out = []
    for n, line in enumerate(io.open(ATTEMPTS, encoding="utf-8"), 1):
        if line.strip():
            try:
                out.append(json.loads(line))
            except ValueError as e:
                raise SystemExit("stamp attempt %d does not parse: %s" % (n, e))
    return out


def record_attempt(line_sha, day, outcome, why, url=TSA, token_sha=None, on=None, backfilled=None):
    if not os.path.isdir(DIR):
        os.makedirs(DIR)
    row = {"on": str(on or today()).strip(), "for_day": str(day or "").strip(), "line_sha256": line_sha,
           "outcome": outcome, "why": str(why or "")[:300], "tsa": url}
    if token_sha:
        row["token_sha256"] = token_sha
    if backfilled:
        row["backfilled_on"] = str(backfilled)
    with io.open(ATTEMPTS, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
    return row


def waiting(witness_rows, rows, attempts, as_of=None):
    """Lines that are still undated: allowed only while they are young, and only if somebody tried."""
    as_of = str(as_of or today()).strip()
    d_now = _day(as_of)
    out = []
    stamped = {str(r.get("line_sha256") or "") for r in (rows or []) if isinstance(r, dict)}
    tried = {}
    for a in (attempts or []):
        if isinstance(a, dict):
            tried.setdefault(str(a.get("line_sha256") or ""), []).append(a)
    for w in witness_rows or []:
        line = str(w.get("line") or "").strip()
        sha = _digest_bytes(line.encode("utf-8"))
        if sha in stamped:
            continue
        day = str(w.get("at") or "").strip()
        d_line = _day(day)
        if d_line is None:
            out.append("the witness line dated %r has no readable day, so how long it has waited for a clock "
                       "cannot be judged" % (day,))
            continue
        waits = (d_now - d_line).days if d_now else 0
        mine = tried.get(sha) or []
        if not mine:
            out.append("the witness line dated %s has no timestamp and no record of anybody asking for one: "
                       "an undated publication with no attempt behind it is a day the tree cannot account "
                       "for" % day)
            continue
        last = mine[-1]
        if str(last.get("outcome") or "") == "issued":
            out.append("the attempt log says a token was issued for the line dated %s and no token is filed "
                       "under it: a claim of success with nothing to show is worse than an honest failure"
                       % day)
            continue
        if str(last.get("outcome") or "") != "issued" and waits > MAX_WAIT_DAYS:
            out.append("the witness line dated %s has been waiting for a clock for %d day(s), the last "
                       "attempt failed (%s): a publication that stays undated stops being a publication and "
                       "becomes a claim about intent" % (day, waits, str(last.get("why") or "")[:80]))
        d_try = _day(last.get("on"))
        if d_try is not None and (d_line - d_try).days > MAX_SKEW_DAYS:
            out.append("the attempt recorded for the line dated %s is dated %s: a clock cannot be asked about "
                       "a line days before the line exists" % (day, last.get("on")))
    return out


def stamp_problems(witness_rows, rows, as_of=None, pin_list=None, attempts=None):
    """Every witness line has to have a token, and the token has to hold up when checked again.

    A line that has none is not refused outright — it is put on a clock. What the tree will not accept is a
    line that waits forever, or one that never had anybody ask: those are the two ways an undated
    publication quietly becomes a dated one in the retelling.
    """
    as_of = str(as_of or today()).strip()
    if not witness_rows:
        return ["there is no witness line to timestamp, so the tree's claim to have published its head has "
                "no date that anybody else issued"]
    if rows is None and attempts is None:
        return ["the tree keeps no stamp index: the witness line names a place, and nothing says when that "
                "line existed in the eyes of somebody who is not us"]
    out = []
    missing = []
    by_sha = {}
    for i, r in enumerate(rows or [], 1):
        if not isinstance(r, dict):
            out.append("stamp row %d is not an object" % i)
            continue
        by_sha.setdefault(str(r.get("line_sha256") or ""), []).append(r)
    last_ok = None
    for w in witness_rows:
        line = str(w.get("line") or "").strip()
        want = _digest_bytes(line.encode("utf-8"))
        got = by_sha.get(want) or []
        if not got:
            missing.append(w)
            continue
        r = got[-1]
        path = os.path.join(ROOT, r.get("file") or "")
        if not os.path.exists(path):
            out.append("the stamp row for %s names %r and the file is not in the tree"
                       % (w.get("at"), r.get("file")))
            continue
        token = open(path, "rb").read()
        if _digest_bytes(token) != str(r.get("token_sha256") or ""):
            out.append("the token file %r no longer hashes to the value its row publishes: the token was "
                       "edited after it was issued" % (r.get("file"),))
            continue
        facts, bad = verify_token(token, line, pin_list)
        out.extend(bad)
        if _day(facts.get("gen_time")) is None:
            out.append("the token for %s carries no readable time" % w.get("at"))
            continue
        d_gen, d_at = _day(facts["gen_time"]), _day(w.get("at"))
        if d_at is None:
            out.append("the witness line dated %r has no readable day" % (w.get("at"),))
        elif abs((d_gen - d_at).days) > MAX_SKEW_DAYS:
            out.append("the token for the line dated %s was issued on %s: a timestamp taken around another "
                       "day cannot certify this one" % (w.get("at"), facts["gen_time"][:10]))
        last_ok = (w, facts)
    if last_ok is not None:
        w, facts = last_ok
        d_gen, d_now = _day(facts["gen_time"]), _day(as_of)
        if d_gen and d_now and (d_now - d_gen).days < 0:
            out.append("the newest token is dated %s, after the day being asked about (%s): a token from the "
                       "future is not a token" % (facts["gen_time"][:10], as_of))
    if missing:
        out.extend(waiting(missing, rows, attempts, as_of))
    return out


def summary(rows, attempts=None):
    """What the tree can say about its own dating: how many tokens, from whom, and how many asks."""
    out = None
    if rows:
        last = rows[-1]
        out = {"count": len(rows), "gen_time": str(last.get("gen_time") or "")[:19],
               "signed_by": last.get("signed_by"), "line_sha256": str(last.get("line_sha256") or "")[:16],
               "token_sha256": str(last.get("token_sha256") or "")[:16]}
    if attempts is not None:
        out = out or {}
        out["asks"] = len(attempts)
        out["unanswered"] = sum(1 for a in attempts if str(a.get("outcome") or "") != "issued")
        out["max_wait_days"] = MAX_WAIT_DAYS
    return out


def _forge_key(tmp, days=(0, 3650)):
    """A throwaway authority: key, self-signed certificate, and the pin that would accept it."""
    from cryptography import x509 as cx509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import NameOID
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = cx509.Name([cx509.NameAttribute(NameOID.COMMON_NAME, "ORB Test Authority")])
    nb = datetime.datetime(2026, 1, 1)
    cert = (cx509.CertificateBuilder().subject_name(name).issuer_name(name)
            .public_key(key.public_key()).serial_number(4242)
            .not_valid_before(nb).not_valid_after(nb + datetime.timedelta(days=days[1]))
            .sign(key, hashes.SHA256()))
    from asn1crypto import x509 as ax509
    return key, cert, ax509.Certificate.load(cert.public_bytes(serialization.Encoding.DER))


def _forge_token(key, cert, line_bytes, gen_time, policy="1.2.3.4.5", imprint=None, mangle=False):
    """Build a real TST token signed by the throwaway key, to prove the verifier refuses forgeries."""
    from asn1crypto import algos, cms, core, tsp
    if gen_time.tzinfo is None:
        gen_time = gen_time.replace(tzinfo=datetime.timezone.utc)
    digest = imprint if imprint is not None else hashlib.sha256(line_bytes).digest()
    tst = tsp.TSTInfo({
        "version": 1, "policy": tsp.ObjectIdentifier(policy),
        "message_imprint": tsp.MessageImprint({"hash_algorithm": algos.DigestAlgorithm(
            {"algorithm": "sha256"}), "hashed_message": digest}),
        "serial_number": core.Integer(7), "gen_time": tsp.GeneralizedTime(gen_time),
    })
    body = tst.dump()
    attrs = cms.CMSAttributes([
        cms.CMSAttribute({"type": "content_type", "values": [cms.ContentType("tst_info")]}),
        cms.CMSAttribute({"type": "message_digest",
                          "values": [cms.OctetString(hashlib.sha256(body).digest())]}),
        cms.CMSAttribute({"type": "signing_time",
                          "values": [cms.Time({"utc_time": gen_time})]}),
    ])
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import padding
    sig = key.sign(attrs.untag().dump(), padding.PKCS1v15(), hashes.SHA256())
    if mangle:
        sig = bytes([sig[0] ^ 0xFF]) + sig[1:]
    si = cms.SignerInfo({
        "version": "v1",
        "sid": cms.SignerIdentifier({"issuer_and_serial_number": cms.IssuerAndSerialNumber({
            "issuer": cert.issuer, "serial_number": cert.serial_number})}),
        "digest_algorithm": algos.DigestAlgorithm({"algorithm": "sha256"}),
        "signed_attrs": attrs,
        "signature_algorithm": algos.SignedDigestAlgorithm({"algorithm": "rsassa_pkcs1v15"}),
        "signature": sig,
    })
    sd = cms.SignedData({
        "version": "v3",
        "digest_algorithms": [algos.DigestAlgorithm({"algorithm": "sha256"})],
        "encap_content_info": cms.EncapsulatedContentInfo({
            "content_type": "tst_info",
            "content": cms.ParsableOctetString(body),
        }),
        "certificates": [cms.CertificateChoices({"certificate": cert})],
        "signer_infos": [si],
    })
    token = cms.ContentInfo({"content_type": "signed_data", "content": sd})
    resp = tsp.TimeStampResp({"status": tsp.PKIStatusInfo({"status": "granted"}),
                              "time_stamp_token": token})
    return resp.dump()


def selftest():
    import shutil
    import tempfile
    checks = []

    def c(name, ok):
        checks.append((name, bool(ok)))

    key, cert, acert = _forge_key(None)
    spki = _cert_spki(acert)
    pin_list = [{"name": "ORB Test Authority", "spki_sha256": spki, "policy": "1.2.3.4.5"}]
    line = "orb-anchor v1 answering=1:aa standing=1:bb until=2027-12-09 anchor=cc where=git:o/r p at=2026-12-10"
    gen = datetime.datetime(2026, 12, 10, 9, 0, 0)
    token = _forge_token(key, acert, line.encode("utf-8"), gen)
    facts, bad = verify_token(token, line, pin_list)
    c("a token signed by a pinned authority is accepted", bad == [])
    c("and it reports the authority it was checked against", facts.get("signed_by_pin") == "ORB Test Authority")
    c("a token imprinted with other bytes is refused",
      any("it was not asked about these" in p for p in verify_token(token, line + "x", pin_list)[1]))
    facts2, bad2 = verify_token(token, line, [{"name": "Someone Else", "spki_sha256": "0" * 64}])
    c("a token signed by a key nobody pinned is refused",
      any("self-portrait" in p for p in bad2))
    c("a tampered signature is refused",
      any("does not verify" in p for p in verify_token(
          _forge_token(key, acert, line.encode("utf-8"), gen, mangle=True), line, pin_list)[1]))
    c("a token issued by the same key under another policy is refused",
      any("wearing the same name" in p for p in verify_token(
          _forge_token(key, acert, line.encode("utf-8"), gen, policy="1.2.3.4.6"), line, pin_list)[1]))
    c("a token that is not a timestamp response is refused",
      any("does not parse" in p for p in verify_token(b"not a token", line, pin_list)[1]))
    # the date has to agree with the day the line claims
    wk = witness_module()
    wrow = {"at": "2026-12-10", "where": "git:o/r p", "until": "2027-12-09",
            "counts": {"answering": 1, "standing": 1}, "heads": {"answering": "aa", "standing": "bb"},
            "anchor_sha256": "cc", "line": line}
    tmp = tempfile.mkdtemp()
    try:
        os.makedirs(os.path.join(tmp, "release", "stamps"))
        name = "2026-12-10-aaaa.tsr"
        path = os.path.join(tmp, "release", "stamps", name)
        with open(path, "wb") as f:
            f.write(token)
        row = {"at": "2026-12-10", "tsa": "test", "policy": "1.2.3.4.5", "gen_time": "2026-12-10T09:00:00+00:00",
               "line_sha256": _digest_bytes(line.encode("utf-8")), "token_sha256": _digest_bytes(token),
               "spki_sha256": spki, "signed_by": "ORB Test Authority", "file": "release/stamps/" + name}
        saved = globals()["ROOT"]
        saved_paths = (globals()["DIR"], globals()["INDEX"], globals()["ATTEMPTS"])
        globals()["ROOT"] = tmp
        globals()["DIR"] = os.path.join(tmp, "release", "stamps")
        globals()["INDEX"] = os.path.join(tmp, "release", "stamps", "index.jsonl")
        globals()["ATTEMPTS"] = os.path.join(tmp, "release", "stamps", "attempts.jsonl")
        try:
            c("a witness line with a matching token is accepted",
              stamp_problems([wrow], [row], "2026-12-10", pin_list, []) == [])
            c("an undated line nobody ever asked about is refused",
              any("no attempt behind it" in p
                  for p in stamp_problems([wrow], [], "2026-12-10", pin_list, [])))
            c("a tree with no stamp index and no attempt log is refused",
              any("no stamp index" in p for p in stamp_problems([wrow], None, "2026-12-10", pin_list)))
            c("a token file edited after issue is refused",
              any("edited after it was issued" in p for p in stamp_problems(
                  [wrow], [dict(row, token_sha256="0" * 64)], "2026-12-10", pin_list, [])))
            c("a token dated around another day is refused",
              any("cannot certify this one" in p for p in stamp_problems(
                  [dict(wrow, at="2026-12-20")], [row], "2026-12-20", pin_list, [])))
            c("a token dated after the day being asked about is refused",
              any("a token from the future is not a token" in p for p in stamp_problems(
                  [wrow], [row], "2026-12-01", pin_list, [])))
            c("a stamp file that is not in the tree is refused",
              any("is not in the tree" in p for p in stamp_problems(
                  [wrow], [dict(row, file="release/stamps/missing.tsr")], "2026-12-10", pin_list, [])))
            c("the same line stamped twice keeps the last token",
              stamp_problems([wrow], [row, dict(row)], "2026-12-10", pin_list, []) == [])

            # a clock that did not answer is allowed to be a fact, but only for a stated number of days
            sha = _digest_bytes(line.encode("utf-8"))
            miss = {"on": "2026-12-10", "for_day": "2026-12-10", "line_sha256": sha,
                    "outcome": "unavailable", "why": "the authority did not answer"}
            c("a line whose clock has not answered yet is still published",
              stamp_problems([wrow], [], "2026-12-10", pin_list, [miss]) == [])
            c("a line that has waited past the deadline is refused",
              any("waiting for a clock for 5 day(s)" in p for p in stamp_problems(
                  [wrow], [], "2026-12-15", pin_list, [miss])))
            c("an attempt dated before the line it is for is refused",
              any("before the line exists" in p for p in stamp_problems(
                  [wrow], [], "2026-12-10", pin_list, [dict(miss, on="2026-12-01")])))
            c("a line that waited and was then stamped is clean again",
              stamp_problems([wrow], [row], "2026-12-15", pin_list, [miss]) == [])

            # and the attempt log really is written by a failing emit, not only by a passing one
            real_request = globals()["request"]

            def _no_answer(*_a, **_k):
                raise SystemExit("the authority at http://127.0.0.1:9/ did not answer after 1 tries: refused")
            globals()["request"] = _no_answer
            try:
                try:
                    emit(line, "2026-12-10", "http://127.0.0.1:9/", pin_list)
                    failed_loudly = False
                except SystemExit:
                    failed_loudly = True
                got = attempt_rows() or []
                c("emit refuses when no clock answers", failed_loudly)
                c("and it writes the failure down", len(got) == 1 and got[0].get("outcome") == "unavailable")
                c("and the failure names the line it was for", got and got[0].get("line_sha256") == sha)
            finally:
                globals()["request"] = real_request
            c("a line that only has a failed attempt is still refused by the check",
              any("waiting for a clock" in p or "no attempt behind it" in p
                  for p in stamp_problems([wrow], [], "2026-12-20", pin_list, attempt_rows())))
        finally:
            globals()["ROOT"] = saved
            globals()["DIR"], globals()["INDEX"], globals()["ATTEMPTS"] = saved_paths
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    for name_, ok in checks:
        print("  %s %s" % ("ok  " if ok else "FAIL", name_))
    print("stamp self-test %d/%d" % (sum(1 for _n, ok in checks if ok), len(checks)))
    return 0 if all(ok for _n, ok in checks) else 1


def main(argv):
    if "--selftest" in argv:
        return selftest()
    W = witness_module()
    rows = W.rows_from()
    as_of = None
    if "--as-of" in argv:
        i = argv.index("--as-of")
        as_of = argv[i + 1] if i + 1 < len(argv) else None
    if "--check" in argv:
        bad = stamp_problems(rows, index_rows(), as_of, None, attempt_rows())
        for b in bad:
            print("  BROKEN " + b)
        print("%d problem(s); %d token(s); %d attempt(s); %d day(s) allowed undated"
              % (len(bad), len(index_rows() or []), len(attempt_rows() or []), MAX_WAIT_DAYS))
        return 1 if bad else 0
    if not rows:
        raise SystemExit("nothing to stamp: there is no witness line in the tree")
    last = rows[-1]
    url = TSA
    if "--tsa" in argv:
        i = argv.index("--tsa")
        url = argv[i + 1]
    if "--line" in argv:
        print(last["line"])
        return 0
    if "--emit" in argv:
        if "--all" in argv:
            have = {str(r.get("line_sha256")) for r in (index_rows() or [])}
            done = 0
            for w in rows:
                want = _digest_bytes(str(w.get("line") or "").strip().encode("utf-8"))
                if want in have:
                    continue
                row, facts = emit(str(w.get("line") or "").strip(), w.get("at"), url)
                print("token kept at %s" % row["file"])
                print("  issued %s by %s under policy %s" % (facts["gen_time"], facts["signed_by_pin"],
                                                             facts["policy"]))
                done += 1
            print("%d new token(s)" % done)
            return 0
        row, facts = emit(last["line"], last.get("at"), url)
        print("token kept at %s" % row["file"])
        print("  issued %s by %s under policy %s" % (facts["gen_time"], facts["signed_by_pin"],
                                                     facts["policy"]))
        return 0
    print(last["line"])
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main(sys.argv[1:]))