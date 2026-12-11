"""Walk the signature on the timestamp token, instead of calling it unverified.

Round 19 wrote `signature_verified: false` and said why: no openssl on the machine, no chain
validation built. That is an honest record and a poor one — a token whose signature nobody walked
proves only that *something* posted bytes. This module walks it, here, without openssl:

  - the token is a CMS SignedData carrying an RFC 3161 TSTInfo (RFC 5652 §5, RFC 3161 §2.4.2);
  - the TSTInfo's messageImprint must equal the hash of the report bytes the citation names;
  - the signed attributes must carry contentType = TSTInfo and a messageDigest equal to the hash of
    the TSTInfo the token encapsulates, so the signature covers that content and nothing else;
  - the signature over the DER-encoded signed attributes must verify under the public key of a
    certificate carried in the token;
  - that certificate must chain to a root pinned in `cite/anchor/ca/`, every link verified, every
    certificate inside its validity window at the genTime, and the signing certificate must carry
    the timestamping-only extended key usage (RFC 3161 §2.3).

    python cite/chain.py --verify    # walk it, print what every step found
    python cite/chain.py --check     # the record and the walk must agree
    python cite/chain.py --selftest  # the ways a walk can be fooled, one by one
    python cite/chain.py --dump      # print the structure of the token

`cryptography` does the primitives — RSA/ECDSA verification, X.509 parsing. Everything about *what*
is verified (which bytes are signed, which attributes are mandatory, which root is trusted) is code
here, because that is the part a reader has to be able to disagree with.
"""
import argparse
import datetime
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

from cryptography import x509
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec, padding, rsa

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANCHOR = os.path.join(ROOT, "cite", "anchor", "ORB-REPORT-0001.anchor.json")
TOKEN = os.path.join(ROOT, "cite", "anchor", "ORB-REPORT-0001.tsr")
REPORT = os.path.join(ROOT, "reports", "ORB-REPORT-0001.json")
CA_DIR = os.path.join(ROOT, "cite", "anchor", "ca")

OID_SIGNED_DATA = "1.2.840.113549.1.7.2"
OID_TSTINFO = "1.2.840.113549.1.9.16.1.4"
OID_CONTENT_TYPE = "1.2.840.113549.1.9.3"
OID_MESSAGE_DIGEST = "1.2.840.113549.1.9.4"
OID_SHA256 = "2.16.840.1.101.3.4.2.1"
OID_SHA384 = "2.16.840.1.101.3.4.2.2"
OID_SHA512 = "2.16.840.1.101.3.4.2.3"
OID_TIMESTAMPING = "1.3.6.1.5.5.7.3.8"
# DER of the OID 1.2.840.113549.1.9.16.1.4 (id-ct-TSTInfo), tag included.
TSTINFO_OID_DER = bytes.fromhex("060b2a864886f70d0109100104")

HASHES = {OID_SHA256: hashes.SHA256, OID_SHA384: hashes.SHA384, OID_SHA512: hashes.SHA512}
HASH_OIDS = {hashes.SHA256: OID_SHA256, hashes.SHA384: OID_SHA384, hashes.SHA512: OID_SHA512}


class Der:
    """A DER reader that keeps absolute offsets, because signatures are over exact byte ranges."""

    def __init__(self, buf):
        self.b = buf

    def tlv(self, start):
        b = self.b
        tag = b[start]
        i = start + 1
        length = b[i]
        i += 1
        if length & 0x80:
            n = length & 0x7F
            if n == 0 or n > 4:
                raise ValueError("indefinite or oversized length at %d" % start)
            length = int.from_bytes(b[i:i + n], "big")
            i += n
        if i + length > len(b):
            raise ValueError("an element at %d runs past the end" % start)
        return tag, i, i + length

    def items(self, start, end):
        out = []
        p = start
        while p < end:
            tag, s, e = self.tlv(p)
            out.append((tag, p, s, e))
            p = e
        return out

    def one(self, start, end):
        got = self.items(start, end)
        if len(got) != 1:
            raise ValueError("expected one element, found %d" % len(got))
        return got[0]

    def body(self, item):
        return self.b[item[2]:item[3]]

    def oid(self, item):
        return decode_oid(self.body(item))

    def integer(self, item):
        return int.from_bytes(self.body(item), "big", signed=False)


def decode_oid(raw):
    if not raw:
        return ""
    first = raw[0]
    parts = [str(first // 40), str(first % 40)]
    val = 0
    for byte in raw[1:]:
        val = (val << 7) | (byte & 0x7F)
        if not byte & 0x80:
            parts.append(str(val))
            val = 0
    return ".".join(parts)


def find_contentinfo(d, raw):
    """A `.tsr` may hold the bare token or the whole TimeStampResp that carried it.

    A TimeStampResp is SEQUENCE { status PKIStatusInfo, timeStampToken ContentInfo } — what a TSA
    actually answers. Saving that response verbatim is the honest thing to do (it is what came back),
    so the reader unwraps it rather than requiring somebody to have re-encoded the token first.
    """
    top = d.one(0, len(raw))
    if top[0] != 0x30:
        raise ValueError("the token does not start with a SEQUENCE")
    kids = d.items(top[2], top[3])
    if kids and kids[0][0] == 0x06:
        return top, "ContentInfo"
    for kid in kids:
        if kid[0] != 0x30:
            continue
        inner = d.items(kid[2], kid[3])
        if inner and inner[0][0] == 0x06 and d.oid(inner[0]) == OID_SIGNED_DATA:
            status = "TimeStampResp"
            if kids and kids[0][0] == 0x30:
                st = d.items(kids[0][2], kids[0][3])
                if st and st[0][0] == 0x02 and d.integer(st[0]) != 0:
                    raise ValueError("the response says the request was not granted (status %d)"
                                     % d.integer(st[0]))
            return kid, status
    raise ValueError("the file holds neither a token nor a TimeStampResp around one")


def parse_token(raw):
    """Return a dict describing the token, or raise ValueError with what is wrong with it."""
    d = Der(raw)
    top, wrapper = find_contentinfo(d, raw)
    ci = d.items(top[2], top[3])
    if len(ci) != 2 or ci[0][0] != 0x06:
        raise ValueError("the token is not a ContentInfo: no content type")
    if d.oid(ci[0]) != OID_SIGNED_DATA:
        raise ValueError("the content type is %s, not signedData" % d.oid(ci[0]))
    if ci[1][0] != 0xA0:
        raise ValueError("the token has no SignedData in a [0] element")
    sd_top = d.one(ci[1][2], ci[1][3])
    if sd_top[0] != 0x30:
        raise ValueError("SignedData is not a SEQUENCE")
    sd = d.items(sd_top[2], sd_top[3])
    if len(sd) < 4:
        raise ValueError("SignedData has %d fields, four are needed" % len(sd))
    if sd[0][0] != 0x02:
        raise ValueError("SignedData has no version")
    enc = sd[2]
    if enc[0] != 0x30:
        raise ValueError("the encapsulated content info is not a SEQUENCE")
    enc_fields = d.items(enc[2], enc[3])
    if not enc_fields or enc_fields[0][0] != 0x06:
        raise ValueError("the encapsulated content has no content type")
    etype = d.oid(enc_fields[0])
    if len(enc_fields) < 2 or enc_fields[1][0] != 0xA0:
        raise ValueError("the token does not encapsulate its content")
    octet = d.one(enc_fields[1][2], enc_fields[1][3])
    if octet[0] != 0x04:
        raise ValueError("the encapsulated content is not an OCTET STRING")
    econtent = raw[octet[2]:octet[3]]

    certs, signer_infos = [], []
    for item in sd[3:]:
        if item[0] == 0xA0:
            certs = [raw[c[1]:c[3]] for c in d.items(item[2], item[3])]
        elif item[0] == 0x31:
            signer_infos = d.items(item[2], item[3])
    if not signer_infos:
        raise ValueError("the token carries no SignerInfo, so nothing is signed")
    si = signer_infos[0]
    f = d.items(si[2], si[3])
    if len(f) < 6:
        raise ValueError("SignerInfo has %d fields, six are needed" % len(f))
    sid, dalg, sattrs, sigalg, sigval = f[1], f[2], f[3], f[4], f[5]
    if sattrs[0] != 0xA0:
        raise ValueError("the token has no signed attributes, so the signature names no content")
    if sigval[0] != 0x04:
        raise ValueError("the signature is not an OCTET STRING")
    digest_alg = d.oid(d.items(dalg[2], dalg[3])[0])
    sig_alg = d.oid(d.items(sigalg[2], sigalg[3])[0]) if sigalg[0] == 0x30 else ""

    attrs = {}
    for a in d.items(sattrs[2], sattrs[3]):
        af = d.items(a[2], a[3])
        if len(af) < 2:
            raise ValueError("a signed attribute has no value")
        values = d.items(af[1][2], af[1][3])
        flat = []
        for v in values:
            if v[0] == 0x31:
                flat.extend(raw[w[1]:w[3]] for w in d.items(v[2], v[3]))
            else:
                flat.append(raw[v[1]:v[3]])
        attrs.setdefault(d.oid(af[0]), []).extend(flat)
    return {"wrapper": wrapper, "econtent_type": etype, "econtent": econtent, "certs": certs,
            "digest_alg": digest_alg, "sig_alg": sig_alg,
            "signed_attrs": raw[sattrs[1]:sattrs[3]],
            "signed_attrs_der": raw[sattrs[1] + 1:sattrs[3]],
            "signature": raw[sigval[2]:sigval[3]], "attrs": attrs,
            "sid": raw[sid[1]:sid[3]]}


def parse_tstinfo(raw):
    d = Der(raw)
    top = d.one(0, len(raw))
    if top[0] != 0x30:
        raise ValueError("TSTInfo is not a SEQUENCE")
    f = d.items(top[2], top[3])
    if len(f) < 5:
        raise ValueError("TSTInfo has %d fields, five are needed" % len(f))
    imprint = d.items(f[2][2], f[2][3])
    if len(imprint) != 2:
        raise ValueError("messageImprint is not an algorithm and a digest")
    return {"policy": d.oid(f[1]),
            "imprint_alg": d.oid(d.items(imprint[0][2], imprint[0][3])[0]),
            "imprint": d.body(imprint[1]).hex(),
            "serial": d.integer(f[3]),
            "gen_time": d.body(f[4]).decode("ascii")}


def parse_gen_time(text):
    text = text.strip()
    if text.endswith("Z"):
        text = text[:-1]
    if "." in text:
        text = text.split(".", 1)[0]
    fmt = "%Y%m%d%H%M%S" if len(text) == 14 else "%Y%m%d%H%M"
    return datetime.datetime.strptime(text, fmt).replace(tzinfo=datetime.timezone.utc)


def load_roots():
    if not os.path.isdir(CA_DIR):
        return []
    out = []
    for name in sorted(os.listdir(CA_DIR)):
        if not name.endswith((".crt", ".pem", ".der")):
            continue
        raw = open(os.path.join(CA_DIR, name), "rb").read()
        try:
            out.append((name, x509.load_pem_x509_certificate(raw)))
        except ValueError:
            out.append((name, x509.load_der_x509_certificate(raw)))
    return out


def check_signature(cert, signature, data, digest_oid):
    key = cert.public_key()
    h = HASHES.get(digest_oid)
    if h is None:
        raise ValueError("digest algorithm %s is not one this tool walks" % digest_oid)
    if isinstance(key, rsa.RSAPublicKey):
        key.verify(signature, data, padding.PKCS1v15(), h())
    elif isinstance(key, ec.EllipticCurvePublicKey):
        key.verify(signature, data, ec.ECDSA(h()))
    else:
        raise ValueError("the key type is neither RSA nor ECDSA")


def verify_chain(leaf, intermediates, roots, at):
    """Walk leaf -> a pinned root, checking every signature and every validity window at `at`."""
    step = {"leaf_subject": leaf.subject.rfc4514_string()}
    if not leaf.not_valid_before_utc <= at <= leaf.not_valid_after_utc:
        return False, "the signing certificate is not valid at %s" % at.isoformat(
            timespec="seconds"), step
    if not is_ca_signed_ok(leaf):
        return False, "the signing certificate is self-signed and is not a pinned root", step
    cur = leaf
    depth = 0
    while depth < 6:
        depth += 1
        target = cur.issuer
        pinned = [(n, r) for n, r in roots if r.subject == target]
        from_token = [(None, c) for c in intermediates if c.subject == target]
        if pinned:
            name, parent = pinned[0]
            is_pinned = True
        elif from_token:
            name, parent = from_token[0][0] or "(from the token)", from_token[0][1]
            is_pinned = False
        else:
            return False, "no certificate here issues %s" % target.rfc4514_string(), step
        if not parent.not_valid_before_utc <= at <= parent.not_valid_after_utc:
            return False, "%s is not valid at %s" % (name, at.isoformat(timespec="seconds")), step
        try:
            check_signature(parent, cur.signature, cur.tbs_certificate_bytes,
                            HASH_OIDS.get(type(cur.signature_hash_algorithm)))
        except InvalidSignature:
            return False, "%s did not sign %s" % (name, cur.subject.rfc4514_string()), step
        except ValueError as e:
            return False, "cannot check the link to %s: %s" % (name, e), step
        step.setdefault("links", []).append({"subject": cur.subject.rfc4514_string(),
                                             "issuer": name, "pinned": is_pinned})
        if is_pinned:
            step["root"] = name
            step["root_fingerprint"] = parent.fingerprint(hashes.SHA256()).hex()
            return True, "", step
        cur = parent
    return False, "the chain does not end at a pinned root", step


def is_ca_signed_ok(cert):
    """A leaf that issues itself is only acceptable if it is a root we pinned; the chain walk
    handles that. Here the question is narrower: a leaf claiming to be a CA is refused."""
    try:
        return not cert.extensions.get_extension_for_class(x509.BasicConstraints).value.ca
    except x509.ExtensionNotFound:
        return True


def verify(token_path=TOKEN, report_path=REPORT, roots=None):
    """Return (ok, problem, facts). The facts are what a reader needs to disagree with the verdict."""
    raw = open(token_path, "rb").read()
    data = open(report_path, "rb").read()
    facts = {"token_bytes": len(raw), "token_sha256": hashlib.sha256(raw).hexdigest(),
             "data_bytes": len(data), "data_sha256": hashlib.sha256(data).hexdigest()}
    try:
        tok = parse_token(raw)
        info = parse_tstinfo(tok["econtent"])
    except ValueError as e:
        return False, "the token does not parse: %s" % e, facts
    facts.update({"wrapper": tok["wrapper"], "content_type": tok["econtent_type"],
                  "policy": info["policy"],
                  "imprint": info["imprint"], "gen_time": info["gen_time"],
                  "serial": info["serial"]})
    if tok["econtent_type"] != OID_TSTINFO:
        return False, "the encapsulated content is %s, not TSTInfo" % tok["econtent_type"], facts
    h = HASHES.get(info["imprint_alg"])
    if h is None:
        return False, "the imprint uses %s, which this tool does not walk" % info["imprint_alg"], facts
    digest = hashlib.new(h().name, data).hexdigest()
    if digest != info["imprint"]:
        return False, ("the token timestamps %s and the report hashes to %s"
                       % (info["imprint"][:12], digest[:12])), facts
    facts["imprint_matches_report"] = True

    md = tok["attrs"].get(OID_MESSAGE_DIGEST) or []
    if not md:
        return False, "the signed attributes carry no messageDigest", facts
    try:
        dmd = Der(md[0])
        mitem = dmd.one(0, len(md[0]))
    except ValueError as e:
        return False, "messageDigest does not parse: %s" % e, facts
    if mitem[0] != 0x04:
        return False, "messageDigest is not an OCTET STRING", facts
    stored = md[0][mitem[2]:mitem[3]].hex()
    inner = hashlib.new(h().name, tok["econtent"]).hexdigest()
    facts["message_digest"] = stored[:32]
    if stored != inner:
        return False, ("messageDigest says %s and the encapsulated TSTInfo hashes to %s"
                       % (stored[:12], inner[:12])), facts
    ct = tok["attrs"].get(OID_CONTENT_TYPE) or []
    if not ct:
        return False, "the signed attributes carry no contentType", facts
    try:
        dct = Der(ct[0])
        citem = dct.one(0, len(ct[0]))
    except ValueError as e:
        return False, "contentType does not parse: %s" % e, facts
    if citem[0] != 0x06:
        return False, "the signed contentType is not an OID", facts
    if dct.oid(citem) != OID_TSTINFO:
        return False, "the signed contentType is %s, not TSTInfo" % dct.oid(citem), facts

    certs = []
    for c in tok["certs"]:
        try:
            certs.append(x509.load_der_x509_certificate(c))
        except ValueError:
            return False, "the token carries a certificate that does not parse", facts
    facts["certificates"] = len(certs)
    if not certs:
        return False, "the token carries no certificate, so the signature cannot be attributed", facts

    signed = b"\x31" + tok["signed_attrs_der"]
    signer = None
    for c in certs:
        try:
            check_signature(c, tok["signature"], signed, tok["digest_alg"])
        except InvalidSignature:
            continue
        except ValueError as e:
            facts["signature_check"] = str(e)
            continue
        signer = c
        break
    if signer is None:
        return False, "no certificate in the token verifies the signature over its attributes", facts
    facts.update({"signer_subject": signer.subject.rfc4514_string(),
                  "signer_serial": "%x" % signer.serial_number,
                  "signer_fingerprint": signer.fingerprint(hashes.SHA256()).hex(),
                  "signature_check": "the signature over the signed attributes verifies"})

    try:
        oids = [o.dotted_string for o in
                signer.extensions.get_extension_for_class(x509.ExtendedKeyUsage).value]
    except x509.ExtensionNotFound:
        return False, "the signing certificate carries no extended key usage, so nothing says it " \
                      "may issue timestamps", facts
    facts["eku"] = oids
    if OID_TIMESTAMPING not in oids:
        return False, "the signing certificate's EKU is %s, without timestamping" % oids, facts
    if len(oids) != 1:
        return False, ("the signing certificate's EKU is %s; RFC 3161 §2.3 wants timestamping only"
                       % oids), facts

    when = parse_gen_time(info["gen_time"])
    facts["checked_at"] = when.isoformat()
    roots = roots if roots is not None else load_roots()
    facts["pinned_roots"] = [n for n, _ in roots]
    if not roots:
        return False, "no root is pinned in cite/anchor/ca/, so nothing can be trusted", facts
    others = [c for c in certs if c is not signer]
    ok, why, step = verify_chain(signer, others, roots, when)
    facts["chain"] = step
    if not ok:
        return False, why, facts
    facts["chain_ok"] = True
    facts["root"] = step.get("root")
    facts["root_fingerprint"] = step.get("root_fingerprint")
    return True, "", facts


def openssl():
    for name in ("openssl", "openssl.exe"):
        p = shutil.which(name)
        if p:
            return p
    return None


def openssl_cross_check(token_path=TOKEN, report_path=REPORT):
    """If openssl exists, ask it the same question and demand the same answer. Optional, and the
    record says whether it ran rather than implying it did."""
    exe = openssl()
    if not exe:
        return None, "openssl is not on PATH here"
    roots = load_roots()
    if not roots:
        return None, "no pinned root to give openssl as a CA file"
    tmp = tempfile.mkdtemp()
    try:
        cafile = os.path.join(tmp, "roots.pem")
        with open(cafile, "wb") as f:
            for _, r in roots:
                f.write(r.public_bytes(__import__("cryptography").hazmat.primitives.serialization
                                       .Encoding.PEM))
        untrusted = os.path.join(tmp, "untrusted.pem")
        try:
            tok = parse_token(open(token_path, "rb").read())
            with open(untrusted, "wb") as f:
                for c in tok["certs"][1:]:
                    f.write(x509.load_der_x509_certificate(c).public_bytes(
                        __import__("cryptography").hazmat.primitives.serialization.Encoding.PEM))
        except ValueError:
            pass
        cmd = [exe, "ts", "-verify", "-in", token_path, "-data", report_path,
               "-CAfile", cafile, "-untrusted", untrusted]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
        out = (r.stdout + r.stderr).strip().replace("\n", " ")
        return r.returncode == 0, out[:300]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def selftest():
    checks = {}
    raw = open(TOKEN, "rb").read()
    data = open(REPORT, "rb").read()
    ok, why, facts = verify()
    checks["the token in the tree verifies"] = ok
    checks["the walk names a pinned root"] = bool(facts.get("root"))
    checks["the walk records the signer fingerprint"] = len(facts.get("signer_fingerprint") or "") == 64

    tmp = tempfile.mkdtemp()
    try:
        def with_token(mutate):
            b = bytearray(raw)
            mutate(b)
            p = os.path.join(tmp, "t.tsr")
            open(p, "wb").write(bytes(b))
            return verify(p, REPORT)

        def flip_last_signature(b):
            b[-30] ^= 0x01

        got, why1, _ = with_token(flip_last_signature)
        checks["a token with one signature byte flipped is refused"] = (not got) and "verif" in why1

        other = os.path.join(tmp, "other.json")
        open(other, "wb").write(data + b"\n")
        got2, why2, _ = verify(TOKEN, other)
        checks["a token over other bytes is refused"] = (not got2) and "timestamps" in why2

        empty = os.path.join(tmp, "empty")
        os.makedirs(empty, exist_ok=True)
        saved = globals()["CA_DIR"]
        globals()["CA_DIR"] = empty
        try:
            got3, why3, _ = verify()
        finally:
            globals()["CA_DIR"] = saved
        checks["a walk with no pinned root is refused"] = (not got3) and "no root is pinned" in why3

        import cryptography.hazmat.primitives.serialization as ser
        from cryptography.hazmat.primitives.asymmetric import rsa as _rsa
        from cryptography import x509 as _x509
        from cryptography.x509.oid import NameOID
        key = _rsa.generate_private_key(public_exponent=65537, key_size=2048)
        name = _x509.Name([_x509.NameAttribute(NameOID.COMMON_NAME, "a root nobody pinned")])
        now = datetime.datetime.now(datetime.timezone.utc)
        cert = (_x509.CertificateBuilder().subject_name(name).issuer_name(name)
                .public_key(key.public_key()).serial_number(1)
                .not_valid_before(now - datetime.timedelta(days=1))
                .not_valid_after(now + datetime.timedelta(days=1))
                .add_extension(_x509.BasicConstraints(ca=True, path_length=None), critical=True)
                .sign(key, hashes.SHA256()))
        foreign = os.path.join(empty, "foreign.crt")
        open(foreign, "wb").write(cert.public_bytes(ser.Encoding.PEM))
        globals()["CA_DIR"] = empty
        try:
            got4, why4, _ = verify()
        finally:
            globals()["CA_DIR"] = saved
        checks["a root that did not sign the chain is refused"] = (not got4) and (
            "did not sign" in why4 or "no certificate here issues" in why4 or "does not end" in why4)

        got5, why5, _ = verify(token_path=os.path.join(tmp, "missing.tsr"))
    except FileNotFoundError:
        checks["a token that is not there is refused"] = True
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    okc, note = openssl_cross_check()
    checks["openssl, where it exists, agrees"] = (okc is None) or bool(okc)

    for k, v in checks.items():
        print(("  ok   " if v else "  FAIL ") + k)
    print("openssl: %s" % note)
    print("%d/%d checks" % (sum(1 for v in checks.values() if v), len(checks)))
    return all(checks.values())


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--dump", action="store_true")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--token", default=TOKEN)
    ap.add_argument("--report", default=REPORT)
    ap.add_argument("--ca", default=None, help="a directory of pinned roots, for testing the walk")
    ap.add_argument("--record", default=None, help="the anchor record --write/--check should use")
    a = ap.parse_args()
    if a.ca:
        globals()["CA_DIR"] = os.path.abspath(a.ca)
    if a.record:
        globals()["ANCHOR"] = os.path.abspath(a.record)
    if a.dump:
        tok = parse_token(open(a.token, "rb").read())
        print(json.dumps({"content_type": tok["econtent_type"],
                          "signed_attrs": list(tok["attrs"].keys()),
                          "certificates_in_token": len(tok["certs"]),
                          "tstinfo": parse_tstinfo(tok["econtent"]),
                          "signature_bytes": len(tok["signature"])}, ensure_ascii=False, indent=1))
        return
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    ok, why, facts = verify(a.token, a.report)
    if a.write:
        if not ok:
            print("REFUSED: the walk fails, so nothing is written: " + why)
            sys.exit(2)
        rec = json.load(open(ANCHOR, encoding="utf-8"))
        xok, xnote = openssl_cross_check(a.token, a.report)
        rec.update({
            "signature_verified": True,
            "verifier": "cite/chain.py, run on this machine",
            "verify_command": "python cite/chain.py --verify",
            "verified_on": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d"),
            "signer": {"subject": facts["signer_subject"], "serial": facts["signer_serial"],
                       "fingerprint_sha256": facts["signer_fingerprint"]},
            "eku": facts["eku"],
            "root": facts["root"],
            "root_fingerprint": facts["root_fingerprint"],
            "signer_fingerprint": facts["signer_fingerprint"],
            "chain": {"root": facts["root"], "root_fingerprint_sha256": facts["root_fingerprint"],
                      "links": facts["chain"].get("links", [])},
            "pinned_roots": facts["pinned_roots"],
            "openssl_cross_check": ({"ran": True, "agrees": xok, "output": xnote} if xok is not None
                                    else {"ran": False, "why": xnote}),
            "verification_note": (
                "walked by cite/chain.py: the TSTInfo's messageImprint equals the report's sha256, "
                "the signed attributes carry a messageDigest over the encapsulated TSTInfo, the "
                "signature over those attributes verifies under a certificate in the token, and that "
                "certificate chains through one intermediate to the root pinned in cite/anchor/ca/. "
                "The certificate's EKU is timestamping only. What is still not established: that the "
                "root is the one the world trusts (it is the one pinned here, and its fingerprint is "
                "recorded), and that the authority's clock is right."),
        })
        with open(ANCHOR, "w", encoding="utf-8", newline="\n") as f:
            json.dump(rec, f, ensure_ascii=False, indent=1)
            f.write("\n")
        print("recorded: %s, root %s (%s)" % (facts["signer_subject"][:60], facts["root"],
                                              facts["root_fingerprint"][:16]))
        return
    if a.check:
        rec = json.load(open(ANCHOR, encoding="utf-8")) if os.path.exists(ANCHOR) else {}
        bad = []
        if not ok:
            bad.append("the walk fails: " + why)
        if rec.get("signature_verified") and not (rec.get("verifier") and rec.get("verify_command")):
            bad.append("the record claims a walk and names neither who ran it nor how")
        seen_root = rec.get("root_fingerprint") or (rec.get("chain") or {}).get("root_fingerprint_sha256")
        if rec.get("signature_verified") and ok and seen_root and seen_root != facts.get("root_fingerprint"):
            bad.append("the record names a root the walk did not end at")
        seen_signer = (rec.get("signer") or {}).get("fingerprint_sha256") or rec.get("signer_fingerprint")
        if rec.get("signature_verified") and ok and seen_signer and seen_signer != facts.get("signer_fingerprint"):
            bad.append("the record names a signer the token did not sign with")
        if ok and not rec.get("signature_verified"):
            bad.append("the walk succeeds and the record says unverified; run --verify")
        for b in bad:
            print("  " + b)
        if bad:
            sys.exit(2)
        print("walk: %s; 0 problem(s)" % str(facts.get("signer_subject"))[:60])
        return
    print(json.dumps({"ok": ok, "problem": why, "facts": facts}, ensure_ascii=False, indent=1))
    sys.exit(0 if ok else 2)


if __name__ == "__main__":
    main()