# -*- coding: utf-8 -*-
"""The workflow file is code, so it is read as code.

Round 83 shipped a `selftest.yml` whose comment block was written with a literal
backtick-n instead of a newline. GitHub ran the whole thing as one bash line, the
backtick became a command substitution, and an interactive `nvm` prompt was spliced
into `sys.argv`; `argparse` exited 2 and the step went red for a reason nobody could
read from the diff. This checks the bytes of every workflow file for that class of
mistake -- text that looks like prose and is executed -- plus the indentation that
decides where a `run:` block ends.

    python3 docs/workflow_check.py --selftest
    python3 docs/workflow_check.py --check [dir]
"""
import glob
import io
import os
import re
import sys

WORKFLOWS = os.path.join(".github", "workflows")

# A heredoc opened with a quoted word is literal: the shell expands nothing inside it,
# so a backtick there is text and not a command. Opened with an unquoted word it does
# expand, which is why only the quoted form is skipped.
_QUOTED_HEREDOC = re.compile(r"<<-?\s*(?:'([A-Za-z_][A-Za-z0-9_]*)'|\"([A-Za-z_][A-Za-z0-9_]*)\")")


def _executed_backtick(line):
    """Index of the first backtick the shell would actually run, or None.

    A backtick in a comment is inert: bash never reads it. A backtick escaped with a
    backslash is literal to bash. Everything else opens a command substitution, and a
    line that reads like prose then starts a second program -- which is exactly how
    round 83 turned a comment into an `nvm` prompt inside `sys.argv`.
    """
    escaped = False
    for i, ch in enumerate(line):
        if escaped:
            escaped = False
            continue
        if ch == "\\":
            escaped = True
            continue
        if ch == "`":
            return i
    return None


def problems_in(text, name="<string>"):
    """Every way this workflow text can lie about what it will run."""
    out = []
    lines = text.split("\n")
    for no, line in enumerate(lines, 1):
        if "\t" in line:
            out.append("%s:%d: a tab: YAML does not allow tabs for indentation, and a shell "
                       "does not read one the way a reader does" % (name, no))
    # Where does each `run: |` block start, and at what indentation?
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if stripped.startswith("run:") and stripped.rstrip().endswith("|"):
            key_indent = len(line) - len(line.lstrip(" "))
            block = []
            j = i + 1
            while j < len(lines):
                nxt = lines[j]
                if nxt.strip() == "":
                    block.append((j + 1, nxt))
                    j += 1
                    continue
                ind = len(nxt) - len(nxt.lstrip(" "))
                if ind <= key_indent:
                    break
                block.append((j + 1, nxt))
                j += 1
            if not block or all(b[1].strip() == "" for b in block):
                out.append("%s:%d: `run: |` with no commands under it" % (name, i + 1))
            else:
                first = next(b for b in block if b[1].strip())
                base = len(first[1]) - len(first[1].lstrip(" "))
                heredoc = None          # the word that ends a quoted heredoc we are inside
                for no, bl in block:
                    body = bl[base:] if len(bl) > base else bl.strip()
                    if heredoc is not None:
                        if body.strip() == heredoc:
                            heredoc = None
                        continue
                    if bl.strip() == "" or bl.strip().startswith("#"):
                        continue
                    ind = len(bl) - len(bl.lstrip(" "))
                    if ind < base:
                        out.append("%s:%d: indented %d spaces, less than the block's %d: this line "
                                   "is outside the command it looks like part of"
                                   % (name, no, ind, base))
                    m = _QUOTED_HEREDOC.search(bl)
                    if m:
                        heredoc = m.group(1) or m.group(2)
                        continue
                    bt = _executed_backtick(bl)
                    if bt is not None:
                        out.append("%s:%d: column %d has a backtick the shell will run: whatever is "
                                   "inside it becomes a command, so a line that reads like prose can "
                                   "start a second program" % (name, no, bt + 1))
            i = j
            continue
        i += 1
    if text and not text.endswith("\n"):
        out.append("%s: no newline at end of file" % name)
    if "\r\n" in text:
        out.append("%s: CRLF line endings: the diff then shows every line changed" % name)
    return out


def check(root="."):
    files = sorted(glob.glob(os.path.join(root, WORKFLOWS, "*.yml"))) + \
        sorted(glob.glob(os.path.join(root, WORKFLOWS, "*.yaml")))
    if not files:
        return ["no workflow files under %s" % os.path.join(root, WORKFLOWS)], 0
    problems = []
    for f in files:
        rel = os.path.relpath(f, root).replace(os.sep, "/")
        problems.extend(problems_in(io.open(f, encoding="utf-8", newline="").read(), rel))
    return problems, len(files)


BAD_NEWLINE = ("      - name: a\n        run: |\n"
               "          python3 x.py --check`n          # a comment\n")
BAD_TAB = "      - name: a\n        run: |\n\t          python3 x.py\n"
BAD_ESCAPE = "      - name: a\n        run: |\n          python3 x.py\n         pip install y\n"
GOOD_QUOTED = ("      - name: a\n        run: |\n          # quoted `like this` in a comment\n"
               "            echo \"\\`${X}\\`\"\n")


def selftest():
    cases = []

    def ok(label, cond):
        cases.append((label, bool(cond)))

    ok("a literal backtick on an executed line is refused, and the line number is named",
       any(":3:" in p and "backtick" in p for p in problems_in(BAD_NEWLINE)))
    ok("the refuse names the column, so the reader can look at that character",
       any("column" in p for p in problems_in(BAD_NEWLINE)))
    ok("the refuse says why: the shell runs what is inside it as a command",
       any("second program" in p for p in problems_in(BAD_NEWLINE)))
    ok("a backtick in a comment is not refused: bash never reads a comment",
       problems_in(GOOD_QUOTED) == [])
    ok("an escaped backtick is not refused: bash reads it as a literal character",
       problems_in("      - name: a\n        run: |\n          echo \"\\`x\\`\"\n") == [])
    ok("a tab is refused", any("a tab" in p for p in problems_in(BAD_TAB)))
    ok("a line that ends the block early is refused, and the two indentations are named",
       any("outside the command" in p and "9 spaces" in p and "10" in p
           for p in problems_in(BAD_ESCAPE)))
    ok("a comment deeper than the block is not refused on indentation alone",
       problems_in("        run: |\n          # fine\n            python3 x.py\n") == [])
    ok("an empty `run: |` is refused",
       any("no commands under it" in p
           for p in problems_in("        run: |\n\n      - name: b\n")))
    ok("a missing final newline is refused",
       any("no newline" in p for p in problems_in("        run: |\n          x")))
    ok("CRLF is refused",
       any("CRLF" in p for p in problems_in("        run: |\r\n          x\r\n")))
    ok("the real workflow files in this tree are clean", check(".")[0] == [])
    ok("a directory with no workflows says so instead of passing",
       any("no workflow files" in p for p in check(os.path.join(os.path.dirname(__file__), "..",
                                                               "trust"))[0]))

    bad = [c for c in cases if not c[1]]
    for label, good in cases:
        print(("ok   " if good else "FAIL ") + label)
    print("%d/%d" % (len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def main(argv):
    if "--selftest" in argv:
        return selftest()
    root = "."
    for a in argv[1:]:
        if not a.startswith("--"):
            root = a
    problems, n = check(root)
    for p in problems:
        print("REFUSED " + p)
    if problems:
        print("%d workflow file(s) read, %d refused" % (n, len(problems)))
        return 1
    print("%d workflow file(s) read, no line that runs a second program, no block that ends "
          "early, 0 refused" % n)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))