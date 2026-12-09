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

Round 57 adds the thing a chain of claims always lacks: an end. Every line now carries `until`, the last day
it speaks for its role, and the line is signed over it. A line is not true forever because it was true once;
a custody claim that never has to be repeated is a claim that survives the departure, the sale and the
forgotten laptop -- it only says that on some afternoon somebody was at the keyboard. NIST SP 800-57 calls
the period a key is authorised to be used its cryptoperiod and requires that it be set and reviewed rather
than left open (SP 800-57 Part 1 Rev.5, §5.3); 21 CFR 11.10 requires controls that make an electronic
signature unusable by anybody but its owner, which a decade-old unevidenced claim quietly defeats.

Two rules follow, and they are deliberately different from the handover rules:

  * a line may not speak for longer than MAX_DAYS, so "valid until 2099" is refused on the day it is written
    rather than on the day it matters;
  * when the last line for a role stops speaking, the role has no holder. Not "an old holder": none. The
    chain does not decay into a claim nobody renewed, it decays into silence, and silence is reported.

Renewal is not handover. A renewal is the same key saying "still me", it takes over from itself (`from` is
its own id, which a handover may never be), it must be flagged as `renews`, and it must extend the end date
of the line it replaces. The chain refuses to let that trick be used to grow without anybody arriving: a
renewal that does not push `until` forward is a line that only adds a signature to a claim that already had
one.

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
# Round 57 adds `until`: a claim about who holds a key that has no end date is a claim that outlives the
# person who made it, and the signature would then be protecting the wrong claim.
CUSTODY_SIGNS = "role|kid|holder|from|at|until"

# The longest a custody line may speak for its role. A cryptoperiod, not a prediction: long enough that
# nobody is signing every week, short enough that a departed holder is noticed within a year.
MAX_DAYS = 365

# Round 58: a signed statement of how long the chain is and what its head hashes to, made by both keys.
ANCHOR = os.path.join(ROOT, "release", "custody-anchor.json")

ANCHOR_SIGNS = "anchor|answering=<count>:<head>|standing=<count>:<head>|at|until"


def key_id(pub):
    from cryptography.hazmat.primitives import serialization
    der = pub.public_bytes(serialization.Encoding.DER,
                           serialization.PublicFormat.SubjectPublicKeyInfo)
    return "ed25519:" + hashlib.sha256(der).hexdigest()[:16]


def load_pub(path):
    from cryptography.hazmat.primitives import serialization
    with open(path, "rb") as f:
        return serialization.load_pem_public_key(f.read())


def _day(text):
    """'YYYY-MM-DD' -> date, or None. No locale, no timezone, no clock: a custody date is a day."""
    import datetime
    try:
        return datetime.date(*[int(x) for x in str(text or "").strip().split("-")])
    except (TypeError, ValueError):
        return None


def today():
    import datetime
    return datetime.datetime.now().strftime("%Y-%m-%d")


def line_message(row):
    """Pure: the exact bytes a custody line is signed over, and a handover twice over.

    `-` for "started from nothing", because an empty field and an absent one would otherwise be the same
    bytes, and "this role began here" is not the same claim as "nobody remembers where it came from".
    """
    src = row.get("from")
    return "%s|%s|%s|%s|%s|%s" % (str(row.get("role") or "").strip(),
                                  str(row.get("kid") or "").strip(),
                                  str(row.get("holder") or "").strip(),
                                  str(src).strip() if src else "-",
                                  str(row.get("at") or "").strip(),
                                  str(row.get("until") or "").strip())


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


def chain_problems(rows, resolve=None, as_of=None):
    """Pure over the rows plus a way to look up published keys: every objection to a custody chain.

    The chain is checked from the top because that is the only order in which "took over from" means
    anything. A line that verifies on its own and sits under a different parent is exactly the failure this
    file exists to catch, and no per-line check can see it.

    `as_of` is a day, not a clock: the same rows and the same day give the same objections, so a test can
    ask what the chain will say in two years without waiting two years.
    """
    from cryptography.exceptions import InvalidSignature
    out = []
    res = resolve or resolver()
    as_of = str(as_of or today()).strip()
    last = {}          # role -> (kid, pub, until) of the previous line in that role
    seen = {}          # kid -> role it already holds
    for i, r in enumerate(rows, 1):
        role = str(r.get("role") or "").strip()
        kid = str(r.get("kid") or "").strip()
        holder = str(r.get("holder") or "").strip()
        at = str(r.get("at") or "").strip()
        until = str(r.get("until") or "").strip()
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
        # Round 57: a line speaks until a day, and the day is part of what it signs.
        d_at, d_until = _day(at), _day(until)
        if d_until is None:
            out.append("custody line %d gives no end date (%r): a custody claim that never has to be "
                       "repeated is a claim that outlives the person who made it, and it is the claim a "
                       "departure, a sale or a forgotten laptop quietly inherits" % (i, until))
        elif d_at is not None:
            if d_until < d_at:
                out.append("custody line %d ends on %s, before it was written on %s: a line that expires "
                           "before it starts speaks for nothing" % (i, until, at))
            elif (d_until - d_at).days > MAX_DAYS:
                out.append("custody line %d would speak for %d days (%s to %s), and the longest this tree "
                           "lets a custody line speak is %d: an end date far enough away to never be "
                           "reached is the same as no end date"
                           % (i, (d_until - d_at).days, at, until, MAX_DAYS))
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
        renews = bool(r.get("renews"))
        if not src:
            if prev:
                out.append("custody line %d starts a second chain for the %s role without naming the key it "
                           "replaces: a role that a new line can simply restart is a role with no history"
                           % (i, role))
                continue
            if renews:
                out.append("custody line %d is marked as a renewal and starts the %s chain from nothing: "
                           "there is nothing to renew" % (i, role))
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
            if src == kid and not renews:
                out.append("custody line %d hands the %s role from %s to itself: a key restating its own "
                           "custody is not a handover, and calling it one would let the chain grow without "
                           "anybody new arriving" % (i, role, kid))
                continue
            if renews and src != kid:
                out.append("custody line %d is marked as a renewal and takes the %s role over from %r: a "
                           "renewal is the same key saying it is still there, and a line that changes "
                           "holder is a handover and has to be signed as one" % (i, role, src))
                continue
            if renews:
                # A renewal is the same person saying "still me", so it buys nothing except a later end
                # date -- and only a later one. Without that, renewal would be a free way to add a
                # signature to a claim that already had one.
                prev_until = _day(prev[2]) if len(prev) > 2 else None
                if d_until is None or prev_until is None:
                    out.append("custody line %d renews the %s role and one of the two end dates cannot be "
                               "read, so nobody can tell whether the renewal extends anything"
                               % (i, role))
                    continue
                if d_until <= prev_until:
                    out.append("custody line %d renews the %s role until %s, and the line it renews already "
                               "speaks until %s: a renewal that does not push the end forward only adds a "
                               "signature to a claim that already had one"
                               % (i, role, until, prev[2]))
                    continue
            else:
                acc = r.get("accepts") if isinstance(r.get("accepts"), dict) else {}
                if not str(acc.get("sig") or "").strip():
                    out.append("custody line %d hands the %s role over with no signature from the key "
                               "leaving it: a role that changes hands on the incoming party's word alone is "
                               "a claim to a role, not a transfer of it" % (i, role))
                    continue
                if str(acc.get("key_id") or "").strip() != src:
                    out.append("custody line %d says it was accepted by %r, and the role is being handed "
                               "over by %r: the acceptance has to come from the party doing the handing "
                               "over" % (i, str(acc.get("key_id") or "")[:40], src))
                    continue
                try:
                    prev[1].verify(base64.b64decode(acc.get("sig")), line_message(r).encode("utf-8"))
                except (InvalidSignature, ValueError):
                    out.append("custody line %d's acceptance does not hold under %s: the key leaving the "
                               "role did not sign this line" % (i, src))
                    continue
        if kid in seen and seen[kid][1] != role:
            out.append("custody line %d puts %s in the %s role, and line %d already gives it the %s role: "
                       "one key doing both jobs is what round 55 removed, and this file is where a reader "
                       "can see it was not put back"
                       % (i, kid, role, seen[kid][0], seen[kid][1]))
            continue
        seen[kid] = (i, role)
        last[role] = (kid, pub, until)
    for role in ROLES:
        if role not in last:
            out.append("the custody record says nothing about who holds the %s key: an unmentioned role is "
                       "a role held by whoever has the file" % role)
            continue
        end = _day(last[role][2])
        if end is not None and _day(as_of) is not None and end < _day(as_of):
            out.append("the %s role's last line stopped speaking on %s, and the day being asked about is "
                       "%s: nobody holds that key today. Not an old holder in place -- none, because a "
                       "claim nobody renewed is not a claim that stayed true"
                       % (role, last[role][2], as_of))
    return out


def role_rows(rows, role):
    return [r for r in rows if str(r.get("role") or "").strip() == role]


def chain_head(rows, role):
    """sha256 over every signed message of one role, in order: the whole chain, not only its last line.

    Hashing only the last line would let an earlier line be rewritten while the head stayed the same; the
    head is what a reader compares, so it has to cover everything the reader is being asked to accept.
    """
    blob = "".join(line_message(r) + "\n" for r in role_rows(rows, role))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def anchor_message(a):
    """The bytes both keys sign: how many lines each role has, the head of each, and the two days."""
    roles = a.get("roles") if isinstance(a.get("roles"), dict) else {}
    body = []
    for role in ROLES:
        r = roles.get(role) if isinstance(roles.get(role), dict) else {}
        body.append("%s=%s:%s" % (role, r.get("count"), r.get("head")))
    return "anchor|%s|%s|%s" % ("|".join(body), str(a.get("at") or "").strip(),
                                str(a.get("until") or "").strip())


def anchor_of(rows, at=None, until=None):
    """The unsigned statement: this is how much chain there is today. Two keys have to agree to it."""
    import datetime
    at = str(at or today()).strip()
    d = _day(at) or datetime.date.today()
    until = str(until or (d + datetime.timedelta(days=MAX_DAYS)).isoformat()).strip()
    roles = {}
    for role in ROLES:
        cur = current(rows, role)
        roles[role] = {"count": len(role_rows(rows, role)),
                       "head": chain_head(rows, role),
                       "kid": str((cur or {}).get("kid") or "")}
    return {"at": at, "until": until, "roles": roles}


def sign_anchor(anchor, answering_priv, standing_priv):
    """Both keys sign the same bytes. One custodian's anchor is a note to himself about his own file."""
    import base64 as b64
    a = json.loads(json.dumps(anchor))
    a["sigs"] = {}
    for role, priv in (("answering", answering_priv), ("standing", standing_priv)):
        a["sigs"][role] = {"alg": "ed25519", "key_id": key_id(priv.public_key()), "signs": ANCHOR_SIGNS,
                           "sig": b64.b64encode(priv.sign(anchor_message(a).encode("utf-8"))).decode("ascii")}
    return a


def load_anchor(path=None):
    path = path or ANCHOR
    if not os.path.exists(path):
        return None
    try:
        return json.load(io.open(path, encoding="utf-8"))
    except ValueError as e:
        raise SystemExit("the anchor at %s does not parse: %s" % (path, e))


def anchor_problems(rows, anchor, resolve=None, as_of=None):
    """Every objection to the anchor, given the chain as it stands.

    This is the answer to the hole round 57 named: a chain whose length nobody outside remembers can be
    shortened by deleting its last line, and every remaining line still verifies. An anchor is that
    memory -- two keys saying how many lines there were and what they hashed to -- so a shorter chain is
    not a smaller truth, it is a disagreement with something two parties signed.
    """
    from cryptography.exceptions import InvalidSignature
    out = []
    if not isinstance(anchor, dict):
        return ["the tree publishes no anchor for the custody chain: a reader who is handed fewer lines "
                "than there were has nothing to compare them with, so deleting the last line leaves a "
                "shorter chain that verifies line by line and says less than it used to"]
    res = resolve or resolver()
    as_of = str(as_of or today()).strip()
    at = str(anchor.get("at") or "").strip()
    until = str(anchor.get("until") or "").strip()
    d_at, d_until = _day(at), _day(until)
    if d_at is None:
        out.append("the anchor is dated %r, and an anchor with no day cannot be placed against the lines "
                   "it claims to cover" % at)
    if d_until is None:
        out.append("the anchor never says when it stops speaking (%r): an anchor that is true forever is "
                   "an anchor nobody has to renew, which is the hole it was written to close" % until)
    elif d_at is not None:
        if d_until < d_at:
            out.append("the anchor ends on %s, before it was written on %s" % (until, at))
        elif (d_until - d_at).days > MAX_DAYS:
            out.append("the anchor would speak for %d days (%s to %s), past the %d this tree allows"
                       % ((d_until - d_at).days, at, until, MAX_DAYS))
        if d_until < _day(as_of):
            out.append("the anchor stopped speaking on %s, and the day being asked about is %s: the chain "
                       "may have grown or been rewritten since, and nobody has said so" % (until, as_of))
    roles = anchor.get("roles") if isinstance(anchor.get("roles"), dict) else {}
    sigs = anchor.get("sigs") if isinstance(anchor.get("sigs"), dict) else {}
    declared = {role: str((sigs.get(role) or {}).get("key_id") or "").strip()
                if isinstance(sigs.get(role), dict) else "" for role in ROLES}
    if declared["answering"] and declared["answering"] == declared["standing"]:
        out.append("the anchor names %s for both roles: two signatures from one key are one custodian "
                   "agreeing with himself about his own chain" % declared["standing"])
    signed_by = {}
    for role in ROLES:
        cur = current(rows, role)
        rec = roles.get(role) if isinstance(roles.get(role), dict) else None
        if rec is None:
            out.append("the anchor says nothing about how much %s chain it covers: half an anchor leaves "
                       "one chain free to be shortened" % role)
            continue
        try:
            want = int(rec.get("count"))
        except (TypeError, ValueError):
            want = None
        have = len(role_rows(rows, role))
        head = chain_head(rows, role)
        if want is None:
            out.append("the anchor gives the %s length as %r, which is not a number of lines"
                       % (role, rec.get("count")))
        elif have < want:
            out.append("the %s chain holds %d line(s) and the anchor two keys signed covers %d: the record "
                       "you were given is shorter than the one that was signed for, so at least one line "
                       "was taken out after it was written" % (role, have, want))
        elif have > want:
            out.append("the %s chain holds %d line(s) and the anchor covers %d: %d line(s) arrived after "
                       "the anchor was signed, so the way the chain got longer is not something anybody "
                       "outside has signed for" % (role, have, want, have - want))
        elif str(rec.get("head") or "").strip() != head:
            out.append("the %s chain is the length that was anchored and not the chain: the anchor signed "
                       "head %s and these lines hash to %s, so a line was rewritten in place"
                       % (role, str(rec.get("head") or "")[:16], head[:16]))
        if cur is not None and d_at is not None:
            line_at = _day(cur.get("at"))
            if line_at is not None and line_at > d_at:
                out.append("the anchor is dated %s and the last %s line is dated %s: an anchor cannot cover "
                           "a line that was written after it" % (at, role, cur.get("at")))
        s = sigs.get(role) if isinstance(sigs.get(role), dict) else {}
        if not str(s.get("sig") or "").strip():
            out.append("the anchor carries no signature from the %s role: an anchor signed by one custodian "
                       "is that custodian's note to himself about his own file" % role)
            continue
        pub, err = res(cur) if cur else (None, "no line holds the %s role" % role)
        if pub is None:
            out.append("the anchor's %s signature cannot be checked: %s" % (role, err))
            continue
        if str(s.get("key_id") or "").strip() != key_id(pub):
            out.append("the anchor is signed for the %s role by %r and the chain leaves that role with %r"
                       % (role, str(s.get("key_id") or "")[:40], key_id(pub)))
            continue
        try:
            pub.verify(base64.b64decode(s.get("sig")), anchor_message(anchor).encode("utf-8"))
        except (InvalidSignature, ValueError):
            out.append("the anchor's %s signature does not hold over these counts and heads: either the "
                       "anchor was edited after it was signed or it describes a different chain" % role)
            continue
        signed_by[role] = str(s.get("key_id") or "").strip()
    if len(signed_by) == 2 and signed_by["answering"] == signed_by["standing"]:
        out.append("the anchor is signed twice by %s: two signatures from one key are one custodian "
                   "agreeing with himself" % signed_by["standing"])
    return out


def anchor_summary(anchor):
    """The small part of the anchor that goes into a rendered state, so a stale state is visible."""
    if not isinstance(anchor, dict):
        return None
    roles = anchor.get("roles") if isinstance(anchor.get("roles"), dict) else {}
    return {"at": str(anchor.get("at") or ""), "until": str(anchor.get("until") or ""),
            "lines": {role: (roles.get(role) or {}).get("count") for role in ROLES},
            "heads": {role: str((roles.get(role) or {}).get("head") or "")[:16] for role in ROLES}}


def live(rows, role, as_of=None):
    """The line that holds `role` on `as_of`, or None if the role has run out of renewals."""
    cur = current(rows, role)
    if cur is None:
        return None
    end = _day(cur.get("until"))
    now = _day(as_of or today())
    if end is None or now is None:
        return None
    return cur if end >= now else None


def current(rows, role):
    """The line that holds `role` now, or None. Read from the bottom, because the chain is append-only."""
    hit = [r for r in rows if str(r.get("role") or "").strip() == role]
    return hit[-1] if hit else None


def summary(rows, as_of=None):
    """What a reader needs without reading the chain: the two ids, the two names, whether they differ, and
    whether either role has run out of days."""
    as_of = str(as_of or today()).strip()
    cur = {role: current(rows, role) for role in ROLES}
    kids = {role: str((cur[role] or {}).get("kid") or "") for role in ROLES}
    holders = {role: str((cur[role] or {}).get("holder") or "") for role in ROLES}
    until = {role: str((cur[role] or {}).get("until") or "") for role in ROLES}
    return {"answering": kids["answering"], "standing": kids["standing"],
            "holders": holders, "lines": len(rows), "until": until,
            "expired": {role: live(rows, role, as_of) is None for role in ROLES},
            "keys_split": bool(kids["answering"]) and kids["answering"] != kids["standing"],
            "holders_split": bool(holders["answering"]) and holders["answering"] != holders["standing"]}


def require_custodian(role, kid, rows=None, as_of=None):
    """Raise unless `kid` is the line that holds `role` on the day it is asked. The gate a signer passes."""
    rows = rows if rows is not None else rows_from()
    as_of = str(as_of or today()).strip()
    cur = current(rows, role)
    if cur is None:
        raise SystemExit("the custody record says nothing about who holds the %s key, so no key can act as "
                         "it: write the custody line before using the key" % role)
    want = str(cur.get("kid") or "").strip()
    if str(kid or "").strip() != want:
        raise SystemExit("the custody record leaves the %s role with %s, and this key is %s: a key whose "
                         "custody line is not the last one for its role is a key somebody has already "
                         "handed on" % (role, want or "(nobody)", str(kid or "")[:40]))
    if live(rows, role, as_of) is None:
        # Round 57: the right key is not enough. A line that stopped speaking leaves the role empty, and an
        # empty role cannot sign anything -- that is the whole point of an end date.
        raise SystemExit("the last custody line for the %s role stopped speaking on %s, and today is %s: "
                         "the right key is not the same as a current holder, so somebody has to renew the "
                         "line before this key acts again" % (role, str(cur.get("until") or "(no date)"),
                                                               as_of))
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

    def _refused(fn):
        """True when `fn` refuses the state -- a refusal is the pass here, so it needs its own verb."""
        try:
            fn()
            return False
        except SystemExit:
            return True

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

        def line(name, role, holder, at="2026-12-09", src=None, accept_with=None, until="2027-12-09",
                 renews=None):
            k, p = keys[name]
            row = {"at": at, "by": "z", "holder": holder, "key_file": p, "kid": key_id(k.public_key()),
                   "role": role, "from": src, "until": until}
            if renews is not None:
                row["renews"] = renews
            row = sign_line(row, k)
            if accept_with:
                row = accept_line(row, accept_with)
            return row

        base = [line("answer", "answering", "Steven Zhao"), line("stand", "standing", "Steven Zhao")]
        res = resolver(tmp)
        # key_file here is absolute, which resolver accepts; nothing reads the repository.
        c("two roles, two signed lines, one chain", chain_problems(base, res, "2026-12-09") == [])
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
        c("a handover signed by both sides is accepted",
          chain_problems(base + [hand], res, "2026-12-09") == [])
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

        # Round 57: an end date is part of the claim, and a claim that ran out is not a claim.
        c("a line with no end date is refused",
          any("no end date" in p for p in chain_problems(
              [base[0], line("stand", "standing", "Steven Zhao", until="")], res)))
        c("a line that ends before it starts is refused",
          any("before it starts" in p for p in chain_problems(
              [base[0], line("stand", "standing", "Steven Zhao", at="2026-12-09",
                             until="2026-11-01")], res)))
        c("a line valid for longer than the tree allows is refused",
          any("the longest this tree" in p for p in chain_problems(
              [base[0], line("stand", "standing", "Steven Zhao", until="2099-12-09")], res)))
        c("a line speaking for exactly the longest allowed period is accepted",
          chain_problems([base[0], line("stand", "standing", "Steven Zhao", until="2027-12-09")],
                         res, "2026-12-09") == [])
        c("a chain whose last line ran out holds nothing on the day after",
          any("nobody holds that key today" in p for p in
              chain_problems(base, res, "2027-12-10")))
        c("and the gate refuses the right key once the line has run out",
          _refused(lambda: require_custodian("standing", base[1]["kid"], rows=base, as_of="2027-12-10")))
        c("the same chain flows again the day before the end",
          chain_problems(base, res, "2027-12-09") == []
          and not _refused(lambda: require_custodian("standing", base[1]["kid"], rows=base,
                                                     as_of="2027-12-09")))
        c("the summary says which role has run out, not just that something is wrong",
          summary(base, "2027-12-10")["expired"] == {"answering": True, "standing": True}
          and summary(base, "2026-12-09")["expired"] == {"answering": False, "standing": False})

        renew = line("stand", "standing", "Steven Zhao", at="2027-12-01", src=base[1]["kid"],
                     until="2028-11-30", renews=True)
        c("a renewal by the same key is accepted and extends the role",
          [p for p in chain_problems(base + [renew], res, "2027-12-10")
           if "standing role's last line" in p] == []
          and live(base + [renew], "standing", "2027-12-10")["kid"] == base[1]["kid"])
        c("a renewal needs no second signature, because nobody else holds the role",
          "accepts" not in renew)
        c("a renewal that does not push the end date forward is refused",
          any("does not push the end forward" in p for p in chain_problems(
              base + [line("stand", "standing", "Steven Zhao", at="2027-12-01", src=base[1]["kid"],
                           until="2027-12-09", renews=True)], res)))
        c("a renewal that takes over from another key is refused",
          any("has to be signed as one" in p for p in chain_problems(
              base + [line("answer", "standing", "Steven Zhao", at="2027-12-01", src=base[1]["kid"],
                           until="2028-12-01", renews=True)], res)))
        c("a self-handover still cannot be disguised as a handover by leaving renews off",
          any("to itself" in p for p in chain_problems(
              base + [line("stand", "standing", "Steven Zhao", at="2027-12-01", src=base[1]["kid"],
                           until="2028-12-01")], res)))
        c("a renewal cannot start a chain from nothing",
          any("nothing to renew" in p for p in chain_problems(
              [line("stand", "standing", "Steven Zhao", renews=True)], res)))

        # Round 58: the chain's length and head, stated by both keys, so a shorter chain is a disagreement
        # rather than a smaller truth.
        a0 = sign_anchor(anchor_of(base, at="2026-12-09", until="2027-12-09"),
                         keys["answer"][0], keys["stand"][0])
        c("an anchor signed by both keys over the chain as it stands is accepted",
          anchor_problems(base, a0, res, "2026-12-09") == [])
        c("the anchor states a length and a head for each role separately",
          anchor_summary(a0)["lines"] == {"answering": 1, "standing": 1}
          and len(anchor_summary(a0)["heads"]["standing"]) == 16)
        c("a chain with its last line deleted disagrees with the anchor",
          any("shorter than the one that was signed" in p for p in anchor_problems([base[0]], a0, res)))
        c("a line rewritten in place keeps the length and changes the head",
          any("rewritten in place" in p for p in anchor_problems(
              [base[0], dict(base[1], holder="Somebody Else")], a0, res)))
        c("a line added after the anchor is refused until somebody anchors it",
          any("arrived after the anchor" in p for p in anchor_problems(base + [renew], a0, res)))
        c("an anchor signed by one key only is refused",
          any("no signature from the standing role" in p for p in anchor_problems(
              base, dict(a0, sigs={"answering": a0["sigs"]["answering"]}), res)))
        c("an anchor signed twice by one key is one custodian agreeing with himself",
          any("agreeing with himself" in p for p in anchor_problems(
              base, dict(a0, sigs={"answering": a0["sigs"]["answering"],
                                   "standing": a0["sigs"]["answering"]}), res)))
        c("an anchor whose second signature is the wrong key's is refused",
          any("the chain leaves that role with" in p for p in anchor_problems(
              base, dict(a0, sigs={"answering": a0["sigs"]["answering"],
                                   "standing": a0["sigs"]["answering"]}), res)))
        c("an anchor edited after signing no longer holds",
          any("does not hold over these counts" in p for p in anchor_problems(
              base, dict(a0, until="2027-12-01"), res)))
        c("an anchor with no end date is refused",
          any("never says when it stops" in p for p in anchor_problems(
              base, dict(a0, until=""), res)))
        c("an anchor that has run out is refused",
          any("stopped speaking on" in p for p in anchor_problems(base, a0, res, "2027-12-10")))
        c("a tree that publishes no anchor is refused",
          any("publishes no anchor" in p for p in anchor_problems(base, None, res)))

        # The gate a signer passes: the role's last line, and nothing else.
        try:
            require_custodian("standing", base[1]["kid"], rows=base, as_of="2026-12-09")
            c("the gate accepts the key the chain leaves in the role", True)
        except SystemExit:
            c("the gate accepts the key the chain leaves in the role", False)
        for label, kid in (("the answering key", base[0]["kid"]), ("a key nobody recorded", "ed25519:beef")):
            try:
                require_custodian("standing", kid, rows=base, as_of="2026-12-09")
                c("the gate refuses %s" % label, False)
            except SystemExit:
                c("the gate refuses %s" % label, True)
        try:
            require_custodian("standing", base[1]["kid"], rows=base + [hand], as_of="2026-12-09")
            c("after a handover the gate refuses the key that left", False)
        except SystemExit:
            c("after a handover the gate refuses the key that left", True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    for name, ok in checks:
        print("  %s %s" % ("ok  " if ok else "FAIL", name))
    print("custody chain self-test %d/%d" % (sum(1 for _n, ok in checks if ok), len(checks)))
    return 0 if all(ok for _n, ok in checks) else 1


def load_priv(path):
    from cryptography.hazmat.primitives import serialization
    with open(path, "rb") as f:
        return serialization.load_pem_private_key(f.read(), password=None)


def main(argv):
    if "--selftest" in argv:
        return selftest()
    # `--as-of` lets a reader ask what this chain will say on a later day, and lets the tests ask
    # without waiting for that day. It is the only argument that takes a value.
    as_of = None
    if "--as-of" in argv:
        i = argv.index("--as-of")
        if i + 1 >= len(argv):
            raise SystemExit("--as-of needs a day, as YYYY-MM-DD: the question 'who holds this on that "
                             "day' has no answer if the day is missing")
        as_of = argv[i + 1]
        if _day(as_of) is None:
            raise SystemExit("--as-of %r is not a day: write it as YYYY-MM-DD" % as_of)
    rows = rows_from()
    if "--anchor" in argv:
        def arg(name):
            if name not in argv or argv.index(name) + 1 >= len(argv):
                raise SystemExit("%s needs a path: an anchor has to be signed by both keys, and a missing "
                                 "one would be filled in by whichever key was to hand" % name)
            return argv[argv.index(name) + 1]
        apath, spath = arg("--answering-key"), arg("--standing-key")
        if os.path.abspath(apath) == os.path.abspath(spath):
            raise SystemExit("--answering-key and --standing-key are the same file: two signatures from one "
                             "key are one custodian agreeing with himself about his own chain")
        bad = chain_problems(rows, as_of=as_of)
        if bad:
            print("  BROKEN " + bad[0])
            print("refusing to anchor a chain that does not hold: an anchor over a broken chain signs for "
                  "the breakage")
            return 1
        until = None
        if "--until" in argv:
            i = argv.index("--until")
            until = argv[i + 1] if i + 1 < len(argv) else None
            if _day(until) is None:
                raise SystemExit("--until %r is not a day: write it as YYYY-MM-DD" % until)
        a = sign_anchor(anchor_of(rows, at=as_of, until=until), load_priv(apath), load_priv(spath))
        problems = anchor_problems(rows, a, as_of=as_of)
        if problems:
            for p in problems:
                print("  BROKEN " + p)
            return 1
        io.open(ANCHOR, "w", encoding="utf-8", newline="\n").write(
            json.dumps(a, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
        print("anchored %d + %d line(s) until %s, signed by both keys: %s"
              % (a["roles"]["answering"]["count"], a["roles"]["standing"]["count"], a["until"], ANCHOR))
        return 0
    if "--show" in argv:
        s = summary(rows, as_of)
        print(json.dumps(s, ensure_ascii=False, indent=1, sort_keys=True))
        return 0
    bad = chain_problems(rows, as_of=as_of)
    anchor = load_anchor()
    bad += anchor_problems(rows, anchor, as_of=as_of)
    for b in bad:
        print("  BROKEN " + b)
    s = summary(rows, as_of)
    if anchor:
        print("%d problem(s); %d line(s), keys split: %s, holders split: %s, speaking on %s; anchored %s "
              "until %s at %d + %d line(s)"
              % (len(bad), s["lines"], s["keys_split"], s["holders_split"], as_of or today(),
                 anchor.get("at"), anchor.get("until"), (anchor.get("roles") or {}).get("answering", {}).get("count") or 0,
                 (anchor.get("roles") or {}).get("standing", {}).get("count") or 0))
    else:
        print("%d problem(s); %d line(s), keys split: %s, holders split: %s, speaking on %s; no anchor"
              % (len(bad), s["lines"], s["keys_split"], s["holders_split"], as_of or today()))
    return 1 if bad else 0


if __name__ == "__main__":
    import sys
    sys.exit(main(sys.argv[1:]))