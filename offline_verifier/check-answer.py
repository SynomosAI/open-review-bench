#!/usr/bin/env python3
"""Judge one answer to a refusal with nothing but python3 and the public key.

    python3 check-answer.py --answer answer.json --key trust/keys/report-signing-2026.pub.pem

No pip install, no network, no repository, no git, no page. The signature is checked by an
ed25519 verifier written in this file out of RFC 8032, because asking a stranger to install
`cryptography` before he can check a claim is asking him to trust a second party to check the
first one's honesty.

This is a third implementation of the same message, on purpose. `release/dispute.py` builds it,
`offline_verifier/verify.py` rebuilds it with the cryptography library, and this file rebuilds it
with the standard library alone. Three implementations that agree are worth more than one that is
well tested; three that disagree are how you find out the rule was never written down.

What it cannot say: that the quoted row was ever on the page. That is a question about committed
history and needs the repository. This answers the narrower question and says so in its output
(`history=not-checked`) rather than letting a green line imply more.
"""
import argparse
import base64
import datetime
import hashlib
import json
import os
import re
import sys

# --- ed25519, RFC 8032 section 5.1, verification only -------------------------------------------
Q = 2 ** 255 - 19
L = 2 ** 252 + 27742317777372353535851937790883648493
D = -121665 * pow(121666, Q - 2, Q) % Q
I = pow(2, (Q - 1) // 4, Q)


def _inv(a):
    return pow(a, Q - 2, Q)


def _xrecover(y):
    xx = (y * y - 1) * _inv(D * y * y + 1) % Q
    x = pow(xx, (Q + 3) // 8, Q)
    if (x * x - xx) % Q:
        x = x * I % Q
    if (x * x - xx) % Q:
        return None
    return Q - x if x % 2 else x


def _decode(b):
    if len(b) != 32:
        return None
    y = int.from_bytes(b, "little")
    sign = y >> 255
    y &= (1 << 255) - 1
    if y >= Q:
        return None
    x = _xrecover(y)
    if x is None:
        return None
    if (x & 1) != sign:
        x = Q - x
    if (-x * x + y * y - 1 - D * x * x * y * y) % Q:
        return None
    return (x, y)


def _encode(p):
    x, y = p
    return (y | ((x & 1) << 255)).to_bytes(32, "little")


def _add(p, q):
    x1, y1 = p
    x2, y2 = q
    t = D * x1 * x2 * y1 * y2 % Q
    return ((x1 * y2 + x2 * y1) * _inv(1 + t) % Q, (y1 * y2 + x1 * x2) * _inv(1 - t) % Q)


def _mul(p, e):
    r = (0, 1)
    while e:
        if e & 1:
            r = _add(r, p)
        p = _add(p, p)
        e >>= 1
    return r


_BY = 4 * _inv(5) % Q
B = (_xrecover(_BY), _BY)


def _ed25519_ok(pub, msg, sig):
    """True if `sig` is a valid signature by `pub` over `msg`. False, never an exception."""
    if len(pub) != 32 or len(sig) != 64:
        return False
    a = _decode(pub)
    r = _decode(sig[:32])
    if a is None or r is None:
        return False
    s = int.from_bytes(sig[32:], "little")
    if s >= L:
        return False
    k = int.from_bytes(hashlib.sha512(sig[:32] + pub + msg).digest(), "little") % L
    return _encode(_mul(B, s)) == _encode(_add(r, _mul(a, k)))


def _ed25519_sign(seed, msg):
    """Only used by --selftest, so the check can be shown to refuse a wrong signature too."""
    h = hashlib.sha512(seed).digest()
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= 1 << 254
    pub = _encode(_mul(B, a))
    r = int.from_bytes(hashlib.sha512(h[32:] + msg).digest(), "little") % L
    rp = _encode(_mul(B, r))
    k = int.from_bytes(hashlib.sha512(rp + pub + msg).digest(), "little") % L
    return pub, rp + ((r + k * a) % L).to_bytes(32, "little")


# --- the message, rebuilt here ----------------------------------------------------------------
SIGNS = ("claim_sha256|why_sha256|more|weighed|led_to|answered_on|quoted_row_sha256")


def row_digest(line):
    """sha256 of the trimmed bytes, first sixteen hex. Trimmed, so indentation cannot change it."""
    return hashlib.sha256(str(line).strip().encode("utf-8")).hexdigest()[:16]


def _more_of(row):
    """The digests of the evidence added, written again here. `-` for none, never a blank field.

    A blank field would make "answered before any evidence arrived" and "there was no evidence" the
    same bytes, and they are different claims.
    """
    got = sorted(str(x).strip() for x in (row.get("answered_more") or []) if str(x).strip())
    return ",".join(got) if got else "-"


def _weighed_of(row):
    """What the answer says each piece of evidence did to the conclusion: the verdicts, not the prose."""
    got = []
    for e in row.get("answered_weigh") or []:
        if isinstance(e, dict):
            sha = str(e.get("claim_sha256") or "").strip()
            v = str(e.get("verdict") or "").strip()
            if sha or v:
                got.append("%s=%s" % (sha, v))
    return ",".join(sorted(got)) if got else "-"


def _led_to_of(row):
    """What the answer says it led to, in the three shapes the writer allows.

    `git:commit:file:+added/-removed@file_sha` for a change, `none:why` for a deliberate nothing, and
    `other:<whatever>` for a row that says something this program does not recognise -- kept rather
    than dropped, because dropping it would make two different rows sign the same bytes.
    """
    led = row.get("led_to")
    if isinstance(led, dict):
        return "git:%s:%s:+%s/-%s@%s" % (str(led.get("commit", "")).strip(),
                                        str(led.get("file", "")).strip().replace("\\", "/"),
                                        led.get("added"), led.get("removed"),
                                        str(led.get("file_sha", "")).strip())
    if isinstance(led, str) and led.startswith("none:"):
        return "none:" + led.split("none:", 1)[1].strip()
    return "other:" + str(led or "").strip()


def message(row):
    """The seven fields the answering key signs, in the order release/dispute.py writes them."""
    return "|".join([
        str(row.get("claim_sha256", "")).strip(),
        str(row.get("why_sha256", "")).strip(),
        _more_of(row),
        _weighed_of(row),
        _led_to_of(row),
        str(row.get("answered_on", "")).strip(),
        str(row.get("quoted_row_sha256", "")).strip(),
    ])


def key_id_of(der):
    """The name the tree gives a key: sha256 over the whole SubjectPublicKeyInfo, first 16 hex.

    Over the DER and not over the 32 raw bytes: a key id that ignored the envelope would be the
    same for two files that are not the same file.
    """
    return "ed25519:" + hashlib.sha256(der).hexdigest()[:16]


def load_pem(path):
    """The SubjectPublicKeyInfo bytes out of a PEM, without a library to parse it.

    Two things are taken from the same bytes: the key id, which the tree defines over the whole
    envelope, and the 32 raw bytes ed25519 actually uses.
    """
    body = open(path, "rb").read()
    text = body.decode("ascii", "replace")
    m = re.search(r"-----BEGIN PUBLIC KEY-----(.+?)-----END PUBLIC KEY-----", text, re.S)
    if not m:
        raise ValueError("%s is not a PEM public key" % os.path.basename(path))
    der = base64.b64decode("".join(m.group(1).split()))
    # SubjectPublicKeyInfo: 30 len 30 len 06 03 2b 65 70 03 21 00 <32 bytes>
    if b"\x2b\x65\x70" not in der or len(der) != 44 or der[-35:-32] != b"\x03\x21\x00":
        raise ValueError("%s is not an ed25519 key" % os.path.basename(path))
    return der


def revocation(path, kid, signed_on):
    """(ok, why) from the revocation table beside the key, if there is one.

    Two kinds, and an unknown kind is a refusal rather than a pass: a table that says something this
    program cannot read is a table that cannot be said to clear the key. Missing table is also a
    refusal -- "I could not tell" printed as a pass is how a silence becomes a clean bill.
    """
    if not os.path.exists(path):
        return False, ("no revocations.json beside the key: whether this key still counted on %s is "
                       "not checked" % (signed_on or "that day"))
    try:
        d = json.loads(open(path, "rb").read().decode("utf-8"))
    except (OSError, ValueError) as e:
        return False, "the revocation table does not parse: %s" % str(e)[:80]
    hit = None
    for e in d.get("entries") or []:
        if e.get("key_id") == kid:
            hit = e
    if not hit:
        return True, "no entry in the table names this key"
    kind = hit.get("kind")
    if kind == "compromised":
        return False, ("revoked as compromised on %s: %s" % (hit.get("revoked_on"), hit.get("reason")))
    if kind == "retired":
        # Parsed, not compared as text. The tree already has a lesson with this exact shape (L1/L6:
        # a string-date comparison that shipped twenty days after the lesson naming it), and this
        # file was written with the same bug until a scanner outside it said so.
        d_answer, d_retired = _as_date(signed_on), _as_date(hit.get("revoked_on"))
        if d_answer is None or d_retired is None:
            return False, ("cannot compare %r with the retirement date %r: neither is a plain ISO date"
                           % (signed_on, hit.get("revoked_on")))
        if d_answer > d_retired:
            return False, ("retired on %s, this answer is dated %s: signed after the key was closed"
                           % (hit.get("revoked_on"), signed_on))
        return True, ("retired on %s, this answer is dated %s: before the retirement, so it stands"
                      % (hit.get("revoked_on"), signed_on))
    return False, "an entry names this key with a kind this program does not know: %r" % kind


def _as_date(s):
    """A plain ISO date, or None. No clock is read and no timezone is assumed."""
    try:
        return datetime.date(*(int(x) for x in str(s).strip().split("-")))
    except (TypeError, ValueError):
        return None


def check(answer_path, key_path):
    """[(number, ok, sentence, why)] -- ten facts, in the order the output prints them."""
    facts = []

    def f(sentence, ok, why=""):
        facts.append((sentence, bool(ok), str(why)))

    try:
        row = json.loads(open(answer_path, "rb").read().decode("utf-8"))
    except (OSError, ValueError) as e:
        f("the answer file is readable json", False, str(e)[:120])
        return facts
    f("the answer file is readable json", True, os.path.basename(answer_path))

    quoted = str(row.get("quoted_row") or "").strip()
    said = str(row.get("quoted_row_sha256") or "").strip()
    f("the answer quotes the row it answered", bool(quoted) or "no quoted_row" == "",
      quoted[:70] if quoted else "no quoted_row in the file")
    if quoted:
        f("the quoted bytes hash to the digest the answer carries", said == row_digest(quoted),
          "bytes hash to %s, the answer says %r" % (row_digest(quoted), said[:16]))
        cells = quoted.split("|")
        head = cells[1].strip().strip("`").strip() if len(cells) > 1 else ""
        f("the quoted line has the shape of a refusing row",
          bool(re.match(r"^[0-9a-f]{8,12}$", head)) and "not placed" in quoted,
          "first cell %r, %s 'not placed'" % (head[:12], "says" if "not placed" in quoted
                                              else "does not say"))
        cred = str(row.get("credential") or "").replace("refusal", "").strip()
        f("the row quoted is about the commit the answer answers",
          (not cred) or head.startswith(cred) or cred.startswith(head),
          "credential %r, row about %r" % (cred[:12], head[:12]))
    else:
        for s in ("the quoted bytes hash to the digest the answer carries",
                  "the quoted line has the shape of a refusing row",
                  "the row quoted is about the commit the answer answers"):
            f(s, False, "nothing quoted")

    msg = message(row)
    f("the message this program rebuilds covers seven fields", len(msg.split("|")) == 7,
      "%d field(s): %r" % (len(msg.split("|")), msg[:70]))

    rec = row.get("answered_sig") or {}
    if not isinstance(rec, dict) or not str(rec.get("sig") or "").strip():
        f("the answer carries a signature", False, "no answered_sig: anyone could have typed this")
        return facts
    try:
        der = load_pem(key_path)
    except (OSError, ValueError) as e:
        f("the public key is readable", False, str(e)[:120])
        return facts
    pub = der[-32:]
    kid = key_id_of(der)
    f("the answer names the key you were given", rec.get("key_id") == kid,
      "signature %r, key %r" % (rec.get("key_id"), kid))
    f("the answer names the seven fields it is signed over", str(rec.get("signs") or "") == SIGNS,
      "record says %r, this program checks %r" % (str(rec.get("signs") or "")[:60], SIGNS))
    try:
        sig = base64.b64decode(str(rec.get("sig") or ""))
    except Exception:
        sig = b""
    good = _ed25519_ok(pub, msg.encode("utf-8"), sig)
    f("the signature holds over that message", good,
      "ed25519 verified over %r" % msg[:60] if good
      else "it does not verify over %r: edited after signing, or another key" % msg[:60])
    rev = os.path.join(os.path.dirname(os.path.abspath(key_path)), "revocations.json")
    ok_rev, why_rev = revocation(rev, kid, str(row.get("answered_on") or "").strip())
    f("the key that signed was not revoked on the day it signed", ok_rev, why_rev[:120])
    return facts


def receipt(answer_path, key_path, facts):
    """One line a stranger can paste back, with everything needed to say what was checked."""
    body = open(answer_path, "rb").read()
    try:
        kid = key_id_of(load_pem(key_path))
    except Exception:
        kid = "unreadable"
    return ("orb-answer-check v1 facts=%d refused=%d verdict=%s key=%s answer_sha256=%s "
            "history=not-checked" % (len(facts), sum(1 for _s, ok, _w in facts if not ok),
                                     "PASS" if all(ok for _s, ok, _w in facts) else "FAIL", kid,
                                     hashlib.sha256(body).hexdigest()[:16]))


def selftest():
    checks = []

    def c(name, ok):
        checks.append((name, ok))

    # RFC 8032 section 7.1 test 1: a fixed vector, so this file is checked against the standard
    # and not only against itself.
    seed = bytes.fromhex("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60")
    pub_want = bytes.fromhex("d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a")
    sig_want = bytes.fromhex(
        "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b")
    pub, sig = _ed25519_sign(seed, b"")
    c("the ed25519 writer here reproduces RFC 8032 test 1 public key", pub == pub_want)
    c("the ed25519 writer here reproduces RFC 8032 test 1 signature", sig == sig_want)
    c("the ed25519 reader here accepts RFC 8032 test 1", _ed25519_ok(pub_want, b"", sig_want))
    c("the ed25519 reader here refuses the same signature over one changed byte",
      not _ed25519_ok(pub_want, b"\x00", sig_want))
    bad = bytearray(sig_want)
    bad[5] ^= 0xFF
    c("the ed25519 reader here refuses a flipped bit in the signature",
      not _ed25519_ok(pub_want, b"", bytes(bad)))

    d = os.path.join(os.environ.get("TEMP") or "/tmp", "orb_check_answer_selftest")
    os.makedirs(d, exist_ok=True)
    pem = os.path.join(d, "pub.pem")
    der = bytes.fromhex("302a300506032b6570032100") + pub_want
    open(pem, "wb").write(b"-----BEGIN PUBLIC KEY-----\n"
                          + base64.encodebytes(der)
                          + b"-----END PUBLIC KEY-----\n")
    c("the key reader here lifts the 32 bytes out of a PEM without a library", load_pem(pem)[-32:] == pub_want)
    c("the key id here is taken over the whole envelope, as the tree takes it",
      key_id_of(der) == "ed25519:" + hashlib.sha256(der).hexdigest()[:16] and len(der) == 44)

    line = "| `690ef959ec4c` | project-a: second implementation pack entry | not placed |"
    row = {"credential": "refusal 690ef959ec4c", "claim": "a claim", "status": "settled",
           "answered_by": "someone", "answered_on": "2026-12-10", "why": "because",
           "claim_sha256": hashlib.sha256(b"a claim").hexdigest()[:16],
           "why_sha256": hashlib.sha256(b"because").hexdigest()[:16],
           "quoted_row": line, "quoted_row_sha256": row_digest(line)}
    row["answered_sig"] = {"alg": "ed25519", "key_id": key_id_of(pub_want), "signs": SIGNS,
                           "sig": base64.b64encode(_ed25519_sign(seed, message(row).encode())[1]).decode()}
    row["answered_sig"]["key_id"] = key_id_of(der)
    ap = os.path.join(d, "answer.json")
    json.dump(row, open(ap, "w", encoding="utf-8"), indent=1)
    rev = os.path.join(d, "revocations.json")
    json.dump({"entries": []}, open(rev, "w", encoding="utf-8"))

    def facts(mut=None):
        r = dict(row)
        if mut:
            mut(r)
        json.dump(r, open(ap, "w", encoding="utf-8"), indent=1)
        return check(ap, pem)

    def refused(fs):
        return any(not ok for _s, ok, _w in fs)

    c("a complete answer is accepted by stdlib python alone", not refused(facts()))

    def _digest(r):
        r["quoted_row_sha256"] = "0" * 16
    c("a digest that is not over the bytes is refused", refused(facts(_digest)))

    def _nosig(r):
        r["answered_sig"] = dict(r["answered_sig"], sig=base64.b64encode(b"x" * 64).decode())
    c("a signature that does not hold is refused", refused(facts(_nosig)))

    def _other(r):
        r["credential"] = "refusal ffffffffffff"
    c("a row about another commit is refused", refused(facts(_other)))

    def _noquote(r):
        r.pop("quoted_row", None)
    c("an answer that quotes nothing is refused", refused(facts(_noquote)))

    def _reordered(r):
        r["answered_sig"] = dict(r["answered_sig"], signs="why_sha256|claim_sha256")
    c("an answer that claims a different field order is refused", refused(facts(_reordered)))

    open(ap, "w", encoding="utf-8").write("not json")
    c("a file that is not json is refused without a traceback",
      refused(check(ap, pem)) and len(check(ap, pem)) == 1)
    if os.path.exists(rev):
        os.remove(rev)
    c("with no revocation table beside the key, the answer is refused and says why",
      refused(facts()))
    json.dump({"entries": []}, open(rev, "w", encoding="utf-8"))
    c("an empty revocation table clears the key", not refused(facts()))
    json.dump({"entries": [{"key_id": key_id_of(der), "kind": "compromised", "revoked_on": "2026-12-01",
                            "reason": "leaked"}]}, open(rev, "w", encoding="utf-8"))
    c("a key revoked as compromised is refused", refused(facts()))
    json.dump({"entries": [{"key_id": key_id_of(der), "kind": "retired", "revoked_on": "2026-12-31"}]},
              open(rev, "w", encoding="utf-8"))
    c("a key retired after this answer was written still clears it", not refused(facts()))
    json.dump({"entries": [{"key_id": key_id_of(der), "kind": "retired", "revoked_on": "2026-9-5"}]},
              open(rev, "w", encoding="utf-8"))
    c("an unpadded retirement date is parsed: 2026-9-5 is before this answer's 2026-12-10, so it is refused "
      "where text order would pass it", refused(facts()))
    json.dump({"entries": [{"key_id": key_id_of(der), "kind": "retired", "revoked_on": "2026-9-5"}]},
              open(rev, "w", encoding="utf-8"))

    def _october(r):
        r["answered_on"] = "2026-10-01"
    c("a retirement in September refused against an answer dated 2026-10-01 -- text order says otherwise",
      refused(facts(_october)))
    json.dump({"entries": [{"key_id": key_id_of(der), "kind": "retired", "revoked_on": "last Tuesday"}]},
              open(rev, "w", encoding="utf-8"))
    c("a retirement date that is not a date is refused, not compared as text", refused(facts()))
    json.dump({"entries": [{"key_id": key_id_of(der), "kind": "something-new"}]},
              open(rev, "w", encoding="utf-8"))
    c("a revocation kind this program does not know is a refusal, not a pass", refused(facts()))
    json.dump({"entries": []}, open(rev, "w", encoding="utf-8"))

    c("the receipt is one line and says history was not checked",
      receipt(ap, pem, facts()).startswith("orb-answer-check v1 ") and
      "history=not-checked" in receipt(ap, pem, facts()))

    for name, ok in checks:
        print("  %s %s" % ("ok  " if ok else "FAIL", name))
    print("one-command answer check self-test %d/%d" % (sum(1 for _n, ok in checks if ok), len(checks)))
    return 0 if all(ok for _n, ok in checks) else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="judge one answer to a refusal with python3 alone")
    ap.add_argument("--answer", help="the answer file you were given")
    ap.add_argument("--key", help="the public key you were given")
    ap.add_argument("--receipt", action="store_true", help="also print the one-line receipt")
    ap.add_argument("--json", action="store_true", help="print one json object instead of lines")
    ap.add_argument("--selftest", action="store_true", help="check this program against RFC 8032")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if not a.answer or not a.key:
        ap.error("--answer and --key are both needed (or --selftest)")
    facts = check(a.answer, a.key)
    bad = sum(1 for _s, ok, _w in facts if not ok)
    if a.json:
        print(json.dumps({"schema": "orb-answer-check/1",
                          "facts": [{"check": s, "ok": ok, "why": w} for s, ok, w in facts],
                          "refused": bad, "verdict": "PASS" if not bad else "FAIL",
                          "receipt": receipt(a.answer, a.key, facts)}, indent=1))
    else:
        for n, (s, ok, w) in enumerate(facts, 1):
            print("  %s %02d %s -- %s" % ("ok  " if ok else "REFUSED", n, s, w[:150]))
            if len(facts) < 10 and not ok:
                print("       (stopped here: the answer cannot be judged further)")
        print("answer check: %d fact(s), %d refused" % (len(facts), bad))
        if a.receipt:
            print(receipt(a.answer, a.key, facts))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())

