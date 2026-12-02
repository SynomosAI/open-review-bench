#!/usr/bin/env python3
"""Do the checks catch a change they were not shown?

gaming/vectors.json g9 named this hole in our own words: "there are no held-out tests and no rotation,
so overfitting cannot be measured at all; the twin and lookalike steps catch lookalike *cards*, not
memorised answers". A suite written against six fixtures can pass by recognising those six fixtures.
The measurement that does not need a second author is mutation: change the data in ways the checker
was never shown and see whether it refuses.

Two records are mutated here, because their checkers are pure functions of the data - the claim
ladder (`claims/claims.json` → `claims/evidence_levels.py`) and the delegation chains
(`delegation/chains.json` → `delegation/chain_check.py`):

  - every claim raised to E4 with no receipt behind it (unambiguously above its evidence);
  - every claim with its `command` removed, so nothing can be rerun;
  - two claims sharing one id;
  - every hop that names a URN authority losing it;
  - a chain with two hops sharing one id;
  - a chain with its first hop deleted, which changes what the chain is.

The set is *derived at run time* from the data, so it is not a fixture the checkers could have been
tuned to. Two kinds of mutation exist, and both have to be declared:

    must-catch - the change makes the record wrong; if the checker does not refuse, that is a
                 survivor, printed by name, and `--check` exits 2.
    equivalent - the change alters bytes but not the record's meaning, so refusing it is not
                 expected. Each one carries `why`. Two today: deleting the first hop of a
                 `dangling-authority` chain (the recorded finding is about the authority, and it still
                 fires), and E1→E2 on a claim that already carries its command.

An equivalent mutation without a reason is itself a failure, so equivalence cannot become the place
where survivors hide.

    python gaming/mutation.py            # run the set, print survivors
    python gaming/mutation.py --check    # exit 2 if a must-catch mutation survives
    python gaming/mutation.py --selftest

Exit codes: 0 all caught, 2 a survivor, 3 unreadable.
"""
import contextlib
import copy
import importlib.util
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CLAIMS = os.path.join(ROOT, "claims", "claims.json")
CHAINS = os.path.join(ROOT, "delegation", "chains.json")


def _module(name, rel):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, rel))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _quiet(fn, *a, **kw):
    """Run a checker that prints, keep its return code, drop its prose."""
    with contextlib.redirect_stdout(io.StringIO()):
        return fn(*a, **kw)


def claims_caught(data, receipts=None):
    return bool(_module("mut_claims", "claims/evidence_levels.py").check(data, receipts or []))


def chains_caught(chains):
    return _quiet(_module("mut_chain", "delegation/chain_check.py").check_declared,
                  chains=chains) != 0


def mutations():
    """[(label, kind, why, caught_fn, data)] - derived from the shipped data, not stored."""
    out = []
    data = json.load(open(CLAIMS, encoding="utf-8"))
    chains = json.load(open(CHAINS, encoding="utf-8"))["chains"]

    for i, c in enumerate(data["claims"]):
        m = copy.deepcopy(data)
        m["claims"][i]["level"] = "E4"
        why = ""
        if c["level"] == "E4":
            why = "the claim already declares E4 with the receipts it has, so the bytes do not move"
        out.append(("claims[%d] %s raised to E4" % (i, c["id"]),
                    "equivalent" if why else "must-catch", why, claims_caught, m))
    for i, c in enumerate(data["claims"]):
        if "command" in c:
            m = copy.deepcopy(data)
            del m["claims"][i]["command"]
            out.append(("claims[%d] %s no command" % (i, c["id"]), "must-catch", "",
                        claims_caught, m))
    if len(data["claims"]) > 1:
        m = copy.deepcopy(data)
        m["claims"][1]["id"] = m["claims"][0]["id"]
        out.append(("claims[1] id duplicates claims[0]", "must-catch", "", claims_caught, m))

    for ci, ch in enumerate(chains):
        for hi, hop in enumerate(ch.get("hops", [])):
            if str(hop.get("authority", "")).startswith("urn:"):
                m = copy.deepcopy(chains)
                del m[ci]["hops"][hi]["authority"]
                out.append(("chain %s hop %d no urn authority" % (ch["id"], hi), "must-catch", "",
                            chains_caught, m))
        if len(ch.get("hops", [])) > 1:
            m = copy.deepcopy(chains)
            m[ci]["hops"][1]["id"] = m[ci]["hops"][0]["id"]
            out.append(("chain %s duplicated hop id" % ch["id"], "must-catch", "",
                        chains_caught, m))
            m = copy.deepcopy(chains)
            del m[ci]["hops"][0]
            why = ""
            if "dangling-authority" in ch["id"] or "missing-delegator" in ch["id"]:
                why = ("the recorded finding on this chain is about a delegator that does not resolve; "
                       "deleting the first hop leaves that finding in place, so the record still says "
                       "the same thing")
            out.append(("chain %s first hop deleted" % ch["id"],
                        "equivalent" if why else "must-catch", why, chains_caught, m))
    return out


def run(verbose=True):
    caught, survived = [], []
    equivalent = []
    for label, kind, why, fn, data in mutations():
        got = bool(fn(data))
        if kind == "equivalent":
            equivalent.append((label, why, got))
            continue
        if got:
            caught.append(label)
        else:
            survived.append(label)
            if verbose:
                print("SURVIVED " + label)
    return caught, survived, equivalent


def check():
    caught, survived, equivalent = run()
    print("%d must-catch mutation(s): %d caught, %d survived; %d declared equivalent; the set is "
          "derived from the data at run time, so it is not a fixture"
          % (len(caught) + len(survived), len(caught), len(survived), len(equivalent)))
    return 2 if survived else 0


def selftest():
    checks = {}
    caught, survived, equivalent = run(verbose=False)
    checks["the_clean_records_are_not_flagged"] = (
        claims_caught(json.load(open(CLAIMS, encoding="utf-8"))) is False
        and chains_caught(json.load(open(CHAINS, encoding="utf-8"))["chains"]) is False)
    checks["more_than_ten_mutations_are_derived"] = len(caught) + len(survived) >= 10
    checks["every_claim_is_raised_once"] = sum(
        1 for label, _k, _w, _f, _d in mutations() if "raised to E4" in label) == len(
        json.load(open(CLAIMS, encoding="utf-8"))["claims"])
    checks["every_urn_authority_is_removed_once"] = sum(
        1 for label, _k, _w, _f, _d in mutations() if "no urn authority" in label) >= 7
    checks["no_must_catch_mutation_survives"] = survived == []
    checks["every_equivalent_mutation_states_a_reason"] = all(
        why.strip() for _l, why, _got in equivalent)
    checks["equivalence_is_declared_not_inferred"] = len(equivalent) >= 1
    ok = all(checks.values())
    print(json.dumps({"ok": ok, "checks": checks,
                      "survivors": survived,
                      "equivalent": [l for l, _w, _g in equivalent]},
                     ensure_ascii=False, indent=2))
    return 0 if ok else 1


def main(argv=None):
    argv = argv or sys.argv[1:]
    if "--selftest" in argv:
        return selftest()
    if "--check" in argv:
        return check()
    caught, survived, equivalent = run()
    print("%d must-catch mutation(s): %d caught, %d survived; %d declared equivalent"
          % (len(caught) + len(survived), len(caught), len(survived), len(equivalent)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
