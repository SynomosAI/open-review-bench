#!/usr/bin/env python3
"""Declare the outward surface, so "all of it" stops being a word and becomes a list.

The repository makes claims to strangers in exactly three ways: pages they read,
URLs those pages point at, and commands the front page tells them to type.
`outward/surfaces.json` is the declared set of these; this script derives the same
set from the repository and refuses to pass when the two differ.

    python outward_check.py            # derive, write outward/surfaces.json
    python outward_check.py --check    # derive, compare, fail on any drift
    python outward_check.py --selftest # the checks themselves must be able to fail

Exit codes: 0 ok, 2 the declaration and the repository disagree.
"""

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "outward", "surfaces.json")
DOC = os.path.join(HERE, "docs", "outward.md")
SKIP_DIRS = ("_remote", "_acc", "_local", "out", "out_nine", "imports", "import",
             "uc30", "fixtures", "schemas", "records", "ats", ".git", ".github")
URL_RE = re.compile(r"https?://[^\s<>)\]\|`\"']+")
CMD_RE = re.compile(r"python3? ([a-z0-9_./-]+\.py)((?: [^\n`|]*)?)")

# What this page declared until 2026-12-08, kept as a named constant rather than a sentence:
# the correction is about a specific number that moved, and a correction that has been edited
# into its own new number is not a correction any more.
DECLARED_COMMANDS_UNTIL_20261208 = 140

ROWS = os.path.join(HERE, "competitors", "rows.json")


def neighbours():
    """What the page can and cannot say about the works it measures.

    The count comes from the ledger, not from a sentence: a page that says "we read twenty-nine
    works" while the file holds thirty is the kind of number this repository refuses to type by
    hand. `verified_by` is read the same way, because the one thing this page must never do is
    let a self-reading pass for a reading by somebody else.
    """
    try:
        with open(ROWS, encoding="utf-8") as fh:
            data = json.load(fh)
        rows = data["rows"] if isinstance(data, dict) else data
    except (OSError, ValueError, KeyError, TypeError):
        return None
    total = len(rows)
    other = sum(1 for r in rows if str(r.get("verified_by", "us")) != "us")
    by_layer = {}
    for r in rows:
        by_layer[r.get("layer", "unclassified")] = by_layer.get(r.get("layer", "unclassified"), 0) + 1
    layers = sorted(by_layer.items(), key=lambda kv: (-kv[1], kv[0]))
    layer_text = ", ".join("%d %s" % (n, name) for name, n in layers)
    if other == 0:
        verdict = (
            "Every one of those rows carries `verified_by: us`. That is the whole of what it means:\n"
            "we fetched the document and read it ourselves. It does not mean a second reader agreed,\n"
            "and this page will not say it does - `competitors/check.py` refuses any other value,\n"
            "because a stranger's reading is the one thing an author cannot supply.\n\n"
            "So the honest number to put beside the neighbours is **0 of %d read by anyone but us**.\n"
            "A comparison where both sides were measured by the same person is a comparison of our\n"
            "reading against our reading; it can be consistent, and it cannot be independent. Until\n"
            "somebody outside does the reading, every claim that this bench does better than these works is\n"
            "unsupported by construction, which is why none is made here.\n" % total
        )
    else:
        verdict = (
            "**%d of %d rows name a reader other than us**, and each names who. The others are ours\n"
            "alone. The same rule applies to both numbers: a row is only as good as the reading\n"
            "behind it, and a reading is only independent if somebody independent did it.\n"
            % (other, total)
        )
    return ("## The neighbours\n\n"
            "`competitors/rows.json` holds **%d works** measured at the same scale as this bench: %s.\n"
            "Each row names what it specifies, where we read it, and when.\n\n%s\n"
            % (total, layer_text, verdict))


def docs():
    for base, dirs, files in os.walk(HERE):
        dirs[:] = [d for d in dirs if not d.startswith("_") and d != ".git" and d not in SKIP_DIRS]
        for f in sorted(files):
            if f.endswith(".md"):
                yield os.path.join(base, f)


def render_doc(d):
    """The page is written from the same data the check verifies. It used to be typed by hand, and
    it said 54 pages while the surface was 62 - the page about the surface understated the surface."""
    urls = d["urls"]["by_domain"]
    rows = "\n".join("| %s | %d |" % (k, v) for k, v in sorted(urls.items(), key=lambda kv: -kv[1]))
    # The command count read 140 until 2026-12-08, when the rule changed: a command counts only
    # inside a code block. It has not read 140 since. A reader who saw that number is owed the
    # correction, not a smaller number arriving without one.
    correction = (
        "A correction, named rather than absorbed: on 2026-12-08 this page declared **%d commands**\n"
        "and it declares **%d** today. The gap is not %d commands that went away. It is %d sentences\n"
        "about commands that stopped being counted as commands, because a command now counts only\n"
        "where a reader can copy it. Nothing a stranger could type changed that day, and every page\n"
        "this repository published before that day is still there. What changed is the count, and a\n"
        "count that falls between two visits with nothing said between them is exactly the silence\n"
        "this page exists to break.\n\n"
        % (DECLARED_COMMANDS_UNTIL_20261208, d["commands"]["count"],
           DECLARED_COMMANDS_UNTIL_20261208 - d["commands"]["count"],
           DECLARED_COMMANDS_UNTIL_20261208 - d["commands"]["count"])
    )
    return (
        "# The outward surface, as a list\n\n"
        "`outward/surfaces.json` is the declared set of everything this repository shows a stranger:\n"
        "the pages they read, the URLs those pages point at, and the commands the front page tells them\n"
        "to type. A command counts only inside a code block, where a reader can copy it; a command\n"
        "quoted inside a sentence is prose about a command, and counting it moved this surface once\n"
        "without anything a stranger could type changing. Neither the file nor this page is\n"
        "maintained by hand - `python outward_check.py` derives both from the repository, and `--check`\n"
        "fails when they differ.\n\n"
        "%s"
        "Today the declaration is **%d pages, %d URLs, %d commands**. Counts by domain:\n\n"
        "| domain | URLs |\n|---|---|\n%s\n\n"
        "The `translate.goog` entries are the machine-translation entry points listed on each\n"
        "`.zh-CN` page; they are links we publish, not claims we make.\n\n"
        "## What this buys, and what it does not\n\n"
        "It buys a way to be wrong out loud: `python outward_check.py --check` is a CI step, so\n"
        "\"we cover all of it\" can be checked instead of asserted.\n\n"
        "It does **not** buy coverage. A probe receipt records what was fetched and when; it expires,\n"
        "and an expired receipt is not a live link. It also does not say the pages are worth reading.\n\n"
        "One more thing it does not buy, learned the hard way: a probe that never finishes. On\n"
        "2026-12-07 a one-minute probe of the surface ran for over an hour and wrote nothing, because\n"
        "`timeout=` bounds a socket and not a name lookup, so one resolver that never answered held the\n"
        "whole run. The receipt left on disk was the previous day's, and the surface looked green while\n"
        "being older than two citations that had just been added to it. Every URL now carries a\n"
        "wall-clock budget of its own; a lookup that misses it is recorded as `unreachable_this_run`\n"
        "with the reason, so the receipt is always complete about what was asked and honest about what\n"
        "was not answered.\n\n"
        "%s"
        "This page is generated. Editing it by hand fails the check on the next run.\n"
        % (correction, d["pages"]["count"], d["urls"]["count"], d["commands"]["count"], rows,
           neighbours() or "")
    )


FENCE_RE = re.compile(r"^\s*```", re.M)


def fenced(text):
    """The spans of a page that sit inside a code block, where a reader can copy a command."""
    spans, inside, start = [], False, 0
    for m in FENCE_RE.finditer(text):
        if not inside:
            inside, start = True, m.end()
        else:
            inside = False
            spans.append((start, m.start()))
    return spans


def commands_in(text):
    """The commands a page gives a reader, counted only inside a code block.

    A command quoted inside a sentence is prose about a command, not a command anyone can run. The
    difference is not academic: on 2026-12-08 a closed backlog item removed one such sentence and
    the surface count fell by one while nothing a stranger could type had changed."""
    spans = fenced(text)
    out = []
    for m in CMD_RE.finditer(text):
        if not any(s <= m.start() < e for s, e in spans):
            continue
        script = m.group(1)
        if not os.path.exists(os.path.join(HERE, script)):
            continue  # a command a stranger cannot run is not a surface we have
        flags = " ".join(sorted(set(re.findall(r"--[a-z-]+", m.group(2) or ""))))
        out.append(script + (" " + flags if flags else ""))
    return out


def derive():
    urls, cmds, pages = {}, {}, []
    for p in docs():
        rel = os.path.relpath(p, HERE).replace("\\", "/")
        pages.append(rel)
        text = open(p, encoding="utf-8").read()
        for u in URL_RE.findall(text):
            u = u.rstrip(".,;:)")
            urls.setdefault(u, []).append(rel)
        for key in commands_in(text):
            cmds.setdefault(key, []).append(rel)
    return {
        "note": "Derived from the repository itself. A page, a URL, a command that a stranger is told to type. Nothing else is outward.",
        "pages": {"count": len(pages), "items": sorted(pages)},
        "urls": {"count": len(urls), "by_domain": _domains(urls), "items": {u: sorted(set(v)) for u, v in sorted(urls.items())}},
        "commands": {"count": len(cmds), "items": {c: sorted(set(v)) for c, v in sorted(cmds.items())}},
    }


def _domains(urls):
    out = {}
    for u in urls:
        d = re.sub(r"^https?://", "", u).split("/")[0]
        out[d] = out.get(d, 0) + 1
    return dict(sorted(out.items(), key=lambda kv: (-kv[1], kv[0])))


def compare(old, new):
    bad = []
    for k in ("pages", "urls", "commands"):
        if old.get(k, {}).get("count") != new[k]["count"]:
            bad.append("%s: declared %s, repository has %s" % (k, old.get(k, {}).get("count"), new[k]["count"]))
    oi, ni = old.get("urls", {}).get("items", {}), new["urls"]["items"]
    for u in sorted(set(ni) - set(oi)):
        bad.append("url not declared: " + u)
    for u in sorted(set(oi) - set(ni)):
        bad.append("url declared but gone: " + u)
    oc, nc = old.get("commands", {}).get("items", {}), new["commands"]["items"]
    for c in sorted(set(nc) - set(oc)):
        bad.append("command not declared: " + c)
    for c in sorted(set(oc) - set(nc)):
        bad.append("command declared but gone: " + c)
    return bad


def selftest():
    checks = []
    a = derive()
    checks.append(("derive finds pages", a["pages"]["count"] > 0))
    checks.append(("derive finds urls", a["urls"]["count"] > 0))
    checks.append(("derive finds commands", a["commands"]["count"] > 0))
    b = json.loads(json.dumps(a))
    b["urls"]["items"]["https://example.invalid/x"] = ["README.md"]
    b["urls"]["count"] = a["urls"]["count"] + 1
    checks.append(("an undeclared url is refused", any("not declared" in m for m in compare(a, b))))
    c = json.loads(json.dumps(a))
    del c["commands"]["items"][sorted(a["commands"]["items"])[0]]
    c["commands"]["count"] = a["commands"]["count"] - 1
    checks.append(("a vanished command is refused", any("declared but gone" in m for m in compare(a, c))))
    d = json.loads(json.dumps(a))
    d["pages"]["count"] = a["pages"]["count"] + 1
    checks.append(("a changed page count is refused", any(m.startswith("pages:") for m in compare(a, d))))
    prose = "changing it failed `python acceptance.py --check` immediately, quoting the hash"
    checks.append(("a command quoted in a sentence is not a surface", commands_in(prose) == []))
    block = "Run this:\n\n```\npython acceptance.py --check\n```\n\nand nothing else."
    checks.append(("a command in a code block is a surface",
                   commands_in(block) == ["acceptance.py --check"]))
    ok = all(v for _, v in checks)
    for name, v in checks:
        print("%s %s" % ("ok  " if v else "FAIL", name))
    return ok


def main(argv=None):
    argv = argv or sys.argv[1:]
    if "--selftest" in argv:
        return 0 if selftest() else 1
    new = derive()
    if "--check" in argv:
        if not os.path.exists(OUT):
            print("FAIL no declaration at outward/surfaces.json; run python outward_check.py")
            return 2
        old = json.load(open(OUT, encoding="utf-8"))
        bad = compare(old, new)
        if bad:
            print("FAIL the declaration no longer matches the repository (%d lines)" % len(bad))
            for m in bad[:20]:
                print("  " + m)
            return 2
        if open(DOC, encoding="utf-8").read() != render_doc(new):
            print("FAIL docs/outward.md no longer matches the derived surface")
            return 2
        print("declared surface matches: %d pages, %d urls, %d commands" % (
            new["pages"]["count"], new["urls"]["count"], new["commands"]["count"]))
        return 0
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(DOC, "w", encoding="utf-8", newline="\n").write(render_doc(new))
    json.dump(new, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("declared: %d pages, %d urls, %d commands -> outward/surfaces.json" % (
        new["pages"]["count"], new["urls"]["count"], new["commands"]["count"]))
    print("domains: " + ", ".join("%s=%d" % kv for kv in new["urls"]["by_domain"].items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
