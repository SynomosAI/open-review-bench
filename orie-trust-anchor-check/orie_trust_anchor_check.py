#!/usr/bin/env python3
"""Trust-anchor verdict model for a hash-envelope receipt.

Synthetic, same-operator model. It recomputes a SHA-256 payload hash
over a small ASCII JSON object (sorted keys, compact separators; not a
full JCS implementation) and then asks the question a hash cannot
answer by itself: is the signing key registered, still active, and
backed by trust evidence the receiver can evaluate?

Verdicts: ALLOW / REFUSE / NOT EVALUABLE / STALE, priority
REFUSE > NOT EVALUABLE > STALE > ALLOW. Missing trust evidence is
NOT EVALUABLE, never a pass. No signature is checked here; key status
is modelled as registry data, not cryptography.
"""
import hashlib
import json

MAX_REGISTRY_AGE_DAYS = 30


def payload_hash(payload):
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("ascii")).hexdigest()


def verdict(envelope, registry, registry_age_days):
    """registry: dict kid -> 'active'/'revoked', or None if no trust
    evidence was supplied at all."""
    findings = []
    if envelope["payload_hash"] != payload_hash(envelope["payload"]):
        findings.append(("REFUSE", "envelope_hash_mismatch"))
    if registry is None:
        findings.append(("NOT EVALUABLE", "trust_evidence_missing"))
    elif envelope["kid"] not in registry:
        findings.append(("NOT EVALUABLE", "key_unregistered"))
    elif registry[envelope["kid"]] == "revoked":
        findings.append(("REFUSE", "key_revoked"))
    if registry is not None and registry_age_days > MAX_REGISTRY_AGE_DAYS:
        findings.append(("STALE", "registry_snapshot_stale"))
    if not findings:
        return "ALLOW", "hash_match_key_registered_active"
    for value in ("REFUSE", "NOT EVALUABLE", "STALE"):
        reasons = [r for v, r in findings if v == value]
        if reasons:
            return value, "+".join(reasons)
    raise AssertionError("unreachable")


def main():
    payload = {"receipt": "synthetic-1", "statement": "example"}
    good = {"payload": payload, "payload_hash": payload_hash(payload),
            "kid": "key-1"}
    bad_hash = dict(good, payload_hash="0" * 64)
    active = {"key-1": "active"}
    revoked = {"key-1": "revoked"}
    cases = [
        ("hash_match_registered_active", good, active, 1,
         "ALLOW", "hash_match_key_registered_active"),
        ("hash_mismatch", bad_hash, active, 1,
         "REFUSE", "envelope_hash_mismatch"),
        ("key_unregistered", dict(good, kid="key-unknown"), active, 1,
         "NOT EVALUABLE", "key_unregistered"),
        ("key_revoked", good, revoked, 1,
         "REFUSE", "key_revoked"),
        ("trust_evidence_missing", good, None, 1,
         "NOT EVALUABLE", "trust_evidence_missing"),
        ("registry_snapshot_stale", good, active, 31,
         "STALE", "registry_snapshot_stale"),
    ]
    correct = 0
    always_accept_correct = 0
    for name, envelope, registry, age, want, want_reason in cases:
        got, reason = verdict(envelope, registry, age)
        ok = (got, reason) == (want, want_reason)
        correct += ok
        always_accept_correct += want == "ALLOW"
        print(f"{name}: {got} ({reason}) expected {want} "
              f"{'ok' if ok else 'MISMATCH'}")
    print(f"trust-anchor check: {correct}/{len(cases)}")
    print(f"always-accept control: {always_accept_correct}/{len(cases)}")
    return 0 if correct == len(cases) else 1


if __name__ == "__main__":
    raise SystemExit(main())
