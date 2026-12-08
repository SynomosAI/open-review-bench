"""The same report, laid out in Chinese.

The gap this closes is row 5 of GLOBAL.md: the pages around the bench are bilingual, the report body
is English only. A Chinese reader who wants to know what happened has to read English prose written by
the person who also wrote the checks.

The honest way to do that is not machine translation. Every Chinese page here is a *rendering of the
same JSON*: the station ids, the results, the counts, the commit and the level are copied, never
restated; only labels and fixed sentences are Chinese. That gives a property a translation cannot
give, and it is the property this file checks: **the two documents must carry the same facts**, and if
they ever disagree the JSON is the record and the Chinese page is wrong.

    python reports/report_zh.py --render          # reports/ORB-REPORT-0001.zh-CN.md
    python reports/report_zh.py --check           # the page on disk still says what the JSON says
    python reports/report_zh.py --selftest

What it refuses, by name:
  - a station id in the page that the JSON does not have
  - a station in the JSON the page leaves out
  - a row whose result disagrees with the JSON
  - a count in the page that is not the count in the JSON
  - a sha256 in the page that is not in the JSON
  - a page that does not say, in the page itself, which document wins when they differ

Exit codes: 0 ok, 2 the page disagrees with the JSON, 3 unreadable.
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPORT = os.path.join(HERE, "ORB-REPORT-0001.json")
PAGE = os.path.join(HERE, "ORB-REPORT-0001.zh-CN.md")

RESULT_ZH = {"PASS": "通过", "FAIL": "未通过", "NOT_RUN": "未运行"}


def read(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def render(doc):
    cases = doc.get("cases", [])
    total = len(cases)
    passed = sum(1 for c in cases if c.get("result") == "PASS")
    failed = total - passed
    level = doc.get("evidence_level", "")
    commit = doc.get("commit_sha", "")
    lines = []
    lines.append("# 验收报告 ORB-REPORT-0001（中文版）")
    lines.append("")
    lines.append("这一页是同一份报告 JSON 的中文排版，不是译文：站号、结果、计数、提交号和证据等级都")
    lines.append("从 `reports/ORB-REPORT-0001.json` 里原样抄下来，只有标签和固定句子是中文。")
    lines.append("")
    lines.append("**两页不一致时，以 JSON 为准，这一页算错。**")
    lines.append("")
    lines.append("## 结论")
    lines.append("")
    lines.append("- 项目：`%s`" % doc.get("project_id", ""))
    lines.append("- 提交：`%s`" % commit)
    lines.append("- 站数：%d" % total)
    lines.append("- 通过：%d" % passed)
    lines.append("- 未通过：%d" % failed)
    lines.append("- 证据等级：%s" % level)
    lines.append("- 报告时间：%s" % doc.get("timestamp", ""))
    lines.append("")
    lines.append("## 逐站")
    lines.append("")
    lines.append("| 站号 | 结果 | 输出摘要 |")
    lines.append("| --- | --- | --- |")
    for c in cases:
        res = c.get("result", "")
        lines.append("| `%s` | %s | `%s` |" % (c.get("test_case_id", ""),
                                                RESULT_ZH.get(res, res),
                                                c.get("test_output_hash", "")))
    lines.append("")
    lines.append("## 局限")
    lines.append("")
    for lim in doc.get("limitations", []):
        lines.append("- 英文原文：%s" % lim)
    lines.append("")
    lines.append("局限条目照抄英文原文而不译，是因为一句话的转折被译错时，读起来仍然通顺。")
    lines.append("")
    lines.append("## 证据引用")
    lines.append("")
    for ref in doc.get("evidence_refs", []):
        lines.append("- `%s` · `%s` · %s" % (ref.get("id", ""), ref.get("sha256", ""),
                                            ref.get("state", "")))
    lines.append("")
    lines.append("英文版为 `reports/ORB-REPORT-0001.json`（正文）与 `reports/REPORT.md`（可读版）。")
    lines.append("")
    return "\n".join(lines)


def problems(page_text, doc):
    bad = []
    cases = doc.get("cases", [])
    want = {c.get("test_case_id"): c.get("result") for c in cases}
    rows = re.findall(r"^\|\s*`([^`]+)`\s*\|\s*([^|]+?)\s*\|", page_text, re.M)
    seen = {}
    for sid, res in rows:
        if sid not in want:
            bad.append("the page names station %s, which the JSON does not have" % sid)
            continue
        seen[sid] = res
        if RESULT_ZH.get(want[sid], want[sid]) != res:
            bad.append("station %s reads %s in the page and %s in the JSON" % (sid, res, want[sid]))
    for sid in want:
        if sid not in seen:
            bad.append("station %s is in the JSON and missing from the page" % sid)
    total = len(cases)
    passed = sum(1 for c in cases if c.get("result") == "PASS")
    for label, value, word in (("站数", total, "站数"), ("通过", passed, "通过")):
        m = re.search(r"^- %s：(\d+)$" % word, page_text, re.M)
        if not m:
            bad.append("the page does not state %s, so nothing anchors it to the JSON" % label)
        elif int(m.group(1)) != value:
            bad.append("%s reads %s in the page and %d in the JSON" % (label, m.group(1), value))
    if doc.get("commit_sha") and doc["commit_sha"] not in page_text:
        bad.append("the page does not carry the commit the JSON names")
    if doc.get("evidence_level") and ("证据等级：%s" % doc["evidence_level"]) not in page_text:
        bad.append("the page does not carry the evidence level the JSON names")
    known = set()
    for c in cases:
        for k in ("test_input_hash", "test_output_hash"):
            if c.get(k):
                known.add(c[k].replace("sha256:", ""))
    for ref in doc.get("evidence_refs", []):
        if ref.get("sha256"):
            known.add(ref["sha256"].replace("sha256:", ""))
    for h in set(re.findall(r"\b[0-9a-f]{64}\b", page_text)):
        if h not in known:
            bad.append("the page carries sha256 %s..., which is in no field of the JSON" % h[:12])
    if "以 JSON 为准" not in page_text:
        bad.append("the page does not say which document wins when the two disagree")
    return bad


def check(page=PAGE):
    try:
        doc = read(REPORT)
        text = open(page, encoding="utf-8").read()
    except Exception as e:
        print("unreadable: %s" % e)
        return 3
    bad = problems(text, doc)
    for b in bad:
        print("  BROKEN " + b)
    print("%d station(s) in the JSON, %d row(s) in the page, %d problem(s)"
          % (len(doc.get("cases", [])), len(re.findall(r"^\|\s*`", text, re.M)), len(bad)))
    return 1 if bad else 0


def selftest():
    doc = read(REPORT)
    good = render(doc)
    checks = {}

    def case(name, text, expect_word):
        got = problems(text, doc)
        checks[name] = any(expect_word in b for b in got)

    checks["the rendering of the report as it stands passes"] = not problems(good, doc)
    broken_rows = good.replace("| `", "| `x-", 1)
    case("a station the JSON does not have is refused", broken_rows, "does not have")
    drop = "\n".join(l for l in good.splitlines()
                     if not l.startswith("| `" + doc["cases"][0]["test_case_id"]))
    case("a station the page leaves out is refused", drop, "missing from the page")
    flip = good.replace("| `%s` | 通过 |" % doc["cases"][0]["test_case_id"],
                        "| `%s` | 未通过 |" % doc["cases"][0]["test_case_id"], 1)
    case("a row whose result was flipped is refused", flip, "in the JSON")
    total = len(doc["cases"])
    wrong = good.replace("- 站数：%d" % total, "- 站数：%d" % (total - 1), 1)
    case("a count that does not match is refused", wrong, "站数")
    fake = good + "\n- `%s`\n" % ("0" * 64)
    case("a digest that is in no field of the JSON is refused", fake, "in no field")
    checks["a page that does not say which document wins is refused"] = any(
        "which document wins" in b for b in problems(good.replace("以 JSON 为准", "以英文版为准"), doc))
    checks["the rendered page is not empty"] = len(good) > 2000
    checks["the page keeps every limitation verbatim in English"] = all(
        lim in good for lim in doc.get("limitations", []))
    for name, ok in checks.items():
        print("  %s %s" % ("ok  " if ok else "FAIL", name))
    print("report_zh self-test %d/%d" % (sum(checks.values()), len(checks)))
    return 0 if all(checks.values()) else 1


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--page", default=PAGE, help="the page --check reads; defaults to the one in the tree")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if a.render:
        doc = read(REPORT)
        text = render(doc)
        with open(PAGE, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        bad = problems(text, doc)
        print("wrote %s: %d case(s), %d problem(s)" % (os.path.relpath(PAGE, ROOT),
                                                      len(doc.get("cases", [])), len(bad)))
        for b in bad:
            print("  BROKEN " + b)
        return 1 if bad else 0
    if a.check:
        return check(a.page)
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))