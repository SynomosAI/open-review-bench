"""What the release loop costs, counted from the log instead of remembered.

Two rounds in a row ended with the same sentence: "measure the commit-then-re-sign-then-freeze-then-
render loop". It was never measured, because the loop is the thing that eats the round. This is the
measurement, and it runs as a step inside the loop so that it cannot be skipped for the reason it
exists.

A round leaves two kinds of commit. One changes what the bench says. The other exists only because a
signature is bound to bytes: `--resign` refuses an uncommitted file, `--freeze-core` acts on a commit,
the census records a commit, and every one of those moves the tree again and needs a render. Those
commits are overhead, and the honest number is not "we made six commits", it is "of six commits, four
were the loop talking to itself".

  python release/loop.py --measure     # write publish/release-loop.json from the log
                       --emit        # the same thing, under the name the render plan calls it by
  python release/loop.py --check       # refuse a file that no longer matches the log
  python release/loop.py --selftest

Kinds, decided by the subject line and nothing else:

  work     the round changed something a reader would notice
  bind     a requirement was re-bound to a new file (--resign)
  freeze   core assets re-frozen after a commit (--freeze-core)
  census   the inventory frozen (census vNNN)
  render   the tree re-rendered after one of the above

The classifier is a reading of commit subjects, which is a weak instrument and says so: a commit
whose subject lies is counted wrong. What it does not do is guess from dates or from file paths, both
of which need the whole tree of a commit that may not be in the clone.

A round is counted once it is closed — once a later round has a commit. The round this file is
written in is still moving, and the commit that carries the file is one more line in the log, so a
number that includes that round can never be checked: recording it changes it. That is not a
concession to CI, it is the same shape as the report's two commits in round 26, one field doing two
jobs. The open round is written down and not checked, and it becomes checkable the moment the next
round commits.
"""

import io
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "publish", "release-loop.json")

ROUND = re.compile(r"round\s+(\d+)", re.I)
BIND = ("bound", "re-sign", "resign", "re-bind", "rebind")


def classify(subject):
    s = subject.lower()
    if "census" in s:
        return "census"
    if "re-freeze" in s or "freeze-core" in s or "frozen" in s:
        return "freeze"
    if any(w in s for w in BIND):
        return "bind"
    if "render" in s:
        return "render"
    return "work"


def parse(log_text):
    """(rounds) from `git log --pretty=%H\\t%ct\\t%s`, newest first, as git prints it."""
    rows = []
    for line in log_text.splitlines():
        parts = line.split("\t", 2)
        if len(parts) != 3:
            continue
        sha, when, subject = parts
        try:
            ts = int(when)
        except ValueError:
            continue
        rows.append((sha, ts, subject.strip()))
    rows.reverse()  # oldest first: a census belongs to the round it closes
    rounds = []
    current = None
    for sha, ts, subject in rows:
        m = ROUND.search(subject)
        if m:
            n = int(m.group(1))
            if current is None or current["round"] != n:
                current = {"round": n, "commits": 0, "first": ts, "last": ts,
                           "kinds": {"work": 0, "bind": 0, "freeze": 0, "census": 0, "render": 0}}
                rounds.append(current)
        if current is None:
            continue  # history before the first numbered round is not a round
        current["commits"] += 1
        current["last"] = max(current["last"], ts)
        current["first"] = min(current["first"], ts)
        current["kinds"][classify(subject)] += 1
    for r in rounds:
        r["seconds"] = r["last"] - r["first"]
        r["overhead"] = r["kinds"]["bind"] + r["kinds"]["freeze"] + r["kinds"]["census"] + r["kinds"]["render"]
    return rounds


def git_log(root=ROOT):
    p = subprocess.run(["git", "log", "--pretty=%H\t%ct\t%s"], cwd=root,
                       capture_output=True, text=True, encoding="utf-8")
    if p.returncode != 0:
        raise SystemExit("git log failed in %s: %s" % (root, (p.stderr or "").strip()[:200]))
    return p.stdout


def measure(root=ROOT):
    rounds = parse(git_log(root))
    if not rounds:
        raise SystemExit("no round seen in the log: the measurement would be an empty table")
    # A round is counted only once it is closed, i.e. once a later round has a commit. The round the
    # file is written in is still moving: its census and its render commits come after the write, and
    # the commit that carries this file is itself one more line in the log. A number that includes
    # them can never be checked, because the act of recording it changes it. So the open round is
    # reported and not checked, and it becomes checkable the moment the next round commits.
    closed = rounds[:-1]
    open_round = rounds[-1]
    commits = sum(r["commits"] for r in closed)
    overhead = sum(r["overhead"] for r in closed)
    doc = {
        "schema": "orb.release-loop/1",
        "measured_from": "git log --pretty=%H\\t%ct\\t%s",
        "closed_rounds": len(closed),
        "commits": commits,
        "overhead_commits": overhead,
        "overhead_share": round(100.0 * overhead / commits, 1) if commits else 0.0,
        "rounds": closed,
        "open_round": {k: open_round[k] for k in ("round", "commits", "overhead", "seconds", "first", "last")},
    }
    return doc


def check(root=ROOT, path=None):
    path = path or OUT
    out = []
    try:
        have = json.load(io.open(path, encoding="utf-8"))
    except (OSError, ValueError) as e:
        return ["%s is missing or unreadable: %s" % (os.path.relpath(path, root), e)]
    want = measure(root)
    if have.get("schema") != want["schema"]:
        out.append("the file says schema %r, this tool writes %r" % (have.get("schema"), want["schema"]))
    if have.get("commits") != want["commits"]:
        out.append("the file counts %r commits, the log has %d"
                   % (have.get("commits"), want["commits"]))
    hr = {r["round"]: r for r in have.get("rounds") or []}
    wr = {r["round"]: r for r in want["rounds"]}
    if have.get("closed_rounds") != want["closed_rounds"]:
        out.append("the file counts %r closed rounds, the log has %d"
                   % (have.get("closed_rounds"), want["closed_rounds"]))
    if (have.get("open_round") or {}).get("round") != want["open_round"]["round"]:
        out.append("the file's open round is %r, the log's newest round is %r"
                   % ((have.get("open_round") or {}).get("round"), want["open_round"]["round"]))
    for n in sorted(set(hr) | set(wr)):
        h, w = hr.get(n), wr.get(n)
        if h is None:
            out.append("round %d is in the log and not in the file" % n)
        elif w is None:
            out.append("round %d is in the file and not in the log" % n)
        elif (h.get("commits"), h.get("overhead")) != (w["commits"], w["overhead"]):
            out.append("round %d: the file says %r commits / %r overhead, the log says %d / %d"
                       % (n, h.get("commits"), h.get("overhead"), w["commits"], w["overhead"]))
    return out


def write(root=ROOT, path=None):
    path = path or OUT
    doc = measure(root)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    io.open(path, "w", encoding="utf-8", newline="\n").write(
        json.dumps(doc, ensure_ascii=False, indent=1) + "\n")
    return doc


def selftest():
    checks = []

    def c(name, ok):
        checks.append((name, bool(ok)))

    log = "\n".join([
        "b2\t400\tcensus v10",
        "b1\t380\tround 10: something a reader would notice",
        "c3\t300\tcensus v9",
        "a3\t280\tround 9: render after the core re-freeze",
        "a2\t200\tround 9: R1 bound on the commit that carries the gate",
        "a1\t100\tround 9: the plan covers every writer",
    ])
    r = parse(log)
    c("two rounds read out of the log", [x["round"] for x in r] == [9, 10])
    c("the census closes the round above it", r[0]["kinds"]["census"] == 1 and r[0]["commits"] == 4)
    c("overhead is the three commits that only move bytes", r[0]["overhead"] == 3)
    c("the work commit is not overhead", r[1]["overhead"] == 1 and r[1]["kinds"]["work"] == 1)
    c("seconds are the span, not the count", r[0]["seconds"] == 200)

    import shutil
    import tempfile
    d = tempfile.mkdtemp()
    try:
        repo = os.path.join(d, "r")
        os.makedirs(repo)
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t",
                   GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
        stamps = ["2026-12-09T10:00:00+00:00", "2026-12-09T10:03:00+00:00",
                  "2026-12-09T10:04:00+00:00"]
        subjects = ["round 1: a thing changed", "round 1: R1 bound", "census v1"]
        for when, subj in zip(stamps, subjects):
            env2 = dict(env, GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when)
            subprocess.run(["git", "-c", "commit.gpgsign=false", "commit", "-q", "--allow-empty",
                            "-m", subj], cwd=repo, env=env2, check=True)
        doc = measure(repo)
        c("a real three-commit history measures to zero closed rounds", len(doc["rounds"]) == 0
          and doc["open_round"]["commits"] == 3)
        # One more commit inside the open round: the file written a moment ago must still pass, or
        # the measurement can never survive the commit that carries it. This is the failure the
        # station reported in CI, one commit later than the local tree.
        env3 = dict(env, GIT_AUTHOR_DATE="2026-12-09T10:09:00+00:00",
                    GIT_COMMITTER_DATE="2026-12-09T10:09:00+00:00")
        subprocess.run(["git", "-c", "commit.gpgsign=false", "commit", "-q", "--allow-empty",
                        "-m", "round 1: render after the census"], cwd=repo, env=env3, check=True)
        path = os.path.join(repo, "loop.json")
        io.open(path, "w", encoding="utf-8", newline="\n").write(json.dumps(doc) + "\n")
        c("a commit inside the open round does not invalidate the file", check(repo, path) == [])
        subprocess.run(["git", "-c", "commit.gpgsign=false", "commit", "-q", "--allow-empty",
                        "-m", "round 2: the next round opens"], cwd=repo, env=env3, check=True)
        c("the round that closed is in the log and not in the file",
          any("round 1 is in the log" in x for x in check(repo, path)))
        doc = measure(repo)
        c("a closed round becomes checkable", doc["closed_rounds"] == 1
          and doc["rounds"][0]["round"] == 1 and doc["rounds"][0]["commits"] == 4)
        c("the share counts the closed rounds only", doc["commits"] == 4)
        io.open(path, "w", encoding="utf-8", newline="\n").write(json.dumps(doc) + "\n")
        c("a file that matches the closed rounds is accepted", check(repo, path) == [])
        doc2 = json.loads(json.dumps(doc))
        doc2["rounds"][0]["overhead"] = 0
        io.open(path, "w", encoding="utf-8", newline="\n").write(json.dumps(doc2) + "\n")
        c("a file whose closed round was edited is refused", any("overhead" in x
                                                                 for x in check(repo, path)))
        os.remove(path)
        c("a missing file is refused, not measured", any("missing" in x for x in check(repo, path)))
    finally:
        shutil.rmtree(d, ignore_errors=True)

    for name, ok in checks:
        print("  %s %s" % ("ok  " if ok else "FAIL", name))
    print("release-loop self-test %d/%d" % (sum(1 for _n, ok in checks if ok), len(checks)))
    return 0 if all(ok for _n, ok in checks) else 1


def main(argv):
    if "--selftest" in argv:
        return selftest()
    if "--measure" in argv or "--emit" in argv:
        doc = write()
        last = doc["open_round"]
        print("open round %d: %d commits so far, %d of them the loop, %d seconds; %d closed rounds: "
              "%d commits, %d the loop, %.1f%% overhead"
              % (last["round"], last["commits"], last["overhead"], last["seconds"],
                 doc["closed_rounds"], doc["commits"], doc["overhead_commits"], doc["overhead_share"]))
        return 0
    bad = check()
    for b in bad:
        print("  BROKEN " + b)
    print("%d problem(s)" % len(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))