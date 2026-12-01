#!/usr/bin/env python3
"""Seat voice: nine-voice ambassadors auto-review their own domain and speak facts only.

A seat is one of the nine named AI ambassadors (medxpert-voice-kb / 九声矩阵). The seat may:
  - read every record about its subjects;
  - run the read-only checks in its domain (core-lock hash, CI column, witness count);
  - print a statement whose every sentence is a fact it just computed.

The seat never: approves, witnesses as a human, changes an expectation, signs for the holder,
counts itself as a third party. Those are human acts (voice_rules.never).

Statements carry two stamps: AI-AMBASSADOR（非人类发言人）and PASSPORT-PENDING（护照待签发）.
The human counter-sign line stays blank until the holder signs by hand.

Usage:
  python seat_voice.py --ambassadors ambassadors.json --records records.jsonl --out out
  python seat_voice.py --out out --core-lock core-lock.json --core-change <dir> --ci ci.json
  python seat_voice.py --selftest
"""
import argparse
import datetime as dt
import json
import os
import sys

STALE_DAYS = 30
REQUIRED = ["run", "coverage", "issue", "fix", "witness", "approval"]
STAMP_AI = "AI-AMBASSADOR（非人类发言人）"


def now():
    return dt.datetime.now().astimezone()


def load_records(path):
    out = []
    for line in open(path, encoding="utf-8"):
        if line.strip():
            out.append(json.loads(line))
    return out


def group(recs):
    g = {}
    for r in recs:
        g.setdefault(r["subject"], []).append(r)
    for k in g:
        g[k].sort(key=lambda x: x["at"])
    return g


def days_since(s, ref=None):
    ref = ref or now()
    at = dt.datetime.fromisoformat(s)
    if at.tzinfo is None:
        at = at.replace(tzinfo=ref.tzinfo)
    return (ref - at).days


def assess(subject, rs, ref=None):
    have = {r["kind"] for r in rs}
    missing = [k for k in REQUIRED if k not in have]
    # AI witness never counts: only actor_kind == third-party AND human
    third = [r for r in rs if r.get("kind") == "witness"
             and r.get("actor_kind") == "third-party"
             and r.get("actor_is_human") is True
             and r.get("status") == "confirmed"]
    ai_witness = [r for r in rs if r.get("kind") == "witness" and r.get("actor_kind") == "ai"]
    drafts = [r["kind"] for r in rs if r.get("status") == "draft"]
    last_at = max(r["at"] for r in rs)
    age = days_since(last_at, ref)
    return {"subject": subject, "records": len(rs), "missing": missing,
            "third_party_witnesses": len(third), "ai_witnesses_ignored": len(ai_witness),
            "drafts_never_submitted": drafts, "last_record": last_at,
            "days_idle": age, "stale": age > STALE_DAYS,
            "ready": not missing and bool(third)}


def queue_for(amb, grouped, ref=None):
    items = []
    for s in amb["subjects"]:
        rs = grouped.get(s)
        if not rs:
            items.append(dict(subject=s, priority=1, kind="no-record",
                              what="本域该对象一条记录都没有",
                              only_human="决定它该不该存在，再要求有人去跑一次"))
            continue
        a = assess(s, rs, ref)
        if a["missing"]:
            items.append(dict(subject=s, priority=2, kind="not-ready",
                              what="缺：" + "、".join(a["missing"]),
                              only_human="补齐或明确拒绝；见证与批准机器造不出来"))
        if a["drafts_never_submitted"]:
            items.append(dict(subject=s, priority=2, kind="draft",
                              what="草稿未提交：" + "、".join(a["drafts_never_submitted"]),
                              only_human="决定发不发，或写清为什么还是草稿"))
        if a["stale"]:
            items.append(dict(subject=s, priority=3, kind="stale",
                              what="%d 天无记录" % a["days_idle"],
                              only_human="确认状态是否仍是旧记录说的那样"))
        items.append(dict(subject=s, priority=4, kind="reviewable",
                          what="可读且可批" if a["ready"] else "可读，但还不能批",
                          only_human="读一遍，并记录你真查了什么"))
    seen, out = set(), []
    for it in sorted(items, key=lambda x: x["priority"]):
        key = (it["subject"], it["kind"])
        if key not in seen:
            seen.add(key)
            out.append(it)
    return out


def core_block(core_lock_path, core_change_dir, base_dir=None):
    """Read the lock and re-hash, read-only. Returns facts, never a judgement."""
    if not core_lock_path or not os.path.exists(core_lock_path):
        return {"available": False, "reason": "本机没有 core-lock.json，本席不据此说任何话"}
    lock = json.load(open(core_lock_path, encoding="utf-8"))
    files = lock.get("locked") or lock.get("files") or {}
    repo_hint = {"SPEC.md": "lgd-theory", "THREE-LAWS.md": "lgd-theory",
                 "COMPLIANCE.md": "lgd-theory", "INVARIANTS.md": os.path.dirname(core_lock_path)}
    rows = []
    for name, want in files.items():
        cand = []
        if base_dir:
            cand.append(os.path.join(base_dir, name))
        if repo_hint.get(name) and os.path.isdir(repo_hint[name]):
            cand.append(os.path.join(repo_hint[name], name))
        p = next((c for c in cand if os.path.exists(c)), None)
        if not p:
            rows.append({"file": name, "status": "path-not-found", "pinned": want})
            continue
        import hashlib
        h = "sha256:" + hashlib.sha256(open(p, "rb").read()).hexdigest()
        rows.append({"file": name, "status": "same" if h == want else "drift",
                     "pinned": want, "now": h, "path": p})
    recs = []
    if core_change_dir and os.path.isdir(core_change_dir):
        recs = sorted(f for f in os.listdir(core_change_dir) if f.endswith(".json"))
    drift = [r for r in rows if r["status"] == "drift"]
    notfound = [r["file"] for r in rows if r["status"] == "path-not-found"]
    return {"available": True, "files": len(rows), "rows": rows, "notfound": notfound,
            "drift": [r["file"] for r in drift], "core_change_records": len(recs)}


def ci_block(ci_json_path):
    if not ci_json_path or not os.path.exists(ci_json_path):
        return {"available": False}
    d = json.load(open(ci_json_path, encoding="utf-8"))
    rows = d.get("checks") or d.get("rows") or []
    red = [r.get("id") or r.get("name") for r in rows if not (r.get("ok") is True)]
    return {"available": True, "total": len(rows), "green": len(rows) - len(red),
            "red": red, "run_at": d.get("at") or d.get("run_at")}


def banned_hits(text, phrases):
    return [p for p in phrases if p in text]


def render(amb, q, facts, rules, outdir):
    stamp = [STAMP_AI]
    if "待签发" in amb.get("passport", ""):
        stamp.append("PASSPORT-PENDING（护照待签发：本席只发声，不代表持有人签核）")
    L = []
    L.append("# %s 发声稿 · %s" % (amb["name"], amb["domain"]))
    L.append("")
    L.append("> " + " ｜ ".join(stamp))
    L.append("> 席位 %s ｜ slug `%s` ｜ 主理论：%s ｜ 护照：%s" % (
        amb["id"], amb["slug"], amb.get("theory", "-"), amb.get("passport", "-")))
    if amb.get("co_voice"):
        L.append("> 复声：%s" % amb["co_voice"])
    L.append("")
    L.append("## 一、本席今天查到了什么（每句都是刚算出来的）")
    L.append("")
    L.append("- 生成于 %s；本域对象 %d 个，待办 %d 条。" % (now().isoformat(timespec="seconds"),
                                                    len(amb["subjects"]), len(q)))
    for s, f in facts.items():
        if f.get("kind") == "records":
            L.append("- `%s`：%d 条记录，最近一条 %s（%d 天前）；缺 %s；第三方人类见证 %d 位；"
                     "AI 见证 %d 条已按规则不计。" % (
                         s, f["records"], f["last_record"], f["days_idle"],
                         "、".join(f["missing"]) or "无", f["third_party_witnesses"],
                         f["ai_witnesses_ignored"]))
            if f["drafts_never_submitted"]:
                L.append("  - 仍是草稿：%s。" % "、".join(f["drafts_never_submitted"]))
    cb = facts.get("core")
    if cb and cb.get("available"):
        L.append("- 骨架：钉住 %d 份文本，逐份重算 sha256，漂移 %d 份；core-change 记录 %d 份。" % (
            cb["files"], len(cb["drift"]), cb["core_change_records"]))
        for r in cb["rows"]:
            L.append("  - `%s`：%s" % (r["file"], r["status"]))
    elif cb:
        L.append("- 骨架：%s（本席不据此说任何话）。" % cb.get("reason", "取不到"))
    ib = facts.get("ci")
    if ib and ib.get("available"):
        L.append("- 运转：本次 CI %d 项，绿 %d 项，红 %s。" % (
            ib["total"], ib["green"], "、".join(ib["red"]) or "无"))
    L.append("")
    L.append("## 二、本席要说的话（红项点名）")
    L.append("")
    if cb and cb.get("available"):
        if cb["drift"] and not cb["core_change_records"]:
            L.append("**UNRECORDED-CORE-CHANGE / 骨架改动无记录**：%s 与钉住值不符，"
                     "而 core-change 下没有任何记录。按规矩这算违规，本席必须当场点名。" % "、".join(cb["drift"]))
        elif cb["drift"]:
            L.append("骨架有改动（%s），core-change 记录 %d 份在案；改得对不对不由本席判，"
                     "请持有人与复声复核后签。" % ("、".join(cb["drift"]), cb["core_change_records"]))
        elif not cb["drift"] and not cb.get("notfound") and cb["files"] == len(cb["rows"]):
            L.append("骨架 %d 份文本哈希与钉住值一致，core-change 记录 %d 份。"
                     "**这只是哈希一致，不等于改动已被审**——说『已审』必须由人签。" % (
                         cb["files"], cb["core_change_records"]))
        else:
            L.append("骨架有 %d 份钉住文本本席取不到文件（%s），"
                     "所以今天不能对骨架说一个字：取不到不等于没变，也不等于没动。" % (
                         len(cb.get("notfound", [])), "、".join(cb.get("notfound", []))))
    if ib and ib.get("available") and ib["red"]:
        L.append("运转红项：%s。红了不点名等于没跑。" % "、".join(ib["red"]))
    if not (cb and cb.get("available")) and not (ib and ib.get("available")):
        L.append("本席今天没拿到骨架或运转的读数，所以本节只列队列，不替你下判断。")
    L.append("")
    L.append("## 三、交给你的队列")
    L.append("")
    L.append("| 优先级 | 对象 | 事项 | 只有你能做 |")
    L.append("|---|---|---|---|")
    for it in q:
        L.append("| P%d | %s | %s | %s |" % (it["priority"], it["subject"], it["what"], it["only_human"]))
    if not q:
        L.append("| — | — | 本域暂无对象 | 给本席一个议题编号即可开工 |")
    L.append("")
    L.append("## 四、本席不做什么")
    L.append("")
    for rule in rules.get("invariants_from_kb", []):
        L.append("- 九声不变量：%s" % rule)
    L.append("- 不批、不代签、不作人类见证、不改期望值；不把 AI 说成第三方。")
    L.append("")
    L.append("---")
    L.append("人类签核位：________________（留空，直到持有人亲手签）")
    text = "\n".join(L) + "\n"
    hits = banned_hits(text, rules.get("banned_phrases", []))
    if hits:
        raise SystemExit("REFUSED: 禁用词命中 %s，本稿不得输出" % hits)
    os.makedirs(outdir, exist_ok=True)
    p = os.path.join(outdir, "voice_%s.md" % amb["id"])
    open(p, "w", encoding="utf-8").write(text)
    return p


def render_board(cfg, rows, facts_all, outdir, sign_index=None):
    """One page for the client: one table, every seat's items folded into it."""
    sign_index = sign_index or {}
    stamp = [STAMP_AI, "PASSPORT-PENDING（九席均待签发）"]
    merged = {}
    for r in rows:
        k = (r["subject"], r["kind"], r["what"])
        merged.setdefault(k, {"row": r, "seats": []})["seats"].append("%s（%s）" % (r["seat"], r["amb_name"]))
    subs = sorted({r["subject"] for r in rows} | {k for k in facts_all if not k.startswith("骨架")})
    lines = ["# 九声席位汇总表 · 今日全貌", "",
             "> " + " ｜ ".join(stamp),
             "> 生成于 %s ｜ %d 个对象 ｜ %d 条待办（已按对象合并席位） ｜ 最后一列是这条归谁发声" % (
                 now().isoformat(timespec="seconds"), len(subs), len(merged)),
             "",
             "| # | 优先级 | 对象 | 事项 | 归属席位（大使） | 只有人类能做 | 签核 |",
             "|---|---|---|---|---|---|---|"]
    order = {"P1": 0, "P2": 1, "P3": 2, "P4": 3}
    items = sorted(merged.values(), key=lambda x: (order.get("P%d" % x["row"]["priority"], 9),
                                                  x["row"]["subject"]))
    for i, m in enumerate(items, 1):
        r = m["row"]
        sg = sign_index.get(r["subject"])
        sigcell = ("已签 %s（%s）" % (sg.get("who", "?"), sg.get("at", "?")) if sg
                   else "未签（无人类签名钥）")
        lines.append("| %d | P%d %s | %s | %s | %s | %s | %s |" % (
            i, r["priority"], r["kind"], r["subject"], r["what"],
            "、".join(m["seats"]), r["only_human"], sigcell))
    if not rows:
        lines.append("| — | — | — | 今日无待办 | — | 给九个席一个议题编号即可开工 |")
    lines.append("")
    lines.append("## 读数（机器facts，非评价）")
    lines.append("")
    for s, f in facts_all.items():
        lines.append("- %s" % f)
    lines.append("")
    lines.append("## 一句话结论")
    lines.append("")
    p1 = [r for r in rows if r["priority"] == 1]
    if p1:
        lines.append("今天最急的是 %d 条 P1：%s。这些是「该有记录却没有」，不是「记录说不好」。"
                     % (len(p1), "、".join(sorted({r["subject"] for r in p1}))))
    else:
        lines.append("今天没有 P1；待办集中在补件与签核，见上表。")
    lines.append("")
    lines.append("---")
    lines.append("人类签核位：________________（留空，直到持有人亲手签）")
    text = "\n".join(lines) + "\n"
    hits = banned_hits(text, cfg.get("voice_rules", {}).get("banned_phrases", []))
    if hits:
        raise SystemExit("REFUSED: 汇总表命中禁用词 %s" % hits)
    os.makedirs(outdir, exist_ok=True)
    p = os.path.join(outdir, "汇总表.md")
    open(p, "w", encoding="utf-8").write(text)
    # 同一张表给一份 CSV，客户可以直接贴进自己台账
    import csv
    cp = os.path.join(outdir, "汇总表.csv")
    with open(cp, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["优先级", "对象", "事项", "归属席位", "只有人类能做", "签核"])
        for m in items:
            r = m["row"]
            sg = sign_index.get(r["subject"])
            w.writerow(["P%d %s" % (r["priority"], r["kind"]), r["subject"], r["what"],
                        "、".join(m["seats"]), r["only_human"],
                        ("已签 %s" % sg.get("who", "?")) if sg else "未签"])
    return p


def selftest():
    ref = dt.datetime(2026, 12, 1, 12, 0, tzinfo=dt.timezone(dt.timedelta(hours=8)))
    recs = [
        {"kind": "run", "subject": "A", "at": "2026-11-30T10:00:00+08:00", "actor_kind": "operator", "status": "closed"},
        {"kind": "issue", "subject": "A", "at": "2026-11-30T11:00:00+08:00", "actor_kind": "operator", "status": "draft"},
        {"kind": "witness", "subject": "A", "at": "2026-11-30T12:00:00+08:00", "actor_kind": "ai", "status": "confirmed"},
        {"kind": "run", "subject": "B", "at": "2026-09-01T10:00:00+08:00", "actor_kind": "operator", "status": "closed"},
    ]
    g = group(recs)
    amb = {"id": "t", "name": "T", "slug": "t", "domain": "test", "passport": "待签发",
           "theory": "-", "subjects": ["A", "B", "C"], "co_voice": ""}
    q = queue_for(amb, g, ref)
    kinds = {x["kind"] for x in q}
    a = assess("A", g["A"], ref)
    checks = {}
    checks["queue_kinds"] = {"no-record", "not-ready", "draft", "stale", "reviewable"} <= kinds and q[0]["priority"] == 1
    checks["ai_witness_not_counted"] = a["third_party_witnesses"] == 0 and a["ai_witnesses_ignored"] == 1
    # core: drift with no core-change record must speak the flag
    tmp = os.path.join(os.environ.get("TMPDIR") or os.environ.get("TEMP") or "/tmp", "seatvoice_selftest")
    os.makedirs(tmp, exist_ok=True)
    open(os.path.join(tmp, "SPEC.md"), "w", encoding="utf-8").write("changed text")
    lock = os.path.join(tmp, "core-lock.json")
    json.dump({"locked": {"SPEC.md": "sha256:" + "0" * 64}}, open(lock, "w", encoding="utf-8"))
    cb = core_block(lock, None, base_dir=tmp)
    checks["drift_detected"] = cb["drift"] == ["SPEC.md"] and cb["core_change_records"] == 0
    facts = {"骨架:核心不变量": {"kind": "records", **a}, "core": cb, "ci": {"available": False}}
    rules = {"banned_phrases": ["骨架稳定","改动已审","已认证","全面超越","首创","唯一"],
             "invariants_from_kb": ["对外自称 AI，不冒充自然人"]}
    p = render(amb, q, facts, rules, tmp)
    body = open(p, encoding="utf-8").read()
    checks["flag_printed"] = "UNRECORDED-CORE-CHANGE" in body
    checks["stamps_printed"] = STAMP_AI in body and "PASSPORT-PENDING" in body
    checks["counter_sign_blank"] = "人类签核位：" in body
    # banned phrase must be refused
    try:
        render(amb, q, facts, dict(rules, banned_phrases=["发声稿"]), tmp)
        checks["banned_refused"] = False
    except SystemExit:
        checks["banned_refused"] = True
    ok = all(checks.values())
    print(json.dumps({"ok": ok, "checks": checks, "items": len(q)}, ensure_ascii=False, indent=2))
    return ok


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--ambassadors")
    ap.add_argument("--records")
    ap.add_argument("--out", default="out")
    ap.add_argument("--core-lock")
    ap.add_argument("--core-change")
    ap.add_argument("--ci")
    ap.add_argument("--base-dir", default=None)
    ap.add_argument("--sign-index", default=None,
                    help="json {subject: {who, at}} of human signatures actually verified")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if selftest() else 1
    if not a.ambassadors:
        ap.error("--ambassadors is required (or --selftest)")
    cfg = json.load(open(a.ambassadors, encoding="utf-8"))
    rules = cfg.get("voice_rules", {})
    g = group(load_records(a.records)) if a.records else {}
    cb = core_block(a.core_lock, a.core_change, base_dir=a.base_dir)
    ib = ci_block(a.ci)
    summary = {}
    board_rows = []
    facts_all = {}
    for amb in cfg["ambassadors"]:
        q = queue_for(amb, g)
        facts = {"core": cb, "ci": ib}
        for s in amb["subjects"]:
            rs = g.get(s)
            if rs:
                facts[s] = {"kind": "records", **assess(s, rs)}
        p = render(amb, q, facts, rules, a.out)
        for it in q:
            board_rows.append(dict(it, seat=amb["id"], amb_name=amb["name"]))
        for s, f in facts.items():
            if f.get("kind") == "records":
                facts_all[s] = ("`%s` %d 条记录，最近 %s（%d 天前），缺 %s，第三方人类见证 %d 位" % (
                    s, f["records"], f["last_record"], f["days_idle"],
                    "、".join(f["missing"]) or "无", f["third_party_witnesses"]))
        if cb.get("available") and not any(k.startswith("骨架") for k in facts_all):
            facts_all["骨架"] = "钉住 %d 份文本，漂移 %d 份，core-change 记录 %d 份" % (
                cb["files"], len(cb["drift"]), cb["core_change_records"])
        summary[amb["id"]] = {"name": amb["name"], "items": len(q), "file": os.path.basename(p),
                              "passport": amb.get("passport")}
        print("%s（%s）：%d 条待办 → %s" % (amb["name"], amb["domain"], len(q), os.path.basename(p)))
    si = json.load(open(a.sign_index, encoding="utf-8")) if a.sign_index and os.path.exists(a.sign_index) else {}
    bp = render_board(cfg, board_rows, facts_all, a.out, si)
    print("汇总表 → %s（%d 行）" % (os.path.basename(bp), len(board_rows)))
    json.dump(summary, open(os.path.join(a.out, "seats.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
