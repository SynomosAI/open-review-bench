# -*- coding: utf-8 -*-
"""Settle a dispute in a way that says who settled it, and signs what it says.

Until this round the ledger had two states and no author for the second one. `settled` could be produced by
editing a line, and nothing downstream could tell that from a dispute that was actually answered. So the
answer gets fields: who answered, on what day, against which reading, and why — plus the digest of the claim
it answered, so that answering cannot quietly rewrite the complaint on the way out.

And, since a name is only as good as the person who typed it, the answer is signed: ed25519 over
`claim_sha256|led_to|answered_on` with the key whose public half lives in `trust/keys/`. The private half
never leaves the operator's machine, so this tool can only settle a dispute where that key is, and a
checkout without it can only refuse. That is a limit worth stating plainly: it makes the ledger
unforgeable by everyone who does not hold the key, and it also means one person has to hold it.

    python release/dispute-answer.py --list
    python release/dispute-answer.py --credential 278e03b6 --by "Jane Doe" --why "recounted, 2553 is right" --led-to d28ac7f1:release/dispute.py
    python release/dispute-answer.py --credential 278e03b6 --by "Jane Doe" --why "..." --append
    python release/dispute.py --render
"""
import hashlib
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LEDGER = os.path.join(HERE, "disputes.jsonl")
CHAIN = os.path.join(HERE, "rereads.jsonl")
KEY = os.environ.get("ORB_ANSWER_KEY") or os.path.join(os.path.expanduser("~"), ".orb_report_key.pem")
sys.path.insert(0, HERE)

import dispute  # noqa: E402  the message an answer is signed over lives with the checker, not here


def claim_sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def fingerprint(commit, path):
    """The three numbers dispute.py will recompute — asked of git here, never typed by the answerer."""
    return dispute.diff_fingerprint(commit, path)


def signer(key_path=None):
    """A function that signs one answer, with the key whose public half the repository publishes.

    Two refusals happen before anything is written: a private key that is not the published one (the
    signature would be unfalsifiable and meaningless -- an answer signed by a stranger is exactly what
    the ledger already could not tell from a real one), and a key that has been revoked.
    """
    import base64
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.serialization import load_pem_private_key
    path = key_path or KEY
    sign = dispute.signer_module()
    _pub, kid = sign.load_public()
    if not os.path.exists(path):
        raise SystemExit("no private key at %s: only the holder of the published key can settle a "
                         "dispute, and this machine does not hold it. A run without it can check the "
                         "ledger and cannot answer in it." % path)
    with open(path, "rb") as f:
        priv = load_pem_private_key(f.read(), password=None)
    der = priv.public_key().public_bytes(serialization.Encoding.DER,
                                        serialization.PublicFormat.SubjectPublicKeyInfo)
    mine = sign.key_id(der)
    if mine != kid:
        raise SystemExit("the key at %s is %s; the repository publishes %s. An answer signed by a key "
                         "nobody can look up would verify nowhere, and reading as 'answered' is the "
                         "problem this round is about" % (path, mine, kid))
    rev = sign.revocation_for(kid)
    if rev:
        raise SystemExit("refusing to sign with %s: it was revoked as %s on %s -- %s"
                         % (kid, rev.get("kind"), rev.get("revoked_on"), rev.get("reason")))

    def sign_row(row):
        sig = priv.sign(dispute.answer_message(row).encode("utf-8"))
        return {"alg": "ed25519", "key_id": kid, "sig": base64.b64encode(sig).decode("ascii"),
                "signs": dispute.SIGNS}

    return sign_row, kid


def load():
    return [json.loads(l) for l in io.open(LEDGER, encoding="utf-8") if l.strip()]


def current_credential():
    rows = [json.loads(l) for l in io.open(CHAIN, encoding="utf-8") if l.strip()]
    return (rows[-1].get("credential") or "").strip()


def is_open(r):
    """Pure: unanswered, and not a supplement, which is evidence added to a dispute already on the list.

    Round 49 made this distinction; before it every line that was not settled counted as a dispute, and
    one complaint with two pieces of evidence would have looked like two arguments to answer.
    """
    return str(r.get("status", "")).lower() not in ("settled", "supplement")


def settle(rows, prefix, by, why, as_of, today, led_to=None, fp=None, sign=None, signer_id="ed25519:?",
           answered_more=None, weigh=None):
    """Pure: one open row becomes settled, or nothing is touched and the reason is named.

    `sign` is a function that turns the finished row into a signature record. It is a parameter rather
    than something this module does itself so that the self-test can pass an in-memory key and the
    command line can pass the key on this machine -- and so that there is no code path here that
    settles a dispute without one.
    """
    hits = [i for i, r in enumerate(rows) if is_open(r) and prefix in (r.get("credential") or "")]
    if not hits:
        return None, ["no open dispute mentions %r: there is nothing to answer, and inventing an answer "
                      "would put a settled line in a ledger that never held the complaint" % prefix]
    if len(hits) > 1:
        return None, ["%d open disputes mention %r; name more of the credential" % (len(hits), prefix)]
    i = hits[0]
    r = dict(rows[i])
    if not str(by).strip() or not str(why).strip():
        return None, ["an answer needs a name and a reason: a settled line with no author is the state "
                      "this tool exists to make impossible"]
    led = led_to
    if isinstance(led, str) and led.startswith("none:"):
        if len(led.split("none:", 1)[1].strip()) < 10:
            return None, ["you said nothing changed and gave no reason: an acknowledgement with no "
                          "sentence is indistinguishable from an answer nobody looked into"]
    elif not led:
        return None, ["an answer has to say what it led to: --led-to <commit>:<path> for a correction, or "
                      "--acknowledged-only '<why nothing needed to change>' for an answer that changed "
                      "nothing. Silence here is the difference between an apology and a fix"]
    else:
        got = fp if fp is not None else fingerprint(led["commit"], led["file"])
        if got is None:
            return None, ["git shows no change to %r in commit %r: that commit did not touch that file, so "
                          "there is no correction to point at" % (led["file"], led["commit"])]
        led = dict(led)
        led.update(got)
    if not callable(sign):
        return None, ["an answer nobody can check is a name typed into a text file: settling needs a "
                      "signature over claim_sha256|why_sha256|more|weighed|led_to|answered_on, made with the "
                      "published key, and no key was offered"]
    r.update({"status": "settled", "answered_by": by.strip(), "answered_on": today,
              "answered_as_of": as_of, "why": why.strip(), "why_sha256": dispute.why_digest(why),
              "led_to": led, "claim_sha256": claim_sha(r["claim"]), "answer_key": signer_id})
    # Round 49: the answer names the evidence added to this dispute while it was open. Not a subset and
    # not a superset — an answer that picks which evidence it answers is answering a version of the
    # complaint that nobody filed.
    filed = sorted(str(x.get("claim_sha256") or "").strip()
                   for x in dispute.supplements_of(rows, r["claim_sha256"]))
    r["answered_more"] = filed
    if answered_more is not None:
        said = sorted(str(x).strip() for x in answered_more if str(x).strip())
        if said != filed:
            return None, ["--answered-more names %d piece(s) of evidence and the ledger holds %d against "
                          "this dispute: an answer cannot choose which evidence it answers" % (len(said),
                                                                                              len(filed))]
    # Round 50: naming the evidence is not weighing it. For every piece filed, the answer has to say
    # whether the conclusion held or changed, and a "changed" with nothing to point at is refused here
    # for the same reason the checker refuses it: an answer that moved has to record what moved.
    r["answered_weigh"] = []
    if filed:
        got = weigh if weigh is not None else {}
        entries = []
        for sha in filed:
            item = got.get(sha)
            if isinstance(item, dict):
                verdict, sentence = item.get("verdict"), item.get("why")
            elif isinstance(item, (tuple, list)) and len(item) == 2:
                verdict, sentence = item
            else:
                verdict, sentence = None, None
            v = str(verdict or "").strip().lower()
            if not v:
                return None, ["evidence %r was filed against this dispute and the answer does not say what "
                              "it did to the conclusion: --weigh <digest>=held|changed:<sentence>. Naming a "
                              "document and reading it are different claims" % sha]
            if v not in dispute.VERDICTS:
                return None, ["%r is not one of the two outcomes a reader can check (%s): 'considered' is "
                              "what cannot be caught being false" % (v, " or ".join(dispute.VERDICTS))]
            if len(str(sentence or "").strip()) < 20:
                return None, ["the weighing for %r says %s and not what followed from it: 'looked at it' "
                              "with no sentence is the same record as 'did not look'" % (sha, v)]
            if v == "changed" and not isinstance(led, dict):
                return None, ["the answer says evidence %r changed it and records no change: an answer that "
                              "moved has to point at what moved (--led-to <commit>:<path>)" % sha]
            entries.append({"claim_sha256": sha, "verdict": v, "why": str(sentence).strip()})
        extra = sorted(set(got) - set(filed))
        if extra:
            return None, ["the answer weighs %r, which was never filed against this dispute" % extra[0]]
        r["answered_weigh"] = entries
    r["answered_sig"] = sign(r)
    out = list(rows)
    out[i] = r
    return out, []


def write(rows):
    with io.open(LEDGER, "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")


def selftest():
    checks = []

    def c(name, ok):
        checks.append((name, ok))

    import base64
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    priv = Ed25519PrivateKey.generate()

    def test_sign(row):
        return {"alg": "ed25519", "key_id": "ed25519:selftest", "signs": dispute.SIGNS,
                "sig": base64.b64encode(priv.sign(dispute.answer_message(row).encode("utf-8"))).decode("ascii")}

    def holds(row):
        rec = row.get("answered_sig") or {}
        try:
            priv.public_key().verify(base64.b64decode(rec.get("sig") or ""),
                                     dispute.answer_message(row).encode("utf-8"))
            return True
        except (InvalidSignature, ValueError):
            return False

    def S(rows, prefix, by, why, as_of, today, led=None, fp=None, weigh=None):
        return settle(rows, prefix, by, why, as_of, today, led, fp, sign=test_sign, weigh=weigh)

    base = {"on": "2026-12-09", "by": "Jane", "credential": "orb-read aaaa1111 ec302a18714c dddd 2553",
            "claim": "recounted 2559", "status": "open"}
    fake = {"added": 12, "removed": 3, "file_sha": "0123456789ab"}
    rows, bad = S([base], "aaaa1111", "Steven", "recounted and 2553 is right", "orb-read x", "d",
                  {"commit": "abc1234def56", "file": "release/reread.py"}, fake)
    c("an open dispute can be answered", rows is not None and not bad)
    c("the answer carries a name", rows and rows[0]["answered_by"] == "Steven")
    c("the answer carries the reading it is about", rows and rows[0]["answered_as_of"] == "orb-read x")
    c("the answer keeps the complaint's digest", rows and rows[0]["claim_sha256"] == claim_sha(base["claim"]))
    c("the answer carries a signature over the row it wrote", rows and holds(rows[0]))
    c("the answer records which key signed it", rows and rows[0].get("answer_key") == "ed25519:?")
    c("the answer carries the digest of its reason",
      rows and rows[0]["why_sha256"] == dispute.why_digest("recounted and 2553 is right"))
    c("a reason with different leading spaces is the same reason",
      dispute.why_digest("  recounted and 2553 is right  ") == dispute.why_digest("recounted and 2553 is right"))
    c("the signature says which fields it covers", rows and rows[0]["answered_sig"]["signs"] == dispute.SIGNS)

    # Round 49: an answer names the evidence that was added while the dispute was open, and the signature
    # covers those digests — so evidence added after the signing breaks it rather than slipping past it.
    sup_sha = dispute.hashlib.sha256(base["claim"].encode("utf-8")).hexdigest()[:16]
    more = {"on": "2026-12-09", "by": "a stranger", "credential": base["credential"],
            "claim": "also: the 2025 edition of the same clause says 2559", "status": "supplement",
            "supplements": sup_sha,
            "claim_sha256": dispute.hashlib.sha256(b"also: the 2025 edition of the same clause says 2559"
                                                  ).hexdigest()[:16],
            "added": "the 2025 edition of the clause, which the first message did not quote"}
    rows2, bad_m = S([dict(base, claim_sha256=claim_sha), more], "aaaa1111", "Steven",
                     "recounted both editions", "x", "2026-12-09", "none: the count stands in both",
                     {"added": 0, "removed": 0, "file_sha": "0" * 12},
                     weigh={more["claim_sha256"]: ("held", "recounted both editions and the count is 2553")})
    _r0, bad_nw = settle([dict(base, claim_sha256=claim_sha), more], "aaaa1111", "Steven",
                         "recounted both editions", "x", "2026-12-09", "none: the count stands in both",
                         sign=test_sign)
    c("an answer that names evidence and does not weigh it is refused", _r0 is None and bad_nw)
    held = {more["claim_sha256"]: ("held", "recounted with both editions and the count is 2553 either way")}
    rows3, bad_w = settle([dict(base, claim_sha256=claim_sha), more], "aaaa1111", "Steven",
                          "recounted both editions", "x", "2026-12-09", "none: the count stands in both",
                          sign=test_sign, weigh=held)
    c("an answer that says the evidence held is accepted", rows3 and not bad_w)
    c("the weighing is in the row and in the signed message",
      rows3 and rows3[0]["answered_weigh"][0]["verdict"] == "held"
      and "=held" in dispute.answer_message(rows3[0]))
    _r, bad_w2 = settle([dict(base, claim_sha256=claim_sha), more], "aaaa1111", "Steven", "why", "x", "d",
                        "none: the count stands in both", sign=test_sign,
                        weigh={more["claim_sha256"]: ("changed", "the 2025 edition says 2559, so 2553 is wrong")})
    c("an answer that says the evidence moved it and records no change is refused", _r is None and bad_w2)
    _r, bad_w3 = settle([dict(base, claim_sha256=claim_sha), more], "aaaa1111", "Steven", "why", "x", "d",
                        "none: the count stands in both", sign=test_sign,
                        weigh={more["claim_sha256"]: ("held", "looked")})
    c("a weighing with no sentence is refused", _r is None and bad_w3)
    c("an answer names the evidence added while the dispute was open",
      rows2 and rows2[0]["answered_more"] == [more["claim_sha256"]])
    c("the signed message carries that evidence, not just the complaint",
      rows2 and more["claim_sha256"] in dispute.answer_message(rows2[0]))
    _r, bad_c = settle([dict(base, claim_sha256=claim_sha), more], "aaaa1111", "Steven", "why", "x", "d",
                       "none: nothing to change here at all",
                       sign=test_sign, answered_more=[])
    c("an answer cannot choose which evidence it answers", _r is None and bad_c)
    _r, bad_ok = settle([dict(base, claim_sha256=claim_sha), more], "aaaa1111", "Steven",
                        "recounted both editions", "x", "d", "none: the count stands in both",
                        sign=test_sign, answered_more=[more["claim_sha256"]], weigh=held)
    c("naming every piece of evidence is accepted", _r and not bad_ok)
    c("evidence filed after the answer was signed is caught, not waved through",
      rows and dispute.settled_problems([rows[0], more]) != [])
    _r, bad0 = settle([base], "aaaa1111", "Steven", "why", "x", "d",
                      {"commit": "abc1234def56", "file": "release/reread.py"}, fake)
    c("an answer with no signer is refused", _r is None and bad0)
    _r, bad2 = S([base], "bbbb2222", "Steven", "why", "x", "d", {"commit": "abc1234def56", "file": "f"},
                 {"added": 1, "removed": 1, "file_sha": "aaa"})
    c("an unknown credential is refused", _r is None and bad2)
    _r, bad3 = S([dict(base, status="settled")], "aaaa1111", "S", "w", "x", "d",
                 {"commit": "abc1234def56", "file": "f"}, {"added": 1, "removed": 1, "file_sha": "aaa"})
    c("a settled dispute cannot be answered twice", _r is None and bad3)
    _r, bad4 = S([base], "aaaa1111", "  ", "why", "x", "d", {"commit": "abc1234def56", "file": "f"},
                 {"added": 1, "removed": 1, "file_sha": "aaa"})
    c("an answer with no name is refused", _r is None and bad4)
    _r, bad5 = S([base], "aaaa1111", "Steven", " ", "x", "d", {"commit": "abc1234def56", "file": "f"},
                 {"added": 1, "removed": 1, "file_sha": "aaa"})
    c("an answer with no reason is refused", _r is None and bad5)
    rows6, bad6 = S([base], "aaaa1111", "S", "recounted", "x", "d",
                    {"commit": "abc1234def56", "file": "release/reread.py"}, fake)
    c("a correction is recorded where it happened",
      rows6 and rows6[0]["led_to"]["file"] == "release/reread.py")
    c("the correction carries what changed, not just where",
      rows6 and (rows6[0]["led_to"]["added"], rows6[0]["led_to"]["removed"]) == (12, 3))
    _r, bad10 = S([base], "aaaa1111", "S", "w", "x", "d", {"commit": "abc1234def56", "file": "f"}, None)
    c("a named change git cannot show is refused", _r is None and bad10)
    rows7, bad7 = S([base], "aaaa1111", "S", "read it twice, nothing to fix", "x", "d",
                    "none: the reading was right and the credential matches")
    c("an answer with nothing to fix is recorded in words", rows7 is not None and not bad7)
    _r, bad8 = S([base], "aaaa1111", "S", "why", "x", "d", "none: ")
    c("an empty 'nothing changed' is refused", _r is None and bad8)
    _r, bad9 = S([base], "aaaa1111", "S", "why", "x", "d")
    c("an answer that says nothing about what changed is refused", _r is None and bad9)
    # A settled row that was edited after it was signed no longer holds: this is the whole point of
    # signing three fields rather than the line, and it is checked on the row as it would be written.
    moved = dict(rows6[0])
    moved["led_to"] = dict(moved["led_to"], added=99)
    c("a signed answer whose change count was edited afterwards no longer holds", not holds(moved))
    moved2 = dict(rows6[0], answered_on="2027-01-01")
    c("a signed answer whose day was moved afterwards no longer holds", not holds(moved2))
    moved3 = dict(rows6[0], why="nobody looked into it and we closed it anyway")
    # The signature covers the digest of the reason, not the reason: replacing the sentence leaves a
    # valid signature over a digest that no longer matches, which is why this one is caught by the
    # digest check rather than by the signature.
    c("a signed answer whose reason was replaced afterwards no longer holds",
      holds(moved3) and dispute.settled_problems([moved3])
      and not dispute.settled_problems([rows6[0]]))

    for name, ok in checks:
        print("  %s %s" % ("ok  " if ok else "FAIL", name))
    print("dispute-answer self-test %d/%d" % (sum(1 for _n, ok in checks if ok), len(checks)))
    return 0 if all(ok for _n, ok in checks) else 1


def main(argv):
    if "--selftest" in argv:
        return selftest()
    rows = load() if os.path.exists(LEDGER) else []
    if "--list" in argv:
        op = [r for r in rows if is_open(r)]
        print("%d open dispute(s)" % len(op))
        for r in op:
            print("  %s  by %s: %s" % (r.get("credential"), r.get("by"), (r.get("claim") or "")[:70]))
        return 0
    if "--by" not in argv or "--why" not in argv:
        print("--by and --why are required: an answer has an author and a reason")
        return 2
    by = argv[argv.index("--by") + 1]
    why = argv[argv.index("--why") + 1]
    prefix = argv[argv.index("--credential") + 1] if "--credential" in argv else ""
    led = None
    if "--acknowledged-only" in argv:
        led = "none: " + argv[argv.index("--acknowledged-only") + 1]
    elif "--led-to" in argv:
        spec = argv[argv.index("--led-to") + 1]
        commit, _, path = spec.partition(":")
        led = {"commit": commit.strip(), "file": path.strip()}
    key_path = argv[argv.index("--key") + 1] if "--key" in argv else None
    try:
        sign_row, kid = signer(key_path)
    except SystemExit as e:
        print("  NO KEY  %s" % e)
        print("nothing written: an unsigned answer is the shape this round exists to refuse")
        return 1
    today = __import__("datetime").date.today().isoformat()
    more = None
    if "--answered-more" in argv:
        more = [x for x in argv[argv.index("--answered-more") + 1].split(",") if x.strip()]
    # --weigh <digest>=held|changed:<sentence>, once per piece of evidence the answer names.
    weigh = {}
    for k, a in enumerate(argv):
        if a == "--weigh" and k + 1 < len(argv):
            sha, _, rest = argv[k + 1].partition("=")
            verdict, _, sentence = rest.partition(":")
            weigh[sha.strip()] = (verdict.strip(), sentence.strip())
    new, bad = settle(rows, prefix, by, why, current_credential(), today, led, sign=sign_row, signer_id=kid,
                      answered_more=more, weigh=weigh or None)
    if bad:
        for b in bad:
            print("  REFUSED " + b)
        print("%d problem(s); nothing written" % len(bad))
        return 1
    if "--append" in argv:
        write(new)
        print("one dispute settled and signed with %s; now run: python release/dispute.py --render" % kid)
    else:
        changed = [r for r in new if r.get("status") == "settled"]
        print(json.dumps(changed[-1], ensure_ascii=False, indent=2, sort_keys=True))
        print("checked, not written; add --append to settle it")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))