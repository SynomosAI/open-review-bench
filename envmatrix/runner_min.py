"""A runner that knows nothing about this repository except the file it is given.

The plan asks whether a third party can execute the tests with their own harness. The honest answer today
is: for the stations that are a command and an exit code, yes, and here is a hundred lines that does it
without importing anything from the tree. It reads `envmatrix/stations.json`, runs each command, and prints
one line per station. Whatever it prints is a verdict of that runner, not of the repository's runner, which
is the point -- two executors agreeing is evidence, one executor agreeing with itself is not.

    python envmatrix/runner_min.py
    python envmatrix/runner_min.py --json
    python envmatrix/runner_min.py --stations envmatrix/stations.json --timeout 300

It is deliberately small: no fixtures, no temporary directories, no parsing of another program's prose.
A station whose criterion is a sentence rather than an exit code cannot be run here, and the file says so
instead of pretending that all thirty-six stations fit.
"""

import argparse
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def run(cmd, cwd, timeout):
    t0 = time.time()
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout,
                       env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    return p.returncode, (p.stdout or "") + (p.stderr or ""), round(time.time() - t0, 2)


def main():
    ap = argparse.ArgumentParser(description="run declared stations and report exit codes")
    ap.add_argument("--stations", default=os.path.join(HERE, "stations.json"))
    ap.add_argument("--root", default=ROOT, help="checkout to run against")
    ap.add_argument("--timeout", type=int, default=600)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    spec = load(a.stations)
    rows = []
    for st in spec["stations"]:
        cmd = [sys.executable if c == "python" else c for c in st["run"]]
        rc, out, secs = run(cmd, a.root, a.timeout)
        rows.append({"id": st["id"], "acceptance_station": st.get("acceptance_station"),
                     "command": st["run"], "exit": rc, "verdict": "PASS" if rc == 0 else "FAIL",
                     "seconds": secs, "tail": out.strip().splitlines()[-1:] or [""]})

    passed = sum(1 for r in rows if r["verdict"] == "PASS")
    if a.json:
        print(json.dumps({"schema": "orb-runner-output/1.0", "runner": "envmatrix/runner_min.py",
                          "stations": len(rows), "passed": passed, "rows": rows}, ensure_ascii=False, indent=1))
    else:
        for r in rows:
            print("  %-4s %-12s exit=%d %5.2fs  %s" % (r["verdict"], r["id"], r["exit"], r["seconds"],
                                                       r["tail"][0][:80]))
        print("%d of %d stations passed" % (passed, len(rows)))
    return 0 if passed == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())