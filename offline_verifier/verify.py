"""Check a signed ORB report without trusting ORB, and without a network.

This is deliberately a second implementation. It does not import anything from the repository, it
does not read any file except the three you name, and it opens no socket. If it shared code with
`reports/sign.py`, a bug in the signer would agree with the same bug in the checker and the
agreement would mean nothing.

Three inputs, and that is all:

    python verify.py --report ORB-REPORT-0001.json \\
                     --sig    ORB-REPORT-0001.json.sig \\
                     --key    report-signing-2026.pub.pem

It prints one line per fact, then a verdict. Exit code 0 only when every fact holds. `--json`
prints the same material as one object for a machine.

What a pass means: these bytes were signed by the holder of that key, the digest matches, and the
report carries the fields a reader needs. What it does not mean: that the result is true, that the
evidence was complete, or that any person approved it.
"""
import argparse
import base64
import hashlib
import json
import sys

REQUIRED = ("report_id", "project_id", "commit_sha", "test_engine_version", "rule_version",
            "evidence_level", "authorization_status", "timestamp", "cases", "evidence_refs")


def key_id_of(pub):
    from cryptography.hazmat.primitives import serialization
    der = pub.public_bytes(serialization.Encoding.DER,
                           serialization.PublicFormat.SubjectPublicKeyInfo)
    return "ed25519:" + hashlib.sha256(der).hexdigest()[:16]


def check(report_path, sig_path, key_path):
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives import serialization

    facts = []
    try:
        body = open(report_path, "rb").read()
        sig = json.loads(open(sig_path, encoding="utf-8").read())
        key = serialization.load_pem_public_key(open(key_path, "rb").read())
    except Exception as e:
        return [{"fact": "the three files can be read", "ok": False, "why": str(e)}]

    kid = key_id_of(key)
    facts.append({"fact": "the signature names the key you were given",
                  "ok": sig.get("key_id") == kid,
                  "why": "signature %r, key %r" % (sig.get("key_id"), kid)})

    digest = hashlib.sha256(body).hexdigest()
    facts.append({"fact": "the report is the file that was signed",
                  "ok": sig.get("digest") == digest,
                  "why": "recorded %s, computed %s" % (str(sig.get("digest"))[:16], digest[:16])})

    try:
        key.verify(base64.b64decode(sig.get("signature", "")), body)
        verified, why = True, "ed25519 verified over the exact bytes"
    except InvalidSignature:
        verified, why = False, "ed25519 rejected these bytes"
    except Exception as e:
        verified, why = False, "signature not usable: %s" % e
    facts.append({"fact": "the signature holds over these bytes", "ok": verified, "why": why})

    try:
        rep = json.loads(body.decode("utf-8"))
    except Exception as e:
        facts.append({"fact": "the report parses", "ok": False, "why": str(e)})
        return facts

    missing = [k for k in REQUIRED if k not in rep]
    facts.append({"fact": "the report carries the ten fields a reader needs",
                  "ok": not missing,
                  "why": "missing: " + ", ".join(missing) if missing else "all ten present"})

    refs = rep.get("evidence_refs") or []
    shaped = [r for r in refs if isinstance(r, dict) and r.get("id") and len(str(r.get("sha256") or "")) == 64]
    facts.append({"fact": "every evidence reference carries an id and a sha256",
                  "ok": bool(refs) and len(shaped) == len(refs),
                  "why": "%d of %d reference(s) shaped" % (len(shaped), len(refs))})

    facts.append({"fact": "the report names a commit",
                  "ok": len(str(rep.get("commit_sha") or "")) >= 12,
                  "why": "commit_sha=%r" % rep.get("commit_sha")})
    facts.append({"fact": "the report names the rule version it was judged under",
                  "ok": bool(rep.get("rule_version")),
                  "why": "rule_version=%r" % rep.get("rule_version")})
    facts.append({"fact": "the report does not claim an authorisation a test cannot give",
                  "ok": str(rep.get("authorization_status") or "").upper() in
                        ("NOT_GRANTED", "GRANTED", "UNKNOWN", ""),
                  "why": "authorization_status=%r" % rep.get("authorization_status")})
    return facts


def main(argv):
    ap = argparse.ArgumentParser(description="verify a signed ORB report offline")
    ap.add_argument("--report", required=True)
    ap.add_argument("--sig")
    ap.add_argument("--key", required=True)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    sig = a.sig or (a.report + ".sig")
    facts = check(a.report, sig, a.key)
    good = all(f["ok"] for f in facts)
    if a.json:
        print(json.dumps({"report": a.report, "verdict": "VERIFIED" if good else "NOT_VERIFIED",
                          "facts": facts}, ensure_ascii=False, indent=1))
    else:
        for f in facts:
            print("  %s %s -- %s" % ("ok  " if f["ok"] else "FAIL", f["fact"], f["why"]))
        print("%s: %d of %d facts hold" % ("VERIFIED" if good else "NOT_VERIFIED",
                                           sum(1 for f in facts if f["ok"]), len(facts)))
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))