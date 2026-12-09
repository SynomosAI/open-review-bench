# -*- coding: utf-8 -*-
"""Settle a dispute in a way that says who settled it.

Until this round the ledger had two states and no author for the second one. `settled` could be produced by
editing a line, and nothing downstream could tell that from a dispute that was actually answered. So the
answer gets fields: who answered, on what day, against which reading, and why — plus the digest of the claim
it answered, so that answering cannot quietly rewrite the complaint on the way out.

    python release/dispute-answer.py --list
    python release/dispute-answer.py --credential 278e03b6 --by "Jane Doe" --why "recounted, 2559 is right" --dry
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
sys.path.insert(0, HERE)


def claim_sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def fingerprint(commit, path):
    """The three numbers dispute.py will recompute — asked of git here, never typed by the answerer."""
    import dispute
    return dispute.diff_fingerprint(commit, path)


def load():
    return [json.loads(l) for l in io.open(LEDGER, encoding="utf-8") if l.strip()]


def current_credential():
    rows = [json.loads(l) for l in io.open(CHAIN, encoding="utf-8") if l.strip()]
    return (rows[-1].get("credential") or "").strip()


def is_open(r):
    return str(r.get("status", "")).lower() != "settled"


def settle(rows, prefix, by, why, as_of, today, led_to=None, fp=None):
    """Pure: one open row becomes settled, or nothing is touched and the reason is named."""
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
    r.update({"status": "settled", "answered_by": by.strip(), "answered_on": today,
              "answered_as_of": as_of, "why": why.strip(), "led_to": led,
              "claim_sha256": claim_sha(r["claim"])})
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

    base = {"on": "2026-12-09", "by": "Jane", "credential": "orb-read aaaa1111 ec302a18714c dddd 2553",
            "claim": "recounted 2559", "status": "open"}
    fake = {"added": 12, "removed": 3, "file_sha": "0123456789ab"}
    rows, bad = settle([base], "aaaa1111", "Steven", "recounted and 2553 is right", "orb-read x", "d",
                       {"commit": "abc1234def56", "file": "release/reread.py"}, fake)
    c("an open dispute can be answered", rows is not None and not bad)
    c("the answer carries a name", rows and rows[0]["answered_by"] == "Steven")
    c("the answer carries the reading it is about", rows and rows[0]["answered_as_of"] == "orb-read x")
    c("the answer keeps the complaint's digest", rows and rows[0]["claim_sha256"] == claim_sha(base["claim"]))
    _r, bad2 = settle([base], "bbbb2222", "Steven", "why", "x", "d", {"commit": "abc1234def56", "file": "f"}, {"added": 1, "removed": 1, "file_sha": "aaa"})
    c("an unknown credential is refused", _r is None and bad2)
    _r, bad3 = settle([dict(base, status="settled")], "aaaa1111", "S", "w", "x", "d", {"commit": "abc1234def56", "file": "f"}, {"added": 1, "removed": 1, "file_sha": "aaa"})
    c("a settled dispute cannot be answered twice", _r is None and bad3)
    _r, bad4 = settle([base], "aaaa1111", "  ", "why", "x", "d", {"commit": "abc1234def56", "file": "f"}, {"added": 1, "removed": 1, "file_sha": "aaa"})
    c("an answer with no name is refused", _r is None and bad4)
    _r, bad5 = settle([base], "aaaa1111", "Steven", " ", "x", "d", {"commit": "abc1234def56", "file": "f"}, {"added": 1, "removed": 1, "file_sha": "aaa"})
    c("an answer with no reason is refused", _r is None and bad5)
    rows6, bad6 = settle([base], "aaaa1111", "S", "recounted", "x", "d",
                         {"commit": "abc1234def56", "file": "release/reread.py"}, fake)
    c("a correction is recorded where it happened",
      rows6 and rows6[0]["led_to"]["file"] == "release/reread.py")
    c("the correction carries what changed, not just where",
      rows6 and (rows6[0]["led_to"]["added"], rows6[0]["led_to"]["removed"]) == (12, 3))
    _r, bad10 = settle([base], "aaaa1111", "S", "w", "x", "d", {"commit": "abc1234def56", "file": "f"}, None)
    c("a named change git cannot show is refused", _r is None and bad10)
    rows7, bad7 = settle([base], "aaaa1111", "S", "read it twice, nothing to fix", "x", "d",
                         "none: the reading was right and the credential matches")
    c("an answer with nothing to fix is recorded in words", rows7 is not None and not bad7)
    _r, bad8 = settle([base], "aaaa1111", "S", "why", "x", "d", "none: ")
    c("an empty 'nothing changed' is refused", _r is None and bad8)
    _r, bad9 = settle([base], "aaaa1111", "S", "why", "x", "d")
    c("an answer that says nothing about what changed is refused", _r is None and bad9)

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
    today = __import__("datetime").date.today().isoformat()
    new, bad = settle(rows, prefix, by, why, current_credential(), today, led)
    if bad:
        for b in bad:
            print("  REFUSED " + b)
        print("%d problem(s); nothing written" % len(bad))
        return 1
    if "--append" in argv:
        write(new)
        print("one dispute settled; now run: python release/dispute.py --render")
    else:
        changed = [r for r in new if r.get("status") == "settled"]
        print(json.dumps(changed[-1], ensure_ascii=False, indent=2, sort_keys=True))
        print("checked, not written; add --append to settle it")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))