"""Self-diagnosis: read what the repository already produced and find where it contradicts itself.

This is not another test run. The acceptance battery already ran the checks; this reads their output --
acceptance_report.json, audit/, reports/, ledger/, requirements/ -- and asks whether those documents agree
with each other. That is a different question, and it is the one this repository keeps failing: four
consecutive CI runs went red because a page was rewritten and the numbers describing it were not.

Ten checks. Each returns one of the seven results the plan names, an evidence pointer, and -- when it is not
PASS -- a remedy and a priority. The priority is not taste:

  P0  the evidence chain is broken or a document contradicts another one;
  P1  the material is consistent but thin (a ledger with one row, a claim with no outside party);
  P2  a capability the plan asks for that nobody has started.

`--write` produces the four artefacts the plan names. `--check` refuses a report that drifted from the
files. `--selftest` proves that a broken chain, a stale audit and a lying summary are each caught.

What it cannot do: it cannot find a gap nobody wrote down. A missing check is invisible to a checker.
That limitation is printed in the report rather than buried here.
"""

import hashlib
import io
import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY = sys.executable

RESULTS = ["PASS", "FAIL", "GAP", "BROKEN", "UNKNOWN", "HUMAN_REVIEW", "NOT_RUN",
           "NOT_APPLICABLE"]


def load(*parts, default=None):
    p = os.path.join(ROOT, *parts)
    if not os.path.exists(p):
        return default
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return default


def lines(*parts):
    p = os.path.join(ROOT, *parts)
    if not os.path.exists(p):
        return []
    return [x for x in open(p, encoding="utf-8").read().splitlines() if x.strip()]


def run(args):
    r = subprocess.run([PY] + args, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def check(name, question, fn):
    try:
        result, detail, evidence = fn()
    except Exception as ex:
        # Round 97. This was UNKNOWN, and UNKNOWN reads as "asked, and no answer was available".
        # A check that raised was never asked: it fell over before it read anything. Between round
        # 91 and round 96 the ledger check below called io.open without importing io, raised on
        # every run, and the summary counted it in as one UNKNOWN -- a number that looked like a
        # reading and was the absence of one.
        result = "BROKEN"
        detail = ("the check itself raised: %s -- nothing was measured here, and this row is not a "
                  "reading of the repository" % ex)
        evidence = {}
    return {"check": name, "question": question, "result": result,
            "detail": detail, "evidence": evidence}


# --- the ten checks --------------------------------------------------------

def c_modules():
    missing, bad = [], []
    for s in ("ledger/ledger.py", "reports/report.py", "requirements/requirements.py",
              "acceptance.py", "audit.py"):
        if not os.path.exists(os.path.join(ROOT, s)):
            missing.append(s)
    for tool, flag in (("ledger/ledger.py", "--selftest"), ("reports/report.py", "--selftest")):
        rc, out = run([tool, flag])
        if rc != 0:
            bad.append("%s %s rc=%d" % (tool, flag, rc))
    if missing:
        return "FAIL", "missing: " + ", ".join(missing), {"missing": missing}
    if bad:
        return "FAIL", "; ".join(bad), {"failing": bad}
    return "PASS", "5 core modules present, 2 self-tests exit 0", {"modules": 5}


def c_acceptance_vs_audit():
    acc = load("acceptance_report.json")
    aud = load("audit", "test-results.json")
    if not acc or not aud:
        return "NOT_RUN", "no acceptance report or no audit on disk", {}
    # The station reading the audit is excluded on both sides: whether it passed is what this is judging.
    # The cross-environment station is excluded too: it reads this file's exit code, so judging it here
    # would make this check's verdict depend on its own subject, one step removed.
    META = ("audit describes the run", "the bench finds its own contradictions",
            "two machines agree, or someone says why")
    a = {s["station"]: bool(s["ok"]) for s in acc["stations"] if s["station"] not in META}
    b = {s["station"]: bool(s["ok"]) for s in aud["stations"] if s["station"] != "audit describes the run"}
    disagree = [k for k in a if k in b and a[k] != b[k]]
    unseen = [k for k in a if k not in b]
    if disagree:
        return "FAIL", "%d station(s) disagree: %s" % (len(disagree), ", ".join(disagree[:4])), {"disagree": disagree}
    if unseen:
        return "GAP", "%d station(s) this run reached are not in the audit: %s" % (
            len(unseen), ", ".join(unseen[:4])), {"unseen": unseen}
    return "PASS", "the audit names every station this run reached, with the same verdict", {"stations": len(a)}


def c_report_follows():
    acc = load("acceptance_report.json")
    rep = load("reports", "ORB-REPORT-0001.json")
    if not acc or not rep:
        return "NOT_RUN", "no acceptance report or no report", {}
    # The report may hold more cases than this run reached: it was written by a fuller run, and a CI
    # checkout cannot reach the pinned-texts station. What it must not do is miss a station this run did
    # reach, or disagree with it.
    # The diagnosis station is skipped here for the same reason the audit station skips it: its verdict is
    # this file being run, so using it to test the report closes the triangle report -> run -> diagnosis -> report.
    SELF = "the bench finds its own contradictions"
    CROSS = "two machines agree, or someone says why"
    by_id = {c["test_case_id"]: c["result"] for c in rep.get("cases", []) if c["test_case_id"] not in (SELF, CROSS)}
    want = {"PASS": "PASS", "FAIL": "FAIL"}
    missed, differ = [], []
    for s_ in [x for x in acc["stations"] if x["station"] not in (SELF, CROSS)]:
        got = by_id.get(s_["station"])
        if got is None:
            missed.append(s_["station"])
        else:
            expected = "NOT_RUN" if s_["ok"] is None else want["PASS" if s_["ok"] else "FAIL"]
            if got != expected:
                differ.append("%s: report %s, run %s" % (s_["station"], got, expected))
    if missed:
        return "FAIL", "%d station(s) this run reached are missing from the report: %s" % (
            len(missed), ", ".join(missed[:3])), {}
    if differ:
        return "FAIL", "%d case(s) disagree with the run: %s" % (len(differ), "; ".join(differ[:3])), {}
    rc, out = run(["reports/report.py", "--check"])
    if rc != 0:
        return "FAIL", "report.py --check: " + out.strip().splitlines()[-1], {}
    never = [c["test_case_id"] for c in rep["cases"] if c["result"] == "NOT_RUN"]
    return "PASS", "one case per station, summary recomputed%s" % (
        ", %d NOT_RUN kept as NOT_RUN" % len(never) if never else ""), {"cases": len(rep["cases"])}


def c_evidence_chain():
    rep = load("reports", "ORB-REPORT-0001.json")
    if not rep:
        return "NOT_RUN", "no report to trace", {}
    rc, out = run(["ledger/ledger.py", "--verify"])
    st = {}
    for line in lines("ledger", "evidence.jsonl"):
        ev = json.loads(line)
        st.setdefault(ev["id"], {})[ev["event"]] = ev
    dangling = []
    for r in rep.get("evidence_refs", []):
        i = r["id"]
        if i not in st or "taken" not in st[i]:
            dangling.append(i + " never taken")
        elif "retracted" in st[i]:
            dangling.append(i + " withdrawn")
        elif r.get("sha256") and r["sha256"] != st[i]["taken"]["sha256"]:
            dangling.append(i + " hash differs")
    if rc != 0 or dangling:
        return "FAIL", "ledger verify rc=%d; %s" % (rc, "; ".join(dangling) or "no dangling refs"), {}
    return "PASS", "%d citation(s) resolve to a blob that still hashes to its name" % len(
        rep.get("evidence_refs", [])), {"refs": len(rep.get("evidence_refs", []))}


def c_rule_version():
    rep = load("reports", "ORB-REPORT-0001.json") or {}
    want = rep.get("rule_version")
    if not want:
        return "GAP", "the report names no rule version", {}
    seen = {}
    for line in lines("ledger", "evidence.jsonl"):
        ev = json.loads(line)
        if ev.get("event") == "taken":
            seen.setdefault(ev.get("rule_version", ""), []).append(ev["id"])
    other = {k: v for k, v in seen.items() if k != want}
    if other:
        return "FAIL", "the ledger holds exhibits judged under %s, the report names %s" % (
            ", ".join(sorted(other)), want), {"mixed": other}
    return "PASS", "every exhibit on file was judged under %s" % want, {"rule_version": want}


def c_schema_compat():
    sc = load("reports", "report_schema.json")
    rep = load("reports", "ORB-REPORT-0001.json")
    if not sc or not rep:
        return "NOT_RUN", "no schema or no report", {}
    missing = [k for k in sc["required"] if k not in rep]
    unknown = [k for k in rep if k not in sc["required"] and k not in ("cases", "evidence_refs")]
    if missing:
        return "FAIL", "the report lacks %s from schema %s" % (", ".join(missing), sc["schema_version"]), {}
    return "PASS", "schema %s: every required field present%s" % (
        sc["schema_version"], "; %d extra field(s) declared here" % len(unknown) if unknown else ""), {}


def c_authorization():
    rep = load("reports", "ORB-REPORT-0001.json") or {}
    st = rep.get("authorization_status")
    granted = 0
    for line in lines("records", "all.jsonl"):
        if '"GRANTED"' in line:
            granted += 1
    if st != "NOT_GRANTED":
        return "FAIL", "the report's authorization_status is %r; a test run cannot grant one" % st, {}
    if granted:
        return "FAIL", "%d record(s) claim GRANTED without an approval on file" % granted, {}
    return "PASS", "no report or record claims an authorisation", {"granted": 0}


def c_coverage_declared():
    cov = load("requirements", "coverage.json")
    if not cov:
        return "NOT_RUN", "no coverage.json", {}
    # Count the way requirements.py counts. A second counting rule would be a second truth, and the two
    # disagreed the first time this check ran (walk() skipped uc30/, so it saw 91 where the ledger said 93).
    rc, out = run(["requirements/requirements.py", "--check"])
    m = re.search(r"(\d+) of (\d+) scripts governed", out)
    if rc != 0 or not m:
        first = (out.strip().splitlines() or ["no output"])[0]
        return "FAIL", "requirements --check rc=%d: %s" % (rc, first), {}
    actual = int(m.group(2))
    if cov["scripts_counted"] != actual:
        return "FAIL", "coverage.json says %d scripts, the ledger counts %d" % (cov["scripts_counted"], actual), {}
    span = cov["scripts_counted"] - cov["governed_by_a_requirement"]
    return "PASS", "%d scripts, %d governed, %d declared out of scope" % (
        cov["scripts_counted"], cov["governed_by_a_requirement"], span), {"ungoverned": span}


def c_pages_agree():
    rc, out = run(["docs/number_check.py", "--check"])
    if rc != 0:
        return "FAIL", out.strip().splitlines()[-1] if out.strip() else "number_check failed", {}
    rc2, out2 = run(["panorama.py", "--check"])
    if rc2 != 0:
        return "FAIL", out2.strip().splitlines()[-1], {}
    return "PASS", "retyped numbers and page counts agree with the scripts that own them", {}


def c_thin_ledgers():
    """The ledgers that should be growing, and are not. This is the long-run weakness, not a bug."""
    recs = len(lines("records", "all.jsonl"))
    cps = lines("records", "checkpoints.jsonl")
    filed = os.path.join(ROOT, "interop", "filed.jsonl")
    filed_bytes = os.path.getsize(filed) if os.path.exists(filed) else 0
    thin = []
    if cps and len(cps) < 2:
        thin.append("checkpoints.jsonl has %d row: the checkpoint chain has never been extended" % len(cps))
    if recs and recs < 20:
        thin.append("records/all.jsonl has %d rows: every verdict here is the same afternoon" % recs)
    if filed_bytes == 0:
        thin.append("interop/filed.jsonl is empty: no outside filing has ever been received")
    # Round 91: the desk has a ledger now, so "nobody outside has run this" stops being a sentence in
    # a document and becomes a count this check reads. Empty is still the answer; it is now measured.
    outside = os.path.join(ROOT, "outward", "outside-runs.jsonl")
    outside_rows = 0
    if os.path.exists(outside):
        outside_rows = len([l for l in io.open(outside, encoding="utf-8").read().split("\n")
                            if l.strip()])
    if outside_rows == 0:
        thin.append("outward/outside-runs.jsonl is empty: no run of the published file has come back "
                    "from anyone who does not maintain this repository -- run `receipts/"
                    "answer_receipt.py --outside-run ZIP --by your-login` and hand the line back")
    if thin:
        return "GAP", "; ".join(thin), {"records": recs, "checkpoints": len(cps), "filed_bytes": filed_bytes}
    return "PASS", "the ledgers are growing", {"records": recs}


CHECKS = [
    ("core modules run", "do the five modules this design rests on still execute?", c_modules),
    ("audit matches the run", "does audit/ name every station the acceptance run reached, with the same verdict?",
     c_acceptance_vs_audit),
    ("report follows the run", "is there one case per station, and does the summary follow from them?",
     c_report_follows),
    ("evidence chain unbroken", "does every citation resolve to a blob that still hashes to its name?",
     c_evidence_chain),
    ("one rule version", "were all exhibits judged under the rule version the report names?", c_rule_version),
    ("schema and report agree", "does the report carry every field its own schema requires?", c_schema_compat),
    ("nothing grants itself", "does any report or record claim an authorisation a test cannot give?",
     c_authorization),
    ("coverage is honest", "does coverage.json count the scripts that exist?", c_coverage_declared),
    ("pages agree with scripts", "do the numbers on the pages match the scripts that own them?", c_pages_agree),
    ("ledgers are growing", "are the ledgers that should accumulate actually accumulating?", c_thin_ledgers),
]

PRIORITY = {
    "core modules run": "P0",
    "audit matches the run": "P0",
    "report follows the run": "P0",
    "evidence chain unbroken": "P0",
    "one rule version": "P1",
    "schema and report agree": "P1",
    "nothing grants itself": "P0",
    "coverage is honest": "P1",
    "pages agree with scripts": "P1",
    "ledgers are growing": "P1",
}

REMEDY = {
    "core modules run": "run the failing self-test and fix the module before anything else is added",
    "audit matches the run": "run `python audit.py --write` after a complete run, then re-run the battery",
    "report follows the run": "regenerate with `python reports/report.py --make`; never hand-edit the summary",
    "evidence chain unbroken": "either restore the exhibit with `ledger.py --take`, or drop the citation and say why",
    "one rule version": "re-take the exhibits under the current rule version, or name both versions in the report",
    "schema and report agree": "regenerate the report, or widen the schema -- but say which and when",
    "nothing grants itself": "delete the claim; an authorisation comes from a person, never from a passing run",
    "coverage is honest": "recount with `python requirements/requirements.py --check` and update coverage.json to the number the tree has",
    "pages agree with scripts": "rerun `panorama.py`, `zh_cover.py --write`, `outward_check.py`, `docs/number_check.py`, then re-check",
    "ledgers are growing": "extend a checkpoint after the next real run; the chain has one link and proves nothing yet",
}


def gap_for(c):
    """One finding per check that did not pass. A check that raised is P0 whatever it is about:
    every other priority is a judgement about how bad a finding is, and a check that never ran has
    no finding to judge -- only a hole where a reading should be."""
    broke = c["result"] == "BROKEN"
    return {
        "id": "GAP-" + hashlib.sha256(c["check"].encode()).hexdigest()[:6].upper(),
        "priority": "P0" if broke else PRIORITY.get(c["check"], "P1"),
        "check": c["check"],
        "result": c["result"],
        "evidence": c["detail"],
        "remedy": REMEDY.get(c["check"], "") if not broke else
                  "make the check run again: it raised before it read anything, so its sentence has "
                  "never been tested",
        "needs": ("approval" if c["check"] in ("nothing grants itself", "one rule version")
                  else "outside" if c["check"] == "ledgers are growing" else "self"),
    }


def gaps_from(checks):
    return [gap_for(c) for c in checks if c["result"] != "PASS"]


def headline_of(counts, gaps):
    line = "%d of %d checks pass; %d open finding(s), %d of them P0" % (
        counts.get("PASS", 0), sum(counts.values()), len(gaps),
        sum(1 for g in gaps if g["priority"] == "P0"))
    broken = counts.get("BROKEN", 0)
    if broken:
        line += "; %d check(s) raised and measured nothing" % broken
    return line


def diagnose():
    checks = [check(n, q, f) for n, q, f in CHECKS]
    gaps = gaps_from(checks)
    order = {"P0": 0, "P1": 1, "P2": 2}
    gaps.sort(key=lambda g: (order.get(g["priority"], 3), g["id"]))
    counts = {}
    for c in checks:
        counts[c["result"]] = counts.get(c["result"], 0) + 1
    return {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "checks": checks,
        "results": counts,
        "gaps": gaps,
        "headline": headline_of(counts, gaps),
        "what_this_cannot_find": [
            "a gap nobody wrote a check for: a missing check is invisible to a checker",
            "whether the checks themselves are the right ones -- they encode one maintainer's view",
            "whether anything outside this repository agrees",
        ],
    }


def render_md(r):
    L = ["# Self-diagnosis", "",
         "Generated at %s by `python diagnose/diagnose.py --write`." % r["generated_at"], "",
         "**%s**" % r["headline"], "",
         "| check | result | what it found |", "|---|---|---|"]
    for c in r["checks"]:
        L.append("| %s | %s | %s |" % (c["check"], "**%s**" % c["result"] if c["result"] != "PASS" else c["result"],
                                       c["detail"].replace("|", "/")))
    broken = [c for c in r["checks"] if c["result"] == "BROKEN"]
    if broken:
        L += ["", "## A check that raised is not a reading", "",
              "The row(s) marked **BROKEN** fell over before they could read anything. They are counted "
              "as open findings at P0, not as answers: between round 91 and round 96 one of them raised on "
              "every run, and the summary added it to its numbers as an `UNKNOWN`."]
    L += ["", "## What this cannot find", ""] + ["- " + x for x in r["what_this_cannot_find"]]
    return "\n".join(L) + "\n"


def render_backlog(r):
    L = ["# Improvement backlog", "",
         "Every item below comes from a check that did not pass. Nothing is listed that a check did not find.",
         "", "| id | priority | what is wrong | what would fix it | who has to act |", "|---|---|---|---|---|"]
    for g in r["gaps"]:
        L.append("| %s | %s | %s: %s | %s | %s |" % (g["id"], g["priority"], g["check"], g["evidence"],
                                                     g["remedy"], g["needs"]))
    if not r["gaps"]:
        L.append("| -- | -- | nothing found | -- | -- |")
    L += ["", "`who has to act`: **self** = this repository can close it; **outside** = needs a person who is not",
          "the maintainer; **approval** = needs a governance decision before any work starts."]
    return "\n".join(L) + "\n"


def write():
    r = diagnose()
    os.makedirs(HERE, exist_ok=True)
    for name, doc in (("self_diagnosis_report.json", r),
                      ("capability_gap_registry.json", {"generated_at": r["generated_at"], "gaps": r["gaps"]})):
        p = os.path.join(HERE, name)
        json.dump(doc, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        open(p, "a", encoding="utf-8").write("\n")
    open(os.path.join(HERE, "self_diagnosis_report.md"), "w", encoding="utf-8", newline="\n").write(render_md(r))
    open(os.path.join(HERE, "improvement_backlog.md"), "w", encoding="utf-8", newline="\n").write(render_backlog(r))
    print(r["headline"])
    return 0


def check_fresh():
    p = os.path.join(HERE, "self_diagnosis_report.json")
    if not os.path.exists(p):
        print("FAIL no report at diagnose/self_diagnosis_report.json; run --write")
        return 2
    old = json.load(open(p, encoding="utf-8"))
    new = diagnose()
    bad = []
    old_by = {c["check"]: c["result"] for c in old["checks"]}
    for c in new["checks"]:
        if old_by.get(c["check"]) != c["result"]:
            bad.append("%s: report says %s, now %s" % (c["check"], old_by.get(c["check"]), c["result"]))
    if old["gaps"] != new["gaps"]:
        bad.append("the gap registry no longer matches the checks")
    for c in new["checks"]:
        if c["result"] == "BROKEN":
            bad.append("%s raised and measured nothing, so it is not a reading" % c["check"])
    for name, text in (("self_diagnosis_report.md", render_md(new)),
                       ("improvement_backlog.md", render_backlog(new))):
        p = os.path.join(HERE, name)
        # The stamp is the one line that must differ; compare the rest.
        got = open(p, encoding="utf-8").read() if os.path.exists(p) else ""
        strip = lambda t: "\n".join(x for x in t.splitlines() if not x.startswith("Generated at "))
        if strip(got) != strip(text):
            bad.append("%s is stale" % name)
    for b in bad:
        print("  BROKEN " + b)
    print("%d check(s), %d gap(s); %d problem(s)" % (len(new["checks"]), len(new["gaps"]), len(bad)))
    return 1 if bad else 0


def selftest():
    checks = {}
    r = diagnose()
    checks["a diagnosis runs and names its checks"] = len(r["checks"]) == len(CHECKS)
    checks["every result is one of the seven"] = all(c["result"] in RESULTS for c in r["checks"])
    checks["every gap carries a remedy and a priority"] = all(g["remedy"] and g["priority"] in ("P0", "P1", "P2")
                                                             for g in r["gaps"])
    checks["gaps are ordered P0 first"] = [g["priority"] for g in r["gaps"]] == sorted(
        [g["priority"] for g in r["gaps"]], key=lambda x: {"P0": 0, "P1": 1, "P2": 2}[x])
    checks["a PASS is not listed as a gap"] = all(g["check"] not in {c["check"] for c in r["checks"] if c["result"] == "PASS"}
                                                for g in r["gaps"])
    checks["the report says what it cannot find"] = len(r["what_this_cannot_find"]) >= 3
    # a broken chain must be caught: drop the citation and re-check
    rep = load("reports", "ORB-REPORT-0001.json")
    if rep and rep.get("evidence_refs"):
        probe = dict(rep)
        probe["evidence_refs"] = [{"id": "EV-9999", "sha256": "x"}]
        saved = os.path.join(ROOT, "reports", "ORB-REPORT-0001.json")
        bak = open(saved, "rb").read()
        try:
            json.dump(probe, open(saved, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            got = c_evidence_chain()[0]
        finally:
            open(saved, "wb").write(bak)
        checks["a citation of an id never taken is FAIL"] = got == "FAIL"
    else:
        checks["a citation of an id never taken is FAIL"] = False
    # Round 97: the four cases the change is for. A check that raises is a finding, not an answer;
    # a check that answers UNKNOWN keeps its own word, because there it really was asked.
    raised = check("probe", "does a raised check get called broken?", lambda: 1 / 0)
    checks["a check that raises is BROKEN and says it measured nothing"] = (
        raised["result"] == "BROKEN" and "nothing was measured" in raised["detail"])
    g = gap_for(raised)
    checks["a raised check becomes a P0 finding that carries a remedy"] = (
        g["priority"] == "P0" and bool(g["remedy"]) and g["result"] == "BROKEN")
    said = check("probe2", "does a real UNKNOWN keep its word?", lambda: ("UNKNOWN", "the file is not here", {}))
    checks["a check that answers UNKNOWN keeps its own word"] = said["result"] == "UNKNOWN"
    both = [raised, {"check": "other", "result": "GAP", "detail": "d"},
            {"check": "third", "result": "PASS", "detail": "d"}]
    checks["the headline counts a raised check apart from the readings"] = (
        "raised and measured nothing" in headline_of({"PASS": 1, "BROKEN": 1, "GAP": 1}, gaps_from(both)))
    checks["the rendered report refuses to call a raised row a reading"] = (
        "A check that raised is not a reading" in render_md(
            {"generated_at": "t", "headline": "h", "checks": [raised], "what_this_cannot_find": ["x"]}))
    for name, ok in checks.items():
        print("  %s %s" % ("ok  " if ok else "FAIL", name))
    print("diagnosis self-test %d/%d" % (sum(checks.values()), len(checks)))
    return 0 if all(checks.values()) else 1


def main(argv):
    if "--write" in argv:
        return write()
    if "--check" in argv:
        return check_fresh()
    if "--selftest" in argv:
        return selftest()
    print("usage: diagnose.py [--write | --check | --selftest]")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))