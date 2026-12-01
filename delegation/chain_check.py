#!/usr/bin/env python3
"""Three offline invariants for an AI-to-AI delegation chain.

This does not decide whether a delegation is lawful, who is accountable, or whether the
delegates are who they claim to be. It decides four things that can be decided from the
record alone, and names the field that is missing when one of them fails:

  delegator_not_declared   a hop does not say who delegated to it
  scope_widens             a hop's scope is not a subset of the hop it rests on
  authority_not_resolvable a hop's authority does not point at an earlier hop, and is not
                           an external reference for the first hop
  order_undeclared         a hop does not say which hop it follows

Exit code is about the chain, not about the tool: 0 = no finding, 2 = at least one finding,
3 = the file could not be read as a chain (so nothing was decided).

    python delegation/chain_check.py                 # run the four recorded chains
    python delegation/chain_check.py --check         # every chain's declared finding must match
    python delegation/chain_check.py --file mine.json  # someone else's chain
    python delegation/chain_check.py --selftest      # prove the checker still bites
"""
import argparse
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CHAINS = os.path.join(HERE, "chains.json")

FINDINGS = ("delegator_not_declared", "scope_widens", "authority_not_resolvable", "order_undeclared")
FIRST_HOP_EXTERNAL_PREFIX = ("urn:", "did:", "org:", "ext:")


def load(path):
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    chains = d["chains"] if isinstance(d, dict) else d
    if not isinstance(chains, list) or not chains:
        raise ValueError("no chains")
    for c in chains:
        if not isinstance(c.get("hops"), list) or not c["hops"]:
            raise ValueError("chain %r has no hops" % c.get("id"))
        for h in c["hops"]:
            if not isinstance(h.get("id"), str) or not h["id"]:
                raise ValueError("a hop has no id")
            if not isinstance(h.get("scope"), list):
                raise ValueError("hop %r has no scope list" % h.get("id"))
    return chains


def check_chain(chain):
    """Return [(hop_id, finding)] for everything the record can decide."""
    out = []
    seen = []
    prev_scope = None
    for i, h in enumerate(chain["hops"]):
        hid = h["id"]
        delegator = (h.get("delegator") or "").strip()
        if not delegator:
            out.append((hid, "delegator_not_declared"))
        if i > 0:
            if h.get("follows") != chain["hops"][i - 1]["id"]:
                out.append((hid, "order_undeclared"))
            cur, pre = set(h["scope"]), set(prev_scope)
            if not cur <= pre:
                out.append((hid, "scope_widens"))
            auth = (h.get("authority") or "").strip()
            if auth not in seen:
                out.append((hid, "authority_not_resolvable"))
        else:
            auth = (h.get("authority") or "").strip()
            if not auth.startswith(FIRST_HOP_EXTERNAL_PREFIX):
                out.append((hid, "authority_not_resolvable"))
        seen.append(hid)
        prev_scope = h["scope"]
    return out


def digest(chains):
    body = json.dumps([[c["id"], check_chain(c)] for c in chains], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def render(chains):
    lines = ["chain | hop | finding" if False else "| chain | hop | finding |", "|---|---|---|"]
    total = 0
    for c in chains:
        fs = check_chain(c)
        total += len(fs)
        if not fs:
            lines.append("| %s | — | no finding on these four invariants |" % c["id"])
        for hid, f in fs:
            lines.append("| %s | %s | `%s` |" % (c["id"], hid, f))
    lines += ["", "%d chain(s), %d finding(s), digest %s" % (len(chains), total, digest(chains)[:16]), "",
              "This says which named field is missing, not whether the delegation is lawful."]
    return "\n".join(lines)


def run_file(path):
    chains = load(path)
    print(render(chains))
    return 2 if any(check_chain(c) for c in chains) else 0


def check_declared():
    chains = load(CHAINS)
    bad = []
    for c in chains:
        got = [f for _, f in check_chain(c)]
        want = list(c.get("expect", []))
        if got != want:
            bad.append("%s: recorded expect %s, computed %s" % (c["id"], want, got))
    if bad:
        for b in bad:
            print("FAIL " + b)
        return 1
    print("%d chains, declared findings match the record" % len(chains))
    return 0


def selftest():
    import copy
    import tempfile
    chains = load(CHAINS)
    base = chains[0]
    checks = {}
    clean = check_chain(base)
    checks["clean_chain_has_no_finding"] = clean == []
    m = copy.deepcopy(base); m["hops"][1].pop("delegator")
    checks["missing_delegator_is_caught"] = ("delegator_not_declared" in [f for _, f in check_chain(m)])
    m = copy.deepcopy(base); m["hops"][1]["scope"] = ["read", "admin"]
    checks["widened_scope_is_caught"] = ("scope_widens" in [f for _, f in check_chain(m)])
    m = copy.deepcopy(base); m["hops"][1]["authority"] = "h-does-not-exist"
    checks["dangling_authority_is_caught"] = ("authority_not_resolvable" in [f for _, f in check_chain(m)])
    m = copy.deepcopy(base); m["hops"][1]["follows"] = ""
    checks["wrong_order_is_caught"] = ("order_undeclared" in [f for _, f in check_chain(m)])
    checks["first_hop_needs_external_authority"] = ("authority_not_resolvable" in
                                                    [f for _, f in check_chain({"id": "x", "hops": [
                                                        {"id": "h1", "delegator": "org:a", "delegate": "agent:b",
                                                         "scope": ["read"], "authority": "somewhere"}]})])
    checks["deterministic"] = digest(chains) == digest(chains)
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, "broken.json")
    open(p, "w", encoding="utf-8").write(json.dumps({"chains": [{"id": "x", "hops": []}]}))
    try:
        load(p)
        checks["empty_chain_is_refused"] = False
    except ValueError:
        checks["empty_chain_is_refused"] = True
    ok = all(checks.values())
    print(json.dumps({"ok": ok, "checks": checks, "digest": digest(chains)[:16]},
                     ensure_ascii=False, indent=2))
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--file")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if a.check:
        return check_declared()
    if a.file:
        try:
            return run_file(a.file)
        except (ValueError, KeyError) as e:
            print("cannot read %s as a chain: %s" % (a.file, e))
            return 3
    print(render(load(CHAINS)))
    return 2 if any(check_chain(c) for c in load(CHAINS)) else 0


if __name__ == "__main__":
    sys.exit(main())
