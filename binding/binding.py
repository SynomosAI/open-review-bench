"""Whether an acceptance report can be quoted, and whether it names the commit it ran on.

The strategy's first fix is not a feature. It is that the CI status, the public report and the
commit under test be provably the same thing -- because a green run and a published report that
disagree are worse than no report, and a reader cannot tell which one is lying.

So every run writes a binding block: the commit, whether the tree was dirty, the run it belonged
to, the interpreter, the platform and the two ends of the clock. This file reads a report and
refuses it when the block is missing, when the commit is not the checkout it is being read in, when
the report says the tree was clean and the tree says otherwise, or when a station reports a status
that is not one of the five words.

    python binding/binding.py --check                        read acceptance_report.json
    python binding/binding.py --check --report <path>        read another copy
    python binding/binding.py --check --against <path>       judge the copy against another report
                                                             when there is no checkout to compare with
    python binding/binding.py --check --require-clean        also refuse a dirty tree and a run
                                                             that did not come from CI
    python binding/binding.py --selftest                     five broken reports, all refused

--against exists because a released archive has no .git. A reader who unpacks the zip cannot ask
which commit holds the tree, so the cheap lies about the commit and about dirtiness would go
unrefused and the station that sends doctored copies back would fail for the wrong reason. Judging
a copy against the report beside it keeps those two refusals working without a checkout. It is
weaker than a checkout and says so: two files that agree can both be wrong together.

What this does not do: it does not prove the report is the one CI produced. Anyone can edit a
report and its binding block together. What makes that hard is the signature in reports/ and the
publish parity check, not this file; this file only refuses the cheap lies.
"""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORT = os.path.join(ROOT, "acceptance_report.json")
SCHEMA = "orb.acceptance/2"
STATUSES = ("PASS", "FAIL", "NOT_APPLICABLE", "UNKNOWN", "BLOCKED")
FIELDS = ("tested_commit_sha", "tree_dirty", "run_id", "python", "platform",
          "started_at", "finished_at", "plan_hash", "rule_version", "environment_fingerprint")
ENV_KEYS = ("implementation", "version", "platform", "machine", "encoding")


def git(*args):
    try:
        p = subprocess.run(["git", "-C", ROOT] + list(args), capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=30)
        return p.stdout.strip() if p.returncode == 0 else None
    except Exception:
        return None


def truth():
    """The commit and the dirtiness of the tree this report is being read in."""
    sha = git("rev-parse", "HEAD")
    porcelain = git("status", "--porcelain")
    return sha, (None if porcelain is None else bool(porcelain))


def station_id(name):
    """The handle a station keeps when the file around it is rewritten.

    Six hex from the station's own title. The same arithmetic lives in acceptance.py; this copy
    exists so that a reader holding only a report can re-derive every id without trusting the
    writer.
    """
    return "st-" + hashlib.sha1((name or "").encode("utf-8")).hexdigest()[:6]


def plan_hash(stations):
    """Recomputed from the report alone: which stations ran, in which order.

    The writer's arithmetic, repeated so that a reader does not have to trust the number. A
    report whose plan hash does not match its own station list ran a different plan from the one
    it is showing, and the total would not have caught it.
    """
    payload = "".join("%s\t%s\n" % (s.get("id"), s.get("station")) for s in stations)
    return "sha256:" + hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def env_fingerprint(env):
    payload = ";".join("%s=%s" % (k, env.get(k)) for k in ENV_KEYS)
    return "env-" + hashlib.sha256(payload.encode("utf-8")).hexdigest()[:8]


def rule_version(rows):
    payload = "".join("%s:%s\n" % (r.get("path"), r.get("sha256")) for r in rows)
    return "rules-" + hashlib.sha256(payload.encode("utf-8")).hexdigest()[:8]


def problems(doc, actual_sha=None, actual_dirty=None, require_clean=False):
    out = []
    if doc.get("schema") != SCHEMA:
        out.append("the report says schema %r and this checker reads %r, so the fields below may "
                   "mean something else" % (doc.get("schema"), SCHEMA))
    b = doc.get("binding")
    if not isinstance(b, dict):
        return out + ["the report carries no binding block, so nothing ties it to a commit, a run "
                      "or a machine"]
    for f in FIELDS:
        if b.get(f) in (None, ""):
            out.append("the binding block has no %s" % f)
    sha = b.get("tested_commit_sha")
    if sha is not None and not re.fullmatch(r"[0-9a-f]{40}", str(sha)):
        out.append("tested_commit_sha is %r, which is not a commit id" % sha)
    if not isinstance(b.get("tree_dirty"), bool) and b.get("tree_dirty") is not None:
        out.append("tree_dirty is %r, which is neither true nor false" % b.get("tree_dirty"))
    try:
        if b.get("finished_at") and b.get("started_at") and b["finished_at"] < b["started_at"]:
            out.append("the run finished before it started")
    except TypeError:
        out.append("the binding times are not comparable, so the report has no duration")

    stations = doc.get("stations") or []
    if not stations:
        out.append("the report has no stations")

    # The commit names the tree; these three name what happened inside it. Each is recomputed from
    # the report rather than trusted, because a report that shows one plan, one set of rules and one
    # machine while having run another is the same failure as a report from another commit.
    ph = b.get("plan_hash")
    if ph != plan_hash(stations):
        out.append("plan_hash is %r and the stations in this report hash to %r, so the report "
                   "shows a plan it did not run" % (ph, plan_hash(stations)))

    env = b.get("environment")
    if not isinstance(env, dict):
        out.append("the binding block carries no environment block, so the machine is a string "
                   "no one can recompute")
    else:
        missing = [k for k in ENV_KEYS if env.get(k) in (None, "")]
        if missing:
            out.append("the environment block has no %s" % ", ".join(missing))
        elif b.get("environment_fingerprint") != env_fingerprint(env):
            out.append("environment_fingerprint is %r and the environment it carries hashes to "
                       "%r, so the fingerprint belongs to a machine the block does not describe"
                       % (b.get("environment_fingerprint"), env_fingerprint(env)))

    rows = b.get("rules")
    if not isinstance(rows, list) or not rows:
        out.append("the binding block names no rule files, so the rules that judged the run are "
                   "unknown")
    else:
        if b.get("rule_version") != rule_version(rows):
            out.append("rule_version is %r and the rule digests it carries hash to %r"
                       % (b.get("rule_version"), rule_version(rows)))
        for r in rows:
            p = (r or {}).get("path") or ""
            if not p or os.path.isabs(p) or ".." in p.replace("\\", "/").split("/"):
                out.append("a rule file is named %r, which is not a path inside the repository" % p)
                continue
            full = os.path.join(ROOT, p)
            if actual_sha and os.path.exists(full):
                with open(full, "rb") as f:
                    here = hashlib.sha256(f.read()).hexdigest()
                if here != r.get("sha256"):
                    out.append("the rules changed since this report ran: %s is %s here and %s in "
                               "the report, so the report was judged by other rules than the ones "
                               "this checkout holds" % (p, here[:12], (r.get("sha256") or "")[:12]))
    seen = {w: 0 for w in STATUSES}
    ids = {}
    for s in stations:
        name = s.get("station") or ""
        want = station_id(name)
        if s.get("id") != want:
            out.append("station %r carries id %r and its title hashes to %r"
                       % (name[:60], s.get("id"), want))
        if want in ids:
            out.append("two stations share the id %r (%r and %r)"
                       % (want, ids[want][:40], name[:40]))
        ids[want] = name
    for s in stations:
        st = s.get("status")
        if st not in STATUSES:
            out.append("station %r reports status %r, which is not one of %s"
                       % (s.get("station"), st, ", ".join(STATUSES)))
            continue
        seen[st] += 1
        ok = s.get("ok")
        expected = "PASS" if ok is True else ("FAIL" if ok is False else ("NOT_APPLICABLE" if ok is None else "?"))
        if st != expected:
            out.append("station %r says %s and its ok field says %r"
                       % (s.get("station"), st, ok))
    counts = doc.get("status_counts") or {}
    for w in STATUSES:
        if counts.get(w, 0) != seen[w]:
            out.append("status_counts says %d %s and the stations say %d"
                       % (counts.get(w, 0), w, seen[w]))
    if doc.get("passed") != seen["PASS"]:
        out.append("passed is %r and %d stations are PASS" % (doc.get("passed"), seen["PASS"]))
    if doc.get("failed") != seen["FAIL"]:
        out.append("failed is %r and %d stations are FAIL" % (doc.get("failed"), seen["FAIL"]))
    if doc.get("total") != len(stations):
        out.append("total is %r and there are %d stations" % (doc.get("total"), len(stations)))

    if actual_sha:
        if sha != actual_sha:
            out.append("the report ran on %s and this checkout is %s, so it is stale or belongs to "
                       "another tree" % ((sha or "nothing")[:12], actual_sha[:12]))
        if actual_dirty is not None and b.get("tree_dirty") is not None and b["tree_dirty"] != actual_dirty:
            out.append("the report says the tree was %s and it is %s"
                       % ("dirty" if b["tree_dirty"] else "clean",
                          "dirty" if actual_dirty else "clean"))
    else:
        out.append("there is no checkout here, so the commit cannot be confirmed; the report says "
                   "%s" % (sha or "nothing"))

    if require_clean:
        if actual_dirty:
            out.append("this tree is dirty: a report written here is evidence of a run, not of a "
                       "commit")
        if not b.get("workflow"):
            out.append("the report did not come from a workflow run, and --require-clean asks for "
                       "one")
    return out


def archived_problems(doc):
    """A report kept in the tree is evidence of a run, or it is a souvenir.

    `--check` asks whether a report describes *this* checkout, which is the right question for a
    fresh run and the wrong one for a file that was written by a run of an earlier commit and
    committed after it. The question here is: could a stranger reproduce what this file claims?

    Three things have to hold. The tree has to have been clean when the run happened: a dirty run
    is a run of somebody's afternoon, not of a commit. The run has to have been a workflow run,
    because a report a laptop wrote can say it was clean while the laptop had three files open. And
    the commit it names has to be one this repository carries, as an ancestor of HEAD — otherwise
    the file names a tree nobody can fetch, which is how a report ends up citing a commit that
    exists only on the machine that wrote it. A shallow clone cannot answer the third question, and
    then the answer is "not answered here", said out loud, not a pass.
    """
    bad = []
    for p in problems(doc, None, None):
        if "no checkout here" not in p:
            bad.append(p)
    b = doc.get("binding") or {}
    if b.get("tree_dirty") is not False:
        bad.append("the report says the tree was %s, and a run of a dirty tree is not a run of a "
                   "commit" % ("dirty" if b.get("tree_dirty") else "not checked"))
    if not (b.get("workflow") or "").strip():
        bad.append("the report does not name the workflow run that wrote it, so the only word for "
                   "how clean that tree was is the report's own")
    sha = b.get("tested_commit_sha") or ""
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        bad.append("the report names %r as the commit, which is not a full sha" % sha)
    else:
        if git("cat-file", "-e", sha + "^{commit}") is None:
            bad.append("this checkout has no object %s, so whether it is an ancestor of HEAD is not "
                       "answered here (a shallow clone cannot ask); the file is accepted on the "
                       "other counts and this one is stated" % sha[:12])
        elif git("merge-base", "--is-ancestor", sha, "HEAD") is None:
            bad.append("the report names %s, which is not an ancestor of HEAD: it is about a tree "
                       "this repository no longer carries" % sha[:12])
    return bad


def selftest():
    good = {
        "schema": SCHEMA,
        "binding": {"tested_commit_sha": "a" * 40, "tree_dirty": False, "run_id": "1",
                    "workflow": "selftest", "ref": "refs/heads/main", "python": "3.13.0",
                    "platform": "linux", "started_at": "2026-12-07T10:00:00+0000",
                    "finished_at": "2026-12-07T10:05:00+0000"},
        "status_counts": {"PASS": 2, "FAIL": 0, "NOT_APPLICABLE": 1, "UNKNOWN": 0, "BLOCKED": 0},
        "stations": [
            {"id": station_id("a"), "station": "a", "status": "PASS", "ok": True},
            {"id": station_id("b"), "station": "b", "status": "PASS", "ok": True},
            {"id": station_id("c"), "station": "c", "status": "NOT_APPLICABLE", "ok": None},
        ],
        "passed": 2, "failed": 0, "not_applicable": 1, "skipped": 1, "total": 3,
    }
    # The three extra fields are derived, not typed, so that the good report is internally
    # consistent by construction and the mutations below break exactly one thing each.
    good["binding"]["plan_hash"] = plan_hash(good["stations"])
    good["binding"]["environment"] = {"implementation": "CPython", "version": "3.13.0",
                                      "platform": "linux", "machine": "x86_64",
                                      "encoding": "utf-8"}
    good["binding"]["environment_fingerprint"] = env_fingerprint(good["binding"]["environment"])
    with open(os.path.join(ROOT, "binding", "binding.py"), "rb") as f:
        real = hashlib.sha256(f.read()).hexdigest()
    good["binding"]["rules"] = [{"path": "binding/binding.py", "sha256": real}]
    good["binding"]["rule_version"] = rule_version(good["binding"]["rules"])
    checks = {}
    checks["a_clean_report_is_accepted"] = not problems(good, "a" * 40, False)

    def mutate(fn):
        d = json.loads(json.dumps(good))
        fn(d)
        return d

    stale = mutate(lambda d: d["binding"].update({"tested_commit_sha": "b" * 40}))
    checks["a_report_from_another_commit"] = any("stale or belongs to another tree" in p
                                                 for p in problems(stale, "a" * 40, False))

    lie = mutate(lambda d: d["binding"].update({"tree_dirty": False}))
    checks["a_report_that_calls_a_dirty_tree_clean"] = any("it is dirty" in p
                                                           for p in problems(lie, "a" * 40, True))

    sixth = mutate(lambda d: d["stations"].append({"station": "d", "status": "SKIPPED", "ok": None}))
    checks["a_sixth_status_word"] = any("not one of" in p for p in problems(sixth, "a" * 40, False))

    noblock = mutate(lambda d: d.pop("binding"))
    checks["a_report_with_no_binding_block"] = any("no binding block" in p
                                                   for p in problems(noblock, "a" * 40, False))

    same_id = mutate(lambda d: d["stations"].append(dict(d["stations"][0])))
    checks["two_stations_sharing_an_id"] = any("share the id" in p
                                               for p in problems(same_id, "a" * 40, False))

    renamed = mutate(lambda d: d["stations"][0].update({"id": "st-000000"}))
    checks["an_id_that_does_not_match_its_title"] = any("hashes to" in p
                                                        for p in problems(renamed, "a" * 40, False))

    # Same total, different plan: one station swapped for another. Counting stations would pass
    # this; the plan hash must not.
    swapped = mutate(lambda d: d["stations"][2].update({"station": "c2", "id": station_id("c2")}))
    checks["a_plan_hash_that_does_not_describe_the_stations"] = any(
        "shows a plan it did not run" in p for p in problems(swapped, "a" * 40, False))

    remachine = mutate(lambda d: d["binding"]["environment"].update({"machine": "arm64"}))
    checks["a_fingerprint_from_another_machine"] = any(
        "belongs to a machine the block does not describe" in p
        for p in problems(remachine, "a" * 40, False))

    reversioned = mutate(lambda d: d["binding"].update({"rule_version": "rules-00000000"}))
    checks["a_rule_version_that_does_not_describe_its_digests"] = any(
        "rule digests it carries hash to" in p for p in problems(reversioned, "a" * 40, False))

    rewritten = mutate(lambda d: d["binding"]["rules"][0].update({"sha256": "0" * 64}))
    checks["rules_that_changed_since_the_report_ran"] = any(
        "the rules changed since this report ran" in p for p in problems(rewritten, "a" * 40, False))

    skewed = mutate(lambda d: d["status_counts"].update({"PASS": 3}))
    checks["counts_that_disagree_with_the_list"] = any("status_counts says 3 PASS" in p
                                                       for p in problems(skewed, "a" * 40, False))

    # The same two refusals have to work where a reader has no checkout: judge the copy against the
    # report beside it. A release archive is exactly that reader, so this path is exercised by
    # writing the two files out and running the command the reader would run.
    import contextlib
    import io
    import tempfile

    d = tempfile.mkdtemp(prefix="orb-binding-")
    ref = os.path.join(d, "reference.json")
    # The reference is the same report on a tree that was dirty, which is the ordinary case: a
    # station's copies are written into _acc/ before anything is committed.
    dirty_ref = mutate(lambda x: x["binding"].update({"tree_dirty": True}))
    json.dump(dirty_ref, open(ref, "w", encoding="utf-8"), ensure_ascii=False)

    def against(doc, name):
        p = os.path.join(d, name + ".json")
        json.dump(doc, open(p, "w", encoding="utf-8"), ensure_ascii=False)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            r = main(["--check", "--report", p, "--against", ref])
        return r, buf.getvalue()

    r1, o1 = against(dirty_ref, "same")
    checks["a_copy_that_agrees_with_the_report_beside_it"] = r1 == 0
    r2, o2 = against(stale, "stale")
    checks["a_copy_that_disagrees_with_the_report_beside_it"] = (
        r2 != 0 and "stale or belongs to another tree" in o2)
    r3, o3 = against(lie, "lie")
    checks["a_copy_whose_dirtiness_disagrees_with_the_report_beside_it"] = (
        r3 != 0 and "it is dirty" in o3)

    # The archived question is a different question, so it gets its own fixtures: a report of a
    # clean workflow run on a commit this checkout carries is accepted; one that says the tree was
    # dirty, or does not name a workflow, is refused; and a commit this clone does not have is
    # stated rather than silently passed.
    head = git("rev-parse", "HEAD")
    def arch(**kw):
        d = json.loads(json.dumps(good))
        d["binding"].update(kw)
        return d
    checks["a_report_of_a_clean_workflow_run_is_accepted"] = (
        head is not None and archived_problems(arch(tested_commit_sha=head)) == [])
    checks["a_report_that_says_the_tree_was_dirty_is_refused"] = any(
        "dirty tree" in p for p in archived_problems(arch(tree_dirty=True)))
    checks["a_report_with_no_workflow_run_is_refused"] = any(
        "workflow run" in p for p in archived_problems(arch(workflow="")))
    checks["a_commit_this_clone_does_not_have_is_stated_not_passed"] = any(
        "shallow" in p for p in archived_problems(arch(tested_commit_sha="b" * 40)))

    ok = all(checks.values())
    ACCEPTED = ("a_clean_report_is_accepted", "a_copy_that_agrees_with_the_report_beside_it",
                "a_report_of_a_clean_workflow_run_is_accepted")
    for k, v in checks.items():
        if k in ACCEPTED:
            print("%-48s %s" % (k, "accepted" if v else "NOT ACCEPTED"))
        else:
            print("%-48s %s" % (k, "refused" if v else "NOT REFUSED"))
    agreed = sum(1 for k, v in checks.items() if k in ACCEPTED and v)
    refused = sum(1 for k, v in checks.items() if k not in ACCEPTED and v)
    print("%d of %d refusals, and %d of %d agreements accepted"
          % (refused, len(checks) - len(ACCEPTED), agreed, len(ACCEPTED)))
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--report", default=REPORT)
    ap.add_argument("--require-clean", action="store_true")
    ap.add_argument("--structure-only", action="store_true",
                    help="check the report's own fields and not the tree; a station uses this so "
                         "that a report written before a commit is not called stale by the very run "
                         "that wrote it")
    ap.add_argument("--against", default=None,
                    help="judge the commit and the dirtiness against another report rather than a "
                         "checkout; for a released archive, where there is no .git to ask")
    ap.add_argument("--archived", action="store_true",
                    help="judge a report kept in the tree: clean tree, a workflow run, and a commit "
                         "this repository carries; asks what a stranger could reproduce, not whether "
                         "the file matches this checkout")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    try:
        doc = json.load(open(a.report, encoding="utf-8"))
    except OSError:
        print("no report at %s" % a.report)
        return 2
    if a.structure_only:
        bad = problems(doc, None, None)
        bad = [p for p in bad if "no checkout here" not in p]
    elif a.archived:
        bad = archived_problems(doc)
    elif a.against:
        try:
            ref = json.load(open(a.against, encoding="utf-8")).get("binding") or {}
        except OSError:
            print("no reference report at %s" % a.against)
            return 2
        bad = problems(doc, ref.get("tested_commit_sha"), ref.get("tree_dirty"),
                       require_clean=a.require_clean)
    else:
        sha, dirty = truth()
        bad = problems(doc, sha, dirty, require_clean=a.require_clean)
    for b in bad:
        print("  " + b)
    b = doc.get("binding") or {}
    print("%d station(s) on %s, tree %s, run %s; %d problem(s)"
          % (doc.get("total", 0), (b.get("tested_commit_sha") or "no commit")[:12],
             "dirty" if b.get("tree_dirty") else ("clean" if b.get("tree_dirty") is False else "unknown"),
             b.get("run_id") or "no run id", len(bad)))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())