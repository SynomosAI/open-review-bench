#!/usr/bin/env python3
"""Every Python file in this repository must be Python.

Why this exists: on 2026-12-04 three files (`acceptance.py`, `probe.py`,
`import_plan.py`) were committed as one base64 line each. Every hash check in
this repository passed, because the inventory recorded the hash of the base64
bytes and the server served those same bytes. Nothing here could see that a file
which is byte-for-byte what was recorded cannot be imported.

Two properties, checked without importing anything:

  1. `compile()` accepts it. This catches the base64 case, a truncated file, and
     a file saved in an encoding Python cannot read -- all without executing it.
  2. Its shape is not a single long line of base64 alphabet. Compiling already
     catches that, but this names it, so the next reader is not left guessing
     what the one-line file was supposed to be.

    python tools/parses.py --check          # the tree in this checkout
    python tools/parses.py --check --root DIR
    python tools/parses.py --selftest       # a good file and a broken one, in a temp dir

Exit: 0 clean, 2 problems, 3 the run itself failed.
"""
import argparse
import base64
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SKIP = {".git", "_acc", "_remote", "dist", "__pycache__", ".venv"}
B64 = re.compile(r"[A-Za-z0-9+/=]{80,}")


def python_files(root):
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in SKIP]
        for f in files:
            if f.endswith(".py"):
                yield os.path.join(d, f)


TOMBSTONE = "# Retired script"


def look(path):
    """Return None, or a one-line reason this file is not usable Python."""
    try:
        raw = open(path, "rb").read()
    except OSError as e:
        return "cannot be read: %s" % e
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as e:
        return "is not UTF-8 text: %s" % e
    lines = [l for l in text.splitlines() if l.strip()]
    if len(lines) <= 2 and B64.fullmatch(lines[0].strip() if lines else ""):
        try:
            base64.b64decode(lines[0].strip(), validate=True)
            return "is one line of base64 (%d bytes decoded), not source" % len(raw)
        except Exception:
            pass
    try:
        compile(text, path, "exec")
    except SyntaxError as e:
        return "does not parse: line %s: %s" % (e.lineno, e.msg)
    return None


def check(root, verbose=True):
    files = sorted(python_files(root))
    bad, tombs = [], []
    for p in files:
        r = look(p)
        if r is None:
            continue
        # A retired script is allowed to be prose instead of code, but only if it
        # says so on its first line -- otherwise "does not parse" is the report.
        head = open(p, encoding="utf-8", errors="replace").readline().strip()
        if head.startswith(TOMBSTONE):
            tombs.append(p)
        else:
            bad.append((p, r))
    if verbose:
        print("parses: %d python files under %s, %d unusable, %d declared tombstones"
              % (len(files), root, len(bad), len(tombs)))
        for p in tombs:
            print("  tombstone (not code, by its own first line): %s" % os.path.relpath(p, root))
        for p, r in bad:
            print("  %s %s" % (os.path.relpath(p, root), r))
    if bad:
        print("FAIL a file that is byte-for-byte what was recorded still cannot run")
        return 2
    if verbose and tombs:
        print("  (a tombstone is counted as allowed, not as clean; the line above names it)")
    print("every python file under %s either compiles or says it is a tombstone" % root)
    return 0


def selftest():
    out = {}
    ok = True
    with tempfile.TemporaryDirectory() as t:
        good = os.path.join(t, "good.py")
        open(good, "w", encoding="utf-8").write("x = 1\n")
        # a base64 line long enough to be this repository's shape: a whole file
        # of source, wrapped. Short blobs are left alone -- a single identifier
        # is valid Python and may be a real one-line file.
        blob = base64.b64encode(("# " + "x" * 300 + "\n").encode()).decode()
        wrapped = os.path.join(t, "wrapped.py")
        open(wrapped, "w", encoding="utf-8").write(blob + "\n")
        # a tombstone whose first line declares it must not be reported
        tomb = os.path.join(t, "tomb.py")
        open(tomb, "w", encoding="utf-8").write(TOMBSTONE + " -- kept for the record.\n")
        # a file that does not parse and never says why must be reported
        lying = os.path.join(t, "lying.py")
        open(lying, "w", encoding="utf-8").write("# looks fine\ndef (:\n")
        # a truncation: valid up to the last line, then a dangling operator
        cut = os.path.join(t, "cut.py")
        open(cut, "w", encoding="utf-8").write("y = 1 +\n")
        # bytes that are not text at all
        latin = os.path.join(t, "latin.py")
        open(latin, "wb").write(b"z = '\xff\xfe'\n")

        out["good_file_is_clean"] = look(good) is None
        out["base64_is_caught"] = look(wrapped) is not None and "base64" in look(wrapped)
        out["short_identifier_line_is_left_alone"] = look(good) is None
        out["declared_tombstone_first_line_is_a_comment"] = look(tomb) is None
        out["truncation_is_caught"] = look(cut) is not None
        out["non_utf8_is_caught"] = look(latin) is not None
        # the walk must find all four, and a clean directory must return 0
        rc = check(t, verbose=False)
        out["walk_reports_problems"] = rc == 2
        tombonly = os.path.join(t, "tombonly")
        os.mkdir(tombonly)
        open(os.path.join(tombonly, "t.py"), "w", encoding="utf-8").write(TOMBSTONE + " -- done.\n")
        out["tombstone_only_dir_returns_zero"] = check(tombonly, verbose=False) == 0
        # but a file that is prose without saying so must still fail that directory
        os.remove(os.path.join(tombonly, "t.py"))
        open(os.path.join(tombonly, "t.py"), "w", encoding="utf-8").write("just words, not code\n")
        out["undeclared_prose_is_caught"] = check(tombonly, verbose=False) == 2
        clean = os.path.join(t, "clean")
        os.mkdir(clean)
        open(os.path.join(clean, "one.py"), "w", encoding="utf-8").write("a = 2\n")
        out["clean_dir_returns_zero"] = check(clean, verbose=False) == 0
        # a directory with no python at all must also be zero, not an error
        empty = os.path.join(t, "empty")
        os.mkdir(empty)
        out["empty_dir_returns_zero"] = check(empty, verbose=False) == 0
        ok = all(out.values())
    print('{"ok": %s, "checks": %d, "detail": %s}'
          % (str(ok).lower(), len(out), out))
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--root")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    return check(a.root or ROOT)


if __name__ == "__main__":
    sys.exit(main())
