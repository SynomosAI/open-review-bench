"""What a core asset's identity is, in one place.

`ip/ip.py` freezes the assets that may not move, and `publish_parity.py` independently asks whether
those assets still are what the record says. Round 33 gave one asset a different identity -- the
requirements register is hashed over what it claims, not over its signature -- and the two checkers
disagreed for exactly one commit: parity recomputed over bytes. A definition written twice is a
definition that will disagree; this module is the single copy both import.

Everything not named in `PROJECTIONS` is still hashed over its bytes, because for a licence or a
check the bytes are the thing.
"""

import hashlib
import json


def requirements_claims(doc):
    """The register's claims, not its signatures.

    A re-sign rewrites `sha256`, `dates` and `history`; those are a second act on the same promises,
    and freezing them made every re-sign move a core asset, stale the IP matrix, and cost a render.
    """
    claims = []
    for r in doc.get("requirements", []):
        claims.append({k: r.get(k) for k in ("id", "outcome", "task", "requirement", "deliverable",
                                             "command", "review_scope", "verdict", "status")})
    claims.sort(key=lambda c: c["id"] or "")
    return json.dumps(claims, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":")).encode("utf-8")


PROJECTIONS = {
    "requirements/requirements.json": requirements_claims,
}


def how(rel):
    """'claims' or 'bytes', for a page that has to say which rule it applied."""
    return "claims" if rel in PROJECTIONS else "bytes"


def digest(rel, blob):
    """sha256 of what the asset means, given its bytes."""
    proj = PROJECTIONS.get(rel)
    if proj is None:
        return hashlib.sha256(blob.replace(b"\r\n", b"\n")).hexdigest()
    try:
        doc = json.loads(blob.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return hashlib.sha256(blob.replace(b"\r\n", b"\n")).hexdigest()
    return hashlib.sha256(proj(doc)).hexdigest()


def selftest():
    checks = []

    def c(name, ok):
        checks.append((name, bool(ok)))

    reg = {"requirements": [
        {"id": "R1", "outcome": "O4", "task": "t", "requirement": "r", "deliverable": "a.py",
         "command": "python a.py", "review_scope": "s", "verdict": "UNVERIFIED", "status": "OPEN",
         "sha256": "0" * 64, "reviewed_on": "2026-01-01", "history": []},
        {"id": "R2", "outcome": "O4", "task": "u", "requirement": "q", "deliverable": "b.py",
         "command": "python b.py", "review_scope": "s", "verdict": "UNVERIFIED", "status": "OPEN",
         "sha256": "1" * 64, "reviewed_on": "2026-01-02", "history": []},
    ]}
    base = requirements_claims(reg)
    resigned = json.loads(json.dumps(reg))
    for r in resigned["requirements"]:
        r["sha256"] = "f" * 64
        r["reviewed_on"] = "2030-01-01"
        r["history"].append({"on": "2030-01-01", "why": "a second act on the same promise"})
    c("a re-signed register keeps its identity", requirements_claims(resigned) == base)

    reordered = {"requirements": list(reversed(reg["requirements"]))}
    c("the order of the entries is not part of it", requirements_claims(reordered) == base)

    edited = json.loads(json.dumps(reg))
    edited["requirements"][0]["requirement"] = "a different promise"
    c("a rewritten claim does not", requirements_claims(edited) != base)

    c("every other asset is hashed over its bytes",
      how("LICENSE") == "bytes" and how("requirements/requirements.json") == "claims")
    c("the bytes path is still available for a file that is not JSON",
      digest("LICENSE", b"one\n") == digest("LICENSE", b"one\r\n"))

    for name, ok in checks:
        print("  %s %s" % ("ok  " if ok else "FAIL", name))
    print("claims self-test %d/%d" % (sum(1 for _n, ok in checks if ok), len(checks)))
    return 0 if all(ok for _n, ok in checks) else 1


if __name__ == "__main__":
    import sys
    sys.exit(selftest())