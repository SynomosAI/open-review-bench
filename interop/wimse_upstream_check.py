#!/usr/bin/env python3
"""Replay the WIMSE draft -02 upstream vectors (attenu-guard) and cross-check the
cryptographic layers with an independent stdlib-only HS256 verification.

Why this file exists: ORB's `interop/wimse_vectors.py` builds seven UNSIGNED chains
of our own (proof_gap counts 0 proof material over 22 hops). Meanwhile the draft's
Appendix B publishes a reference implementation and offline-verification vectors
(attenu-guard, Apache-2.0). This is a separate family: the upstream vectors are
JWS-signed with a public HS256 test key.

    python3 interop/wimse_upstream_check.py --write   # write the result JSON
    python3 interop/wimse_upstream_check.py --check   # recompute and compare
    python3 interop/wimse_upstream_check.py --selftest

Boundary: this does NOT promote ORB's seven own cases. `interop/proof_coverage.json`
still records them ABSENT / cryptographic_cases_verified 0 / claim_gate REFUSE. The
reference verifier is attenu-guard's own implementation of its draft (a self-score
of their vectors, not an outside conformance result). The independent checks here
cover HS256 signature math, par_hash, del_depth, exp monotonicity, the now window
and audience only; they do not reimplement scope/constraint subsumption, so the
not_narrower and malformed vectors are only recorded as the reference sees them.
Steps 6 (holder binding) and 7 (status list) are not scored by these vectors.
"""
import argparse
import base64
import collections
import hashlib
import hmac
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "wimse_upstream_result.json")
UPSTREAM = {
    "repo": "https://github.com/attenu-io/attenu-guard",
    "commit": "61fa604a8c58106ec8b0ce45ac4f98a39d3efa30",
    "version": "0.23.0",
    "license": "Apache-2.0",
    "vectors": "tests/vectors-02 (installed as attenu_guard.vectors draft02)",
}


def b64d(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def b64e(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def parse_token(tok):
    h, p, s = tok.split(".")
    return json.loads(b64d(h)), json.loads(b64d(p)), s, h + "." + p


def independent_checks(data):
    """Booleans our own stdlib code can decide: HS256 signature, par_hash,
    del_depth position, exp monotonicity, now window, audience."""
    tokens = data["tokens"]
    secret = bytes.fromhex(data["signer"]["secret_hex"])
    accepted = list((data.get("verifier") or {}).get("accepted_algs") or [])
    now = data.get("now", 0)
    parsed = [parse_token(t) for t in tokens]
    sig_ok = []
    alg_ok = []
    for (h, p, s, signing_input) in parsed:
        calc = b64e(hmac.new(secret, signing_input.encode(), hashlib.sha256).digest())
        sig_ok.append(hmac.compare_digest(calc, s))
        alg_ok.append((h.get("alg") in accepted) if accepted else True)
    par_ok = []
    for i in range(1, len(parsed)):
        prev_signing = parsed[i - 1][3]
        calc = b64e(hashlib.sha256(prev_signing.encode()).digest())
        par_ok.append(parsed[i][1].get("par_hash") == calc)
    depth_ok = [p.get("del_depth") == i for i, (h, p, s, si) in enumerate(parsed)]
    exps = [p.get("exp") for (h, p, s, si) in parsed]
    exp_mono = all(isinstance(exps[i], (int, float)) and isinstance(exps[i + 1], (int, float))
                   and exps[i + 1] <= exps[i] for i in range(len(exps) - 1))
    time_ok = all(now >= p.get("nbf", now) and now < p.get("exp", float("inf"))
                  for h, p, s, si in parsed)
    aud = (data.get("verifier") or {}).get("audience")
    leaf_aud = parsed[-1][1].get("aud") if parsed else None
    if isinstance(leaf_aud, list):
        audience_ok = aud in leaf_aud
    else:
        audience_ok = leaf_aud == aud
    return {
        "signatures_ok": all(sig_ok),
        "alg_in_accepted": all(alg_ok),
        "par_hash_ok": all(par_ok) if par_ok else None,
        "del_depth_equals_position": all(depth_ok),
        "exp_monotonic": exp_mono,
        "within_now_window": time_ok,
        "audience_matches": audience_ok,
    }


def build():
    from attenu_guard import vectors, wire
    vs = vectors.load_vectors_02()
    rows = []
    ref_outcomes = collections.Counter()
    bad_ref = []
    for name, data in vs.items():
        signer = wire.HS256TestSigner(bytes.fromhex(data["signer"]["secret_hex"]),
                                      kid=data["signer"]["kid"])
        try:
            wire.load(data["tokens"], signer, now=data["now"], draft="02",
                      accepted_algs=data["verifier"]["accepted_algs"],
                      audience=data["verifier"]["audience"])
            outcome = "accept"
        except wire.WireError as e:
            outcome = e.reason
        want = data.get("expect") or data.get("expect_reject_reason")
        ref_outcomes[outcome] += 1
        if outcome != want:
            bad_ref.append({"name": name, "got": outcome, "want": want})
        rows.append({"name": name, "expect": want, "reference_outcome": outcome,
                     "reference_agrees": outcome == want,
                     "our_crypto_checks": independent_checks(data)})
    return {
        "schema": "orb.wimse-upstream-check/1",
        "checked_on": "2026-12-21",
        "upstream": dict(UPSTREAM),
        "vectors": {"set": "tests/vectors-02", "draft": "02",
                    "count": len(rows), "reference_agrees": len(rows) - len(bad_ref),
                    "reference_disagrees": bad_ref,
                    "outcome_counts": dict(ref_outcomes)},
        "summary": {
            "accept_vectors": sum(1 for r in rows if r["expect"] == "accept"),
            "all_accept_have_valid_signatures_and_par_hash": all(
                r["our_crypto_checks"]["signatures_ok"]
                and r["our_crypto_checks"]["par_hash_ok"] is not False
                for r in rows if r["expect"] == "accept"),
            "par_hash_mismatch_vectors": [r["name"] for r in rows
                                           if r["expect"] == "par_hash_mismatch"],
            "par_hash_vectors_detected_independently": all(
                r["our_crypto_checks"]["par_hash_ok"] is False for r in rows
                if r["expect"] == "par_hash_mismatch"),
            "expired_vectors": [r["name"] for r in rows if r["expect"] == "expired"],
            "signature_invalid_vectors": [r["name"] for r in rows if r["expect"] == "signature_invalid"],
            "signature_invalid_is_alg_not_accepted": [
                r["name"] for r in rows if r["expect"] == "signature_invalid"
                and not r["our_crypto_checks"]["alg_in_accepted"]],
        },
        "limits": [
            "the reference verifier is attenu-guard's own implementation of its draft; this is a "
            "self-consistency score of their vectors, not an independent conformance result",
            "the independent stdlib checks cover HS256 signature math, par_hash, del_depth, exp "
            "monotonicity, the now window and audience; they do NOT reimplement scope subsumption "
            "or constraint semantics, so they cannot decide the not_narrower or malformed vectors",
            "the HS256 test keys are public vector fixtures, not production keys",
            "steps 6 (holder binding) and 7 (status list) are not scored by these vectors",
            "these are upstream vectors, not ORB's seven own wimse_vectors cases (still ABSENT)",
        ],
        "rows": rows,
    }


def _summary(d):
    return {"count": d["vectors"]["count"], "reference_agrees": d["vectors"]["reference_agrees"],
            "outcome_counts": d["vectors"]["outcome_counts"], "summary": d["summary"]}


def check():
    actual = build()
    try:
        stored = json.load(open(OUT, encoding="utf-8"))
    except (OSError, ValueError) as e:
        print("FAIL cannot read interop/wimse_upstream_result.json: %s" % e)
        return 2
    if stored != actual:
        print("FAIL interop/wimse_upstream_result.json differs from a fresh build; run --write")
        return 2
    v = actual["vectors"]
    s = actual["summary"]
    try:
        from importlib.metadata import version
        installed = version("attenu-guard")
    except Exception:  # noqa: BLE001
        installed = None
    pinned_ok = installed in (None, UPSTREAM["version"])
    ok = (v["count"] == 39 and v["reference_agrees"] == 39 and not v["reference_disagrees"]
          and s["accept_vectors"] == 6
          and s["all_accept_have_valid_signatures_and_par_hash"]
          and s["par_hash_vectors_detected_independently"]
          and bool(s["signature_invalid_is_alg_not_accepted"]) and pinned_ok)
    if not pinned_ok:
        print("FAIL installed attenu-guard %s is not the pinned %s" % (installed, UPSTREAM["version"]))
    print("upstream vectors=%d reference_agrees=%d accept=%d"
          % (v["count"], v["reference_agrees"], s["accept_vectors"]))
    print("outcomes=%s" % json.dumps(v["outcome_counts"], sort_keys=True))
    print("independent HS256/par_hash checks: accept=%s par_hash=%s signature_invalid=%s"
          % (s["all_accept_have_valid_signatures_and_par_hash"],
             s["par_hash_vectors_detected_independently"],
             bool(s["signature_invalid_is_alg_not_accepted"])))
    print("ok=%s" % str(ok).lower())
    return 0 if ok else 2


def selftest():
    d = build()
    v = d["vectors"]
    s = d["summary"]
    c = {}
    c["39_upstream_vectors_are_present"] = v["count"] == 39
    c["the_reference_verifier_agrees_with_all_39_expectations"] = (
        v["reference_agrees"] == 39 and not v["reference_disagrees"])
    c["six_accept_vectors_carry_valid_signatures_and_par_hash"] = (
        s["accept_vectors"] == 6 and s["all_accept_have_valid_signatures_and_par_hash"])
    c["two_par_hash_mismatch_vectors_are_detected_independently"] = (
        len(s["par_hash_mismatch_vectors"]) == 2 and s["par_hash_vectors_detected_independently"])
    c["the_signature_invalid_vector_is_an_alg_not_accepted"] = bool(
        s["signature_invalid_is_alg_not_accepted"])
    c["the_expired_and_audience_vectors_are_present"] = (
        len(s["expired_vectors"]) == 3
        and any(x["expect"] == "audience_mismatch" for x in d["rows"]))
    # Negative control: flip one character of a valid token's signature; our own
    # HS256 check must say the signatures are no longer ok, and the reference
    # verifier must reject that vector.
    from attenu_guard import vectors, wire
    name = "valid_chain.json"
    mutated = json.loads(json.dumps(vectors.load_vectors_02()[name]))
    tok = mutated["tokens"][0]
    h, p, s = tok.split(".")
    mutated["tokens"][0] = h + "." + p + "." + ("A" if s[0] != "A" else "B") + s[1:]
    c["a_changed_signature_fails_our_own_check"] = not independent_checks(mutated)["signatures_ok"]
    signer = wire.HS256TestSigner(bytes.fromhex(mutated["signer"]["secret_hex"]),
                                  kid=mutated["signer"]["kid"])
    try:
        wire.load(mutated["tokens"], signer, now=mutated["now"], draft="02",
                  accepted_algs=mutated["verifier"]["accepted_algs"],
                  audience=mutated["verifier"]["audience"])
        ref_rejected = False
    except wire.WireError:
        ref_rejected = True
    c["a_changed_signature_is_rejected_by_the_reference_verifier"] = ref_rejected
    ok = all(c.values())
    print(json.dumps({"ok": ok, "checks": c}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


def main(argv=None):
    argv = argv or sys.argv[1:]
    try:
        if "--write" in argv:
            payload = build()
            with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
                json.dump(payload, fh, ensure_ascii=False, indent=1)
                fh.write("\n")
            print("wrote interop/wimse_upstream_result.json: %s" % json.dumps(_summary(payload))[:400])
            return 0
        if "--selftest" in argv:
            return selftest()
        return check()
    except ImportError as e:
        print("REFUSED: attenu-guard is not installed (%s); pip install -r requirements.txt" % e)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
