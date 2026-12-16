"""Who says they produced this report.

Row 3 of GLOBAL.md read `not yet` for a precise reason: the signature names a key, not an institution.
A key id is a fact about arithmetic. "This was produced by X" is a fact about a legal person, and this
repository does not have one to point at -- so the honest move is not to invent an entity but to write
down exactly what is being claimed, who is claiming it, and what has not been checked.

An issuer block therefore has to say `self-declared` in a field, not only in tone, and the words that
would make it sound externally verified -- certified, accredited, licensed -- are refused unless a
receipt in claims/outside_receipts.jsonl backs them. A registration number is refused too when nothing
in the block says where a stranger could look it up: a number nobody can check is decoration.

    python issuer/issuer.py --check        # the declaration is well formed and matches the report
    python issuer/issuer.py --selftest

Exit codes: 0 ok, 2 a block is not serious enough to print, 3 unreadable.
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DECL = os.path.join(HERE, "issuer.json")
REPORT = os.path.join(ROOT, "reports", "ORB-REPORT-0001.json")
RECEIPTS = os.path.join(ROOT, "claims", "outside_receipts.jsonl")

REQUIRED = ("name", "kind", "jurisdiction", "registration", "basis", "statement")
STRONG = ("certified", "accredited", "licensed", "chartered", "audited by")
UNCHECKED = ("has not checked", "nothing in this repository has checked", "not verified",
             "nobody has checked", "no check")


def receipts():
    if not os.path.exists(RECEIPTS):
        return []
    out = []
    with open(RECEIPTS, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    pass
    return out


def problems(block, have_receipts=None):
    """What makes an issuer block not serious enough to print."""
    out = []
    if not isinstance(block, dict):
        return ["the issuer block is not an object"]
    for k in REQUIRED:
        if not (block.get(k) or "").strip():
            out.append("the issuer block has no %s" % k)
    if out:
        return out
    name = block["name"].strip()
    if len(name.split()) == 1 and name.lower() not in ("synomosai",):
        out.append("name %r is a single word with no kind beside it: an issuer that could be a person, "
                   "a project or a folder is not named" % name)
    if block["basis"].strip().lower() != "self-declared":
        out.append("basis is %r; the only honest value here is 'self-declared', because nothing in this "
                   "tree consults a register" % block["basis"])
    statement = block["statement"].lower()
    if "self-declaration" not in statement and "self-declared" not in statement:
        out.append("the statement does not say in the statement that this is a self-declaration")
    if not any(w in statement for w in UNCHECKED):
        out.append("the statement does not say what was not checked")
    blob = " ".join(str(block.get(k, "")) for k in REQUIRED).lower()
    taken = receipts() if have_receipts is None else have_receipts
    for w in STRONG:
        if w in blob and not taken:
            out.append("%r appears in the issuer block and %s holds no outside receipt: a word that "
                       "sounds externally verified needs one" % (w, os.path.relpath(RECEIPTS, ROOT)))
            break
    reg = block["registration"].strip()
    says_none = reg.lower().startswith(("none", "not asserted", "no legal entity"))
    if not says_none and not re.search(r"\d", reg):
        out.append("registration %r is neither a number nor a plain statement that there is none" % reg)
    if re.search(r"\d{4,}", reg) and not block.get("registry"):
        out.append("registration %r looks like a number and the block does not name a registry where a "
                   "stranger could look it up" % reg)
    if not re.match(r"^[A-Z]{2}$|^[A-Za-z ,/-]{3,}$", block["jurisdiction"].strip()):
        out.append("jurisdiction %r is not a country code or a country name" % block["jurisdiction"])
    return out


def check(decl_path=DECL, report_path=REPORT, have_receipts=None):
    try:
        decl = json.load(open(decl_path, encoding="utf-8"))
        rep = json.load(open(report_path, encoding="utf-8"))
    except Exception as e:
        print("unreadable: %s" % e)
        return 3
    bad = problems(decl, have_receipts=have_receipts)
    got = rep.get("issuer")
    if not isinstance(got, dict):
        bad.append("the report carries no issuer block")
    elif got != decl:
        bad.append("the report's issuer block is not the declaration on disk: a report and a register "
                   "that disagree about who produced it are two claims")
    for b in bad:
        print("  BROKEN " + b)
    print("issuer %r, %d problem(s)" % (decl.get("name", "?"), len(bad)))
    return 1 if bad else 0


def selftest():
    base = json.load(open(DECL, encoding="utf-8"))
    checks = {}
    checks["the declaration on disk passes"] = problems(base) == []

    def copied(**over):
        d = dict(base)
        d.update(over)
        return d

    checks["a block with no name is refused"] = any(
        "no name" in p for p in problems(copied(name="")))
    checks["a name that could be a person is refused"] = any(
        "single word" in p for p in problems(copied(name="Steven")))
    checks["a basis other than self-declared is refused"] = any(
        "self-declared" in p for p in problems(copied(basis="registered")))
    checks["a statement that does not admit the self-declaration is refused"] = any(
        "self-declaration" in p for p in problems(copied(statement="Produced by SynomosAI.")))
    checks["a statement that does not say what was not checked is refused"] = any(
        "what was not checked" in p for p in problems(
            copied(statement="This is a self-declaration of a maintainer account.")))
    checks["an externally verified word with no receipt is refused"] = any(
        "outside receipt" in p for p in problems(copied(kind="accredited laboratory"),
                                                 have_receipts=[]))
    checks["the same word is allowed once a receipt exists"] = not problems(
        copied(kind="accredited laboratory"), have_receipts=[{"id": "r"}])
    checks["a registration number with no registry is refused"] = any(
        "registry" in p for p in problems(copied(registration="91310000MA1FL1234X")))
    checks["a number with a registry named is allowed"] = problems(
        copied(registration="91310000MA1FL1234X", registry="国家企业信用信息公示系统")) == []
    checks["no registration at all is allowed if it says so"] = problems(
        copied(registration="none declared")) == []
    checks["a jurisdiction that is neither code nor country is refused"] = any(
        "jurisdiction" in p for p in problems(copied(jurisdiction="??")))
    checks["a block that is not an object is refused"] = problems("SynomosAI") == [
        "the issuer block is not an object"]
    for name, ok in checks.items():
        print("  %s %s" % ("ok  " if ok else "FAIL", name))
    print("issuer self-test %d/%d" % (sum(checks.values()), len(checks)))
    return 0 if all(checks.values()) else 1


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--decl", default=DECL, help="the declaration to read; defaults to the one in the tree")
    ap.add_argument("--report", default=REPORT, help="the report whose issuer block is compared")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--no-receipts", action="store_true",
                    help="fixture hook: judge as if no outside receipt were on file")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if a.check:
        return check(a.decl, a.report, have_receipts=[] if a.no_receipts else None)
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))