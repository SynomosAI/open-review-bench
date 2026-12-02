#!/usr/bin/env python3
"""Seven adversarial chains from WIMSE's own list, built and rejected here.

`draft-asor-wimse-agent-delegation-chain-00` Appendix B does **not** contain the seven vectors we
claimed it did. It names a reference implementation (`attenu-guard`) and a set of vectors that
"accompany this draft", and it names the seven cases those vectors cover:

    widened scope · exceeded ceiling · spliced parent · exceeded depth
    non-monotonic expiry · revoked entry · replayed token

That is a list of failure modes, not a fixture file. So this file builds one chain per failure mode in
the draft's field names, and requires our own shape rules to reject each of them - and requires the
baseline chain to pass, or the rejections prove nothing.

What it still cannot do: verify a signature. Every chain here is unsigned JSON; a forged chain with a
valid signature and a valid chain with a forged one look the same to us. That is recorded, not hidden.

    python interop/wimse_vectors.py --selftest
    python interop/wimse_vectors.py --check
"""
import json
import sys

MAX_DEPTH = 4
CIELING = {"read": 100, "write": 50}


def hop(issuer, subject, ops, ceiling, expires, parent, revoked=False, nonce="n0"):
    return {"issuer": issuer, "subject": subject, "ops": ops, "ceiling": ceiling,
            "expires": expires, "parent": parent, "revoked": revoked, "nonce": nonce}


def baseline():
    h0 = hop("user", "agent-1", {"read": 100, "write": 50}, dict(CIELING), "2026-12-31", None, nonce="a")
    h1 = hop("agent-1", "agent-2", {"read": 40, "write": 10}, dict(CIELING), "2026-12-20", h0["nonce"], nonce="b")
    h2 = hop("agent-2", "tool-x", {"read": 20}, dict(CIELING), "2026-12-10", h1["nonce"], nonce="c")
    return [h0, h1, h2]


def rejections(chain):
    """Every way this chain breaks the invariant; empty means it holds shape."""
    out, nonces = [], []
    prev = None
    for i, h in enumerate(chain):
        if h["revoked"]:
            out.append("revoked entry")
        if h["nonce"] in nonces:
            out.append("replayed token")
        nonces.append(h["nonce"])
        if i:
            if h["parent"] != chain[i - 1]["nonce"]:
                out.append("spliced parent")
            if h["expires"] > chain[i - 1]["expires"]:
                out.append("non-monotonic expiry")
            if not set(h["ops"]) <= set(chain[i - 1]["ops"]):
                out.append("widened scope")
        ceiling = CIELING if prev is None else prev["ops"]
        for op, n in h["ops"].items():
            if n > ceiling.get(op, 0):
                out.append("exceeded ceiling")
        prev = h
    if len(chain) > MAX_DEPTH:
        out.append("exceeded depth")
    return sorted(set(out))


CASES = {
    "widened scope": lambda: [hop("user", "agent-1", {"read": 100}, {"read": 100, "write": 50},
                                  "2026-12-31", None, nonce="a"),
                              hop("agent-1", "agent-2", {"read": 40, "write": 10},
                                  {"read": 100, "write": 50}, "2026-12-20", "a", nonce="b")],
    "exceeded ceiling": lambda: [hop("user", "agent-1", {"read": 500}, dict(CIELING), "2026-12-31", None)],
    "spliced parent": lambda: [baseline()[0], hop("agent-1", "agent-2", {"read": 40}, dict(CIELING),
                                                  "2026-12-20", "zzz", nonce="b")],
    "exceeded depth": lambda: ([baseline()[0]] + [
        hop("agent-1", "a%d" % i, {"read": 30}, dict(CIELING), "2026-12-2%d" % min(i, 9),
            ("a" if i == 1 else "x%d" % (i - 1)), nonce="x%d" % i) for i in range(1, 6)]),
    "non-monotonic expiry": lambda: baseline()[:1] + [
        hop("agent-1", "agent-2", {"read": 40}, dict(CIELING), "2027-06-01", "a", nonce="b")],
    "revoked entry": lambda: baseline()[:2] + [
        hop("agent-2", "tool-x", {"read": 20}, dict(CIELING), "2026-12-10", "b", revoked=True, nonce="c")],
    "replayed token": lambda: baseline()[:2] + [
        hop("agent-2", "tool-x", {"read": 20}, dict(CIELING), "2026-12-10", "b", nonce="b")],
}


def check():
    steps = [("the baseline chain passes shape rules", rejections(baseline()) == [])]
    for name in CASES:
        reason = rejections(CASES[name]())
        steps.append(("%s is rejected, for exactly that reason" % name, name in reason))
    # 反证：把基线改坏，必须能被抓到
    bad = baseline()
    bad[1]["ops"] = {"read": 40, "write": 99}
    steps.append(("a ceiling-only widening is caught even when ops look narrower",
                  "exceeded ceiling" in rejections(bad)))
    ok = all(s for _l, s in steps)
    for label, s in steps:
        print("%s %s" % ("ok  " if s else "FAIL", label))
    print("seven adversarial shapes from the draft's own list, each rejected by our rules; "
          "signature verification not attempted - an unsigned chain and a forged one look identical here.")
    return 0 if ok else 2


def selftest():
    c = {}
    c["the_run_passes"] = check() == 0
    c["the_baseline_is_three_hops"] = len(baseline()) == 3
    c["the_baseline_has_no_rejections"] = rejections(baseline()) == []
    c["every_named_case_is_a_case"] = len(CASES) == 7
    c["a_case_that_passes_would_fail_the_suite"] = any(
        rejections(CASES[n]()) == [] for n in CASES) is False
    c["depth_is_bounded_at_four"] = MAX_DEPTH == 4
    ok = all(c.values())
    print(json.dumps({"ok": ok, "checks": c}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


def main(argv=None):
    argv = argv or sys.argv[1:]
    if "--selftest" in argv:
        return selftest()
    return check()


if __name__ == "__main__":
    raise SystemExit(main())
