"""Sign a test report, so that checking it needs this project's public key and nothing else.

A report that can only be checked by asking the project is not a credential; it is a press release
with tables. This signs the report's exact bytes with Ed25519. The private key never enters the
repository -- it lives beside the operator, and the public half is published under `trust/keys/`.
Anyone holding the report, the signature and the public key can decide for themselves, on a machine
with no network and no copy of this repository's code, whether the bytes are the bytes that were
signed and whether the fields inside hold together.

What a signature here does not mean: that the test result is true, that the evidence is complete,
that a human approved anything. It means one person held one key and signed these exact bytes.

    python reports/sign.py --keygen                     # once, outside the repository
    python reports/sign.py --sign reports/ORB-REPORT-0001.json
    python reports/sign.py --verify reports/ORB-REPORT-0001.json
    python reports/sign.py --selftest
"""
import argparse
import base64
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
KEYS = os.path.join(ROOT, "trust", "keys")
DEFAULT_KEY = os.path.join(os.path.expanduser("~"), ".orb_report_key.pem")
PUBLISHED = "report-signing-2026.pub.pem"

FIELDS = ("report_id", "project_id", "commit_sha", "test_engine_version", "rule_version",
          "evidence_level", "authorization_status", "timestamp", "cases", "evidence_refs")


def keys():
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ed25519
    return serialization, ed25519


def public_path():
    return os.path.join(KEYS, PUBLISHED)


def key_id(pub_der):
    return "ed25519:" + hashlib.sha256(pub_der).hexdigest()[:16]


def load_public():
    serialization, ed25519 = keys()
    with open(public_path(), "rb") as f:
        pub = serialization.load_pem_public_key(f.read())
    der = pub.public_bytes(serialization.Encoding.DER,
                           serialization.PublicFormat.SubjectPublicKeyInfo)
    return pub, key_id(der)


def keygen(path):
    serialization, ed25519 = keys()
    if os.path.exists(path):
        print("a key already exists at %s; refusing to overwrite it" % path)
        return 1
    priv = ed25519.Ed25519PrivateKey.generate()
    pem = priv.private_bytes(serialization.Encoding.PEM,
                             serialization.PrivateFormat.PKCS8,
                             serialization.NoEncryption())
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(pem)
    pub = priv.public_key()
    der = pub.public_bytes(serialization.Encoding.DER,
                           serialization.PublicFormat.SubjectPublicKeyInfo)
    os.makedirs(KEYS, exist_ok=True)
    with open(public_path(), "wb") as f:
        f.write(pub.public_bytes(serialization.Encoding.PEM,
                                 serialization.PublicFormat.SubjectPublicKeyInfo))
    print("private key written to %s (not in the repository)" % path)
    print("public key written to %s, key id %s" % (public_path(), key_id(der)))
    return 0


def sign(report_path, key_path, out_path=None):
    serialization, ed25519 = keys()
    from cryptography.hazmat.primitives.serialization import load_pem_private_key
    body = open(report_path, "rb").read()
    with open(key_path, "rb") as f:
        priv = load_pem_private_key(f.read(), password=None)
    sig = priv.sign(body)
    pub = priv.public_key()
    der = pub.public_bytes(serialization.Encoding.DER,
                           serialization.PublicFormat.SubjectPublicKeyInfo)
    rec = {
        "schema": "orb-report-signature/1.0",
        "report_file": os.path.basename(report_path),
        "digest_alg": "sha256",
        "digest": hashlib.sha256(body).hexdigest(),
        "sig_alg": "ed25519",
        "key_id": key_id(der),
        "public_key_file": "trust/keys/" + PUBLISHED,
        "signed_at": "2026-12-06",
        "signature": base64.b64encode(sig).decode("ascii"),
        "meaning": ("these exact bytes, signed by the holder of this key; not a statement that the "
                    "result is true or that anyone approved it"),
    }
    out = out_path or (report_path + ".sig")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        json.dump(rec, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("signed %s -> %s (%s)" % (report_path, out, rec["key_id"]))
    return 0


def verify(report_path, sig_path=None, quiet=False):
    """Return a list of (fact, ok, why). The same list the offline verifier prints."""
    from cryptography.exceptions import InvalidSignature
    pub, kid = load_public()
    body = open(report_path, "rb").read()
    sp = sig_path or (report_path + ".sig")
    out = []
    if not os.path.exists(sp):
        return [("a signature file exists", False, "no %s" % os.path.basename(sp))]
    rec = json.loads(open(sp, encoding="utf-8").read())
    out.append(("the signature names the published key", rec.get("key_id") == kid,
                "signature says %s, published key is %s" % (rec.get("key_id"), kid)))
    digest = hashlib.sha256(body).hexdigest()
    out.append(("the report is the file that was signed", rec.get("digest") == digest,
                "recorded %s, computed %s" % (str(rec.get("digest"))[:16], digest[:16])))
    try:
        pub.verify(base64.b64decode(rec["signature"]), body)
        out.append(("the signature holds over these bytes", True, "ed25519 verified"))
    except InvalidSignature:
        out.append(("the signature holds over these bytes", False, "ed25519 rejected the bytes"))
    try:
        rep = json.loads(body.decode("utf-8"))
        missing = [k for k in FIELDS if k not in rep]
        out.append(("the report carries the fields a reader needs", not missing,
                    "missing: " + ", ".join(missing) if missing else "all ten present"))
        refs = rep.get("evidence_refs") or []
        shaped = all(isinstance(r, dict) and r.get("id") and len(str(r.get("sha256") or "")) == 64
                     for r in refs)
        out.append(("every evidence reference carries an id and a digest", bool(refs) and shaped,
                    "%d reference(s)" % len(refs) if refs else "no evidence references"))
        sha = rep.get("commit_sha") or ""
        out.append(("the report names a commit", len(sha) >= 12, "commit_sha=%r" % sha))
        out.append(("the report names its rule version", bool(rep.get("rule_version")),
                    "rule_version=%r" % rep.get("rule_version")))
    except Exception as e:
        out.append(("the report parses as JSON", False, str(e)))
    if not quiet:
        for fact, ok, why in out:
            print("  %s %s -- %s" % ("ok  " if ok else "FAIL", fact, why))
        print("%d of %d facts hold" % (sum(1 for _, ok, _ in out if ok), len(out)))
    return out


def selftest():
    import copy
    import shutil
    import tempfile
    rep = os.path.join(HERE, "ORB-REPORT-0001.json")
    checks = {}
    base = verify(rep, quiet=True)
    checks["the committed report verifies"] = all(ok for _, ok, _ in base) and len(base) >= 6

    tmp = tempfile.mkdtemp()
    try:
        a = os.path.join(tmp, "a.json")
        shutil.copyfile(rep, a)
        shutil.copyfile(rep + ".sig", a + ".sig")
        checks["an unmodified copy verifies"] = all(ok for _, ok, _ in verify(a, quiet=True))

        b = os.path.join(tmp, "b.json")
        raw = open(rep, "rb").read()
        open(b, "wb").write(raw[:-2] + b" }" if raw.endswith(b"}\n") else raw + b" ")
        shutil.copyfile(rep + ".sig", b + ".sig")
        got = verify(b, quiet=True)
        checks["one byte changed is refused"] = not all(ok for _, ok, _ in got)

        c = os.path.join(tmp, "c.json")
        d = json.loads(raw.decode("utf-8"))
        d["summary"] = "PASS"
        open(c, "w", encoding="utf-8").write(json.dumps(d, ensure_ascii=False, indent=1))
        shutil.copyfile(rep + ".sig", c + ".sig")
        checks["a summary edited to PASS is refused"] = not all(ok for _, ok, _ in verify(c, quiet=True))

        rec = json.loads(open(rep + ".sig", encoding="utf-8").read())
        rec2 = copy.deepcopy(rec)
        rec2["signature"] = base64.b64encode(b"\x00" * 64).decode("ascii")
        e = os.path.join(tmp, "e.json")
        shutil.copyfile(rep, e)
        open(e + ".sig", "w", encoding="utf-8").write(json.dumps(rec2))
        checks["a forged signature is refused"] = not all(ok for _, ok, _ in verify(e, quiet=True))

        # A different key, not a corrupted signature: the verifier must notice the name changed
        # even though the bytes it holds are a perfectly valid Ed25519 signature over this report.
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        from cryptography.hazmat.primitives import serialization as _s
        other = Ed25519PrivateKey.generate()
        other_der = other.public_key().public_bytes(_s.Encoding.Raw, _s.PublicFormat.Raw)
        f = os.path.join(tmp, "f.json")
        shutil.copyfile(rep, f)
        rec3 = copy.deepcopy(rec)
        rec3["key_id"] = "ed25519:" + other_der.hex()[:16]
        rec3["signature"] = base64.b64encode(other.sign(raw)).decode("ascii")
        open(f + ".sig", "w", encoding="utf-8").write(json.dumps(rec3))
        got3 = verify(f, quiet=True)
        named = [ok for fact, ok, _ in got3 if "names the published key" in fact]
        checks["a valid signature from another key is refused"] = bool(named) and not named[0]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    src = open(os.path.abspath(__file__), encoding="utf-8").read()
    net = [m for m in ("urllib", "requests", "socket", "http.client") if m + "." in src or ("import " + m) in src]
    checks["signing and verifying touch no network"] = not net

    for name, ok in checks.items():
        print("  %s %s" % ("ok  " if ok else "FAIL", name))
    print("report signing self-test %d/%d" % (sum(checks.values()), len(checks)))
    return 0 if all(checks.values()) else 1


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--keygen", nargs="?", const=DEFAULT_KEY)
    ap.add_argument("--sign")
    ap.add_argument("--verify")
    ap.add_argument("--key", default=DEFAULT_KEY)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.keygen:
        return keygen(a.keygen)
    if a.sign:
        return sign(a.sign, a.key)
    if a.verify:
        got = verify(a.verify)
        return 0 if all(ok for _, ok, _ in got) else 1
    if a.selftest:
        return selftest()
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))