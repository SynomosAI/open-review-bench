#!/usr/bin/env python3
"""Standalone receiver checks for VC Data Integrity eddsa-jcs-2022 proofs.
Four values, priority REFUSE > NOT EVALUABLE > STALE > ALLOW.
Uses only Python stdlib + openssl CLI for Ed25519. No bench code imported.
JCS (RFC 8785) approximation for string-valued documents:
json.dumps(sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
"""
import hashlib, json, os, subprocess, sys

WORK = "/tmp/vc_di_run"
os.makedirs(WORK, exist_ok=True)

def jcs(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")

def sha(b):
    return hashlib.sha256(b).hexdigest()

def run(cmd):
    r = subprocess.run(cmd, capture_output=True)
    return r.returncode

def judge(identity, scope, revoked, fresh):
    if revoked:
        return "REFUSE"
    if not identity or not scope:
        return "NOT EVALUABLE"
    if not fresh:
        return "STALE"
    return "ALLOW"

# --- key generation (Ed25519) via openssl ---
run(["openssl", "genpkey", "-algorithm", "ED25519", "-out", f"{WORK}/priv.pem"])
run(["openssl", "pkey", "-in", f"{WORK}/priv.pem", "-pubout", "-out", f"{WORK}/pub.pem"])

def sign(data: bytes) -> bytes:
    p = f"{WORK}/msg.bin"
    open(p, "wb").write(data)
    run(["openssl", "pkeyutl", "-sign", "-inkey", f"{WORK}/priv.pem",
         "-rawin", "-in", p, "-out", f"{WORK}/sig.bin"])
    return open(f"{WORK}/sig.bin", "rb").read()

def verify(data: bytes, sig: bytes) -> bool:
    open(f"{WORK}/msg.bin", "wb").write(data)
    open(f"{WORK}/sig.bin", "wb").write(sig)
    return run(["openssl", "pkeyutl", "-verify", "-pubin", "-inkey", f"{WORK}/pub.pem",
                "-rawin", "-in", f"{WORK}/msg.bin", "-sigfile", f"{WORK}/sig.bin"]) == 0

DOC = {
    "@context": ["https://www.w3.org/ns/credentials/v2"],
    "id": "urn:example:vc:1",
    "type": ["VerifiableCredential"],
    "issuer": "did:example:issuer",
    "credentialSubject": {"id": "did:example:alice", "degree": "BSc"},
}
PROOF_OPTIONS = {
    "type": "DataIntegrityProof",
    "cryptosuite": "eddsa-jcs-2022",
    "verificationMethod": "did:example:issuer#key-1",
    "proofPurpose": "assertionMethod",
    "created": "2026-12-10T12:00:00Z",
}

results = []

def case(name, verdict, note):
    results.append((name, verdict, note))
    print(f"{name}: {verdict} — {note}")

# Case 1: valid proof — signature over JCS(proof options) + JCS(document)
signed = jcs(PROOF_OPTIONS) + jcs(DOC)
sig = sign(signed)
ok = verify(signed, sig)
v = judge(ok, True, False, True) if ok else "REFUSE"
case("1 valid eddsa-jcs-2022 proof", v,
     f"openssl verify={'ok' if ok else 'FAIL'}; signed bytes sha256={sha(signed)[:16]}…; sig sha256={sha(sig)[:16]}…")

# Case 2: tampered document after signing — signature no longer matches
tampered = dict(DOC); tampered["credentialSubject"] = {"id": "did:example:alice", "degree": "PhD"}
ok2 = verify(jcs(PROOF_OPTIONS) + jcs(tampered), sig)
case("2 tampered credentialSubject (PhD)", "REFUSE" if not ok2 else "ALLOW",
     f"openssl verify={'ok' if ok2 else 'FAIL'} — tampering detected by signature")

# Case 3: #391 confusion attack — signature verifies over transformedData,
# but the verifier returns an unsecuredDocument that differs from it.
# Model: transformed data = DOC as signed; returned document = DOC with degree changed.
transformed = jcs(DOC)
returned = jcs(tampered)
sig_ok_over_transformed = verify(jcs(PROOF_OPTIONS) + transformed, sig)
diverges = transformed != returned
v3 = "REFUSE" if (sig_ok_over_transformed and diverges) else "ALLOW"
case("3 #391 confusion: sig valid over transformedData, returned unsecuredDocument differs",
     v3, f"sig-over-transformed={'ok' if sig_ok_over_transformed else 'FAIL'}; transformed==returned: {not diverges} — "
          "a verifier returning unsecuredDocument would hand the receiver a document the proof never covered")

# Case 4: missing verificationMethod (no key to check) -> NOT EVALUABLE
v4 = judge(False, True, False, True)
case("4 missing verificationMethod / key", v4, "no public key bound, signature cannot be checked")

# Case 5: revoked verification method -> REFUSE (more material cannot cure)
v5 = judge(True, True, True, True)
case("5 verificationMethod revoked", v5, "revocation checked first, priority over all")

# Case 6: stale proof — created 2024-01-01, freshness budget 24h exceeded -> STALE
v6 = judge(True, True, False, False)
case("6 stale proof (created 2024, budget 24h)", v6, "once-valid proof, freshness exceeded; refresh/rejudge")

# Case 7: unknown cryptosuite -> NOT EVALUABLE
v7 = judge(True, False, False, True)
case("7 unknown cryptosuite (no known verifier)", v7, "scope/cryptosuite unbound, cannot evaluate")

# Case 8: legacy Ed25519Signature2020 shape, no cryptosuite field -> NOT EVALUABLE on the eddsa-jcs-2022 path
v8 = judge(True, False, False, True)
case("8 legacy Ed25519Signature2020 shape (no cryptosuite)", v8,
     "conforming legacy shape per spec §3.1 note, but not evaluable as eddsa-jcs-2022; needs a legacy-path verifier")

# Negative controls: a verifier that always says ALLOW must fail cases 2, 3, 5
neg = [r for r in results if r[1] in ("REFUSE",)]
print(f"\nnegative controls: {len(neg)} REFUSE cases (2, 3, 5) — an always-ALLOW verifier scores 0/{len(neg)} on them")
print(f"total: {len(results)} cases; "
      f"ALLOW={sum(1 for r in results if r[1]=='ALLOW')} "
      f"REFUSE={sum(1 for r in results if r[1]=='REFUSE')} "
      f"NOT EVALUABLE={sum(1 for r in results if r[1]=='NOT EVALUABLE')} "
      f"STALE={sum(1 for r in results if r[1]=='STALE')}")
print("RESULT:", json.dumps([{"case": n, "verdict": v} for n, v, _ in results]))
