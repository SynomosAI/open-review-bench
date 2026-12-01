#!/usr/bin/env python3
"""Human signature layer: the one thing an agent must never do for you.

Three subcommands:

  keygen  --out keys/holder.key      create an Ed25519 keypair; private key file is 0600
                                     and the public key is printed so it can be committed
  sign    --key keys/holder.key --target dossier.json --who "Steven Zhao" --role holder
                                     sign a dossier (or any file): writes <target>.sig.json
  verify  --pub keys/holder.pub --target dossier.json
                                     verify the detached signature against the file's sha256

Why a signature and not just the hash chain:
  the chain proves nothing was edited after sealing; it does not prove a person decided.
  Only a signature over the chain head can carry "I, the holder, approved this".

Hard rules encoded here:
  - an AI seat has no key: sign refuses when role != holder and no --human-present flag is given;
  - sign records the signer's declared identity, key fingerprint, time and the file sha256;
  - private keys are never written into the repository (see .gitignore).
"""
import argparse
import base64
import datetime as dt
import hashlib
import json
import os
import sys

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives import serialization


def sha256_file(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def pub_bytes(pub):
    return pub.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)


def fp(pub_raw):
    return "sha256:" + hashlib.sha256(pub_raw).hexdigest()[:32]


def keygen(out):
    os.makedirs(os.path.dirname(os.path.abspath(out)) or ".", exist_ok=True)
    priv = Ed25519PrivateKey.generate()
    raw = priv.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw,
                             serialization.NoEncryption())
    with open(out, "wb") as f:
        f.write(raw)
    try:
        os.chmod(out, 0o600)
    except OSError:
        pass  # windows: ACL not set here; keep file out of the repo instead
    pub_raw = pub_bytes(priv.public_key())
    pubp = os.path.splitext(out)[0] + ".pub"
    with open(pubp, "w", encoding="utf-8") as f:
        f.write(base64.b64encode(pub_raw).decode() + "\n")
    print("private key: %s (keep it, never commit it)" % out)
    print("public key : %s" % pubp)
    print("fingerprint: %s" % fp(pub_raw))
    return 0


def sign(key, target, who, role, human_present, note):
    if role != "holder" and not human_present:
        print("REFUSED: a seat may not sign for a person. Use --role holder, or pass "
              "--human-present only when a human is physically at the keyboard.")
        return 2
    raw = open(key, "rb").read()
    priv = Ed25519PrivateKey.from_private_bytes(raw)
    body = {"target": os.path.basename(target), "file_sha256": sha256_file(target),
            "who": who, "role": role, "at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
            "key_fingerprint": fp(pub_bytes(priv.public_key())), "note": note}
    canon = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    body["signature"] = base64.b64encode(priv.sign(canon)).decode()
    out = target + ".sig.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(body, f, ensure_ascii=False, indent=2, sort_keys=True)
    print("signed %s -> %s" % (os.path.basename(target), os.path.basename(out)))
    print("file_sha256 %s" % body["file_sha256"])
    return 0


def verify(pub, target):
    raw = base64.b64decode(open(pub, encoding="utf-8").read().strip())
    sigp = target + ".sig.json"
    if not os.path.exists(sigp):
        print("REFUSED: no signature file for %s" % target)
        return 2
    s = json.load(open(sigp, encoding="utf-8"))
    body = {k: v for k, v in s.items() if k != "signature"}
    canon = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    try:
        Ed25519PublicKey.from_public_bytes(raw).verify(base64.b64decode(s["signature"]), canon)
    except Exception:
        print("REFUSED: signature does not verify")
        return 2
    if s["file_sha256"] != sha256_file(target):
        print("REFUSED: file changed after signing (signed %s, now %s)"
              % (s["file_sha256"], sha256_file(target)))
        return 2
    print("verified: %s by %s (%s) at %s, key %s"
          % (os.path.basename(target), s["who"], s["role"], s["at"], s["key_fingerprint"]))
    return 0


def selftest():
    tmp = os.path.join(os.environ.get("TEMP") or "/tmp", "sign_selftest")
    os.makedirs(tmp, exist_ok=True)
    key = os.path.join(tmp, "t.key")
    tgt = os.path.join(tmp, "dossier.json")
    open(tgt, "w", encoding="utf-8").write('{"subject":"T"}')
    checks = {}
    keygen(key)
    checks["ai_seat_refused"] = sign(key, tgt, "诺源 Arche", "ai-seat", False, "") == 2
    checks["holder_signs"] = sign(key, tgt, "Tester", "holder", False, "selftest") == 0
    checks["verify_ok"] = verify(key.replace(".key", ".pub"), tgt) == 0
    open(tgt, "a", encoding="utf-8").write(" ")
    checks["tamper_refused"] = verify(key.replace(".key", ".pub"), tgt) == 2
    print(json.dumps({"ok": all(checks.values()), "checks": checks}, ensure_ascii=False, indent=2))
    return 0 if all(checks.values()) else 1


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    # 两种写法都认：`selftest` 与 `--selftest`（外人常按另外两个脚本的写法来敲）
    if argv and argv[0] == "--selftest":
        argv[0] = "selftest"
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd")
    g = sub.add_parser("keygen")
    g.add_argument("--out", required=True)
    s = sub.add_parser("sign")
    s.add_argument("--key", required=True)
    s.add_argument("--target", required=True)
    s.add_argument("--who", required=True)
    s.add_argument("--role", default="holder")
    s.add_argument("--human-present", action="store_true")
    s.add_argument("--note", default="")
    v = sub.add_parser("verify")
    v.add_argument("--pub", required=True)
    v.add_argument("--target", required=True)
    sub.add_parser("selftest", help="run the 4 self-checks (--selftest is accepted too)")

    # 一条命令版本：只在"我要开始签"这一个场景存在，参数全部有默认值
    i = sub.add_parser("init", help="one-time setup: make a key and print what to publish")
    i.add_argument("--who", required=True)
    i.add_argument("--out", default=os.path.expanduser("~/keys/holder_ed25519.key"))
    c = sub.add_parser("signcore", help="sign the core dossier with the key made by init")
    c.add_argument("--who", required=True)
    c.add_argument("--key", default=os.path.expanduser("~/keys/holder_ed25519.key"))
    c.add_argument("--target", default=os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                    "dossier", "out", "core", "dossier.json"))
    c.add_argument("--note", default="")

    a = ap.parse_args(argv)
    if a.cmd == "keygen":
        return keygen(a.out)
    if a.cmd == "init":
        print("step 1/2 - making a key that only you hold")
        rc = keygen(a.out)
        print("")
        print("step 2/2 - sign the core dossier when you are ready:")
        print('  python human_sign.py signcore --who "%s"' % a.who)
        print("")
        print("keep the private key off the repository and off any synced folder.")
        return rc
    if a.cmd == "signcore":
        if not os.path.exists(a.key):
            print("no key at %s - run: python human_sign.py init --who \"%s\"" % (a.key, a.who))
            return 2
        return sign(a.key, a.target, a.who, "holder", True, a.note)
    if a.cmd == "sign":
        return sign(a.key, a.target, a.who, a.role, a.human_present, a.note)
    if a.cmd == "verify":
        return verify(a.pub, a.target)
    if a.cmd == "selftest":
        return selftest()
    ap.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
