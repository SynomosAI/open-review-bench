"""A verifier is a person who signs their own words, and it may not be the person who signed the report.

`GLOBAL.md` row 2.5 has read **not yet** since the first round, with the reason beside it: *there is no
verifier field; a verifier would have to be a person, not a row.* That sentence is the design brief.

So this is a register of verifications, and each one is a person's detached signature over their own
statement about a report:

  * **the report is pinned by its bytes.** A verification names the report and the sha256 of the file
    as it stands. If the report changed, the verification is about a report nobody can produce.
  * **the verifier is a published key, under a name.** The fingerprint must appear in `verify/keys.json`
    with a name and an affiliation -- including "unaffiliated", which is an affiliation, not a blank.
  * **the signature is theirs.** The record carries an Ed25519 signature over a canonical statement,
    checked against that person's published public key. This repository's own key cannot do it: the
    key that signed the report is refused by fingerprint, because a verifier who is the author is a
    row pretending to be a person.

The honest state today is an **empty register**. Nothing here says anybody has verified anything; it
says that when somebody does, the file they write cannot be faked by us.

  python verify/verify.py --check        every verification, against the tree
  python verify/verify.py --render       writes verify/VERIFICATIONS.md from the data
  python verify/verify.py --selftest     the cases, each one a rule broken on purpose
"""

import base64
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REGISTER = os.path.join(HERE, "verifications.jsonl")
KEYS = os.path.join(HERE, "keys.json")
AUTHOR_KEY = os.path.join(ROOT, "trust", "keys", "report-signing-2026.pub.pem")

DOMAIN = b"orb-verification/1\n"
HEX64 = re.compile(r"^[0-9a-f]{64}$")
DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
FIELDS = ("id", "report", "report_sha256", "verifier", "affiliation", "key_fingerprint",
          "verdict", "scope", "on", "signature")

VERDICTS = ("confirms", "finds a problem", "cannot decide")


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def read_rows(path):
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                out.append((i, json.loads(line)))
            except ValueError:
                out.append((i, None))
    return out


def sha_of(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def pem_fingerprint(pem_bytes):
    from cryptography.hazmat.primitives import serialization
    key = serialization.load_pem_public_key(pem_bytes)
    der = key.public_bytes(serialization.Encoding.DER,
                           serialization.PublicFormat.SubjectPublicKeyInfo)
    return "ed25519:" + hashlib.sha256(der).hexdigest()[:16]


def author_fingerprint():
    try:
        with open(AUTHOR_KEY, "rb") as f:
            return pem_fingerprint(f.read())
    except Exception:
        return None


def statement(v):
    """The bytes a verifier signs: the fields their verdict rests on, canonical, with a domain tag."""
    body = {"report_sha256": str(v.get("report_sha256") or ""),
            "verdict": str(v.get("verdict") or ""),
            "on": str(v.get("on") or ""),
            "verifier": str(v.get("verifier") or ""),
            "affiliation": str(v.get("affiliation") or ""),
            "key_fingerprint": str(v.get("key_fingerprint") or ""),
            "scope": str(v.get("scope") or "")}
    return DOMAIN + json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")


def published_keys(path=None):
    try:
        doc = read_json(path or KEYS)
    except (OSError, ValueError):
        return {}
    out = {}
    for k in doc.get("keys") or []:
        if not isinstance(k, dict) or not k.get("fingerprint"):
            continue
        out[str(k["fingerprint"])] = k
    return out


def verify_signature(v, key_entry, root=None):
    """True when the signature is that person's over these words. False otherwise, with a reason."""
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ed25519
    root = root or ROOT
    pem_rel = str((key_entry or {}).get("pem") or "")
    pem_path = os.path.join(root, pem_rel)
    if not pem_rel or not os.path.isfile(pem_path):
        return False, "the published key file for this fingerprint is not in the tree"
    try:
        with open(pem_path, "rb") as f:
            pem = f.read()
        pub = serialization.load_pem_public_key(pem)
        if not isinstance(pub, ed25519.Ed25519PublicKey):
            return False, "the published key is not an Ed25519 key"
        if pem_fingerprint(pem) != str(key_entry.get("fingerprint")):
            return False, "the published key file is not the key its fingerprint names"
        sig = base64.b64decode(str(v.get("signature") or ""))
        pub.verify(sig, statement(v))
        return True, ""
    except Exception as e:
        return False, "the signature does not hold over these words (%s)" % type(e).__name__


def check_verification(v, keys, author, root=None):
    """Every way a verification can be wrong, as sentences."""
    root = root or ROOT
    if not isinstance(v, dict):
        return ["is not an object"]
    out = []
    for k in FIELDS:
        if k not in v:
            out.append("has no %r" % (k,))
    if out:
        return out

    rp = os.path.join(root, str(v.get("report") or ""))
    if not v.get("report") or not os.path.isfile(rp):
        out.append("names no report that is in the tree")
    else:
        want = str(v.get("report_sha256") or "")
        if not HEX64.match(want):
            out.append("carries no sha256 for the report")
        elif sha_of(rp) != want:
            out.append("pins a report digest that is not the report's bytes")

    if not str(v.get("verifier") or "").strip():
        out.append("names no verifier, so the verdict has no one behind it")
    if not str(v.get("affiliation") or "").strip():
        out.append("names no affiliation: 'unaffiliated' is an affiliation, a blank is not")

    fp = str(v.get("key_fingerprint") or "")
    if not fp.startswith("ed25519:"):
        out.append("carries %r where a key fingerprint belongs" % (fp,))
    elif author and fp == author:
        out.append("names %s, the key that signed the report: a verifier who is the author is a row "
                   "pretending to be a person" % (fp,))
    elif fp not in keys:
        out.append("names %s, which is not a published verifier key" % (fp,))
    else:
        ok, why = verify_signature(v, keys[fp], root)
        if not ok:
            out.append(why)

    if str(v.get("verdict") or "") not in VERDICTS:
        out.append("gives %r as a verdict: the only verdicts allowed are %s"
                   % (str(v.get("verdict") or ""), ", ".join(repr(x) for x in VERDICTS)))

    if not DAY.match(str(v.get("on") or "")):
        out.append("carries %r where the day belongs" % (v.get("on"),))

    scope = str(v.get("scope") or "").strip()
    if len(scope) < 30:
        out.append("states a scope of %d characters: too short to say what was actually checked"
                   % len(scope))

    return out


def check(path=None, root=None, keys_path=None):
    rows = read_rows(path or REGISTER)
    keys = published_keys(keys_path)
    author = author_fingerprint()
    problems = []
    seen = {}
    for n, v in rows:
        if v is None:
            problems.append("verifications line %d is not json" % n)
            continue
        for p in check_verification(v, keys, author, root):
            problems.append("verification %s (line %d) %s" % (v.get("id", "?"), n, p))
        key = (str(v.get("report_sha256")), str(v.get("key_fingerprint")))
        if key in seen:
            problems.append("verification %s (line %d) repeats line %d: the same key verifying the "
                            "same bytes twice counts twice" % (v.get("id", "?"), n, seen[key]))
        else:
            seen[key] = n
    return problems, rows


def render(rows=None):
    rows = read_rows(REGISTER) if rows is None else rows
    good = [v for _, v in rows if isinstance(v, dict)]
    lines = ["# Verifications", "",
             "Rendered by `python verify/verify.py --render`. Nothing on this page is counted by "
             "hand.", "",
             "**%d verification(s) on record.**" % len(good), "",
             "A verification here is a person's detached signature over their own words about a "
             "report: the report's sha256, the verdict, the date and what they actually checked. The "
             "key that signed the report cannot appear on this page -- a verifier who is the author "
             "is a row pretending to be a person.", ""]
    if good:
        lines += ["| on | verifier | affiliation | report | verdict | scope |",
                  "| --- | --- | --- | --- | --- | --- |"]
        for v in good:
            scope = re.sub(r"\s+", " ", str(v.get("scope") or "")).replace("|", "/")
            lines.append("| %s | %s | %s | `%s` | %s | %s |"
                         % (v.get("on"), v.get("verifier"), v.get("affiliation"),
                            str(v.get("report")), v.get("verdict"),
                            scope[:120] + ("..." if len(scope) > 120 else "")))
        lines.append("")
    else:
        lines += ["No verification on record. Nobody outside has signed a statement about a report "
                  "yet, or nobody has written it down. Both readings are the same file.", ""]
    lines += ["## What this page cannot say", "",
              "It cannot say a verifier is independent in any sense beyond holding a key this "
              "repository does not: independence of money, of interest and of instruction is not a "
              "field. It cannot say a verdict is right -- it says a named person signed those words "
              "about those bytes. And it cannot say the list is complete: a verification that was "
              "never filed is indistinguishable from one that was never done.", ""]
    return "\n".join(lines)


def selftest():
    checks = []
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ed25519

    tmp = os.path.join(HERE, "_st")
    if not os.path.isdir(tmp):
        os.makedirs(tmp)
    rep = os.path.join(tmp, "report.json")
    with open(rep, "w", encoding="utf-8", newline="\n") as f:
        f.write('{"report_id": "ORB-REPORT-0001"}\n')
    rep_rel = os.path.relpath(rep, ROOT).replace("\\", "/")

    priv = ed25519.Ed25519PrivateKey.generate()
    pub = priv.public_key()
    der = pub.public_bytes(serialization.Encoding.DER,
                           serialization.PublicFormat.SubjectPublicKeyInfo)
    fp = "ed25519:" + hashlib.sha256(der).hexdigest()[:16]
    pem_path = os.path.join(tmp, "verifier.pub.pem")
    with open(pem_path, "wb") as f:
        f.write(pub.public_bytes(serialization.Encoding.PEM,
                                 serialization.PublicFormat.SubjectPublicKeyInfo))
    pem_rel = os.path.relpath(pem_path, ROOT).replace("\\", "/")
    keys = {fp: {"fingerprint": fp, "name": "a reviewer", "affiliation": "unaffiliated",
                 "pem": pem_rel}}

    def v(**over):
        base = {"id": "ver.0001", "report": rep_rel, "report_sha256": sha_of(rep),
                "verifier": "a reviewer", "affiliation": "unaffiliated", "key_fingerprint": fp,
                "verdict": "confirms", "scope": "recomputed the inventory against git's tree and the "
                                                 "ledger against the inventory bytes",
                "on": "2026-12-08", "signature": ""}
        base.update(over)
        base["signature"] = base["signature"] or base64.b64encode(priv.sign(statement(base))).decode()
        return base

    def run(label, rec, expect, ks=None, author=None):
        got = check_verification(rec, ks or keys, author)
        joined = " | ".join(got)
        checks.append((label, joined == "" if expect == "ok" else expect in joined))

    run("a person's signed statement about a report is accepted", v(), "ok")
    run("a verification of a report whose bytes moved is refused",
        v(report_sha256="0" * 64), "not the report's bytes")
    run("a verification with no published key is refused",
        dict(v(), key_fingerprint="ed25519:deadbeefdeadbeef",
             signature=base64.b64encode(b"x" * 64).decode()), "not a published verifier key")
    run("a signature that is not over these words is refused",
        dict(v(), verdict="finds a problem"), "the signature does not hold")
    run("a verifier naming no affiliation is refused", v(affiliation=""), "a blank is not")
    run("a verifier naming no name is refused", v(verifier=""), "names no verifier")
    run("a verdict outside the three is refused", v(verdict="approved"), "the only verdicts")
    run("a verification with no day is refused", v(on=""), "where the day")
    run("a scope too short to say what was checked is refused", v(scope="looked at it"),
        "too short")
    run("the key that signed the report cannot verify it",
        v(), "pretending to be a person", ks=keys, author=fp)
    bad = base64.b64encode(b"0" * 64).decode()
    run("a mangled signature is refused", dict(v(), signature=bad), "the signature")

    seen = {}
    problems = []
    for n, rec in [(1, v()), (2, dict(v(), id="ver.0002"))]:
        for p in check_verification(rec, keys, None):
            problems.append(p)
        key = (rec["report_sha256"], rec["key_fingerprint"])
        if key in seen:
            problems.append("repeats line %d" % seen[key])
        else:
            seen[key] = n
    checks.append(("the same key verifying the same bytes twice is refused",
                   any("repeats" in p for p in problems)))

    import shutil
    shutil.rmtree(tmp, ignore_errors=True)
    failed = [l for l, c in checks if not c]
    for l, c in checks:
        print("  %s %s" % ("ok  " if c else "FAIL", l))
    print("%d/%d checks" % (len(checks) - len(failed), len(checks)))
    return 1 if failed else 0


def sign(priv_path, report, verdict, scope, on, name, affiliation):
    """What a verifier runs on their own machine: one line, signed with their own key."""
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ed25519
    with open(priv_path, "rb") as f:
        priv = serialization.load_pem_private_key(f.read(), password=None)
    if not isinstance(priv, ed25519.Ed25519PrivateKey):
        print("that key is not an Ed25519 private key")
        return 1
    pub = priv.public_key()
    der = pub.public_bytes(serialization.Encoding.DER,
                           serialization.PublicFormat.SubjectPublicKeyInfo)
    rec = {"id": "ver." + hashlib.sha256((report + on + name).encode("utf-8")).hexdigest()[:8],
           "report": report, "report_sha256": sha_of(os.path.join(ROOT, report)),
           "verifier": name, "affiliation": affiliation,
           "key_fingerprint": "ed25519:" + hashlib.sha256(der).hexdigest()[:16],
           "verdict": verdict, "scope": scope, "on": on, "signature": ""}
    rec["signature"] = base64.b64encode(priv.sign(statement(rec))).decode()
    print(json.dumps(rec, ensure_ascii=False, sort_keys=True))
    return 0


def main(argv):
    args = argv[1:]
    if not args:
        print(__doc__)
        return 0
    if "--selftest" in args:
        return selftest()

    def value(flag, default):
        if flag in args:
            i = args.index(flag)
            if i + 1 < len(args):
                return args[i + 1]
        return default

    if "--sign" in args:
        return sign(value("--sign", ""), value("--report", ""), value("--verdict", ""),
                    value("--scope", ""), value("--on", ""), value("--name", ""),
                    value("--affiliation", "unaffiliated"))
    if "--render" in args:
        with open(os.path.join(HERE, "VERIFICATIONS.md"), "w", encoding="utf-8",
                  newline="\n") as f:
            f.write(render())
        print("wrote verify/VERIFICATIONS.md")
        return 0
    problems, rows = check(value("--verifications", REGISTER), keys_path=value("--keys", KEYS))
    for p in problems:
        print("  " + p)
    print("%d verification(s), %d problem(s)" % (len(rows), len(problems)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))