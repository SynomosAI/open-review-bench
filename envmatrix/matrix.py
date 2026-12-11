"""One run is one observation. Two runs are a comparison, and a comparison not made is not evidence.

The plan's fourth book, first task: ORB's results must not hold only in the official environment.
That is easy to write down and easy to fake, so this file does the narrow thing instead -- it records
one run per machine with the fingerprint of that machine beside the verdicts, and it refuses to publish
a matrix until every disagreement between two runs has been explained.

The distinction the task asks for, environment problem versus rule problem, is not answered by a
sentence in a document. It is answered by an entry in `attribution.json` that names one of the two and
gives a reason, or by the check failing. An unexplained difference is the normal state of two machines
running the same code, and it is exactly what this repository keeps calling a gap.

    python envmatrix/matrix.py --record --label windows-3.13
    python envmatrix/matrix.py --compare
    python envmatrix/matrix.py --check
    python envmatrix/matrix.py --selftest

No run is authoritative. R1 in the schema forbids the words canonical, reference and authoritative
inside a run file, and `--check` enforces it, because the moment one environment is the right answer the
other environments stop being evidence.
"""

import datetime
import json
import os
import platform
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RUNS = os.path.join(HERE, "runs")
MATRIX = os.path.join(HERE, "cross_environment_matrix.json")
COMPARISON = os.path.join(HERE, "reproducibility_comparison.json")
ATTRIB = os.path.join(HERE, "attribution.json")
SCHEMA = os.path.join(HERE, "env_run_schema.json")
FORBIDDEN = ("canonical", "reference", "authoritative")


def schema():
    return json.load(open(SCHEMA, encoding="utf-8"))


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def commit():
    try:
        out = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True,
                             text=True, encoding="utf-8", errors="replace", timeout=20).stdout.strip()
        if out:
            return out
    except Exception:
        pass
    try:
        inv = json.load(open(os.path.join(ROOT, "publish", "inventory.json"), encoding="utf-8"))
        return inv.get("commit") or "unknown"
    except Exception:
        return "unknown"


def verdict(s):
    if s.get("ok") is True:
        return "PASS"
    if s.get("ok") is False:
        return "FAIL"
    return "SKIP"


def record(label):
    os.makedirs(RUNS, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        p = subprocess.run([sys.executable, os.path.join(ROOT, "acceptance.py"), "--out-dir", td],
                           cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        acc_path = os.path.join(td, "acceptance_report.json")
        if not os.path.exists(acc_path):
            tail = (p.stdout or p.stderr or "").strip().splitlines()[-1:]
            sys.stderr.write("no acceptance report was written; last line: %s\n" % tail)
            return 2
        acc = json.load(open(acc_path, encoding="utf-8"))
    st = [{"station": s["station"], "verdict": verdict(s), "detail": (s.get("detail") or "")[:400]}
          for s in acc["stations"]]
    run = {
        "schema": "orb-env-run/1.0",
        "label": label,
        "at": now(),
        "commit": commit(),
        "operator": "maintainer",
        "collected_by": os.environ.get("ORB_COLLECTED_BY", "the maintainer, on this machine"),
        "env": {
            "os": platform.system(),
            "os_release": platform.release(),
            "machine": platform.machine(),
            "python": platform.python_version(),
            "python_implementation": platform.python_implementation(),
            "remote_pins": os.path.isdir(os.path.join(ROOT, "_remote")),
            "ci_mode": "--ci" in sys.argv,
        },
        "counts": {v: sum(1 for s in st if s["verdict"] == v) for v in ("PASS", "FAIL", "SKIP")},
        "stations": st,
    }
    path = os.path.join(RUNS, label + ".json")
    open(path, "w", encoding="utf-8", newline="\n").write(json.dumps(run, ensure_ascii=False, indent=1) + "\n")
    print("recorded %s: %d stations, %s" % (label, len(st),
                                            ", ".join("%s %d" % (k, v) for k, v in run["counts"].items())))
    return 0


def load_runs(root=RUNS):
    out = []
    if not os.path.isdir(root):
        return out
    for n in sorted(os.listdir(root)):
        if n.endswith(".json"):
            out.append(json.load(open(os.path.join(root, n), encoding="utf-8")))
    return out


def attributions(path=ATTRIB):
    if not os.path.exists(path):
        return {}
    return json.load(open(path, encoding="utf-8")).get("stations", {})


def build(runs):
    labels = [r["label"] for r in runs]
    order, seen = [], set()
    for r in runs:
        for s in r["stations"]:
            if s["station"] not in seen:
                seen.add(s["station"])
                order.append(s["station"])
    rows, disagree = [], 0
    for name in order:
        vals = {}
        for r in runs:
            m = {s["station"]: s["verdict"] for s in r["stations"]}
            vals[r["label"]] = m.get(name, "ABSENT")
        decided = [v for v in vals.values() if v in ("PASS", "FAIL")]
        if len(set(vals.values())) == 1:
            # Two machines that both could not reach a station agree about that, which is not the same as
            # agreeing about the system. It is still AGREE: neither produced a verdict that contradicts.
            agreement = "AGREE"
        elif len(set(decided)) > 1:
            agreement = "DIFFER"
            disagree += 1
        elif decided and any(v in ("SKIP", "ABSENT") for v in vals.values()):
            agreement = "MODE"
        elif len(decided) < 2:
            agreement = "ONE_RUN"
        else:
            agreement = "AGREE"
        rows.append({"station": name, "verdicts": vals, "agreement": agreement})
    matrix = {
        "schema": "orb-cross-environment/1.0",
        "generated_at": now(),
        "authority": "none -- every run is one observation by one operator; no environment is the right answer",
        "environments": [{"label": r["label"], "at": r["at"], "commit": r["commit"], "operator": r["operator"],
                          "env": r["env"], "counts": r["counts"]} for r in runs],
        "stations": rows,
        "summary": {"stations": len(rows), "agree": sum(1 for x in rows if x["agreement"] == "AGREE"),
                    "mode": sum(1 for x in rows if x["agreement"] == "MODE"),
                    "differ": disagree, "one_run": sum(1 for x in rows if x["agreement"] == "ONE_RUN")},
    }
    att = attributions()
    comp = {
        "schema": "orb-reproducibility/1.0",
        "generated_at": matrix["generated_at"],
        "about": "Every station two machines did not decide the same way, with the reason someone gave for "
                 "the difference. An unexplained difference is a gap, not a footnote.",
        "only_differences": True,
        "environments": labels,
        "stations": [dict(x, attribution=att.get(x["station"])) for x in rows
                     if x["agreement"] in ("DIFFER", "MODE")],
        "summary": matrix["summary"],
    }
    return matrix, comp


def problems(root=ROOT, runs_dir=None):
    m = schema()
    bad = []
    runs_dir = runs_dir or os.path.join(root, "envmatrix", "runs")
    runs = load_runs(runs_dir)
    if len(runs) < 2:
        return ["R6 %d run(s) on file; a cross-environment matrix needs at least two" % len(runs)]
    prints = set()
    for r in runs:
        for k in m["required_run_fields"]:
            if not r.get(k):
                bad.append("%s: run is missing %s" % (r.get("label", "?"), k))
        for k in m["required_env_fields"]:
            if k not in (r.get("env") or {}):
                bad.append("%s: environment fingerprint is missing %s" % (r.get("label", "?"), k))
        want = {v: sum(1 for s in r.get("stations", []) if s["verdict"] == v)
                for v in ("PASS", "FAIL", "SKIP")}
        if r.get("counts") != want:
            bad.append("%s: R2 counts %r do not match the station rows %r"
                       % (r.get("label"), r.get("counts"), want))
        for s in r.get("stations", []):
            if s.get("verdict") not in m["verdicts"]:
                bad.append("%s: %r carries verdict %r" % (r.get("label"), s.get("station"), s.get("verdict")))
        prints.add((r["env"]["os"].lower(), r["env"]["python"]))
        blob = json.dumps(r, ensure_ascii=False).lower()
        for w in FORBIDDEN:
            if w in blob:
                bad.append("%s: R1 the run says %r; no run is the right answer" % (r.get("label"), w))
    if len(prints) < 2:
        bad.append("R6 the runs share one fingerprint %r; that is a repeat, not a second environment"
                   % sorted(prints))

    matrix, comp = build(runs)
    for path, want in ((MATRIX, matrix), (COMPARISON, comp)):
        if not os.path.exists(path):
            bad.append("%s has not been generated; run --compare" % os.path.basename(path))
            continue
        got = json.load(open(path, encoding="utf-8"))
        a = {k: v for k, v in got.items() if k != "generated_at"}
        b = {k: v for k, v in want.items() if k != "generated_at"}
        if a != b:
            bad.append("%s does not match the runs on file; regenerate with --compare"
                       % os.path.basename(path))

    att = attributions(os.path.join(root, "envmatrix", "attribution.json"))
    for x in matrix["stations"]:
        if x["agreement"] not in ("DIFFER", "MODE"):
            continue
        e = att.get(x["station"])
        if not e:
            bad.append("%s: %s across environments and nobody said why" % (x["station"], x["agreement"]))
            continue
        if e.get("kind") not in m["attribution_kinds"]:
            bad.append("%s: attribution kind %r is not one of %r"
                       % (x["station"], e.get("kind"), m["attribution_kinds"]))
        if len((e.get("why") or "").split()) < 8:
            bad.append("%s: R5 the attribution is under eight words" % x["station"])
    return bad


def compare():
    runs = load_runs()
    if len(runs) < 2:
        sys.stderr.write("need two runs before a comparison exists\n")
        return 2
    matrix, comp = build(runs)
    open(MATRIX, "w", encoding="utf-8", newline="\n").write(json.dumps(matrix, ensure_ascii=False, indent=1) + "\n")
    open(COMPARISON, "w", encoding="utf-8", newline="\n").write(
        json.dumps(comp, ensure_ascii=False, indent=1) + "\n")
    s = matrix["summary"]
    print("matrix: %d stations, %d agree, %d mode, %d differ, %d with one run"
          % (s["stations"], s["agree"], s["mode"], s["differ"], s["one_run"]))
    return 0


def selftest():
    checks = {}
    with tempfile.TemporaryDirectory() as td:
        rd = os.path.join(td, "envmatrix", "runs")
        os.makedirs(rd)

        def run(label, osname, pyver, verdicts):
            st = [{"station": k, "verdict": v, "detail": "d"} for k, v in verdicts.items()]
            return {"schema": "orb-env-run/1.0", "label": label, "at": "2026-12-06T00:00:00Z",
                    "commit": "abc1234", "operator": "maintainer", "collected_by": "x",
                    "env": {"os": osname, "os_release": "r", "machine": "m", "python": pyver,
                            "python_implementation": "CPython", "remote_pins": False, "ci_mode": False},
                    "counts": {v: sum(1 for x in st if x["verdict"] == v) for v in ("PASS", "FAIL", "SKIP")},
                    "stations": st}

        def put(r):
            open(os.path.join(rd, r["label"] + ".json"), "w").write(json.dumps(r))

        put(run("win", "Windows", "3.13.18", {"a": "PASS", "b": "PASS", "c": "SKIP"}))
        put(run("lin", "Linux", "3.11.9", {"a": "PASS", "b": "FAIL", "c": "PASS"}))
        by = {x["station"]: x["agreement"] for x in build(load_runs(rd))[0]["stations"]}
        checks["R3 a PASS against a FAIL is DIFFER"] = by["b"] == "DIFFER"
        checks["R4 a SKIP against a PASS is MODE"] = by["c"] == "MODE"
        checks["the same verdict on two machines is AGREE"] = by["a"] == "AGREE"
        v = problems(td, rd)
        checks["R5 an unexplained difference fails"] = any("nobody said why" in x for x in v)
        open(os.path.join(td, "envmatrix", "attribution.json"), "w").write(json.dumps({"stations": {
            "b": {"kind": "environment",
                  "why": "the second machine has no network so the probe station cannot reach its host"},
            "c": {"kind": "environment",
                  "why": "the pinned texts are fetched only where the checkout has the network to fetch them"}}}))
        checks["an attribution naming a kind clears it"] = not any(
            "nobody said why" in x for x in problems(td, rd))
        r2 = run("lin", "Linux", "3.11.9", {"a": "PASS", "b": "FAIL", "c": "PASS"})
        r2["counts"] = {"PASS": 9, "FAIL": 0, "SKIP": 0}
        put(r2)
        checks["R2 a typed count that disagrees is refused"] = any(
            "do not match the station rows" in x for x in problems(td, rd))
        r3 = run("lin", "Linux", "3.11.9", {"a": "PASS", "b": "FAIL", "c": "PASS"})
        r3["note"] = "this is the canonical run"
        put(r3)
        checks["R1 no run may call itself canonical"] = any(
            "no run is the right answer" in x for x in problems(td, rd))
        os.remove(os.path.join(rd, "lin.json"))
        checks["R6 one run is not a comparison"] = any("at least two" in x for x in problems(td, rd))
    ok = sum(1 for v in checks.values() if v)
    for k, v in checks.items():
        print("  %s %s" % ("ok  " if v else "FAIL", k))
    print("envmatrix self-test %d/%d" % (ok, len(checks)))
    return 0 if ok == len(checks) else 1


def main(argv):
    if "--selftest" in argv:
        return selftest()
    if "--record" in argv:
        if "--label" not in argv or argv.index("--label") + 1 >= len(argv):
            sys.stderr.write("--record needs --label <name>\n")
            return 2
        return record(argv[argv.index("--label") + 1])
    if "--compare" in argv:
        return compare()
    if "--check" in argv:
        bad = problems()
        for b in bad:
            print("  BROKEN " + b)
        print("%d run(s), %d problem(s)" % (len(load_runs()), len(bad)))
        return 0 if not bad else 1
    sys.stderr.write("usage: matrix.py --record --label L | --compare | --check | --selftest\n")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))