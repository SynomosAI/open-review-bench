#!/usr/bin/env python3
"""One reproduced step of the Macaroons construction, so the citation is not just a citation.

`competitors/rows.json` said, until today, that we had never reproduced a single proof step from the
Macaroons paper. This is that step, and it is deliberately the mechanical one:

    root  --HMAC(root_key, "caveat c1")--> m1 --HMAC(m1, "caveat c2")--> m2 ...

A holder may append caveats (attenuate) without the root key; a verifier holding the root key recomputes
the whole chain and reaches the same last value. What this file checks, on every run:

  attenuation works           appending a caveat keeps the chain verifiable by the root holder
  a tampered caveat is caught changing one caveat breaks the recomputation
  a dropped caveat is caught  removing the last caveat breaks the recomputation
  order matters               swapping two caveats breaks it
  a foreign root key fails    the same chain against a different root key does not verify

What it does not do: no formal analysis, no proof of the paper's security claims, no policy language
(Biscuit's Datalog is a different thing), and no interaction with any implementation. It reproduces the
mechanism, not the confidence.

    python interop/macaroon_step.py --selftest
    python interop/macaroon_step.py --check
"""
import hashlib
import hmac
import json
import sys

ROOT_KEY = b"orb-root-key-for-one-mechanical-step"


def mac(key, msg):
    return hmac.new(key, msg, hashlib.sha256).digest()


def chain(root_key, caveats):
    """The last MAC in the chain, plus every intermediate value, as the paper's construction has it."""
    v, values = root_key, [root_key]
    for c in caveats:
        v = mac(v, c.encode("utf-8"))
        values.append(v)
    return values


def verifies(root_key, caveats, last):
    return hmac.compare_digest(chain(root_key, caveats)[-1], last)


def check():
    steps = []
    root = chain(ROOT_KEY, [])[-1]
    two = ["user = alice", "time < 2026-12-31"]
    v = chain(ROOT_KEY, two)[-1]

    steps.append(("attenuation works: two caveats verify against the root key",
                  verifies(ROOT_KEY, two, v)))

    # 篡改 = 保留原 MAC，把 caveat 改成更宽的权限，验证必须失败
    steps.append(("a widened caveat does not verify against the old MAC",
                  not verifies(ROOT_KEY, ["user = alice", "time < 2099-12-31"], v)))
    steps.append(("a dropped caveat is caught", not verifies(ROOT_KEY, ["user = alice"], v)))
    steps.append(("order matters", not verifies(ROOT_KEY, list(reversed(two)), v)))
    steps.append(("a foreign root key fails",
                  not verifies(b"some-other-root", two, v)))
    steps.append(("the empty chain is the root value",
                  chain(ROOT_KEY, [])[-1] == ROOT_KEY == root))
    steps.append(("an appended caveat keeps the earlier prefix",
                  chain(ROOT_KEY, two + ["region = eu"])[:3] == chain(ROOT_KEY, two)))
    ok = all(s for _label, s in steps)
    for label, s in steps:
        print("%s %s" % ("ok  " if s else "FAIL", label))
    print("one mechanical step reproduced: attenuation, tamper, drop, order, foreign key. "
          "No proof step of the paper's analysis, and no interaction with any implementation.")
    return 0 if ok else 2


def selftest():
    c = {}
    c["the_run_passes"] = check() == 0
    c["the_chain_is_reproducible_across_calls"] = (
        chain(ROOT_KEY, ["a"])[-1] == chain(ROOT_KEY, ["a"])[-1])
    c["a_different_caveat_gives_a_different_value"] = (
        chain(ROOT_KEY, ["a"])[-1] != chain(ROOT_KEY, ["b"])[-1])
    c["an_extra_caveat_changes_the_last_value"] = (
        chain(ROOT_KEY, ["a"])[-1] != chain(ROOT_KEY, ["a", "b"])[-1])
    c["verification_is_not_a_prefix_check"] = (
        not verifies(ROOT_KEY, ["a", "b"], chain(ROOT_KEY, ["a"])[-1]))
    c["a_widened_caveat_is_refused"] = (
        not verifies(ROOT_KEY, ["a", "b"], chain(ROOT_KEY, ["a", "c"])[-1]))
    c["hmac_is_the_construction"] = mac(b"k", b"m") == hmac.new(b"k", b"m", hashlib.sha256).digest()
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
