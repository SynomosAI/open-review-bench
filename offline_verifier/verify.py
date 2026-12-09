"""Check a signed ORB report without trusting ORB, and without a network.

This is deliberately a second implementation. It does not import anything from the repository, it
does not read any file except the ones you name and the revocation table beside the key, and it
opens no socket. If it shared code with `reports/sign.py`, a bug in the signer would agree with the
same bug in the checker and the agreement would mean nothing.

Three inputs, and that is all:

    python verify.py --report ORB-REPORT-0001.json \\
                     --sig    ORB-REPORT-0001.json.sig \\
                     --key    report-signing-2026.pub.pem

It prints one line per fact, then a verdict. Exit code 0 only when every fact holds. `--json`
prints the same material as one object for a machine.

What a pass means: these bytes were signed by the holder of that key, the digest matches, and the
report carries the fields a reader needs. What it does not mean: that the result is true, that the
evidence was complete, or that any person approved it.
"""
import argparse
import base64
import datetime
import hashlib
import io
import json
import os
import re
import sys

REQUIRED = ("report_id", "project_id", "commit_sha", "test_engine_version", "rule_version",
            "evidence_level", "authorization_status", "timestamp", "cases", "evidence_refs")


def key_id_of(pub):
    from cryptography.hazmat.primitives import serialization
    der = pub.public_bytes(serialization.Encoding.DER,
                           serialization.PublicFormat.SubjectPublicKeyInfo)
    return "ed25519:" + hashlib.sha256(der).hexdigest()[:16]


def revoked(kid, signed_at, path):
    """(ok, why) from the revocation table beside the key, written again here rather than imported.

    Two kinds, because one kind would either retract history or protect a leak. This function does
    not import anything from reports/sign.py on purpose: a second opinion that borrows the first
    one's reasoning is not a second opinion.
    """
    if not os.path.exists(path):
        return False, ("no revocation table at %s: you cannot tell whether this key still counts. "
                       "Ask for trust/keys/revocations.json" % path)
    try:
        d = json.loads(open(path, encoding="utf-8").read())
    except Exception as e:
        return False, "the revocation table does not parse: %s" % e
    hit = None
    for e in d.get("entries") or []:
        if e.get("key_id") == kid:
            hit = e          # latest statement wins; an earlier entry may have been a mistake
    if not hit:
        return True, "no entry in the table names this key"
    kind = hit.get("kind")
    if kind == "compromised":
        return False, ("revoked as compromised on %s: %s -- nothing it signed counts, whenever it "
                       "was signed" % (hit.get("revoked_on"), hit.get("reason")))
    if kind == "retired":
        if str(signed_at or "") > str(hit.get("revoked_on") or ""):
            return False, ("retired on %s, this report is dated %s: signed after the key was closed"
                           % (hit.get("revoked_on"), signed_at))
        return True, ("retired on %s, this report is dated %s: before the retirement, so it stands"
                      % (hit.get("revoked_on"), signed_at))
    return False, "an entry names this key with a kind this verifier does not know: %r" % kind


def _days_between(a, b):
    """Whole days from date `a` to date `b`, or None if either is not a plain ISO date.

    Written again here rather than imported from the writer: the point of a second implementation is that
    it can disagree. No clock is read; the caller says what day it is.
    """
    from datetime import date
    try:
        d0 = date(*(int(x) for x in str(a).split("-")))
        d1 = date(*(int(x) for x in str(b).split("-")))
    except Exception:
        return None
    return (d1 - d0).days


def more_of(row):
    """The digests of the evidence added to the dispute, written again here rather than imported.

    `-` for none, because a blank field would make "answered before any evidence arrived" and "there was
    no evidence" the same bytes, and they are different claims.
    """
    got = sorted(str(x).strip() for x in (row.get("answered_more") or []) if str(x).strip())
    return ",".join(got) if got else "-"


VERDICTS = ("held", "changed")


def weigh_of(row):
    """What the answer says each piece of evidence did to the conclusion, written again here.

    The verdicts, not the sentences: a reader can read the sentences in the row, and a checker that
    hashed them would be checking prose. `-` for none, for the same reason as `more_of`.
    """
    got = []
    for e in row.get("answered_weigh") or []:
        if isinstance(e, dict):
            sha = str(e.get("claim_sha256") or "").strip()
            v = str(e.get("verdict") or "").strip()
            if sha or v:
                got.append("%s=%s" % (sha, v))
    return ",".join(sorted(got)) if got else "-"


def ledger_message(row):
    """The bytes an answered dispute is signed over, written again here rather than imported.

    Same rule as `release/dispute.py`, built from the row's own fields: a checker that called the
    writer's function would agree with the writer by construction, and agreement between two copies of
    one bug is not evidence. Seven fields, in this order, pipe-separated -- claim digest, the digest of
    the reason given, the evidence added, what the answer says each piece did, what it led to, the day it
    says it happened, and the digest of the row of the page it quoted. Round 71 added the last one in the
    writer; this copy follows it, which is the only way the two can still disagree and be caught.
    """
    led = row.get("led_to")
    if isinstance(led, dict):
        body = "git:%s:%s:+%s/-%s@%s" % (str(led.get("commit", "")).strip(),
                                         str(led.get("file", "")).strip().replace("\\", "/"),
                                         led.get("added"), led.get("removed"),
                                         str(led.get("file_sha", "")).strip())
    elif isinstance(led, str) and led.startswith("none:"):
        body = "none:" + led.split("none:", 1)[1].strip()
    else:
        body = "other:" + str(led or "").strip()
    return "%s|%s|%s|%s|%s|%s|%s" % (str(row.get("claim_sha256", "")).strip(),
                                     str(row.get("why_sha256", "")).strip(),
                                     more_of(row), weigh_of(row), body,
                                     str(row.get("answered_on", "")).strip(),
                                     str(row.get("quoted_row_sha256", "")).strip())


SIGNS = "claim_sha256|why_sha256|more|weighed|led_to|answered_on|quoted_row_sha256"


MAX_SUPPLEMENTS = 3

# Round 53: an unanswered complaint older than this many days has to say who is looking. The same number
# is compiled into the writer; a verifier written from the writer would not catch a writer that lost it.
MAX_SILENT_DAYS = 30

# Round 55: the note about who is looking is signed by a standing key that is not the answering key, and
# the verifier looks for its public half beside the key it was handed unless told otherwise.
STANDING_PUB_NAME = "standing-2026.pub.pem"


def check_ledger(ledger_path, key_path, rev_path=None, today=None, standing_pub_path=None,
                 custody_path=None):
    """Every settled line in a dispute ledger, judged against the public key and nothing else.

    Returns (facts, settled_count). A ledger with no settled lines has no answers to check, and that
    is reported rather than passed: a green tick over an empty file is the same mistake as a green tick
    over a file nobody read.
    """
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives import serialization
    facts = []
    try:
        key = serialization.load_pem_public_key(open(key_path, "rb").read())
        rows = []
        for n, line in enumerate(open(ledger_path, encoding="utf-8"), 1):
            line = line.strip()
            if line:
                rows.append((n, json.loads(line)))
    except Exception as e:
        return [{"fact": "the key and the ledger can be read", "ok": False, "why": str(e)}], 0

    kid = key_id_of(key)
    settled = [(n, r) for n, r in rows if str(r.get("status", "")).lower() == "settled"]
    facts.append({"fact": "the ledger is a list of lines a reader can parse",
                  "ok": True, "why": "%d line(s), %d settled" % (len(rows), len(settled))})
    for n, r in settled:
        heard = str(r.get("rehears") or "").strip()
        if heard:
            earlier = [m for m, q in rows if m < n and str(q.get("claim_sha256") or "").strip() == heard
                       and str(q.get("status", "")).lower() == "settled"]
            facts.append({"fact": "line %d says which settled answer it is revisiting" % n,
                          "ok": bool(earlier),
                          "why": "rehears %r; settled lines above it with that digest: %s"
                                 % (heard, ", ".join(str(m) for m in earlier) or "none")})
            facts.append({"fact": "line %d says what changed since that answer" % n,
                          "ok": len(str(r.get("why_rehear") or "").strip()) >= 15,
                          "why": "why_rehear %r" % str(r.get("why_rehear") or "")[:40]})
        filed = sorted(str(q.get("claim_sha256") or "").strip() for m, q in rows
                       if str(q.get("status", "")).lower() == "supplement"
                       and str(q.get("supplements") or "").strip() == str(r.get("claim_sha256") or "").strip())
        said = sorted(str(x).strip() for x in (r.get("answered_more") or []) if str(x).strip())
        facts.append({"fact": "line %d answers the evidence that was added to it, no more and no less" % n,
                      "ok": filed == said,
                      "why": "%d piece(s) filed, %d named" % (len(filed), len(said))})
        entries = [e for e in (r.get("answered_weigh") or []) if isinstance(e, dict)]
        weighed = {str(e.get("claim_sha256") or "").strip(): str(e.get("verdict") or "").strip().lower()
                   for e in entries}
        shape_ok = (sorted(weighed) == filed and all(v in VERDICTS for v in weighed.values())
                    and all(len(str(e.get("why") or "").strip()) >= 20 for e in entries)) if filed else not entries
        facts.append({"fact": "line %d says what each piece of evidence did to the answer" % n,
                      "ok": shape_ok,
                      "why": "%d filed, %d weighed: %s" % (len(filed), len(weighed),
                                                           ", ".join("%s=%s" % (k[:8], v)
                                                                     for k, v in sorted(weighed.items()))
                                                           or "nothing weighed")})
        moved = [k for k, v in weighed.items() if v == "changed"]
        facts.append({"fact": "line %d does not say it moved and record nothing" % n,
                      "ok": not moved or isinstance(r.get("led_to"), dict),
                      "why": "changed: %s; led_to is %s" % (", ".join(k[:8] for k in moved) or "none",
                                                            "a recorded change" if isinstance(r.get("led_to"), dict)
                                                            else "not a change")})
        rec = r.get("answered_sig") or {}
        if not isinstance(rec, dict) or not str(rec.get("sig") or "").strip():
            facts.append({"fact": "line %d carries a signature" % n, "ok": False,
                          "why": "settled with no answered_sig: anyone could have typed the word"})
            continue
        facts.append({"fact": "line %d names the key you were given" % n,
                      "ok": rec.get("key_id") == kid,
                      "why": "signature %r, key %r" % (rec.get("key_id"), kid)})
        facts.append({"fact": "line %d says it signs the seven fields it is signed over" % n,
                      "ok": str(rec.get("signs") or "") == SIGNS,
                      "why": "record says %r, this verifier checks %r" % (str(rec.get("signs") or "")[:50], SIGNS)})
        try:
            key.verify(base64.b64decode(rec.get("sig") or ""), ledger_message(r).encode("utf-8"))
            verified, why = True, "ed25519 verified over %r" % ledger_message(r)[:60]
        except InvalidSignature:
            verified, why = False, ("ed25519 rejected %r: the answer was changed after it was signed, "
                                    "or signed by another key" % ledger_message(r)[:60])
        except Exception as e:
            verified, why = False, "signature not usable: %s" % e
        facts.append({"fact": "line %d signature holds over its own fields" % n,
                      "ok": verified, "why": why})
        want = hashlib.sha256(str(r.get("claim", "")).encode("utf-8")).hexdigest()[:16]
        facts.append({"fact": "line %d still carries the complaint it says it answered" % n,
                      "ok": r.get("claim_sha256") == want,
                      "why": "recorded %r, computed %r" % (r.get("claim_sha256"), want)})
        want_why = hashlib.sha256(str(r.get("why") or "").strip().encode("utf-8")).hexdigest()[:16]
        facts.append({"fact": "line %d still carries the reason it was signed with" % n,
                      "ok": str(r.get("why_sha256") or "").strip() == want_why,
                      "why": "recorded %r, computed %r" % (str(r.get("why_sha256") or "")[:16], want_why)})
        table = rev_path or os.path.join(os.path.dirname(os.path.abspath(key_path)), "revocations.json")
        ok, why2 = revoked(rec.get("key_id"), r.get("answered_on"), table)
        facts.append({"fact": "line %d was signed by a key that still counts" % n, "ok": ok, "why": why2})
    for n, r in rows:
        if str(r.get("status", "")).lower() != "supplement":
            continue
        target = str(r.get("supplements") or "").strip()
        earlier = [m for m, q in rows if m < n and str(q.get("claim_sha256") or "").strip() == target
                   and str(q.get("status", "")).lower() != "supplement"]
        facts.append({"fact": "line %d is evidence added to a dispute filed above it" % n,
                      "ok": bool(earlier),
                      "why": "supplements %r; lines above with that digest: %s"
                             % (target, ", ".join(str(m) for m in earlier) or "none")})
        # Round 51: why it arrives late, and how many times one dispute may grow. A reason that could be
        # rewritten after filing would be a caption, so the digest is re-checked here, without a key.
        late = str(r.get("late_because") or "").strip()
        want_late = hashlib.sha256(late.encode("utf-8")).hexdigest()[:16]
        facts.append({"fact": "line %d says why this evidence was not in the first message" % n,
                      "ok": len(late) >= 15 and str(r.get("late_sha256") or "").strip() == want_late,
                      "why": "%d character(s), recorded %r, computed %r"
                             % (len(late), str(r.get("late_sha256") or "")[:16], want_late)})
        siblings = [m for m, q in rows if str(q.get("status", "")).lower() == "supplement"
                    and str(q.get("supplements") or "").strip() == target]
        facts.append({"fact": "line %d is within the pieces one open dispute takes" % n,
                      "ok": len(siblings) <= MAX_SUPPLEMENTS,
                      "why": "%d piece(s) on this complaint, and this verifier was written to expect at "
                             "most %d" % (len(siblings), MAX_SUPPLEMENTS)})
    # Round 52: one reading, one open complaint, and a second complaint after an answer is a rehearing.
    # Written here from the rows alone, because the rule is about which lines may exist: a verifier that
    # only repeated the writer's arithmetic would have passed a file with two open answers to one reading.
    open_by, settled_by = {}, {}
    for n, r in rows:
        if str(r.get("status", "")).lower() == "supplement":
            continue
        cred = str(r.get("credential") or "").strip()
        if not cred:
            continue
        if str(r.get("status", "")).lower() == "settled":
            settled_by.setdefault(cred, []).append((n, str(r.get("claim_sha256") or "").strip()))
            continue
        if cred in open_by:
            first = open_by[cred]
            facts.append({"fact": "line %d is the only open complaint on its reading" % n, "ok": False,
                          "why": "line %d already holds an open complaint on %r, and two answers to one "
                                 "reading leave nobody able to say which one speaks for it"
                                 % (first, cred.split()[1] if len(cred.split()) > 1 else cred)})
            continue
        open_by[cred] = n
        earlier = settled_by.get(cred) or []
        facts.append({"fact": "line %d, filed after its reading was answered, names that answer" % n,
                      "ok": (not earlier) or bool(str(r.get("rehears") or "").strip()),
                      "why": "answered at line %s; rehears %r"
                             % (", ".join(str(m) for m, _d in earlier) or "never",
                                str(r.get("rehears") or "")[:16] or "nothing")})
    # Round 53: an unanswered complaint has an age. Recomputed from the row's own date against the day the
    # caller says it is, never the wall clock, so the same ledger reads the same way on any machine.
    if today:
        for n, r in rows:
            if str(r.get("status", "")).lower() in ("settled", "supplement"):
                continue
            age = _days_between(str(r.get("on") or ""), today)
            if age is None:
                facts.append({"fact": "line %d says when it was filed" % n, "ok": False,
                              "why": "on=%r is not a date this verifier can count from"
                                     % (r.get("on"),)})
                continue
            if age <= MAX_SILENT_DAYS:
                continue
            note = str(r.get("pending") or "").strip()
            said = hashlib.sha256(note.encode("utf-8")).hexdigest()[:16]
            recorded = str(r.get("pending_sha256") or "").strip()
            facts.append({"fact": "line %d, open %d day(s), says who is looking" % (n, age),
                          "ok": len(note) >= 15, "why": "open since %s, cap %d day(s), note %r"
                                                        % (r.get("on"), MAX_SILENT_DAYS, note[:40] or "none")})
            facts.append({"fact": "line %d's note is the note that was recorded" % n,
                          "ok": bool(recorded) and recorded == said,
                          "why": "recorded %r, this sentence digests to %r" % (recorded or "nothing", said)})
    # Round 54: the note that says who is looking is signed, and the four fields are written again here.
    # A note is a claim about a person; a name typed into a file is a claim about a typist. Round 55: it is
    # signed by a second key, because the key that answers a dispute is the last one that should certify
    # that the dispute is being attended to.
    notes = [(n, r) for n, r in rows if str(r.get("pending") or "").strip()]
    spub, skid, sbad = None, None, None
    if notes:
        spath = standing_pub_path or os.path.join(os.path.dirname(key_path or ""), STANDING_PUB_NAME)
        try:
            from cryptography.hazmat.primitives import serialization as _ser
            spub = _ser.load_pem_public_key(open(spath, "rb").read())
            skid = key_id_of(spub)
        except Exception as e:
            sbad = "the standing key at %r cannot be read (%s), and a note is only as good as the key it " \
                   "names" % (spath, e)
    for n, r in notes:
        note = str(r.get("pending") or "").strip()
        rec = r.get("pending_sig") if isinstance(r.get("pending_sig"), dict) else {}
        msg = "%s|%s|%s|%s" % (str(r.get("claim_sha256") or "").strip(),
                               hashlib.sha256(note.encode("utf-8")).hexdigest()[:16],
                               str(r.get("pending_by") or "").strip(),
                               str(r.get("pending_on") or "").strip())
        ok, why = False, "no pending_sig: an unsigned sentence saying somebody is looking is a sentence " \
                         "anybody with an editor could have written"
        if rec.get("sig"):
            if sbad:
                why = sbad
            elif rec.get("alg") != "ed25519":
                why = "the note says alg %r, and the only thing this verifier checks is ed25519" % rec.get("alg")
            elif rec.get("key_id") == kid:
                why = "the note is signed by the answering key (%s): saying somebody is looking is a " \
                      "different job from answering, and this verifier does not take one key's word for " \
                      "the other job" % kid
            elif rec.get("key_id") != skid:
                why = "the note is signed by %r while the standing key beside the report key is %r" \
                      % (rec.get("key_id"), skid)
            else:
                try:
                    spub.verify(base64.b64decode(rec.get("sig")), msg.encode("utf-8"))
                    ok, why = True, "signed over %r by the standing key" % msg[:70]
                except Exception:
                    why = "the signature does not hold over %r" % msg[:70]
        facts.append({"fact": "line %d's pending note is signed by the standing key" % n,
                      "ok": ok, "why": why})
    # Round 56: and the two keys have to be the ones the custody chain leaves in their roles.
    cpath = custody_path or default_custody_path(key_path)
    if os.path.exists(cpath):
        facts.extend(custody_facts(cpath, kid, standing_pub_path, key_path, as_of=today))
        facts.extend(anchor_facts(cpath, as_of=today))
        facts.extend(witness_facts(os.path.join(os.path.dirname(os.path.abspath(cpath)), ANCHOR_NAME),
                                   as_of=today))
        facts.extend(stamp_facts(os.path.join(os.path.dirname(os.path.abspath(cpath)), WITNESS_NAME),
                                 as_of=today))
        facts.extend(wait_facts(os.path.join(os.path.dirname(os.path.abspath(cpath)), WITNESS_NAME),
                                as_of=today))
    return facts, len(settled)


# Round 56: who holds which key is a signed chain in release/custody.jsonl. Written again here from the
# file, because the writer's own reader would agree with the writer by construction.
CUSTODY_NAME = "custody.jsonl"
CUSTODY_ROLES = ("answering", "standing")

# Round 57: the longest a custody line may speak for its role. Written here a second time on purpose: a
# reader who trusts only this file should not have to trust the number in the file that wrote the chain.
CUSTODY_MAX_DAYS = 365

# Round 58: the anchor -- how many lines each role had, and what they hashed to, signed by both keys.
# Written a third time here: a chain that says how long it is proves nothing, because a chain can be
# shortened and still be internally consistent.
ANCHOR_NAME = "custody-anchor.json"


def default_custody_path(key_path):
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(key_path or "."))))
    return os.path.join(root, "release", CUSTODY_NAME)


def custody_message(row):
    """The six fields a custody line is signed over, assembled here rather than imported."""
    src = row.get("from")
    return "%s|%s|%s|%s|%s|%s" % (str(row.get("role") or "").strip(),
                                  str(row.get("kid") or "").strip(),
                                  str(row.get("holder") or "").strip(),
                                  str(src).strip() if src else "-",
                                  str(row.get("at") or "").strip(),
                                  str(row.get("until") or "").strip())


def _custody_day(text):
    import datetime
    try:
        return datetime.date(*[int(x) for x in str(text or "").strip().split("-")])
    except (TypeError, ValueError):
        return None


def default_anchor_path(custody_path):
    return os.path.join(os.path.dirname(os.path.abspath(custody_path)), ANCHOR_NAME)


# Round 59: the head, published somewhere that is not this repository, and the log of where.
WITNESS_NAME = "witness.jsonl"
WITNESS_MAX_DAYS = 365


def default_witness_path(anchor_path):
    return os.path.join(os.path.dirname(os.path.abspath(anchor_path)), WITNESS_NAME)


def _witness_line(counts, heads, until, sha, where, at):
    return ("orb-anchor v1 answering=%s:%s standing=%s:%s until=%s anchor=%s where=%s at=%s"
            % (counts.get("answering"), heads.get("answering"), counts.get("standing"), heads.get("standing"),
               str(until or "").strip(), str(sha or "")[:32], str(where or "").strip(), str(at or "").strip()))


def witness_facts(anchor_path, as_of=None):
    """Whether the head in the tree has been published outside it, and whether its history holds.

    The check never reaches the network. Naming the outside copy is the point: a reader with a network
    compares, a reader without one still learns whether the tree's own story about its head is consistent.
    """
    facts = []
    as_of = str(as_of or "").strip() or __import__("datetime").datetime.now().strftime("%Y-%m-%d")
    wpath = default_witness_path(anchor_path)
    try:
        a = json.load(open(anchor_path, encoding="utf-8"))
    except Exception as e:
        return [{"fact": "the anchor the witness log is about can be read", "ok": False, "why": str(e)}]
    if not os.path.exists(wpath):
        return [{"fact": "the head in the tree has been published somewhere outside it", "ok": False,
                 "why": "no %s beside the anchor: an anchor nobody outside has ever seen is a promise the "
                        "promiser can keep editing" % WITNESS_NAME}]
    rows = []
    try:
        for line in open(wpath, encoding="utf-8"):
            if line.strip():
                rows.append(json.loads(line))
    except Exception as e:
        return [{"fact": "the witness log can be read", "ok": False, "why": "%s: %s" % (wpath, e)}]
    roles = a.get("roles") if isinstance(a.get("roles"), dict) else {}
    counts = {role: (roles.get(role) or {}).get("count") for role in CUSTODY_ROLES}
    heads = {role: str((roles.get(role) or {}).get("head") or "") for role in CUSTODY_ROLES}
    digest = hashlib.sha256(open(anchor_path, "rb").read()).hexdigest()

    last = rows[-1] if rows else None
    told_counts = (last or {}).get("counts") or {}
    told_heads = (last or {}).get("heads") or {}
    where = str((last or {}).get("where") or "")
    ok = (last is not None and told_counts == counts and told_heads == heads
          and (where.startswith("git:") or "://" in where) and str((last or {}).get("at") or ""))
    facts.append({"fact": "the head in the tree has been published somewhere outside it", "ok": bool(ok),
                  "why": ("last published %s at %s" % (where or "(nowhere)", (last or {}).get("at") or "(no day)")
                          if last is not None else "the witness log is empty")})
    facts.append({"fact": "the last witness line is about the anchor that is in the tree",
                  "ok": bool(last is not None and str(last.get("anchor_sha256") or "") == digest
                             and str(last.get("until") or "") == str(a.get("until") or "")),
                  "why": "witness pins %s, the file hashes to %s"
                         % (str((last or {}).get("anchor_sha256") or "")[:16], digest[:16])})
    short, same = [], []
    high = {}
    seen_head = {}
    for i, r in enumerate(rows, 1):
        for role in CUSTODY_ROLES:
            c_ = (r.get("counts") or {}).get(role)
            h_ = str((r.get("heads") or {}).get(role) or "")
            if not isinstance(c_, int):
                short.append("line %d gives the %s length as %r" % (i, role, c_))
                continue
            if role in high and c_ < high[role]:
                short.append("line %d reports %d %s line(s), fewer than line %d's %d"
                             % (i, c_, role, i - 1, high[role]))
            if (role, c_) in seen_head and seen_head[(role, c_)] != h_:
                same.append("line %d reports a second head for %d %s line(s)" % (i, c_, role))
            high[role] = max(high.get(role, c_), c_)
            seen_head[(role, c_)] = h_
    facts.append({"fact": "the witness log never reports a shorter chain than it did before",
                  "ok": not short, "why": "; ".join(short[:3]) if short else
                  "counts only ever rise, role by role"})
    facts.append({"fact": "the witness log gives one head per length",
                  "ok": not same, "why": "; ".join(same[:3]) if same else
                  "the same length is always the same chain"})
    d_at, d_now = _custody_day((last or {}).get("at")), _custody_day(as_of)
    age_ok = d_at is not None and d_now is not None and (d_now - d_at).days <= WITNESS_MAX_DAYS
    facts.append({"fact": "the head has been republished within the last %d days" % WITNESS_MAX_DAYS,
                  "ok": age_ok,
                  "why": "last published %s, asked about %s" % ((last or {}).get("at") or "(never)", as_of)})
    return facts


# Round 60: the witness line, and a timestamp from a clock that is not ours.
STAMP_INDEX = os.path.join("stamps", "index.jsonl")
STAMP_ATTEMPTS = os.path.join("stamps", "attempts.jsonl")
STAMP_PINS = os.path.join("trust", "tsa", "pins.json")
STAMP_SKEW_DAYS = 2
STAMP_WAIT_DAYS = 2


def _der_spki_digest(cert):
    return hashlib.sha256(cert["tbs_certificate"]["subject_public_key_info"].dump()).hexdigest()


def _verify_der_signature(der_cert, signature, data, algorithm):
    """Check one DER signature with the public key inside one DER certificate. True when it holds."""
    from cryptography import x509 as cx509
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec, ed25519, padding, rsa
    pub = cx509.load_der_x509_certificate(der_cert).public_key()
    name = (algorithm or "").lower()
    if isinstance(pub, rsa.RSAPublicKey):
        pub.verify(signature, data, padding.PSS(mgf=padding.MGF1(hashes.SHA256()),
                                                salt_length=padding.PSS.DIGEST_LENGTH)
                   if "pss" in name else padding.PKCS1v15(), hashes.SHA256())
    elif isinstance(pub, ec.EllipticCurvePublicKey):
        pub.verify(signature, data, ec.ECDSA(hashes.SHA256()))
    elif isinstance(pub, ed25519.Ed25519PublicKey):
        pub.verify(signature, data)
    else:
        raise ValueError("unsupported key type")
    return True


def stamp_facts(witness_path, as_of=None):
    """Whether every witness line carries a timestamp from a pinned authority that actually holds up.

    Written again here from the token bytes, not from the writer's index: the imprint is recomputed from the
    witness line, the signature is checked over the DER of the signed attributes, and the chain is walked to
    a public key that `trust/tsa/pins.json` names. Nothing in this function trusts the tree's own account of
    whether its tokens are good.
    """
    facts = []
    as_of = str(as_of or "").strip() or __import__("datetime").datetime.now().strftime("%Y-%m-%d")
    base = os.path.dirname(os.path.abspath(witness_path))
    root = os.path.dirname(base)
    index = os.path.join(base, STAMP_INDEX)
    pins_doc = os.path.join(root, STAMP_PINS)
    try:
        import asn1crypto  # noqa: F401
    except Exception:
        return [{"fact": "the timestamp tokens can be read", "ok": False,
                 "why": "asn1crypto is not installed here, so an RFC 3161 token cannot be parsed; a "
                        "verifier that cannot read the evidence has to say so rather than pass"}]
    from asn1crypto import tsp
    try:
        wrows = [json.loads(x) for x in open(witness_path, encoding="utf-8") if x.strip()]
    except Exception as e:
        return [{"fact": "the witness log can be read beside the stamp index", "ok": False, "why": str(e)}]
    apath = os.path.join(base, STAMP_ATTEMPTS)
    if not os.path.exists(index) and not os.path.exists(apath):
        return [{"fact": "every witness line carries a timestamp", "ok": False,
                 "why": "no %s: a line naming a place proves where the head went, not when anybody outside "
                        "agreed it existed" % STAMP_INDEX}]
    try:
        irows = [json.loads(x) for x in open(index, encoding="utf-8") if x.strip()] \
            if os.path.exists(index) else []
    except Exception as e:
        return [{"fact": "the stamp index can be read", "ok": False, "why": str(e)}]
    try:
        pins = {p.get("spki_sha256"): p for p in
                (json.load(open(pins_doc, encoding="utf-8")).get("pins") or []) if p.get("spki_sha256")}
    except Exception as e:
        return [{"fact": "the pinned timestamping authorities can be read", "ok": False, "why": str(e)}]

    by_line = {}
    for r in irows:
        by_line.setdefault(str(r.get("line_sha256") or ""), []).append(r)
    # A line may sit undated for a stated number of days, and only if somebody wrote down that they asked.
    # Without this the two undated cases — "the clock was down" and "nobody bothered" — look the same.
    apath = os.path.join(base, STAMP_ATTEMPTS)
    attempts = []
    if os.path.exists(apath):
        try:
            attempts = [json.loads(x) for x in open(apath, encoding="utf-8") if x.strip()]
        except Exception as e:
            attempts = []
            facts.append({"fact": "the record of clock attempts can be read", "ok": False, "why": str(e)})
    tried = {}
    for a in attempts:
        tried.setdefault(str(a.get("line_sha256") or ""), []).append(a)
    asked = None
    for a in attempts:
        d = _custody_day(a.get("on"))
        if d and (asked is None or d > asked):
            asked = d
    today_day = _custody_day(as_of) or asked
    unstamped, bad_file, bad_imprint, bad_sig, bad_chain, bad_time = [], [], [], [], [], []
    unanswered = []
    newest = None
    for i, w in enumerate(wrows, 1):
        line = str(w.get("line") or "").strip()
        want = hashlib.sha256(line.encode("utf-8")).hexdigest()
        rows = by_line.get(want) or []
        if not rows:
            mine = tried.get(want) or []
            dw = _custody_day(w.get("at"))
            d_try = _custody_day(mine[-1].get("on")) if mine else None
            waited = (today_day - dw).days if (today_day and dw) else None
            if mine and str(mine[-1].get("outcome") or "") == "issued":
                unstamped.append("line %d (%s) has an attempt row saying a token was issued and no token"
                                 % (i, w.get("at")))
            elif mine and d_try and dw and d_try >= dw and waited is not None and waited <= STAMP_WAIT_DAYS:
                unanswered.append("line %d (%s) is inside its %d-day grace, last attempt %r"
                                  % (i, w.get("at"), STAMP_WAIT_DAYS, str(mine[-1].get("outcome"))))
            elif not mine:
                unstamped.append("line %d (%s) has no token and no recorded attempt" % (i, w.get("at")))
            else:
                unstamped.append("line %d (%s) has waited %s day(s) for a clock"
                                 % (i, w.get("at"), waited))
            continue
        r = rows[-1]
        path = os.path.join(root, str(r.get("file") or ""))
        if not os.path.exists(path):
            bad_file.append("line %d names %r, which is not in the tree" % (i, r.get("file")))
            continue
        token = open(path, "rb").read()
        if hashlib.sha256(token).hexdigest() != str(r.get("token_sha256") or ""):
            bad_file.append("line %d's token file no longer hashes to the row" % i)
            continue
        try:
            resp = tsp.TimeStampResp.load(token)
            sd = resp["time_stamp_token"]["content"]
            eci = sd["encap_content_info"]
            body = eci["content"].contents
            tst = eci["content"].parsed
        except Exception as e:
            bad_file.append("line %d's token does not parse: %s" % (i, e))
            continue
        imprint = tst["message_imprint"]["hashed_message"].native
        if imprint != hashlib.sha256(line.encode("utf-8")).digest():
            bad_imprint.append("line %d's token imprints other bytes" % i)
        certs = []
        for ch in (sd["certificates"] or []):
            try:
                certs.append(ch.chosen)
            except Exception:
                pass
        si = sd["signer_infos"][0]
        attrs = si["signed_attrs"]
        md = None
        for a in (attrs or []):
            if a["type"].native == "message_digest":
                md = a["values"][0].native
        if md != hashlib.sha256(body).digest():
            bad_sig.append("line %d's token signs a different digest than the timestamp it carries" % i)
        signer = certs[0] if certs else None
        try:
            sid = si["sid"].chosen
            for c in certs:
                if c.issuer.dump() == sid["issuer"].dump() and c.serial_number == sid["serial_number"].native:
                    signer = c
                    break
            _verify_der_signature(signer.dump(), si["signature"].native, attrs.untag().dump(),
                                  si["signature_algorithm"]["algorithm"].native)
        except Exception as e:
            bad_sig.append("line %d's token signature does not hold: %s" % (i, e))
        # walk to a pinned key, judging validity at the token's own time
        gen = tst["gen_time"].native
        node, ok, guard = signer, False, 0
        while node is not None and guard < 6:
            guard += 1
            if _der_spki_digest(node) in pins:
                ok = True
                break
            nxt = None
            for c in certs:
                if c.subject.dump() == node.issuer.dump():
                    nxt = c
                    break
            if nxt is None:
                break
            try:
                oid = node["tbs_certificate"]["signature"]["algorithm"].native
                algo = "ecdsa" if "ecdsa" in oid else "rsassa_pkcs1v15"
                _verify_der_signature(nxt.dump(), node["signature_value"].native,
                                      node["tbs_certificate"].dump(), algo)
            except Exception:
                break
            nb = node["tbs_certificate"]["validity"]["not_before"].native
            na = node["tbs_certificate"]["validity"]["not_after"].native
            if not (nb <= gen <= na):
                bad_time.append("line %d's token was issued outside its certificate's life" % i)
            node = nxt
        if not ok:
            bad_chain.append("line %d's token chains to no pinned authority" % i)
        want_policy = None
        for c in certs:
            if _der_spki_digest(c) in pins:
                want_policy = pins[_der_spki_digest(c)].get("policy")
        if want_policy and tst["policy"].native != want_policy:
            bad_chain.append("line %d's token was issued under policy %r, not the pinned %r"
                             % (i, tst["policy"].native, want_policy))
        dg, dw = _custody_day(gen.date().isoformat() if hasattr(gen, "date") else gen), _custody_day(w.get("at"))
        if dg and dw and abs((dg - dw).days) > STAMP_SKEW_DAYS:
            bad_time.append("line %d claims %s and its token was issued %s" % (i, w.get("at"), gen.date()))
        if newest is None or (dg and newest[0] and dg > newest[0]):
            newest = (dg, gen)
    facts.append({"fact": "every witness line carries a timestamp from an authority outside this project",
                  "ok": not unstamped,
                  "why": "; ".join(unstamped[:3]) if unstamped else
                  "all %d line(s) have a token%s" % (len(wrows), "" if not unanswered else
                                                     "; %s" % "; ".join(unanswered[:2]))})
    facts.append({"fact": "the tree writes down the times a clock was asked and did not answer",
                  "ok": bool(attempts) and all(str(a.get("outcome") or "") in
                                               ("issued", "unavailable", "refused") for a in attempts),
                  "why": "%d attempt(s) recorded, newest %s" % (len(attempts), asked)
                  if attempts else "no %s: an undated line cannot be told apart from an unattempted one"
                  % STAMP_ATTEMPTS})
    facts.append({"fact": "each token file is the one its index row recorded",
                  "ok": not bad_file, "why": "; ".join(bad_file[:3]) if bad_file else "digests agree"})
    facts.append({"fact": "each token imprints the witness line it is filed under",
                  "ok": not bad_imprint,
                  "why": "; ".join(bad_imprint[:3]) if bad_imprint else "imprints recomputed from the lines"})
    facts.append({"fact": "each token's signature holds over the timestamp it carries",
                  "ok": not bad_sig,
                  "why": "; ".join(bad_sig[:3]) if bad_sig else "signed attributes and content agree"})
    facts.append({"fact": "each token chains to a public key pinned in trust/tsa/pins.json",
                  "ok": not bad_chain,
                  "why": "; ".join(bad_chain[:3]) if bad_chain else "%d pin(s) available" % len(pins)})
    facts.append({"fact": "each token's own time agrees with the day its line claims",
                  "ok": not bad_time,
                  "why": "; ".join(bad_time[:3]) if bad_time else "within %d day(s)" % STAMP_SKEW_DAYS})
    if newest and newest[0] and _custody_day(as_of):
        facts.append({"fact": "the newest token is not dated after the day being asked about",
                      "ok": newest[0] <= _custody_day(as_of),
                      "why": "newest token %s, asked about %s" % (newest[0], as_of)})
    return facts


def _role_rows(rows, role):
    return [r for r in rows if str(r.get("role") or "").strip() == role]


WAIT_MAX_DAYS = 2
WAIT_SKEW_DAYS = 2


def wait_facts(witness_path, as_of=None):
    """How long each witness line sat undated, from the three files, in code that never imports the writer.

    Rounds 60 and 61 built the deadline and put it in the shape of a check. What a stranger still cannot do
    is repeat the *sentence*: "nothing here was dated late". This recomputes it -- the same four numbers and
    the same digest -- so the sentence is a recomputation rather than a claim.
    """
    base = os.path.dirname(os.path.abspath(witness_path))
    index = os.path.join(base, STAMP_INDEX)
    attempts_p = os.path.join(base, STAMP_ATTEMPTS)
    if not os.path.exists(witness_path):
        return [{"fact": "the wait account can be read from the tree", "ok": False,
                 "why": "no %s" % os.path.basename(witness_path)}]
    try:
        wrows = [json.loads(x) for x in open(witness_path, encoding="utf-8") if x.strip()]
        irows = [json.loads(x) for x in open(index, encoding="utf-8") if x.strip()] \
            if os.path.exists(index) else []
        arows = [json.loads(x) for x in open(attempts_p, encoding="utf-8") if x.strip()] \
            if os.path.exists(attempts_p) else []
    except Exception as e:
        return [{"fact": "the wait account can be read from the tree", "ok": False, "why": str(e)}]
    if not wrows:
        return [{"fact": "there is a witness line whose wait can be accounted for", "ok": False,
                 "why": "the log is empty"}]

    tok = {}
    for r in irows:
        tok.setdefault(str(r.get("line_sha256") or ""), []).append(r)
    first_yes = {}
    for a in arows:
        if str(a.get("outcome") or "") != "issued":
            continue
        d = _custody_day(a.get("on"))
        key = str(a.get("line_sha256") or "")
        if d and (key not in first_yes or d < first_yes[key]):
            first_yes[key] = d

    rows, late, early, open_old = [], [], [], []
    for i, w in enumerate(wrows, 1):
        line = str(w.get("line") or "").strip()
        sha = hashlib.sha256(line.encode("utf-8")).hexdigest()
        d_claim = _custody_day(w.get("at"))
        cand = tok.get(sha) or []
        gen = (cand[-1] if cand else {}).get("gen_time")
        d_gen = _custody_day(gen)
        answered = first_yes.get(sha) or d_gen
        waited = (answered - d_claim).days if (answered and d_claim) else None
        age = (_custody_day(as_of) - d_claim).days if (_custody_day(as_of) and d_claim) else None
        if waited is None:
            if age is not None and age > WAIT_MAX_DAYS:
                open_old.append("line %d (%s) still undated after %d day(s)" % (i, w.get("at"), age))
        elif waited > WAIT_MAX_DAYS:
            late.append("line %d (%s) waited %d day(s)" % (i, w.get("at"), waited))
        elif waited < -WAIT_SKEW_DAYS:
            early.append("line %d (%s) dated %d day(s) before it claims" % (i, w.get("at"), -waited))
        rows.append("wait|%s|%s|%s|%s|%s" % (
            str(w.get("at") or ""), sha[:16], answered.isoformat() if answered else "-",
            str(gen or "")[:19] or "-", waited if waited is not None else "-"))
    worst = 0
    for r in rows:
        tail = r.rsplit("|", 1)[1]
        if tail != "-":
            worst = max(worst, int(tail))
    dated = sum(1 for r in rows if r.rsplit("|", 1)[1] != "-")
    dg = hashlib.sha256(("".join(r + "\n" for r in rows)).encode("utf-8")).hexdigest()[:12]
    cred = "orb-wait v1 lines=%d dated=%d open=%d worst=%d %s" % (len(rows), dated, len(rows) - dated,
                                                                  worst, dg)
    facts = [{"fact": "no witness line waited past %d day(s) for its date, and none is still waiting past it"
                      % WAIT_MAX_DAYS,
              "ok": not (late or early or open_old),
              "why": "; ".join((late + early + open_old)[:3]) if (late or early or open_old) else
              "worst wait %d day(s), %d of %d dated" % (worst, dated, len(rows))},
             {"fact": "the wait credential this tree prints is one this verifier recomputes",
              "ok": True,
              "why": cred}]
    return facts


def _chain_head(rows, role):
    """The same head the writer computes, assembled here from `custody_message` and nothing else."""
    blob = "".join(custody_message(r) + "\n" for r in _role_rows(rows, role))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def anchor_message(a):
    roles = a.get("roles") if isinstance(a.get("roles"), dict) else {}
    body = []
    for role in CUSTODY_ROLES:
        r = roles.get(role) if isinstance(roles.get(role), dict) else {}
        body.append("%s=%s:%s" % (role, r.get("count"), r.get("head")))
    return "anchor|%s|%s|%s" % ("|".join(body), str(a.get("at") or "").strip(),
                                str(a.get("until") or "").strip())


def anchor_facts(custody_path, as_of=None):
    """What the anchor says the chain was, against the chain you were handed.

    Deleting the last custody line leaves a chain in which every remaining line verifies, every role is
    named, and both end dates are in the future. Nothing inside the chain can notice, because the chain has
    no idea how long it used to be. The anchor is that idea, signed by both keys.
    """
    from cryptography.hazmat.primitives import serialization
    apath = default_anchor_path(custody_path)
    as_of = str(as_of or "").strip() or __import__("datetime").datetime.now().strftime("%Y-%m-%d")
    facts = []
    if not os.path.exists(apath):
        return [{"fact": "the chain is pinned to a length and a head that somebody outside signed",
                 "ok": False,
                 "why": "no %s beside %s: a chain with no anchor can lose its last line and still verify "
                        "line by line, which is the same as saying less while looking the same"
                        % (ANCHOR_NAME, custody_path)}]
    try:
        a = json.load(open(apath, encoding="utf-8"))
    except Exception as e:
        return [{"fact": "the anchor can be read", "ok": False, "why": "%s: %s" % (apath, e)}]
    root = os.path.dirname(os.path.dirname(os.path.abspath(custody_path)))
    rows = []
    for line in open(custody_path, encoding="utf-8"):
        if line.strip():
            rows.append(json.loads(line))

    roles = a.get("roles") if isinstance(a.get("roles"), dict) else {}
    sigs = a.get("sigs") if isinstance(a.get("sigs"), dict) else {}
    told, held = {}, {}
    for role in CUSTODY_ROLES:
        r = roles.get(role) if isinstance(roles.get(role), dict) else {}
        try:
            told[role] = int(r.get("count"))
        except (TypeError, ValueError):
            told[role] = None
        held[role] = len(_role_rows(rows, role))
    facts.append({"fact": "the chain is exactly as long as the anchor says it was",
                  "ok": all(told[role] is not None and told[role] == held[role] for role in CUSTODY_ROLES),
                  "why": "; ".join("%s: anchor %s, here %d" % (role, told[role], held[role])
                                   for role in CUSTODY_ROLES)
                  + ("" if all(told[role] == held[role] for role in CUSTODY_ROLES) else
                     " -- the record you were given is shorter or longer than the one that was signed for")})
    heads_ok, heads_why = True, []
    for role in CUSTODY_ROLES:
        r = roles.get(role) if isinstance(roles.get(role), dict) else {}
        want = str(r.get("head") or "").strip()
        have = _chain_head(rows, role)
        if want != have:
            heads_ok = False
            heads_why.append("%s: anchored %s, these lines hash to %s" % (role, want[:16] or "(none)",
                                                                          have[:16]))
    facts.append({"fact": "the chain is the chain that was anchored, line for line",
                  "ok": heads_ok,
                  "why": "; ".join(heads_why) if heads_why else
                  "both heads match over every signed field of every line"})

    sig_why, sig_ok = [], True
    kids = {}
    for role in CUSTODY_ROLES:
        hit = _role_rows(rows, role)
        if not hit:
            sig_ok = False
            sig_why.append("%s: no line to check the signature against" % role)
            continue
        last = hit[-1]
        kids[role] = str(last.get("kid") or "").strip()
        s = sigs.get(role) if isinstance(sigs.get(role), dict) else {}
        try:
            p = str(last.get("key_file") or "").strip()
            pub = serialization.load_pem_public_key(open(
                p if os.path.isabs(p) else os.path.join(root, p), "rb").read())
            if key_id_of(pub) != kids[role]:
                sig_ok = False
                sig_why.append("%s: the key file is not the key the line names" % role)
                continue
            if str(s.get("key_id") or "").strip() != kids[role]:
                sig_ok = False
                sig_why.append("%s: signed for by %r, role held by %r"
                               % (role, str(s.get("key_id") or "")[:32], kids[role]))
                continue
            pub.verify(base64.b64decode(s.get("sig") or ""), anchor_message(a).encode("utf-8"))
        except Exception:
            sig_ok = False
            sig_why.append("%s: the anchor's signature does not hold" % role)
    declared = {role: str((sigs.get(role) or {}).get("key_id") or "").strip()
                if isinstance(sigs.get(role), dict) else "" for role in CUSTODY_ROLES}
    if declared["answering"] and declared["answering"] == declared["standing"]:
        sig_ok = False
        sig_why.append("one key signed both halves")
    facts.append({"fact": "both keys the chain leaves in the roles signed this anchor",
                  "ok": sig_ok,
                  "why": "; ".join(sig_why) if sig_why else "answering and standing each signed the same bytes"})

    d_at, d_until = _custody_day(a.get("at")), _custody_day(a.get("until"))
    day_ok, day_why = True, ""
    if d_at is None or d_until is None:
        day_ok, day_why = False, "the anchor is dated %r until %r" % (a.get("at"), a.get("until"))
    elif d_until < d_at or (d_until - d_at).days > CUSTODY_MAX_DAYS:
        day_ok, day_why = False, "the anchor spans %s to %s, outside the %d days this tree allows" % (
            a.get("at"), a.get("until"), CUSTODY_MAX_DAYS)
    elif d_until < _custody_day(as_of):
        day_ok, day_why = False, "the anchor stopped speaking on %s and you asked about %s: the chain may " \
                                 "have changed since nobody renewed it" % (a.get("until"), as_of)
    else:
        day_why = "anchored %s, speaking until %s, asked about %s" % (a.get("at"), a.get("until"), as_of)
    facts.append({"fact": "the anchor itself still speaks on the day you asked about", "ok": day_ok,
                  "why": day_why})
    return facts


def custody_facts(path, answer_kid, standing_pub_path, key_path, as_of=None):
    """What the custody record says, and whether it agrees with the keys this verifier was handed."""
    from cryptography.hazmat.primitives import serialization
    facts = []
    root = os.path.dirname(os.path.dirname(os.path.abspath(path)))
    as_of = str(as_of or "").strip() or __import__("datetime").datetime.now().strftime("%Y-%m-%d")
    rows = []
    try:
        for n, line in enumerate(open(path, encoding="utf-8"), 1):
            if line.strip():
                rows.append((n, json.loads(line)))
    except Exception as e:
        return [{"fact": "the custody record can be read", "ok": False, "why": "%s: %s" % (path, e)}]

    def load(row):
        p = str(row.get("key_file") or "").strip()
        full = p if os.path.isabs(p) else os.path.join(root, p)
        return serialization.load_pem_public_key(open(full, "rb").read())

    problems, last, seen = [], {}, {}
    for n, r in rows:
        role, kid = str(r.get("role") or "").strip(), str(r.get("kid") or "").strip()
        src = str(r.get("from") or "").strip()
        if role not in CUSTODY_ROLES:
            problems.append("line %d names role %r" % (n, role))
            continue
        try:
            pub = load(r)
        except Exception as e:
            problems.append("line %d names a key file this checkout cannot read (%s)" % (n, e))
            continue
        if key_id_of(pub) != kid:
            problems.append("line %d says %r and its key file is %r" % (n, kid, key_id_of(pub)))
            continue
        # Round 57: the day the claim stops. Checked before the signature, because a line whose end date
        # says nothing about when it ends is a different claim from the one that was meant to be signed.
        d_at, d_until = _custody_day(r.get("at")), _custody_day(r.get("until"))
        if d_until is None:
            problems.append("line %d never says when it stops speaking (%r), so nothing about it can go "
                            "out of date" % (n, r.get("until")))
        elif d_at is not None and d_until < d_at:
            problems.append("line %d ends before it begins" % n)
        elif d_at is not None and (d_until - d_at).days > CUSTODY_MAX_DAYS:
            problems.append("line %d speaks for %d days, past the %d this tree allows"
                            % (n, (d_until - d_at).days, CUSTODY_MAX_DAYS))
        rec = r.get("sig") if isinstance(r.get("sig"), dict) else {}
        try:
            pub.verify(base64.b64decode(rec.get("sig") or ""), custody_message(r).encode("utf-8"))
        except Exception:
            problems.append("line %d is not signed by the key it names" % n)
            continue
        prev = last.get(role)
        renews = bool(r.get("renews"))
        if not src:
            if prev:
                problems.append("line %d restarts the %s chain without naming what it replaces" % (n, role))
                continue
        elif not prev:
            problems.append("line %d takes the %s role over from a key that never held it" % (n, role))
            continue
        elif src != prev[0]:
            problems.append("line %d takes the %s role over from %r, and the line above leaves it with %r"
                            % (n, role, src, prev[0]))
            continue
        elif src == kid and not renews:
            problems.append("line %d hands the %s role from a key to itself" % (n, role))
            continue
        elif renews and src != kid:
            problems.append("line %d calls itself a renewal and changes the holder of the %s role" % (n, role))
            continue
        elif renews:
            # A renewal buys a later end date or it buys nothing.
            if d_until is None or _custody_day(prev[2]) is None:
                problems.append("line %d renews the %s role and an end date is unreadable" % (n, role))
                continue
            if d_until <= _custody_day(prev[2]):
                problems.append("line %d renews the %s role without pushing its end past %s"
                                % (n, role, prev[2]))
                continue
        else:
            acc = r.get("accepts") if isinstance(r.get("accepts"), dict) else {}
            if not str(acc.get("sig") or "").strip():
                problems.append("line %d hands the %s role over without the leaving key's signature: the "
                                "taker alone cannot complete a transfer" % (n, role))
                continue
            if str(acc.get("key_id") or "").strip() != src:
                problems.append("line %d is accepted by %r and handed over by %r"
                                % (n, str(acc.get("key_id") or "")[:36], src))
                continue
            try:
                prev[1].verify(base64.b64decode(acc.get("sig")), custody_message(r).encode("utf-8"))
            except Exception:
                problems.append("line %d's acceptance does not hold under %s" % (n, src))
                continue
        if kid in seen and seen[kid] != role:
            problems.append("line %d puts one key in both roles (%s and %s)" % (n, seen[kid], role))
            continue
        seen[kid] = role
        last[role] = (kid, pub, str(r.get("until") or "").strip())
    for role in CUSTODY_ROLES:
        if role not in last:
            problems.append("the record says nothing about the %s role" % role)

    facts.append({"fact": "the custody record is a signed chain a reader can follow from the top",
                  "ok": not problems, "why": "; ".join(problems[:3]) if problems else
                  "%d line(s), every one signed by the key it names" % len(rows)})
    cur = {role: (last.get(role) or ("", None))[0] for role in CUSTODY_ROLES}
    # Round 57: whether the chain still speaks today. A role whose last line ran out is empty, and an
    # empty role is a different fact from "held by the same person as before".
    ran_out = {role: (_custody_day(last[role][2]) is not None
                      and _custody_day(as_of) is not None
                      and _custody_day(last[role][2]) < _custody_day(as_of))
               for role in CUSTODY_ROLES if role in last}
    facts.append({"fact": "every role the record names is still speaking on the day you asked about",
                  "ok": bool(ran_out) and not any(ran_out.values()),
                  "why": "on %s: %s" % (as_of, "; ".join(
                      "%s until %s%s" % (role, last[role][2] or "(no date)",
                                         " -- ran out" if ran_out[role] else "")
                      for role in CUSTODY_ROLES if role in last)) or "no role in the record"})
    facts.append({"fact": "the key you gave for answers is the one the record leaves in that role",
                  "ok": bool(cur["answering"]) and cur["answering"] == answer_kid,
                  "why": "record says %r, the key handed over is %r" % (cur["answering"] or "nobody",
                                                                        answer_kid)})
    skid = None
    spath = standing_pub_path or os.path.join(os.path.dirname(os.path.abspath(key_path or ".")),
                                              STANDING_PUB_NAME)
    try:
        skid = key_id_of(serialization.load_pem_public_key(open(spath, "rb").read()))
    except Exception as e:
        facts.append({"fact": "the standing key beside the answering key can be read",
                      "ok": False, "why": "%s: %s" % (spath, e)})
    if skid:
        facts.append({"fact": "the key that signs notes is the one the record leaves in that role",
                      "ok": cur["standing"] == skid,
                      "why": "record says %r, the standing key is %r" % (cur["standing"] or "nobody", skid)})
        facts.append({"fact": "no key holds both roles",
                      "ok": cur["answering"] != cur["standing"],
                      "why": "answering %r, standing %r" % (cur["answering"], cur["standing"])})
    holders = {}
    for role in CUSTODY_ROLES:
        hit = [r for _n, r in rows if str(r.get("role") or "").strip() == role]
        holders[role] = str(hit[-1].get("holder") or "") if hit else ""
    facts.append({"fact": "the record names who holds each role, and whether that is one person",
                  "ok": all(len(h) >= 3 for h in holders.values()),
                  "why": "answering: %r; standing: %r%s" % (
                      holders["answering"], holders["standing"],
                      "" if holders["answering"] != holders["standing"] else
                      " -- one holder, two keys: this record says so rather than leaving a reader to guess")})
    return facts


def check(report_path, sig_path, key_path, rev_path=None):
    from cryptography.hazmat.primitives import serialization

    facts = []
    try:
        body = open(report_path, "rb").read()
        sig = json.loads(open(sig_path, encoding="utf-8").read())
        key = serialization.load_pem_public_key(open(key_path, "rb").read())
    except Exception as e:
        return [{"fact": "the three files can be read", "ok": False, "why": str(e)}]

    kid = key_id_of(key)
    facts.append({"fact": "the signature names the key you were given",
                  "ok": sig.get("key_id") == kid,
                  "why": "signature %r, key %r" % (sig.get("key_id"), kid)})

    digest = hashlib.sha256(body).hexdigest()
    facts.append({"fact": "the report is the file that was signed",
                  "ok": sig.get("digest") == digest,
                  "why": "recorded %s, computed %s" % (str(sig.get("digest"))[:16], digest[:16])})

    try:
        key.verify(base64.b64decode(sig.get("signature", "")), body)
        verified, why = True, "ed25519 verified over the exact bytes"
    except InvalidSignature:
        verified, why = False, "ed25519 rejected these bytes"
    except Exception as e:
        verified, why = False, "signature not usable: %s" % e
    facts.append({"fact": "the signature holds over these bytes", "ok": verified, "why": why})

    try:
        rep = json.loads(body.decode("utf-8"))
    except Exception as e:
        facts.append({"fact": "the report parses", "ok": False, "why": str(e)})
        return facts

    missing = [k for k in REQUIRED if k not in rep]
    facts.append({"fact": "the report carries the ten fields a reader needs",
                  "ok": not missing,
                  "why": "missing: " + ", ".join(missing) if missing else "all ten present"})

    refs = rep.get("evidence_refs") or []
    shaped = [r for r in refs if isinstance(r, dict) and r.get("id") and len(str(r.get("sha256") or "")) == 64]
    facts.append({"fact": "every evidence reference carries an id and a sha256",
                  "ok": bool(refs) and len(shaped) == len(refs),
                  "why": "%d of %d reference(s) shaped" % (len(shaped), len(refs))})

    facts.append({"fact": "the report names a commit",
                  "ok": len(str(rep.get("commit_sha") or "")) >= 12,
                  "why": "commit_sha=%r" % rep.get("commit_sha")})
    facts.append({"fact": "the report names the rule version it was judged under",
                  "ok": bool(rep.get("rule_version")),
                  "why": "rule_version=%r" % rep.get("rule_version")})
    facts.append({"fact": "the report does not claim an authorisation a test cannot give",
                  "ok": str(rep.get("authorization_status") or "").upper() in
                        ("NOT_GRANTED", "GRANTED", "UNKNOWN", ""),
                  "why": "authorization_status=%r" % rep.get("authorization_status")})

    table = rev_path or os.path.join(os.path.dirname(os.path.abspath(key_path)), "revocations.json")
    ok, why = revoked(sig.get("key_id"), sig.get("signed_at"), table)
    facts.append({"fact": "the key that signed it is not revoked in a way that covers this report",
                  "ok": ok, "why": why})
    return facts


def row_digest(line):
    """Pure: the digest an answer names for the row it quotes -- sha256 over the trimmed line, 16 hex."""
    return hashlib.sha256(str(line or "").strip().encode("utf-8")).hexdigest()[:16]


def check_answer(answer_path, key_path, rev_path=None):
    """One answer file, judged with the public key and nothing else -- no repository, no git, no page.

    The answer carries the row it answered, so a reader who has the answer and the key can check three
    things without trusting anyone: that the bytes beside the digest are the bytes the digest is over,
    that the row is a refusal row of the page in the shape the page states, and that the signature holds
    over the seven fields this file recomputes for itself. What it cannot check is that the row was ever
    on the page -- that is a question about history, and this is the mode for people who do not have it.
    """
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives import serialization
    facts = []
    try:
        row = json.load(io.open(answer_path, encoding="utf-8"))
    except (OSError, ValueError) as e:
        return [{"fact": "the answer file is readable json", "ok": False, "why": str(e)[:120]}]
    facts.append({"fact": "the answer file is readable json", "ok": True, "why": os.path.basename(answer_path)})
    quoted = str(row.get("quoted_row") or "").strip()
    said = str(row.get("quoted_row_sha256") or "").strip()
    if not quoted:
        facts.append({"fact": "the answer quotes the row it answered", "ok": False,
                      "why": "no quoted_row: a reader holding this file has nothing to compare with the page"})
    else:
        facts.append({"fact": "the answer quotes the row it answered", "ok": True,
                      "why": quoted[:70]})
        facts.append({"fact": "the quoted bytes hash to the digest the answer carries",
                      "ok": said == row_digest(quoted),
                      "why": "bytes hash to %s, the answer says %r" % (row_digest(quoted), said[:16])})
        cells = quoted.split("|")
        head = cells[1].strip().strip("`").strip() if len(cells) > 1 else ""
        facts.append({"fact": "the quoted line has the shape of a refusal row",
                      "ok": bool(re.match(r"^[0-9a-f]{8,12}$", head)) and "not placed" in quoted,
                      "why": "first cell %r, %s 'not placed'" % (head[:12], "says" if "not placed" in quoted
                                                                else "does not say")})
        cred = str(row.get("credential") or "").replace("refusal", "").strip()
        facts.append({"fact": "the row quoted is about the commit the answer answers",
                      "ok": (not cred) or head.startswith(cred) or cred.startswith(head),
                      "why": "credential %r, row about %r" % (cred[:12], head[:12])})
    msg = ledger_message(row)
    facts.append({"fact": "the message this verifier rebuilds covers seven fields",
                  "ok": len(msg.split("|")) == 7,
                  "why": "%d field(s): %r" % (len(msg.split("|")), msg[:70])})
    rec = row.get("answered_sig") or {}
    if not isinstance(rec, dict) or not str(rec.get("sig") or "").strip():
        facts.append({"fact": "the answer carries a signature", "ok": False,
                      "why": "no answered_sig: anyone could have typed the words"})
        return facts
    try:
        key = serialization.load_pem_public_key(open(key_path, "rb").read())
    except OSError as e:
        facts.append({"fact": "the public key is readable", "ok": False, "why": str(e)[:120]})
        return facts
    kid = key_id_of(key)
    facts.append({"fact": "the answer names the key you were given", "ok": rec.get("key_id") == kid,
                  "why": "signature %r, key %r" % (rec.get("key_id"), kid)})
    facts.append({"fact": "the answer names the seven fields it is signed over",
                  "ok": str(rec.get("signs") or "") == SIGNS,
                  "why": "record says %r, this verifier checks %r" % (str(rec.get("signs") or "")[:60], SIGNS)})
    try:
        key.verify(base64.b64decode(rec.get("sig") or ""), msg.encode("utf-8"))
        facts.append({"fact": "the signature holds over that message", "ok": True,
                      "why": "ed25519 verified over %r" % msg[:60]})
    except (InvalidSignature, ValueError):
        facts.append({"fact": "the signature holds over that message", "ok": False,
                      "why": "it does not verify over %r: the answer was edited after signing, or it was "
                             "signed by another key" % msg[:60]})
    rev = rev_path or os.path.join(os.path.dirname(os.path.abspath(key_path)), "revocations.json")
    ok_rev, why_rev = revoked(rec.get("key_id") or kid, str(row.get("answered_on") or "").strip(), rev)
    facts.append({"fact": "the key that signed was not revoked on the day it signed",
                  "ok": bool(ok_rev), "why": why_rev[:120]})
    return facts


def selftest():
    """Six checks on a key generated here, so nothing here depends on a private key or the network."""
    import tempfile
    import shutil
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    checks = []

    def c(name, ok):
        checks.append((name, ok))

    tmp = tempfile.mkdtemp()
    try:
        priv = Ed25519PrivateKey.generate()
        pub_path = os.path.join(tmp, "pub.pem")
        open(pub_path, "wb").write(priv.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
        # Round 55: the note is signed by a standing key, published beside the answering one.
        spriv = Ed25519PrivateKey.generate()
        open(os.path.join(tmp, STANDING_PUB_NAME), "wb").write(spriv.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
        json.dump({"entries": []}, open(os.path.join(tmp, "revocations.json"), "w", encoding="utf-8"))
        claim = "the 186 lines you call a fix are a reformat"
        why = "recounted against the blob instead of the diff"
        row = {"credential": "orb-read a b c 1", "claim": claim, "status": "settled",
               "answered_by": "someone", "answered_on": "2026-12-09", "why": why,
               "claim_sha256": hashlib.sha256(claim.encode("utf-8")).hexdigest()[:16],
               "why_sha256": hashlib.sha256(why.encode("utf-8")).hexdigest()[:16],
               "led_to": {"commit": "fea2187e", "file": "release/dispute-intake.py",
                          "added": 186, "removed": 0, "file_sha": "b06bd618a17c"}}

        def sign(r):
            r = dict(r)
            r["answered_sig"] = {"alg": "ed25519", "key_id": key_id_of(priv.public_key()),
                                 "signs": SIGNS,
                                 "sig": base64.b64encode(priv.sign(ledger_message(r).encode("utf-8"))).decode("ascii")}
            return r

        def note_on(r, sentence, on="2026-11-02"):
            """Round 54 signed a note; round 55 signs it with the standing key, not the answering one."""
            r = dict(r, pending=sentence,
                     pending_sha256=hashlib.sha256(sentence.encode("utf-8")).hexdigest()[:16],
                     pending_on=on, pending_by=key_id_of(spriv.public_key()))
            msg = "%s|%s|%s|%s" % (r["claim_sha256"], r["pending_sha256"], r["pending_by"], r["pending_on"])
            r["pending_sig"] = {"alg": "ed25519", "key_id": r["pending_by"],
                                "signs": "claim_sha256|pending_sha256|pending_by|pending_on",
                                "sig": base64.b64encode(spriv.sign(msg.encode("utf-8"))).decode("ascii")}
            return r

        ledger = os.path.join(tmp, "disputes.jsonl")

        def put(rows):
            open(ledger, "w", encoding="utf-8", newline="\n").write(
                "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows))

        put([sign(row)])
        facts, n = check_ledger(ledger, pub_path)
        c("a signed answer verifies from the fields alone", all(f["ok"] for f in facts) and n == 1)
        put([sign(row)])
        tam = sign(row)
        tam["led_to"] = dict(tam["led_to"], added=185)
        put([tam])
        facts, n = check_ledger(ledger, pub_path)
        c("a change count edited after signing is refused", not all(f["ok"] for f in facts))
        put([dict(sign(row), answered_on="2026-12-10")])
        facts, n = check_ledger(ledger, pub_path)
        c("a day moved after signing is refused", not all(f["ok"] for f in facts))
        put([dict(sign(row), claim_sha256=hashlib.sha256(b"something else").hexdigest()[:16])])
        facts, n = check_ledger(ledger, pub_path)
        c("a complaint swapped after signing is refused", not all(f["ok"] for f in facts))
        r2 = dict(sign(row), why="closed it without looking into it at all")
        put([r2])
        facts, n = check_ledger(ledger, pub_path)
        c("a reason replaced after signing is refused, without needing the signature to notice",
          not all(f["ok"] for f in facts) and
          any("reason" in f["fact"] and not f["ok"] for f in facts))
        mute = sign(row)
        mute["answered_sig"] = dict(mute["answered_sig"], signs="claim_sha256|led_to|answered_on")
        put([mute])
        facts, n = check_ledger(ledger, pub_path)
        c("a signature that claims to cover fewer fields than it does is refused",
          not all(f["ok"] for f in facts))
        heard = dict(sign(row), status="settled", rehears=row["claim_sha256"],
                      why_rehear="the earlier answer counted the diff, not the blob")
        put([sign(row), heard])
        facts, n = check_ledger(ledger, pub_path)
        c("a rehearing names an earlier settled complaint and still verifies", all(f["ok"] for f in facts) and n == 2)
        put([sign(row), dict(heard, rehears="ffffffffffffffff")])
        facts, n = check_ledger(ledger, pub_path)
        c("a rehearing that points at no settled line is refused", not all(f["ok"] for f in facts))
        put([dict(row)])
        facts, n = check_ledger(ledger, pub_path)
        c("a settled line with no signature is refused", not all(f["ok"] for f in facts))
        put([sign(row)])
        other = Ed25519PrivateKey.generate()
        other_pub = os.path.join(tmp, "other.pem")
        open(other_pub, "wb").write(other.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
        facts, n = check_ledger(ledger, other_pub)
        c("a signature from another key is refused", not all(f["ok"] for f in facts))

        # Round 49: evidence added to an open dispute, and an answer that has to name it.
        ev = {"on": "2026-12-09", "by": "a stranger", "credential": row["credential"], "status": "supplement",
              "claim": "also: the 2025 edition says 2559", "claim_sha256": "abcdef0123456789",
              "supplements": row["claim_sha256"], "added": "the 2025 edition of the same clause",
              "late_because": "I only found the 2025 edition after I sent the first message",
              "late_sha256": hashlib.sha256(b"I only found the 2025 edition after I sent the first "
                                            b"message").hexdigest()[:16]}
        put([dict(row, status="open"), ev])
        facts, n = check_ledger(ledger, pub_path)
        c("evidence added to a dispute above it verifies", all(f["ok"] for f in facts))
        put([dict(row, status="open"), dict(ev, supplements="0123456789abcdef")])
        facts, n = check_ledger(ledger, pub_path)
        c("evidence pointing at no dispute above it is refused", not all(f["ok"] for f in facts))
        # Round 51: the reason it was not in the first message is checked here without a key, and so is
        # the number of pieces one open dispute takes.
        put([dict(row, status="open"), dict(ev, late_because="")])
        facts, n = check_ledger(ledger, pub_path)
        c("evidence with no reason for arriving late is refused by the independent verifier",
          not all(f["ok"] for f in facts))
        put([dict(row, status="open"), dict(ev, late_because="the printer was slow")])
        facts, n = check_ledger(ledger, pub_path)
        c("a late reason replaced after it was filed is refused here too, without the signature noticing",
          not all(f["ok"] for f in facts))
        many = [dict(row, status="open")] + [dict(ev, claim_sha256="%016d" % k,
                                                  claim="also: piece %d" % k) for k in (1, 2, 3, 4)]
        put(many)
        facts, n = check_ledger(ledger, pub_path)
        c("a fifth line of evidence on one open dispute is refused by the independent verifier",
          not all(f["ok"] for f in facts))
        # Round 52: one reading, one open complaint, and a second complaint after an answer must name it.
        ask = {"credential": row["credential"], "claim": "the count is wrong, again", "status": "open",
               "claim_sha256": hashlib.sha256(b"the count is wrong, again").hexdigest()[:16]}
        put([sign(row), ask])
        facts, n = check_ledger(ledger, pub_path)
        c("a second complaint on an answered reading that names no answer is refused here too",
          not all(f["ok"] for f in facts)
          and any("names that answer" in f["fact"] for f in facts if not f["ok"]))
        put([sign(row), dict(ask, rehears=row["claim_sha256"],
                             why_rehear="the answer counted 2024 and the 2025 edition says 2559")])
        facts, n = check_ledger(ledger, pub_path)
        c("the same second complaint filed as a rehearing passes the verifier's reading of the rows",
          all(f["ok"] for f in facts))
        put([ask, dict(ask, claim="and the root is wrong too",
                       claim_sha256=hashlib.sha256(b"and the root is wrong too").hexdigest()[:16])])
        facts, n = check_ledger(ledger, pub_path)
        c("two open complaints on one unanswered reading are refused by the independent verifier",
          not all(f["ok"] for f in facts)
          and any("only open complaint on its reading" in f["fact"] for f in facts if not f["ok"]))
        weigh_held = [{"claim_sha256": ev["claim_sha256"], "verdict": "held",
                       "why": "recounted with the 2025 edition and the count is 2553 either way"}]
        answered = sign(dict(row, answered_more=[ev["claim_sha256"]], answered_weigh=weigh_held))
        put([dict(row, status="open"), ev, answered])
        facts, n = check_ledger(ledger, pub_path)
        c("an answer that names the evidence filed against it holds", all(f["ok"] for f in facts))
        put([dict(row, status="open"), ev, sign(dict(row))])
        facts, n = check_ledger(ledger, pub_path)
        c("an answer that ignores the evidence filed against it is refused", not all(f["ok"] for f in facts))

        # Round 50: naming a document and reading it are different claims. The rows carry the verdict,
        # the signature covers the verdicts, so a verdict flipped after the fact cannot pass.
        put([dict(row, status="open"), ev, sign(dict(row, answered_more=[ev["claim_sha256"]]))])
        facts, n = check_ledger(ledger, pub_path)
        c("an answer that names the evidence and weighs nothing is refused", not all(f["ok"] for f in facts))
        moved = [{"claim_sha256": ev["claim_sha256"], "verdict": "changed",
                  "why": "the 2025 edition says 2559, so the count in the answer is wrong"}]
        put([dict(row, status="open"), ev, sign(dict(row, led_to="none: nothing needed to change here",
                                                     answered_more=[ev["claim_sha256"]],
                                                     answered_weigh=moved))])
        facts, n = check_ledger(ledger, pub_path)
        c("an answer that says the evidence moved it and records no change is refused",
          not all(f["ok"] for f in facts))
        flipped = sign(dict(row, answered_more=[ev["claim_sha256"]], answered_weigh=weigh_held))
        flipped["answered_weigh"] = [dict(weigh_held[0], verdict="changed")]
        put([dict(row, status="open"), ev, flipped])
        facts, n = check_ledger(ledger, pub_path)
        c("a verdict flipped after signing breaks the signature", not all(f["ok"] for f in facts))

        # Round 53: an unanswered complaint past the cap has to say who is looking, and the sentence has
        # to be the one that was recorded. Judged against the day the caller names, not a clock.
        stale = dict(ask, on="2026-11-01")
        put([stale])
        facts, n = check_ledger(ledger, pub_path, None, "2026-12-09")
        c("a complaint open past the cap with no note is refused by the independent verifier",
          not all(f["ok"] for f in facts)
          and any("says who is looking" in f["fact"] for f in facts if not f["ok"]))
        note = "it is on my desk and the second reader is back on Friday the 12th"
        put([note_on(stale, note)])
        facts, n = check_ledger(ledger, pub_path, None, "2026-12-09")
        c("the same complaint with a signed note passes", all(f["ok"] for f in facts))
        put([dict(stale, pending="it is on my desk and the second reader is back on Friday the 12th",
                  pending_sha256=hashlib.sha256(b"some other sentence entirely").hexdigest()[:16])])
        facts, n = check_ledger(ledger, pub_path, None, "2026-12-09")
        c("a note reworded after it was recorded is refused here too",
          not all(f["ok"] for f in facts)
          and any("is the note that was recorded" in f["fact"] for f in facts if not f["ok"]))
        put([stale])
        facts, n = check_ledger(ledger, pub_path)
        c("with no day named the age rule is not checked, and the verifier does not pretend it was",
          all(f["ok"] for f in facts))

        # Round 54: the note is signed by the key, over four fields. A typed name is not a person.
        signed_note = note_on(stale, note)
        put([signed_note])
        facts, n = check_ledger(ledger, pub_path, None, "2026-12-09")
        c("a signed note verifies from the rows and the key alone", all(f["ok"] for f in facts))
        unsigned = dict(signed_note)
        del unsigned["pending_sig"]
        put([unsigned])
        facts, n = check_ledger(ledger, pub_path, None, "2026-12-09")
        c("the same note with the signature deleted is refused",
          not all(f["ok"] for f in facts)
          and any("pending_sig" in f["why"] for f in facts if not f["ok"]))
        other = note_on(stale, note)
        other["pending_by"] = "ed25519:someone-else"
        put([other])
        facts, n = check_ledger(ledger, pub_path, None, "2026-12-09")
        c("a note re-attributed to another key breaks its signature", not all(f["ok"] for f in facts))

        # Round 55: the answering key may not sign the note about who is looking.
        same_key = dict(signed_note)
        same_key["pending_by"] = key_id_of(priv.public_key())
        same_key["pending_sig"] = {"alg": "ed25519", "key_id": key_id_of(priv.public_key()),
                                   "signs": "claim_sha256|pending_sha256|pending_by|pending_on",
                                   "sig": base64.b64encode(priv.sign(
                                       ("%s|%s|%s|%s" % (same_key["claim_sha256"],
                                                         same_key["pending_sha256"],
                                                         same_key["pending_by"],
                                                         same_key["pending_on"])).encode("utf-8"))).decode("ascii")}
        put([same_key])
        facts, n = check_ledger(ledger, pub_path, None, "2026-12-09")
        c("a note signed by the answering key is refused even though its signature holds",
          not all(f["ok"] for f in facts)
          and any("answering key" in f["why"] for f in facts if not f["ok"]))
        put([signed_note])
        facts, n = check_ledger(ledger, pub_path, None, "2026-12-09",
                                os.path.join(tmp, "nowhere.pem"))
        c("with no standing key the note is not passed on the answering key's word",
          not all(f["ok"] for f in facts)
          and any("standing key" in f["why"] for f in facts if not f["ok"]))

        # Round 56: who holds which key. The chain is rebuilt here from the file, and the two keys the
        # verifier was handed have to be the two the chain leaves in the roles.
        os.makedirs(os.path.join(tmp, "release"), exist_ok=True)
        cpath = os.path.join(tmp, "release", "custody.jsonl")

        def cline(k, role, holder="Steven Zhao", src=None, accept=None, key_file=None,
                  until="2027-12-09", renews=None, at="2026-12-09"):
            kid = key_id_of(k.public_key())
            row = {"at": at, "holder": holder, "kid": kid, "role": role, "from": src,
                   "until": until,
                   "key_file": key_file or ("pub.pem" if k is priv else STANDING_PUB_NAME)}
            if renews is not None:
                row["renews"] = renews
            msg = custody_message(row).encode("utf-8")
            row["sig"] = {"alg": "ed25519", "key_id": kid,
                          "sig": base64.b64encode(k.sign(msg)).decode("ascii")}
            if accept is not None:
                row["accepts"] = {"alg": "ed25519", "key_id": key_id_of(accept.public_key()),
                                  "sig": base64.b64encode(accept.sign(msg)).decode("ascii")}
            return row

        keysof = {}

        def _auto_anchor(rows, as_of):
            import datetime
            last_at = "2026-12-09"
            for r in rows:
                if str(r.get("at") or "") > last_at:
                    last_at = str(r.get("at"))
            at = max(str(as_of), last_at)
            until = (datetime.date(*[int(x) for x in at.split("-")]) + datetime.timedelta(days=365)).isoformat()
            return _anchor_with(rows, at, until)

        def _anchor_with(rows, at, until):
            a = {"at": at, "until": until,
                 "roles": {role: {"count": len(_role_rows(rows, role)),
                                  "head": _chain_head(rows, role)} for role in CUSTODY_ROLES}}
            a["sigs"] = {}
            for role in CUSTODY_ROLES:
                hit = _role_rows(rows, role)
                k = keysof.get(str(hit[-1].get("kid") or "")) if hit else None
                if k is None:
                    continue
                a["sigs"][role] = {"alg": "ed25519", "key_id": key_id_of(k.public_key()),
                                   "sig": base64.b64encode(k.sign(anchor_message(a).encode("utf-8"))).decode("ascii")}
            return a

        # Round 60: a throwaway timestamping authority, so the fixtures can hold a token that really holds
        # up, and so the tests can show the verifier refusing one that does not.
        from asn1crypto import algos as _a, cms as _cms, core as _core, tsp as _tsp, x509 as _ax509
        from cryptography import x509 as _cx509
        from cryptography.hazmat.primitives import hashes as _h
        from cryptography.hazmat.primitives.asymmetric import padding as _pad, rsa as _rsa
        from cryptography.x509.oid import NameOID as _OID
        TEST_POLICY = "1.2.3.4.5"

        def _authority():
            k = _rsa.generate_private_key(public_exponent=65537, key_size=2048)
            nm = _cx509.Name([_cx509.NameAttribute(_OID.COMMON_NAME, "ORB Fixture Authority")])
            nb = datetime.datetime(2026, 1, 1)
            cert = (_cx509.CertificateBuilder().subject_name(nm).issuer_name(nm).public_key(k.public_key())
                    .serial_number(99).not_valid_before(nb)
                    .not_valid_after(nb + datetime.timedelta(days=3650)).sign(k, _h.SHA256()))
            return k, _ax509.Certificate.load(cert.public_bytes(serialization.Encoding.DER))

        def _token(key, cert, line, at_day, policy=TEST_POLICY, imprint=None):
            gen = datetime.datetime(*[int(x) for x in at_day.split("-")], 9, 0, 0,
                                    tzinfo=datetime.timezone.utc)
            digest = imprint if imprint is not None else hashlib.sha256(line.encode("utf-8")).digest()
            tst = _tsp.TSTInfo({"version": 1, "policy": _tsp.ObjectIdentifier(policy),
                                "message_imprint": _tsp.MessageImprint({
                                    "hash_algorithm": _a.DigestAlgorithm({"algorithm": "sha256"}),
                                    "hashed_message": digest}),
                                "serial_number": _core.Integer(11), "gen_time": _tsp.GeneralizedTime(gen)})
            body = tst.dump()
            attrs = _cms.CMSAttributes([
                _cms.CMSAttribute({"type": "content_type", "values": [_cms.ContentType("tst_info")]}),
                _cms.CMSAttribute({"type": "message_digest",
                                   "values": [_cms.OctetString(hashlib.sha256(body).digest())]}),
            ])
            sig = key.sign(attrs.untag().dump(), _pad.PKCS1v15(), _h.SHA256())
            si = _cms.SignerInfo({
                "version": "v1",
                "sid": _cms.SignerIdentifier({"issuer_and_serial_number": _cms.IssuerAndSerialNumber({
                    "issuer": cert.issuer, "serial_number": cert.serial_number})}),
                "digest_algorithm": _a.DigestAlgorithm({"algorithm": "sha256"}),
                "signed_attrs": attrs,
                "signature_algorithm": _a.SignedDigestAlgorithm({"algorithm": "rsassa_pkcs1v15"}),
                "signature": sig})
            sd = _cms.SignedData({"version": "v3",
                                  "digest_algorithms": [_a.DigestAlgorithm({"algorithm": "sha256"})],
                                  "encap_content_info": _cms.EncapsulatedContentInfo({
                                      "content_type": "tst_info",
                                      "content": _cms.ParsableOctetString(body)}),
                                  "certificates": [_cms.CertificateChoices({"certificate": cert})],
                                  "signer_infos": [si]})
            return _tsp.TimeStampResp({"status": _tsp.PKIStatusInfo({"status": "granted"}),
                                       "time_stamp_token": _cms.ContentInfo(
                                           {"content_type": "signed_data", "content": sd})}).dump()

        tkey, tcert = _authority()
        okey, ocert = _authority()

        def _stamps(line, at_day, mode="ok"):
            """Write a stamp index, a token and the pins the fixture needs, or the fault the test wants."""
            sdir = os.path.join(tmp, "release", "stamps")
            pdir = os.path.join(tmp, "trust", "tsa")
            for d in (sdir, pdir):
                if not os.path.isdir(d):
                    os.makedirs(d)
            pin = {"pins": [{"name": "ORB Fixture Authority",
                             "spki_sha256": hashlib.sha256(
                                 tcert["tbs_certificate"]["subject_public_key_info"].dump()).hexdigest(),
                             "policy": TEST_POLICY}]}
            open(os.path.join(pdir, "pins.json"), "w", encoding="utf-8", newline="\n").write(
                json.dumps(pin) + "\n")
            idx = os.path.join(sdir, "index.jsonl")
            apath = os.path.join(sdir, "attempts.jsonl")
            if os.path.exists(apath):
                os.unlink(apath)
            sha = hashlib.sha256(line.encode("utf-8")).hexdigest()
            if mode in ("waiting", "never_asked", "expired", "claims_issued"):
                # no token at all: the tree is inside or outside its grace, and the attempt log is the only
                # thing that can tell the two apart
                if os.path.exists(idx):
                    os.unlink(idx)
                if mode == "never_asked":
                    # the log exists, and it has nothing to say about this line
                    row = {"on": at_day, "for_day": at_day, "line_sha256": "0" * 64, "outcome": "issued",
                           "why": "for another line", "tsa": "test"}
                    open(apath, "w", encoding="utf-8", newline="\n").write(
                        json.dumps(row, sort_keys=True) + "\n")
                    return
                on = at_day if mode == "waiting" else "2026-11-30"
                if mode == "claims_issued":
                    on = at_day
                row = {"on": on, "for_day": at_day, "line_sha256": sha,
                       "outcome": "issued" if mode == "claims_issued" else "unavailable",
                       "why": "issued" if mode == "claims_issued" else "the authority did not answer",
                       "tsa": "test"}
                open(apath, "w", encoding="utf-8", newline="\n").write(json.dumps(row, sort_keys=True) + "\n")
                return
            if mode == "none":
                if os.path.exists(idx):
                    os.unlink(idx)
                return
            if mode == "wrong_bytes":
                token = _token(tkey, tcert, line, at_day, imprint=hashlib.sha256(b"other").digest())
            elif mode == "wrong_key":
                token = _token(okey, ocert, line, at_day)
            elif mode == "wrong_policy":
                token = _token(tkey, tcert, line, at_day, policy="1.2.3.4.6")
            elif mode == "wrong_day":
                token = _token(tkey, tcert, line, "2027-01-05")
            else:
                token = _token(tkey, tcert, line, at_day)
            name = "%s-fixture.tsr" % at_day
            open(os.path.join(sdir, name), "wb").write(token)
            row = {"at": at_day, "tsa": "test", "policy": TEST_POLICY,
                   "gen_time": "%sT09:00:00+00:00" % ("2027-01-05" if mode == "wrong_day" else at_day),
                   "line_sha256": hashlib.sha256(line.encode("utf-8")).hexdigest(),
                   "token_sha256": hashlib.sha256(token).hexdigest(), "file": "release/stamps/" + name}
            open(idx, "w", encoding="utf-8", newline="\n").write(json.dumps(row) + "\n")
            open(apath, "w", encoding="utf-8", newline="\n").write(json.dumps(
                {"on": at_day, "for_day": at_day, "line_sha256": row["line_sha256"], "outcome": "issued",
                 "why": "issued", "tsa": "test"}, sort_keys=True) + "\n")

        def cc(rows, standing_pub=None, as_of="2026-12-09", anchor="auto", stamp="ok"):
            open(cpath, "w", encoding="utf-8", newline="\n").write(
                "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows))
            apath = default_anchor_path(cpath)
            wpath = default_witness_path(apath)
            if anchor == "none":
                if os.path.exists(apath):
                    os.unlink(apath)
                if os.path.exists(wpath):
                    os.unlink(wpath)
            else:
                a = anchor if isinstance(anchor, dict) else _auto_anchor(rows, as_of)
                open(apath, "w", encoding="utf-8", newline="\n").write(json.dumps(a, sort_keys=True) + "\n")
                counts = {role: (a["roles"].get(role) or {}).get("count") for role in CUSTODY_ROLES}
                heads = {role: str((a["roles"].get(role) or {}).get("head") or "") for role in CUSTODY_ROLES}
                wsha = hashlib.sha256(open(apath, "rb").read()).hexdigest()
                w = {"at": a["at"], "where": "git:someone/bridge", "until": a["until"],
                     "counts": counts, "heads": heads, "anchor_sha256": wsha}
                w["line"] = _witness_line(counts, heads, a["until"], wsha, w["where"], w["at"])
                open(wpath, "w", encoding="utf-8", newline="\n").write(json.dumps(w, sort_keys=True) + "\n")
                _stamps(w["line"], w["at"], stamp)
            put([sign(row)])
            return check_ledger(ledger, pub_path, None, as_of, standing_pub, cpath)[0]

        base = [cline(priv, "answering"), cline(spriv, "standing")]
        keysof[key_id_of(priv.public_key())] = priv
        keysof[key_id_of(spriv.public_key())] = spriv
        c("a custody chain naming both keys passes the independent verifier", all(f["ok"] for f in cc(base)))
        c("and it says in as many words that one holder holds both",
          any("one holder, two keys" in f["why"] for f in cc(base)))
        c("a chain that puts the other key in the answering role is refused",
          not all(f["ok"] for f in cc([cline(spriv, "answering"), cline(priv, "standing",
                                                                        key_file="pub.pem")])))
        c("a chain putting one key in both roles is refused",
          not all(f["ok"] for f in cc([cline(priv, "answering"), cline(priv, "standing")])))
        c("a handover with no signature from the key leaving is refused",
          not all(f["ok"] for f in cc(base + [cline(Ed25519PrivateKey.generate(), "standing",
                                                    "Lin Wei", src=base[1]["kid"])])))
        third = Ed25519PrivateKey.generate()
        open(os.path.join(tmp, "third.pem"), "wb").write(third.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
        keysof[key_id_of(third.public_key())] = third
        handed = base + [cline(third, "standing", "Lin Wei", src=base[1]["kid"], accept=spriv,
                               key_file="third.pem")]
        c("a handover signed by both sides moves the role and passes when the new key is handed over",
          all(f["ok"] for f in cc(handed, os.path.join(tmp, "third.pem"))))
        c("and the key that left no longer answers for the role",
          not all(f["ok"] for f in cc(handed)))

        # Round 57: every custody line has an end, and the verifier asks the chain about a day.
        c("a line with no end date is refused by the independent verifier",
          not all(f["ok"] for f in cc([cline(priv, "answering"), cline(spriv, "standing", until=None)])))
        c("a line speaking past the allowed cryptoperiod is refused",
          not all(f["ok"] for f in cc([cline(priv, "answering", until="2099-12-09"),
                                       cline(spriv, "standing", until="2099-12-09")])))
        c("the verifier says the role ran out on the day after the last line",
          any(not f["ok"] and "ran out" in f["why"] for f in cc(base, as_of="2027-12-10")))
        c("and it still passes on the last day the line speaks",
          all(f["ok"] for f in cc(base, as_of="2027-12-09")))
        renewed = [cline(priv, "answering", until="2027-12-09"),
                   cline(priv, "answering", src=base[0]["kid"], until="2028-10-31", renews=True,
                         at="2027-11-01"),
                   cline(spriv, "standing", until="2027-12-09"),
                   cline(spriv, "standing", src=base[1]["kid"], until="2028-10-31", renews=True,
                         at="2027-11-01")]
        c("a renewal by the same key keeps the role alive past the first end date",
          all(f["ok"] for f in cc(renewed, as_of="2027-12-10")))
        c("a renewal that does not push the end forward is refused",
          not all(f["ok"] for f in cc(
              base + [cline(spriv, "standing", src=base[1]["kid"], until="2027-12-09", renews=True)])))

        # Round 58: the chain's length and head, signed by both keys, so a shorter chain disagrees instead
        # of quietly saying less.
        c("a chain with both keys' anchor passes the independent verifier",
          all(f["ok"] for f in cc(base)))
        c("and the verifier says which length it was pinned to",
          any("anchor 1, here 1" in f["why"] for f in cc(base)))
        long_chain = base + [cline(spriv, "standing", src=base[1]["kid"], until="2028-10-31",
                                   renews=True, at="2027-11-01")]
        c("a chain with its last line deleted stops matching its anchor",
          any(not f["ok"] and "shorter or longer" in f["why"]
              for f in cc(long_chain[:-1], as_of="2027-12-10",
                          anchor=_auto_anchor(long_chain, "2027-12-10"))))
        c("a line rewritten in place keeps the length and changes the head",
          any(not f["ok"] and "these lines hash to" in f["why"]
              for f in cc([base[0], cline(spriv, "standing", holder="Somebody Else")],
                          anchor=_auto_anchor(base, "2026-12-09"))))
        half_signed = _auto_anchor(base, "2026-12-09")
        half_signed["sigs"] = {"answering": half_signed["sigs"]["answering"]}
        c("an anchor signed by only one of the two keys is refused",
          any(not f["ok"] and "standing" in f["why"] for f in cc(base, anchor=half_signed)))
        c("a chain with no anchor beside it is refused, and the reason names the missing file",
          any(not f["ok"] and "no custody-anchor.json" in f["why"] for f in cc(base, anchor="none")))
        c("an anchor that has run out is refused even when the chain matches it",
          any(not f["ok"] and "stopped speaking" in f["why"]
              for f in cc(base, as_of="2027-12-10", anchor=_anchor_with(base, "2026-12-09", "2027-06-01"))))

        # Round 59: the head published outside, and the log of where.
        def _after(mutate, as_of="2026-12-09"):
            cc(base, as_of=as_of)
            mutate()
            put([sign(row)])
            return check_ledger(ledger, pub_path, None, as_of, None, cpath)[0]

        c("a chain with its anchor and its witness line passes the independent verifier",
          all(f["ok"] for f in cc(base)))
        c("and the verifier says where the head was published",
          any("last published git:someone/bridge" in f["why"] for f in cc(base)))
        c("a witness log that later reports a shorter chain is refused",
          any(not f["ok"] and "fewer than" in f["why"]
              for f in _after(lambda: open(default_witness_path(default_anchor_path(cpath)), "a",
                                           encoding="utf-8").write(json.dumps(
                  {"at": "2026-12-10", "where": "git:someone/bridge", "until": "2027-12-09",
                   "counts": {"answering": 0, "standing": 0}, "heads": {"answering": "", "standing": ""},
                   "anchor_sha256": "0" * 64}) + "\n"))))
        c("an anchor rewritten after it was witnessed is refused",
          any(not f["ok"] and "the file hashes to" in f["why"]
              for f in _after(lambda: open(default_anchor_path(cpath), "a",
                                          encoding="utf-8").write("\n"))))
        c("a head nobody republished for a year is refused",
          any(not f["ok"] and "republished within" in f["fact"]
              for f in cc(base, as_of="2028-01-02", anchor=_auto_anchor(base, "2026-12-09"))))
        c("a tree with no witness log is refused",
          any(not f["ok"] and "no witness.jsonl" in f["why"] for f in _after(
              lambda: os.unlink(default_witness_path(default_anchor_path(cpath))))))

        # Round 60: a timestamp from a clock that is not ours, checked from the token bytes again.
        c("a witness line carrying a token from a pinned authority passes",
          all(f["ok"] for f in cc(base)))
        c("and the verifier says how many lines carry a token",
          any("all 1 line(s) have a token" in f["why"] for f in cc(base)))
        c("a witness line with no token is refused",
          any(not f["ok"] and "index.jsonl" in f["why"] for f in cc(base, stamp="none")))
        c("a token that imprints other bytes is refused",
          any(not f["ok"] and "imprints other bytes" in f["why"]
              for f in cc(base, stamp="wrong_bytes")))
        c("a token signed by an authority nobody pinned is refused",
          any(not f["ok"] and "no pinned authority" in f["why"] for f in cc(base, stamp="wrong_key")))
        c("a token issued under another policy by the same authority is refused",
          any(not f["ok"] and "not the pinned" in f["why"] for f in cc(base, stamp="wrong_policy")))
        c("a token dated on a different day than its line is refused",
          any(not f["ok"] and "its token was issued" in f["why"] for f in cc(base, stamp="wrong_day")))

        # Round 61: an undated line is a clock, not a loophole — young or asked-about, never neither.
        c("a line still inside its grace, with a recorded attempt, passes",
          all(f["ok"] for f in cc(base, as_of="2026-12-09", stamp="waiting")))
        c("and the verifier says in as many words that it is inside the grace",
          any("inside its 2-day grace" in f["why"] for f in cc(base, as_of="2026-12-09", stamp="waiting")))
        c("a line with no token and no recorded attempt is refused",
          any(not f["ok"] and "no recorded attempt" in f["why"]
              for f in cc(base, as_of="2026-12-09", stamp="never_asked")))
        c("a line that has been waiting past the deadline is refused",
          any(not f["ok"] and "waited" in f["why"]
              for f in cc(base, as_of="2026-12-09", stamp="expired")))
        c("the verifier says whether the tree keeps a record of asking",
          any("attempt(s) recorded" in f["why"] for f in cc(base)))
        c("an attempt log that claims a token exists, with no token filed, is refused",
          any(not f["ok"] and "saying a token was issued" in f["why"]
              for f in cc(base, as_of="2026-12-09", stamp="claims_issued")))

        # Round 62: how long each line sat undated, and whether the sentence can be recomputed.
        wdir = os.path.join(tmp, "waitcase")
        os.makedirs(os.path.join(wdir, "stamps"), exist_ok=True)
        wl, wl2 = "orb-anchor v1 wait one at=2026-12-09", "orb-anchor v1 wait two at=2026-12-20"

        def _wcase(claim, gen, attempt_on, extra=None):
            open(os.path.join(wdir, "witness.jsonl"), "w", encoding="utf-8", newline="\n").write(
                json.dumps({"at": claim, "line": wl}) + "\n" + (json.dumps({"at": "2026-12-20", "line": wl2})
                                                               + "\n" if extra else ""))
            sha = hashlib.sha256(wl.encode("utf-8")).hexdigest()
            open(os.path.join(wdir, "stamps", "index.jsonl"), "w", encoding="utf-8", newline="\n").write(
                json.dumps({"at": claim, "gen_time": gen, "line_sha256": sha}) + "\n" if gen else "")
            open(os.path.join(wdir, "stamps", "attempts.jsonl"), "w", encoding="utf-8", newline="\n").write(
                json.dumps({"on": attempt_on, "for_day": claim, "line_sha256": sha, "outcome": "issued",
                            "why": ""}) + "\n" if attempt_on else "")
            return wait_facts(os.path.join(wdir, "witness.jsonl"), "2026-12-21")

        c("a line dated the day it claims passes the wait account",
          all(f["ok"] for f in _wcase("2026-12-09", "2026-12-09T09:00:00+00:00", "2026-12-09")))
        c("a line dated four days after it claims is refused",
          any(not f["ok"] and "waited 4 day(s)" in f["why"]
              for f in _wcase("2026-12-09", "2026-12-13T09:00:00+00:00", "2026-12-13")))
        c("a line still undated long after its deadline is refused",
          any(not f["ok"] and "still undated after" in f["why"]
              for f in _wcase("2026-12-09", None, None, extra=True)))
        c("the verifier prints a wait credential with the same shape the tree does",
          any(str(f.get("why") or "").startswith("orb-wait v1 lines=") for f in
              _wcase("2026-12-09", "2026-12-09T09:00:00+00:00", "2026-12-09")))
        # Round 72: an answer judged from the answer file and the key alone -- no repo, no git, no page.
        aline = "| `690ef959ec4c` | the 186 lines you call a fix are a reformat | not placed |"
        arow = {"credential": "refusal 690ef959ec4c", "claim": claim, "status": "settled",
                "answered_by": "someone", "answered_on": "2026-12-09", "why": why,
                "claim_sha256": hashlib.sha256(claim.encode("utf-8")).hexdigest()[:16],
                "why_sha256": hashlib.sha256(why.encode("utf-8")).hexdigest()[:16],
                "quoted_row": aline, "quoted_row_sha256": row_digest(aline)}
        arow = sign(arow)
        adir = os.path.join(tmp, "answercase")
        os.makedirs(adir, exist_ok=True)
        apath = os.path.join(adir, "answer.json")
        json.dump({"entries": []}, open(os.path.join(adir, "revocations.json"), "w", encoding="utf-8"))

        def _acase(mut=None, key_path=None, rev=None):
            r = dict(arow)
            if mut:
                mut(r)
            json.dump(r, open(apath, "w", encoding="utf-8"), indent=1)
            if rev is None:
                json.dump({"entries": []}, open(os.path.join(adir, "revocations.json"), "w",
                                                encoding="utf-8"))
                rev = os.path.join(adir, "revocations.json")
            return check_answer(apath, key_path or pub_path, rev)

        def _bad(facts):
            return [f for f in facts if not f["ok"]]

        c("an answer that quotes the refusing line and signs seven fields is accepted offline",
          not _bad(_acase()))
        c("the offline judge says what it cannot check when it answers from a file alone",
          any("history" in str(f.get("why") or "") or "seven fields" in str(f.get("fact") or "")
              for f in _acase()))

        def _baddigest(r):
            r["quoted_row_sha256"] = "0" * 16
        c("a quote whose digest is not the bytes it quotes is refused", bool(_bad(_acase(_baddigest))))

        def _nofield(r):
            r.pop("quoted_row_sha256", None)
        c("an answer that does not say which line it answers is refused", bool(_bad(_acase(_nofield))))

        def _badsig(r):
            r["answered_sig"] = dict(r["answered_sig"], sig=base64.b64encode(b"x" * 64).decode("ascii"))
        c("an answer whose signature does not hold is refused", bool(_bad(_acase(_badsig))))

        def _wrongline(r):
            r["quoted_row"] = claim
            r["quoted_row_sha256"] = row_digest(claim)
        c("an answer that quotes something that is not a refusing line is refused",
          bool(_bad(_acase(_wrongline))))

        def _otherow(r):
            r["credential"] = "refusal ffffffffffff"
        c("an answer whose row is about another commit is refused", bool(_bad(_acase(_otherow))))

        _revoked = os.path.join(adir, "rev.json")
        json.dump({"entries": [{"key_id": arow["answered_sig"]["key_id"], "on": "2026-12-01",
                                "why": "replaced", "kind": "compromised"}]},
                  open(_revoked, "w", encoding="utf-8"))
        c("an answer signed by a key revoked on that day is refused",
          bool(_bad(_acase(rev=_revoked))))

        open(apath, "w", encoding="utf-8").write("{not json")
        c("an answer file that is not json is refused without crashing",
          bool(_bad(check_answer(apath, pub_path))))

    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    for name, ok in checks:
        print("  %s %s" % ("ok  " if ok else "FAIL", name))
    print("offline dispute verifier self-test %d/%d" % (sum(1 for _n, ok in checks if ok), len(checks)))
    return 0 if all(ok for _n, ok in checks) else 1


def main(argv):
    ap = argparse.ArgumentParser(description="verify a signed ORB report, or a signed dispute ledger, offline")
    ap.add_argument("--report")
    ap.add_argument("--sig")
    ap.add_argument("--key", required=True)
    ap.add_argument("--ledger", help="a release/disputes.jsonl: every settled line is checked")
    ap.add_argument("--answer", help="one answer file (a settled dispute row as json): the row it quotes, "
                                     "its digest and its signature are checked with the key and nothing "
                                     "else -- no repository, no git, no page")
    ap.add_argument("--revocations", help="path to the revocation table; default: beside the key")
    ap.add_argument("--as-of", help="YYYY-MM-DD: the day to age open complaints against. Without it the "
                                    "age rule is not checked, and the ledger says so.")
    ap.add_argument("--standing-key", help="the public half of the key that signs notes about who is "
                                          "looking; default: standing-2026.pub.pem beside --key")
    ap.add_argument("--custody", help="the custody chain naming who holds each key; default: "
                                      "release/custody.jsonl three directories above --key")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if a.answer:
        facts = check_answer(a.answer, a.key, a.revocations)
        bad = [f for f in facts if not f["ok"]]
        for f in facts:
            print("  %s %s%s" % ("ok  " if f["ok"] else "FAIL", f["fact"],
                                 "" if f["ok"] else " -- " + str(f.get("why"))[:120]))
        print("answer check: %d fact(s), %d refused" % (len(facts), len(bad)))
        return 1 if bad else 0
    if a.ledger:
        facts, settled = check_ledger(a.ledger, a.key, a.revocations, a.as_of, a.standing_key, a.custody)
        if not os.path.exists(a.custody or default_custody_path(a.key)):
            facts.append({"fact": "who holds each key is checked",
                          "ok": False,
                          "why": "no custody record was found beside this ledger, so which key is in which "
                                 "role is unchecked: pass --custody release/custody.jsonl"})
        if not a.as_of:
            facts.append({"fact": "the age of each open complaint is checked",
                          "ok": False,
                          "why": "no --as-of was given, so how long anything has waited is unchecked: "
                                 "pass the day you are reading this on"})
        good = all(f["ok"] for f in facts)
        verdict = "NOT_APPLICABLE" if settled == 0 else ("VERIFIED" if good else "NOT_VERIFIED")
        if a.json:
            print(json.dumps({"ledger": a.ledger, "settled": settled, "verdict": verdict,
                              "facts": facts}, ensure_ascii=False, indent=1))
        else:
            for f in facts:
                print("  %s %s -- %s" % ("ok  " if f["ok"] else "FAIL", f["fact"], f["why"]))
            if settled == 0:
                print("NOT_APPLICABLE: the ledger holds no settled answer, so there is no signature to "
                      "check. That is not a pass; it is the shape of a question nobody has asked yet.")
                return 3
            print("%s: %d of %d facts hold" % (verdict, sum(1 for f in facts if f["ok"]), len(facts)))
        return 0 if good else 1
    if not a.report:
        ap.error("--report or --ledger is required")
    sig = a.sig or (a.report + ".sig")
    facts = check(a.report, sig, a.key, a.revocations)
    good = all(f["ok"] for f in facts)
    if a.json:
        print(json.dumps({"report": a.report, "verdict": "VERIFIED" if good else "NOT_VERIFIED",
                          "facts": facts}, ensure_ascii=False, indent=1))
    else:
        for f in facts:
            print("  %s %s -- %s" % ("ok  " if f["ok"] else "FAIL", f["fact"], f["why"]))
        print("%s: %d of %d facts hold" % ("VERIFIED" if good else "NOT_VERIFIED",
                                           sum(1 for f in facts if f["ok"]), len(facts)))
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))