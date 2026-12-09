"""Custody: who holds a key, written down as a claim that the party it benefits cannot make alone.

Round 55 split one key into two so that answering a dispute and saying somebody is looking would stop being
the same act. That left a hole one level up, and it is the hole every split leaves: the second key was held
by the same person, in the same home directory, on the same machine. Two keys, one custodian. The tree said
"two roles" and nothing in it said who held which, so a reader comparing the two ids had to take the
operator's word for the thing the operator's word is least worth.

So custody becomes a file, and the file is a chain rather than a statement:

  * every line names one key, one role, one holder, the key it came from, and the day;
  * the line is signed by the key it names, over its own five fields -- a key that has not signed its own
    custody line has not agreed to be described;
  * a role's first line starts from nothing, and every later line must name the key it took over from, so a
    chain can be read from the top and a replacement is visible as a replacement;
  * a handover carries a second signature, made by the key being left behind. A role that changes hands on
    the incoming party's word alone is not a transfer of a role, it is a claim to one -- the same reason a
    negotiable instrument needs the holder's indorsement and not the taker's (UCC 3-201(b));
  * one key cannot hold both roles. Round 55 said the two jobs need two keys; this says so where a reader
    can check it rather than in a comment beside the code that does it.

What the chain cannot do is make two people out of one. Both lines in this repository name the same holder,
and the tools say so in as many words: the split is between keys, not between people. That is a fact about
this repository, not a defect the chain can repair, and a reader is better served by the sentence than by a
second name typed into a JSON file.

  python release/standing.py --show
  python release/standing.py --check
  python release/standing.py --selftest
"""

import base64
import hashlib
import io
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHAIN = os.path.join(ROOT, "release", "custody.jsonl")

ROLES = ("answering", "standing")

# Round 56: the five fields a custody line is signed over. Not the key file path: paths move between
# checkouts and a signature over a path would break every time the tree was cloned somewhere else.
CUSTODY_SIGNS = "role|kid|holder|from|at"


def key_id(pub):
    from cryptography.hazmat.primitives import serialization
    der = pub.public_bytes(serialization.Encoding.DER,
                           serialization.PublicFormat.SubjectPublicKeyInfo)
    return "ed25519:" + hashlib.sha256(der).hexdigest()[:16]


def load_pub(path):
    from cryptography.hazmat.primitives import serialization
    with open(path, "rb") as f:
        return serialization.load_pem_public_key(f.read())


def line_message(row):
    """Pure: the exact bytes a custody line is signed over, and a handover twice over.

    `-` for "started from nothing", because an empty field and an absent one would otherwise be the same
    bytes, and "this role began here" is not the same claim as "nobody remembers where it came from".
    """
    src = row.get("from")
    return "%s|%s|%s|%s|%s" % (str(row.get("role") or "").strip(),
                               str(row.get("kid") or "").strip(),
                               str(row.get("holder") or "").strip(),
                               str(src).strip() if src else "-",
                               str(row.get("at") or "").strip())


def rows_from(path=None):
    path = path or CHAIN
    if not os.path.exists(path):
        raise SystemExit("no custody record at %s: a key whose holder nobody wrote down is a key whose "
                         "holder is whoever is holding the machine" % path)
    out = []
    for n, line in enumerate(io.open(path, encoding="utf-8"), 1):
        if line.strip():
            try:
                out.append(json.loads(line))
            except ValueError as e:
                raise SystemExit("custody line %d does not parse: %s" % (n, e))
    return out


def resolver(root=None):
    """path named in the line -> (public key, its id). Read from the repository, never from the line."""
    base = root or ROOT

    def resolve(row):
        p = str(row.get("key_file") or "").strip()
        if not p:
            return None, "line names no key_file, so there is no published half to compare with"
        full = p if os.path.isabs(p) else os.path.join(base, p)
        if not os.path.exists(full):
            return None, "the key file it names (%s) is not in this checkout" % p
        try:
            pub = load_pub(full)
        except Exception as e:
            return None, "the key file it names (%s) cannot be read: %s" % (p, e)
        return pub, None

    return resolve


def chain_problems(rows, resolve=None):
    """Pure over the rows plus a way to look up published keys: every objection to a custody chain.

    The chain is checked from the top because that is the only order in which "took over from" means
    anything. A line that verifies on its own and sits under a different parent is exactly the failure this
    file exists to catch, and no per-line check can see it.
    """
    from cryptography.exceptions import InvalidSignature
    out = []
    res = resolve or resolver()
    last = {}          # role -> (kid, pub) of the previous line in that role
    seen = {}          # kid -> role it already holds
    for i, r in enumerate(rows, 1):
        role = str(r.get("role") or "").strip()
        kid = str(r.get("kid") or "").strip()
        holder = str(r.get("holder") or "").strip()
        at = str(r.get("at") or "").strip()
        src = str(r.get("from") or "").strip()
        if role not in ROLES:
            out.append("custody line %d names role %r, and the roles in this tree are %s"
                       % (i, role, " and ".join(ROLES)))
            continue
        if len(holder) < 3:
            out.append("custody line %d gives the holder as %r: a role held by nobody in particular is the "
                       "state this file was written to end" % (i, holder))
        if not at or len(at.split("-")) != 3:
            out.append("custody line %d is dated %r, and a handover with no day cannot be placed against "
                       "anything else that happened" % (i, at))
        pub, err = res(r)
        if pub is None:
            out.append("custody line %d: %s" % (i, err))
            continue
        if key_id(pub) != kid:
            out.append("custody line %d says %r and the key file it names is %r: the line describes a key "
                       "this repository does not publish" % (i, kid, key_id(pub)))
            continue
        rec = r.get("sig") if isinstance(r.get("sig"), dict) else {}
        if rec.get("alg") != "ed25519" or not str(rec.get("sig") or "").strip():
            out.append("custody line %d carries no usable signature: a claim about who holds a key, typed "
                       "by whoever is at the keyboard, is the claim the keyboard can make about itself"
                       % i)
            continue
        try:
            pub.verify(base64.b64decode(rec.get("sig")), line_message(r).encode("utf-8"))
        except (InvalidSignature, ValueError):
            out.append("custody line %d does not verify under the key it names: either the line was edited "
                       "after it was signed or it was signed by somebody else" % i)
            continue
        prev = last.get(role)
        if not src:
            if prev:
                out.append("custody line %d starts a second chain for the %s role without naming the key it "
                           "replaces: a role that a new line can simply restart is a role with no history"
                           % (i, role))
                continue
        else:
            if not prev:
                out.append("custody line %d takes the %s role over from %r, and no line in this file ever "
                           "held it: a handover needs something to hand over" % (i, role, src))
                continue
            if src != prev[0]:
                out.append("custody line %d takes the %s role over from %r while the line above it leaves "
                           "it with %r: the chain has a branch, and a branch cannot say who holds the role"
                           % (i, role, src, prev[0]))
                continue
            if src == kid:
                out.append("custody line %d hands the %s role from %s to itself: a key restating its own "
                           "custody is not a handover, and calling it one would let the chain grow without "
                           "anybody new arriving" % (i, role, kid))
                continue
            acc = r.get("accepts") if isinstance(r.get("accepts"), dict) else {}
            if not str(acc.get("sig") or "").strip():
                out.append("custody line %d hands the %s role over with no signature from the key leaving "
                           "it: a role that changes hands on the incoming party's word alone is a claim to "
                           "a role, not a transfer of it" % (i, role))
                continue
            if str(acc.get("key_id") or "").strip() != src:
                out.append("custody line %d says it was accepted by %r, and the role is being handed over "
                           "by %r: the acceptance has to come from the party doing the handing over"
                           % (i, str(acc.get("key_id") or "")[:40], src))
                continue
            try:
                prev[1].verify(base64.b64decode(acc.get("sig")), line_message(r).encode("utf-8"))
            except (InvalidSignature, ValueError):
                out.append("custody line %d's acceptance does not hold under %s: the key leaving the role "
                           "did not sign this line" % (i, src))
                continue
        if kid in seen and seen[kid][1] != role:
            out.append("custody line %d puts %s in the %s role, and line %d already gives it the %s role: "
                       "one key doing both jobs is what round 55 removed, and this file is where a reader "
                       "can see it was not put back"
                       % (i, kid, role, seen[kid][0], seen[kid][1]))
            continue
        seen[kid] = (i, role)
        last[role] = (kid, pub)
    for role in ROLES:
        if role not in last:
            out.append("the custody record says nothing about who holds the %s key: an unmentioned role is "
                       "a role held by whoever has the file" % role)
    return out


def current(rows, role):
    """The line that holds `role` now, or None. Read from the bottom, because the chain is append-only."""
    hit = [r for r in rows if str(r.get("role") or "").strip() == role]
    return hit[-1] if hit else None


def summary(rows):
    """What a reader needs without reading the chain: the two ids, the two names, and whether they differ."""
    cur = {role: current(rows, role) for role in ROLES}
    kids = {role: str((cur[role] or {}).get("kid") or "") for role in ROLES}
    holders = {role: str((cur[role] or {}).get("holder") or "") for role in ROLES}
    return {"answering": kids["answering"], "standing": kids["standing"],
            "holders": holders, "lines": len(rows),
            "keys_split": bool(kids["answering"]) and kids["answering"] != kids["standing"],
            "holders_split": bool(holders["answering"]) and holders["answering"] != holders["standing"]}


def require_custodian(role, kid, rows=None):
    """Raise unless `kid` is the line that holds `role`. The gate a signer passes before it signs."""
    rows = rows if rows is not None else rows_from()
    cur = current(rows, role)
    if cur is None:
        raise SystemExit("the custody record says nothing about who holds the %s key, so no key can act as "
                         "it: write the custody line before using the key" % role)
    want = str(cur.get("kid") or "").strip()
    if str(kid or "").strip() != want:
        raise SystemExit("the custody record leaves the %s role with %s, and this key is %s: a key whose "
                         "custody line is not the last one for its role is a key somebody has already "
                         "handed on" % (role, want or "(nobody)", str(kid or "")[:40]))
    return cur


def sign_line(row, priv):
    import base64 as b64
    row = dict(row)
    row["sig"] = {"alg": "ed25519", "key_id": row["kid"], "signs": CUSTODY_SIGNS,
                  "sig": b64.b64encode(priv.sign(line_message(row).encode("utf-8"))).decode("ascii")}
    return row


def accept_line(row, priv):
    import base64 as b64
    row = dict(row)
    row["accepts"] = {"alg": "ed25519", "key_id": key_id(priv.public_key()), "signs": CUSTODY_SIGNS,
                      "sig": b64.b64encode(priv.sign(line_message(row).encode("utf-8"))).decode("ascii")}
    return row


def selftest():
    import shutil
    import tempfile
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    checks = []

    def c(name, ok):
        checks.append((name, bool(ok)))

    tmp = tempfile.mkdtemp()
    try:
        keys = {}
        for name in ("answer", "stand", "third"):
            k = Ed25519PrivateKey.generate()
            p = os.path.join(tmp, name + ".pem")
            with open(p, "wb") as f:
                f.write(k.public_key().public_bytes(serialization.Encoding.PEM,
                                                    serialization.PublicFormat.SubjectPublicKeyInfo))
            keys[name] = (k, p)

        def line(name, role, holder, at="2026-12-09", src=None, accept_with=None):
            k, p = keys[name]
            row = {"at": at, "by": "z", "holder": holder, "key_file": p, "kid": key_id(k.public_key()),
                   "role": role, "from": src}
            row = sign_line(row, k)
            if accept_with:
                row = accept_line(row, accept_with)
            return row

        base = [line("answer", "answering", "Steven Zhao"), line("stand", "standing", "Steven Zhao")]
        res = resolver(tmp)
        # key_file here is absolute, which resolver accepts; nothing reads the repository.
        c("two roles, two signed lines, one chain", chain_problems(base, res) == [])
        c("the summary names both ids and admits the holder is the same",
          summary(base)["keys_split"] and not summary(base)["holders_split"])
        c("the current line for a role is the last one", current(base, "standing")["kid"] == base[1]["kid"])
        c("a line edited after signing is refused",
          chain_problems([base[0], dict(base[1], holder="Somebody Else")], res) != [])
        c("a line whose kid does not match its key file is refused",
          chain_problems([base[0], dict(base[1], kid="ed25519:" + "0" * 16)], res) != [])
        c("a line with no signature is refused",
          chain_problems([base[0], dict(base[1], sig=None)], res) != [])
        c("a role with no line at all is refused",
          any("nothing about who holds" in p for p in chain_problems([base[0]], res)))

        hand = line("third", "standing", "Lin Wei", src=base[1]["kid"], accept_with=keys["stand"][0])
        c("a handover signed by both sides is accepted", chain_problems(base + [hand], res) == [])
        c("and it moves the role", current(base + [hand], "standing")["kid"] == hand["kid"])
        c("a handover with no acceptance from the outgoing key is refused",
          chain_problems(base + [dict(hand, accepts=None)], res) != [])
        c("a handover accepted by the wrong key is refused",
          chain_problems(base + [line("third", "standing", "Lin Wei", src=base[1]["kid"],
                                      accept_with=keys["third"][0])], res) != [])
        c("a handover from a key the role was never given is refused",
          chain_problems(base + [line("third", "standing", "Lin Wei", src=base[0]["kid"],
                                      accept_with=keys["answer"][0])], res) != [])
        c("a second first line that restarts the role is refused",
          chain_problems(base + [line("third", "standing", "Lin Wei")], res) != [])
        c("a key handing its own role to itself is refused",
          chain_problems(base + [line("stand", "standing", "Steven Zhao", src=base[1]["kid"],
                                      accept_with=keys["stand"][0])], res) != [])
        c("one key holding both roles is refused",
          chain_problems([base[0], line("answer", "standing", "Steven Zhao")], res) != [])
        c("a line naming a role this tree does not have is refused",
          chain_problems([base[0], line("stand", "observing", "Steven Zhao")], res) != [])
        c("a line with no holder is refused",
          chain_problems([base[0], line("stand", "standing", " ")]) != [])
        c("a line with no date is refused",
          chain_problems([base[0], line("stand", "standing", "Steven Zhao", at="")]) != [])

        # The gate a signer passes: the role's last line, and nothing else.
        try:
            require_custodian("standing", base[1]["kid"], rows=base)
            c("the gate accepts the key the chain leaves in the role", True)
        except SystemExit:
            c("the gate accepts the key the chain leaves in the role", False)
        for label, kid in (("the answering key", base[0]["kid"]), ("a key nobody recorded", "ed25519:beef")):
            try:
                require_custodian("standing", kid, rows=base)
                c("the gate refuses %s" % label, False)
            except SystemExit:
                c("the gate refuses %s" % label, True)
        try:
            require_custodian("standing", base[1]["kid"], rows=base + [hand])
            c("after a handover the gate refuses the key that left", False)
        except SystemExit:
            c("after a handover the gate refuses the key that left", True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    for name, ok in checks:
        print("  %s %s" % ("ok  " if ok else "FAIL", name))
    print("custody chain self-test %d/%d" % (sum(1 for _n, ok in checks if ok), len(checks)))
    return 0 if all(ok for _n, ok in checks) else 1


def main(argv):
    if "--selftest" in argv:
        return selftest()
    rows = rows_from()
    if "--show" in argv:
        s = summary(rows)
        print(json.dumps(s, ensure_ascii=False, indent=1, sort_keys=True))
        return 0
    bad = chain_problems(rows)
    for b in bad:
        print("  BROKEN " + b)
    s = summary(rows)
    print("%d problem(s); %d line(s), keys split: %s, holders split: %s"
          % (len(bad), s["lines"], s["keys_split"], s["holders_split"]))
    return 1 if bad else 0


if __name__ == "__main__":
    import sys
    sys.exit(main(sys.argv[1:]))