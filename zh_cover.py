#!/usr/bin/env python3
"""Which pages have a Chinese counterpart, and which do not.

Reader-facing question, answered from the repository instead of from memory:
`docs/zh-coverage.md` holds the table, this script derives it and refuses when the two
disagree. A page without a counterpart is not a defect — it is a fact a Chinese reader
should be able to see before they click.

    python zh_cover.py            # rewrite docs/zh-coverage.md
    python zh_cover.py --check    # fail when the table no longer matches the repository
"""

import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(HERE, "docs", "zh-coverage.md")
MARK_START = "<!-- zh:start -->"
MARK_END = "<!-- zh:end -->"


def pages():
    out = []
    for base, dirs, files in os.walk(HERE):
        dirs[:] = [d for d in dirs if not d.startswith("_") and d != ".git" and
                   d not in ("out", "out_nine", "imports", "import", "uc30", "fixtures")]
        for f in sorted(files):
            if f.endswith(".md"):
                rel = os.path.relpath(os.path.join(base, f), HERE).replace("\\", "/")
                if rel == "docs/zh-coverage.md":
                    continue  # the table does not count itself
                out.append(rel)
    return sorted(out)


def table():
    all_pages = pages()
    zh = [p for p in all_pages if p.endswith(".zh-CN.md")]
    mirrors = []
    for p in zh:
        base = p[: -len(".zh-CN.md")] + ".md"
        mirrors.append((base, p, os.path.exists(os.path.join(HERE, base))))
    covered = {b for b, _, ok in mirrors if ok}
    english = [p for p in all_pages if not p.endswith(".zh-CN.md") and p not in covered]
    L = ["| Chinese page | mirrors | counterpart exists |", "|---|---|---|"]
    for base, z, ok in sorted(mirrors):
        L.append("| `%s` | `%s` | %s |" % (z, base, "yes" if ok else "**no**"))
    L.append("")
    L.append("Pages with no Chinese counterpart: **%d of %d English pages**. They are listed in full "
             "below, so a Chinese reader is not left guessing." % (len(english), len(all_pages)))
    L.append("")
    L.append("| page |")
    L.append("|---|")
    for p in english:
        L.append("| `%s` |" % p)
    return "\n".join(L), len(zh), len(english), len(all_pages)


def build(text):
    body, nzh, nen, total = table()
    head = (MARK_START + "\n"
            + "**%d pages carry a Chinese counterpart; %d do not** (of %d English pages).\n\n" % (nzh, nen, total)
            + body + "\n" + MARK_END)
    if MARK_START in text and MARK_END in text:
        return re.sub(re.escape(MARK_START) + ".*?" + re.escape(MARK_END), lambda m: head, text, flags=re.S)
    return text.rstrip() + "\n\n" + head + "\n"


def main(argv=None):
    argv = argv or sys.argv[1:]
    text = open(PAGE, encoding="utf-8").read() if os.path.exists(PAGE) else ""
    new = build(text)
    if "--check" in argv:
        if new != text:
            import difflib
            print("FAIL docs/zh-coverage.md is out of date; run python zh_cover.py")
            for line in list(difflib.unified_diff(text.splitlines(), new.splitlines(), "on disk",
                                                  "recomputed", lineterm="", n=0))[:12]:
                print("  " + line)
            return 1
        print("zh coverage table is current")
        return 0
    open(PAGE, "w", encoding="utf-8", newline="\n").write(new)
    _, nzh, nen, total = table()
    print("zh coverage: %d mirrored, %d not, of %d pages" % (nzh, nen, total))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
