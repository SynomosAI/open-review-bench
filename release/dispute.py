# -*- coding: utf-8 -*-
"""No dispute is a finding, and a finding has to be written down.

Every other number in this repository says what was measured. This one says what was not found, and
silence is not a record: "nobody has disputed the credential" has, until now, been true in the way that
untested code is correct. So the ledger exists and is empty, on purpose, and the state file says which
credential that emptiness is about. When somebody disputes a reading they append one line to
release/disputes.jsonl; the next render cannot clear it, only count it, and a state that claims zero
while the ledger holds an open line is refused by name.

The empty file is the point. A repository with no disputes and a repository where nobody looked are
indistinguishable from the outside; this file is what makes the first one say so.

    python release/dispute.py --check     # is the record still true of this reading?
    python release/dispute.py --render    # write it again, against the credential in the tree
    python release/dispute.py --selftest
"""
import hashlib
import io
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LEDGER = os.path.join(HERE, "disputes.jsonl")
STATE = os.path.join(HERE, "dispute-state.json")
CHAIN = os.path.join(HERE, "rereads.jsonl")

FIELDS = ("on", "by", "credential", "claim", "status")


def entries():
    if not os.path.exists(LEDGER):
        return None
    out = []
    for line in io.open(LEDGER, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        out.append(json.loads(line))
    return out


def open_ones(rows):
    """Pure: the disputes nobody has answered yet."""
    return [r for r in rows if str(r.get("status", "")).lower() != "settled"]


def malformed(rows):
    """Pure: a dispute has to be arguable — a claim, a name, and which credential it is about."""
    out = []
    for i, r in enumerate(rows, 1):
        missing = [f for f in FIELDS if not str(r.get(f, "")).strip()]
        if missing:
            out.append("dispute line %d has no %s: a complaint with no claim is not a dispute, it is "
                       "a mood" % (i, ", ".join(missing)))
    return out


ANSWER_FIELDS = ("answered_by", "answered_on", "answered_as_of", "why", "claim_sha256", "led_to")


def settled_problems(rows):
    """Pure: settling is a claim about the dispute, so it needs an author and the complaint it answered."""
    out = []
    for i, r in enumerate(rows, 1):
        if str(r.get("status", "")).lower() != "settled":
            continue
        missing = [f for f in ANSWER_FIELDS if not str(r.get(f, "")).strip()]
        if missing:
            out.append("dispute line %d is settled with no %s: a settled line with no author is the "
                       "shape of one that was edited rather than answered" % (i, ", ".join(missing)))
            continue
        want = hashlib.sha256(str(r.get("claim", "")).encode("utf-8")).hexdigest()[:16]
        if r["claim_sha256"] != want:
            out.append("dispute line %d says it settled claim %r but the claim it carries hashes to %r: "
                       "answering a dispute is not the place to rewrite it" % (i, r["claim_sha256"], want))
    return out


def git_changes(commits):
    """Which files each commit touched, asked of git rather than of the ledger."""
    out = {}
    for c in commits:
        try:
            r = subprocess.run(["git", "show", "--name-only", "--pretty=format:", c],
                               cwd=ROOT, capture_output=True, text=True)
        except OSError:
            out[c] = None
            continue
        if r.returncode != 0:
            out[c] = None
            continue
        out[c] = set(x.strip().replace("\\", "/") for x in r.stdout.splitlines() if x.strip())
    return out


def diff_fingerprint(commit, path):
    """What that commit did to that file: lines added, lines removed, and the blob it left behind."""
    num = subprocess.run(["git", "show", "--numstat", "--pretty=format:", commit, "--", path],
                         cwd=ROOT, capture_output=True, text=True)
    if num.returncode != 0 or not num.stdout.strip():
        return None
    added = removed = 0
    for line in num.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
            added += int(parts[0])
            removed += int(parts[1])
    blob = subprocess.run(["git", "rev-parse", "%s:%s" % (commit, path)],
                          cwd=ROOT, capture_output=True, text=True)
    sha = blob.stdout.strip()[:12] if blob.returncode == 0 else ""
    return {"added": added, "removed": removed, "file_sha": sha}


def fingerprints(rows):
    """Ask git about every (commit, file) the ledger actually names."""
    out = {}
    for r in rows:
        led = r.get("led_to")
        if isinstance(led, dict) and led.get("commit") and led.get("file"):
            key = (str(led["commit"]).strip(), str(led["file"]).strip().replace("\\", "/"))
            out[key] = diff_fingerprint(*key)
    return out


def led_to_problems(rows, changes, facts=None):
    """Pure: an answer either points at the change it caused, or says in words that there was none."""
    out = []
    for i, r in enumerate(rows, 1):
        if str(r.get("status", "")).lower() != "settled":
            continue
        led = r.get("led_to")
        if isinstance(led, dict):
            c = str(led.get("commit", "")).strip()
            f = str(led.get("file", "")).strip().replace("\\", "/")
            if not c or not f:
                out.append("dispute line %d says it led to a change but names no %s"
                           % (i, "commit" if not c else "file"))
                continue
            touched = changes.get(c, "?")
            if touched is None:
                out.append("dispute line %d points at commit %r, which git cannot show" % (i, c))
            elif touched == "?":
                out.append("dispute line %d points at commit %r, which was never asked about" % (i, c))
            elif f not in touched:
                out.append("dispute line %d says it led to %s, and commit %r touched %r instead: an answer "
                           "that points at the wrong file is a correction nobody can find"
                           % (i, f, c, sorted(touched)[:4]))
                continue
            else:
                want = (facts or {}).get((c, f))
                if want is None:
                    out.append("dispute line %d names %s in %r and nothing was computed for it" % (i, f, c))
                    continue
                for k in ("added", "removed", "file_sha"):
                    if led.get(k) in (None, ""):
                        out.append("dispute line %d says it led to a change and has no %s: naming the file "
                                   "is not saying what changed in it" % (i, k))
                        break
                else:
                    if (led["added"], led["removed"], led["file_sha"]) != \
                            (want["added"], want["removed"], want["file_sha"]):
                        out.append("dispute line %d records %r/-%r at %r, and git says %r/-%r at %r: a "
                                   "fingerprint that does not recompute is a citation, not a change"
                                   % (i, led["added"], led["removed"], led["file_sha"],
                                      want["added"], want["removed"], want["file_sha"]))
        elif isinstance(led, str):
            if not led.startswith("none:"):
                out.append("dispute line %d has led_to %r: neither a {commit, file} nor 'none: <reason>'"
                           % (i, led[:50]))
            elif len(led.split("none:", 1)[1].strip()) < 10:
                out.append("dispute line %d says nothing changed and gives no reason: 'acknowledged, nothing "
                           "to fix' is a legitimate outcome, and it needs a sentence" % i)
        else:
            out.append("dispute line %d is settled with no led_to: whether an answer corrected anything is "
                       "the difference between an apology and a fix" % i)
    return out


def current_credential():
    if not os.path.exists(CHAIN):
        return None
    rows = [json.loads(l) for l in io.open(CHAIN, encoding="utf-8") if l.strip()]
    return (rows[-1].get("credential") or "").strip() if rows else None


def state_of(rows, credential, today):
    op = open_ones(rows)
    return {"as_of": credential, "checked_on": today, "disputes": len(rows), "open": len(op),
            "open_ids": [r.get("credential") for r in op],
            "changed_lines": {"added": sum(int((r.get("led_to") or {}).get("added") or 0) for r in rows
                                           if isinstance(r.get("led_to"), dict)),
                              "removed": sum(int((r.get("led_to") or {}).get("removed") or 0) for r in rows
                                             if isinstance(r.get("led_to"), dict))},
            "says": "no open dispute" if not op else "%d open dispute(s)" % len(op)}


def render(today=None):
    rows = entries()
    if rows is None:
        raise SystemExit("release/disputes.jsonl is missing: an empty ledger is a record, a missing "
                         "one is an oversight")
    bad = malformed(rows) + settled_problems(rows)
    if bad:
        raise SystemExit("; ".join(bad))
    cred = current_credential()
    if not cred:
        raise SystemExit("no reading to attach this to: run release/reread.py --emit first")
    st = state_of(rows, cred, today or _today())
    io.open(STATE, "w", encoding="utf-8", newline="\n").write(
        json.dumps(st, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    parts = cred.split()
    print("dispute state: %s, as of %s"
          % (st["says"], (parts[1] if len(parts) > 1 else cred)[:12]))
    return st


def check():
    out = []
    rows = entries()
    if rows is None:
        return ["release/disputes.jsonl is missing: a repository where nobody looked and a repository "
                "where nobody disputed look the same from outside, and this file is the difference"]
    out.extend(malformed(rows))
    out.extend(settled_problems(rows))
    commits = sorted({r["led_to"]["commit"] for r in rows
                      if isinstance(r.get("led_to"), dict) and str(r["led_to"].get("commit", "")).strip()})
    if commits:
        out.extend(led_to_problems(rows, git_changes(commits), fingerprints(rows)))
    if not os.path.exists(STATE):
        return out + ["no dispute state: an empty ledger with no record of when it was read is an "
                      "empty file"]
    st = json.load(io.open(STATE, encoding="utf-8"))
    cred = current_credential()
    if cred is None:
        return out + ["no reading in release/rereads.jsonl, so the state cannot be about one"]
    if (st.get("as_of") or "").strip() != cred:
        out.append("the dispute state is about %r and the reading in the tree is %r: a finding has to "
                   "be re-affirmed against the reading it is about, or it is a finding about an older "
                   "reading wearing the new one's name"
                   % ((st.get("as_of") or "")[:40], cred[:40]))
    want = state_of(rows, cred, st.get("checked_on"))
    if st.get("open") != want["open"] or st.get("disputes") != want["disputes"]:
        out.append("the state says %r dispute(s), %r open; the ledger holds %r and %r"
                   % (st.get("disputes"), st.get("open"), want["disputes"], want["open"]))
    return out


def _today():
    import datetime
    return datetime.date.today().isoformat()


def selftest():
    checks = []

    def c(name, ok):
        checks.append((name, ok))

    good = {"on": "2026-12-09", "by": "someone", "credential": "orb-read a b c 1",
            "claim": "the count is wrong", "status": "open"}
    settled = dict(good, status="settled")
    c("an empty ledger has no open disputes", open_ones([]) == [])
    c("an open dispute is counted", len(open_ones([good])) == 1)
    c("a settled dispute is not", open_ones([settled]) == [])
    c("a state of no disputes says so in words", state_of([], "orb-read a", "d")["says"] ==
      "no open dispute")
    c("a state with one open dispute counts it", state_of([good], "orb-read a", "d")["open"] == 1)
    c("a dispute with no claim is refused", malformed([dict(good, claim="")]) != [])
    c("a dispute with no author is refused", malformed([dict(good, by=" ")]) != [])
    answered = dict(settled, answered_by="Steven", answered_on="2026-12-09",
                    answered_as_of="orb-read a b c 1", why="recounted",
                    claim_sha256=hashlib.sha256(good["claim"].encode("utf-8")).hexdigest()[:16],
                    led_to="none: the reading was right and the credential matches")
    c("a settled line that says who answered it is accepted", settled_problems([answered]) == [])
    c("a settled line with no author is refused", settled_problems([settled]) != [])
    c("a settled line whose claim was rewritten is refused",
      settled_problems([dict(answered, claim=good["claim"] + " (and the count is fine)")]) != [])
    fixed = dict(answered, led_to={"commit": "abc1234def56", "file": "release/reread.py",
                                   "added": 12, "removed": 3, "file_sha": "0123456789ab"})
    fact = {("abc1234def56", "release/reread.py"): {"added": 12, "removed": 3, "file_sha": "0123456789ab"}}
    c("an answer that names the change it caused is accepted",
      led_to_problems([fixed], {"abc1234def56": {"release/reread.py", "docs/x.md"}}, fact) == [])
    c("an answer pointing at the wrong file is refused",
      led_to_problems([fixed], {"abc1234def56": {"docs/x.md"}}, fact) != [])
    c("a settled line with no led_to is refused",
      settled_problems([dict(answered, led_to="")]) != [])
    c("a named change with no line counts is refused",
      led_to_problems([dict(fixed, led_to={"commit": "abc1234def56", "file": "release/reread.py"})],
                      {"abc1234def56": {"release/reread.py"}}, fact) != [])
    c("a fingerprint that does not recompute is refused",
      led_to_problems([dict(fixed, led_to={"commit": "abc1234def56", "file": "release/reread.py",
                                           "added": 1, "removed": 3, "file_sha": "0123456789ab"})],
                      {"abc1234def56": {"release/reread.py"}}, fact) != [])
    c("an answer that says nothing changed needs a reason",
      led_to_problems([dict(answered, led_to="none: ")], {}) != [])

    for name, ok in checks:
        print("  %s %s" % ("ok  " if ok else "FAIL", name))
    print("dispute self-test %d/%d" % (sum(1 for _n, ok in checks if ok), len(checks)))
    return 0 if all(ok for _n, ok in checks) else 1


def main(argv):
    if "--selftest" in argv:
        return selftest()
    if "--render" in argv:
        render()
        return 0
    bad = check()
    for b in bad:
        print("  BROKEN " + b)
    print("%d problem(s)" % len(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))