#!/usr/bin/env python3
"""Who filed the receipt, and on what basis could anyone else check that.

gaming/vectors.json g7 named this hole in our own words: a receipt carried a `reviewer` string, and
nothing stopped that string from being a username the filer chose for themselves. The bench would
then print `1 receipt` and a reader would have to guess whether anyone had really filed it.

This file adds the missing field - `identity` - and the rule that decides which forms of it count:

  {"basis": "public-key",         "pointer": "<a fingerprint, 32-64 hex characters>"}
  {"basis": "organization-domain", "pointer": "<a domain, e.g. acme.example.org>"}
  {"basis": "persistent-id",      "pointer": "0000-0002-1825-0097 or 10.5281/zenodo.1234567"}
  {"basis": "signed-artifact",    "pointer": "https://..."}

and one form that does not count: `{"basis": "username-only", ...}`, refused by name, because that
is the shape g7 described.

What this can and cannot do, said plainly: it cannot prove the reviewer is that person. It makes the
receipt carry something a third party could check later - a key, a domain, a persistent identifier,
a signed page - and it records that *we* did not check it. A receipt that passes here is
`checkable`, never `checked by us`.

    python receive/identity.py --selftest
    python receive/identity.py '<json>'
"""
import json
import re
import sys

BASES = ("public-key", "organization-domain", "persistent-id", "signed-artifact", "username-only")

_DOMAIN = re.compile(r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$", re.I)
_ORCID = re.compile(r"^[0-9]{4}-[0-9]{4}-[0-9]{4}-[0-9]{3}[0-9X]$")
_DOI = re.compile(r"^10\.[0-9]{4,9}/[^\s]+$")


def checkable(basis, pointer):
    """Whether the pointer has the shape its basis needs. Shape only - nothing is resolved."""
    p = str(pointer or "").strip()
    if basis == "public-key":
        return bool(re.fullmatch(r"[0-9A-Fa-f]{32,64}", p.replace(" ", "")))
    if basis == "organization-domain":
        return bool(_DOMAIN.match(p)) and "://" not in p and "@" not in p
    if basis == "persistent-id":
        return bool(_ORCID.match(p) or _DOI.match(p))
    if basis == "signed-artifact":
        return p.startswith("https://") and len(p) > len("https://")
    return False


def problems(identity):
    """Why this identity block does not make the receipt checkable. Empty list means it does."""
    if not isinstance(identity, dict):
        return ["no identity block: a handle alone is a name the filer chose for themselves "
                "(the hole gaming/vectors.json calls g7)"]
    basis = str(identity.get("basis") or "").strip()
    pointer = identity.get("pointer")
    out = []
    if not basis:
        out.append("identity has no basis; one of %s is required" % ", ".join(BASES))
    elif basis not in BASES:
        out.append("identity basis %r is not one of %s" % (basis, ", ".join(BASES)))
    elif basis == "username-only":
        out.append("identity basis is username-only: a username is not something a third party can "
                   "check, so it cannot make a receipt (g7)")
    if str(pointer or "").strip() == "":
        out.append("identity has no pointer; the basis needs something concrete to point at")
    elif basis in BASES and basis != "username-only" and not checkable(basis, pointer):
        out.append("identity pointer %r is not shaped like a %s; nothing here can be checked"
                   % (pointer, basis))
    return out


def describe(basis, pointer):
    """One line a page can print: checkable by whom, and by us not at all."""
    return "%s (%s) - checkable by anyone with access to it, not checked by us" % (basis, pointer)


def selftest():
    checks = {}
    good = {"basis": "organization-domain", "pointer": "acme.example.org"}
    checks["a_domain_is_accepted"] = problems(good) == []
    checks["a_key_fingerprint_is_accepted"] = problems(
        {"basis": "public-key", "pointer": "9F2A 1C7B 44D0 8E15 6B33 2A90 71CF 08DD 3E44 5B11"}) == []
    checks["an_orcid_is_accepted"] = problems(
        {"basis": "persistent-id", "pointer": "0000-0002-1825-0097"}) == []
    checks["a_doi_is_accepted"] = problems(
        {"basis": "persistent-id", "pointer": "10.5281/zenodo.1234567"}) == []
    checks["a_signed_page_is_accepted"] = problems(
        {"basis": "signed-artifact", "pointer": "https://example.org/statement.txt"}) == []
    checks["a_bare_username_is_the_refused_shape"] = bool(
        problems({"basis": "username-only", "pointer": "alice"}))
    checks["no_identity_block_is_refused"] = bool(problems(None))
    checks["an_invented_basis_is_refused"] = bool(
        problems({"basis": "vibes", "pointer": "alice"}))
    checks["a_pointer_of_the_wrong_shape_is_refused"] = bool(
        problems({"basis": "public-key", "pointer": "alice"}))
    checks["a_domain_with_a_scheme_is_refused"] = bool(
        problems({"basis": "organization-domain", "pointer": "https://acme.example.org"}))
    ok = all(checks.values())
    print(json.dumps({"ok": ok, "checks": checks}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


def main(argv=None):
    argv = argv or sys.argv[1:]
    if "--selftest" in argv:
        return selftest()
    if not argv:
        print(__doc__.strip().splitlines()[0])
        return 0
    block = json.loads(argv[0])
    bad = problems(block)
    for b in bad:
        print("REFUSED " + b)
    if not bad:
        print("checkable: " + describe(block["basis"], block["pointer"]))
    return 2 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
