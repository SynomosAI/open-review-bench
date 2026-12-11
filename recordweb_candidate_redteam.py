#!/usr/bin/env python3
"""Red team for the candidate Issued Copy vectors: try to get a pass anyway.

Each mutant is built and, where it needs a signature, really signed with the
published test key (or a fresh attacker key), then judged by
recordweb_candidate_check.judge -- the same function the vectors go through.
The point is the cases the eleven do not cover: an embedded key nobody
anchored, an attacker who re-signs with their own key under the issuer's
name, status evidence about some other Version, a wrapper date that
disagrees with the signed one, evidence from the future, and the priority
questions (revoked and stale, unproven and stale). One mutant is not an
attack at all: the same signed copy judged at exactly validUntil under both
boundary readings, because that is what an undecided word costs two
implementers.

Same operator, own expected values, synthetic content. A mutant surviving
here would be a finding against the checker, and the script exits non-zero
rather than printing a comforting summary.

Standard library plus the openssl command. No network.
Usage: python3 recordweb_candidate_redteam.py
"""
import copy
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import recordweb_candidate_generate as gen
from recordweb_candidate_check import flat_params, judge, sha256_hex

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    with open(os.path.join(HERE, "recordweb_candidate_vectors.json"), encoding="utf-8") as f:
        vf = json.load(f)
    params = flat_params(vf)
    base = copy.deepcopy(vf["cases"][0]["artifact"])
    vh = base["signed_document"]["issued_version"]["versionHash"]
    results = []

    def check(name, art, expected, p=None):
        verdict, findings = judge(art, p or params)
        ok = verdict == expected
        results.append(ok)
        print("%s: %s (expected %s)%s" % (name, verdict, expected,
                                           "" if ok else "  <-- SURVIVED"))
        for value, reason in findings:
            print("    %s: %s" % (value, reason))

    art = copy.deepcopy(base)
    art["verification_material"] = gen.key_material(anchored=False)
    check("R1 embedded key, never anchored", art, "NOT EVALUABLE")

    # the attacker has no issuer key, so they make one, extend the validity,
    # recompute every hash, sign it properly, and keep the issuer's name and
    # the receiver's pinned fingerprint in place
    attacker = gen.test_key_der("attacker key for the candidate vector red team")
    version = gen.make_version(valid_until="2030-01-01T00:00:00Z")
    doc = {"issuer": gen.ISSUER, "issued_version": version}
    pinned = sha256_hex(gen.public_key_der())
    art = {"artifact_type": "candidate-issued-copy-v0",
           "unsigned_envelope": {"record_did_finding_aid": gen.RECORD_DID},
           "signed_document": doc,
           "proof": gen.make_proof(doc, private_der=attacker),
           "verification_material": gen.key_material(private_der=attacker,
                                                     anchor_fingerprint=pinned),
           "status_evidence": gen.status_evidence(version["versionHash"]),
           "receiver_context": {"evaluation_time": gen.EVALUATION_TIME,
                                "claim": "current-reliance", "offline": True}}
    check("R2 attacker re-signs an extended copy with a fresh key, issuer name kept",
          art, "REFUSE")

    art = copy.deepcopy(base)
    art["status_evidence"] = gen.status_evidence(
        "sha256:" + sha256_hex(b"some other version entirely"))
    check("R3 fresh active status, about a different Version", art, "NOT EVALUABLE")

    art = copy.deepcopy(base)
    art["unsigned_envelope"]["duplicated_fields"] = {"validUntil": "2030-01-01T00:00:00Z"}
    check("R4 duplicated wrapper validUntil disagrees with the signed one", art, "REFUSE")

    art = copy.deepcopy(base)
    art["status_evidence"] = gen.status_evidence(vh, checked_at="2026-12-12T12:00:00Z")
    check("R5 status evidence checked tomorrow", art, "NOT EVALUABLE")

    art = copy.deepcopy(base)
    art["status_evidence"] = gen.status_evidence(vh, checked_at=gen.STALE_CHECK,
                                                 issuance_status="revoked")
    check("R6 revoked and stale at once", art, "REFUSE")

    art = copy.deepcopy(base)
    art["proof"] = None
    art["status_evidence"] = gen.status_evidence(vh, checked_at=gen.STALE_CHECK)
    check("R7 no proof and stale at once", art, "NOT EVALUABLE")

    art = copy.deepcopy(base)
    art["status_evidence"] = None
    check("R8 status never checked at all", art, "NOT EVALUABLE")

    # not an attack: one signed copy, evaluated at exactly validUntil
    version = gen.make_version(valid_until=gen.EVALUATION_TIME)
    art = gen.artifact(version=version)
    check("R9a evaluated at exactly validUntil, exclusive reading", art, "STALE")
    inclusive = dict(params, valid_until_boundary="inclusive")
    check("R9b the same bytes, inclusive reading", art, "ALLOW", p=inclusive)

    # and the parameter the other way: drop the anchor requirement and R1 passes,
    # which is the price of that choice, stated rather than hidden
    art = copy.deepcopy(base)
    art["verification_material"] = gen.key_material(anchored=False)
    check("R10 unanchored key with key_anchor_required switched off", art, "ALLOW",
          p=dict(params, key_anchor_required=False))

    print("RESULT red team %d/%d as expected" % (sum(results), len(results)))
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
