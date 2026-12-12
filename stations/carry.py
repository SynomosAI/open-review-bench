"""Carry the report a workflow run printed into the tree, and refuse one that is not this tree's.

Round 21 found the shape: the bench grew from 69 stations to 70 while the report kept in the tree still
said 69, and every auditor that read that report agreed with it. `preflight.py` refuses that, but its
refusal had two exits -- carry the run's report into the tree, or write the station down as waiting. The
second exit is honest and it is also the one everybody takes, because carrying means retyping a file
nobody can check. Round 99 took it twice in one round.

The workflow prints the report's bytes and their digest for exactly this reason ("a transcription that
can be checked against the digest it printed is not a transcription"), but nothing read them back: there
was no command that took a run and produced the two files, so the digest was printed for a human who
never came. This file is that command.

What it refuses, and why each refusal exists:

  * a log with no report line -- nothing to carry is not a quiet success;
  * bytes that do not hash to the digest printed beside them -- the line is a claim about the bytes on
    the same line, and this is the one check that makes the transport trustworthy;
  * a report whose `binding.run_id` is not the run that was asked for -- a report from another run is a
    report about another tree;
  * a report written over a dirty tree, or on a branch other than main -- neither describes what is
    published;
  * a commit this repository does not have, or one that is not an ancestor of HEAD -- the report speaks
    about a tree that is not here, or one that has not happened yet;
  * a report that answers fewer stations than `acceptance.py` asks of a CI run -- carrying must never be
    cheaper than answering, or "carry the report" becomes the way a new station stops being asked;
  * a report in which any station carries no PASS -- round 100 could carry a red report, because every
    check it made was about identity (these bytes, this run, this commit) and none about the verdict;
    a red run answers no station, and carrying it would turn a failure into a record;
  * a report whose own counts disagree with its rows, or that counts none -- the count is the part a
    reader quotes (`73 of 73`), so a report that miscounts itself has a verdict nobody can copy;
  * a report that does not say which rules it applied, or that says a version the commit it names does
    not hash to, or that was written under rules this tree has since moved away from -- round 102: a
    green report is green under *some* rules, and `73 of 73` only means this tree's 73. The version is
    already carried in `binding.rule_version`, hashed from three files, so it is checkable twice and
    both faults are refused by name: "wrong" (the commit does not contain those rules) and "stale"
    (this tree asks something else);
  * an md that does not name the same run as the json -- two files, one report.

Reading the station list is done here with `ast` rather than by importing `preflight.py`, so this tool
can be run from a checkout that has no importable root; the duplication is six lines and the alternative
is a tool that cannot refuse the case it exists for.
"""
import argparse
import ast
import base64
import binascii
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
JSON_NAME = "acceptance_report.json"
MD_NAME = "acceptance_report.md"
SHA_LINE = re.compile(r"^ORB-REPORT(-MD)? sha256=([0-9a-f]{64})$")
B64_LINE = re.compile(r"^ORB-REPORT(-MD)? base64=([A-Za-z0-9+/=]+)$")
# The three files `acceptance.py` hashes to name the rules a run applied, in the order it hashes them.
RULE_FILES = ("acceptance.py", "requirements/requirements.json", "governance/rule_changes.json")
RULE_VERSION = re.compile(r"^rules-[0-9a-f]{8}$")


def rules_at(commit=None, root=ROOT):
    """The rule version of a commit, recomputed from the same three files `acceptance.py` hashes.

    `commit=None` means the tree on disk. A file git cannot read is hashed as the string "None",
    which is exactly what `acceptance.py` does when the file is missing, so a tree that lost one of
    the three cannot hash to a version it used to have.
    """
    h = hashlib.sha256()
    for p in RULE_FILES:
        if commit:
            r = subprocess.run(["git", "show", "%s:%s" % (commit, p)], cwd=str(root),
                               capture_output=True)
            sha = hashlib.sha256(r.stdout).hexdigest() if r.returncode == 0 else "None"
        else:
            try:
                with open(Path(root) / p, "rb") as f:
                    sha = hashlib.sha256(f.read()).hexdigest()
            except OSError:
                sha = "None"
        h.update(("%s:%s\n" % (p, sha)).encode("utf-8"))
    return "rules-" + h.hexdigest()[:8]


def _clean(line):
    """Strip the timestamp and grouping noise a GitHub log puts in front of every line."""
    line = line.rstrip("\r\n")
    if line[:1].isdigit() and "Z " in line[:32]:
        line = line.split("Z ", 1)[1]
    return line.strip()


def printed(text):
    """(kind, sha256, bytes) for every report the log prints, in order; kind is 'json' or 'md'."""
    shas, b64s, out = {}, {}, []
    order = []
    for raw in text.splitlines():
        line = _clean(raw)
        m = SHA_LINE.match(line)
        if m:
            kind = "md" if m.group(1) else "json"
            shas.setdefault(kind, []).append(m.group(2))
            if kind not in order:
                order.append(kind)
            continue
        m = B64_LINE.match(line)
        if m:
            kind = "md" if m.group(1) else "json"
            b64s.setdefault(kind, []).append(m.group(2))
            if kind not in order:
                order.append(kind)
    for kind in order:
        digests = shas.get(kind) or []
        blobs = b64s.get(kind) or []
        if not digests or not blobs:
            out.append((kind, digests[-1] if digests else "", None, len(digests), len(blobs)))
            continue
        try:
            body = base64.b64decode(blobs[-1], validate=True)
        except (binascii.Error, ValueError):
            body = None
        out.append((kind, digests[-1], body, len(digests), len(blobs)))
    return out


def asked_of_ci(source=ROOT / "acceptance.py"):
    """The station names a CI run is asked to answer, read out of the source, not out of a report."""
    tree = ast.parse(Path(source).read_text(encoding="utf-8"), filename=str(source))
    parent = {}
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            parent[child] = node
    names = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        fn = node.func
        if not (isinstance(fn, ast.Name) and fn.id == "station"):
            continue
        first = node.args[0] if node.args else None
        if not (isinstance(first, ast.Constant) and isinstance(first.value, str)):
            continue
        cur, guarded = node, False
        while cur in parent:
            up = parent[cur]
            if isinstance(up, ast.If):
                for sub in ast.walk(up.test):
                    if isinstance(sub, ast.Attribute) and sub.attr == "ci":
                        guarded = True
                    if isinstance(sub, ast.Name) and sub.id == "ci":
                        guarded = True
            cur = up
        if not guarded:
            names.append(first.value)
    return names


def judge(text, run, head, have_commit, is_ancestor, ask, want_md=True, rules_of=rules_at):
    """(refusals, carried) -- carried is {'json': bytes, 'md': bytes or None} when nothing is refused."""
    out, carried = [], {}
    found = printed(text)
    by_kind = {kind: (sha, body, ns, nb) for kind, sha, body, ns, nb in found}

    js = by_kind.get("json")
    if js is None:
        return (["this log carries no report line: nothing printed ORB-REPORT sha256= / base64=, so there "
                 "is nothing to carry and no digest to check"], {})
    sha, body, n_sha, n_b64 = js
    if body is None:
        return (["the report line prints %d digest(s) and %d base64 line(s) and the last base64 does not "
                 "decode: the bytes are not intact as printed" % (n_sha, n_b64)], {})
    got = hashlib.sha256(body).hexdigest()
    if got != sha:
        out.append("the bytes do not hash to the digest printed beside them: the line says %s, the bytes "
                   "hash to %s" % (sha, got))
        return (out, {})
    carried["json"] = body

    md = by_kind.get("md")
    if md is None:
        if want_md:
            out.append("this log prints no markdown report: without ORB-REPORT-MD sha256= / base64= the "
                       "two files cannot be carried together, and half a report is not the report")
    else:
        m_sha, m_body, m_ns, m_nb = md
        if m_body is None:
            out.append("the markdown line prints %d digest(s) and %d base64 line(s) and the last base64 "
                       "does not decode" % (m_ns, m_nb))
        elif hashlib.sha256(m_body).hexdigest() != m_sha:
            out.append("the markdown bytes do not hash to the digest printed beside them: the line says "
                       "%s, the bytes hash to %s" % (m_sha, hashlib.sha256(m_body).hexdigest()))
        else:
            carried["md"] = m_body

    try:
        report = json.loads(body.decode("utf-8"))
    except Exception as e:
        out.append("the bytes decode but are not JSON: %s" % e)
        return (out, {})

    binding = report.get("binding") or {}
    said = str(binding.get("run_id") or "").strip()
    if said != str(run):
        out.append("the report names run %r and this was the log of run %r: a report from another run is a "
                   "report about another tree" % (said or "nothing", run))
    commit = str(binding.get("tested_commit_sha") or "").strip()
    commit_ok = bool(re.match(r"^[0-9a-f]{40}$", commit))
    if not commit_ok:
        out.append("the report names no tested_commit_sha in 40 hex, so it is about no commit in particular")
    else:
        if not have_commit(commit):
            out.append("the report names commit %s and this repository does not have it: the tree it "
                       "describes is not here" % commit[:12])
        elif head and not is_ancestor(commit, head):
            out.append("the report names commit %s, which is not behind HEAD %s: a report about a tree "
                       "that has not happened here yet" % (commit[:12], head[:12]))
    if binding.get("tree_dirty") is not False:
        out.append("the report does not say tree_dirty: false, and a report written over a dirty tree "
                   "describes bytes that were never published")
    ref = str(binding.get("ref") or "")
    if ref and ref != "refs/heads/main":
        out.append("the report was written on %s, and only a run of main describes what is published" % ref)

    answered = {str(row.get("station") or "") for row in (report.get("stations") or [])}
    missing = [name for name in ask if name not in answered]
    if missing:
        out.append("the report answers %d of the %d station(s) this tree asks a CI run for; missing: %s. "
                   "Carrying must not be cheaper than answering, or it becomes the way a new station "
                   "stops being asked"
                   % (len(ask) - len(missing), len(ask), "; ".join(missing[:3])
                      + (" (+%d more)" % (len(missing) - 3) if len(missing) > 3 else "")))

    rows = report.get("stations") or []
    red = [(str(r.get("station") or "a station with no name"),
            str(r.get("status") or ("ok is %r" % (r.get("ok"),))))
           for r in rows if r.get("ok") is not True]
    if red:
        out.append("the report is a run that did not pass: %d of %d station(s) carry no PASS (%s). A "
                   "carried report says this tree's stations were answered; a red run answers none of "
                   "them, and carrying it would turn a failure into a record"
                   % (len(red), len(rows), "; ".join("%s [%s]" % (n, s) for n, s in red[:3])
                      + (" (+%d more)" % (len(red) - 3) if len(red) > 3 else "")))

    try:
        nb = report.get("answered_not_a_boolean")
        # the report keeps this one as a list of the rows, and every older copy kept it as a count
        said_nb = len(nb) if isinstance(nb, list) else int(nb)
        counts = {k: int(report.get(k)) for k in ("passed", "failed", "total")}
    except (TypeError, ValueError):
        out.append("the report does not count its own rows: passed / failed / total / "
                   "answered_not_a_boolean are missing or are not numbers, so the sentence a reader "
                   "would quote has never been computed")
    else:
        counts["answered_not_a_boolean"] = said_nb
        real, said_total = sum(1 for r in rows if r.get("ok") is True), len(rows)
        if (counts["passed"], counts["total"]) != (real, said_total) or counts["answered_not_a_boolean"]:
            out.append("the report counts %d of %d passed with %d answer(s) that are not a boolean, and "
                       "its rows say %d of %d: the count is the part a reader quotes, so a report that "
                       "miscounts its own rows cannot be carried"
                       % (counts["passed"], counts["total"], counts["answered_not_a_boolean"],
                          real, said_total))

    # Round 102: a green report is green under *some* rules, and the sentence a reader quotes ("73 of
    # 73") only means this tree's 73. `acceptance.py` already names the rules by hashing the three
    # files that hold them, so the name is checkable twice: against the commit the run tested, and
    # against the tree that would receive it. Both are refused by name, because "stale" and "wrong"
    # are different faults and a reader who is told only "not this tree's" cannot tell which.
    said_rules = str(binding.get("rule_version") or "").strip()
    if not RULE_VERSION.match(said_rules):
        out.append("the report does not say which rules it applied: binding.rule_version is %r, and a "
                   "verdict without the rules it was reached under is a number with no subject"
                   % (said_rules or "missing",))
    elif not commit_ok:
        pass  # the commit is already refused above; a second sentence about it would be noise
    else:
        at_commit = rules_of(commit)
        here = rules_of(None)
        if said_rules != at_commit:
            out.append("the report says it ran %s and the commit it names (%s) hashes to %s: the run "
                       "applied rules that commit does not contain, so the claim is not about those "
                       "bytes" % (said_rules, commit[:12], at_commit))
        elif here != said_rules:
            out.append("this tree's rules have moved since that run: the report is green under %s, and "
                       "this tree asks under %s. A green report under older rules answers questions "
                       "nobody is asking now, so it is not carried -- re-run and carry that"
                       % (said_rules, here))

    if carried.get("md") is not None and said:
        if said not in carried["md"].decode("utf-8", "replace"):
            out.append("the markdown does not name run %s, though the json does: two files, one report" % said)
    return (out, carried if not out else {})


def git(*args, cwd=ROOT):
    return subprocess.run(["git"] + list(args), cwd=str(cwd), capture_output=True, text=True)


def have_commit(sha):
    return git("cat-file", "-e", sha + "^{commit}").returncode == 0


def is_ancestor(sha, head):
    return git("merge-base", "--is-ancestor", sha, head).returncode == 0


def read_log(run, job=None, env_pat=None):
    """The log of a run, from GitHub, with the Authorization header dropped when GitHub redirects."""
    import os
    import urllib.request

    pat = (env_pat or os.environ.get("ORB_PAT") or os.environ.get("GITHUB_TOKEN") or "").strip()
    if not pat:
        raise SystemExit("no token: set ORB_PAT or GITHUB_TOKEN to read a run's log")

    class NoAuthOnRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            r = urllib.request.HTTPRedirectHandler.redirect_request(self, req, fp, code, msg, headers, newurl)
            if r is not None:
                for k in list(r.headers):
                    if k.lower() == "authorization":
                        del r.headers[k]
            return r

    api = "https://api.github.com/repos/SynomosAI/open-review-bench"
    op = urllib.request.build_opener(NoAuthOnRedirect)

    def get(url):
        req = urllib.request.Request(url, headers={"Authorization": "Bearer %s" % pat,
                                                   "Accept": "application/vnd.github+json",
                                                   "User-Agent": "orb-carry"})
        return op.open(req, timeout=120).read()

    if not job:
        jobs = json.loads(get("%s/actions/runs/%s/jobs" % (api, run)).decode("utf-8"))["jobs"]
        if not jobs:
            raise SystemExit("run %s lists no jobs, so it has no log to read" % run)
        job = jobs[0]["id"]
    return get("%s/actions/jobs/%s/logs" % (api, job)).decode("utf-8", "replace")


def receipt(run, report, carried, verdict, refused):
    binding = (report or {}).get("binding") or {}
    return ("orb-report-carry v1 run=%s commit=%s stations=%s json=%s md=%s refused=%d verdict=%s"
            % (run,
               str(binding.get("tested_commit_sha") or "")[:12] or "none",
               len((report or {}).get("stations") or []),
               hashlib.sha256(carried["json"]).hexdigest()[:12] if carried.get("json") else "none",
               hashlib.sha256(carried["md"]).hexdigest()[:12] if carried.get("md") else "none",
               refused, verdict))


def selftest():
    checks = []

    def check(label, cond):
        checks.append((label, bool(cond)))

    def log_for(payload, md=b"# report\n\nwritten by run 4242\n", run=4242, digest=None, md_digest=None):
        body = json.dumps(payload, indent=1).encode("utf-8") if isinstance(payload, dict) else payload
        lines = ["2026-12-13T00:00:00.0000000Z ORB-REPORT sha256=%s"
                 % (digest or hashlib.sha256(body).hexdigest()),
                 "2026-12-13T00:00:00.0000000Z ORB-REPORT base64=" + base64.b64encode(body).decode()]
        if md is not None:
            lines += ["2026-12-13T00:00:00.0000000Z ORB-REPORT-MD sha256=%s"
                      % (md_digest or hashlib.sha256(md).hexdigest()),
                      "2026-12-13T00:00:00.0000000Z ORB-REPORT-MD base64=" + base64.b64encode(md).decode()]
        return "\n".join(lines) + "\n"

    ask = ["a question", "another question"]
    good_sha = "a" * 40
    head = "b" * 40
    RULES = "rules-1a2b3c4d"
    report = {"schema": "orb.acceptance/2",
              "total": 2, "passed": 2, "failed": 0, "answered_not_a_boolean": 0,
              "binding": {"run_id": "4242", "tested_commit_sha": good_sha, "tree_dirty": False,
                          "ref": "refs/heads/main", "rule_version": RULES},
              "stations": [{"station": n, "status": "PASS", "ok": True} for n in ask]}

    def judge_text(text, run="4242", rules_of=None):
        return judge(text, run, head, lambda s: s == good_sha, lambda s, h: True, ask,
                     rules_of=rules_of or (lambda c=None: RULES))

    bad, carried = judge_text(log_for(report))
    check("a log that prints its bytes and their digest is carried, both files", bad == [] and set(carried) == {"json", "md"})

    bad, _ = judge_text(log_for(report, digest="0" * 64))
    check("bytes that do not hash to the digest beside them are refused, and both digests are named",
          any("hash to the digest printed beside them" in x for x in bad))

    bad, _ = judge_text("nothing here\n")
    check("a log with no report line is refused rather than carried as nothing",
          any("carries no report line" in x for x in bad))

    bad, _ = judge_text(log_for(report), run="9999")
    check("a report naming another run is refused",
          any("this was the log of run '9999'" in x for x in bad))

    dirty = dict(report, binding=dict(report["binding"], tree_dirty=True))
    bad, _ = judge_text(log_for(dirty))
    check("a report written over a dirty tree is refused",
          any("tree_dirty: false" in x for x in bad))

    other = dict(report, binding=dict(report["binding"], ref="refs/heads/side"))
    bad, _ = judge_text(log_for(other))
    check("a report from a branch that is not main is refused",
          any("only a run of main" in x for x in bad))

    unknown = dict(report, binding=dict(report["binding"], tested_commit_sha="c" * 40))
    bad, _ = judge_text(log_for(unknown))
    check("a report naming a commit this repository does not have is refused",
          any("does not have it" in x for x in bad))

    ahead = dict(report, binding=dict(report["binding"], tested_commit_sha="d" * 40))
    bad, _ = judge(log_for(ahead), "4242", head, lambda s: True, lambda s, h: False, ask)
    check("a report naming a commit that is not behind HEAD is refused",
          any("not behind HEAD" in x for x in bad))

    short = dict(report, stations=[{"station": ask[0], "status": "PASS", "ok": True}], total=1, passed=1)
    bad, _ = judge_text(log_for(short))
    check("a report answering fewer stations than this tree asks is refused, and the missing one is named",
          any("must not be cheaper than answering" in x and ask[1] in x for x in bad))

    red_report = dict(report, passed=1, failed=1,
                      stations=[{"station": ask[0], "status": "PASS", "ok": True},
                                {"station": ask[1], "status": "FAIL", "ok": False}])
    bad, carried_red = judge_text(log_for(red_report))
    check("a red report is refused, and the station that did not pass is named",
          any("did not pass" in x and ask[1] in x for x in bad) and carried_red == {})

    shrugged = dict(report, answered_not_a_boolean=1,
                    stations=[{"station": ask[0], "status": "PASS", "ok": True},
                              {"station": ask[1], "status": "SKIP", "ok": None}])
    bad, _ = judge_text(log_for(shrugged))
    check("a station that is neither pass nor fail is refused, because a shrug is not an answer",
          any("carry no PASS" in x for x in bad))

    miscount = dict(report, passed=1)
    bad, _ = judge_text(log_for(miscount))
    check("a report that miscounts its own rows is refused, because its verdict is that count",
          any("miscounts its own rows" in x for x in bad))

    uncounted = {k: v for k, v in report.items()
                 if k not in ("passed", "failed", "total", "answered_not_a_boolean")}
    bad, _ = judge_text(log_for(uncounted))
    check("a report that counts nothing is refused, because the number a reader quotes is missing",
          any("does not count its own rows" in x for x in bad))

    bad, _ = judge_text(log_for(report, md=None))
    check("a log without the markdown half is refused, because half a report is not the report",
          any("no markdown report" in x for x in bad))

    bad, _ = judge_text(log_for(report, md_digest="0" * 64))
    check("markdown bytes that do not match their digest are refused",
          any("markdown bytes do not hash" in x for x in bad))

    bad, _ = judge_text(log_for(report, md=b"# report\n\nwritten by run 1\n"))
    check("markdown that does not name the run the json names is refused",
          any("two files, one report" in x for x in bad))

    norules = dict(report, binding={k: v for k, v in report["binding"].items() if k != "rule_version"})
    bad, _ = judge_text(log_for(norules))
    check("a report that does not say which rules it ran under is refused, because a verdict without "
          "its rules is a number with no subject",
          any("does not say which rules" in x for x in bad))

    wrongrules = dict(report, binding=dict(report["binding"], rule_version="rules-0000ffff"))
    bad, _ = judge_text(log_for(wrongrules))
    check("a rule version the named commit does not hash to is refused, and both versions are printed",
          any("does not contain" in x and "rules-0000ffff" in x and RULES in x for x in bad))

    bad, _ = judge_text(log_for(report), rules_of=lambda c=None: RULES if c else "rules-9f9f9f9f")
    check("a report green under rules this tree has since moved away from is refused as stale, and the "
          "refusal says which rules this tree asks under",
          any("rules have moved" in x and "rules-9f9f9f9f" in x for x in bad))

    bad, _ = judge_text(log_for(dict(report, binding=dict(report["binding"],
                                                          tested_commit_sha="not-a-sha"))))
    check("a report whose commit is not a sha is not also scolded about its rules, because one fault "
          "named twice reads as two",
          any("about no commit in particular" in x for x in bad)
          and not any(("moved" in x or "contain" in x or "does not say which" in x) for x in bad))

    bad, _ = judge_text(log_for(b"not json at all"))
    check("bytes that decode but are not JSON are refused",
          any("not JSON" in x for x in bad))

    line = receipt("4242", report, carried, "CARRIED", 0)
    check("the receipt names the run, the commit, how many stations and both digests",
          line.startswith("orb-report-carry v1 run=4242 commit=" + good_sha[:12])
          and "stations=2" in line and "verdict=CARRIED" in line and "refused=0" in line)

    check("the station list is read from the source, and the CI-only guard is honoured",
          "a question only the local machine can answer" not in asked_of_ci())

    passed = sum(1 for _l, c in checks if c)
    for label, cond in checks:
        print(("  ok   " if cond else "  FAIL ") + label)
    print("\ncarry self-test %d/%d" % (passed, len(checks)))
    return 0 if passed == len(checks) else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="carry a workflow run's printed report into the tree")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--run", default=None, help="the run whose log holds the report")
    ap.add_argument("--job", default=None, help="the job id, when the run has several")
    ap.add_argument("--from-log", default=None, help="read a saved log instead of the API")
    ap.add_argument("--write", action="store_true", help="write the two files into the tree")
    ap.add_argument("--out", default=None, help="write into this directory instead of the repository root")
    ap.add_argument("--receipt", action="store_true", help="print one line a stranger can check")
    a = ap.parse_args(argv)

    if a.selftest:
        return selftest()
    if not a.run:
        print("REFUSED: --run is required: a report is carried from a run, not from a file somebody has")
        return 3
    if a.from_log:
        text = Path(a.from_log).read_text(encoding="utf-8", errors="replace")
    else:
        text = read_log(a.run, a.job)

    head = git("rev-parse", "HEAD").stdout.strip()
    bad, carried = judge(text, a.run, head, have_commit, is_ancestor, asked_of_ci())
    if bad:
        print("REFUSED (%d):" % len(bad))
        for x in bad:
            print(" - " + x)
        if a.receipt:
            print(receipt(a.run, None, {}, "REFUSED", len(bad)))
        return 1

    report = json.loads(carried["json"].decode("utf-8"))
    out = Path(a.out) if a.out else ROOT
    if a.write:
        (out / JSON_NAME).write_bytes(carried["json"])
        (out / MD_NAME).write_bytes(carried["md"])
        print("carried %s and %s from run %s" % (JSON_NAME, MD_NAME, a.run))
    else:
        print("would carry run %s: %d stations, commit %s (nothing written without --write)"
              % (a.run, len(report.get("stations") or []),
                 str((report.get("binding") or {}).get("tested_commit_sha"))[:12]))
    if a.receipt:
        print(receipt(a.run, report, carried, "CARRIED", 0))
    return 0


if __name__ == "__main__":
    sys.exit(main())