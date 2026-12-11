#!/usr/bin/env python3
"""Receiver-side checker for CANDIDATE RecordWeb Issued Copy test vectors.

Candidate only. recordweb/rwp issue #64 asks, before a Call for Consensus,
whether the Issued Copy should be a W3C Verifiable Credential or a profile
of one; nothing here decides that, and nothing here is an RWP test vector,
a VC implementation, or eddsa-jcs-2022 conformance. What changed from the
2026-12-11 model (recordweb-issued-copy.py) is the evidence shape: the
eleven cases are no longer booleans handed to a judging function. Each case
in recordweb_candidate_vectors.json is a complete JSON artifact this script
parses -- embedded Version or hash reference, proof or no proof, key
material and its anchor or neither, status evidence with a real checked_at,
an unsigned Record DID finding aid, and the receiver context -- signed where
a signature exists with a real Ed25519 test key through OpenSSL, over real
SHA-256 hashes and fixed timestamps.

Every profile choice the CfC has not made is a named parameter in the vector
file, and the checker reads the parameters it can execute instead of baking
one answer in: valid_until_boundary (exclusive/inclusive),
status_budget_hours (receiver policy), key_anchor_required,
origin_location, subject_embedding_required_offline,
duplicated_fields_must_equal_signed. Choices no receiver check can execute
(mandatory/optional/additional serialisation, StatusAssertions versus a
credentialStatus pointer, whether issuedTo may be credentialSubject.id, the
final proof construction) are recorded in the vector file as undecided, with
the candidate value used here named as a candidate.

Proof construction used here, named so nobody mistakes it for the real
cryptosuite: "candidate-eddsa-jcs-sha256-v0" = Ed25519 over
SHA-256(canonical proof configuration) || SHA-256(canonical signed
document). Canonicalisation covers the subset these vectors use -- strings,
booleans, null, arrays, objects with ASCII keys, sorted keys, compact
separators, UTF-8 -- and refuses numbers rather than guess at RFC 8785
number formatting. It is not a full RFC 8785 implementation and the proof
value is base64, not multibase.

Four values, priority REFUSE > NOT EVALUABLE > STALE > ALLOW. That profile
is this bench's, not RWP's and not the theory text's; the names can change
without changing the cases. Findings are collected, not short-circuited, so
a revoked and stale copy reports both and judges REFUSE.

Standard library plus the openssl command. No network.
Usage: python3 recordweb_candidate_check.py [vectors.json]
"""
import base64
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone

PRIORITY = {"ALLOW": 0, "STALE": 1, "NOT EVALUABLE": 2, "REFUSE": 3}
CRYPTOSUITE = "candidate-eddsa-jcs-sha256-v0"


def canonical(obj):
    """Sorted-key compact JSON for the subset used here; numbers refused."""
    if isinstance(obj, bool) or obj is None or isinstance(obj, str):
        return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode()
    if isinstance(obj, (int, float)):
        raise ValueError("numbers are outside this canonicaliser's subset")
    if isinstance(obj, list):
        return b"[" + b",".join(canonical(x) for x in obj) + b"]"
    if isinstance(obj, dict):
        parts = []
        for k in sorted(obj):
            if not k.isascii():
                raise ValueError("non-ASCII key outside this subset: %r" % k)
            parts.append(canonical(k) + b":" + canonical(obj[k]))
        return b"{" + b",".join(parts) + b"}"
    raise ValueError("unsupported type %r" % type(obj))


def sha256_hex(data):
    return hashlib.sha256(data).hexdigest()


def parse_time(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)


def proof_config(proof):
    return {k: v for k, v in proof.items() if k != "proofValue"}


def hash_data(proof, signed_document):
    return (hashlib.sha256(canonical(proof_config(proof))).digest()
            + hashlib.sha256(canonical(signed_document)).digest())


def openssl_verify(public_key_der, message, signature):
    with tempfile.TemporaryDirectory() as d:
        for name, data in (("p.der", public_key_der), ("m", message), ("s", signature)):
            with open(os.path.join(d, name), "wb") as f:
                f.write(data)
        r = subprocess.run(
            ["openssl", "pkeyutl", "-verify", "-pubin", "-inkey", os.path.join(d, "p.der"),
             "-keyform", "DER", "-rawin", "-in", os.path.join(d, "m"),
             "-sigfile", os.path.join(d, "s")],
            capture_output=True)
        return r.returncode == 0


def judge(artifact, params):
    """Return (verdict, [findings]) for one parsed artifact.

    params is the flat candidate-parameter dict from the vector file (or a
    copy with one parameter flipped, which is how the red team shows what
    an undecided choice costs).
    """
    findings = []

    def add(value, reason):
        findings.append((value, reason))

    ctx = artifact.get("receiver_context") or {}
    now = parse_time(ctx["evaluation_time"])
    claim = ctx.get("claim", "current-reliance")
    doc = artifact.get("signed_document") or {}
    version = doc.get("issued_version")
    proof = artifact.get("proof")
    material = artifact.get("verification_material")
    status = artifact.get("status_evidence")

    # --- what is actually in the copy -------------------------------------
    version_hash = None
    if version is None:
        ref = doc.get("version_hash_reference")
        if params.get("subject_embedding_required_offline", True):
            add("NOT EVALUABLE",
                "hash-only reference %s: an offline receiver has no Version to judge"
                % (ref or "(none)"))
        version_hash = ref
    else:
        version_hash = version.get("versionHash")
        for rep in version.get("representations", []):
            want = "sha256:" + sha256_hex(rep["content"].encode())
            if rep.get("contentHash") != want:
                add("REFUSE", "contentHash does not recompute from the embedded content")
        base = {k: v for k, v in version.items() if k != "versionHash"}
        if version_hash != "sha256:" + sha256_hex(canonical(base)):
            add("REFUSE", "versionHash does not recompute from the embedded Version")
        issuance = version.get("issuance") or {}
        valid_until = issuance.get("validUntil")
        if valid_until:
            end = parse_time(valid_until)
            boundary = params.get("valid_until_boundary", "exclusive")
            passed = now >= end if boundary == "exclusive" else now > end
            if passed:
                add("STALE", "validUntil %s has passed at evaluation time "
                             "(%s boundary); a once-valid issuance is not current reliance"
                    % (valid_until, boundary))
        # a duplicated wrapper date that disagrees with the signed one is a
        # failure, not a precedence puzzle -- if the profile duplicates it
        dup = (artifact.get("unsigned_envelope") or {}).get("duplicated_fields") or {}
        if params.get("duplicated_fields_must_equal_signed", True):
            for field, value in dup.items():
                if issuance.get(field) is not None and value != issuance[field]:
                    add("REFUSE", "duplicated %s %r disagrees with the signed issuance "
                                  "block %r" % (field, value, issuance[field]))

    # --- proof, key, anchor ------------------------------------------------
    signature_valid = None
    if not proof:
        add("NOT EVALUABLE", "no proof in the copy; missing evidence is not a pass")
    elif proof.get("cryptosuite") != CRYPTOSUITE:
        add("NOT EVALUABLE", "cryptosuite %r is not one this checker executes"
            % proof.get("cryptosuite"))
    if not material or not material.get("public_key_spki_base64"):
        add("NOT EVALUABLE", "no offline verification key material in the copy")
    else:
        key_der = base64.b64decode(material["public_key_spki_base64"])
        anchor = material.get("anchor")
        if anchor:
            if anchor.get("fingerprint_sha256") != sha256_hex(key_der):
                add("REFUSE", "embedded key is not the key the receiver pinned "
                              "(anchor fingerprint mismatch)")
        elif params.get("key_anchor_required", True):
            add("NOT EVALUABLE", "key embedded but never anchored: the copy is "
                                 "consistent with this key, which does not show the "
                                 "key belongs to the named issuer")
        if material.get("controller") and doc.get("issuer") \
                and material["controller"] != doc["issuer"]:
            add("REFUSE", "key controller %r is not the signed issuer %r"
                % (material["controller"], doc["issuer"]))
        if proof and proof.get("cryptosuite") == CRYPTOSUITE:
            if proof.get("verificationMethod") != material.get("verification_method"):
                add("REFUSE", "proof verificationMethod does not name the embedded key")
            signature_valid = openssl_verify(
                key_der, hash_data(proof, doc), base64.b64decode(proof["proofValue"]))
            if not signature_valid:
                add("REFUSE", "Ed25519 signature does not verify over "
                              "SHA-256(proof configuration) || SHA-256(signed document)")

    # --- status: a separate judgement from the signature ------------------
    if not status:
        add("NOT EVALUABLE", "no status evidence: whether this issuance still "
                             "stands was not checked, and unchecked is not current")
    else:
        if version_hash and status.get("subject_version_hash") != version_hash:
            add("NOT EVALUABLE", "status evidence is about a different Version "
                                 "(%s), not this copy" % status.get("subject_version_hash"))
        checked = parse_time(status["checked_at"])
        if checked > now:
            add("NOT EVALUABLE", "status checked_at %s is after the evaluation time"
                % status["checked_at"])
        else:
            budget = timedelta(hours=params.get("status_budget_hours", 24))
            if now - checked > budget:
                add("STALE", "status last checked %s, older than the receiver's "
                             "%sh budget" % (status["checked_at"],
                                             params.get("status_budget_hours", 24)))
        if status.get("issuance_status") == "revoked":
            add("REFUSE", "issuance revoked in the status evidence; a valid "
                          "signature does not un-revoke it")
        if status.get("key_status") == "revoked":
            add("REFUSE", "issuer key revoked in the status evidence")

    # --- origin -------------------------------------------------------------
    if claim == "origin":
        did = (artifact.get("unsigned_envelope") or {}).get("record_did_finding_aid")
        if params.get("origin_location", "unsigned-envelope") == "unsigned-envelope":
            add("NOT EVALUABLE", "Record DID %s sits in the unsigned envelope: a "
                                 "finding aid, not evidence of origin; the content "
                                 "judgement above is unaffected" % did)
        elif not doc.get("record_did"):
            add("NOT EVALUABLE", "profile parameter says origin is signed, but the "
                                 "signed document carries no Record DID")

    if not findings:
        return "ALLOW", [("ALLOW", "hashes recompute, signature verifies against "
                                   "the embedded key, status fresh and active")]
    verdict = max((v for v, _ in findings), key=lambda v: PRIORITY[v])
    return verdict, findings


def signature_only(artifact):
    """The baseline a green tick gives you: ALLOW iff the signature verifies."""
    proof, material = artifact.get("proof"), artifact.get("verification_material")
    if not proof or not material or not material.get("public_key_spki_base64"):
        return "NOT EVALUABLE"
    ok = openssl_verify(base64.b64decode(material["public_key_spki_base64"]),
                        hash_data(proof, artifact["signed_document"]),
                        base64.b64decode(proof["proofValue"]))
    return "ALLOW" if ok else "REFUSE"


def flat_params(vector_file):
    return {k: v["candidate_value"] for k, v in vector_file["profile_parameters"].items()
            if "candidate_value" in v}


def main(argv):
    here = os.path.dirname(os.path.abspath(__file__))
    path = argv[1] if len(argv) > 1 else os.path.join(here, "recordweb_candidate_vectors.json")
    with open(path, encoding="utf-8") as f:
        vf = json.load(f)
    params = flat_params(vf)
    print("candidate vectors, not RWP vectors; profile undecided in recordweb/rwp #64")
    print("parameters executed:", json.dumps(params, sort_keys=True))
    matched = 0
    counts = {}
    refuse_cases = []
    sig_only_wrong = []
    for case in vf["cases"]:
        verdict, findings = judge(case["artifact"], params)
        ok = verdict == case["expected"]["verdict"]
        matched += ok
        counts[verdict] = counts.get(verdict, 0) + 1
        if case["expected"]["verdict"] == "REFUSE":
            refuse_cases.append(case["id"])
        base = signature_only(case["artifact"])
        if base != case["expected"]["verdict"]:
            sig_only_wrong.append(case["id"])
        print("%s %s: %s (expected %s)%s" % (case["id"], case["title"], verdict,
                                             case["expected"]["verdict"],
                                             "" if ok else "  <-- MISMATCH"))
        for value, reason in findings:
            print("    %s: %s" % (value, reason))
    n = len(vf["cases"])
    print("verdicts:", {k: counts.get(k, 0) for k in
                        ("ALLOW", "REFUSE", "NOT EVALUABLE", "STALE")})
    print("negative controls: %d REFUSE cases %s, always-ALLOW scores 0/%d on them"
          % (len(refuse_cases), ",".join(refuse_cases), len(refuse_cases)))
    print("signature-only baseline disagrees with the expected verdict on %d/%d cases %s"
          % (len(sig_only_wrong), n, ",".join(sig_only_wrong)))
    print("RESULT candidate vectors %d/%d as expected, always-ALLOW 0/%d on the REFUSE controls"
          % (matched, n, len(refuse_cases)))
    return 0 if matched == n else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
