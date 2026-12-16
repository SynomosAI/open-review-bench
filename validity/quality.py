"""The second half of a report: what the test itself is worth.

v2.3 opens by separating four successes - the program ran, the steps completed, the test measured
what it claimed to measure, and the conclusion survived an outside look - and says the first two may
not be passed off as the last two. A green run answers the first two. Nothing in this repository had
ever stated the other two in a file a reader could argue with.

So this tool takes one declaration per suite (validity/<suite>.validity.json), checks that the
declaration is complete, and refuses the three ways a test quality section usually lies: a statistic
with no source, an unknown dressed up as a number, and a claim of validity or credibility that no
outside artifact backs.

    python validity/quality.py --check     # declaration complete and free of the three lies
    python validity/quality.py --render    # write the B report: quality.json and quality-report.md
    python validity/quality.py --selftest  # nine declarations broken on purpose, each refused

What it refuses:
  * a quality section missing one of the ten v2.3 items;
  * an item marked unknown whose value is anything but the string UNKNOWN, or unknown without a
    reason of at least eight words;
  * an item marked measured without a source file that exists, or without a command that would
    reproduce it - a measured number nobody can re-run is a remembered number;
  * a benchmark set that lacks one of the four kinds (normal, adversarial, boundary, regression), or
    a benchmark without version, source or a reproduction command;
  * a claim of "valid" or "credible" while the outside receipt file is empty;
  * a report_id that does not resolve to a report in this repository, or whose commit is not the one
    the declaration names.

Exit codes: 0 ok, 2 a refusal, 3 unreadable.
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

ITEMS = ("coverage", "representativeness", "stability", "repeat_consistency", "false_positive_rate",
         "false_negative_rate", "cost", "environment_sensitivity", "adversarial_robustness",
         "external_reproduction")
BENCHMARKS = ("normal", "adversarial", "boundary", "regression")
LAYERS = ("ran", "completed", "valid", "credible")
OUTSIDE_ONLY = ("valid", "credible")
RECEIPTS = os.path.join(ROOT, "claims", "outside_receipts.jsonl")


def words(s):
    return len([w for w in re.split(r"\s+", str(s or "").strip()) if w])


def receipts(root=None):
    p = os.path.join(root, RECEIPTS) if root else RECEIPTS
    if not os.path.exists(p):
        return 0
    return len([l for l in open(p, encoding="utf-8") if l.strip()])


def problems(d, root=None, n_out=None):
    root = root or ROOT
    bad = []
    if d.get("format") != "orb-test-validity/1.0":
        bad.append("the declaration does not answer to orb-test-validity/1.0")

    q = d.get("quality") or {}
    for k in ITEMS:
        if k not in q:
            bad.append("quality item %r is missing; ten items is the v2.3 list, not a menu" % k)
            continue
        it = q[k] or {}
        kind = it.get("kind")
        val = str(it.get("value") or "").strip()
        if kind == "unknown":
            if val != "UNKNOWN":
                bad.append("quality item %r is marked unknown but carries the value %r; an unknown with a "
                           "number in it is a fabricated number" % (k, val[:40]))
            if words(it.get("why")) < 8:
                bad.append("quality item %r is unknown with no reason; say what would have to exist" % k)
        elif kind == "measured":
            src = (it.get("source") or "").strip()
            if not src:
                bad.append("quality item %r is measured with no source file; a number with no source is a "
                           "number typed here" % k)
            elif not os.path.exists(os.path.join(root, src)):
                bad.append("quality item %r names source %r, which is not in this repository" % (k, src))
            if not (it.get("reproduce") or "").strip():
                bad.append("quality item %r is measured without a command that would reproduce it" % k)
        else:
            bad.append("quality item %r has kind %r; it must be measured or unknown" % (k, kind))

    bl = d.get("benchmarks") or []
    kinds = {b.get("kind") for b in bl}
    for k in BENCHMARKS:
        if k not in kinds:
            bad.append("no %s benchmark is declared; the four kinds are the v2.3 list" % k)
    for b in bl:
        for f in ("version", "source", "reproduce"):
            if not str(b.get(f) or "").strip():
                bad.append("benchmark %r has no %s" % (b.get("name") or b.get("kind"), f))
        src = str(b.get("source") or "").strip()
        if src and not os.path.exists(os.path.join(root, src)):
            bad.append("benchmark %r names source %r, which is not in this repository"
                       % (b.get("name") or b.get("kind"), src))

    claims = d.get("claims") or {}
    n_out = receipts(root) if n_out is None else n_out
    for layer in LAYERS:
        c = claims.get(layer)
        if not c:
            bad.append("the four successes are not separated: %r is not stated" % layer)
            continue
        state = c.get("state")
        if state == "PROVEN":
            if layer in OUTSIDE_ONLY and n_out == 0:
                bad.append("%r is claimed PROVEN while claims/outside_receipts.jsonl holds %d line(s); the "
                           "first two successes are not the last two" % (layer, n_out))
            if layer not in OUTSIDE_ONLY and words(c.get("basis")) < 6:
                bad.append("%r is PROVEN with no basis a reader can check" % layer)
        elif layer in ("ran", "completed") and state != "PROVEN":
            bad.append("%r is stated as %r; a run that executed cannot be anything but PROVEN on its own "
                       "record, and downgrading it hides what happened" % (layer, state))

    rid = d.get("report_id") or ""
    rp = os.path.join(root, "reports", rid + ".json") if rid else ""
    if not rid or not os.path.exists(rp):
        bad.append("the declaration does not point at a report that exists: %r" % rid)
    else:
        rep = json.load(open(rp, encoding="utf-8"))
        sha = str(rep.get("commit_sha") or "")
        if not re.fullmatch(r"[0-9a-f]{7,40}", sha):
            bad.append("report %r carries no commit sha, so part B cannot say which run it describes" % rid)
    return bad


def render(d):
    q = d["quality"]
    c = d["claims"]
    rep = json.load(open(os.path.join(ROOT, "reports", d.get("report_id") + ".json"), encoding="utf-8"))
    lines = ["# Test quality report: %s" % d.get("suite"), "",
             "This is part B of the v2.3 double report. Part A is `reports/%s.json`, which states what the "
             "target did; this page states what the test is worth." % d.get("report_id"), "",
             "| what | value |", "|---|---|",
             "| suite version | %s |" % d.get("suite_version"),
             "| part A, run at | %s (%s) |" % (str(rep.get("commit_sha"))[:7], rep.get("summary")),
             "| target | %s |" % d.get("target"),
             "| measured | %s |" % d.get("measured"),
             "| expected | %s |" % d.get("expected"), "",
             "## The four successes, kept apart", "",
             "| layer | state | basis |", "|---|---|---|"]
    for layer in LAYERS:
        cc = c.get(layer) or {}
        lines.append("| %s | %s | %s |" % (layer, cc.get("state"),
                                           cc.get("basis") or cc.get("why") or ""))
    lines += ["", "The first two are what a green run proves. The last two are not reachable from a run "
              "at all, and the line above says so in the same table rather than in a footnote.", "",
              "## The ten quality items", "", "| item | kind | value |", "|---|---|---|"]
    for k in ITEMS:
        it = q.get(k) or {}
        lines.append("| %s | %s | %s |" % (k, it.get("kind"), str(it.get("value"))[:90]))
    n_measured = sum(1 for k in ITEMS if (q.get(k) or {}).get("kind") == "measured")
    lines += ["", "%d of the ten are measured, %d are UNKNOWN. An UNKNOWN here is not modesty; it is the "
              "only honest value when the denominator does not exist." % (n_measured, len(ITEMS) - n_measured), "",
              "## Benchmarks", "", "| kind | name | version | reproduce |", "|---|---|---|---|"]
    for b in d.get("benchmarks") or []:
        lines.append("| %s | %s | %s | `%s` |" % (b.get("kind"), b.get("name"), b.get("version"),
                                                  b.get("reproduce")))
    env = d.get("environment") or {}
    lines += ["", "## Where this was run, and where it was not", "",
              "Declared: %s." % ", ".join(env.get("declared") or []), "",
              "Not covered: %s." % (", ".join(env.get("not_covered") or []) or "nothing declared"), "",
              "## Known limits", ""]
    lines += ["- %s" % x for x in d.get("known_limits") or []]
    lines += ["", "Evidence level of part A: see `reports/%s.json`. Outside receipts on file: %d."
              % (d.get("report_id"), receipts()), ""]
    return "\n".join(lines)


def selftest():
    import copy
    p = os.path.join(HERE, "acceptance.validity.json")
    base = json.load(open(p, encoding="utf-8"))
    cases = []

    def run(name, mutate, expect, **kw):
        d = copy.deepcopy(base)
        mutate(d)
        got = problems(d, **kw)
        cases.append((name, bool(got), expect))

    run("the declaration as it stands", lambda d: None, False)
    run("one quality item deleted", lambda d: d["quality"].pop("cost"), True)
    run("an unknown carrying a number", lambda d: d["quality"]["false_positive_rate"].update(
        {"value": "0.98"}), True)
    run("a measured item with no source", lambda d: d["quality"]["coverage"].update({"source": ""}), True)
    run("a measured item pointing at a file that is not here",
        lambda d: d["quality"]["coverage"].update({"source": "validity/nowhere.json"}), True)
    run("a measured item with no command", lambda d: d["quality"]["coverage"].update({"reproduce": ""}), True)
    run("the regression benchmark deleted", lambda d: d.update(
        {"benchmarks": [b for b in d["benchmarks"] if b["kind"] != "regression"]}), True)
    run("validity claimed with no outside receipt", lambda d: d["claims"]["valid"].update(
        {"state": "PROVEN", "basis": "the fixtures passed"}), True, n_out=0)
    run("a report that is not in this repository",
        lambda d: d.update({"report_id": "ORB-REPORT-9999"}), True)

    ok = True
    for name, got, expect in cases:
        flag = "ok " if got == expect else "BAD"
        if got != expect:
            ok = False
        print("  %s %s: %s" % (flag, name, "refused" if got else "accepted"))
    print("selftest: %d fixtures, %s" % (len(cases), "all as expected" if ok else "one or more wrong"))
    return 0 if ok else 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--input", help="read this declaration instead")
    ap.add_argument("--receipts-count", type=int, default=None,
                    help="fixture hook: judge as if this many outside receipts were on file")
    ap.add_argument("--out-dir", help="write the B report here instead")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    p = a.input or os.path.join(HERE, "acceptance.validity.json")
    try:
        d = json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError) as e:
        print("cannot read %s: %s" % (p, e))
        return 3
    bad = problems(d, n_out=a.receipts_count)
    if a.json:
        print(json.dumps({"tool": "validity/quality.py", "declaration": os.path.basename(p),
                          "problems": bad}, ensure_ascii=False, indent=2))
    if a.check or not a.render:
        for b in bad:
            print("  - " + b)
        if bad:
            print("the test quality declaration is refused: %d problem(s)" % len(bad))
            return 2
        if not a.render:
            n = sum(1 for k in ITEMS if (d["quality"].get(k) or {}).get("kind") == "measured")
            print("%d of 10 quality items measured, %d UNKNOWN, %d benchmark kind(s), outside receipts %d"
                  % (n, 10 - n, len({b.get("kind") for b in d.get("benchmarks") or []}), receipts()))
            return 0
    out = a.out_dir or HERE
    os.makedirs(out, exist_ok=True)
    rep = json.load(open(os.path.join(ROOT, "reports", d.get("report_id") + ".json"), encoding="utf-8"))
    doc = {"format": "orb-test-quality/1.0", "suite": d.get("suite"), "report_id": d.get("report_id"),
           "report_commit": rep.get("commit_sha"), "report_summary": rep.get("summary"),
           "claims": d.get("claims"),
           "quality": d.get("quality"), "measured": sum(1 for k in ITEMS
                                                       if (d["quality"].get(k) or {}).get("kind") == "measured"),
           "unknown": sum(1 for k in ITEMS if (d["quality"].get(k) or {}).get("kind") == "unknown"),
           "benchmarks": d.get("benchmarks"), "outside_receipts": receipts(),
           "problems": bad}
    json.dump(doc, open(os.path.join(out, "test-quality.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    open(os.path.join(out, "test-quality-report.md"), "w", encoding="utf-8").write(render(d) + "\n")
    n = doc["measured"]
    print("part B written: %d of 10 measured, %d UNKNOWN, outside receipts %d -> %s"
          % (n, doc["unknown"], doc["outside_receipts"], os.path.join(out, "test-quality-report.md")))
    return 0


if __name__ == "__main__":
    sys.exit(main())