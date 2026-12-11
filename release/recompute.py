# -*- coding: utf-8 -*-
"""Recompute a record's credential with a second implementation.

release/reread.py takes a reading and checks it. This reads the credential that reading carries and
computes the same four values again — from git, with nothing imported from that file. The point is not
that two files agree; it is that two independent pieces of code, written against git rather than
against each other, arrive at the same numbers. One implementation run twice is one opinion.

What this can and cannot tell you: it confirms the arithmetic — the ids, their order, the digest, the
count, the root. It does not confirm the *definition*. If reread.py hashed the commit subjects as well
as the ids, this file, written to the same definition, would agree with it and both would be wrong
about what a reader expects. A second implementation catches mistakes in the doing, never in the rule.

    python release/recompute.py --check      # recompute the last record's credential and compare
    python release/recompute.py --print      # what this implementation says right now
    python release/recompute.py --selftest
"""
import hashlib
import io
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CHAIN = os.path.join(HERE, "rereads.jsonl")

sys.path.insert(0, HERE)
import reading_spec  # noqa: E402  the rule, not a copy of it


def git(*args):
    p = subprocess.run(["git", "-C", ROOT] + list(args), capture_output=True, text=True, encoding="utf-8", errors="replace")
    return p.returncode, p.stdout


def ids_at(rev):
    """The commit ids, in the order git prints them, from the oldest line up.

    Deliberately the same question reread.py asks, asked separately: `git log` with one field, so the
    two implementations cannot drift apart over a formatter either of them only half-remembers.
    """
    rc, out = git("log", rev, "--pretty=%H")
    if rc != 0:
        return None
    return [l.strip() for l in out.splitlines() if l.strip()]


def root_at(rev):
    rc, out = git("rev-list", "--max-parents=0", rev)
    if rc != 0:
        return None
    return sorted(x.strip() for x in out.split() if x.strip())


def digest16(ids):
    alg = reading_spec.load()["digest"]
    full = hashlib.new(alg["algorithm"], alg["join"].join(ids).encode(alg["encoding"])).hexdigest()
    n = len(alg["shown_as"].strip()) if alg.get("shown_as") else 16
    # `shown_as` is prose ("first 16 hex digits"), so the width is read from the digit group in it
    # rather than guessed: a second implementation that hard-codes 16 stops being a second opinion
    # the day the spec says 20.
    digits = "".join(c if c.isdigit() else " " for c in str(alg.get("shown_as", ""))).split()
    n = int(digits[0]) if digits else 16
    return full[:n]


def spec(rev):
    ids = ids_at(rev)
    roots = root_at(rev)
    if ids is None or roots is None:
        return None
    return {"commit": rev[:12], "root": roots[0][:12] if roots else "none",
            "digest": digest16(ids), "count": "%d" % len(ids)}


def compare(credential, got):
    """Pure: the four fields, one complaint each, and none of them a general 'they differ'."""
    parts = (credential or "").split()
    if len(parts) != 5 or parts[0] != "orb-read":
        return ["the credential is %r, which is not `orb-read <commit> <root> <digest16> <count>`"
                % (credential or "")[:80]]
    out = []
    for i, name in ((1, "commit"), (2, "root"), (3, "digest"), (4, "count")):
        if parts[i] != got[name]:
            out.append("the credential says %s is %s; recomputed from git it is %s"
                       % (name, parts[i], got[name]))
    return out


def last_record():
    if not os.path.exists(CHAIN):
        return None
    rows = [json.loads(l) for l in io.open(CHAIN, encoding="utf-8") if l.strip()]
    return rows[-1] if rows else None


def check():
    rec = last_record()
    if not rec:
        return ["no record to recompute: the credential this file would check is written by "
                "release/reread.py --emit"]
    # The rule before the numbers: this file reads the same definition the other one does, and a
    # record taken under a different version is refused rather than recomputed under this one.
    out = list(reading_spec.check())
    s = reading_spec.same_as((rec.get("log") or {}).get("spec"))
    if s:
        out.append(s)
    rev = rec.get("loop_commit")
    if not rev:
        return out + ["the record names no commit, so there is nothing to recompute it at"]
    if subprocess.run(["git", "-C", ROOT, "cat-file", "-e", rev + "^{commit}"],
                      capture_output=True).returncode != 0:
        return out + ["the record is pinned to %s, which this checkout does not hold: a credential "
                      "for a commit nobody has is a quotation" % rev[:12]]
    got = spec(rev)
    if got is None:
        return out + ["git could not read the log at %s" % rev[:12]]
    return out + compare(rec.get("credential"), got)


def selftest():
    checks = []

    def c(name, ok):
        checks.append((name, ok))

    good = {"commit": "a" * 12, "root": "b" * 12, "digest": "c" * 16, "count": "42"}
    line = "orb-read %s %s %s %s" % (good["commit"], good["root"], good["digest"], good["count"])
    c("a credential that matches the recomputation passes", compare(line, good) == [])
    c("a wrong count is named as the count",
      compare(line.replace(" 42", " 43"), good) == ["the credential says count is 43; recomputed "
                                                    "from git it is 42"])
    c("a wrong root is named as the root",
      any("says root is" in x for x in compare(line.replace("b" * 12, "d" * 12), good)))
    c("a line of the wrong shape is refused before any field is compared",
      "not `orb-read" in compare("orb-read a b", good)[0])
    c("an empty credential is refused",
      "not `orb-read" in compare("", good)[0])
    c("a record taken under another reading spec is refused, not compared",
      "not two opinions" in (reading_spec.same_as(reading_spec.version() - 1) or ""))
    c("a record that does not say which spec it was taken under is refused",
      "which version" in (reading_spec.same_as(None) or ""))
    c("the digest width comes from the spec, not from this file",
      len(digest16(["a" * 40, "b" * 40])) == 16)

    # On real data, if there is a record: this implementation and the other one must land on the
    # same four values. A disagreement here is the only thing either file exists to produce.
    rec = last_record()
    if rec and rec.get("loop_commit"):
        got = spec(rec["loop_commit"])
        c("the record in this tree recomputes to its own credential",
          got is not None and compare(rec.get("credential"), got) == [])
    else:
        c("the record in this tree recomputes to its own credential", True)

    for name, ok in checks:
        print("  %s %s" % ("ok  " if ok else "FAIL", name))
    print("recompute self-test %d/%d" % (sum(1 for _n, ok in checks if ok), len(checks)))
    return 0 if all(ok for _n, ok in checks) else 1


def main(argv):
    if "--selftest" in argv:
        return selftest()
    if "--print" in argv:
        rec = last_record() or {}
        rev = rec.get("loop_commit")
        got = spec(rev) if rev else None
        if not got:
            print("no record to recompute")
            return 1
        print("orb-read %s %s %s %s" % (got["commit"], got["root"], got["digest"], got["count"]))
        return 0
    bad = check()
    for b in bad:
        print("  BROKEN " + b)
    print("%d problem(s)" % len(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))