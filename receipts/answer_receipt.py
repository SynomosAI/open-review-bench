#!/usr/bin/env python3
"""Read a receipt we did not write, and say what it does and does not prove.

    python3 receipts/answer_receipt.py --receipt "orb-answer-check v1 facts=10 refused=0 verdict=PASS ..."
    python3 receipts/answer_receipt.py --receipt ... --actor someone-they-are --json
    python3 receipts/answer_receipt.py --check-ledger [--history outward/maintainers-history.json]
    python3 receipts/answer_receipt.py --write-history

The receipt is one line printed by `offline_verifier/check-answer.py --receipt`. Anyone can type that
line by hand, so nothing here proves the person ran anything. What this can do is refuse a line that
could not have come from a real run, and pin the two values that tie it to a thing we actually
shipped: the key id of our published key, and the sha256 prefix of an answer file in
`outward/answers/`. A receipt for an answer we never published is a receipt about nothing.

The one thing this program will not do is call a maintainer's own run "outside". `--actor` takes the
GitHub login that submitted the receipt; `trust/maintainers.json` names the logins that are us. A
maintainer's receipt is recorded as `own dry run`, by name, because a person checking his own work
and calling it a second opinion is the exact failure this whole line of work is about.

A row says which version of the maintainers list judged it. Checking that claim needs the list's
history, and there are two sources for it: `git log` in a working copy, and the digest list this
repository publishes at `outward/maintainers-history.json` for anyone reading an extracted copy of
the archive, which has no `.git` in it. Neither source is required. What is required is that a
missing source never reads as a verdict: with no history at all the rows come back `unchecked`,
counted and named, instead of every one of them being accused of citing a digest the file never had.
And the plain call tries both -- git, then the published list -- and prints which one answered: a
reader in an extracted archive should not have to know which of the two exists in the copy in front
of them, and should not have to be told to pass a flag to get the strongest answer available.
"""
import argparse
import hashlib
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ANSWERS = os.path.join(ROOT, "outward", "answers")
KEYS = os.path.join(ROOT, "trust", "keys")
MAINTAINERS = os.path.join(ROOT, "trust", "maintainers.json")

FIELDS = ("facts", "refused", "verdict", "key", "answer_sha256", "history")
OUTSIDE = "outside"
OWN = "own dry run"


def shipped_answers(directory=None):
    """{sha256[:16]: filename} for every answer file we published, computed here, not stored."""
    d = directory or ANSWERS
    out = {}
    if not os.path.isdir(d):
        return out
    for name in sorted(os.listdir(d)):
        if not name.endswith(".json"):
            continue
        with open(os.path.join(d, name), "rb") as f:
            out[hashlib.sha256(f.read()).hexdigest()[:16]] = name
    return out


def published_key_ids(directory=None):
    """{key id: filename} for every public key in the tree, taken the way the tree takes it."""
    d = directory or KEYS
    out = {}
    if not os.path.isdir(d):
        return out
    for name in sorted(os.listdir(d)):
        if not name.endswith(".pem"):
            continue
        body = open(os.path.join(d, name), "rb").read().decode("ascii", "replace")
        m = re.search(r"-----BEGIN PUBLIC KEY-----(.+?)-----END PUBLIC KEY-----", body, re.S)
        if not m:
            continue
        import base64
        der = base64.b64decode("".join(m.group(1).split()))
        out["ed25519:" + hashlib.sha256(der).hexdigest()[:16]] = name
    return out


def maintainers(path=None):
    p = path or MAINTAINERS
    try:
        d = json.loads(open(p, "rb").read().decode("utf-8"))
    except (OSError, ValueError):
        return []
    return [str(x).strip().lower() for x in (d.get("logins") or []) if str(x).strip()]


def maintainers_digest(path=None):
    """The sha256 prefix of the very bytes that decided who is outside.

    A list of logins is the whole difference between `outside` and `own dry run`, so a row that
    records the standing word without recording which version of the list produced it can be
    reinterpreted later by editing the list. This digest is what makes that edit visible.
    """
    p = path or MAINTAINERS
    try:
        with open(p, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()[:16]
    except OSError:
        return ""


def maintainers_history(root=None, path=None):
    """Every digest trust/maintainers.json has had, oldest first, read out of git.

    A row may name a digest this file had when the row was written; it may not name one the file
    never had. Returns None when git cannot be read, so the caller can say "unchecked" instead of
    printing a clean bill.
    """
    import subprocess
    r = root or ROOT
    rel = os.path.relpath(path or MAINTAINERS, r).replace("\\", "/")
    try:
        revs = subprocess.run(["git", "-C", r, "log", "--format=%H", "--", rel],
                              capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    if revs.returncode != 0:
        return None
    out = []
    for sha in [x for x in revs.stdout.split("\n") if x.strip()]:
        blob = subprocess.run(["git", "-C", r, "show", "%s:%s" % (sha, rel)],
                              capture_output=True, timeout=60)
        if blob.returncode != 0:
            continue
        d = hashlib.sha256(blob.stdout).hexdigest()[:16]
        if d not in out:
            out.append(d)
    return out


def maintainers_versions(root=None, path=None):
    """[(commit, date, digest, logins)] for every version of the list git has, newest first.

    The digest alone answers "has this list ever had this shape". The commit and the date answer the
    question a reader actually asks next, which is "when, and by whom" -- and the logins let someone
    with the public repository rebuild this whole file and compare it byte for byte.
    """
    import subprocess
    r = root or ROOT
    rel = os.path.relpath(path or MAINTAINERS, r).replace("\\", "/")
    try:
        revs = subprocess.run(["git", "-C", r, "log", "--format=%H %cs", "--", rel],
                              capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    if revs.returncode != 0:
        return None
    out = []
    for line in [x for x in revs.stdout.split("\n") if x.strip()]:
        parts = line.split(" ")
        sha = parts[0]
        day = parts[1] if len(parts) > 1 else ""
        blob = subprocess.run(["git", "-C", r, "show", "%s:%s" % (sha, rel)],
                              capture_output=True, timeout=60)
        if blob.returncode != 0:
            continue
        try:
            logins = [str(x).strip().lower() for x in
                      (json.loads(blob.stdout.decode("utf-8")).get("logins") or []) if str(x).strip()]
        except (ValueError, UnicodeDecodeError):
            logins = []
        out.append((sha, day, hashlib.sha256(blob.stdout).hexdigest()[:16], logins))
    return out


def read_history(path=None):
    """The digest history as published, or None when the file is absent or unreadable.

    None is not "no versions" and not "every version is wrong". It is "this copy does not carry the
    list's history", which the caller has to say out loud rather than resolve in either direction.
    """
    p = path or HISTORY
    try:
        d = json.loads(io.open(p, encoding="utf-8").read())
    except (OSError, ValueError, UnicodeDecodeError):
        return None
    vers = d.get("versions") if isinstance(d, dict) else None
    if not isinstance(vers, list) or not vers:
        return None
    out = []
    for v in vers:
        s = str((v or {}).get("sha256_16") or "") if isinstance(v, dict) else ""
        if len(s) == 16 and s not in out:
            out.append(s)
    return out or None


def write_history(path=None, root=None, maint_path=None):
    """Write the published digest history. Returns (path, versions) or (path, None) if git is mute."""
    p = path or HISTORY
    vers = maintainers_versions(root, maint_path)
    if vers is None:
        return p, None
    doc = {"schema": "orb-maintainers-history/1",
           "what": ("every version trust/maintainers.json has had in git, newest first. Rebuild it "
                    "with `python3 receipts/answer_receipt.py --write-history` and compare: this file "
                    "is worth exactly what that comparison costs"),
           "versions": [{"commit": c, "date": d, "sha256_16": h, "logins": ls}
                        for c, d, h, ls in vers]}
    io.open(p, "w", encoding="utf-8", newline="\n").write(
        json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
    return p, vers


def history_drift(path=None, root=None, maint_path=None):
    """(ok, why, published, live). A published digest list that has fallen behind is a trap.

    If trust/maintainers.json gains a version and this file is not rebuilt, the next honest row is
    written against a digest the published list does not carry -- and a reader with no git, which is
    the reader the file exists for, would call that row rewritten. Stale is not harmless here.
    """
    p = path or HISTORY
    live = maintainers_versions(root, maint_path)
    pub = None
    try:
        doc = json.loads(io.open(p, encoding="utf-8").read())
        pub = [str(v.get("sha256_16") or "") for v in doc.get("versions") or [] if isinstance(v, dict)]
    except (OSError, ValueError, UnicodeDecodeError):
        pub = None
    if live is None:
        return False, "git cannot be read, so the published list cannot be compared with anything", None, None
    if pub is None:
        return False, "%s cannot be read" % os.path.basename(p), None, len(live)
    if pub != [v[2] for v in live]:
        return (False, ("published %d version(s) %s; the list has had %d %s -- run --write-history"
                        % (len(pub), pub[:2], len(live), [v[2] for v in live][:2])),
                len(pub), len(live))
    return True, "the published list matches git, newest first", len(pub), len(live)


def history_for_ledger(root=None, published=None, maint_path=None):
    """(digests, source, why). The strongest history this copy can actually read, and its name.

    A stranger in an extracted archive used to get `unchecked` from the plain call, because the only
    source the program tried was git and a zip has none. The archive does carry the published list, so
    the plain call now falls back to it and says which source it used: a verdict is worth more when the
    reader can see what it was computed from. Git first, because a working copy can see versions the
    published file may have missed; the published list second; nothing third, and named as nothing.
    """
    known = maintainers_history(root, maint_path)
    if known is not None:
        return known, "git", "read from git log in this working copy"
    known = read_history(published)
    if known is not None:
        return (known, "the published list",
                "git cannot be read here, so the list's history was taken from %s"
                % os.path.basename(published or HISTORY))
    return (None, "neither source",
            "git cannot be read here and no published digest list could be read either")


def who(actor, path=None):
    """(label, why). Absent actor is not a pass: an unattributed receipt is not an outside one."""
    a = str(actor or "").strip().lower()
    if not a:
        return "unattributed", ("no GitHub login given: this receipt cannot be called outside, and "
                                "cannot be called ours either")
    if a in maintainers(path):
        return OWN, "login %r is a maintainer of this repository, recorded as our own run" % a
    return OUTSIDE, "login %r is not a maintainer of this repository" % a


def parse(line):
    """(fields dict, [problems]). Refuses anything that is not the exact line our checker prints."""
    text = " ".join(str(line or "").split())
    if not text:
        return {}, ["empty receipt"]
    parts = text.split(" ")
    if len(parts) < 3 or parts[0] != "orb-answer-check" or parts[1] != "v1":
        return {}, ["it does not start with 'orb-answer-check v1'"]
    kv = {}
    order = []
    for token in parts[2:]:
        if "=" not in token:
            return {}, ["token %r is not key=value" % token[:40]]
        k, v = token.split("=", 1)
        kv[k] = v
        order.append(k)
    problems = []
    if tuple(order) != FIELDS:
        problems.append("the fields are %s, and this program reads %s"
                        % ("|".join(order), "|".join(FIELDS)))
    return kv, problems


def judge(line, actor=None, answers_dir=None, keys_dir=None, maint_path=None):
    """[(check, ok, why)] -- what the receipt proves, in the order it is printed."""
    kv, problems = parse(line)
    facts = []

    def f(name, ok, why=""):
        facts.append((name, bool(ok), str(why)))

    f("the receipt is one line in the shape our checker prints", not problems,
      "; ".join(problems) if problems else "orb-answer-check v1 " + " ".join(FIELDS))
    if problems:
        return facts

    def number(k):
        try:
            return int(kv.get(k))
        except (TypeError, ValueError):
            return None

    n, refused = number("facts"), number("refused")
    f("it counts a plausible number of facts and refusals",
      n is not None and refused is not None and 6 <= n <= 20 and 0 <= refused <= n,
      "facts=%r refused=%r" % (kv.get("facts"), kv.get("refused")))
    f("its verdict agrees with its own refusal count",
      (kv.get("verdict") == "PASS" and refused == 0) or (kv.get("verdict") == "FAIL" and refused),
      "verdict=%r, refused=%r" % (kv.get("verdict"), kv.get("refused")))
    f("it says the history question was not checked",
      kv.get("history") == "not-checked",
      "history=%r: a receipt that does not say this is claiming more than the checker can know"
      % kv.get("history"))

    keys = published_key_ids(keys_dir)
    kid = kv.get("key") or ""
    f("it names a key this repository published", kid in keys,
      ("%s is %s" % (kid, keys[kid])) if kid in keys else "%r is not one of our published keys" % kid[:40])

    answers = shipped_answers(answers_dir)
    sha = kv.get("answer_sha256") or ""
    f("it names an answer file we shipped", sha in answers,
      ("%s is %s" % (sha, answers[sha])) if sha in answers
      else "%r is not in outward/answers/: a receipt for an unpublished answer proves nothing" % sha[:40])

    label, why = who(actor, maint_path)
    f("it is attributed to someone who is not us", label == OUTSIDE,
      why + (" -- recorded as %s" % label))
    return facts


def row(line, actor=None, **kw):
    """The ledger row this receipt earns. Written only when every check passes."""
    facts = judge(line, actor, **kw)
    bad = [x for x in facts if not x[1]]
    kv, _ = parse(line)
    return {"schema": "orb-answer-receipt/2",
            "receipt": " ".join(str(line).split()),
            "actor": str(actor or "").strip(),
            "standing": who(actor, kw.get("maint_path"))[0],
            "verdict": "accepted" if not bad else "refused",
            "refused_checks": [x[0] for x in bad],
            "key": kv.get("key", ""),
            "answer_sha256": kv.get("answer_sha256", ""),
            "judged_against": {"file": "trust/maintainers.json",
                               "sha256_16": maintainers_digest(kw.get("maint_path"))}}


def two_readings(path=None, root=None, published=None, maint_path=None):
    """The same ledger judged twice, and what the two readings do not agree on.

    A check that can reach two sources of history has a new way to be wrong: it can reach one of them
    and report as if that were the only answer. The published list can be behind git, or ahead of it;
    the two then disagree about which rows are accused, and each single reading is confidently wrong
    about the other's rows. So this returns both readings and names the difference rather than
    preferring one silently.

    Returns (readings, differences). `readings` is a list of (source, why, problems, rows, unchecked);
    when only one source can be read there is one reading and no differences, and the caller prints
    that as one source rather than as agreement -- agreement between one reading and nothing is not
    agreement.
    """
    readings = []
    known, src, why = history_for_ledger(root, published, maint_path)
    if known is not None:
        problems, n, unchecked = ledger_problems(path, known=known, maint_path=maint_path)
        readings.append((src, why, problems, n, unchecked, list(known)))
    pub = read_history(published)
    if pub is not None and not (known is not None and src == "the published list"):
        problems, n, unchecked = ledger_problems(path, known=pub, maint_path=maint_path)
        readings.append(("the published list", "read from %s"
                         % os.path.basename(published or HISTORY), problems, n, unchecked, list(pub)))
    if len(readings) < 2:
        return readings, []
    left, right = readings[0], readings[1]
    a, b = set(left[2]), set(right[2])
    out = ["only %s refuses: %s" % (left[0], x) for x in sorted(a - b)]
    out += ["only %s refuses: %s" % (right[0], x) for x in sorted(b - a)]
    ua, ub = set(left[4]), set(right[4])
    out += ["line %d is unchecked under %s and judged under %s" % (i, left[0], right[0])
            for i in sorted(ua - ub)]
    out += ["line %d is unchecked under %s and judged under %s" % (i, right[0], left[0])
            for i in sorted(ub - ua)]
    return readings, out


CRED = "orb-ledger-dual v1"


def reading_canonical(digests, problems, rows, unchecked):
    """One reading, in a form two programs can hash to the same bytes.

    Sorted keys, sorted lists, no spaces, ASCII: every choice here exists so the digest does not
    depend on which order a dictionary happened to iterate in on the machine that wrote it. A
    credential whose value changes with the order of a JSON object is not a reading of anything.
    """
    return json.dumps({"digests": sorted(digests or []), "problems": sorted(problems or []),
                       "rows": rows, "unchecked": sorted(unchecked or [])},
                      sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def reading_digest(digests, problems, rows, unchecked):
    return hashlib.sha256(reading_canonical(digests, problems, rows, unchecked)
                          .encode("utf-8")).hexdigest()[:16]


def credential(readings, diffs):
    """One line a stranger can carry, and recompute from the archive without trusting us.

    The line names the row count, how many sources were readable, what each reading digested to, and
    whether they agreed -- `agree=n/a` when only one source was readable, because one reading is not
    agreement and the word has to be able to say so.
    """
    rows = readings[0][3] if readings else 0
    parts = [CRED, "rows=%d" % rows, "sources=%d" % len(readings)]
    if diffs:
        parts.append("agree=no differences=%d" % len(diffs))
    elif len(readings) >= 2:
        parts.append("agree=yes")
    else:
        parts.append("agree=n/a")
    if readings and readings[0][0] == "git":
        parts.append("git=" + reading_digest(readings[0][5], readings[0][2], readings[0][3],
                                             readings[0][4]))
        if len(readings) > 1:
            parts.append("published=" + reading_digest(readings[1][5], readings[1][2], readings[1][3],
                                                       readings[1][4]))
    elif readings:
        parts.append("published=" + reading_digest(readings[0][5], readings[0][2], readings[0][3],
                                                   readings[0][4]))
    return " ".join(parts)


def credential_problems(line, readings, diffs):
    """Re-derive the line here and refuse every field that does not match, by name."""
    text = " ".join((line or "").split())
    if not text.startswith(CRED):
        return ["the line does not open with %r, so it is not a credential this program wrote" % CRED]
    given = {}
    for tok in text.split()[2:]:
        if "=" in tok:
            k, v = tok.split("=", 1)
            given[k] = v
    mine = credential(readings, diffs).split()[2:]
    want = dict(t.split("=", 1) for t in mine if "=" in t)
    out = []
    for k in sorted(set(given) | set(want)):
        if k not in given:
            out.append("the line has no %s= field; this copy's reading has %s" % (k, want[k]))
        elif k not in want:
            out.append("the line carries a %s= field this copy cannot derive (%r)" % (k, given[k]))
        elif given[k] != want[k]:
            if k in ("git", "published"):
                out.append("the %s= digest is %s in the line and %s when this copy re-derives it, so "
                           "either the tree differs or the reading was not taken from these bytes"
                           % (k, given[k], want[k]))
            elif k == "agree":
                out.append("the line says agree=%s and this copy finds agree=%s" % (given[k], want[k]))
            else:
                out.append("the line says %s=%s and this copy finds %s=%s"
                           % (k, given[k], k, want[k]))
    return out


def write_dual(path=None, root=None, published=None, maint_path=None, ledger=None):
    """Publish the line, so the archive carries it instead of a terminal scrollback.

    Same shape as the digest list published in round 76: the program writes the file, the file says
    what it is worth, and a check refuses it when it no longer matches the bytes beside it. The header
    is part of the artifact on purpose -- a stranger who finds only this file should not have to find
    a README first to learn that the digest proves the reading and not the source.
    """
    readings, diffs = two_readings(ledger, root=root, published=published, maint_path=maint_path)
    line = credential(readings, diffs)
    p = path or DUAL
    body = "\n".join([
        "orb-ledger-dual",
        "what this is: the two readings of outward/answer-receipts.jsonl as of the commit that carried",
        "this file, reduced to one line. It is written by receipts/answer_receipt.py --write-dual and",
        "checked by --check-dual, which re-derives it from the bytes in the same tree.",
        "",
        "how to recompute it: python3 receipts/answer_receipt.py --check-credential \"" + line + "\"",
        "if that refuses a field, the tree has moved or this file was edited by hand; run --write-dual.",
        "",
        "what it does not prove: the digests here are digests of readings, not of sources. When both",
        "sources can be read and their readings are identical the two digests are equal, and that",
        "equality says the two readings agree, not that either source is honest. This copy could read",
        "%d source(s) at the time of writing." % len(readings),
        "",
        line,
    ]) + "\n"
    d = os.path.dirname(p)
    if d and not os.path.isdir(d):
        os.makedirs(d)
    io.open(p, "w", encoding="utf-8", newline="\n").write(body)
    return p, line


def dual_problems(line, readings, diffs):
    """What a copy that may see fewer sources can still say about a published line.

    The file was written where two sources were readable; the archive that carries it can read one.
    Treating that as a stale file would be crying wolf at every reader of every zip, and treating it
    as current would be pretending to have checked a field that is not here. So the fields a weaker
    copy cannot derive are named as unchecked, and the fields it can derive -- the row count and the
    digest of the reading it did take -- are still refused when they disagree. Returns
    (problems, unchecked_field_names).
    """
    text = " ".join((line or "").split())
    if not text.startswith(CRED):
        return (["the line does not open with %r, so it is not a credential this program wrote" % CRED],
                [])
    given = {}
    for tok in text.split()[2:]:
        if "=" in tok:
            k, v = tok.split("=", 1)
            given[k] = v
    mine = credential(readings, diffs).split()[2:]
    want = dict(t.split("=", 1) for t in mine if "=" in t)
    line_sources = int(given.get("sources") or 0)
    here_sources = len(readings)
    out, unchecked = [], []
    for k in sorted(set(given) | set(want)):
        if line_sources > here_sources and k in ("git", "sources", "agree"):
            unchecked.append(k)
            continue
        if k not in given:
            out.append("the line has no %s= field; this copy's reading has %s" % (k, want[k]))
        elif k not in want:
            out.append("the line carries a %s= field this copy cannot derive (%r)" % (k, given[k]))
        elif given[k] != want[k]:
            if k in ("git", "published"):
                out.append("the %s= digest is %s in the line and %s when this copy re-derives it, so "
                           "either the tree differs or the reading was not taken from these bytes"
                           % (k, given[k], want[k]))
            elif k == "agree":
                out.append("the line says agree=%s and this copy finds agree=%s" % (given[k], want[k]))
            else:
                out.append("the line says %s=%s and this copy finds %s=%s"
                           % (k, given[k], k, want[k]))
    return (out, unchecked)


def check_dual(path=None, root=None, published=None, maint_path=None, ledger=None):
    """Is the published line still what this tree makes? Returns (problems, line, unchecked)."""
    p = path or DUAL
    try:
        raw = io.open(p, encoding="utf-8").read()
    except OSError:
        return (["%s is not there; a published line nobody can read is worse than no line, because the "
                 "absence is silent -- run --write-dual" % os.path.basename(p)], None, [])
    lines = [l for l in raw.split("\n") if l.strip().startswith(CRED)]
    if not lines:
        return (["%s carries no line beginning %r, so there is nothing here to recompute"
                 % (os.path.basename(p), CRED)], None, [])
    if len(lines) > 1:
        return (["%s carries %d lines beginning %r; a file that states two readings of one ledger does "
                 "not state a reading" % (os.path.basename(p), len(lines), CRED)], None, [])
    readings, diffs = two_readings(ledger, root=root, published=published, maint_path=maint_path)
    problems, unchecked = dual_problems(lines[0], readings, diffs)
    return (problems, lines[0], unchecked)


def make_archive(out, root=None):
    """Write the archive we ship: every tracked file, and no `.git`. Returns (path, files, problems)."""
    import subprocess
    import zipfile
    r = root or ROOT
    git = subprocess.run(["git", "-C", r, "ls-files"], capture_output=True, text=True,
                         encoding="utf-8")
    if git.returncode != 0:
        return (out, 0, ["git cannot list this tree's files (%s), so there is no archive to write"
                         % (git.stderr or "").strip()[:120]])
    files = [f for f in git.stdout.split("\n") if f.strip() and f not in ARCHIVE_EXCLUDED]
    # Round 88: say which commit was packed. The claim cannot live in a file inside the archive: a file
    # cannot carry the tree hash of the tree that contains it. So it goes in the zip's comment, which is
    # outside the tree, and a reader can hold it against GitHub.
    def rev(what):
        got = subprocess.run(["git", "-C", r, "rev-parse", what], capture_output=True, text=True,
                             encoding="utf-8", errors="replace")
        return (got.stdout or "").strip() if got.returncode == 0 else ""
    commit = rev("HEAD")
    tree = rev("HEAD^{tree}")
    dirty = subprocess.run(["git", "-C", r, "status", "--porcelain"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace").stdout.strip()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(os.path.join(r, f), f)
        if commit and not dirty:
            z.comment = ("%s commit=%s tree=%s files=%d"
                         % (SOURCE_PREFIX, commit, tree, len(files))).encode("utf-8")
    return (out, len(files), [])


def _shipped(name):
    """The run this program makes inside a copy: a child process, so the copy is judged by itself."""
    import subprocess
    def run(cmd, cwd):
        r = subprocess.run([sys.executable, "-X", "utf8"] + cmd, cwd=cwd, capture_output=True,
                           text=True, encoding="utf-8", errors="replace")
        return (r.returncode, (r.stdout or "") + (r.stderr or ""))
    return run


def archive_problems(path, run=None, keep=None):
    """Run the archive by itself, the way its reader will. Returns (problems, facts).

    An archive is the only copy most readers will ever have, and it is the one place where a check
    can pass in the repository and be wrong where it matters: the working copy can read two sources
    of history and the zip carries one. So this does not inspect the zip's contents for a file with
    the right name -- it extracts it to a temporary directory with no `.git` anywhere, and makes the
    copy judge itself with its own copy of this program. Two drills then decide whether that judge is
    worth anything: an edited row count in the published line must be refused by the copy, and so
    must an edited `published=` digest. A check that passes on a doctored archive is a rubber stamp,
    and the point of running it here is to find that out before a reader does.
    """
    import shutil
    import tempfile
    import zipfile
    problems = []
    if not os.path.isfile(path):
        return (["%s is not there; there is nothing to run" % os.path.basename(path)], [])
    if not zipfile.is_zipfile(path):
        return (["%s is not a zip; the reader would get a file that will not open"
                 % os.path.basename(path)], [])
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        if any(n.startswith(".git/") or n == ".git" for n in names):
            problems.append("the archive carries `.git`; a copy that can read the repository's own "
                            "history is not the copy a reader gets, so this is not the artifact we "
                            "mean to ship")
        for need in ("receipts/answer_receipt.py", "outward/ledger-dual.txt"):
            if need not in names:
                problems.append("the archive has no %s, so it cannot check itself" % need)
        # The count is not ours to choose. `publish/inventory.json` is the file the census wrote, and
        # it names how many files the frozen tree had; an archive holding a different number is not a
        # smaller or a tidier archive, it is a different tree, and the reader has no way to tell.
        try:
            inv = json.loads(z.read("publish/inventory.json").decode("utf-8"))
            named, version = int(inv.get("files") or 0), inv.get("version")
            listed = inv.get("entries") if isinstance(inv.get("entries"), dict) else {}
            named = named - len([q for q in ARCHIVE_EXCLUDED if q in listed])
        except KeyError:
            problems.append("the archive has no publish/inventory.json, so there is nothing to hold "
                            "its file count against and a missing file would go unseen")
            named, version = 0, None
        except (ValueError, UnicodeDecodeError) as e:
            problems.append("publish/inventory.json in the archive cannot be read (%s), so the count "
                            "is unchecked" % str(e)[:80])
            named, version = 0, None
        if named and len(names) != named:
            problems.append("the archive holds %d file(s) and census v%s names %d: %s"
                            % (len(names), version, named,
                               "a file is missing" if len(names) < named else "there is a file the "
                               "census does not know about"))
        if problems:
            return (problems, [("archive", False, "%d file(s), census v%s names %d"
                                % (len(names), version, named))])
        tmp = tempfile.mkdtemp(prefix="orb-archive-")
        try:
            z.extractall(tmp)
            if keep:
                shutil.copytree(tmp, keep, dirs_exist_ok=True)
            run = run or _shipped(path)
            facts = []
            rc, out = run(["receipts/answer_receipt.py", "--check-dual"], tmp)
            said = [l for l in out.split("\n") if l.startswith("published line:")]
            line = said[-1] if said else ""
            weakened = "current in this copy's part" in line
            ok = rc == 0 and ("current" in line) and "STALE" not in line
            facts.append(("the copy re-derives the published line", ok,
                          (line or out.strip().split("\n")[-1])[:200]))
            if not ok:
                problems.append("the copy refuses its own published line (rc=%d): %s"
                                % (rc, (line or out.strip())[:200]))
            if not weakened:
                facts.append(("the copy says it reads fewer sources than the writer", False,
                              "it printed the strong word, so either the archive carries git or the "
                              "check did not notice what it was reading"))
                problems.append("the copy did not report that it can read fewer sources than the one "
                                "that wrote the line; an archive with no `.git` should say so")
            rc2, out2 = run(["receipts/answer_receipt.py", "--check-ledger", "--both",
                             "--credential"], tmp)
            facts.append(("the copy judges the ledger under the sources it has", rc2 == 0,
                          out2.strip().split("\n")[-1][:200]))
            if rc2 != 0:
                problems.append("the copy's own ledger check fails (rc=%d): %s"
                                % (rc2, out2.strip()[-200:]))
            dual = os.path.join(tmp, "outward", "ledger-dual.txt")
            raw = io.open(dual, encoding="utf-8").read()
            for field, value in (("rows", "999"), ("published", "deadbeefdeadbeef")):
                kept = []
                for ln in raw.split("\n"):
                    if ln.startswith(CRED):
                        ln = " ".join(("%s=%s" % (field, value) if t.startswith(field + "=") else t)
                                      for t in ln.split())
                    kept.append(ln)
                io.open(dual, "w", encoding="utf-8", newline="\n").write("\n".join(kept))
                rcd, outd = run(["receipts/answer_receipt.py", "--check-dual"], tmp)
                caught = rcd != 0 and "STALE" in outd
                facts.append(("an edited %s= in the copy is refused" % field, caught,
                              outd.strip().split("\n")[0][:200]))
                if not caught:
                    problems.append("an archive whose %s= was edited passes its own check (rc=%d); the "
                                    "check in the archive is a rubber stamp" % (field, rcd))
                io.open(dual, "w", encoding="utf-8", newline="\n").write(raw)
            return (problems, facts)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


LEDGER = os.path.join(ROOT, "outward", "answer-receipts.jsonl")
HISTORY = os.path.join(ROOT, "outward", "maintainers-history.json")
DUAL = os.path.join(ROOT, "outward", "ledger-dual.txt")
ARCHIVE_LOG = os.path.join(ROOT, "outward", "archive-checks.jsonl")
SHIPPED = os.path.join(ROOT, "outward", "shipped-archives.jsonl")
CENSUS = os.path.join(ROOT, "publish", "inventory.json")
OUTSIDE_RUNS = os.path.join(ROOT, "outward", "outside-runs.jsonl")
# The two files that record an archive's own check cannot be inside it: writing the line changes the
# file, which changes the digest the line names. They are excluded by name, and every count that
# compares an archive against the census subtracts them.
ARCHIVE_EXCLUDED = ("outward/archive-checks.jsonl", "outward/shipped-archives.jsonl",
                    "outward/outside-runs.jsonl")


def tool_digest(path=None):
    """The digest of this program's own bytes: what a record is a record *by*."""
    p = path or os.path.abspath(__file__)
    raw = io.open(p, "rb").read().replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()


def record_archive(zip_path, problems, facts, log=None, tool=None):
    """Write one line saying this program ran an archive and what it found.

    The line carries the digest of the program that took the reading, because that is the whole point
    of it: if the checker changes after the last archive was run, the record stops describing the
    checker that would run today, and the gate below says so instead of quietly counting an old
    reading as this one's. Returns (path, line).
    """
    p = log or ARCHIVE_LOG
    raw = io.open(zip_path, "rb").read()
    line = "%s v1 tool=%s files=%d bytes=%d sha256=%s refused=%d verdict=%s" % (
        "orb-archive-check", (tool or tool_digest())[:16], _count(zip_path),
        len(raw), hashlib.sha256(raw).hexdigest()[:16], len(problems),
        "PASS" if not problems else "REFUSED")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with io.open(p, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps({"line": line, "checked_on": _today(), "archive": os.path.basename(zip_path),
                            "facts": [[n, ok, w[:200]] for n, ok, w in facts],
                            "problems": problems}, ensure_ascii=False) + "\n")
    return (p, line)


def shipped_entries(sheet=None):
    """The archives this repository has published: one JSON line each, newest last.

    A record of a check is not a record of a *file* unless the file can be named. This is the list a
    reader compares against: name, file count, byte length and the full sha256 of the archive that was
    handed over. It is written by `--ship-archive`, which refuses to publish an archive that did not
    pass its own check, so the list cannot contain an entry for a file that was never judged.
    """
    p = sheet or SHIPPED
    try:
        raw = io.open(p, encoding="utf-8").read()
    except OSError:
        return []
    rows = []
    for ln in [l for l in raw.split("\n") if l.strip()]:
        try:
            rows.append(json.loads(ln))
        except ValueError:
            return rows
    return rows


def archive_census(zip_path):
    """The census version and commit the archive itself carries, or None when it carries none."""
    import zipfile
    try:
        with zipfile.ZipFile(zip_path) as z:
            inv = json.loads(z.read("publish/inventory.json").decode("utf-8"))
    except (KeyError, OSError, ValueError, UnicodeDecodeError):
        return None
    return {"version": inv.get("version"), "commit": inv.get("commit"), "files": inv.get("files")}


def tree_census(path=None):
    """The census version and commit this tree names, or None when it cannot be read."""
    p = path or CENSUS
    try:
        d = json.load(io.open(p, encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return {"version": d.get("version"), "commit": d.get("commit"), "files": d.get("files")}


def check_against(zip_path, log=None, sheet=None, census=None, run=None, self_check=True):
    """A file in a reader's hands, held against the record this tree publishes.

    Round 86. Everything up to here judged the archive from inside the machine that built it; the
    comparison the reader was told to make by hand is this one, written down. The file is the subject:
    its bytes are hashed, and the questions are what the record says about the file *with this name*.
    Returns a list of problems, empty when the file is the file the record names and carries this
    tree's census.

    Round 87 adds a second, independent leg. Everything above rests on the record being honest: the
    digest only proves the file is the one the tree named. So the copy inside the file is asked to
    judge itself -- extract it, let it read its own published line, and doctor that line twice. That
    leg trusts nothing the tree says; it only needs the file, a Python, and the same rule the shipping
    gate applies.
    """
    name = os.path.basename(zip_path)
    try:
        raw = io.open(zip_path, "rb").read()
    except OSError:
        return ["%s is not there, so there is nothing to compare" % name]
    entries = shipped_entries(sheet)
    same = [e for e in entries if e.get("name") == name]
    if not same:
        return ["%s is not in %s (it lists %s): the tree has no record of this file, and a file the "
                "record does not name is not a file that was published"
                % (name, os.path.basename(sheet or SHIPPED),
                   ", ".join(sorted(e.get("name") or "?" for e in entries))[:200] or "nothing")]
    e = same[-1]
    out = []
    full = hashlib.sha256(raw).hexdigest()
    if e.get("sha256") != full:
        out.append("the record says sha256=%s and this file hashes to %s: the file is not the file "
                   "the record names" % ((e.get("sha256") or "nothing")[:16], full[:16]))
    if e.get("bytes") is not None and int(e.get("bytes")) != len(raw):
        out.append("the record says %s byte(s) and this file is %d byte(s)" % (e.get("bytes"), len(raw)))
    carried = archive_census(zip_path) or {}
    named = tree_census(census) or {}
    says = e.get("census") or ""
    here = "v%s@%s" % (carried.get("version"), (carried.get("commit") or "")[:8]) if carried else ""
    tree = "v%s@%s" % (named.get("version"), (named.get("commit") or "")[:8]) if named else ""
    if not says:
        out.append("the record does not say which census this file carries, so the tree cannot hold "
                   "its numbers against itself")
    if not here:
        out.append("this file carries no readable publish/inventory.json: its numbers cannot be located")
    elif says and here != says:
        out.append("the record says this file carries census %s and it carries %s" % (says, here))
    elif tree and here != tree:
        out.append("this file carries census %s and the tree you are reading names %s: the file is a "
                   "copy of another tree, and its counts are that tree's counts" % (here, tree))
    if self_check:
        # The second leg: the copy judges itself, and the tree is not consulted for the verdict.
        inside, _facts = archive_problems(zip_path, run=run)
        for x in inside:
            out.append("the copy in your hands does not pass its own check: " + x)
    return out


def census_problems(zip_path, census=None):
    """Is the census inside the archive the census this tree names?

    Round 85. The record says which file was published; it did not say which tree the file is a copy
    of. A file can be published with every earlier check passing and still be one census behind the
    tree it came from, and then the numbers a reader reads out of the archive are not the numbers the
    tree is standing on. The archive carries `publish/inventory.json`; the tree names one too. If the
    two versions differ, the file is a copy of some other tree, and it is refused before anything is
    written. Returns a list of problems, empty when the two agree.
    """
    carried = archive_census(zip_path)
    named = tree_census(census)
    if carried is None:
        return ["the archive carries no readable publish/inventory.json, so it cannot say which census "
                "it holds; a file whose numbers cannot be located is not one this record can name"]
    if named is None:
        return ["this tree's census cannot be read, so the archive cannot be held against it"]
    if carried["version"] != named["version"]:
        return ["the archive holds census v%s, this tree names v%s: the file is a copy of a tree this "
                "tree no longer is, and the counts a reader takes from it would be that tree's counts"
                % (carried["version"], named["version"])]
    if isinstance(carried.get("files"), int) and isinstance(named.get("files"), int) \
            and carried["files"] != named["files"]:
        return ["the archive holds census v%s counting %d files, this tree's v%s counts %d: same version "
                "number, different tree" % (carried["version"], carried["files"],
                                            named["version"], named["files"])]
    return []


SOURCE_PREFIX = "orb-archive-source v1"
DEFAULT_REPO = "SynomosAI/open-review-bench"


def _github_json(url, timeout=25):
    """One public read. No credential is sent, so a 403 is the rate limit and not a permission."""
    import urllib.request
    import urllib.error
    req = urllib.request.Request(url, headers={"User-Agent": "orb-answer-receipt",
                                              "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except (urllib.error.URLError, OSError, ValueError):
        return None


def _blob_sha(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def _tree_of(files):
    """Git's own tree hash for {path: (mode, blob sha)}. Nothing here runs git."""
    nested = {}
    for path, (mode, sha) in files.items():
        node = nested
        parts = path.split("/")
        for d in parts[:-1]:
            node = node.setdefault(d, {})
        node[parts[-1]] = (mode, sha)

    def build(node):
        # Git sorts a directory as its name plus "/", but writes the name alone: the slash is the sort
        # key and not part of the object. Getting that wrong yields a hash no git will ever agree with.
        items = []
        for name, val in node.items():
            if isinstance(val, dict):
                items.append((name + "/", name, "40000", build(val)))
            else:
                items.append((name, name, val[0], val[1]))
        items.sort(key=lambda t: t[0])
        body = b"".join(("%s %s\0" % (m, n)).encode("utf-8") + bytes.fromhex(sc)
                        for _k, n, m, sc in items)
        return hashlib.sha1(b"tree %d\0" % len(body) + body).hexdigest()

    return build(nested)


def archive_files(zip_path):
    """({path: (mode, blob sha)}, problems) for an archive, read with no checkout and no git."""
    import zipfile
    out = {}
    bad = []
    with zipfile.ZipFile(zip_path) as z:
        for info in z.infolist():
            name = info.filename
            if name.endswith("/") or name.startswith(".git/"):
                continue
            try:
                data = z.read(name)
            except (OSError, KeyError) as e:
                bad.append("%s cannot be read out of the archive (%s)" % (name, e))
                continue
            mode = "100755" if (info.external_attr >> 16) & 0o111 else "100644"
            out[name] = (mode, _blob_sha(data))
    return out, bad


def remote_files(commit, repo=DEFAULT_REPO, timeout=25, fetch=None):
    """({path: (mode, blob sha)}, problems) for a commit's tree, as GitHub serves it.

    Two public requests: one for the commit, to learn its tree; one for the tree, recursive. Nothing
    from this machine goes out with them.
    """
    ask = fetch or _github_json
    got = ask("https://api.github.com/repos/%s/git/commits/%s" % (repo, commit), timeout)
    if not got or not (got.get("tree") or {}).get("sha"):
        return None, ["GitHub did not say which tree %s has, so the comparison was not made"
                      % commit[:8]]
    tree_sha = got["tree"]["sha"]
    listing = ask("https://api.github.com/repos/%s/git/trees/%s?recursive=1" % (repo, tree_sha),
                  timeout)
    if not listing or "tree" not in listing:
        return None, ["GitHub did not list tree %s of commit %s, so the comparison was not made"
                      % (tree_sha[:8], commit[:8])]
    if listing.get("truncated"):
        return None, ["GitHub truncated the listing of tree %s: a file could be missing from the "
                      "comparison and the comparison would still look complete" % tree_sha[:8]]
    out = {}
    for e in listing["tree"]:
        if e.get("type") != "blob":
            continue
        mode = e.get("mode") or "100644"
        out[e["path"]] = ("40000" if mode == "040000" else mode, e.get("sha") or "")
    return out, []


def source_claim(zip_path):
    """(commit, tree, problems) the archive says it is a copy of, from the zip comment.

    Round 88. An archive made before this round says nothing here, and then the census inside it is
    the only claim there is -- which names the commit the census was frozen at, not the commit the
    bytes were packed from, and those are two different commits in every round.
    """
    import zipfile
    try:
        with zipfile.ZipFile(zip_path) as z:
            comment = z.comment.decode("utf-8", "replace").strip()
    except (OSError, zipfile.BadZipFile) as e:
        return ("", "", ["%s does not open (%s)" % (os.path.basename(zip_path), e)])
    if not comment.startswith(SOURCE_PREFIX):
        return ("", "", [])
    fields = dict(t.split("=", 1) for t in comment.split()[2:] if "=" in t)
    commit = fields.get("commit") or ""
    tree = fields.get("tree") or ""
    if not commit or not tree:
        return ("", "", ["the archive's own note of what it is a copy of is incomplete: %r"
                         % comment[:120]])
    return (commit, tree, [])


def check_tree(zip_path, drop=None, ask=True, fetch=None, repo=DEFAULT_REPO):
    """Is the tree in your hands the tree GitHub serves at the commit the file names?

    Round 88. Every leg before this one held the file against a record kept in this tree, and the
    record could be honest about a file whose bytes came from somewhere else: the digest proves which
    file it is, the second leg proves the copy inside stands behind its own line, and neither proves
    the bytes are the ones the public repository has. This leg compares content, not claims: the
    archive is read into git's own tree hash, GitHub is asked what tree its commit has, and the two
    numbers are compared after removing the files the archive cannot carry.

    Returns (problems, facts). `ask=False` reads the archive and stops: the tree hash is printed for a
    reader to compare by hand, and the caller must not report that as a pass.
    """
    facts = {"here": None, "named": None, "remote": None, "asked": False, "files": None}
    if not zip_path or not os.path.exists(zip_path):
        return (["%s is not there, so there is no tree to compare" % os.path.basename(zip_path or "")],
                facts)
    here, bad = archive_files(zip_path)
    out = list(bad)
    facts["here"] = _tree_of(here)
    facts["files"] = len(here)
    import zipfile
    commit, named, note = source_claim(zip_path)
    out.extend(note)
    facts["named"] = named or None
    facts["source"] = "archive" if commit else "census"
    if not commit:
        try:
            with zipfile.ZipFile(zip_path) as z:
                inv = json.loads(z.read("publish/inventory.json").decode("utf-8"))
            commit = str(inv.get("commit") or "")
            named = str(inv.get("tree") or "")
            facts["named"] = named or None
        except (KeyError, OSError, ValueError):
            out.append("the archive carries no readable publish/inventory.json, so it does not say "
                       "which commit it is a copy of and there is nothing to ask GitHub about")
            return (out, facts)
    if not commit:
        out.append("the census inside the archive names no commit, so no tree can be looked up")
        return (out, facts)
    if not ask:
        return (out, facts)
    facts["asked"] = True
    remote, rp = remote_files(commit, repo=repo, fetch=fetch)
    if rp:
        return (out + rp, facts)
    keep = [p for p in (drop if drop is not None else ARCHIVE_EXCLUDED)]
    # Two numbers, and they are not the same number: the commit's own tree hash (what
    # `git rev-parse <commit>^{tree}` prints, and what a reader can check by hand) and the hash of that
    # tree with the record files taken out -- the only one a copy without those files can equal.
    facts["whole"] = _tree_of(remote)
    if facts["named"] and facts["named"] != facts["whole"]:
        out.append("the note in the archive names commit %s and says its tree is %s, and GitHub says "
                   "that commit's tree is %s: the file was not packed from the commit it names"
                   % (commit[:8], facts["named"][:16], facts["whole"][:16]))
    remote = {p: v for p, v in remote.items() if p not in keep}
    facts["remote"] = _tree_of(remote)
    if facts["remote"] == facts["here"]:
        return (out, facts)
    missing = sorted(set(remote) - set(here))
    extra = sorted(set(here) - set(remote))
    differ = sorted(p for p in set(here) & set(remote) if here[p][1] != remote[p][1])
    why = []
    if missing:
        why.append("%d file(s) the commit has and you do not, first %s" % (len(missing), missing[0]))
    if extra:
        why.append("%d file(s) you have and the commit does not, first %s" % (len(extra), extra[0]))
    if differ:
        why.append("%d file(s) with different bytes, first %s" % (len(differ), differ[0]))
    out.append("the tree you hold hashes to %s and the tree GitHub serves at %s hashes to %s: %s"
               % (facts["here"][:16], commit[:8], facts["remote"][:16], "; ".join(why) or "same files"))
    return (out, facts)


OUTSIDE_PREFIX = "orb-outside-run v1"
OUTSIDE_FIELDS = ("by", "archive", "files", "bytes", "sha256", "tree", "census", "tool",
                  "facts", "refused", "verdict", "checked_on", "host", "host_src",
                  "host_ev", "host_check", "host_bind")
HOST_SOURCES = ("registry", "mac", "platform")
HOST_EV_REGISTRY = "HKLM/SOFTWARE/Microsoft/Cryptography/MachineGuid"


def host_ident():
    """Round 93: (tag, source) -- the machine's own name, taken from outside this tree.

    Round 92 put the machine in the line, and the machine was described by the same program that wrote
    the line: it was testimony about itself. This asks the platform first -- on Windows the
    `MachineGuid` the installer wrote into the registry, on any system the MAC address the kernel
    reports -- and only when neither answers does it fall back to the three platform strings.

    The source travels with the tag, because the three are not worth the same. `registry` is a value
    written before this program existed and readable without this program; `mac` is the interface's own
    address, weaker (a VM can be cloned, a card can be replaced) but still not ours; `platform` is the
    fallback, and a reader who sees it should know the machine did not identify itself.

    Round 94 adds the other half: where the value was read from, and a second, independently
    derivable number taken from it (`check`). The tag and the check are two different slices of the
    same secret-free value, so anyone who can read that machine's registry can recompute both and
    find out whether the line told the truth about the value -- which is a check that does not need
    this program to be believed. The desk can also use it: a row that claims *this* machine can be
    recomputed here and refused if it does not match.

    Returns (tag, src, ev, check). `ev` is the path the value came from -- the exact registry key for
    `registry`, `mac:<interface>` for `mac`, and `none` for `platform`, which is a machine that could
    not identify itself and therefore has no value to point at or commit to (`check` is `none` too).
    Never raises: an operating system that will not answer is a fact to report, not an error to crash
    on.
    """
    plain = host_tag()
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Cryptography") as k:
            guid, _kind = winreg.QueryValueEx(k, "MachineGuid")
        guid = str(guid or "").strip()
        if guid:
            return (hashlib.sha256(("machineguid|" + guid).encode("utf-8")).hexdigest()[:16],
                    "registry", HOST_EV_REGISTRY,
                    hashlib.sha256(("check|" + guid).encode("utf-8")).hexdigest()[:16])
    except (ImportError, OSError, ValueError, AttributeError):
        pass
    try:
        import uuid
        n = uuid.getnode()
        # uuid.getnode invents a random number with the multicast bit set when it cannot read a card;
        # counting that as a machine name would make every run a different machine.
        if n and not (n >> 40) & 1:
            raw = "%012x" % n
            return (hashlib.sha256(("mac|" + raw).encode("utf-8")).hexdigest()[:16], "mac",
                    "uuid.getnode",
                    hashlib.sha256(("check|" + raw).encode("utf-8")).hexdigest()[:16])
    except (ImportError, ValueError, AttributeError):
        pass
    return (plain, "platform", "none", "none")





def host_bind(host, src, ev, check, archive, sha256, by, on):
    """Round 95: the six numbers that describe a machine, bound to the one row they were taken for.

    Two digests of the same value cannot be shown, from the digests alone, to come from the same
    value: that is information the pair deliberately throws away, and no amount of arithmetic here
    gets it back. So this round does not pretend to prove it. What it can do is make the six numbers
    inseparable from the run they describe -- host, source, place, commitment, and the file, digest,
    login and day -- so a fingerprint taken on somebody else's machine, or on another day, or against
    another archive, cannot be pasted onto this row without the bind disagreeing. Anyone can recompute
    it; that is the point: the desk and a reader compute the same number from the same eight fields.
    """
    parts = "|".join(str(x) for x in ("bind", host, src, ev, check, archive, sha256, by, on))
    return hashlib.sha256(parts.encode("utf-8")).hexdigest()[:16]


def host_credential(zip_path=None, by=None, sheet=None):
    """Round 95: the four numbers as one line somebody can post, plus the command that reproduces it.

    Without an archive the credential is about the machine alone (`for=none`). Given one, the bind is
    taken over that archive, that login and today, so the credential belongs to the run it describes
    and cannot be quietly reused on another row.
    """
    tag, src, ev, check = host_ident()
    name, sha = "none", "none"
    if zip_path:
        name = os.path.basename(zip_path)
        dig = hashlib.sha256()
        with open(zip_path, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                dig.update(chunk)
        sha = dig.hexdigest()
    who = str(by or "").strip().lower() or "?"
    on = _today() if zip_path else "none"
    bind = host_bind(tag, src, ev, check, name, sha, who, on)
    return ("orb-host-claim v1 host=%s host_src=%s host_ev=%s host_check=%s for=%s by=%s "
            "checked_on=%s host_bind=%s" % (tag, src, ev, check, name, who, on, bind))


def host_tag(system=None, node=None, machine=None):
    """Round 92: a name for the machine, short enough to print and not a hostname.

    Two logins on one machine are one reader with two accounts, and until this round the desk could
    not tell them apart. This is the digest of platform, node name and machine type -- enough to say
    "these two runs came from the same computer" without carrying a hostname, an address, or anything
    that would make the line a location instead of a claim.
    """
    import platform
    parts = [system if system is not None else platform.system(),
             node if node is not None else platform.node(),
             machine if machine is not None else platform.machine()]
    return hashlib.sha256("|".join(str(p) for p in parts).encode("utf-8")).hexdigest()[:16]


def outside_run(zip_path, by=None, sheet=None, run=None, host=None, host_src=None,
                host_ev=None, host_check=None):
    """Round 90: one command a stranger runs on the file, and one line I can read back.

    Every round until this one asked the reader to trust a paragraph. A paragraph cannot be checked;
    a line with the numbers in it can, and it can also be refused. This runs the archive the way the
    reader will -- the copy judges itself, with its own program, in a directory with no `.git` -- and
    prints one line carrying the login of whoever ran it, the digest of the file it ran on, the tree
    that file hashes to, the census inside it, and the digest of the checker that did the work.

    What the line is worth: it is worth exactly what the intake can re-derive from the published list
    (`outside_row_problems`). What it is not: proof of distance. The login is a claim, and the screen
    for it is the maintainers list -- which is why a row signed in with our own login is refused
    rather than counted, and why the count of outside runs stays zero until somebody who is not us
    does it.

    `host` is not a switch. The command line never passes it: the machine names itself. It exists so
    the self-test can stand in for a computer that is not this one -- after round 92 a row produced
    here is refused here, which is the point and also makes an honest fixture impossible.

    Returns (problems, line, facts).
    """
    name = os.path.basename(zip_path or "")
    facts = {"files": None, "bytes": None, "sha256": None, "tree": None, "census": None,
             "tool": tool_digest()[:16], "asked": False, "host": None, "host_src": None,
             "host_ev": None, "host_check": None}
    if not zip_path or not os.path.isfile(zip_path):
        return (["%s is not there, so there is nothing to check" % name], None, facts)
    raw = io.open(zip_path, "rb").read()
    facts["bytes"] = len(raw)
    facts["sha256"] = hashlib.sha256(raw).hexdigest()
    entries = shipped_entries(sheet)
    same = [e for e in entries if e.get("name") == name]
    out = []
    if not entries:
        out.append("the published list is not there or empty, so no file of this name has ever been "
                   "handed over: a check of a file nobody published is a check of a file the reader "
                   "cannot get")
    elif not same:
        out.append("no line in the published list names %s; the list holds %s"
                   % (name, ", ".join(sorted({e.get('name') or '?' for e in entries}))[:120]))
    elif not any(e.get("sha256") == facts["sha256"] for e in same):
        out.append("%s hashes to %s and the published list holds %s for that name: this is not the "
                   "file that was handed over" % (name, facts["sha256"][:16],
                                                  ", ".join(e.get("sha256", "")[:16] for e in same)))
    problems, cfacts = archive_problems(zip_path, run=run)
    facts["asked"] = True
    out.extend(problems)
    try:
        here, _bad = archive_files(zip_path)
        facts["tree"] = _tree_of(here)
        facts["files"] = len(here)
    except (OSError, ValueError) as e:
        out.append("the archive cannot be read into a tree (%s)" % str(e)[:100])
    carried = archive_census(zip_path) or {}
    if carried.get("version") is not None:
        facts["census"] = "v%s@%s" % (carried.get("version"), (carried.get("commit") or "")[:8])
    if not str(by or "").strip():
        out.append("the line would not say who ran it, so it could not be told apart from a run of "
                   "mine; pass --by with the login you are signed in as")
    if host is None:
        facts["host"], facts["host_src"], facts["host_ev"], facts["host_check"] = host_ident()
    else:
        facts["host"], facts["host_src"] = host, (host_src or "given")
        facts["host_ev"], facts["host_check"] = (host_ev or "none"), (host_check or "none")
    _by = str(by or "").strip().lower() or "?"
    _on = _today()
    facts["host_bind"] = host_bind(facts["host"], facts["host_src"], facts["host_ev"],
                                   facts["host_check"], name, facts["sha256"], _by, _on)
    line = "%s %s" % (OUTSIDE_PREFIX, " ".join(
        "%s=%s" % (k, v) for k, v in (
            ("by", _by),
            ("archive", name), ("files", facts["files"]), ("bytes", facts["bytes"]),
            ("sha256", facts["sha256"]), ("tree", facts["tree"]), ("census", facts["census"] or "?"),
            ("tool", facts["tool"]), ("facts", len(cfacts) + 1),
            ("refused", len(out)), ("verdict", "PASS" if not out else "FAIL"),
            ("checked_on", _on), ("host", facts["host"]),
            ("host_src", facts["host_src"]), ("host_ev", facts["host_ev"]),
            ("host_check", facts["host_check"]), ("host_bind", facts["host_bind"]))))
    return (out, line, facts)


def outside_row_problems(line, sheet=None, maint_path=None, here=None):
    """Round 90: is this pasted line a run of the file we published, by somebody who is not us?

    Six questions and every one of them has a source of truth that is not the line itself: the login
    must not be on the maintainers list; the name and the full digest must be in the shipped list; the
    file count, the tree and the census must be the ones that list carries for that file; the checker
    digest must be the one that wrote that line; and the run must not be dated before the file was
    published. A row that fails any of them is refused with the reason, because a count that includes
    rows nobody can re-derive is worse than a count of zero.

    Returns (problems, entry). `entry` is the published line the row was held against, or None.
    """
    out = []
    text = " ".join(str(line or "").split())
    if not text:
        return (["there is no line to read"], None)
    if not text.startswith(OUTSIDE_PREFIX):
        return (["the line does not open with `%s`, so it is not a run of the file this round prints "
                 "%r" % (OUTSIDE_PREFIX, text[:60])], None)
    body = text[len(OUTSIDE_PREFIX):].strip()
    got, order = {}, []
    for tok in body.split(" "):
        if "=" not in tok:
            out.append("%r is not a field=value token" % tok[:40])
            continue
        k, v = tok.split("=", 1)
        got[k] = v
        order.append(k)
    missing = [k for k in OUTSIDE_FIELDS if k not in got]
    if missing:
        out.append("the line is missing %s; a line without them cannot be held against anything"
                   % ", ".join(missing))
    unknown = [k for k in got if k not in OUTSIDE_FIELDS]
    if unknown:
        out.append("the line carries field(s) this program does not know: %s"
                   % ", ".join(unknown))
    if list(order) != list(OUTSIDE_FIELDS):
        out.append("the fields are not in the order this program writes them (%s)"
                   % " ".join(OUTSIDE_FIELDS))
    if out:
        return (out, None)
    who_by = got["by"].strip().lower()
    if who_by in ("", "?", "none"):
        out.append("the line does not say who ran it, and a run that cannot be told apart from mine "
                   "is not an outside run")
    else:
        names = {str(n).lower() for n in (maintainers(maint_path) or [])}
        if who_by in names:
            out.append("%s maintains this repository, so a run under that login is a dry run of mine, "
                       "not an outside run -- it is refused, and a list that counted it would be "
                       "counting me twice" % who_by)
    entries = shipped_entries(sheet)
    entry = None
    for e in entries:
        if e.get("name") == got["archive"]:
            entry = e
            break
    if entry is None:
        out.append("no line in the published list names %r" % got["archive"])
        return (out, None)
    if got["sha256"] != entry.get("sha256"):
        out.append("the line says %s hashes to %s and the published line says %s: this run was on a "
                   "different file" % (got["archive"], got["sha256"][:16],
                                       (entry.get("sha256") or "")[:16]))
    for field in ("files", "bytes"):
        if str(entry.get(field)) != got[field]:
            out.append("the line says %s=%s and the published line says %s"
                       % (field, got[field], entry.get(field)))
    if not entry.get("tree"):
        out.append("the published line for %s carries no tree, so the tree in this row has nothing "
                   "to be equal to" % got["archive"])
    elif got["tree"] != entry.get("tree"):
        out.append("the line says the tree hashes to %s and the published line says %s"
                   % (got["tree"][:16], entry["tree"][:16]))
    if got["census"] != (entry.get("census") or ""):
        out.append("the line says census %s and the published line says %s"
                   % (got["census"], entry.get("census")))
    said = dict(t.split("=", 1) for t in (entry.get("line") or "").split() if "=" in t)
    if said.get("tool") and got["tool"] != said["tool"]:
        out.append("the line was produced by checker %s and the checker that judged this file was %s: "
                   "a run on another checker is a different question"
                   % (got["tool"], said["tool"]))
    try:
        n_facts, n_refused = int(got["facts"]), int(got["refused"])
    except ValueError:
        return (out + ["facts= and refused= must be whole numbers, got %r and %r"
                       % (got["facts"], got["refused"])], entry)
    if n_refused != 0 or got["verdict"] != "PASS":
        out.append("the run ended %s with %d refusal(s); a failing run of the file is a finding, not "
                   "a check of it" % (got["verdict"], n_refused))
    if n_facts < 4:
        out.append("the line claims %d fact(s) and the smallest honest run of this file prints more "
                   "than that" % n_facts)
    if got.get("host_src") not in HOST_SOURCES:
        out.append("host_src=%r is not one of %s: a name this program was handed is not a name the "
                   "machine gave, and the whole point of the field is that it was not handed to it"
                   % (got.get("host_src"), ", ".join(HOST_SOURCES)))
    # round 94: the name has to come with a place, and the place has to match the kind of name it is
    src, ev, check = got.get("host_src"), got.get("host_ev"), got.get("host_check")
    if ev not in (HOST_EV_REGISTRY, "uuid.getnode", "none"):
        out.append("host_ev=%r is not a place this program reads a machine name from (%s, uuid.getnode, "
                   "none)" % (ev, HOST_EV_REGISTRY))
    elif src == "registry" and ev != HOST_EV_REGISTRY:
        out.append("host_src=registry but host_ev=%s: a registry name has to say which registry value "
                   "it is, or nothing in the line points at the value a reader would recompute" % ev)
    elif src == "mac" and ev != "uuid.getnode":
        out.append("host_src=mac but host_ev=%s: a name taken from the kernel's node address has to "
                   "say so" % ev)
    elif src == "platform" and ev != "none":
        out.append("host_src=platform but host_ev=%s: a machine that could not identify itself has no "
                   "value to point at, and pointing at one would claim it did" % ev)
    if check != "none" and not re.match(r"^[0-9a-f]{16}$", str(check)):
        out.append("host_check=%r is neither `none` nor 16 hex characters" % (check,))
    elif src == "platform" and check != "none":
        out.append("host_src=platform but host_check=%s: the fallback has no underlying value, so a "
                   "commitment to one cannot have been computed" % check)
    elif src in ("registry", "mac") and check == "none":
        out.append("host_src=%s but host_check=none: a value that was read can be committed to, and a "
                   "line that does not is asking to be believed rather than checked" % src)
    if not re.match(r"^[0-9a-f]{16}$", got["host"]):
        out.append("host=%r is not a machine tag (16 hex characters); without one a row cannot be "
                   "told apart from a run of mine on this machine" % got["host"])
    else:
        here = here or host_ident()
        if got["host"] == here[0]:
            # round 96: this machine can be asked, so every part of the claim is held to the answer
            if got.get("host_src") != here[1]:
                out.append("host=%s is this machine's name but host_src=%s: this machine names itself "
                           "from %s, so one of the two was edited"
                           % (got["host"], got.get("host_src"), here[1]))
            if got.get("host_ev") != here[2]:
                out.append("host=%s is this machine's name but host_ev=%s: reading %s here gives %s"
                           % (got["host"], got.get("host_ev"), here[1], here[2]))
            if got.get("host_check") != here[3]:
                out.append("host=%s is this machine's name but host_check=%s: recomputing the value "
                           "here gives %s" % (got["host"], got.get("host_check"), here[3]))
            out.append("this row was produced on the machine that published the file (host %s): that "
                       "is a dry run of mine under a borrowed name, and it is refused here rather than "
                       "counted and explained later" % got["host"])
        elif got.get("host_check") == here[3] and got["host"] != here[0]:
            out.append("host_check=%s is this machine's own commitment to the value, but host=%s is "
                       "not this machine's name: one of the two was edited, and the pair has to agree"
                       % (got["host_check"], got["host"]))
    want = host_bind(got["host"], got.get("host_src"), got.get("host_ev"), got.get("host_check"),
                     got["archive"], got["sha256"], got["by"], got["checked_on"])
    if got.get("host_bind") != want:
        out.append("host_bind=%r is not what these six numbers and this row give (%s): the machine's "
                   "numbers belong to the run they were taken for, and moving a good fingerprint onto "
                   "another archive, login or day is refused here"
                   % (got.get("host_bind"), want))
    if _as_plain_date(got["checked_on"]) is None:
        out.append("checked_on=%r is not an ISO date" % got["checked_on"])
    else:
        pub = _as_plain_date(entry.get("checked_on"))
        if pub is None:
            out.append("the published line carries no readable date, so the run cannot be placed "
                       "after the file it is about")
        elif _as_plain_date(got["checked_on"]) < pub:
            out.append("the line is dated %s and the file was published on %s: a run cannot be older "
                       "than the file" % (got["checked_on"], entry.get("checked_on")))
    return (out, entry)


def ledger_split(rows):
    """Round 96: (value-backed, self-named). Two kinds of machine, and they are never added together.

    A row whose source is `registry` or `mac` points at a value somebody who has that machine can
    recompute; a row whose source is `platform` is a machine that could not identify itself. Counting
    them as one number of "machines" would quietly spend the second kind's weakness on the first kind's
    strength.
    """
    named = [r for r in rows if str(r.get("host_src") or "?") != "platform"]
    bare = [r for r in rows if str(r.get("host_src") or "?") == "platform"]
    return (named, bare)


def _outside_key(entry_row):
    """What makes two outside runs the same run: the file, the login, the day."""
    return (entry_row.get("archive"), entry_row.get("sha256"), entry_row.get("by"),
            entry_row.get("checked_on"))


def _outside_lines(ledger=None):
    p = ledger or OUTSIDE_RUNS
    try:
        raw = io.open(p, encoding="utf-8").read()
    except OSError:
        return ([], None)
    rows = []
    for i, ln in enumerate([l for l in raw.split("\n") if l.strip()], 1):
        try:
            rows.append(json.loads(ln))
        except ValueError as e:
            return ([], ["line %d of %s is not JSON (%s), so nothing after it can be counted"
                         % (i, os.path.basename(p), e)])
    return (rows, None)


def accept_outside_row(line, sheet=None, run=None, ledger=None, maint_path=None):
    """Round 91: a passed row becomes a count, once, and only once.

    The desk in round 90 could say "this line is a run of the file we published, by somebody who is
    not us" and then had nowhere to put it. A verdict that is printed and dropped is not a count; it
    is a remark. This writes it down, and refuses the second copy of the same run: the key is the
    file, the login and the day, so a reader who runs it twice in one afternoon is one reader, and a
    reader who runs it again next month is two observations of the same file, which is worth seeing.

    Returns (problems, row). Nothing is written when `problems` is not empty.
    """
    problems, entry = outside_row_problems(line, sheet=sheet, maint_path=maint_path)
    if problems:
        return (problems + ["nothing was written to %s: a row the desk refused is not a row"
                            % os.path.basename(ledger or OUTSIDE_RUNS)], None)
    got = dict(t.split("=", 1) for t in " ".join(str(line).split()).split()[2:] if "=" in t)
    rows, bad = _outside_lines(ledger)
    if bad:
        return (bad, None)
    for r in rows:
        if _outside_key(r) == _outside_key({"archive": got["archive"], "sha256": got["sha256"],
                                            "by": got["by"], "checked_on": got["checked_on"]}):
            return (["%s already holds this run: the same file, the same login %s, the same day %s. "
                     "Running it twice is not two readers"
                     % (os.path.basename(ledger or OUTSIDE_RUNS), got["by"], got["checked_on"])], None)
    row = {"archive": got["archive"], "sha256": got["sha256"], "by": got["by"],
           "checked_on": got["checked_on"], "tree": got["tree"], "census": got["census"],
           "tool": got["tool"], "facts": int(got["facts"]), "refused": int(got["refused"]),
           "host": got["host"], "host_src": got["host_src"], "host_ev": got["host_ev"],
           "host_check": got["host_check"],
           "accepted_on": _today(), "line": " ".join(str(line).split())}
    p = ledger or OUTSIDE_RUNS
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with io.open(p, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return ([], row)


def outside_ledger_problems(ledger=None, sheet=None, maint_path=None):
    """Round 91: is every counted run still a run of the file we published, by somebody not us?

    Asked again, every round, against the published list as it stands now -- because the list grows
    and the maintainers list can be edited, and a count that was honest when it was written can stop
    being honest without anybody touching the count. Returns (problems, rows).
    """
    rows, bad = _outside_lines(ledger)
    if bad:
        return (bad, [])
    out, seen = [], set()
    names = {str(n).lower() for n in (maintainers(maint_path) or [])}
    for i, r in enumerate(rows, 1):
        if str(r.get("by") or "").lower() in names:
            out.append("line %d counts a run by %s, who maintains this repository: the count includes "
                       "our own dry run" % (i, r.get("by")))
        problems, entry = outside_row_problems(r.get("line") or "", sheet=sheet, maint_path=maint_path)
        for p in problems:
            out.append("line %d: %s" % (i, p))
        k = _outside_key(r)
        if k in seen:
            out.append("line %d repeats the run on line %d: the same file, the same login, the same "
                       "day counted twice" % (i, [j for j, q in enumerate(rows, 1) if _outside_key(q) == k][0]))
        seen.add(k)
    return (out, rows)


def _as_plain_date(s):
    import datetime
    try:
        return datetime.date(*(int(x) for x in str(s).strip().split("-")))
    except (TypeError, ValueError):
        return None


def ship_archive(zip_path, log=None, sheet=None, tool=None, run=None, census=None, fetch=None):
    """Judge the archive, and only then write it into both lists. Returns (problems, line).

    Two lines are written from the same reading: the check line (`orb-archive-check v1`, whose sha256
    is a 16-character prefix) and a shipped line carrying the full digest and the file's name. The
    gate below refuses a record whose archive is not in the shipped list with the same digest, which is
    what stops "a checker ran on some archive" from being read as "the archive a reader gets was
    checked".
    """
    problems, facts = archive_problems(zip_path, run=run)
    if problems:
        return (problems, None)
    problems = census_problems(zip_path, census)
    if problems:
        return (problems, None)
    # Round 89: a record written before the commit is on GitHub names a file that nobody can hold
    # against anything. Round 88 shipped an archive whose note named a commit still only on this
    # machine, and the new leg refused it until the push landed -- the gate noticed, the ship did not.
    # So the ship now asks the same question the reader will ask, and refuses to write a row for a file
    # whose commit GitHub cannot serve. The order that follows is the honest one: push first, ship second.
    tproblems, tfacts = check_tree(zip_path, fetch=fetch)
    if tproblems:
        return (tproblems + ["nothing was written to %s: a record of a file whose commit GitHub cannot "
                             "serve is a record a reader cannot use -- push the commit, then ship"
                             % os.path.basename(sheet or SHIPPED)], None)
    raw = io.open(zip_path, "rb").read()
    full = hashlib.sha256(raw).hexdigest()
    n = _count(zip_path)
    name = os.path.basename(zip_path)
    _, line = record_archive(zip_path, problems, facts, log=log, tool=tool)
    p = sheet or SHIPPED
    os.makedirs(os.path.dirname(p), exist_ok=True)
    carried = archive_census(zip_path) or {}
    with io.open(p, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps({"name": name, "files": n, "bytes": len(raw), "sha256": full,
                            "census": "v%s@%s" % (carried.get("version"),
                                                  (carried.get("commit") or "")[:8]),
                            "tree": (tfacts.get("here") or ""),
                            "tree_at_commit": (tfacts.get("remote") or ""),
                            "checked_on": _today(), "line": line}, ensure_ascii=False) + "\n")
    return ([], line)


def census_expected(path=None):
    """How many files the archive of this tree should hold, or None when the census cannot be read.

    The census counts the record files too, and an archive cannot carry a record of its own digest:
    writing the line changes the file, which changes the digest the line names. So the two record
    files are left out of the archive by name, and the number to hold an archive against is the
    census count minus however many of those two the census actually lists.
    """
    p = path or CENSUS
    try:
        d = json.load(io.open(p, encoding="utf-8"))
    except (OSError, ValueError):
        return None
    n = d.get("files")
    if not isinstance(n, int):
        return None
    entries = d.get("entries") if isinstance(d.get("entries"), dict) else {}
    return n - len([q for q in ARCHIVE_EXCLUDED if q in entries])


def _count(zip_path):
    import zipfile
    with zipfile.ZipFile(zip_path) as z:
        return len(z.namelist())


def _today():
    import datetime
    return datetime.date.today().isoformat()


def record_problems(log=None, tool=None, sheet=None, census=None):
    """Is the last archive check a check of the checker we have, of a file we published?

    Three questions, and the second and third are round 84's: the line was written by this program
    (round 83); the archive it names is in the published list with the same digest, so the file a
    reader gets is the file the record is about; and the file count it read is the count the census
    names, so a record taken against a smaller tree cannot pass as a record of this one.
    Returns (problems, line).
    """
    p = log or ARCHIVE_LOG
    try:
        raw = io.open(p, encoding="utf-8").read()
    except OSError:
        return (["%s is not there: no archive has been run by this program since the record began, so "
                 "the archive a reader gets has never been tested by the code that ships with it"
                 % os.path.basename(p)], None)
    rows = []
    for i, ln in enumerate([l for l in raw.split("\n") if l.strip()], 1):
        try:
            rows.append(json.loads(ln))
        except ValueError as e:
            return (["line %d of %s is not JSON (%s), so nothing after it can be trusted"
                     % (i, os.path.basename(p), e)], None)
    if not rows:
        return (["%s is empty: a file that records nothing is not a record" % os.path.basename(p)], None)
    last = rows[-1]
    line = last.get("line") or ""
    mine = (tool or tool_digest())[:16]
    out = []
    if not line.startswith("orb-archive-check v1"):
        out.append("the last line does not open with `orb-archive-check v1`, so it is not a record this "
                   "program wrote: %r" % line[:80])
        return (out, line)
    given = dict(t.split("=", 1) for t in line.split()[2:] if "=" in t)
    if given.get("tool") != mine:
        out.append("the last archive check was taken by tool %s and this program is %s: the checker "
                   "changed after the last archive was run, so the archive a reader gets has not been "
                   "tested by the code that ships with it -- build an archive and run --check-archive "
                   "--record" % (given.get("tool"), mine))
    if given.get("verdict") != "PASS" or given.get("refused") not in (None, "0"):
        out.append("the last archive check ended %s with %s refusal(s); a recorded failure is not a "
                   "closing criterion" % (given.get("verdict"), given.get("refused")))
    # Round 84: the record has to name a file that was published, with the digest this tree keeps.
    name = last.get("archive") or ""
    prefix = given.get("sha256") or ""
    entries = shipped_entries(sheet)
    same_name = [e for e in entries if e.get("name") == name]
    if not entries:
        out.append("%s is not there or empty: no archive has been published from this tree, so a "
                   "record of a check names a file no reader can be given"
                   % os.path.basename(sheet or SHIPPED))
    elif not same_name:
        out.append("the record names %r, which is not in %s (it lists %s): the file that was checked "
                   "is not the file that was published"
                   % (name, os.path.basename(sheet or SHIPPED),
                      ", ".join(sorted(e.get("name") or "?" for e in entries))[:200]))
    else:
        last_entry = same_name[-1]
        full = last_entry.get("sha256") or ""
        if not prefix or not full.startswith(prefix):
            out.append("the record says sha256=%s and %s says %s: the published file is not the file "
                       "this record read" % (prefix or "nothing",
                                             os.path.basename(sheet or SHIPPED), full[:16] or "nothing"))
        if last_entry.get("bytes") is not None and str(last_entry.get("bytes")) != given.get("bytes"):
            out.append("the record says bytes=%s and the published entry says %s"
                       % (given.get("bytes"), last_entry.get("bytes")))
    want = census_expected(census)
    got = given.get("files")
    if want is None:
        out.append("%s cannot be read, so the record's file count has nothing to agree with"
                   % os.path.basename(census or CENSUS))
    elif got != str(want):
        out.append("the record read %s file(s) and the census names %d once the two record files it "
                   "cannot carry are left out: the archive in the record was taken from a different "
                   "tree than this one" % (got, want))
    # Round 86: the shipping gate only compared the census once, at the till. The line now says which
    # census the file carries, so the agreement can be re-judged later, without the file in hand.
    named = tree_census(census)
    says = (same_name[-1].get("census") if same_name else None) or ""
    here = "v%s@%s" % (named.get("version"), (named.get("commit") or "")[:8]) if named else ""
    if not says:
        out.append("the published entry does not say which census the file carries, so the numbers a "
                   "reader takes out of it cannot be held against this tree: ship the archive again "
                   "with this program")
    elif here and says != here:
        out.append("the published file carries census %s and this tree names %s: the file was true of "
                   "a tree this one is not, and a reader reading its counts would be reading that "
                   "tree's counts" % (says, here))
    return (out, line)


def ledger_problems(path=None, known=None, **kw):
    """What is wrong with the ledger. Returns (problems, rows, unchecked).

    Three things are checked per row: it is the schema and shape this program writes; re-judging
    its receipt with its own actor still gives the standing word it records; and the digest of the
    maintainers list it names is one that file has actually had. The third is the one that matters
    after an edit: a row that says `outside` against a list version that never existed is a row
    rewritten after the fact, and a list that changed since a row was written is named whether or
    not the change flipped anybody's standing.

    `known` is the list of digests the maintainers file has had, from whichever source the caller
    could actually read. When it is None nothing is known about the list's history, and the third
    check is not answered for that row -- it goes in `unchecked` and is counted, never resolved into
    either a clean bill or an accusation. Zero rows is not a problem; an unreadable ledger is.
    """
    p = path or LEDGER
    try:
        raw = io.open(p, encoding="utf-8").read()
    except OSError:
        return (["the ledger %s cannot be read; zero rows and an unreadable ledger look the same "
                 "here" % os.path.basename(p)], 0, [])
    lines = [l for l in raw.split("\n") if l.strip()]
    rows, out, unchecked = [], [], []
    now = maintainers_digest(kw.get("maint_path"))
    if known is not None and now and now not in known:
        out.append("the list on disk is %s, and that is not one of the %d version(s) this history "
                   "carries -- either it was edited and not committed, or the published history has "
                   "fallen behind it" % (now, len(known)))
    for i, line in enumerate(lines, 1):
        try:
            r = json.loads(line)
        except ValueError as e:
            out.append("line %d is not JSON (%s)" % (i, e))
            continue
        rows.append(r)
        if r.get("schema") != "orb-answer-receipt/2":
            out.append("line %d says schema %r; this program writes orb-answer-receipt/2"
                       % (i, r.get("schema")))
        facts = judge(r.get("receipt") or "", r.get("actor") or "", **kw)
        bad = [n for n, ok, _w in facts if not ok]
        standing = who(r.get("actor"), kw.get("maint_path"))[0]
        if r.get("standing") != standing:
            out.append("line %d records standing %r; judged now it is %r"
                       % (i, r.get("standing"), standing))
        if r.get("verdict") == "accepted" and bad:
            out.append("line %d is recorded accepted, and it now fails: %s" % (i, "; ".join(bad)))
        said = ((r.get("judged_against") or {}).get("sha256_16") or "")
        if not said:
            out.append("line %d names no maintainers digest, so which list judged it cannot be known"
                       % i)
        elif known is None:
            unchecked.append(i)
        elif said not in known:
            out.append("line %d names maintainers digest %s, which this file has never had"
                       % (i, said))
        elif said != now:
            out.append("line %d was judged against maintainers digest %s; the file is now %s -- the "
                       "list changed after the row was written" % (i, said, now or "missing"))
    return out, len(rows), unchecked


def selftest():
    import tempfile
    checks = []

    def c(name, ok):
        checks.append((name, ok))

    tmp = tempfile.mkdtemp()
    ad = os.path.join(tmp, "answers")
    kd = os.path.join(tmp, "keys")
    os.makedirs(ad)
    os.makedirs(kd)
    body = b'{"row": "an answer for the test"}'
    open(os.path.join(ad, "demo.json"), "wb").write(body)
    sha = hashlib.sha256(body).hexdigest()[:16]

    der = bytes.fromhex("302a300506032b6570032100d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a")
    import base64
    open(os.path.join(kd, "k.pub.pem"), "wb").write(
        b"-----BEGIN PUBLIC KEY-----\n" + base64.encodebytes(der) + b"-----END PUBLIC KEY-----\n")
    kid = "ed25519:" + hashlib.sha256(der).hexdigest()[:16]

    mp = os.path.join(tmp, "maintainers.json")
    json.dump({"logins": ["zhaoxinghua09-cell"]}, open(mp, "w"))

    good = ("orb-answer-check v1 facts=10 refused=0 verdict=PASS key=%s answer_sha256=%s "
            "history=not-checked" % (kid, sha))
    kw = dict(answers_dir=ad, keys_dir=kd, maint_path=mp)

    def refused(line, actor="someone-else", **extra):
        return any(not ok for _n, ok, _w in judge(line, actor, **kw, **extra))

    c("a complete receipt from a stranger is accepted", not refused(good))
    c("the same receipt from a maintainer is refused as our own run",
      refused(good, actor="zhaoxinghua09-cell"))
    c("the same receipt with no login at all is refused",
      refused(good, actor=""))
    c("a receipt for an answer we never shipped is refused",
      refused(good.replace(sha, "0" * 16)))
    c("a receipt naming a key we never published is refused",
      refused(good.replace(kid, "ed25519:" + "0" * 16)))
    c("a receipt that does not say history was not checked is refused",
      refused(good.replace("history=not-checked", "history=checked")))
    c("a receipt whose verdict contradicts its refusal count is refused",
      refused(good.replace("verdict=PASS", "verdict=FAIL")))
    c("a receipt claiming more facts than any run can produce is refused",
      refused(good.replace("facts=10", "facts=99")))
    c("a receipt with the fields in another order is refused",
      refused("orb-answer-check v1 refused=0 facts=10 verdict=PASS key=%s answer_sha256=%s "
              "history=not-checked" % (kid, sha)))
    c("a line that is not a receipt at all is refused", refused("I checked it, it's fine"))
    c("an empty line is refused", refused("   "))
    c("a receipt with extra whitespace is read, because a copy-paste is not a defect",
      not refused("  " + good.replace(" ", "   ") + "  "))
    c("a FAIL receipt with a non-zero refused count is read without being called malformed",
      not refused(good.replace("facts=10", "facts=9").replace("refused=0", "refused=1")
                  .replace("verdict=PASS", "verdict=FAIL")))
    c("the ledger row of an accepted stranger receipt says outside",
      row(good, "someone-else", **kw)["standing"] == OUTSIDE and row(good, "someone-else", **kw)["verdict"] == "accepted")
    c("the ledger row of a maintainer receipt says own dry run, and is refused",
      row(good, "zhaoxinghua09-cell", **kw)["standing"] == OWN and row(good, "zhaoxinghua09-cell", **kw)["verdict"] == "refused")
    c("a missing maintainers file makes every receipt ours, not outside",
      who("someone-else", os.path.join(tmp, "nope.json"))[0] == OUTSIDE and
      who("", None)[0] == "unattributed")

    # the ledger, and the list that decides who is outside
    dig = maintainers_digest(mp)
    r_good = row(good, "someone-else", **kw)
    c("the ledger row names the maintainers digest it was judged against",
      r_good["judged_against"]["sha256_16"] == dig and r_good["schema"] == "orb-answer-receipt/2")
    led = os.path.join(tmp, "ledger.jsonl")
    io.open(led, "w", encoding="utf-8", newline="\n").write(json.dumps(r_good) + "\n")

    def ledger_ok(rows, known=(dig,)):
        io.open(led, "w", encoding="utf-8", newline="\n").write(
            "".join(json.dumps(r) + "\n" for r in rows))
        return ledger_problems(led, known=known, **kw)

    c("a ledger with one honest outside row is clean", ledger_ok([r_good])[0] == [])
    c("a zero-row ledger is not a problem, and is counted as zero",
      ledger_ok([]) == ([], 0, []))
    r = json.loads(json.dumps(r_good)); r["standing"] = OWN
    c("a row that says own dry run about a stranger is refused",
      any("records standing" in x for x in ledger_ok([r])[0]))
    r = json.loads(json.dumps(r_good)); r["verdict"] = "accepted"; r["receipt"] = "orb-answer-check v1 nope"
    c("a row recorded accepted whose receipt no longer parses is refused",
      any("now fails" in x for x in ledger_ok([r])[0]))
    r = json.loads(json.dumps(r_good)); r["judged_against"]["sha256_16"] = "0" * 16
    c("a row naming a maintainers digest this file never had is refused",
      any("never had" in x for x in ledger_ok([r])[0]))
    r = json.loads(json.dumps(r_good)); r["schema"] = "orb-answer-receipt/1"
    c("a row in the older schema is refused, so the field cannot be skipped by citing history",
      any("schema" in x for x in ledger_ok([r])[0]))
    r = json.loads(json.dumps(r_good)); r.pop("judged_against")
    c("a row with no maintainers digest is refused", any("no maintainers digest" in x for x in ledger_ok([r])[0]))
    json.dump({"logins": ["zhaoxinghua09-cell", "second-maintainer"]}, open(mp, "w"))
    c("an edited maintainers list makes the older row say the list changed, but not that it lied",
      any("the list changed after the row was written" in x for x in ledger_ok([r_good])[0])
      and not any("never had" in x for x in ledger_ok([r_good])[0]))
    c("a row that is not JSON is refused by line number",
      any("not JSON" in x for x in
          (io.open(led, "w", encoding="utf-8", newline="\n").write("not json\n"),
           ledger_problems(led, known=(dig,), **kw))[1][0]))
    c("git history is read when it can be, and said to be unchecked when it cannot",
      maintainers_history(os.path.join(tmp, "nowhere")) is None)

    # a history nobody could read is not a history in which nothing happened
    probs, n, un = ledger_ok([r_good], known=None)
    c("with no readable history the row is neither accused nor cleared: counted as unchecked",
      probs == [] and n == 1 and un == [1])
    probs, n, un = ledger_ok([r_good], known=("0" * 16,))
    c("with a readable history that does not hold the digest, the row is accused",
      any("never had" in x for x in probs) and un == [])

    # the published digest list, so a copy with no .git in it can still be checked
    hp = os.path.join(tmp, "history.json")
    now_dig = maintainers_digest(mp)
    json.dump({"schema": "orb-maintainers-history/1",
               "versions": [{"commit": "1" * 40, "date": "2026-12-02", "sha256_16": now_dig,
                             "logins": ["zhaoxinghua09-cell", "second-maintainer"]},
                            {"commit": "0" * 40, "date": "2026-12-01", "sha256_16": dig,
                             "logins": ["zhaoxinghua09-cell"]}]},
              open(hp, "w"), ensure_ascii=False)
    c("a published digest list is read back as the versions it names", read_history(hp) == [now_dig, dig])
    c("a published list reaches the same verdict a working copy with git reaches",
      ledger_ok([r_good], known=read_history(hp))[0] == ledger_ok([r_good], known=(now_dig, dig))[0]
      and not any("never had" in x for x in ledger_ok([r_good], known=read_history(hp))[0]))
    c("a published list holding only the row's version still calls the change a change",
      any("the list changed" in x for x in ledger_problems(led, known=(dig,), **kw)[0]))
    io.open(hp, "w", encoding="utf-8").write("{not json")
    c("an unreadable published list is None, so the caller must say unchecked",
      read_history(hp) is None)
    c("a published list with no versions at all is None too, not an empty history",
      (json.dump({"schema": "orb-maintainers-history/1", "versions": []}, open(hp, "w")),
       read_history(hp))[1] is None)

    # and the writer, against a real repository made for the purpose
    import subprocess
    repo = os.path.join(tmp, "repo")
    os.makedirs(os.path.join(repo, "trust"))
    mpath = os.path.join(repo, "trust", "maintainers.json")
    git = ["git", "-C", repo, "-c", "user.name=T", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
    json.dump({"logins": ["a"]}, open(mpath, "w"))
    ok_git = subprocess.run(git[:3] + ["init", "-q"], capture_output=True).returncode == 0
    if ok_git:
        subprocess.run(git[:3] + ["add", "-A"], capture_output=True)
        subprocess.run(git + ["commit", "-q", "-m", "one"], capture_output=True)
        json.dump({"logins": ["a", "b"]}, open(mpath, "w"))
        subprocess.run(git[:3] + ["add", "-A"], capture_output=True)
        subprocess.run(git + ["commit", "-q", "-m", "two"], capture_output=True)
        vers = maintainers_versions(repo, mpath)
        c("the writer reads every version of the list, newest first",
          vers is not None and len(vers) == 2 and vers[0][3] == ["a", "b"] and vers[1][3] == ["a"])
        outp, wrote = write_history(os.path.join(repo, "h.json"), root=repo, maint_path=mpath)
        back = read_history(outp)
        c("what the writer published reads back as the same two digests, in the same order",
          back is not None and len(back) == 2 and back == [v[2] for v in vers])
        c("the published versions carry a commit and a date, so a stranger can rebuild the file",
          all(len(v.get("commit", "")) == 40 and v.get("date") for v in
              json.loads(io.open(outp, encoding="utf-8").read())["versions"]))
        c("a directory that is not a repository writes nothing and says so",
          write_history(os.path.join(tmp, "x.json"), root=os.path.join(tmp, "nowhere"))[1] is None)
        ok, why, pub, live = history_drift(outp, root=repo, maint_path=mpath)
        c("a published list that matches git is called current, and counted on both sides",
          ok and pub == live == 2)
        json.dump({"logins": ["a", "b", "c"]}, open(mpath, "w"))
        subprocess.run(git[:3] + ["add", "-A"], capture_output=True)
        subprocess.run(git + ["commit", "-q", "-m", "three"], capture_output=True)
        ok, why, pub, live = history_drift(outp, root=repo, maint_path=mpath)
        c("a list that gained a version behind the published file is called stale, by count",
          (not ok) and pub == 2 and live == 3 and "--write-history" in why)
        ok, why, pub, live = history_drift(os.path.join(tmp, "absent.json"), root=repo,
                                           maint_path=mpath)
        c("a published file that is not there is stale, not current", not ok and pub is None)

        # the plain call: the strongest history this copy can read, and the name of it
        known, src, why = history_for_ledger(root=repo, published=outp, maint_path=mpath)
        c("with a working copy the plain call uses git and says so",
          src == "git" and known == [v[2] for v in maintainers_versions(repo, mpath)])
        known, src, why = history_for_ledger(root=os.path.join(tmp, "nowhere"), published=outp,
                                            maint_path=mpath)
        c("with no git the plain call falls back to the published list, and names it",
          src == "the published list" and known == [v[2] for v in vers])
        known, src, why = history_for_ledger(root=os.path.join(tmp, "nowhere"),
                                             published=os.path.join(tmp, "absent.json"),
                                             maint_path=mpath)
        c("with neither source the plain call returns nothing and says which two it tried",
          known is None and src == "neither source" and "git" in why)
        probs, n, un = ledger_ok([r_good], known=("f" * 16,))
        live = maintainers_digest(mp)
        c("a history that does not carry the list now on disk is refused once, naming the digest",
          sum(1 for x in probs if "the list on disk is" in x) == 1
          and any(live in x for x in probs) and un == [])
        c("a history that does carry it adds no such line", not any(
            "the list on disk is" in x for x in ledger_ok([], known=(live,))[0]))

        # two readings of the same ledger, and what they owe each other
        hboth = os.path.join(repo, "both.json")
        write_history(hboth, root=repo, maint_path=mpath)
        io.open(led, "w", encoding="utf-8", newline="\n").write(json.dumps(r_good) + "\n")
        readings, diffs = two_readings(led, root=repo, published=hboth, maint_path=mpath)
        c("with both sources readable there are two readings", len(readings) == 2)
        c("two readings that reach the same answer disagree about nothing", diffs == [])
        stale = json.loads(io.open(hboth, encoding="utf-8").read())
        repo_live = maintainers_digest(mpath)
        stale["versions"] = [v for v in stale["versions"] if v["sha256_16"] != repo_live]
        json.dump(stale, open(hboth, "w"))
        readings, diffs = two_readings(led, root=repo, published=hboth, maint_path=mpath)
        c("a published list that has fallen behind makes the two readings disagree, and says which one",
          len(diffs) >= 1 and any(x.startswith("only the published list refuses") for x in diffs))
        c("the reading that is short says so rather than clearing the row",
          any(r[0] == "the published list" and any("the list on disk is" in p for p in r[2])
              for r in readings))
        readings, diffs = two_readings(led, root=os.path.join(tmp, "nowhere"), published=hboth,
                                       maint_path=mpath)
        c("with one source there is one reading and no claim of agreement", len(readings) == 1 and diffs == [])

        # the credential: one line, and a second copy of the program that must agree with it
        line = credential(readings, diffs)
        c("a single-source reading carries agree=n/a, because one reading is not agreement",
          "agree=n/a" in line and "sources=1" in line and "published=" in line)
        c("a credential taken here is re-derived here without a single refused field",
          credential_problems(line, readings, diffs) == [])
        c("the same reading digests to the same value twice",
          reading_digest(["a"], [], 0, []) == reading_digest(["a"], [], 0, []))
        c("a reading with one more problem digests differently",
          reading_digest(["a"], [], 0, []) != reading_digest(["a"], ["x"], 0, []))
        c("the canonical form does not depend on the order the lists were built in",
          reading_digest(["b", "a"], ["y", "x"], 2, [3, 1])
          == reading_digest(["a", "b"], ["x", "y"], 2, [1, 3]))
        c("a doctored digest is refused by the name of the field it is in",
          any("published= digest" in x for x in credential_problems(
              line.replace("published=", "published=0000", 1), readings, diffs)))
        c("a line that claims agreement this copy does not find is refused on the agree field",
          any("agree=" in x for x in credential_problems(
              line.replace("agree=n/a", "agree=yes"), readings, diffs)))
        c("a line that is not a credential at all is refused before any field is read",
          credential_problems("orb-answer-check v1 rows=0", readings, diffs) != [])

        # the line, published in the tree so the archive carries it
        dpath = os.path.join(tmp, "dual.txt")
        got, wline = write_dual(dpath, root=os.path.join(tmp, "nowhere"), published=hboth,
                                maint_path=mpath, ledger=led)
        c("the writer writes the line it computed, and says which sources it could see",
          got == dpath and wline.startswith(CRED) and "sources=" in wline)
        c("what it published reads back as current, with no field refused",
          check_dual(dpath, root=os.path.join(tmp, "nowhere"), published=hboth, maint_path=mpath,
                     ledger=led) == ([], wline, []))
        c("the file carries its own warning that a digest proves the reading, not the source",
          "not prove" in io.open(dpath, encoding="utf-8").read()
          and "digests of readings, not of sources" in io.open(dpath, encoding="utf-8").read())
        io.open(dpath, "a", encoding="utf-8").write(wline.replace("rows=", "rows=9") + "\n")
        probs, _l, _u = check_dual(dpath, root=os.path.join(tmp, "nowhere"), published=hboth,
                                   maint_path=mpath, ledger=led)
        c("a file stating a second, different line does not state a reading",
          any("two lines" in x or "2 lines" in x for x in probs))
        io.open(dpath, "w", encoding="utf-8").write("orb-ledger-dual\nnothing to recompute\n")
        probs, _l, _u = check_dual(dpath, root=os.path.join(tmp, "nowhere"), published=hboth,
                                   maint_path=mpath, ledger=led)
        c("a file with no line in it is refused rather than read as agreement",
          any("carries no line" in x for x in probs))
        probs, line, _u = check_dual(os.path.join(tmp, "absent-dual.txt"),
                                     root=os.path.join(tmp, "nowhere"), published=hboth,
                                     maint_path=mpath, ledger=led)
        c("a published line that is not there is refused out loud, not passed over",
          any("is not there" in x for x in probs) and line is None)

        # a weaker copy: the archive can read one source, the line was written where there were two
        io.open(dpath, "w", encoding="utf-8").write(
            "orb-ledger-dual\n" + wline.replace("sources=1", "sources=2")
            .replace("agree=n/a", "agree=yes").replace("published=", "git=" + "458f7b2871790cce"
                                                       + " published=", 1) + "\n")
        probs, _l, unp = check_dual(dpath, root=os.path.join(tmp, "nowhere"), published=hboth,
                                    maint_path=mpath, ledger=led)
        c("a line written where two sources were readable is not called stale by a copy that reads one",
          probs == [] and sorted(unp) == ["agree", "git", "sources"])
        c("the fields the weaker copy cannot see are named rather than passed over",
          all(x in unp for x in ("git", "sources", "agree")))
        bad = wline.replace("sources=1", "sources=2").replace("agree=n/a", "agree=yes")
        bad = bad.replace("published=", "git=458f7b2871790cce published=", 1)
        bad = " ".join("rows=3" if t.startswith("rows=") else t for t in bad.split())
        io.open(dpath, "w", encoding="utf-8").write("orb-ledger-dual\n" + bad + "\n")
        probs, _l, unp = check_dual(dpath, root=os.path.join(tmp, "nowhere"), published=hboth,
                                    maint_path=mpath, ledger=led)
        c("a weaker copy still refuses a field it can derive, like the row count", probs != [])
        bad2 = wline.replace("sources=1", "sources=2").replace("agree=n/a", "agree=yes")
        bad2 = bad2.replace("published=", "git=458f7b2871790cce published=", 1)
        bad2 = bad2.replace("published=" + "".join(
            t.split("=", 1)[1] for t in bad2.split() if t.startswith("published=")), "published=deadbeefdeadbeef")
        io.open(dpath, "w", encoding="utf-8").write("orb-ledger-dual\n" + bad2 + "\n")
        probs, _l, _u = check_dual(dpath, root=os.path.join(tmp, "nowhere"), published=hboth,
                                   maint_path=mpath, ledger=led)
        c("a weaker copy refuses a digest it can derive, so the archive is a real check",
          any("published= digest" in x for x in probs))
    else:
        c("a directory that is not a repository writes nothing and says so",
          write_history(os.path.join(tmp, "x.json"), root=os.path.join(tmp, "nowhere"))[1] is None)

    # -- the archive is run by itself -------------------------------------------------------------
    import zipfile

    def mkzip(names, tag="a", files=None, inv=True, version=250, commit=""):
        p = os.path.join(tmp, "arc-%s.zip" % tag)
        total = len(names) + (1 if inv else 0)
        with zipfile.ZipFile(p, "w") as z:
            for n in names:
                z.writestr(n, "x\n" if not n.endswith("ledger-dual.txt") else
                           "orb-ledger-dual\n%s rows=0 sources=2 agree=yes git=aa published=bb\n" % CRED)
            if inv:
                z.writestr("publish/inventory.json",
                           json.dumps({"files": files if files is not None else total,
                                       "version": version,
                                       **({"commit": commit} if commit else {})}))
        return p

    def canned(dual_word="current in this copy's part", ledger_rc=0, rubber=False):
        def run(cmd, cwd):
            if cmd[1] == "--check-dual":
                raw = io.open(os.path.join(cwd, "outward", "ledger-dual.txt"), encoding="utf-8").read()
                if rubber:
                    return (0, "published line: current -- %s rows=0\n" % CRED)
                if "rows=999" in raw or "published=deadbeefdeadbeef" in raw:
                    return (1, "  REFUSED the line says rows=999\npublished line: STALE -- %s\n" % CRED)
                return (0, "published line: %s -- %s rows=0\n" % (dual_word, CRED))
            return (ledger_rc, "ledger: 0 rows\n")
        return run

    good = mkzip(["receipts/answer_receipt.py", "outward/ledger-dual.txt"], "good")
    probs, facts = archive_problems(good, run=canned())
    c("an archive whose copy judges itself, admits it reads one source and refuses the two doctors passes",
      probs == [] and len(facts) >= 4)
    probs, _f = archive_problems(mkzip(["receipts/answer_receipt.py", "outward/ledger-dual.txt", ".git/config"], "git"), run=canned())
    c("an archive carrying `.git` is refused rather than run: it is not the copy a reader gets",
      any(".git" in x for x in probs))
    probs, _f = archive_problems(mkzip(["receipts/answer_receipt.py"], "nodual"), run=canned())
    c("an archive with no published line is refused before anything is run",
      any("ledger-dual.txt" in x for x in probs))
    probs, _f = archive_problems(mkzip(["receipts/answer_receipt.py", "outward/ledger-dual.txt"], "stale"), run=canned("STALE"))
    c("a copy that calls its own line stale is not accepted", probs != [])
    probs, _f = archive_problems(mkzip(["receipts/answer_receipt.py", "outward/ledger-dual.txt"], "strong"), run=canned("current"))
    c("a copy that prints the strong word without admitting it reads fewer sources is refused",
      any("fewer sources" in x for x in probs))
    probs, _f = archive_problems(mkzip(["receipts/answer_receipt.py", "outward/ledger-dual.txt"], "rubber"), run=canned(rubber=True))
    c("a check inside the archive that passes a doctored line is called a rubber stamp",
      any("rubber stamp" in x for x in probs))
    probs, _f = archive_problems(os.path.join(tmp, "nope.zip"), run=canned())
    c("a path that is not there is refused, and a file that is not a zip is refused by name",
      probs != [] and archive_problems(good + ".txt", run=canned())[0] != [])
    probs, _f = archive_problems(mkzip(["receipts/answer_receipt.py", "outward/ledger-dual.txt"], "short", files=99), run=canned())
    c("an archive with fewer files than the census names is refused: a missing file is a different tree",
      any("a file is missing" in x for x in probs))
    probs, _f = archive_problems(mkzip(["receipts/answer_receipt.py", "outward/ledger-dual.txt"], "extra", files=2), run=canned())
    c("an archive with a file the census does not name is refused too, not called a bonus",
      any("does not know about" in x for x in probs))
    probs, _f = archive_problems(mkzip(["receipts/answer_receipt.py", "outward/ledger-dual.txt"], "noinv", inv=False), run=canned())
    c("an archive with no census file is refused before the count can be called unchecked",
      any("inventory.json" in x for x in probs))
    zp, n, bad = make_archive(os.path.join(tmp, "made.zip"))
    with zipfile.ZipFile(zp) as z:
        names = z.namelist()
    c("the archive we build carries the tracked files and no `.git`",
      not bad and n > 100 and "receipts/answer_receipt.py" in names
      and not any(x == ".git" or x.startswith(".git/") for x in names))

    # -- the record of the last archive check, and what makes it current ---------------------------
    alog = os.path.join(tmp, "archive-checks.jsonl")
    sheet = os.path.join(tmp, "shipped.jsonl")
    cen = os.path.join(tmp, "inventory.json")

    def census_at(n, names=(), version=250):
        io.open(cen, "w", encoding="utf-8").write(json.dumps(
            {"files": n, "entries": {k: "x" for k in names}, "version": version}))

    census_at(_count(zp))
    probs, _l = record_problems(log=alog, sheet=sheet, census=cen)
    c("with no record at all the gate refuses, because an archive nobody recorded was never run",
      any("is not there" in x for x in probs))
    io.open(alog, "w", encoding="utf-8").close()
    probs, _l = record_problems(log=alog, sheet=sheet, census=cen)
    c("an empty record is refused: a file that records nothing is not a record",
      any("is empty" in x for x in probs))
    _p, line = record_archive(zp, [], [("x", True, "y")], log=alog, tool="0123456789abcdef")
    c("the record names the tool that took the reading, and the archive it read",
      "tool=0123456789abcdef" in line and "verdict=PASS" in line)
    probs, _l = record_problems(log=alog, tool="0123456789abcdef", sheet=sheet, census=cen)
    c("a record of a check is not current when no archive has been published from this tree, and the "
      "refusal names the list that is missing", any("shipped.jsonl" in x or "no archive has been "
                                                   "published" in x for x in probs))
    probs, _l = record_problems(log=alog, tool="fedcba9876543210", sheet=sheet, census=cen)
    c("a record taken by an older checker is not current, and the refusal names both digests",
      any("0123456789abcdef" in x and "fedcba9876543210" in x for x in probs))

    # -- round 84: the record has to name a file that was published -------------------------------
    # -- round 85: and that file has to carry the census this tree names ---------------------------
    # Round 89: shipping now asks GitHub about the commit the copy names, so this fixture says which
    # commit it is a copy of -- in the zip comment, the way a real archive does. Changing the census
    # inside it instead would move the numbers the next four checks are about.
    zp_ship = mkzip(["receipts/answer_receipt.py", "outward/ledger-dual.txt"], "shipok")
    _here, _b = archive_files(zp_ship)
    with zipfile.ZipFile(zp_ship, "a") as _z:
        _z.comment = ("%s commit=%s tree=%s files=%d"
                      % (SOURCE_PREFIX, "c" * 40, _tree_of(_here), len(_here))).encode("utf-8")
    census_at(_count(zp_ship))
    pr, _l = ship_archive(mkzip(["receipts/answer_receipt.py", "outward/ledger-dual.txt"], "old", version=249),
                          log=alog, sheet=sheet, run=canned(), census=cen)
    c("an archive whose own census is an older version is refused before anything is written",
      pr != [] and any("v249" in x and "v250" in x for x in pr) and not shipped_entries(sheet))
    pr, _l = ship_archive(zp_ship, log=alog, sheet=sheet, run=canned(), census=os.path.join(tmp, "nocen.json"))
    c("an archive that agrees with a tree whose census cannot be read is refused, not assumed right",
      pr != [] and any("cannot be read" in x for x in pr))
    def reachable(zip_path):
        """A stand-in for GitHub that serves exactly the files this zip carries."""
        here, _b = archive_files(zip_path)
        entries = [{"path": k, "mode": v[0], "type": "blob", "sha": v[1]} for k, v in here.items()]

        def fetch(url, timeout=25):
            if "/git/commits/" in url:
                return {"tree": {"sha": "T" * 40}}
            return {"tree": entries}
        return fetch

    pr_shipped, line_shipped = ship_archive(zp_ship, log=alog, sheet=sheet, run=canned(), census=cen,
                                            fetch=reachable(zp_ship))
    ent = shipped_entries(sheet)[-1] if shipped_entries(sheet) else {}
    c("shipping checks the archive and publishes it with the full digest, not the 16-character prefix",
      pr_shipped == [] and line_shipped and len(ent.get("sha256") or "") == 64
      and ent.get("name") == os.path.basename(zp_ship) and ent.get("files") == _count(zp_ship))
    probs, line = record_problems(log=alog, sheet=sheet, census=cen)
    c("a record whose archive is published with the same digest and whose count meets the census is "
      "current", probs == [])
    probs, _l = record_problems(log=alog, sheet=os.path.join(tmp, "nothing.jsonl"), census=cen)
    c("a published list that is not there is refused, not read as agreement",
      any("nothing.jsonl" in x for x in probs))
    os.rename(sheet, sheet + ".keep")
    io.open(sheet, "w", encoding="utf-8").write(
        json.dumps({"name": "some-other-build.zip", "files": _count(zp_ship),
                    "bytes": os.path.getsize(zp_ship), "sha256": "0" * 64}) + "\n")
    probs, _l = record_problems(log=alog, sheet=sheet, census=cen)
    c("a record naming an archive the published list does not hold is refused, and the refusal names "
      "what the list does hold", any("some-other-build.zip" in x for x in probs))
    io.open(sheet, "w", encoding="utf-8").write(
        json.dumps({"name": os.path.basename(zp_ship), "files": _count(zp_ship),
                    "bytes": os.path.getsize(zp_ship), "sha256": "f" * 64}) + "\n")
    probs, _l = record_problems(log=alog, sheet=sheet, census=cen)
    c("the same name with a different digest is refused: the published file is not the file the "
      "record read", any("not the file this record read" in x for x in probs))
    os.replace(sheet + ".keep", sheet)
    census_at(_count(zp_ship) + 3)
    probs, _l = record_problems(log=alog, sheet=sheet, census=cen)
    c("a record whose count disagrees with the census is refused, with both numbers named",
      any("census names" in x for x in probs))
    census_at(_count(zp_ship))
    os.remove(cen)
    probs, _l = record_problems(log=alog, sheet=sheet, census=cen)
    c("with no census the count is refused rather than called unchecked",
      any("cannot be read" in x for x in probs))
    census_at(_count(zp_ship))
    tally = os.path.join(tmp, "tally.json")
    io.open(tally, "w", encoding="utf-8").write(json.dumps({"files": 4, "version": 250}))
    c("and the same two numbers over a census that counts a different tree is refused by name",
      any("same version" in x for x in census_problems(zp_ship, tally)))

    # -- round 86: the re-judgement, and the file in a reader's hands ---------------------------------
    ents = shipped_entries(sheet)
    c("the published entry says which census the file carries, so the agreement can be re-judged "
      "without the file", (ents[-1].get("census") or "").startswith("v250@"))
    probs, _l = record_problems(log=alog, sheet=sheet, census=cen)
    c("a record whose file carries this tree's census is current", probs == [])
    census_at(_count(zp_ship), version=251)
    probs, _l = record_problems(log=alog, sheet=sheet, census=cen)
    c("after one more freeze the same record is refused, and both censuses are named: the file's "
      "counts belong to the tree it was taken from",
      any("v250@" in x and "v251@" in x for x in probs))
    census_at(_count(zp_ship))
    keep = sheet + ".r86"
    os.rename(sheet, keep)
    io.open(sheet, "w", encoding="utf-8").write(json.dumps(
        {k: v for k, v in ents[-1].items() if k != "census"}) + "\n")
    probs, _l = record_problems(log=alog, sheet=sheet, census=cen)
    c("an entry from before the change is refused for not saying which census its file carries, "
      "rather than passed on silence", any("does not say which census" in x for x in probs))
    os.remove(sheet)
    os.rename(keep, sheet)
    c("a file in a reader's hands that is byte-for-byte the recorded one passes the reader's check",
      check_against(zp_ship, sheet=sheet, census=cen, run=canned()) == [])
    c("and it passes because the copy judged itself as well: with the record taken out of the way, "
      "the file still has to survive its own check",
      check_against(zp_ship, sheet=sheet, census=cen, run=canned()) == []
      and check_against(zp_ship, sheet=sheet, census=cen, run=canned("STALE")) != [])
    probs = check_against(zp_ship, sheet=sheet, census=cen, run=canned("STALE"))
    c("a copy whose own published line says STALE is refused by the reader's check, and the refusal "
      "says it is the copy inside talking, not this tree",
      any("does not pass its own check" in x for x in probs))
    probs = check_against(mkzip(["receipts/answer_receipt.py", "outward/ledger-dual.txt"], "rs87", files=99),
                          sheet=sheet, census=cen, run=canned())
    c("a file the record does not name is refused before either leg runs, and the record's names are "
      "listed", any("rs87.zip" in x and "shipok.zip" in x for x in probs))
    # The leg that matters: a list that agrees with a file the file itself will not stand behind.
    d = os.path.join(tmp, "doctored")
    os.makedirs(d, exist_ok=True)
    doc = os.path.join(d, "shipok.zip")
    with zipfile.ZipFile(doc, "w") as z:
        z.writestr("receipts/answer_receipt.py", "x\n")
        z.writestr("outward/ledger-dual.txt",
                   "orb-ledger-dual\n%s rows=999 sources=2 agree=yes git=aa published=bb\n" % CRED)
        z.writestr("publish/inventory.json", json.dumps({"files": 3, "version": 250}))
    rawd = io.open(doc, "rb").read()
    lie = os.path.join(tmp, "lie.jsonl")
    io.open(lie, "w", encoding="utf-8").write(json.dumps(
        {"name": "shipok.zip", "files": 3, "bytes": len(rawd),
         "sha256": hashlib.sha256(rawd).hexdigest(), "census": "v250@"}) + "\n")
    probs = check_against(doc, sheet=lie, census=cen, run=canned())
    c("a published list that matches a doctored file byte for byte is still refused, because the copy "
      "inside will not pass its own check -- the digest proves the file is the named one, not that it "
      "is sound", any("does not pass its own check" in x for x in probs))
    c("the second leg can be switched off, and the digest leg alone then accepts that same file, which "
      "is the whole reason the second leg exists",
      check_against(doc, sheet=lie, census=cen, run=canned(), self_check=False) == [])
    sub = os.path.join(tmp, "elsewhere")
    os.makedirs(sub, exist_ok=True)
    other = os.path.join(sub, os.path.basename(zp_ship))
    with zipfile.ZipFile(other, "w") as z:
        z.writestr("receipts/answer_receipt.py", "not the same bytes\n")
        z.writestr("publish/inventory.json", json.dumps({"files": 2, "version": 250}))
    c("the same name rebuilt from another tree is refused by digest, which is what a reader's check "
      "is for", any("is not the file the record names" in x
                    for x in check_against(other, sheet=sheet, census=cen)))
    unknown = mkzip(["receipts/answer_receipt.py", "outward/ledger-dual.txt"], "unknown")
    c("a file the record does not name is refused, and the refusal lists what the record does name",
      any("unknown.zip" in x and "shipok.zip" in x for x in check_against(unknown, sheet=sheet, census=cen)))
    census_at(_count(zp_ship), version=252)
    c("a file that carries one census too few is refused by the reader's check too, with both named",
      any("v250@" in x and "v252@" in x for x in check_against(zp_ship, sheet=sheet, census=cen)))
    census_at(_count(zp_ship))
    bad_zip = mkzip(["receipts/answer_receipt.py", "outward/ledger-dual.txt"], "bad", files=2)
    before = len(shipped_entries(sheet))
    pr, ln = ship_archive(bad_zip, log=alog, sheet=sheet, run=canned())
    c("an archive that fails its own check is not published, and nothing is written to the list",
      pr != [] and ln is None and len(shipped_entries(sheet)) == before)
    zp2, n2, _b = os.path.join(tmp, "made.zip"), 0, None
    with zipfile.ZipFile(zp2) as z:
        made = z.namelist()
    c("the archive leaves out the two files that record its own check, because a file cannot carry "
      "the digest of itself",
      not any(m in made for m in ARCHIVE_EXCLUDED)
      and "receipts/answer_receipt.py" in made)
    record_archive(zp, ["the line is stale"], [("x", False, "y")], log=alog, tool="fedcba9876543210")
    probs, _l = record_problems(log=alog, tool="fedcba9876543210", sheet=sheet, census=cen)
    c("a record of a failed check is not a closing criterion even when the tool matches",
      any("refusal" in x for x in probs))

    # Round 88: the tree you hold, against the tree GitHub serves.
    import shutil
    import subprocess
    zt = os.path.join(tmp, "tree.zip")
    with zipfile.ZipFile(zt, "w") as z:
        z.writestr("a.txt", "one\n")
        z.writestr("d/b.txt", "two\n")
        z.writestr("publish/inventory.json",
                   json.dumps({"files": 3, "commit": "c" * 40}))
    here, badread = archive_files(zt)
    c("an archive reads into {path: (mode, blob sha)} with no checkout and no git",
      badread == [] and len(here) == 3 and set(here) == {"a.txt", "d/b.txt",
                                                         "publish/inventory.json"})
    gd = os.path.join(tmp, "gt")
    os.makedirs(os.path.join(gd, "d"), exist_ok=True)
    os.makedirs(os.path.join(gd, "publish"), exist_ok=True)
    for rel, body in (("a.txt", "one\n"), ("d/b.txt", "two\n"),
                      ("publish/inventory.json", json.dumps({"files": 3, "commit": "c" * 40}))):
        io.open(os.path.join(gd, rel.replace("/", os.sep)), "w", encoding="utf-8",
                newline="").write(body)
    git_bin = shutil.which("git")
    mine = None
    if git_bin:
        subprocess.run([git_bin, "-C", gd, "init", "-q"], capture_output=True)
        subprocess.run([git_bin, "-C", gd, "add", "-A"], capture_output=True)
        mine = subprocess.run([git_bin, "-C", gd, "write-tree"],
                              capture_output=True).stdout.decode().strip()
    c("git itself computes the same number for the same three files, so what this leg prints is "
      "git's tree hash and not a private convention", bool(mine) and mine == _tree_of(here))
    listed = [{"path": p_, "mode": m, "type": "blob", "sha": sh}
              for p_, (m, sh) in here.items()]
    listed.append({"path": ARCHIVE_EXCLUDED[0], "mode": "100644", "type": "blob", "sha": "0" * 40})

    def listing(entries):
        def fetch(url, timeout=25):
            if "/git/commits/" in url:
                return {"tree": {"sha": "T" * 40}}
            return {"tree": entries}
        return fetch

    probs, facts = check_tree(zt, fetch=listing(listed))
    c("a file that carries the commit's tree passes, and the two record files the archive cannot "
      "hold are left out of the comparison instead of counted as missing",
      probs == [] and facts["asked"] and facts["remote"] == facts["here"])
    probs, _f = check_tree(zt, ask=False)
    c("asked not to ask, the leg prints the tree hash and refuses nothing -- and the verdict line "
      "says a number to compare is not a pass", probs == [] and not _f["asked"])
    doctored = [dict(e) for e in listed]
    for e in doctored:
        if e["path"] == "d/b.txt":
            e["sha"] = "1" * 40
    probs, _f = check_tree(zt, fetch=listing(doctored))
    c("one file with different bytes in the commit's tree is refused, and the refusal names it",
      any("d/b.txt" in x for x in probs))
    probs, _f = check_tree(zt, fetch=listing(listed + [
        {"path": "only/upstream.txt", "mode": "100644", "type": "blob", "sha": "2" * 40}]))
    c("a file the commit has and the file in your hands does not is refused, and named",
      any("only/upstream.txt" in x for x in probs))
    probs, facts = check_tree(zt, fetch=lambda url, timeout=25: None)
    c("a run that could not reach GitHub is refused rather than passed, because a check that was "
      "not made is not a check that succeeded",
      probs != [] and facts["asked"] and any("did not say" in x for x in probs))
    trunc = [{"path": p_, "mode": m, "type": "blob", "sha": sh} for p_, (m, sh) in here.items()]

    def truncated(url, timeout=25):
        if "/git/commits/" in url:
            return {"tree": {"sha": "T" * 40}}
        return {"tree": trunc, "truncated": True}

    probs, _f = check_tree(zt, fetch=truncated)
    c("a truncated listing is refused, because a missing file would make the comparison look "
      "complete when it is not", any("truncated" in x for x in probs))

    # Round 88b: the archive says which commit it packed, and says so outside the tree it describes.
    zs = os.path.join(tmp, "claim.zip")
    with zipfile.ZipFile(zs, "w") as z:
        z.writestr("publish/inventory.json", "{}")
        z.comment = ("%s commit=%s tree=%s files=1" % (SOURCE_PREFIX, "d" * 40, "e" * 40)).encode()
    got, gt, gp = source_claim(zs)
    c("an archive's own note of the commit it packed is read back, and it is kept outside the tree "
      "so the note cannot change the hash it is about",
      got == "d" * 40 and gt == "e" * 40 and gp == [])
    zold = os.path.join(tmp, "old.zip")
    with zipfile.ZipFile(zold, "w") as z:
        z.writestr("publish/inventory.json", json.dumps({"commit": "f" * 40}))
    got, gt, gp = source_claim(zold)
    probs, facts = check_tree(zold, fetch=listing(listed))
    c("an archive made before this round says nothing, falls back to the census inside it, and the "
      "fallback is named in the facts rather than passed off as the archive's own word",
      got == "" and gp == [] and facts["source"] == "census" and probs != [])

    probs, facts = check_tree(zt, fetch=listing(listed))
    c("the commit's own tree hash and the same tree with the record files removed are reported as two "
      "different numbers, because a reader's `git rev-parse` gives the first and only the second can "
      "equal a copy that cannot carry those files",
      facts.get("whole") and facts["remote"] and facts["whole"] != facts["remote"])
    probs, _f = check_tree(zs, fetch=listing(listed))
    c("a note that names a commit and a tree that is not that commit's tree is refused before the "
      "files are compared, so a forgery has to agree with GitHub about the tree before its content "
      "is even looked at", any("not packed from the commit it names" in x for x in probs))
    # Round 89: a record may not name a commit GitHub cannot serve.
    zship = mkzip(["receipts/answer_receipt.py", "outward/ledger-dual.txt"], "order", version=252,
                  commit="c" * 40)
    census_at(_count(zship), version=252)
    sh = os.path.join(tmp, "order.jsonl")
    before = io.open(sh, "w", encoding="utf-8")
    before.write("")
    before.close()
    pr, ln = ship_archive(zship, log=os.path.join(tmp, "order-log.jsonl"), sheet=sh, run=canned(), census=cen,
                          fetch=lambda url, timeout=25: None)
    c("an archive whose commit GitHub cannot serve is not shipped, nothing is written, and the "
      "refusal says to push first and ship second",
      pr != [] and ln is None and len(io.open(sh, encoding="utf-8").read().strip()) == 0
      and any("push the commit" in x for x in pr))
    wrong = [{"path": k, "mode": v[0], "type": "blob", "sha": ("0" * 40 if i == 0 else v[1])}
             for i, (k, v) in enumerate(sorted(archive_files(zship)[0].items()))]

    def off(url, timeout=25):
        if "/git/commits/" in url:
            return {"tree": {"sha": "T" * 40}}
        return {"tree": wrong}
    pr, ln = ship_archive(zship, log=os.path.join(tmp, "order-log.jsonl"), sheet=sh, run=canned(), census=cen, fetch=off)
    c("an archive whose bytes differ from the commit it names is not shipped either, and the refusal "
      "is the reader's own refusal plus one sentence about the record",
      pr != [] and ln is None and any("differ" in x or "different bytes" in x for x in pr)
      and len(io.open(sh, encoding="utf-8").read().strip()) == 0)
    pr, ln = ship_archive(zship, log=os.path.join(tmp, "order-log.jsonl"), sheet=sh, run=canned(), census=cen,
                          fetch=reachable(zship))
    shipped_row = json.loads(io.open(sh, encoding="utf-8").read().strip().split("\n")[-1])
    c("a file whose commit is servable is shipped, and its row now carries the two tree numbers so a "
      "reader does not have to run anything to know which pair to compare",
      pr == [] and ln and shipped_row.get("tree") and shipped_row.get("tree_at_commit") == shipped_row.get("tree"))
    # -- round 90: the reader's own command, and the desk that refuses its own dry runs --------------
    # Round 92: the line says which machine produced it, and a row from this machine is refused here.
    # So the fixture stands in for another computer -- `host` is not a switch the command line has.
    FOREIGN = "0123456789abcdef"
    FCHK = "fedcba9876543210"  # a commitment to some other machine's value
    oprobs, oline, ofacts = outside_run(zship, by="someone-else", sheet=sh, run=canned(),
                                        host=FOREIGN, host_src="mac",
                                        host_ev="uuid.getnode", host_check=FCHK)
    c("a reader who runs the file gets one line carrying the login, the digest, the tree, the census "
      "and the checker, and no refusal",
      oprobs == [] and oline.startswith(OUTSIDE_PREFIX) and "tree=%s" % ofacts["tree"] in oline)
    c("that line reads back clean at the desk", outside_row_problems(oline, sheet=sh, maint_path=mp) == ([], shipped_row) or
      outside_row_problems(oline, sheet=sh, maint_path=mp)[0] == [])
    own = oline.replace("by=someone-else", "by=zhaoxinghua09-cell")
    c("the same run under a login that maintains this repository is refused, not counted: an outside "
      "count that includes my own dry runs is a count of me",
      any("maintains this repository" in x for x in outside_row_problems(own, sheet=sh, maint_path=mp)[0]))
    c("a row with no login at all is refused",
      any("does not say who ran it" in x for x in outside_row_problems(
          oline.replace("by=someone-else", "by=?"), sheet=sh, maint_path=mp)[0]))
    c("a row whose tree is not the tree we published is refused",
      any("the tree hashes to" in x for x in outside_row_problems(
          oline.replace("tree=" + ofacts["tree"], "tree=" + "0" * 40), sheet=sh, maint_path=mp)[0]))
    c("a row dated before the file was published is refused, because a run cannot be older than the "
      "file it is about",
      any("cannot be older" in x for x in outside_row_problems(
          oline.replace("checked_on=" + _today(), "checked_on=2000-01-01"), sheet=sh, maint_path=mp)[0]))
    toks = oline.split()
    swapped = " ".join([toks[0], toks[1], toks[-1]] + toks[2:-1])
    c("a row with the fields in another order is refused",
      any("order this program writes" in x
          for x in outside_row_problems(swapped, sheet=sh, maint_path=mp)[0]))
    c("a row that claims a pass on a run that refused something is refused",
      any("not a check of it" in x for x in outside_row_problems(
          oline.replace("refused=0", "refused=2"), sheet=sh, maint_path=mp)[0]))
    unshipped = mkzip(["receipts/answer_receipt.py", "outward/ledger-dual.txt"], "nobody")
    census_at(_count(unshipped))
    uprobs, uline, _uf = outside_run(unshipped, by="someone-else", sheet=sh, run=canned(),
                              host=FOREIGN, host_src="mac", host_ev="uuid.getnode",
                              host_check=FCHK)
    c("running a file the repository never published is refused, and the line it prints says FAIL",
      uprobs != [] and any("never been handed over" in x or "no line in the published list" in x
                           for x in uprobs) and "verdict=FAIL" in uline)
    # -- round 91: the desk gets a ledger, and a run is counted once -------------------------------
    oled = os.path.join(tmp, "outside-runs.jsonl")
    a1, w1 = accept_outside_row(oline, sheet=sh, ledger=oled, maint_path=mp)
    c("a row the desk passed is written down, with the login, the file, the day and the numbers",
      a1 == [] and w1 and w1["by"] == "someone-else" and w1["sha256"] == shipped_row["sha256"]
      and len(io.open(oled, encoding="utf-8").read().strip().split("\n")) == 1)
    a2, w2 = accept_outside_row(oline, sheet=sh, ledger=oled, maint_path=mp)
    c("the same file, the same login and the same day cannot be counted twice, and nothing is written",
      a2 != [] and w2 is None and any("not two readers" in x for x in a2)
      and len(io.open(oled, encoding="utf-8").read().strip().split("\n")) == 1)
    a3, w3 = accept_outside_row(own, sheet=sh, ledger=oled, maint_path=mp)
    c("a row under a maintainer's login is refused at the ledger too, and the ledger does not grow",
      a3 != [] and w3 is None and len(io.open(oled, encoding="utf-8").read().strip().split("\n")) == 1)
    lp, lrows = outside_ledger_problems(oled, sheet=sh, maint_path=mp)
    c("a ledger holding one honest row reads clean", lp == [] and len(lrows) == 1)
    io.open(oled, "a", encoding="utf-8", newline="\n").write(json.dumps(
        dict(w1, by="zhaoxinghua09-cell", checked_on="2026-12-13")) + "\n")
    lp2, _lr = outside_ledger_problems(oled, sheet=sh, maint_path=mp)
    c("a row inserted under a maintainer's login makes the whole count refuse, by line number",
      any("line 2 counts a run by zhaoxinghua09-cell" in x for x in lp2))
    io.open(oled, "w", encoding="utf-8", newline="\n").write(json.dumps(
        dict(w1, line=w1["line"].replace("tree=", "tree=0"))) + "\n")
    lp3, _lr = outside_ledger_problems(oled, sheet=sh, maint_path=mp)
    c("a counted row whose pasted line no longer passes the desk is refused when the ledger is asked "
      "again, so a count cannot outlive the file it is about",
      any("tree" in x for x in lp3))
    # -- round 92: the machine is in the line, and this one cannot sign for itself -------------------
    c("the line names the machine that produced it, where the name came from, and where that value "
      "was read",
      ("host=%s" % FOREIGN) in oline and "host_src=mac" in oline
      and "host_ev=uuid.getnode" in oline and ("host_check=" + FCHK) in oline
      and "host_bind=" in oline)
    here_line = oline.replace("host=" + FOREIGN, "host=" + host_ident()[0])
    c("a row produced on the machine that published the file is refused, whatever login it wears: "
      "the borrowed name does not get past the machine",
      any("dry run of mine under a borrowed name" in x
          for x in outside_row_problems(here_line, sheet=sh, maint_path=mp)[0]))
    c("a row whose host is not a 16-character tag is refused",
      any("is not a machine tag" in x for x in outside_row_problems(
          oline.replace("host=" + FOREIGN, "host=abcdef"), sheet=sh, maint_path=mp)[0]))
    io.open(oled, "w", encoding="utf-8", newline="\n").write(json.dumps(w1) + "\n" + json.dumps(
        dict(w1, by="second-login", checked_on="2026-12-13")) + "\n")
    lp4, rows4 = outside_ledger_problems(oled, sheet=sh, maint_path=mp)
    tag1, src1, _ev1, _chk1 = host_ident()
    tag2, src2, _ev2, _chk2 = host_ident()
    c("the machine names itself twice the same way, from a source this program did not invent",
      tag1 == tag2 and src1 in HOST_SOURCES and src2 == src1)
    c("the name came from the platform that answered, or the machine said plainly it could not",
      src1 in HOST_SOURCES and (src1 == "platform" or tag1 != host_tag()))
    tag3, src3, ev3, chk3 = host_ident()
    c("the machine's name comes with the place it was read and a second number derived from the same "
      "value, and the place matches the kind of name it is",
      (src3 == "registry" and ev3 == HOST_EV_REGISTRY) or (src3 == "mac" and ev3 == "uuid.getnode")
      or (src3 == "platform" and ev3 == "none"))
    c("a name read from a value carries a commitment to that value; the fallback says it has none",
      (src3 == "platform") == (chk3 == "none"))
    c("a row that claims a registry name and points nowhere is refused",
      any("has to say which registry value" in x for x in outside_row_problems(
          oline.replace("host_src=mac", "host_src=registry").replace("host_ev=uuid.getnode",
          "host_ev=none"), sheet=sh, maint_path=mp)[0]))
    c("a row that says the machine did not identify itself and still commits to a value is refused",
      any("has no underlying value" in x for x in outside_row_problems(
          oline.replace("host_src=mac", "host_src=platform").replace("host_ev=uuid.getnode",
          "host_ev=none"), sheet=sh, maint_path=mp)[0]))
    c("this machine's commitment under another machine's name is refused: the pair has to agree",
      any("one of the two was edited" in x for x in outside_row_problems(
          oline.replace("host_check=" + FCHK, "host_check=" + host_ident()[3]),
          sheet=sh, maint_path=mp)[0]))
    _t = dict(t.split("=", 1) for t in oline.split()[2:])
    c("the machine's numbers are bound to the row they were taken for, and a reader reaches the same "
      "number from the same eight fields",
      oline.endswith("host_bind=" + host_bind(_t["host"], _t["host_src"], _t["host_ev"],
                                              _t["host_check"], _t["archive"], _t["sha256"],
                                              _t["by"], _t["checked_on"])))
    c("a fingerprint moved onto another day is refused, even though every one of its six numbers is "
      "well formed",
      any("belong to the run they were taken for" in x for x in outside_row_problems(
          oline.replace("checked_on=" + _today(), "checked_on=2026-12-11"),
          sheet=sh, maint_path=mp)[0]))
    c("a fingerprint moved onto another login is refused",
      any("belong to the run they were taken for" in x for x in outside_row_problems(
          oline.replace("by=someone-else", "by=another-person"), sheet=sh, maint_path=mp)[0]))
    _cred = host_credential(zship, by="someone-else", sheet=sh)
    c("the fingerprint can be posted as one line, and bound to the run it was taken for",
      _cred.startswith("orb-host-claim v1 host=") and ("for=" + os.path.basename(zship)) in _cred
      and _cred.endswith("host_bind=" + host_bind(host_ident()[0], host_ident()[1], host_ident()[2],
                                                  host_ident()[3], os.path.basename(zship),
                                                  _t["sha256"], "someone-else", _today())))
    _here = host_ident()
    # Round 99, found by CI and not by this desk. The case used to ask the machine what it was and then
    # swap one field on a row that still described the old answer: the row was wrong twice, so the
    # refusal could come from the place and the sentence being read never had to be printed. On this
    # desk, whose name comes from the registry, it was still refused for the right reason; on a Linux
    # runner it was refused for the place alone and the reading went red on a claim it never checked.
    # A rule about "this machine" should not be tested by guessing what the machine running the test
    # is, so both sides are now stated: one identity judges, one is the row. The row keeps the same tag
    # and is wrong in exactly one respect -- it says the tag came from a source this machine does not use.
    _judge = ("0123456789abcdef", "registry", HOST_EV_REGISTRY, "b" * 16)
    _row = ("0123456789abcdef", "mac", "uuid.getnode", "c" * 16)
    _synth = (re.sub(r"host=[0-9a-f]{16}", "host=" + _row[0], here_line, count=1)
              .replace("host_src=mac", "host_src=" + _row[1])
              .replace("host_ev=uuid.getnode", "host_ev=" + _row[2])
              .replace("host_check=" + FCHK, "host_check=" + _row[3]))
    c("this machine's name with a source this machine does not use is refused, and the refusal names "
      "the source it does use",
      any("this machine names itself from registry" in x
          for x in outside_row_problems(_synth, sheet=sh, maint_path=mp, here=_judge)[0]))
    c("this machine's name with somebody else's commitment is refused, not silently accepted",
      any("recomputing the value here gives" in x for x in outside_row_problems(
          here_line.replace("host_check=" + FCHK, "host_check=" + "0" * 16),
          sheet=sh, maint_path=mp)[0]))
    # a ledger holding both kinds: the split is computed, not narrated
    _p1, _l1, _f1 = outside_run(zship, by="reader-one", sheet=sh, run=canned(), host=FOREIGN,
                                host_src="mac", host_ev="uuid.getnode", host_check=FCHK)
    _p2, _l2, _f2 = outside_run(zship, by="reader-two", sheet=sh, run=canned(), host="ffffffffffffffff",
                                host_src="platform", host_ev="none", host_check="none")
    c("a ledger holding a machine that pointed at a value and one that could not name itself keeps "
      "the two counts apart", not _p1 and not _p2 and
      len(ledger_split([dict(by="reader-one", host_src="mac"),
                        dict(by="reader-two", host_src="platform")])[0]) == 1
      and len(ledger_split([dict(host_src="mac"), dict(host_src="platform")])[1]) == 1)
    c("a row that says the name was handed to it is refused",
      any("not a name the machine gave" in x for x in outside_row_problems(
          oline.replace("host_src=mac", "host_src=given"), sheet=sh, maint_path=mp)[0]))
    c("a row naming a source this program does not know is refused",
      any("not one of registry, mac, platform" in x for x in outside_row_problems(
          oline.replace("host_src=mac", "host_src=assumed"), sheet=sh, maint_path=mp)[0]))
    c("two logins on one machine are counted and not judged, so the ledger stays clean and the "
      "situation is visible",
      lp4 == [] and len(rows4) == 2
      and len({r.get("host") for r in rows4}) == 1)
    census_at(_count(zp_ship))
    for name, ok in checks:
        print("  %s %s" % ("ok  " if ok else "FAIL", name))
    print("answer receipt reader self-test %d/%d" % (sum(1 for _n, ok in checks if ok), len(checks)))
    return 0 if all(ok for _n, ok in checks) else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="read a receipt we did not write")
    ap.add_argument("--receipt", help="the one line, as printed by check-answer.py --receipt")
    ap.add_argument("--receipt-file", help="or a file holding it")
    ap.add_argument("--actor", default="", help="the GitHub login that submitted it")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--check-ledger", nargs="?", const=LEDGER, default=None,
                    help="check every row of the ledger, or of the file named")
    ap.add_argument("--history", default=None,
                    help="the published digest list to judge rows against, instead of git")
    ap.add_argument("--write-history", action="store_true",
                    help="write outward/maintainers-history.json from git")
    ap.add_argument("--check-history", action="store_true",
                    help="fail if the published digest list has fallen behind git")
    ap.add_argument("--both", action="store_true",
                    help="judge the ledger under both sources of history and refuse to disagree")
    ap.add_argument("--credential", action="store_true",
                    help="with --both: print one line a stranger can recompute")
    ap.add_argument("--check-credential", metavar="LINE",
                    help="re-derive a credential line here and refuse every field that does not match")
    ap.add_argument("--write-dual", action="store_true",
                    help="write outward/ledger-dual.txt from the bytes in this tree")
    ap.add_argument("--check-dual", action="store_true",
                    help="fail if the published line is not what this tree makes")
    ap.add_argument("--make-archive", metavar="OUT",
                    help="write the archive we ship: every tracked file and no `.git`")
    ap.add_argument("--check-archive", metavar="ZIP",
                    help="extract the archive and make the copy judge itself, then doctor it twice")
    ap.add_argument("--record", action="store_true",
                    help="with --check-archive: write the reading into outward/archive-checks.jsonl")
    ap.add_argument("--ship-archive", metavar="ZIP",
                    help="check an archive and, only if it passes, publish it to "
                         "outward/shipped-archives.jsonl with its full digest")
    ap.add_argument("--check-archive-record", action="store_true",
                    help="fail if no archive has been checked by this program since it last changed")
    ap.add_argument("--check-archive-against", metavar="ZIP",
                    help="hold a file in your hands against the record: the digest it was published "
                         "with, the census it carries, and its own check of itself")
    ap.add_argument("--no-self-check", action="store_true",
                    help="with --check-archive-against: skip letting the copy inside judge itself")
    ap.add_argument("--outside-run", metavar="ZIP",
                    help="run the archive the way a reader will and print the one line to paste back")
    ap.add_argument("--by", metavar="LOGIN",
                    help="with --outside-run: the login you are signed in as, so the line can be read back")
    ap.add_argument("--accept-outside-row", metavar="FILE",
                    help="write a passed row into outward/outside-runs.jsonl, once")
    ap.add_argument("--for-archive", metavar="ZIP",
                    help="with --host-fingerprint: bind the credential to this archive, this login and "
                         "today, so it belongs to that run")
    ap.add_argument("--host-fingerprint", action="store_true",
                    help="print this machine's name, where it was read from, and the commitment to "
                         "the value, so somebody else can recompute both numbers")
    ap.add_argument("--check-outside-ledger", action="store_true",
                    help="ask again, of every counted row, whether it is still a run of the file we "
                         "published by somebody who does not maintain this repository")
    ap.add_argument("--check-outside-row", metavar="FILE",
                    help="read back a pasted line: is it a run of the file we published, by somebody "
                         "who is not us")
    ap.add_argument("--check-tree-against", metavar="ZIP",
                    help="is the tree you hold the tree GitHub serves at the commit the file names")
    ap.add_argument("--ask-github", dest="ask_github", action="store_true", default=True,
                    help="with --check-tree-against: ask GitHub for the commit's tree (the default)")
    ap.add_argument("--offline", dest="ask_github", action="store_false",
                    help="with --check-tree-against: do not ask, and say so instead of passing")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if a.make_archive:
        p, n, bad = make_archive(a.make_archive)
        for x in bad:
            print("  REFUSED " + x)
        if not bad:
            print("%s: %d file(s), no `.git`" % (p, n))
        return 0 if not bad else 1
    if a.check_archive:
        problems, facts = archive_problems(a.check_archive)
        for name, ok, why in facts:
            print("  %s %s -- %s" % ("ok  " if ok else "FAIL", name, why))
        for x in problems:
            print("  REFUSED " + x)
        print("archive check: %d fact(s), %d refused%s"
              % (len(facts), len(problems), "" if problems else " -- the copy judges itself"))
        if a.record:
            p, line = record_archive(a.check_archive, problems, facts)
            print("%s: recorded\n%s" % (p, line))
        return 0 if not problems else 1
    if a.ship_archive:
        problems, line = ship_archive(a.ship_archive)
        for x in problems:
            print("  REFUSED " + x)
        if problems:
            print("archive not published: %d problem(s); nothing was written to %s"
                  % (len(problems), os.path.basename(SHIPPED)))
            return 1
        ent = shipped_entries()[-1]
        print("shipped %s: %d file(s), %d bytes, sha256 %s\n%s"
              % (ent["name"], ent["files"], ent["bytes"], ent["sha256"], line))
        return 0
    if a.check_archive_record:
        problems, line = record_problems()
        for x in problems:
            print("  REFUSED " + x)
        print("archive record: %s -- %s"
              % ("current" if not problems else "NOT CURRENT", line or "none"))
        return 0 if not problems else 1
    if a.check_archive_against:
        problems = check_against(a.check_archive_against, self_check=not a.no_self_check)
        for x in problems:
            print("  REFUSED " + x)
        print("the file you hold: %s" % ("is the file the record names, and carries this tree's census"
                                         if not problems else "does not match the record"))
        return 0 if not problems else 1
    if a.check_tree_against:
        problems, facts = check_tree(a.check_tree_against, ask=a.ask_github)
        for x in problems:
            print("  REFUSED " + x)
        print("the tree you hold: %d file(s), tree %s"
              % (facts["files"] or 0, (facts["here"] or "?")[:16]))
        if not facts["asked"]:
            print("GitHub was not asked in this run, so this is a number to compare rather than a "
                  "pass -- and it is not `git rev-parse <commit>^{tree}` either: your copy is missing "
                  "the two record files, so the two numbers cannot be equal and only this program "
                  "can take the two files out of the other side")
        elif not problems:
            print("the tree you hold is the tree GitHub serves at the commit it names, less the two "
                  "record files an archive cannot carry\n  that commit's tree is %s; with the two "
                  "record files removed it is %s, and your files hash to that"
                  % ((facts.get("whole") or "?")[:16], (facts["remote"] or "?")[:16]))
        return 0 if (facts["asked"] and not problems) else 1
    if a.outside_run:
        problems, line, facts = outside_run(a.outside_run, by=a.by)
        for x in problems:
            print("  REFUSED " + x)
        print("the file in your hands: %s" % ("a published archive, and it passes its own check inside"
                                              if not problems else "did not pass, so the line below is "
                                                                   "a FAIL and says why"))
        print(line)
        return 0 if not problems else 1
    if a.accept_outside_row:
        try:
            text = io.open(a.accept_outside_row, encoding="utf-8").read()
        except OSError as e:
            print("  REFUSED cannot read %s (%s)"
                  % (os.path.basename(a.accept_outside_row), str(e)[:80]))
            return 1
        problems, row_written = accept_outside_row(text)
        for x in problems:
            print("  REFUSED " + x)
        if row_written:
            print("counted: %s by %s on %s, %sv%s"
                  % (row_written["archive"], row_written["by"], row_written["checked_on"],
                     "census ", (row_written.get("census") or "")))
        return 0 if not problems else 1
    if a.host_fingerprint:
        tag, src, ev, che = host_ident()
        print(host_credential(a.for_archive, a.by))
        if src == "platform":
            print("  this machine did not identify itself: there is no value to recompute, and the "
                  "line will say so rather than point somewhere")
        else:
            print("  read from %s; anyone who can read the same value recomputes both numbers and "
                  "learns whether this line told the truth about it" % ev)
        return 0

    if a.check_outside_ledger:
        problems, rows = outside_ledger_problems()
        for x in problems:
            print("  REFUSED " + x)
        people = sorted({str(r.get("by") or "") for r in rows})
        hosts = sorted({str(r.get("host") or "?") for r in rows})
        srcs = sorted({str(r.get("host_src") or "?") for r in rows})
        print("outside runs on record: %d row(s), %d login(s), %d machine(s)%s%s"
              % (len(rows), len(people), len(hosts),
                 (" (names from: " + ", ".join(srcs) + ")") if srcs else "",
                 (" -- " + ", ".join(people)) if people else " -- nobody outside has run this yet"))
        if rows:
            named, bare = ledger_split(rows)
            print("  %d of %d row(s) point at a value anyone who has that machine can recompute; %d "
                  "did not name themselves at all, and these two numbers are never added together"
                  % (len(named), len(rows), len(bare)))
        # Round 92 measures before it rules: how many logins have answered from the same machine. With
        # no rows there is nothing to measure, and a rule written from nothing is a guess with a
        # refusal attached. So this prints the number and does not refuse.
        per_host = {}
        for r in rows:
            per_host.setdefault(str(r.get("host") or "?"), set()).add(str(r.get("by") or ""))
        shared = {h: sorted(v) for h, v in per_host.items() if len(v) > 1}
        if shared:
            print("  note, not a refusal: %d machine(s) answered under more than one login (%s). Two "
                  "logins on one machine may be one reader with two accounts; this is counted, not "
                  "judged" % (len(shared), "; ".join("%s: %s" % (h, ", ".join(v))
                                                     for h, v in sorted(shared.items()))))
        return 0 if not problems else 1
    if a.check_outside_row:
        try:
            text = io.open(a.check_outside_row, encoding="utf-8").read()
        except OSError as e:
            print("  REFUSED cannot read %s (%s)" % (os.path.basename(a.check_outside_row), str(e)[:80]))
            return 1
        problems, entry = outside_row_problems(text)
        for x in problems:
            print("  REFUSED " + x)
        print("the pasted line: %s" % ("is a run of the file this repository published, by a login that "
                                       "does not maintain it -- %s, %s"
                                       % ((entry or {}).get("name"), (entry or {}).get("sha256", "")[:16])
                                       if not problems else "is not counted"))
        return 0 if not problems else 1
    if a.check_dual:
        problems, line, unchecked = check_dual()
        for x in problems:
            print("  REFUSED " + x)
        if problems:
            verdict = "STALE"
        elif unchecked:
            verdict = ("current in this copy's part -- %s cannot be checked here, because this copy can "
                       "read fewer sources than the one that wrote the line; the fields it can derive "
                       "agree" % ", ".join(unchecked))
        else:
            verdict = "current"
        print("published line: %s -- %s" % (verdict, line or "none"))
        return 0 if not problems else 1
    if a.write_dual:
        p, line = write_dual()
        print("%s: written\n%s" % (p, line))
        return 0
    if a.check_history:
        ok, why, pub, live = history_drift()
        print("published digest list: %s -- %s" % ("current" if ok else "STALE", why))
        return 0 if ok else 1
    if a.write_history:
        p, vers = write_history()
        if vers is None:
            print("no digest list written: git cannot be read here, so there is no history to publish")
            return 1
        print("%s: %d version(s), newest %s %s sha256:%s" % (p, len(vers), vers[0][1],
                                                             vers[0][0][:12], vers[0][2]))
        return 0
    if a.check_credential:
        readings, diffs = two_readings(a.check_ledger or LEDGER, published=a.history or HISTORY)
        bad = credential_problems(a.check_credential, readings, diffs)
        for x in bad:
            print("  REFUSED " + x)
        print("credential check: %d field(s) refused; this copy re-derived %s"
              % (len(bad), credential(readings, diffs)))
        return 0 if not bad else 1
    if a.check_ledger and a.both:
        readings, diffs = two_readings(a.check_ledger, published=a.history or HISTORY)
        for src, why, problems, n, unchecked, _d in readings:
            for x in problems:
                print("  BROKEN [%s] %s" % (src, x))
            print("ledger [%s]: %d row(s), %d problem(s), %d unchecked (%s)"
                  % (src, n, len(problems), len(unchecked), why))
        if len(readings) < 2:
            print("one source only: %s -- there is nothing to compare it with, which is not agreement"
                  % (readings[0][0] if readings else "neither"))
            if a.credential:
                print(credential(readings, diffs))
            return 0 if readings and not readings[0][2] else 1
        for x in diffs:
            print("  DISAGREE " + x)
        print("both readings: %d difference(s); %s" % (
            len(diffs), "they agree" if not diffs else "the two sources do not give the same answer"))
        if a.credential:
            print(credential(readings, diffs))
        bad = any(r[2] for r in readings) or diffs
        return 1 if bad else 0
    if a.check_ledger:
        if a.history:
            known = read_history(a.history)
            source = ("the published list %s" % os.path.basename(a.history) if known is not None
                      else "%s could not be read" % os.path.basename(a.history))
            why = "named with --history"
        else:
            known, source, why = history_for_ledger()
        problems, n, unchecked = ledger_problems(a.check_ledger, known=known)
        for x in problems:
            print("  BROKEN " + x)
        if known is None:
            hist = ("no digest list could be read (%s: %s), so the list version behind %d row(s) is "
                    "unchecked, not confirmed" % (source, why, n))
        else:
            hist = ("the list's history has %d digest(s), read from %s (%s)"
                    % (len(known), source, why))
        if n == 0 and not problems:
            print("ledger: 0 rows -- no receipt from anyone has arrived; %s" % hist)
        else:
            print("ledger: %d row(s), %d problem(s), %d unchecked; %s"
                  % (n, len(problems), len(unchecked), hist))
        return 0 if not problems else 1
    line = a.receipt or ""
    if a.receipt_file:
        line = io.open(a.receipt_file, encoding="utf-8").read()
    if not line.strip():
        ap.error("--receipt or --receipt-file is needed (or --selftest)")
    facts = judge(line, a.actor)
    bad = [x for x in facts if not x[1]]
    if a.json:
        print(json.dumps({"schema": "orb-answer-receipt-check/1",
                          "checks": [{"check": n, "ok": ok, "why": w} for n, ok, w in facts],
                          "refused": len(bad), "row": row(line, a.actor)}, indent=1, ensure_ascii=False))
    else:
        for i, (n, ok, w) in enumerate(facts, 1):
            print("  %s %02d %s -- %s" % ("ok  " if ok else "REFUSED", i, n, w[:150]))
        print("receipt check: %d check(s), %d refused, standing=%s"
              % (len(facts), len(bad), who(a.actor)[0]))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())