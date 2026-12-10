#!/usr/bin/env python3
"""Read a receipt we did not write, and say what it does and does not prove.

    python3 receipts/answer_receipt.py --receipt "orb-answer-check v1 facts=10 refused=0 verdict=PASS ..."
    python3 receipts/answer_receipt.py --receipt ... --actor someone-they-are --json

The receipt is one line printed by `offline_verifier/check-answer.py --receipt`. Anyone can type that
line by hand, so nothing here proves the person ran anything. What this can do is refuse a line that
could not have come from a real run, and pin the two values that tie it to a thing we actually
shipped: the key id of our published key, and the sha256 prefix of an answer file in
`outward/answers/`. A receipt for an answer we never published is a receipt about nothing.

The one thing this program will not do is call a maintainer's own run "outside". `--actor` takes the
GitHub login that submitted the receipt; `trust/maintainers.json` names the logins that are us. A
maintainer's receipt is recorded as `own dry run`, by name, because a person checking his own work
and calling it a second opinion is the exact failure this whole line of work is about.
"""
import argparse
import hashlib
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ANSWERS = os.path.join(ROOT, "outward", "answers")
KEYS = os.path.join(ROOT, "trust", "keys")
MAINTAINERS = os.path.join(ROOT, "trust", "maintainers.json")

FIELDS = ("facts", "refused", "verdict", "key", "answer_sha256", "history")
OUTSIDE = "outside"
OWN = "own dry run"


def shipped_answers(directory=None):
    """{sha256[:16]: filename} for every answer file we published, computed here, not stored."""
    d = directory or ANSWERS
    out = {}
    if not os.path.isdir(d):
        return out
    for name in sorted(os.listdir(d)):
        if not name.endswith(".json"):
            continue
        with open(os.path.join(d, name), "rb") as f:
            out[hashlib.sha256(f.read()).hexdigest()[:16]] = name
    return out


def published_key_ids(directory=None):
    """{key id: filename} for every public key in the tree, taken the way the tree takes it."""
    d = directory or KEYS
    out = {}
    if not os.path.isdir(d):
        return out
    for name in sorted(os.listdir(d)):
        if not name.endswith(".pem"):
            continue
        body = open(os.path.join(d, name), "rb").read().decode("ascii", "replace")
        m = re.search(r"-----BEGIN PUBLIC KEY-----(.+?)-----END PUBLIC KEY-----", body, re.S)
        if not m:
            continue
        import base64
        der = base64.b64decode("".join(m.group(1).split()))
        out["ed25519:" + hashlib.sha256(der).hexdigest()[:16]] = name
    return out


def maintainers(path=None):
    p = path or MAINTAINERS
    try:
        d = json.loads(open(p, "rb").read().decode("utf-8"))
    except (OSError, ValueError):
        return []
    return [str(x).strip().lower() for x in (d.get("logins") or []) if str(x).strip()]


def who(actor, path=None):
    """(label, why). Absent actor is not a pass: an unattributed receipt is not an outside one."""
    a = str(actor or "").strip().lower()
    if not a:
        return "unattributed", ("no GitHub login given: this receipt cannot be called outside, and "
                                "cannot be called ours either")
    if a in maintainers(path):
        return OWN, "login %r is a maintainer of this repository, recorded as our own run" % a
    return OUTSIDE, "login %r is not a maintainer of this repository" % a


def parse(line):
    """(fields dict, [problems]). Refuses anything that is not the exact line our checker prints."""
    text = " ".join(str(line or "").split())
    if not text:
        return {}, ["empty receipt"]
    parts = text.split(" ")
    if len(parts) < 3 or parts[0] != "orb-answer-check" or parts[1] != "v1":
        return {}, ["it does not start with 'orb-answer-check v1'"]
    kv = {}
    order = []
    for token in parts[2:]:
        if "=" not in token:
            return {}, ["token %r is not key=value" % token[:40]]
        k, v = token.split("=", 1)
        kv[k] = v
        order.append(k)
    problems = []
    if tuple(order) != FIELDS:
        problems.append("the fields are %s, and this program reads %s"
                        % ("|".join(order), "|".join(FIELDS)))
    return kv, problems


def judge(line, actor=None, answers_dir=None, keys_dir=None, maint_path=None):
    """[(check, ok, why)] -- what the receipt proves, in the order it is printed."""
    kv, problems = parse(line)
    facts = []

    def f(name, ok, why=""):
        facts.append((name, bool(ok), str(why)))

    f("the receipt is one line in the shape our checker prints", not problems,
      "; ".join(problems) if problems else "orb-answer-check v1 " + " ".join(FIELDS))
    if problems:
        return facts

    def number(k):
        try:
            return int(kv.get(k))
        except (TypeError, ValueError):
            return None

    n, refused = number("facts"), number("refused")
    f("it counts a plausible number of facts and refusals",
      n is not None and refused is not None and 6 <= n <= 20 and 0 <= refused <= n,
      "facts=%r refused=%r" % (kv.get("facts"), kv.get("refused")))
    f("its verdict agrees with its own refusal count",
      (kv.get("verdict") == "PASS" and refused == 0) or (kv.get("verdict") == "FAIL" and refused),
      "verdict=%r, refused=%r" % (kv.get("verdict"), kv.get("refused")))
    f("it says the history question was not checked",
      kv.get("history") == "not-checked",
      "history=%r: a receipt that does not say this is claiming more than the checker can know"
      % kv.get("history"))

    keys = published_key_ids(keys_dir)
    kid = kv.get("key") or ""
    f("it names a key this repository published", kid in keys,
      ("%s is %s" % (kid, keys[kid])) if kid in keys else "%r is not one of our published keys" % kid[:40])

    answers = shipped_answers(answers_dir)
    sha = kv.get("answer_sha256") or ""
    f("it names an answer file we shipped", sha in answers,
      ("%s is %s" % (sha, answers[sha])) if sha in answers
      else "%r is not in outward/answers/: a receipt for an unpublished answer proves nothing" % sha[:40])

    label, why = who(actor, maint_path)
    f("it is attributed to someone who is not us", label == OUTSIDE,
      why + (" -- recorded as %s" % label))
    return facts


def row(line, actor=None, **kw):
    """The ledger row this receipt earns. Written only when every check passes."""
    facts = judge(line, actor, **kw)
    bad = [x for x in facts if not x[1]]
    kv, _ = parse(line)
    return {"schema": "orb-answer-receipt/1",
            "receipt": " ".join(str(line).split()),
            "actor": str(actor or "").strip(),
            "standing": who(actor, kw.get("maint_path"))[0],
            "verdict": "accepted" if not bad else "refused",
            "refused_checks": [x[0] for x in bad],
            "key": kv.get("key", ""),
            "answer_sha256": kv.get("answer_sha256", "")}


def selftest():
    import tempfile
    checks = []

    def c(name, ok):
        checks.append((name, ok))

    tmp = tempfile.mkdtemp()
    ad = os.path.join(tmp, "answers")
    kd = os.path.join(tmp, "keys")
    os.makedirs(ad)
    os.makedirs(kd)
    body = b'{"row": "an answer for the test"}'
    open(os.path.join(ad, "demo.json"), "wb").write(body)
    sha = hashlib.sha256(body).hexdigest()[:16]

    der = bytes.fromhex("302a300506032b6570032100d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a")
    import base64
    open(os.path.join(kd, "k.pub.pem"), "wb").write(
        b"-----BEGIN PUBLIC KEY-----\n" + base64.encodebytes(der) + b"-----END PUBLIC KEY-----\n")
    kid = "ed25519:" + hashlib.sha256(der).hexdigest()[:16]

    mp = os.path.join(tmp, "maintainers.json")
    json.dump({"logins": ["zhaoxinghua09-cell"]}, open(mp, "w"))

    good = ("orb-answer-check v1 facts=10 refused=0 verdict=PASS key=%s answer_sha256=%s "
            "history=not-checked" % (kid, sha))
    kw = dict(answers_dir=ad, keys_dir=kd, maint_path=mp)

    def refused(line, actor="someone-else", **extra):
        return any(not ok for _n, ok, _w in judge(line, actor, **kw, **extra))

    c("a complete receipt from a stranger is accepted", not refused(good))
    c("the same receipt from a maintainer is refused as our own run",
      refused(good, actor="zhaoxinghua09-cell"))
    c("the same receipt with no login at all is refused",
      refused(good, actor=""))
    c("a receipt for an answer we never shipped is refused",
      refused(good.replace(sha, "0" * 16)))
    c("a receipt naming a key we never published is refused",
      refused(good.replace(kid, "ed25519:" + "0" * 16)))
    c("a receipt that does not say history was not checked is refused",
      refused(good.replace("history=not-checked", "history=checked")))
    c("a receipt whose verdict contradicts its refusal count is refused",
      refused(good.replace("verdict=PASS", "verdict=FAIL")))
    c("a receipt claiming more facts than any run can produce is refused",
      refused(good.replace("facts=10", "facts=99")))
    c("a receipt with the fields in another order is refused",
      refused("orb-answer-check v1 refused=0 facts=10 verdict=PASS key=%s answer_sha256=%s "
              "history=not-checked" % (kid, sha)))
    c("a line that is not a receipt at all is refused", refused("I checked it, it's fine"))
    c("an empty line is refused", refused("   "))
    c("a receipt with extra whitespace is read, because a copy-paste is not a defect",
      not refused("  " + good.replace(" ", "   ") + "  "))
    c("a FAIL receipt with a non-zero refused count is read without being called malformed",
      not refused(good.replace("facts=10", "facts=9").replace("refused=0", "refused=1")
                  .replace("verdict=PASS", "verdict=FAIL")))
    c("the ledger row of an accepted stranger receipt says outside",
      row(good, "someone-else", **kw)["standing"] == OUTSIDE and row(good, "someone-else", **kw)["verdict"] == "accepted")
    c("the ledger row of a maintainer receipt says own dry run, and is refused",
      row(good, "zhaoxinghua09-cell", **kw)["standing"] == OWN and row(good, "zhaoxinghua09-cell", **kw)["verdict"] == "refused")
    c("a missing maintainers file makes every receipt ours, not outside",
      who("someone-else", os.path.join(tmp, "nope.json"))[0] == OUTSIDE and
      who("", None)[0] == "unattributed")

    for name, ok in checks:
        print("  %s %s" % ("ok  " if ok else "FAIL", name))
    print("answer receipt reader self-test %d/%d" % (sum(1 for _n, ok in checks if ok), len(checks)))
    return 0 if all(ok for _n, ok in checks) else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="read a receipt we did not write")
    ap.add_argument("--receipt", help="the one line, as printed by check-answer.py --receipt")
    ap.add_argument("--receipt-file", help="or a file holding it")
    ap.add_argument("--actor", default="", help="the GitHub login that submitted it")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    line = a.receipt or ""
    if a.receipt_file:
        line = io.open(a.receipt_file, encoding="utf-8").read()
    if not line.strip():
        ap.error("--receipt or --receipt-file is needed (or --selftest)")
    facts = judge(line, a.actor)
    bad = [x for x in facts if not x[1]]
    if a.json:
        print(json.dumps({"schema": "orb-answer-receipt-check/1",
                          "checks": [{"check": n, "ok": ok, "why": w} for n, ok, w in facts],
                          "refused": len(bad), "row": row(line, a.actor)}, indent=1, ensure_ascii=False))
    else:
        for i, (n, ok, w) in enumerate(facts, 1):
            print("  %s %02d %s -- %s" % ("ok  " if ok else "REFUSED", i, n, w[:150]))
        print("receipt check: %d check(s), %d refused, standing=%s"
              % (len(facts), len(bad), who(a.actor)[0]))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())