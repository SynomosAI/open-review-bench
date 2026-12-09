"""Witness: the anchor's head, written down somewhere that is not this repository.

Round 58 gave each role's custody chain a length and a head, signed by both keys. That closes the hole only
part way: the anchor is a file in the same repository as the chain it describes, so somebody holding both
ends -- a person, a script, a quiet amend -- can cut a line and re-anchor, and the result is a consistent
story about a shorter chain. An anchor that nobody outside has ever seen is a promise the promiser can edit.

So the tree keeps a witness log: one line each time the head is published elsewhere, naming where. The log
is not evidence by itself and this file does not pretend otherwise -- it sits beside the anchor, in the same
repository, under the same two keys. What it does is two things the anchor alone cannot:

  * it makes the head's history append-only in a way a reader can check without network access: a later line
    may never report fewer lines than an earlier one, and a line reporting the same length must report the
    same head, so a re-anchor that shortens or rewrites is visible even before anybody fetches the outside
    copy;
  * it names the outside copy, so a reader who does have network access knows exactly what to fetch and
    compare -- and a reader without it can see that the claim "this head was published" has a place and a
    day attached rather than being an intention.

The honest limit is written in `docs/render-order.md` rather than left for a reader to discover: publishing
into a second repository run by the same operator makes the head *harder to change quietly*, not *impossible*
-- two repositories under one account are two locations, not two witnesses.

  python release/witness.py --line --where git:zhaoxinghua09-cell/ai-seats-bridge
  python release/witness.py --emit --where git:zhaoxinghua09-cell/ai-seats-bridge
  python release/witness.py --check
  python release/witness.py --selftest
"""

import hashlib
import importlib.util
import io
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, "release", "witness.jsonl")

ROLES = ("answering", "standing")

# How stale a witness line may be before the tree stops calling the head published.
MAX_DAYS = 365


def standing_module():
    path = os.path.join(ROOT, "release", "standing.py")
    spec = importlib.util.spec_from_file_location("orb_standing_for_witness", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _day(text):
    import datetime
    try:
        return datetime.date(*[int(x) for x in str(text or "").strip().split("-")])
    except (TypeError, ValueError):
        return None


def today():
    import datetime
    return datetime.datetime.now().strftime("%Y-%m-%d")


def _digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def line_of(anchor, anchor_sha256, where, at=None):
    """The one-line statement that goes outside: the numbers, the day, the place, the anchor's own digest."""
    roles = anchor.get("roles") if isinstance(anchor.get("roles"), dict) else {}
    return ("orb-anchor v1 answering=%s:%s standing=%s:%s until=%s anchor=%s where=%s at=%s"
            % ((roles.get("answering") or {}).get("count"), (roles.get("answering") or {}).get("head"),
               (roles.get("standing") or {}).get("count"), (roles.get("standing") or {}).get("head"),
               str(anchor.get("until") or "").strip(), str(anchor_sha256 or "")[:32],
               str(where or "").strip(), str(at or today()).strip()))


def rows_from(path=None):
    path = path or LOG
    if not os.path.exists(path):
        return None
    out = []
    for n, line in enumerate(io.open(path, encoding="utf-8"), 1):
        if line.strip():
            try:
                out.append(json.loads(line))
            except ValueError as e:
                raise SystemExit("witness line %d does not parse: %s" % (n, e))
    return out


def _counts(anchor):
    roles = anchor.get("roles") if isinstance(anchor.get("roles"), dict) else {}
    return {role: (roles.get(role) or {}).get("count") for role in ROLES}


def _heads(anchor):
    roles = anchor.get("roles") if isinstance(anchor.get("roles"), dict) else {}
    return {role: str((roles.get(role) or {}).get("head") or "") for role in ROLES}


def witness_problems(anchor, anchor_path, rows, as_of=None):
    """Every objection to the witness log, given the anchor it is supposed to be about.

    Pure over the rows, the anchor and the anchor's own bytes: no network, so the outside copy is named
    rather than fetched. That is deliberate -- a check that reached the network could not run in the place
    this benchmark cares most about, which is a machine with nothing but the tree.
    """
    out = []
    as_of = str(as_of or today()).strip()
    if rows is None:
        return ["the tree publishes no witness log: an anchor nobody outside has ever seen is a promise the "
                "promiser can keep editing, and nothing in the tree would say so"]
    if not isinstance(anchor, dict):
        return ["the witness log cannot be checked against an anchor the tree does not publish"]
    live_sha = _digest(anchor_path) if os.path.exists(anchor_path) else ""
    last = None
    seen = {}          # role -> highest count so far
    head_at = {}       # (role, count) -> head
    for i, r in enumerate(rows, 1):
        if not isinstance(r, dict):
            out.append("witness line %d is not an object" % i)
            continue
        at = str(r.get("at") or "").strip()
        where = str(r.get("where") or "").strip()
        line = str(r.get("line") or "").strip()
        if _day(at) is None:
            out.append("witness line %d is dated %r, so nobody can tell when the head was published" % (i, at))
        if not where or ("://" not in where and not where.startswith("git:")):
            out.append("witness line %d names the place as %r: a witness that says 'elsewhere' is a promise "
                       "to publish, not a publication" % (i, where))
        for role in ROLES:
            c = (r.get("counts") or {}).get(role)
            h = str((r.get("heads") or {}).get(role) or "").strip()
            if not isinstance(c, int):
                out.append("witness line %d gives the %s length as %r" % (i, role, c))
                continue
            if role in seen and c < seen[role]:
                out.append("witness line %d says the %s chain has %d line(s) and line %d already reported "
                           "%d: a head that gets shorter is the thing the anchor exists to make visible, so "
                           "it cannot be the thing the witness log quietly records"
                           % (i, role, c, i - 1 if i > 1 else 0, seen[role]))
            if (role, c) in head_at and head_at[(role, c)] != h:
                out.append("witness line %d reports a different head for %d %s line(s) than an earlier line: "
                           "the same length cannot be two different chains" % (i, c, role))
            seen[role] = max(seen.get(role, c), c)
            head_at[(role, c)] = h
        if line and line != line_of({"roles": {role: {"count": (r.get("counts") or {}).get(role),
                                                      "head": (r.get("heads") or {}).get(role)}
                                              for role in ROLES},
                                     "until": r.get("until")}, r.get("anchor_sha256"), where, at):
            out.append("witness line %d's text does not match its own fields: the thing published outside and "
                       "the thing kept here have drifted apart" % i)
        last = r
    if last is None:
        return out + ["the witness log is empty: the head has been published nowhere"]
    # The last line has to be about the anchor that is in the tree now.
    want_counts, want_heads = _counts(anchor), _heads(anchor)
    if (last.get("counts") or {}) != want_counts or (last.get("heads") or {}) != want_heads:
        out.append("the last witness line reports %r and the anchor in the tree is %r: the head moved and "
                   "nobody outside was told" % (last.get("counts"), want_counts))
    if str(last.get("anchor_sha256") or "").strip() != live_sha:
        out.append("the last witness line pins the anchor to %s and the anchor file hashes to %s: the file "
                   "was rewritten after it was witnessed"
                   % (str(last.get("anchor_sha256") or "")[:16], live_sha[:16]))
    if str(last.get("until") or "").strip() != str(anchor.get("until") or "").strip():
        out.append("the last witness line says the anchor speaks until %r and the anchor says %r"
                   % (last.get("until"), anchor.get("until")))
    d_at = _day(last.get("at"))
    d_now = _day(as_of)
    if d_at is None or d_now is None:
        out.append("the last witness line's day cannot be read, so its age cannot be judged")
    elif (d_now - d_at).days > MAX_DAYS:
        out.append("the last witness line is dated %s and the day being asked about is %s: nobody has "
                   "published this head for %d days, and a head nobody republishes is a head nobody is "
                   "watching" % (last.get("at"), as_of, (d_now - d_at).days))
    return out


def summary(rows):
    """The part of the witness log that goes into a rendered state: the last publication, and where."""
    if not rows:
        return None
    last = rows[-1]
    return {"at": str(last.get("at") or ""), "where": str(last.get("where") or ""),
            "anchor_sha256": str(last.get("anchor_sha256") or "")[:16],
            "lines": len(rows)}


def emit(anchor, anchor_path, where, at=None):
    at = str(at or today()).strip()
    sha = _digest(anchor_path)
    row = {"at": at, "where": where, "until": str(anchor.get("until") or "").strip(),
           "counts": _counts(anchor), "heads": _heads(anchor), "anchor_sha256": sha,
           "line": line_of(anchor, sha, where, at), "by": "release/witness.py"}
    with io.open(LOG, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
    return row


def selftest():
    import shutil
    import tempfile
    checks = []

    def c(name, ok):
        checks.append((name, bool(ok)))

    tmp = tempfile.mkdtemp()
    try:
        apath = os.path.join(tmp, "custody-anchor.json")
        rows = [{"role": "answering", "kid": "ed25519:aa", "holder": "Steven Zhao", "from": None,
                 "at": "2026-12-09", "until": "2027-12-09"},
                {"role": "standing", "kid": "ed25519:bb", "holder": "Steven Zhao", "from": None,
                 "at": "2026-12-09", "until": "2027-12-09"}]
        S = standing_module()
        a1 = S.anchor_of(rows, at="2026-12-09", until="2027-12-09")
        with io.open(apath, "w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(a1, sort_keys=True, indent=2) + "\n")
        sha1 = _digest(apath)
        w1 = {"at": "2026-12-09", "where": "git:someone/bridge", "until": "2027-12-09",
              "counts": _counts(a1), "heads": _heads(a1), "anchor_sha256": sha1,
              "line": line_of(a1, sha1, "git:someone/bridge", "2026-12-09")}
        c("one witness line about the anchor that is in the tree is accepted",
          witness_problems(a1, apath, [w1], "2026-12-09") == [])
        c("a tree with no witness log is refused",
          any("publishes no witness log" in p for p in witness_problems(a1, apath, None)))
        c("a witness log that is empty is refused",
          any("published nowhere" in p for p in witness_problems(a1, apath, [], "2026-12-09")))
        c("a witness line naming no place is refused",
          any("promise to publish" in p for p in witness_problems(
              a1, apath, [dict(w1, where="elsewhere", line=line_of(a1, sha1, "elsewhere", "2026-12-09"))],
              "2026-12-09")))
        c("a witness line dated badly is refused",
          any("can tell when" in p for p in witness_problems(
              a1, apath, [dict(w1, at="soon")], "2026-12-09")))

        # The anchor moves forward: a new line, and the last one has to be about the new anchor.
        rows2 = rows + [{"role": "standing", "kid": "ed25519:bb", "holder": "Steven Zhao",
                         "from": "ed25519:bb", "at": "2027-11-01", "until": "2028-10-31"}]
        a2 = S.anchor_of(rows2, at="2027-11-02", until="2028-11-01")
        with io.open(apath, "w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(a2, sort_keys=True, indent=2) + "\n")
        sha2 = _digest(apath)
        w2 = {"at": "2027-11-02", "where": "git:someone/bridge", "until": "2028-11-01",
              "counts": _counts(a2), "heads": _heads(a2), "anchor_sha256": sha2,
              "line": line_of(a2, sha2, "git:someone/bridge", "2027-11-02")}
        c("a re-anchored chain with no new witness line is refused",
          any("the head moved and nobody outside was told" in p
              for p in witness_problems(a2, apath, [w1], "2027-11-02")))
        c("and one new line about the new anchor makes it clean",
          witness_problems(a2, apath, [w1, w2], "2027-11-02") == [])
        c("a witness line that reports fewer lines than an earlier one is refused",
          any("cannot be the thing the witness log quietly records" in p for p in witness_problems(
              a2, apath, [w2, w1], "2027-11-02")))
        c("two different heads for the same length are refused",
          any("same length cannot be two different chains" in p for p in witness_problems(
              a2, apath,
              [dict(w2, heads=dict(_heads(a2), standing="0" * 64),
                    line=line_of({"roles": {role: {"count": _counts(a2)[role],
                                                   "head": "0" * 64 if role == "standing" else _heads(a2)[role]}
                                          for role in ROLES}, "until": a2.get("until")},
                                 sha2, "git:someone/bridge", "2027-11-02")),
               dict(w2, heads=dict(_heads(a2), standing="1" * 64),
                    line=line_of({"roles": {role: {"count": _counts(a2)[role],
                                                   "head": "1" * 64 if role == "standing" else _heads(a2)[role]}
                                          for role in ROLES}, "until": a2.get("until")},
                                 sha2, "git:someone/bridge", "2027-11-02"))],
              "2027-11-02")))
        c("a witness line whose text drifted from its fields is refused",
          any("drifted apart" in p for p in witness_problems(
              a2, apath, [w1, dict(w2, line=w2["line"].replace("v1", "v2"))], "2027-11-02")))
        c("an anchor rewritten after it was witnessed is refused",
          any("rewritten after it was witnessed" in p for p in witness_problems(
              a1, apath, [w1], "2026-12-09")))
        c("a head nobody republished for more than a year is refused",
          any("nobody has published this head" in p
              for p in witness_problems(a2, apath, [w1, w2], "2028-11-03")))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    for name, ok in checks:
        print("  %s %s" % ("ok  " if ok else "FAIL", name))
    print("witness self-test %d/%d" % (sum(1 for _n, ok in checks if ok), len(checks)))
    return 0 if all(ok for _n, ok in checks) else 1


def main(argv):
    if "--selftest" in argv:
        return selftest()
    S = standing_module()
    apath = S.ANCHOR
    anchor = S.load_anchor()
    if anchor is None:
        raise SystemExit("no anchor to witness: run release/standing.py --anchor first")
    as_of = None
    if "--as-of" in argv:
        i = argv.index("--as-of")
        as_of = argv[i + 1] if i + 1 < len(argv) else None
    if "--check" in argv:
        bad = witness_problems(anchor, apath, rows_from(), as_of)
        for b in bad:
            print("  BROKEN " + b)
        rows = rows_from() or []
        print("%d problem(s); %d witness line(s), last on %s"
              % (len(bad), len(rows), rows[-1].get("at") if rows else "(none)"))
        return 1 if bad else 0
    where = None
    if "--where" in argv:
        i = argv.index("--where")
        where = argv[i + 1] if i + 1 < len(argv) else None
    if not where:
        raise SystemExit("--where names the place this head is being published, as git:owner/repo or a url: "
                         "a witness line that does not say where is a promise to publish")
    # A place is outside when it cannot be a path in this checkout. A bare relative path would resolve
    # against the repository it is written from, which is the one thing a witness must not be.
    named_outside = where.startswith("git:") or "://" in where
    if not named_outside and os.path.abspath(where).startswith(ROOT):
        raise SystemExit("--where %r points inside this repository: a copy beside the original witnesses "
                         "nothing" % where)
    sha = _digest(apath)
    line = line_of(anchor, sha, where, as_of)
    if "--emit" in argv:
        row = emit(anchor, apath, where, as_of)
        bad = witness_problems(anchor, apath, rows_from(), as_of)
        if bad:
            for b in bad:
                print("  BROKEN " + b)
            return 1
        print("witness line recorded; publish this text outside and leave it there:")
        print(row["line"])
        return 0
    print(line)
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main(sys.argv[1:]))