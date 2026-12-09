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