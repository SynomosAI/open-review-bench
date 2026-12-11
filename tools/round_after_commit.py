#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""round_after_commit.py — the second pass of a round, after the first commit.

Why this exists: `publish/inventory.json` records the commit the tree was rendered at, and
`audit.py --write` copies that commit into the report. If you render before committing, the
inventory names the *previous* commit and every station disagrees ("0/70 stations agree").
The round is therefore two passes:

    converge.py --run      # render (uncommitted tree)
    git add -A && git commit
    round_after_commit.py  # re-record inventory + audit at the new commit
    git add -A && git commit
    publish/freeze.py --freeze --note "..."

Usage:
    python tools/round_after_commit.py [--check-only]

Exit codes: 0 the second pass produced a consistent audit; 1 it did not (and prints which step).
"""
import argparse
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable


def git(*args):
    p = subprocess.run(["git"] + list(args), cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=120)
    return p.returncode, (p.stdout or "").strip(), (p.stderr or "").strip()


def run(script, *args):
    p = subprocess.run([PY, os.path.join(ROOT, script)] + list(args), cwd=ROOT, capture_output=True,
                       text=True, encoding="utf-8", errors="replace", timeout=1800)
    out = (p.stdout or "") + (p.stderr or "")
    return p.returncode, out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check-only", action="store_true", help="only run audit.py --check; write nothing")
    a = ap.parse_args()

    rc, head, _ = git("rev-parse", "HEAD")
    if rc != 0:
        print("FAIL not a git checkout; this pass only makes sense after a commit")
        return 1
    rc, dirty, _ = git("status", "--porcelain")
    print("HEAD %s | dirty files: %d" % (head[:12], len(dirty.splitlines())))

    if a.check_only:
        rc, out = run("audit.py", "--check")
        print(out.strip()[-800:])
        print("audit --check exit %d" % rc)
        return 0 if rc == 0 else 1

    # 1) re-render the manifest so publish/inventory.json names THIS commit
    rc, out = run("publish/manifest.py")
    print("publish/manifest.py ->", "ok" if rc == 0 else "FAIL (%d)" % rc)
    if rc != 0:
        print(out.strip()[-800:])
        return 1

    # 2) re-record the audit off that inventory
    rc, out = run("audit.py", "--write")
    print("audit.py --write    ->", "ok" if rc == 0 else "FAIL (%d)" % rc)
    if rc != 0:
        print(out.strip()[-800:])
        return 1

    # 3) verify the audit now agrees with itself and the stations
    rc, out = run("audit.py", "--check")
    tail = out.strip().splitlines()[-4:]
    for line in tail:
        print("  " + line[:160])
    print("audit --check exit %d" % rc)

    rc2, dirty2, _ = git("status", "--porcelain")
    print("files to commit: %d" % len(dirty2.splitlines()))
    for line in dirty2.splitlines()[:12]:
        print("  " + line)
    return 0 if rc == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
