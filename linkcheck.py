#!/usr/bin/env python3
"""Check that every relative link in a page points at a file that exists.

No network. Pure string and filesystem work, so it can run in CI with no key.

    python linkcheck.py            # check the pages that matter
    python linkcheck.py --selftest # assert the checker itself still bites
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKIP_DIRS = {"_remote", "_acc", "out", "out_nine", "imports", "fixtures", ".git", "node_modules"}


def pages(root):
    """Every markdown page in the repository, found rather than listed.

    A hardcoded list is a list that goes stale the first time a page is added,
    and a page nobody checks is a page whose links are not checked.
    """
    out = []
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith("out_")]
        for f in files:
            if f.endswith(".md"):
                out.append(os.path.relpath(os.path.join(base, f), root).replace(os.sep, "/"))
    return sorted(out)


PAGES = pages(HERE)

LINK = re.compile(r"\[[^\]]*\]\(([^)]+)\)")


def targets(md):
    for m in LINK.finditer(md):
        url = m.group(1).strip().split(" ")[0]
        if url.startswith(("http://", "https://", "mailto:", "#")):
            continue
        yield url


def check_page(rel):
    path = os.path.join(HERE, rel)
    if not os.path.exists(path):
        return [("page missing", rel)]
    with open(path, encoding="utf-8") as f:
        md = f.read()
    bad = []
    for url in targets(md):
        frag = ""
        if "#" in url:
            url, frag = url.split("#", 1)
        if not url:                      # pure anchor
            continue
        target = os.path.normpath(os.path.join(os.path.dirname(path), url))
        if not os.path.exists(target):
            bad.append((rel, url))
    return bad


def run(pages):
    problems = []
    for p in pages:
        problems += check_page(p)
    return problems


def selftest():
    tmpdir = os.path.join(HERE, "_lc_test")
    os.makedirs(tmpdir, exist_ok=True)
    with open(os.path.join(tmpdir, "a.md"), "w", encoding="utf-8") as f:
        f.write("[good](b.md)\n[bad](missing.md)\n[web](https://example.com/x)\n")
    with open(os.path.join(tmpdir, "b.md"), "w", encoding="utf-8") as f:
        f.write("ok\n")
    bad = check_page("_lc_test/a.md")
    checks = {
        "missing_target_is_flagged": any(u == "missing.md" for _, u in bad),
        "existing_target_is_clean": not any(u == "b.md" for _, u in bad),
        "http_is_ignored": not any(u.startswith("http") for _, u in bad),
    }
    import shutil
    shutil.rmtree(tmpdir, ignore_errors=True)
    print(json.dumps({"ok": all(checks.values()), "checks": checks}, indent=2))
    return 0 if all(checks.values()) else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    problems = run(PAGES)
    for p in problems:
        print("BROKEN  %s -> %s" % p)
    print(json.dumps({"ok": not problems, "broken": len(problems),
                      "pages": len([p for p in PAGES if os.path.exists(os.path.join(HERE, p))])}, indent=2))
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
