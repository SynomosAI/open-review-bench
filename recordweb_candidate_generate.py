#!/usr/bin/env python3
"""Regenerate recordweb_candidate_vectors.json, byte for byte.

The signing key is a published TEST key: its Ed25519 seed is
SHA-256 of a sentence printed below, so anyone can regenerate the vectors
and anyone can also forge them, which is exactly why the checker treats an
unanchored embedded key as NOT EVALUABLE and a key that is not the pinned
one as REFUSE. Never use this key for anything else. Ed25519 signatures are
deterministic, the timestamps are fixed, so regeneration is byte-identical;
the script prints the SHA-256 of what it wrote so that claim can be checked
rather than believed.

Candidate vectors for the receiver judgements in recordweb/rwp #64 only.
They decide nothing the Call for Consensus has not decided: every open
profile choice is a named parameter in the output, with the candidate value
used here and the alternatives beside it.

Standard library plus the openssl command. No network.
Usage: python3 recordweb_candidate_generate.py [output.json]
"""
import base64
import copy
import hashlib
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from recordweb_candidate_check import CRYPTOSUITE, canonical, hash_data, sha256_hex

TEST_SEED_SENTENCE = ("recordweb candidate issued-copy vectors v0 test key, "
                      "published on purpose, never use for anything real")
ISSUER = "did:rec:example:agent"
VERIFICATION_METHOD = ISSUER + "#key-1"
RECORD_DID = "did:rec:example:record-0001"
CONTENT = "eCH-0059 artefact approval: approved, version 3"
ISSUED_AT = "2026-12-10T12:00:00Z"
VALID_UNTIL = "2027-12-10T12:00:00Z"
EVALUATION_TIME = "2026-12-11T12:00:00Z"
FRESH_CHECK = "2026-12-11T11:00:00Z"     # one hour before evaluation
STALE_CHECK = "2026-11-11T12:00:00Z"     # 720 hours before evaluation


def test_key_der(sentence=TEST_SEED_SENTENCE):
    seed = hashlib.sha256(sentence.encode()).digest()
    return bytes.fromhex("302e020100300506032b657004220420") + seed


def _openssl(args, files):
    with tempfile.TemporaryDirectory() as d:
        for name, data in files.items():
            with open(os.path.join(d, name), "wb") as f:
                f.write(data)
        subprocess.run([a.replace("{d}", d) for a in args],
                       capture_output=True, check=True)
        with open(os.path.join(d, "out"), "rb") as f:
            return f.read()


def public_key_der(private_der=None):
    return _openssl(["openssl", "pkey", "-inform", "DER", "-in", "{d}/k.der",
                     "-pubout", "-outform", "DER", "-out", "{d}/out"],
                    {"k.der": private_der or test_key_der()})


def sign(message, private_der=None):
    return _openssl(["openssl", "pkeyutl", "-sign", "-inkey", "{d}/k.der",
                     "-keyform", "DER", "-rawin", "-in", "{d}/m", "-out", "{d}/out"],
                    {"k.der": private_der or test_key_der(), "m": message})


def make_version(content=CONTENT, valid_until=VALID_UNTIL, issued_at=ISSUED_AT):
    version = {
        "representations": [{"primary": True, "content": content,
                             "contentHash": "sha256:" + sha256_hex(content.encode())}],
        "issuance": {"issuedAt": issued_at,
                     "issuedTo": "did:example:addressee",
                     "validUntil": valid_until},
        "parents": ["sha256:" + sha256_hex(b"candidate parent version, synthetic")],
    }
    version["versionHash"] = "sha256:" + sha256_hex(canonical(version))
    return version


def make_proof(signed_document, private_der=None, created=ISSUED_AT):
    proof = {"type": "DataIntegrityProof", "cryptosuite": CRYPTOSUITE,
             "created": created, "verificationMethod": VERIFICATION_METHOD,
             "proofPurpose": "assertionMethod"}
    proof["proofValue"] = base64.b64encode(
        sign(hash_data(proof, signed_document), private_der)).decode()
    return proof


def key_material(anchored=True, private_der=None, anchor_fingerprint=None):
    der = public_key_der(private_der)
    material = {"verification_method": VERIFICATION_METHOD, "controller": ISSUER,
                "public_key_spki_base64": base64.b64encode(der).decode(),
                "anchor": None}
    if anchored:
        material["anchor"] = {
            "kind": "pinned-fingerprint",
            "fingerprint_sha256": anchor_fingerprint or sha256_hex(der),
            "pinned_at": "2026-12-01T09:00:00Z",
            "note": "pinned by the receiver before the offline moment; a retained "
                    "DID document version or a trust anchor would serve the same role"}
    return material


def status_evidence(version_hash, checked_at=FRESH_CHECK,
                    issuance_status="active", key_status="active"):
    return {"mechanism": "candidate-status-evidence",
            "note": "one field for whichever mechanism the CfC picks "
                    "(Chapter 11 StatusAssertion, a credentialStatus pointer, or both)",
            "subject_version_hash": version_hash, "checked_at": checked_at,
            "issuance_status": issuance_status, "key_status": key_status}


def artifact(version=None, signed_document=None, claim="current-reliance",
             record_did=RECORD_DID, **overrides):
    version = version if version is not None else make_version()
    doc = signed_document if signed_document is not None else {
        "issuer": ISSUER, "issued_version": version}
    art = {"artifact_type": "candidate-issued-copy-v0",
           "unsigned_envelope": {"record_did_finding_aid": record_did},
           "signed_document": doc,
           "proof": make_proof(doc),
           "verification_material": key_material(),
           "status_evidence": status_evidence(version["versionHash"]),
           "receiver_context": {"evaluation_time": EVALUATION_TIME,
                                "claim": claim, "offline": True}}
    art.update(overrides)
    return art


def build_cases():
    cases = []

    def case(cid, title, expected, why, art, question):
        cases.append({"id": cid, "title": title, "issue_64_question": question,
                      "expected": {"verdict": expected, "why": why}, "artifact": art})

    base = artifact()
    vh = base["signed_document"]["issued_version"]["versionHash"]
    case("case-01", "valid offline copy, embedded Version, anchored key, fresh status",
         "ALLOW", "everything a receiver needs is in the copy and recomputes",
         copy.deepcopy(base), "2, 4, 5")

    art = copy.deepcopy(base)
    art["signed_document"]["issued_version"]["representations"][0]["content"] = \
        CONTENT.replace("approved,", "approved with waiver,")
    case("case-02", "content tampered after issuance", "REFUSE",
         "contentHash no longer recomputes, and neither does the signature",
         art, "2")

    art = copy.deepcopy(base)
    v = art["signed_document"]["issued_version"]
    v["issuance"]["validUntil"] = "2030-01-01T00:00:00Z"
    v["versionHash"] = "sha256:" + sha256_hex(
        canonical({k: x for k, x in v.items() if k != "versionHash"}))
    case("case-03", "validUntil extended and versionHash recomputed by the attacker",
         "REFUSE", "internally consistent again; only the signature can refuse it, "
                   "which is why hash steps alone prove consistency, not issuance",
         art, "3")

    art = copy.deepcopy(base); art["verification_material"] = None
    case("case-04", "no offline key material", "NOT EVALUABLE",
         "the note in 17.3 leaves key material to a later step; until it lands, "
         "this copy cannot be judged offline and must not pass softly", art, "5")

    art = copy.deepcopy(base); art["proof"] = None
    case("case-05", "proof stripped", "NOT EVALUABLE",
         "hashes still recompute; nobody is shown to have issued anything", art, "1")

    art = copy.deepcopy(base)
    art["status_evidence"] = status_evidence(vh, checked_at=STALE_CHECK)
    case("case-06", "valid signature, status last checked 720 hours ago", "STALE",
         "the historical claim stands on the signature; current reliance does not",
         art, "4")

    art = copy.deepcopy(base)
    art["status_evidence"] = status_evidence(vh, issuance_status="revoked")
    case("case-07", "issuance revoked, signature still valid", "REFUSE",
         "17.2 makes revocation a separate assertion about a specific issuance; "
         "a verifier that only checks the proof says ALLOW here", art, "4")

    art = copy.deepcopy(base)
    art["status_evidence"] = status_evidence(vh, key_status="revoked")
    case("case-08", "issuer key revoked, signature still valid", "REFUSE",
         "same separation, one level up", art, "4, 5")

    art = copy.deepcopy(base)
    art["signed_document"]["issued_version"]["versionHash"] = "sha256:" + "0" * 64
    case("case-09", "claimed versionHash is not the embedded Version", "REFUSE",
         "the copy diverges from what it claims to be a copy of", art, "2")

    art = copy.deepcopy(base)
    art["unsigned_envelope"]["record_did_finding_aid"] = "did:rec:example:record-9999"
    art["receiver_context"]["claim"] = "origin"
    case("case-10", "unsigned Record DID swapped, origin claimed", "NOT EVALUABLE",
         "the DID is a real field in this artifact and it really was swapped; the "
         "content still verifies and the origin still is not evidenced", art, "6")

    doc = {"issuer": ISSUER, "version_hash_reference": vh}
    art = artifact(signed_document=doc)
    case("case-11", "hash-only subject, correctly signed, receiver offline",
         "NOT EVALUABLE",
         "signed by the issuer's test key over exactly this reference; there is "
         "still nothing for an offline receiver to judge", art, "2")
    return cases


PROFILE_PARAMETERS = {
    "valid_until_boundary": {
        "candidate_value": "exclusive", "alternatives": ["inclusive"],
        "decided_by": "CfC / profile text", "executed_by_checker": True,
        "note": "one word; the red team runs the same signed copy under both "
                "readings and gets STALE and ALLOW"},
    "status_budget_hours": {
        "candidate_value": 24, "alternatives": ["any receiver policy"],
        "decided_by": "the relying party, not the specification",
        "executed_by_checker": True,
        "note": "what the profile can require is that status evidence carries "
                "checked_at, so a budget can be applied at all"},
    "key_anchor_required": {
        "candidate_value": True, "alternatives": [False],
        "decided_by": "CfC / profile text", "executed_by_checker": True,
        "note": "embedded-but-unanchored is NOT EVALUABLE for identity here"},
    "origin_location": {
        "candidate_value": "unsigned-envelope",
        "alternatives": ["signed-wrapper"],
        "decided_by": "CfC; current 17.3 keeps the Record DID outside the signed content",
        "executed_by_checker": True,
        "note": "moving the DID inside a wrapper proof is a normative change, "
                "not a serialisation detail"},
    "subject_embedding_required_offline": {
        "candidate_value": True, "alternatives": [False],
        "decided_by": "CfC question 2", "executed_by_checker": True},
    "duplicated_fields_must_equal_signed": {
        "candidate_value": True, "alternatives": ["a precedence rule"],
        "decided_by": "CfC question 3", "executed_by_checker": True,
        "note": "only bites if the profile duplicates dates into wrapper fields"},
    "serialisation": {
        "candidate": "no wrapper built here at all",
        "alternatives": ["mandatory VC", "optional VC", "additional serialisation",
                         "no VC serialisation"],
        "decided_by": "CfC question 1", "executed_by_checker": False,
        "note": "these artifacts are an envelope around the signed Version, so the "
                "cases survive whichever way question 1 goes; a VC wrapper would "
                "need its own proof over the credential and a verifier checking both"},
    "status_mechanism": {
        "candidate": "one status_evidence field",
        "alternatives": ["Chapter 11 StatusAssertions only",
                         "credentialStatus allowed", "credentialStatus required"],
        "decided_by": "CfC question 4", "executed_by_checker": False},
    "issued_to_mapping": {
        "candidate": "issuedTo stays its own term inside the signed Version",
        "alternatives": ["issuedTo as credentialSubject.id"],
        "decided_by": "CfC question 3", "executed_by_checker": False,
        "note": "the addressee is not the subject of the copy, and 17.4 says "
                "verification establishes nothing about the presenter"},
    "valid_from_meaning": {
        "candidate": "issuedAt kept as issuedAt",
        "alternatives": ["issuedAt mapped to validFrom"],
        "decided_by": "CfC question 3", "executed_by_checker": False,
        "note": "an issuing time and a validity start are not the same idea"},
    "proof_construction": {
        "candidate": CRYPTOSUITE + " (Ed25519 over SHA-256(proof configuration) "
                     "|| SHA-256(signed document), base64 proof value)",
        "alternatives": ["eddsa-jcs-2022 as specified, with its context handling "
                         "and multibase proof value"],
        "decided_by": "CfC / profile text", "executed_by_checker": False,
        "note": "named differently on purpose: this is not eddsa-jcs-2022 and "
                "claims no conformance to it"},
    "verdict_names": {
        "candidate": "ALLOW / REFUSE / NOT EVALUABLE / STALE, this bench's profile",
        "alternatives": ["RWP's own names", "two separate judgements, historical "
                         "and current, with no single verdict"],
        "decided_by": "CfC / profile text", "executed_by_checker": False,
        "note": "the cases are the offer; the names can change"},
}


def build():
    return {
        "name": "candidate Issued Copy receiver vectors for recordweb/rwp #64",
        "status": "CANDIDATE. Not RWP test vectors, not adopted, not a VC "
                  "implementation, not eddsa-jcs-2022 conformance. Offered before "
                  "the Call for Consensus so the open choices can be argued over "
                  "artifacts instead of adjectives; the decisions stay with the "
                  "RWP editors and the CfC.",
        "source_issue": "https://github.com/recordweb/rwp/issues/64",
        "evaluation_time": EVALUATION_TIME,
        "test_key": {"algorithm": "Ed25519",
                     "seed": "SHA-256 of: " + TEST_SEED_SENTENCE,
                     "warning": "published test key; anyone can forge these "
                                "signatures, which the anchor cases rely on"},
        "profile_parameters": PROFILE_PARAMETERS,
        "cases": build_cases(),
    }


def main(argv):
    here = os.path.dirname(os.path.abspath(__file__))
    path = argv[1] if len(argv) > 1 else os.path.join(here, "recordweb_candidate_vectors.json")
    text = json.dumps(build(), indent=2, ensure_ascii=False, sort_keys=False) + "\n"
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    print("wrote %s" % os.path.basename(path))
    print("sha256 %s" % sha256_hex(text.encode()))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
