#!/usr/bin/env python3
"""Core / operations seat: the seat that must speak when the skeleton changes or the bench runs.

Two seats are defined in ambassadors.json: `core` (骨架守) and `ops` (运转). This tool
produces their statement from facts, not from memory:

  - re-hash the core texts listed in core-lock.json and compare with the pinned values;
  - run the bench CI and read the check rows;
  - if a core text changed and no core-change record exists, the draft says so and
    refuses to read as normal - an unrecorded skeleton change is a fact, not a footnote.

A seat that has nobody in it still produces a draft; it carries the UNSIGNED stamp and
may not be sent. The point is that the fact is put on the table even when the signature
is missing.

Usage:
  python core_voice.py --core-lock ../核心锁定/core-lock.json --core-change-dir ../核心锁定/core-change --ci ci_result.json --out out
  python core_voice.py --selftest
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys

STAMP = "UNSIGNED-DRAFT / 未签草稿：座上无人，此稿不得外发"
NO_CHANGE_RECORD = "UNRECORDED-CORE-CHANGE / 骨架改动无记录"


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(65536), b""):
            h.update(b)
    return h.hexdigest()


def digest(obj):
    return "sha256:" + hashlib.sha256(
        json.dumps(obj, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def core_facts(core_lock_path, base_dir):
    lock = json.load(open(core_lock_path, encoding="utf-8"))
    files = lock.get("files") or lock
    changed, missing, same = [], [], []
    for name, want in (files.items() if isinstance(files, dict) else []):
        p = os.path.join(base_dir, name)
        if not os.path.exists(p):
            missing.append(name)
            continue
        got = sha(p)
        (same if got.startswith(str(want)[:16]) or got == want else changed).append(name)
    return {"changed": changed, "missing": missing, "unchanged": same, "total": len(files)}


def change_records(dirpath):
    if not dirpath or not os.path.isdir(dirpath):
        return []
    return [f for f in sorted(os.listdir(dirpath)) if f.endswith(".json")]


def ci_facts(ci_path):
    d = json.load(open(ci_path, encoding="utf-8"))
    rows = d.get("rows") or []
    red = [r["check"] for r in rows if not r.get("ok")]
    return {"green": d.get("green"), "checks": d.get("checks"), "red": red}


def draft(seat, core, ci, records):
    unrecorded = bool(core["changed"]) and not records
    body = {
        "seat": seat,
        "at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "verified_core": "核了 %d 份核心文本：未见改动 %s，有改动 %s，缺失 %s"
                        % (core["total"], core["unchanged"] or "无", core["changed"] or "无",
                           core["missing"] or "无"),
        "verified_ops": "CI %s 项，绿=%s，红项=%s" % (ci["checks"], ci["green"], ci["red"] or "无"),
        "core_change_records": len(records),
        "flag": NO_CHANGE_RECORD if unrecorded else None,
        "may_say": ("骨架未改动，或改动已有记录并落在 core-change/ 下" if not unrecorded
                    else "骨架变动存在但没有 core-change 记录，当前状态为未记录改动"),
        "may_not_say": "不得说'骨架稳定'或'改动已审'——这两句要人签",
        "signed": False,
    }
    body["digest"] = digest({k: v for k, v in body.items() if k != "digest"})
    return body


def render(b, outdir):
    L = ["# 骨架 / 运转 席位发声稿", "", "生成于 %s" % b["at"], "",
         "**%s**" % STAMP, ""]
    if b["flag"]:
        L += ["**%s**" % b["flag"], ""]
    L += ["- 我核到了（骨架）：%s" % b["verified_core"],
          "- 我核到了（运转）：%s" % b["verified_ops"],
          "- 核心改动记录：%d 份" % b["core_change_records"],
          "- 我能说的：%s" % b["may_say"],
          "- 我不能说的：%s" % b["may_not_say"],
          "- 稿件摘要：`%s`" % b["digest"], "",
          "## 为什么这一席必须存在", "",
          "骨架一改，所有依赖它的判决都跟着变。所以骨架改动必须有人当场面说，而不是等别人发现。",
          "运转同理：CI 红了没人说，等于没跑。两个席位的作用是**把事实念出来**，不是代替批准。"]
    p = os.path.join(outdir, "voice_core_ops.md")
    open(p, "w", encoding="utf-8").write("\n".join(L) + "\n")
    return p


def selftest():
    import tempfile
    tmp = tempfile.mkdtemp(prefix="corevoice_")
    a = os.path.join(tmp, "A.md"); open(a, "w").write("one")
    b = os.path.join(tmp, "B.md"); open(b, "w").write("two")
    lock = {"files": {"A.md": sha(a), "B.md": sha(b)}}
    lp = os.path.join(tmp, "core-lock.json"); json.dump(lock, open(lp, "w"))
    ci = {"green": True, "checks": 16, "rows": [{"check": "x", "ok": True}]}
    cp = os.path.join(tmp, "ci.json"); json.dump(ci, open(cp, "w"))

    f_ok = core_facts(lp, tmp)
    ok1 = f_ok["changed"] == [] and f_ok["total"] == 2

    open(b, "a").write("changed")
    f_ch = core_facts(lp, tmp)
    ok2 = f_ch["changed"] == ["B.md"]

    d_unrec = draft("core", f_ch, ci_facts(cp), [])
    ok3 = d_unrec["flag"] == NO_CHANGE_RECORD

    cd = os.path.join(tmp, "core-change"); os.makedirs(cd); open(os.path.join(cd, "001.json"), "w").write("{}")
    d_rec = draft("core", f_ch, ci_facts(cp), change_records(cd))
    ok4 = d_rec["flag"] is None
    return all([ok1, ok2, ok3, ok4]), (ok1, ok2, ok3, ok4)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--core-lock")
    ap.add_argument("--base", default=".")
    ap.add_argument("--core-change-dir")
    ap.add_argument("--ci")
    ap.add_argument("--out", default=".")
    ap.add_argument("--selftest", action="store_true")
    x = ap.parse_args(argv)
    if x.selftest:
        ok, d = selftest()
        print(json.dumps({"selftest": "ok" if ok else "FAILED", "cases": d}))
        return 0 if ok else 1
    if not (x.core_lock and x.ci):
        ap.error("--core-lock and --ci are required (or --selftest); this seat speaks from facts only")
    os.makedirs(x.out, exist_ok=True)
    core = core_facts(x.core_lock, x.base)
    ci = ci_facts(x.ci)
    recs = change_records(x.core_change_dir)
    b = draft("core+ops", core, ci, recs)
    p = render(b, x.out)
    print("draft -> %s" % p)
    print("changed=%s missing=%s flag=%s" % (core["changed"], core["missing"], b["flag"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
