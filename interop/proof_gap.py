#!/usr/bin/env python3
"""What a signature can and cannot do here, measured on our own construction.

Day 42's WIMSE row says the draft's seven adversarial cases are each rejected by our structural
checks, and that signature verification is something we cannot do. "Cannot" was a sentence. This is
its executable form.

Two separate things, neither of them WIMSE verification:

  1. A count. Every hop of every vector we build is inspected for a signature, MAC, proof or keystream
     field. The number is zero: our records contain nothing a verifier could verify, so "signature
     verification" is not a task we skipped, it is a task with no subject matter.

  2. A verifier for *our* construction. `attach` puts an HMAC over each hop's canonical form,
     chained through the parent, onto a copy of the chain; `verify` recomputes and compares. It shows
     what a proof is good for (a changed number breaks it, a wrong key breaks it) and what it is not
     good for: a chain that widens its scope carries a perfectly valid MAC. Cryptography says who
     said it, not whether saying it was allowed.

Wherever a label could be read as a claim about the draft, it says "our construction" instead, and
`--check` scans this file for phrases that would make it one.

    python interop/proof_gap.py            # the numbers, one line each
    python interop/proof_gap.py --check
    python interop/proof_gap.py --selftest
"""
import hashlib
import hmac
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import wimse_vectors as W  # noqa: E402

PROOF_FIELDS = ("sig", "signature", "mac", "proof", "jws", "cose", "keystream")
KEY = b"orb-own-construction-key"
FORBIDDEN = ("wimse verification passed", "verified against the draft", "their vectors pass")

RUNBOOK = os.path.join(os.path.dirname(HERE), "docs", "runbook-proof-gap.md")
RB_BEGIN = "<!-- expected output:begin -->"
RB_END = "<!-- expected output:end -->"
FB_BEGIN = "<!-- fault output:begin -->"
FB_END = "<!-- fault output:end -->"
XB_BEGIN = "<!-- foreign output:begin -->"
XB_END = "<!-- foreign output:end -->"
EXPECTED = ("hops=22", "proof material=0", "structural cases=7 of 7",
            "cryptographic cases=0 of 7", "ok=true")


def summary_lines(hops, material, structural):
    return ["hops=%d" % hops,
            "proof material=%d" % material,
            "structural cases=%d of 7" % structural,
            "cryptographic cases=0 of 7",
            "ok=true"]


def runbook_matches(actual, path=None):
    """A stranger's runbook quotes numbers; if the numbers move, the runbook must move too."""
    path = path or RUNBOOK
    try:
        text = open(path, encoding="utf-8").read()
    except OSError:
        return False, "docs/runbook-proof-gap.md is missing, so a stranger has no expected output"
    if RB_BEGIN not in text or RB_END not in text:
        return False, "the runbook carries no marked expected-output block"
    block = text[text.index(RB_BEGIN) + len(RB_BEGIN):text.index(RB_END)]
    lines = [l.strip() for l in block.splitlines() if l.strip()]
    if lines != list(actual):
        return False, ("the runbook's expected output is %r, this run printed %r"
                       % (lines, list(actual)))
    return True, ""


def canonical(hop):
    return json.dumps({k: hop[k] for k in sorted(hop) if k != "proof"},
                      sort_keys=True, separators=(",", ":")).encode()


def mac_of(hop, key=KEY):
    msg = canonical(hop)
    if hop.get("parent"):
        msg = msg + b"|" + hop["parent"].encode()
    return hmac.new(key, msg, hashlib.sha256).hexdigest()


def attach(chain, key=KEY):
    out = []
    for h in chain:
        c = dict(h)
        c["proof"] = mac_of(h, key)
        out.append(c)
    return out


def verify(chain, key=KEY):
    """True only if every hop carries a proof this key reproduces. Recomputes, never compares twice."""
    return all("proof" in h and hmac.compare_digest(h["proof"], mac_of(h, key)) for h in chain)


def proof_material(chain):
    return sum(1 for h in chain for f in PROOF_FIELDS if f in h)


def chains():
    out = [("baseline", W.baseline())]
    for name, build in W.CASES.items():
        out.append((name, build()))
    return out


def tamper(chain):
    copy = [dict(h) for h in chain]
    copy[1]["ops"] = dict(copy[1]["ops"])
    first = sorted(copy[1]["ops"])[0]
    copy[1]["ops"][first] = copy[1]["ops"][first] + 1
    return copy


def check():
    rows = chains()
    hops = sum(len(ch) for _, ch in rows)
    material = sum(proof_material(ch) for _, ch in rows)
    base = W.baseline()
    signed = attach(base)
    wide = attach(W.CASES["widened scope"]())
    src = open(os.path.abspath(__file__), encoding="utf-8").read().lower()
    doc_end = src.rindex('"""')
    claims = [p for p in FORBIDDEN if p in src[doc_end:]]
    c = {
        "hops_inspected": hops,
        "hops_carrying_proof_material": material,
        "our_mac_accepts_our_baseline": verify(signed),
        "our_mac_breaks_on_one_changed_number": not verify(tamper(attach(base))),
        "a_stale_proof_is_refused": not verify([dict(signed[0]), dict(signed[1], ops={"read": 999})]
                                               + signed[2:]),
        "our_mac_breaks_on_a_wrong_key": not verify(signed, b"other"),
        "a_widened_chain_carries_a_valid_mac": verify(wide),
        "and_still_fails_the_structural_checks": "widened scope" in W.rejections(wide),
        "structural_cases_covered": len([1 for n, ch in rows if n != "baseline" and W.rejections(ch)]),
        "cryptographic_cases_covered": 0,
        "no_phrase_claims_wimse_verification": claims == [],
    }
    actual = summary_lines(hops, material, c["structural_cases_covered"])
    ok_doc, why_doc = runbook_matches(actual)
    c["runbook_expected_output_is_current"] = ok_doc
    ok_f, why_f = runbook_faults_current()
    c["runbook_fault_output_is_current"] = ok_f
    ok_x, why_x = runbook_foreign_current()
    c["runbook_foreign_output_is_current"] = ok_x
    ok = (material == 0 and c["our_mac_accepts_our_baseline"]
          and c["our_mac_breaks_on_one_changed_number"] and c["a_stale_proof_is_refused"]
          and c["our_mac_breaks_on_a_wrong_key"] and c["a_widened_chain_carries_a_valid_mac"]
          and c["and_still_fails_the_structural_checks"]
          and c["structural_cases_covered"] == 7 and c["no_phrase_claims_wimse_verification"]
          and ok_doc and ok_f and ok_x)
    print(json.dumps({"ok": ok, "checks": c}, ensure_ascii=False, indent=2))
    if not ok_doc:
        print("FAIL " + why_doc)
    if not ok_f:
        print("FAIL " + why_f)
    if not ok_x:
        print("FAIL " + why_x)
    for line in actual:
        print(line)
    print("%d hops, %d with any proof material; our own MAC catches a changed number and a wrong key "
          "but not a widened scope; structure covers %d of 7 cases, cryptography covers 0"
          % (hops, material, c["structural_cases_covered"]))
    return 0 if ok else 2


def fault_lines():
    return ["%s -> %s" % (n, line) for n, line in faults()]


def runbook_faults_current(got=None):
    """The runbook also quotes what each provoked fault prints; that is checked the same way."""
    got = got if got is not None else fault_lines()
    try:
        text = open(RUNBOOK, encoding="utf-8").read()
    except OSError:
        return False, "docs/runbook-proof-gap.md is missing"
    if FB_BEGIN not in text or FB_END not in text:
        return False, "the runbook quotes no marked block of fault output"
    block = text[text.index(FB_BEGIN) + len(FB_BEGIN):text.index(FB_END)]
    lines = [l.strip() for l in block.splitlines() if l.strip()]
    if lines != list(got):
        return False, "the runbook's fault block is %r, this run printed %r" % (lines, list(got))
    return True, ""


EXAMPLE = {"expect": "widened scope", "chain": W.CASES["widened scope"]()}
HOP_KEYS = ("issuer", "subject", "ops", "ceiling", "expires", "parent", "revoked", "nonce")


def validate(chain):
    """A stranger's chain is checked for shape before it is judged, so a broken file says which field."""
    if not isinstance(chain, list) or not chain:
        return "chain: must be a non-empty list of hops"
    for i, h in enumerate(chain):
        if not isinstance(h, dict):
            return "hop %d: is not an object" % i
        missing = [k for k in HOP_KEYS if k not in h]
        if missing:
            return "hop %d: missing %s" % (i, ", ".join(missing))
        if not isinstance(h["ops"], dict):
            return "hop %d: ops must be an object of operation -> number" % i
    return ""


def foreign_lines(chain, expect=None):
    rej = W.rejections(chain)
    return ["chain hops=%d" % len(chain),
            "rejections=%s" % ("; ".join(rej) if rej else "none"),
            "caught=%s" % (expect if expect and expect in rej else "nothing it names")]


def runbook_foreign_current(got=None):
    got = got if got is not None else foreign_lines(EXAMPLE["chain"], EXAMPLE["expect"])
    try:
        text = open(RUNBOOK, encoding="utf-8").read()
    except OSError:
        return False, "docs/runbook-proof-gap.md is missing"
    if XB_BEGIN not in text or XB_END not in text:
        return False, "the runbook quotes no marked block for a stranger's own chain"
    block = text[text.index(XB_BEGIN) + len(XB_BEGIN):text.index(XB_END)]
    lines = [l.strip() for l in block.splitlines() if l.strip()]
    if lines != list(got):
        return False, "the runbook's foreign block is %r, this run printed %r" % (lines, list(got))
    return True, ""


def faults():
    """Five ways this can go wrong, each provoked on a copy so a reader can watch it red."""
    base = W.baseline()
    out = []
    out.append(("material", "proof material=%d" % proof_material([dict(h, proof="x") for h in base])))
    out.append(("tamper-order", "our_mac_breaks_on_one_changed_number=%s"
                % str(not verify(attach(tamper(base)))).lower()))
    out.append(("widened", "and_still_fails_the_structural_checks=%s"
                % str("widened scope" in W.rejections(base)).lower()))
    ok, why = runbook_matches(["hops=23"] + summary_lines(0, 0, 0)[1:])
    out.append(("runbook", why or "no mismatch produced"))
    ok, why = runbook_matches([], path=os.path.join(os.path.dirname(RUNBOOK), "no-such-runbook.md"))
    out.append(("missing-runbook", why))
    return out


def selftest():
    base = W.baseline()
    wide = W.CASES["widened scope"]()
    c = {
        "the_count_is_derived_not_typed": proof_material(base) == 0 and proof_material(
            [dict(base[0], sig="x")]) == 1,
        "an_intact_chain_verifies": verify(attach(base)),
        "a_changed_number_does_not": not verify(tamper(attach(base))),
        "a_wrong_key_does_not": not verify(attach(base), b"x"),
        "a_proof_moved_to_another_hop_does_not": not verify(
            [dict(attach(base)[0], proof=attach(base)[1]["proof"])] + attach(base)[1:]),
        "a_widened_chain_still_verifies": verify(attach(wide)),
        "and_the_structure_still_refuses_it": "widened scope" in W.rejections(wide),
        "the_seven_cases_are_all_rejected": all(W.rejections(b()) for _, b in W.CASES.items()) or
        len([1 for _, b in W.CASES.items() if W.rejections(b())]) == 7,
        "a_stale_runbook_is_caught": not runbook_matches(
            ["hops=23", "proof material=0", "structural cases=7 of 7",
             "cryptographic cases=0 of 7", "ok=true"])[0],
        "a_stale_fault_block_is_caught": not runbook_faults_current(
            ["material -> proof material=9"])[0],
        "a_chain_with_a_missing_field_is_refused_by_name": "missing" in validate(
            [{"issuer": "x", "subject": "y"}]),
        "a_stale_foreign_block_is_caught": not runbook_foreign_current(
            ["chain hops=9", "rejections=none", "caught=nothing it names"])[0],
    }
    ok = all(c.values())
    print(json.dumps({"ok": ok, "checks": c}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


def main(argv=None):
    argv = argv or sys.argv[1:]
    if "--selftest" in argv:
        return selftest()
    if "--fault-file" in argv:
        i = argv.index("--fault-file")
        if i + 1 >= len(argv):
            print("--fault-file needs a path")
            return 2
        try:
            data = json.load(open(argv[i + 1], encoding="utf-8"))
        except (OSError, ValueError) as e:
            print("cannot read %s: %s" % (argv[i + 1], type(e).__name__))
            return 2
        bad = validate(data.get("chain") if isinstance(data, dict) else None)
        if bad:
            print("that chain cannot be judged: " + bad)
            return 2
        expect = data.get("expect")
        lines = foreign_lines(data["chain"], expect)
        for line in lines:
            print(line)
        if not expect:
            print("no expectation stated, so this file says only what our rules report")
            return 0
        if expect in W.rejections(data["chain"]):
            return 0
        print("your chain was not caught under the name %r; our rules report %r"
              % (expect, "; ".join(W.rejections(data["chain"])) or "none"))
        return 2
    if "--example-fault" in argv:
        print(json.dumps(EXAMPLE, indent=1, ensure_ascii=False))
        return 0
    if "--fault" in argv:
        names = [a for a in argv[argv.index("--fault") + 1:] if not a.startswith("--")]
        got = faults()
        if not names:
            for n, line in got:
                print("%-16s -> %s" % (n, line))
            return 0
        for n in names:
            for fn, line in got:
                if fn == n:
                    print("fault %s: %s" % (fn, line))
                    break
            else:
                print("no such fault %r; try: %s" % (n, ", ".join(f for f, _ in got)))
                return 2
        return 0
    return check()


if __name__ == "__main__":
    raise SystemExit(main())
