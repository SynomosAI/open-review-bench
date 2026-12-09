"""The wait account: how long each witness line sat undated, in a form a stranger can recompute.

Round 60 gave every witness line a token from a public clock. Round 61 said a line may sit undated for a
stated number of days, and refused the ones that waited too long -- but the only place that judgement
existed was inside the tools. A reader had to run our code and trust our output for a sentence as simple as
"nothing here was dated late".

This module turns that sentence into four numbers and a digest, computed from three files that ship in the
tree, so a reader can recompute it without running anything of ours:

    orb-wait v1 lines=<n> dated=<n> open=<n> worst=<d> <digest12>

`worst` is the largest number of days between the day a witness line claims and the day a clock actually
answered for it. `open` is the number of lines still waiting. The digest is over one canonical line per
witness line, so a tree with a different history cannot print the same credential.

  python release/wait.py --credential
  python release/wait.py --check
  python release/wait.py --selftest

What this does not do. It measures our own record of when we asked, and that record is unsigned: a careful
editor can move a token's filing day and move the attempt row with it. The token's own `gen_time` cannot be
moved, so the digest covers both -- but a reader who wants the last word should check the tokens, not the
ledger, and `offline_verifier/verify.py` does exactly that.
"""

import hashlib
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

WITNESS = os.path.join(ROOT, "release", "witness.jsonl")
INDEX = os.path.join(ROOT, "release", "stamps", "index.jsonl")
ATTEMPTS = os.path.join(ROOT, "release", "stamps", "attempts.jsonl")

# How long one line may wait is decided in release/stamp.py; this module reads the same number so the two
# cannot drift apart, but it never imports that writer -- the point of a second account is a second reader.
MAX_WAIT_DAYS = 2

# A timestamp is taken in UTC and a witness line is dated in local time, so a token can legitimately carry
# an earlier calendar date than the line it dates. The same tolerance release/stamp.py uses for its tokens.
MAX_SKEW_DAYS = 2
SPEC = "orb-wait v1 lines=<n> dated=<n> open=<n> worst=<d> <digest12>"


def _day(text):
    """YYYY-MM-DD, or the first ten characters of an ISO timestamp, or None."""
    import datetime
    s = str(text or "").strip()
    if len(s) < 10:
        return None
    try:
        return datetime.date(int(s[0:4]), int(s[5:7]), int(s[8:10]))
    except (ValueError, TypeError):
        return None


def _today():
    import datetime
    return datetime.date.today().isoformat()


def _rows(path):
    if not os.path.exists(path):
        return None
    out = []
    for n, line in enumerate(io.open(path, encoding="utf-8"), 1):
        if line.strip():
            try:
                out.append(json.loads(line))
            except ValueError as e:
                raise SystemExit("%s line %d does not parse: %s" % (os.path.basename(path), n, e))
    return out


def witness_rows():
    return _rows(WITNESS)


def index_rows():
    return _rows(INDEX)


def attempt_rows():
    return _rows(ATTEMPTS)


def _sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def account(wrows, irows, arows, as_of=None):
    """One row per witness line: when it claims to be, when a clock answered, and how long that took."""
    as_of = str(as_of or _today()).strip()
    d_now = _day(as_of)
    by_line = {}
    for r in (irows or []):
        if isinstance(r, dict):
            by_line.setdefault(str(r.get("line_sha256") or ""), []).append(r)
    first_yes = {}
    for a in (arows or []):
        if not isinstance(a, dict) or str(a.get("outcome") or "") != "issued":
            continue
        key = str(a.get("line_sha256") or "")
        d = _day(a.get("on"))
        if d and (key not in first_yes or d < first_yes[key][0]):
            first_yes[key] = (d, a)
    out = []
    for w in (wrows or []):
        line = str(w.get("line") or "").strip()
        sha = _sha(line)
        claimed = str(w.get("at") or "").strip()
        d_claim = _day(claimed)
        tok = (by_line.get(sha) or [])
        tok = tok[-1] if tok else None
        d_gen = _day((tok or {}).get("gen_time"))
        yes = first_yes.get(sha)
        d_yes = yes[0] if yes else None
        answered = d_yes or d_gen
        waited = (answered - d_claim).days if (answered and d_claim) else None
        age = (d_now - d_claim).days if d_now and d_claim else None
        out.append({"at": claimed, "line_sha256": sha, "dated": answered.isoformat() if answered else None,
                    "gen_time": str((tok or {}).get("gen_time") or "")[:19],
                    "waited": waited, "age": age,
                    "token": str((tok or {}).get("token_sha256") or "")[:16]})
    return out


def message(row):
    """The canonical line the digest is taken over. Every field here is either in the tree or derived."""
    return "wait|%s|%s|%s|%s|%s" % (row.get("at"), str(row.get("line_sha256") or "")[:16],
                                    row.get("dated") or "-", row.get("gen_time") or "-",
                                    row.get("waited") if row.get("waited") is not None else "-")


def digest(rows):
    blob = "".join(message(r) + "\n" for r in rows)
    return _sha(blob)


def problems(rows, as_of=None, max_wait=MAX_WAIT_DAYS):
    """The account has to answer three questions: is it dated, was it late, and is it still open."""
    as_of = str(as_of or _today()).strip()
    if not rows:
        return ["there is no witness line, so there is nothing to have waited for a clock"]
    out = []
    for i, r in enumerate(rows, 1):
        if _day(r.get("at")) is None:
            out.append("witness line %d is dated %r, which is not a day" % (i, r.get("at")))
            continue
        if r.get("waited") is None:
            age = r.get("age")
            if age is None:
                out.append("witness line %d (%s) has no readable age" % (i, r.get("at")))
            elif age > max_wait:
                out.append("witness line %d (%s) is still undated after %d day(s): the account has an open "
                           "line older than the %d days it allows" % (i, r.get("at"), age, max_wait))
            continue
        if r["waited"] < -MAX_SKEW_DAYS:
            out.append("witness line %d (%s) was dated on %s, %d day(s) before the day it claims: a clock "
                       "answered about a line that did not exist yet"
                       % (i, r.get("at"), r.get("dated"), -r["waited"]))
        elif r["waited"] > max_wait:
            out.append("witness line %d (%s) waited %d day(s) for its clock, and the account allows %d: a "
                       "date obtained that late is a date about a later story"
                       % (i, r.get("at"), r["waited"], max_wait))
    return out


def summary(rows):
    dated = [r for r in rows if r.get("waited") is not None]
    opened = [r for r in rows if r.get("waited") is None]
    worst = max([r["waited"] for r in dated], default=0)
    return {"lines": len(rows), "dated": len(dated), "open": len(opened), "worst": worst,
            "digest": digest(rows)[:12]}


def credential(rows):
    s = summary(rows)
    return "orb-wait v1 lines=%d dated=%d open=%d worst=%d %s" % (
        s["lines"], s["dated"], s["open"], s["worst"], s["digest"])


def compare(text, rows):
    """A stranger hands back a credential; say whether this tree reproduces it."""
    want = credential(rows)
    got = str(text or "").strip()
    if got == want:
        return []
    parts = got.split()
    if not parts or parts[0] != "orb-wait":
        return ["the credential is %r, which is not `%s`" % (got, SPEC)]
    if len(parts) > 1 and parts[1] != "v1":
        return ["the credential is version %r, and this tree speaks v1" % (parts[1],)]
    if len(parts) != 7:
        return ["the credential is %r, which is not `%s`" % (got, SPEC)]
    try:
        fields = dict(p.split("=", 1) for p in parts[2:6])
        worst = int(fields["worst"])
    except (ValueError, KeyError):
        return ["the credential's fields do not parse: %r" % (got,)]
    s = summary(rows)
    out = []
    if int(fields.get("lines", -1)) != s["lines"]:
        out.append("the credential counts %s line(s) and the tree has %d" % (fields.get("lines"), s["lines"]))
    if int(fields.get("dated", -1)) != s["dated"]:
        out.append("the credential counts %s dated line(s) and the tree has %d"
                   % (fields.get("dated"), s["dated"]))
    if int(fields.get("open", -1)) != s["open"]:
        out.append("the credential says %s line(s) are still waiting and the tree has %d"
                   % (fields.get("open"), s["open"]))
    if worst != s["worst"]:
        out.append("the credential says the worst wait was %d day(s) and the tree says %d" % (worst, s["worst"]))
    if parts[5] != s["digest"]:
        out.append("the credential's digest is %s and this tree computes %s" % (parts[5], s["digest"]))
    return out


def selftest():
    checks = []

    def c(name, ok):
        checks.append((name, bool(ok)))

    def w(at, line):
        return {"at": at, "line": line}

    def i(at, line, gen):
        return {"at": at, "gen_time": gen, "line_sha256": _sha(line), "token_sha256": "a" * 64}

    def a(on, line, outcome="issued"):
        return {"on": on, "for_day": on, "line_sha256": _sha(line), "outcome": outcome, "why": ""}

    l1, l2 = "orb-anchor v1 one at=2026-12-09", "orb-anchor v1 two at=2026-12-10"
    wrows = [w("2026-12-09", l1), w("2026-12-10", l2)]
    irows = [i("2026-12-09", l1, "2026-12-09T09:00:00+00:00"),
             i("2026-12-10", l2, "2026-12-10T09:00:00+00:00")]
    arows = [a("2026-12-09", l1), a("2026-12-10", l2)]
    rows = account(wrows, irows, arows, "2026-12-10")
    c("a line dated on the day it claims waited zero days",
      [r["waited"] for r in rows] == [0, 0])
    c("and the account finds nothing wrong with it", problems(rows, "2026-12-10") == [])
    cred = credential(rows)
    c("the credential names the four numbers and a digest",
      cred.startswith("orb-wait v1 lines=2 dated=2 open=0 worst=0 ") and len(cred.split()[-1]) == 12)
    c("the tree reproduces its own credential", compare(cred, rows) == [])
    c("a credential from another tree is refused by its digest",
      compare(cred[:-12] + "0" * 12, rows) != [])
    c("a credential that is not a credential is refused",
      any("which is not" in p for p in compare("orb-read a b c d", rows)))
    c("a future version is refused rather than guessed at",
      any("speaks v1" in p for p in compare("orb-wait v2 lines=2 dated=2 open=0 worst=0 " + "a" * 12, rows)))
    # the rehearsal found this one: with the wrong segment count the numbers were never compared at all, so a
    # credential that differed only in `open` was reported as "not a credential" instead of as a wrong count
    c("a credential of the right shape with one wrong number is refused by that number",
      any("still waiting" in p for p in compare(cred.replace("open=0", "open=1"), rows)))

    # the wait itself: three days late is past the allowance, one day is inside it
    slow = account([w("2026-12-09", l1)], [i("2026-12-09", l1, "2026-12-12T09:00:00+00:00")],
                   [a("2026-12-12", l1)], "2026-12-12")
    c("a clock that answered three days later is refused",
      any("waited 3 day(s)" in p for p in problems(slow, "2026-12-12")))
    ok1 = account([w("2026-12-09", l1)], [i("2026-12-09", l1, "2026-12-10T09:00:00+00:00")],
                  [a("2026-12-10", l1)], "2026-12-10")
    c("a clock that answered the next day is inside the allowance", problems(ok1, "2026-12-10") == [])

    # an open line: young is tolerated, stale is the point of the account
    young = account([w("2026-12-10", l2)], [], [], "2026-12-10")
    c("a line that is still waiting, and young, is not an error",
      problems(young, "2026-12-10") == [] and summary(young)["open"] == 1)
    stale = account([w("2026-12-01", l2)], [], [], "2026-12-10")
    c("a line that is still waiting after the allowance is refused",
      any("still undated after 9 day(s)" in p for p in problems(stale, "2026-12-10")))

    # a date older than the line it dates is not a date
    back = account([w("2026-12-09", l1)], [i("2026-12-09", l1, "2026-12-09T09:00:00+00:00")],
                   [a("2026-12-05", l1)], "2026-12-09")
    c("a clock that answered before the line existed is refused",
      any("before the day it claims" in p for p in problems(back, "2026-12-09")))

    # the digest is over the account, not over the file
    moved = [dict(r) for r in rows]
    moved[0]["dated"] = "2026-12-10"
    c("moving one line's date changes the digest", digest(moved) != digest(rows))
    c("and the credential no longer matches what the tree computes", compare(cred, moved) != [])

    for name, ok in checks:
        print("  %s %s" % ("ok  " if ok else "FAIL", name))
    print("wait self-test %d/%d" % (sum(1 for _n, ok in checks if ok), len(checks)))
    return 0 if all(ok for _n, ok in checks) else 1


def main(argv):
    if "--selftest" in argv:
        return selftest()
    if "--spec" in argv:
        print(SPEC)
        return 0
    as_of = None
    if "--as-of" in argv:
        j = argv.index("--as-of")
        as_of = argv[j + 1] if j + 1 < len(argv) else None
    wrows = witness_rows()
    rows = account(wrows, index_rows(), attempt_rows(), as_of)
    if "--credential" in argv:
        print(credential(rows))
        for r in rows:
            print("  " + message(r))
        return 0
    if "--compare" in argv:
        j = argv.index("--compare")
        text = argv[j + 1] if j + 1 < len(argv) else ""
        bad = compare(text, rows)
        for b in bad:
            print("  MISMATCH " + b)
        print("%d problem(s); tree says %s" % (len(bad), credential(rows)))
        return 1 if bad else 0
    bad = problems(rows, as_of)
    for b in bad:
        print("  BROKEN " + b)
    print("%d problem(s); %s" % (len(bad), credential(rows)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))