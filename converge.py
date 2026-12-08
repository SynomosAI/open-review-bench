"""Run the derived pages in the order they actually depend on each other.

Nothing in this repository is written by hand that a script could write, and the scripts are not
independent: `publish/manifest.py` records the bytes of the other outputs, so rendering it before them
records bytes that are about to change. `ip/ip.py` counts files with `git ls-files`, so its matrix is
stale for every file that is not committed yet. `docs/number_check.py` has no writer and only reads what
the others left. Three rounds running, this ordering was carried in somebody's head and got it wrong:
round 21 pushed a manifest rendered before diagnose and trust, round 22 pushed an IP matrix rendered
before the files were committed, and both times CI went red on a difference a single ordered command
would have removed.

So the order is written down once, here, with the reason each step sits where it does, and `--run`
executes it. Two things it deliberately does not do:

  * it does not commit, freeze the census or re-freeze core assets. Those act on a commit, and a
    command that both renders and commits would leave no moment where a reader can see the tree
    between the two.
  * it does not decide that a failure is tolerable. The first step that fails stops the run, and the
    steps after it are named as not run, so a green report cannot be assembled out of a partial one.

`--check` runs each step's read-only form and says which ones disagree with the tree, which is what a
seat wants before deciding to render anything at all.
"""
import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable

# (name, check argv, render argv, why it sits here)
STEPS = [
    ("audit", ["audit.py", "--check"], ["audit.py", "--write"],
     "reads the acceptance report on disk; everything downstream of it reads the audit"),
    ("panorama", ["panorama.py", "--check"], ["panorama.py"],
     "counts pages and scripts; the diagnosis check 'pages agree with scripts' reads what it wrote, "
     "so it goes before diagnose or diagnose reports yesterday's count as a finding"),
    ("zh_cover", ["zh_cover.py", "--check"], ["zh_cover.py", "--write"],
     "counts the English pages panorama just counted, and its numbers are read by the page checks"),
    ("outward", ["outward_check.py", "--check"], ["outward_check.py", "--write"],
     "counts pages and urls, and the diagnosis reads that count too, so it goes before diagnose"),
    ("diagnose", ["diagnose/diagnose.py", "--check"], ["diagnose/diagnose.py", "--write"],
     "its own checks read the audit and the page counts, so it runs after both and before the two "
     "registers that quote its gaps"),
    ("complexity", ["complexity/complexity.py", "--check"], ["complexity/complexity.py", "--render"],
     "reads the module register and requires an open diagnosis gap to have a debt row"),
    ("trust", ["trust/trust.py", "--check"], ["trust/trust.py", "--render"],
     "reads the diagnosis gaps, so it cannot run before diagnose"),
    ("ip", ["ip/ip.py", "--check"], ["ip/ip.py", "--render"],
     "counts files with git ls-files, so it is stale for anything not committed: run it after a "
     "commit, and run `ip --freeze-core` after the next commit, never inside this plan"),
    ("dataset", ["dataset/build.py", "--check"], ["dataset/build.py", "--render"],
     "reads the acceptance report and the requirement table, and is read by nothing above it"),
    ("number_check", ["docs/number_check.py", "--check"], None,
     "has no writer: it reads the numbers the steps above left and refuses a page that retypes one"),
    ("manifest", ["publish/manifest.py", "--check"], ["publish/manifest.py", "--render"],
     "records the bytes of every output above it, so it goes last or it records what is about to "
     "change"),
]
NAMES = [s[0] for s in STEPS]


def problems(steps=None):
    """The plan is wrong if the manifest is anywhere but last, or a name repeats."""
    steps = STEPS if steps is None else steps
    names = [s[0] for s in steps]
    out = []
    if names[-1] != "manifest":
        out.append("the plan ends with %r, not manifest, so the file that records every other "
                   "output's bytes is rendered before them" % names[-1])
    dup = sorted({n for n in names if names.count(n) > 1})
    if dup:
        out.append("the plan names %s twice" % ", ".join(dup))
    for name, check, render, why in steps:
        if not why.strip():
            out.append("%s sits in the plan with no reason, so nobody can tell whether moving it is safe"
                       % name)
        if render is not None and render[-1] not in ("--write", "--render", "panorama.py"):
            if not (len(render) == 1):
                out.append("%s renders with %r, which is neither a writer nor a no-flag command"
                           % (name, render[-1]))
    return out


def run_step(argv, dry):
    cmd = [PY] + argv
    p = subprocess.run(cmd, cwd=HERE, capture_output=True, text=True, timeout=1800)
    tail = ((p.stdout or "").strip() or (p.stderr or "").strip()).splitlines()
    return p.returncode, (tail[-1] if tail else "")


def run_plan(steps, render, log=print):
    """Run the plan; the first failure stops it and the rest are reported as not run."""
    failed = None
    for name, check, render_argv, _why in steps:
        argv = render_argv if render else check
        if argv is None:
            log("skip %-12s no writer; it only reads" % name)
            continue
        rc, last = run_step(argv, not render)
        log("%s %-12s %s" % ("ok  " if rc == 0 else "FAIL", name, last[:150]))
        if rc != 0:
            failed = name
            break
    if failed:
        idx = [s[0] for s in steps].index(failed)
        rest = [s[0] for s in steps[idx + 1:]]
        if rest:
            log("not run: " + ", ".join(rest) + " -- the plan stops at the first disagreement")
        return 1
    return 0


def selftest():
    checks = []
    checks.append(("the shipped plan ends with the manifest", NAMES[-1] == "manifest"))
    checks.append(("the shipped plan has no repeated step", len(NAMES) == len(set(NAMES))))
    checks.append(("the shipped plan has no problems", problems() == []))
    bad = STEPS[-1:] + STEPS[:-1]
    checks.append(("a plan that ends with something else is refused",
                   any("not manifest" in p for p in problems(bad))))
    checks.append(("the check above does not touch the shipped plan", problems() == []))

    log = []
    steps = [
        ("first", ["-c", "print('first ok')"], ["-c", "print('first ok')"], "a step that passes"),
        ("second", ["-c", "raise SystemExit(3)"], ["-c", "raise SystemExit(3)"], "a step that fails"),
        ("third", ["-c", "print('third ok')"], ["-c", "print('third ok')"], "a step that must not run"),
    ]
    rc = run_plan(steps, True, log=log.append)
    checks.append(("the first failure stops the plan", rc != 0))
    checks.append(("a step after the failure is named as not run",
                   any("not run: third" in line for line in log)))
    checks.append(("the step after the failure never printed", not any("third ok" in l for l in log)))

    log2 = []
    rc2 = run_plan([steps[0], steps[2]], True, log=log2.append)
    checks.append(("a plan whose steps all pass returns zero", rc2 == 0))
    log3 = []
    run_plan([("read only", ["-c", "pass"], None, "a step with no writer")], True, log=log3.append)
    checks.append(("a step with no writer is skipped and says so",
                   any(line.startswith("skip read only") for line in log3)))
    for name, ok in checks:
        print(("ok   " if ok else "FAIL ") + name)
    print("%d of %d self-checks passed" % (sum(1 for _n, ok in checks if ok), len(checks)))
    return 0 if all(ok for _n, ok in checks) else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="render the derived pages in dependency order")
    ap.add_argument("--check", action="store_true", help="run every step's read-only form")
    ap.add_argument("--run", action="store_true", help="render every step that has a writer")
    ap.add_argument("--plan", action="store_true", help="print the plan and why each step sits where it does")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    bad = problems()
    if bad:
        for p in bad:
            print("REFUSED: " + p)
        return 3
    if a.plan:
        for i, (name, _c, _r, why) in enumerate(STEPS, 1):
            print("%2d. %-12s %s" % (i, name, why))
        print("after the run: commit, then `python ip/ip.py --freeze-core`, then freeze the census "
              "in a commit of its own; this command does neither")
        return 0
    if not (a.check or a.run):
        ap.print_help()
        return 2
    rc = run_plan(STEPS, a.run)
    if rc == 0:
        print("the plan %s; %d steps, %d with a writer"
              % ("agrees with the tree" if a.check else "rendered", len(STEPS),
                 sum(1 for s in STEPS if s[2])))
    return rc


if __name__ == "__main__":
    sys.exit(main())