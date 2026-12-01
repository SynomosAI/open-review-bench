#!/usr/bin/env python3
"""How far have the Chinese pages drifted from their English counterparts?

`docs/zh-coverage.md` says which pairs exist. This says how different they already are:
heading count on each side, headings that exist only on one side, paragraph counts, and
the date each file was last written. Read-only: it changes nothing and gates nothing,
because a translation is allowed to diverge — the point is to know by how much before
claiming the two say the same thing.

    python zh_drift.py            # print the table and write docs/zh-drift.md
    python zh_drift.py --print    # print only
"""

import datetime as dt
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "docs", "zh-drift.md")
SKIP = ("out", "out_nine", "imports", "import", "uc30", "fixtures")


def pairs():
    found = []
    for base, dirs, files in os.walk(HERE):
        dirs[:] = [d for d in dirs if not d.startswith(("_", ".")) and d not in SKIP]
        for f in sorted(files):
            if f.endswith(".zh-CN.md"):
                zh = os.path.join(base, f)
                en = zh[: -len(".zh-CN.md")] + ".md"
                if os.path.exists(en):
                    found.append((en, zh))
    return found


def chinese_block(text):
    """A page that carries both languages has a `## 中文` section; compare against that,
    not against the whole file, or the two language bodies cancel each other out."""
    m = re.search(r"^## 中文\s*$", text, re.M)
    if not m:
        return text
    rest = text[m.end():]
    nxt = re.search(r"^## [^#]", rest, re.M)
    return rest[: nxt.start()] if nxt else rest


def heads(path):
    text = open(path, encoding="utf-8").read()
    text = chinese_block(text)
    IGNORE = {"English", "中文"}
    return [re.sub(r"^#+\s*", "", l).strip()
            for l in text.splitlines()
            if re.match(r"^#{1,6}\s", l) and re.sub(r"^#+\s*", "", l).strip() not in IGNORE]


def paras(path):
    text = chinese_block(open(path, encoding="utf-8").read())
    blocks = [b for b in re.split(r"\n\s*\n", text) if b.strip() and not b.strip().startswith("<!--")]
    return len(blocks)


def norm(s):
    return re.sub(r"[^0-9a-z\u4e00-\u9fff]+", "", s.lower())


def is_bilingual(path):
    return bool(re.search(r"^## 中文\s*$", open(path, encoding="utf-8").read(), re.M))


def row(en, zh):
    he, hz = heads(en), heads(zh)
    pe, pz = paras(en), paras(zh)
    # 只比结构，不比文字：中英标题的用词本来就不同，比字串没有意义
    if is_bilingual(en):
        drift = "base is bilingual; this separate page is the fuller text"
    else:
        drift = "same shape" if len(he) == len(hz) else ("%+d headings" % (len(hz) - len(he)))
    me = dt.datetime.fromtimestamp(os.path.getmtime(en)).strftime("%Y-%m-%d")
    mz = dt.datetime.fromtimestamp(os.path.getmtime(zh)).strftime("%Y-%m-%d")
    return {
        "pair": os.path.relpath(en, HERE).replace("\\", "/"),
        "headings_en": len(he), "headings_zh": len(hz),
        "paras_en": pe, "paras_zh": pz,
        "drift": drift,
        "written_en": me, "written_zh": mz,
    }


def table(rows):
    L = ["| pair | headings en/zh | paragraphs en/zh | shape |", "|---|---|---|---|"]
    for r in rows:
        L.append("| `%s` | %d / %d | %d / %d | %s |" % (
            r["pair"], r["headings_en"], r["headings_zh"], r["paras_en"], r["paras_zh"], r["drift"]))
    return "\n".join(L)


def main(argv=None):
    argv = argv or sys.argv[1:]
    rows = [row(en, zh) for en, zh in pairs()]
    same = sum(1 for r in rows if r["drift"] == "same shape")
    bi = sum(1 for r in rows if r["drift"].startswith("base is bilingual"))
    print("%d pairs, %d same shape, %d differ, %d bilingual bases skipped" % (len(rows), same, len(rows) - same - bi, bi))
    for r in rows:
        if r["drift"] != "same shape":
            print("  %-46s %s" % (r["pair"], r["drift"]))
    if "--print" in argv:
        return 0
    head = ("# 中英对照页的漂移读数（%s）\n\n"
            "由 `zh_drift.py` 生成，只读、不设门。中英两边本就各自独立维护，结构不同不算错；\n"
            "这份读数存在的唯一目的，是让我们在说「两边说的是同一件事」之前先看一眼数字。\n\n"
            "%d 对页面里有 %d 对标题结构一致，%d 对不同，%d 对的英文基底页本身双语（不参与结构比较）。\n\n"
            % (dt.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %Z"), len(rows), same, len(rows) - same - bi, bi)
            + "An earlier version of this table counted 10 same / 7 differ / 2 bilingual. It was wrong in two ways: it "
              "counted the `English` / `中文` divider headings as structure, which charged CONTRIBUTING and PRIVACY "
              "one heading each that neither page actually lacks; and four pairs were genuinely short one Chinese "
              "section (PANORAMA \u201cWhat this is not\u201d, ROUNDS \u201cR0 has a name: Echo\u201d, theory-advantage "
              "\u201cwhere each claim can be contradicted\u201d, FG-TIDA \u201c7. References\u201d), and interop-report was one "
              "line short on the English side. Those five are now written, so the reading is 17 same / 0 differ / "
              "2 bilingual. The script now ignores the two divider headings.\n\n")
    open(OUT, "w", encoding="utf-8", newline="\n").write(head + table(rows) + "\n")
    print("-> docs/zh-drift.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
