#!/usr/bin/env python3
"""Every file in this repository must be the kind of file its extension says.

Why this exists: on 2026-12-04 three files (`acceptance.py`, `probe.py`,
`import_plan.py`) were committed as one base64 line each. Every hash check in
this repository passed, because the inventory recorded the hash of the base64
bytes and the server served those same bytes. Nothing here could see that a file
which is byte-for-byte what was recorded cannot be read as what it claims to be.

So the question is not "is it what we recorded" (the inventory asks that) but
"is it a file of the kind it says it is". Three rules, none of which imports or
executes anything:

  1. `.py` -- `compile()` accepts it, or its first line says `# Retired script`.
  2. `.json` -- `json.loads` accepts the whole file; `.jsonl` -- every non-blank
     line is one JSON value. A JSON file stored as one base64 line fails here.
  3. every text file -- decodes as UTF-8, and is not a single long line of
     base64 alphabet. The second clause is the shape the failure took; the
     first is a one-line check that the file is text at all.

Binary extensions are skipped by an explicit list, so adding one is a decision
somebody had to make, not an omission.

    python tools/parses.py --check          # the tree in this checkout
    python tools/parses.py --check --root DIR
    python tools/parses.py --selftest

Exit: 0 clean, 2 problems.
"""
import argparse
import base64
import json
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SKIP = {".git", "_acc", "_remote", "dist", "__pycache__", ".venv"}
BINARY = {".ots", ".pdf", ".zip", ".png", ".jpg", ".jpeg", ".gif", ".woff", ".woff2", ".ttf",
          ".tsr", ".tsq", ".crt", ".der"}
TEXT_EXTRA = {"", ".md", ".txt", ".yml", ".yaml", ".log", ".sha256", ".csv", ".html", ".css",
              ".js", ".hbs", ".xht", ".gitignore", ".gitattributes", ".mjs"}
B64 = re.compile(r"[A-Za-z0-9+/=]{80,}")
TOMBSTONE = "# Retired script"


def walk(root):
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in SKIP]
        for f in files:
            yield os.path.join(d, f)


def ext(path):
    return os.path.splitext(path)[1].lower()


def read_text(path):
    """Return (text, None) or (None, why not)."""
    try:
        raw = open(path, "rb").read()
    except OSError as e:
        return None, "cannot be read: %s" % e
    try:
        return raw.decode("utf-8"), None
    except UnicodeDecodeError as e:
        return None, "is not UTF-8 text: %s" % e


def wrapped_in_base64(text, size):
    lines = [l for l in text.splitlines() if l.strip()]
    if len(lines) <= 2 and lines and B64.fullmatch(lines[0].strip()):
        try:
            base64.b64decode(lines[0].strip(), validate=True)
        except Exception:
            return None
        return "is one line of base64 (%d bytes), not %d bytes of readable text" % (len(lines[0]), size)
    return None


def look_python(path, text, size):
    if wrapped_in_base64(text, size):
        return wrapped_in_base64(text, size)
    head = text.splitlines()[0].strip() if text.strip() else ""
    if head.startswith(TOMBSTONE):
        return None
    try:
        compile(text, path, "exec")
    except SyntaxError as e:
        return "does not parse: line %s: %s" % (e.lineno, e.msg)
    return None


def look_json(path, text):
    try:
        json.loads(text)
    except ValueError as e:
        return "is not JSON: %s" % e
    return None


def look_jsonl(path, text):
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            json.loads(line)
        except ValueError as e:
            return "line %d of a jsonl file is not JSON: %s" % (n, e)
    return None


def look(path):
    """Return None, or a one-line reason this file is not what it claims."""
    e = ext(path)
    if e in BINARY:
        return None
    text, why = read_text(path)
    if text is None:
        return why
    size = os.path.getsize(path)
    if e == ".py":
        return look_python(path, text, size)
    if e == ".json":
        wrapped = wrapped_in_base64(text, size)
        return wrapped or look_json(path, text)
    if e == ".jsonl":
        return wrapped_in_base64(text, size) or look_jsonl(path, text)
    if e in TEXT_EXTRA:
        return wrapped_in_base64(text, size)
    return None  # an extension nobody has classified yet is not silently a problem


def check(root, verbose=True):
    files = sorted(walk(root))
    bad, tombs, kinds = [], [], {}
    for p in files:
        e = ext(p)
        if e in BINARY:
            kinds["binary, by an explicit list"] = kinds.get("binary, by an explicit list", 0) + 1
            continue
        text, why = read_text(p)
        if text is None:
            bad.append((p, why))
            continue
        size = os.path.getsize(p)
        if e == ".py":
            r = look_python(p, text, size)
            if r is None and text.splitlines() and text.splitlines()[0].strip().startswith(TOMBSTONE):
                tombs.append(p)
        elif e == ".json":
            r = wrapped_in_base64(text, size) or look_json(p, text)
        elif e == ".jsonl":
            r = wrapped_in_base64(text, size) or look_jsonl(p, text)
        else:
            r = wrapped_in_base64(text, size)
        if r:
            bad.append((p, r))
        else:
            k = (e or "(no extension)") + " as text"
            kinds[k] = kinds.get(k, 0) + 1
    if verbose:
        print("parses: %d files under %s, %d unusable, %d declared tombstones"
              % (len(files), root, len(bad), len(tombs)))
        for p in tombs:
            print("  tombstone (not code, by its own first line): %s" % os.path.relpath(p, root))
        print("  read as text by extension: %s" % ", ".join(
            "%s=%d" % (k, v) for k, v in sorted(kinds.items())))
        for p, r in bad:
            print("  %s %s" % (os.path.relpath(p, root), r))
    if bad:
        print("FAIL a file that is byte-for-byte what was recorded is still not readable")
        return 2
    print("every file under %s is readable as the kind its extension claims" % root)
    return 0


def selftest():
    out = {}
    with tempfile.TemporaryDirectory() as t:
        def put(name, body, mode="w"):
            p = os.path.join(t, name)
            if mode == "w":
                open(p, "w", encoding="utf-8").write(body)
            else:
                open(p, "wb").write(body)
            return p

        good = put("good.py", "x = 1\n")
        blob = base64.b64encode(("# " + "x" * 300 + "\n").encode()).decode()
        wrapped_py = put("wrapped.py", blob + "\n")
        tomb = put("tomb.py", TOMBSTONE + " -- kept for the record.\n")
        put("lying.py", "# looks fine\ndef (:\n")
        cut = put("cut.py", "y = 1 +\n")
        latin = put("latin.py", b"z = '\xff\xfe'\n", mode="b")

        good_json = put("ok.json", '{"a": 1}\n')
        wrapped_json = put("wrapped.json", blob + "\n")
        bad_json = put("cut.json", '{"a": 1\n')
        good_jsonl = put("ok.jsonl", '{"a": 1}\n{"b": 2}\n')
        bad_jsonl = put("bad.jsonl", '{"a": 1}\nnot json\n')
        wrapped_md = put("wrapped.md", blob + "\n")
        good_md = put("ok.md", "# heading\n\nwords\n")
        put("bin.ots", b"\x00\x01binary", mode="b")

        out["good_python_is_clean"] = look(good) is None
        out["python_base64_is_caught"] = "base64" in (look(wrapped_py) or "")
        out["declared_tombstone_passes"] = look(tomb) is None
        out["truncation_is_caught"] = look(cut) is not None
        out["non_utf8_is_caught"] = look(latin) is not None
        out["good_json_is_clean"] = look(good_json) is None
        out["json_base64_is_caught"] = "base64" in (look(wrapped_json) or "")
        out["truncated_json_is_caught"] = "not JSON" in (look(bad_json) or "")
        out["jsonl_per_line_is_checked"] = look(good_jsonl) is None and look(bad_jsonl) is not None
        out["markdown_base64_is_caught"] = "base64" in (look(wrapped_md) or "")
        out["good_markdown_is_clean"] = look(good_md) is None
        out["binary_by_list_is_skipped"] = look(os.path.join(t, "bin.ots")) is None

        out["walk_reports_problems"] = check(t, verbose=False) == 2
        clean = os.path.join(t, "clean")
        os.mkdir(clean)
        open(os.path.join(clean, "one.py"), "w", encoding="utf-8").write("a = 2\n")
        out["clean_dir_returns_zero"] = check(clean, verbose=False) == 0
        empty = os.path.join(t, "empty")
        os.mkdir(empty)
        out["empty_dir_returns_zero"] = check(empty, verbose=False) == 0
        onlytomb = os.path.join(t, "onlytomb")
        os.mkdir(onlytomb)
        open(os.path.join(onlytomb, "t.py"), "w", encoding="utf-8").write(TOMBSTONE + " -- done.\n")
        out["tombstone_only_dir_returns_zero"] = check(onlytomb, verbose=False) == 0
        os.remove(os.path.join(onlytomb, "t.py"))
        open(os.path.join(onlytomb, "t.py"), "w", encoding="utf-8").write("just words, not code\n")
        out["undeclared_prose_is_caught"] = check(onlytomb, verbose=False) == 2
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
