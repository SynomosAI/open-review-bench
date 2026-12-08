"""Untrusted text must not reach a shell, and a workflow that can write must say why.

A workflow file is code that runs with a token. Two things in one are invisible when it works:

  * `${{ github.event.issue.title }}` written inside a `run:` block is substituted **before** bash
    parses the script, so a title containing `"; curl … | sh; #` is a command, not a string. GitHub's
    own hardening guide says so, and the safe shape — pass the value through `env:` and read `"$TITLE"`
    — looks slightly longer, which is why the short form keeps being written.
  * `permissions: contents: write` plus `git push` is a robot that commits to the branch nobody
    reviews. It can be the right answer. It has to be a written answer, on the file, where the next
    reader meets it.

  python workflows/audit.py --check
  python workflows/audit.py --selftest

`--check` refuses:

  * an expression that can carry a stranger's text, written inside a `run:` block;
  * `contents: write` with no `# write-reason: …` on the file;
  * a `git push` with no `# write-back: …` saying what it writes and how the census catches up;
  * `pull_request_target` in a file that also holds write permission — the pattern where a fork's
    code runs with the base repository's token.

The audit reads the workflow as text and tracks indentation, because there is no YAML parser in the
requirements and adding one to read four files would be a dependency bought to avoid a loop.
"""

import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WORKFLOWS = os.path.join(ROOT, ".github", "workflows")

# Expressions that can carry a value somebody outside this repository chose.
UNTRUSTED = ("github.event", "github.head_ref", "inputs.", "github.ref_name")


def files(folder=None):
    folder = folder or WORKFLOWS
    if not os.path.isdir(folder):
        return []
    return sorted(os.path.join(folder, f) for f in os.listdir(folder)
                  if f.endswith((".yml", ".yaml")))


def run_blocks(lines):
    """(first line number, indent, text) for every `run:` value in a workflow.

    A block scalar is the lines under `run: |` that are indented deeper than the `run:` key. An
    inline `run: cmd` is one line, and `cmd` is the whole value.
    """
    out = []
    i = 0
    while i < len(lines):
        line = lines[i]
        m = re.match(r"^(\s*)(?:-\s+)?run:(.*)$", line)
        if m:
            indent = line.find("run:")
            value = m.group(2).strip()
            if value in ("|", ">", "|-", ">-", "|+", ">+"):
                body = []
                j = i + 1
                while j < len(lines):
                    nxt = lines[j]
                    if nxt.strip() and (len(nxt) - len(nxt.lstrip())) <= indent:
                        break
                    body.append(nxt)
                    j += 1
                out.append((i + 1, indent, "\n".join(body)))
                i = j
                continue
            if value:
                out.append((i + 1, indent, value))
        i += 1
    return out


def expressions(text):
    """Every `${{ … }}` body in a string, stripped."""
    out = []
    start = 0
    while True:
        a = text.find("${{", start)
        if a < 0:
            return out
        b = text.find("}}", a)
        if b < 0:
            return out
        out.append(text[a + 3:b].strip())
        start = b + 2


def problems(folder=None):
    out = []
    for path in files(folder):
        name = os.path.basename(path)
        text = open(path, encoding="utf-8").read()
        lines = text.splitlines()
        lowered = [l.lower() for l in lines]

        for lineno, _indent, body in run_blocks(lines):
            for expr in expressions(body):
                hit = [u for u in UNTRUSTED if u in expr]
                if hit:
                    out.append("%s:%d: `${{ %s }}` is substituted into a run block before the shell "
                               "sees it, so a value chosen outside this repository becomes part of the "
                               "script; pass it through env: and read it quoted"
                               % (name, lineno, expr))

        has_write = any("contents: write" in l for l in lowered)
        if has_write and "# write-reason:" not in text:
            out.append("%s: asks for contents: write with no `# write-reason:` line saying what the "
                       "token is for" % name)

        pushes = [i + 1 for i, l in enumerate(lines)
                  if l.strip().startswith("git push") or l.strip() == "git push"]
        if pushes and "# write-back:" not in text:
            out.append("%s:%d: pushes to the repository with no `# write-back:` line saying what the "
                       "push changes and how the census catches up with it"
                       % (name, pushes[0]))

        on_prt = any(l.strip().startswith("pull_request_target") for l in lines)
        if on_prt and has_write:
            out.append("%s: pull_request_target in a file that also holds contents: write — a fork's "
                       "code would run with this repository's token" % name)
    return out


def selftest():
    import shutil
    import tempfile
    checks = []

    def case(name, text, expect):
        d = tempfile.mkdtemp()
        try:
            with open(os.path.join(d, "w.yml"), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
            got = problems(d)
            ok = (got == []) if expect is None else any(expect in p for p in got)
            checks.append((name, ok, got))
        finally:
            shutil.rmtree(d, ignore_errors=True)

    case("a title pasted into a run block is refused",
         "jobs:\n  a:\n    steps:\n      - run: |\n          echo \"${{ github.event.issue.title }}\"\n",
         "substituted into a run block")
    case("the same value through env: is allowed",
         "jobs:\n  a:\n    steps:\n      - env:\n          TITLE: ${{ github.event.issue.title }}\n"
         "        run: |\n          echo \"$TITLE\"\n",
         None)
    case("an inline run block is read too",
         "jobs:\n  a:\n    steps:\n      - run: echo ${{ github.head_ref }}\n",
         "substituted into a run block")
    case("write permission with no reason is refused",
         "permissions:\n  contents: write\n",
         "no `# write-reason:`")
    case("write permission with a reason is allowed",
         "# write-reason: the issue recorder appends one line and nothing else\n"
         "permissions:\n  contents: write\n",
         None)
    case("a push with no write-back note is refused",
         "permissions:\n  contents: write\n# write-reason: x\njobs:\n  a:\n    steps:\n"
         "      - run: |\n          git push\n",
         "no `# write-back:`")
    case("a push with a write-back note is allowed",
         "# write-reason: x\n# write-back: one line in REPORTS.md; the next census covers it\n"
         "permissions:\n  contents: write\njobs:\n  a:\n    steps:\n      - run: |\n          git push\n",
         None)
    case("pull_request_target with write is refused",
         "on:\n  pull_request_target:\n# write-reason: x\npermissions:\n  contents: write\n",
         "pull_request_target")
    for name, ok, got in checks:
        print("  %s %s%s" % ("ok  " if ok else "FAIL", name,
                             "" if ok else "  -- %r" % (got,)))
    print("workflow self-test %d/%d" % (sum(1 for _n, ok, _g in checks if ok), len(checks)))
    return 0 if all(ok for _n, ok, _g in checks) else 1


def main(argv):
    if "--selftest" in argv:
        return selftest()
    folder = None
    if "--dir" in argv:
        folder = argv[argv.index("--dir") + 1]
    bad = problems(folder)
    if "--check" in argv or not argv:
        for p in bad:
            print("  BROKEN " + p)
        print("%d workflow(s) read; %d problem(s)" % (len(files(folder)), len(bad)))
        return 1 if bad else 0
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))