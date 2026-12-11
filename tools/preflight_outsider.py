#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""preflight_outsider.py — would a stranger's run work on THIS machine?

Five checks, each one a wall a real outsider hit on 2026-12-11. Prints one line
per check with a fix; exits 0 only if every required check passes.

  python preflight_outsider.py [--repo DIR]

Checks
  1 python  >= 3.10
  2 git     executable by subprocess (a .CMD shim is not enough)
  3 node    on PATH
  4 tree    under a .git (a tarball cannot run publish/freeze.py)
  5 locale  child output decodes as UTF-8 (cp936 breaks it)
"""
import argparse
import locale
import os
import shutil
import subprocess
import sys

OK, BAD = "ok ", "FAIL"


def run(argv):
    try:
        p = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        return p.returncode, (p.stdout or "").strip()
    except FileNotFoundError:
        return 127, "not executable by subprocess"
    except Exception as e:
        return 1, "%s: %s" % (type(e).__name__, e)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=".")
    a = ap.parse_args()
    failures = 0

    v = sys.version_info
    if v >= (3, 10):
        print("%s python %d.%d" % (OK, v.major, v.minor))
    else:
        failures += 1
        print("%s python %d.%d — need 3.10+" % (BAD, v.major, v.minor))

    git = shutil.which("git")
    if not git:
        failures += 1
        print("%s git not on PATH — install git, or add its directory to PATH" % BAD)
    else:
        rc, out = run(["git", "--version"])
        if rc == 0:
            print("%s git %s (%s)" % (OK, out.replace("git version ", ""), git))
        else:
            failures += 1
            print("%s git at %s is not runnable by subprocess (%s)." % (BAD, git, out))
            if git.lower().endswith((".cmd", ".bat")):
                print("     it is a .CMD shim; put the directory holding the real git.exe FIRST on PATH")

    node = shutil.which("node")
    if node:
        rc, out = run(["node", "--version"])
        print("%s node %s" % (OK, out if rc == 0 else "?"))
    else:
        failures += 1
        print("%s node not on PATH — some steps call it; add the node directory to PATH" % BAD)

    d = os.path.abspath(a.repo)
    gitdir = os.path.join(d, ".git")
    if os.path.exists(gitdir):
        print("%s tree is a git checkout" % OK)
    else:
        failures += 1
        print("%s no .git under %s — publish/freeze.py needs git history; clone instead of unzipping a tarball"
              % (BAD, d))

    enc = locale.getpreferredencoding(False)
    if enc.lower() in ("utf-8", "utf8", "cp65001"):
        print("%s console encoding is UTF-8 (%s)" % (OK, enc))
    else:
        print("warn console encoding is %s; renderer steps that read a child's text without encoding= may break."
              % enc)
        print("     most paths are fixed (see the decode commit); if a step still raises UnicodeDecodeError,")
        print("     run it with PYTHONIOENCODING=utf-8 or from a UTF-8 console.")

    print()
    if failures:
        print("%d check(s) failed. The round will stop at the first one; fix them in this order." % failures)
        return 1
    print("all checks passed: the round can run here.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
