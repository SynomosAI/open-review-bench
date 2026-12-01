#!/usr/bin/env python3
"""Ambassador voice: draft a statement for a seat, from records, in that seat's own domain.

An ambassador speaking in their own domain is also a review: the statement has to say
what that seat actually checked, and what it did not. So the text is generated from
records, never typed from imagination:

  - every number in the draft comes from a record;
  - the "what I did not check" half is derived from what the records are missing;
  - an unoccupied seat gets a draft stamped ANDONGSIGNED / 未签 - it may not be sent,
    because a seat with nobody in it has nothing to be quoted on.

Voice is not approval. A statement says "here is what I looked at"; an approval says
"I decide". They are different objects with different signatures, and this tool only
produces the first.

Usage:
  python voice.py --ambassadors ambassadors.json --records records.jsonl --out out
  python voice.py --selftest
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import sys

STAMP_UNSIGNED = "UNSIGNED-DRAFT / 未签草稿：座上无人，此稿不得外发"


def digest(obj):
    return "sha256:" + hashlib.sha256(
        json.dumps(obj, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def load_records(path):
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]


def by_subject(recs):
    g = {}
    for r in recs:
        g.setdefault(r["subject"], []).append(r)
    for k in g:
        g[k].sort(key=lambda x: x["at"])
    return g


def subject_facts(rs):
    kinds = sorted({r["kind"] for r in rs})
    third = [r for r in rs if r.get("actor_kind") == "third-party"
             and r["kind"] == "witness" and r.get("status") == "confirmed"]
    drafts = sorted({r["kind"] for r in rs if r.get("status") == "draft"})
    last = max(r["at"] for r in rs)
    proves = sorted({p for r in rs for p in r.get("proves", [])})
    nots = sorted({p for r in rs for p in r.get("does_not_prove", [])})
    return {"kinds": kinds, "third_party": len(third), "drafts": drafts,
            "last": last, "n": len(rs), "proves": proves, "does_not_prove": nots}


def compose(amb, subject, facts):
    signed = bool(amb.get("name_signed"))
    head = "%s 就 %s 发声" % (amb["name"], subject)
    verified = ("我看了 %d 条记录（%s），最后一条在 %s；其中第三方见证 %d 条。"
                % (facts["n"], "、".join(facts["kinds"]), facts["last"], facts["third_party"]))
    not_verified = ("我没有核到：%s。" % ("、".join(facts["drafts"]) + " 仍是草稿"
                                        if facts["drafts"] else "没有草稿项"))
    can_say = facts["proves"][:2] or ["（记录里没有可引用的结论）"]
    cannot_say = facts["does_not_prove"][:2] or ["（记录没写不证明什么，按不可引用处理）"]
    body = {"seat": amb["id"], "domain": amb["domain"], "subject": subject,
            "verified": verified, "not_verified": not_verified,
            "can_quote": can_say, "cannot_quote": cannot_say,
            "signed": signed}
    body["digest"] = digest({k: v for k, v in body.items() if k != "digest"})
    return head, body


def render(amb, drafts, outdir):
    L = ["# %s · 发声稿（%s）" % (amb["name"], amb["domain"]), "",
         "生成于 %s" % dt.datetime.now().astimezone().isoformat(timespec="seconds"),
         "", "> 这是**稿**，不是批准。批准是另一份带签名的对象。", ""]
    for head, body in drafts:
        L += ["## " + head, ""]
        if not body["signed"]:
            L += ["**%s**" % STAMP_UNSIGNED, ""]
        L += ["- **我核到了**：%s" % body["verified"],
              "- **我没核到**：%s" % body["not_verified"],
              "- **可以引用的**：", *["  - %s" % x for x in body["can_quote"]],
              "- **不可引用的**：", *["  - %s" % x for x in body["cannot_quote"]],
              "- 稿件摘要：`%s`" % body["digest"], ""]
    L += ["## 发声与批准的区别", "",
          "- 发声：我在我的域里说我核了什么、没核什么。可以由我本人在记录之上签。",
          "- 批准：我对某件事做出决定，需要范围（scope）与签名，走 `审批权限` 的引擎。",
          "- 本稿自动跟随记录变化：记录一改，摘要就变，旧稿立即失效——这是有意为之。"]
    p = os.path.join(outdir, "voice_%s.md" % amb["id"])
    open(p, "w", encoding="utf-8").write("\n".join(L) + "\n")
    return p


def selftest():
    amb_empty = {"id": "e", "name": "空座（待邀）", "domain": "d", "subjects": ["X"], "name_signed": False}
    amb_on = {"id": "s", "name": "已签席位", "domain": "d", "subjects": ["X"], "name_signed": True}
    recs = [{"kind": "run", "subject": "X", "at": "2026-11-30T10:00:00+08:00",
             "actor_kind": "operator", "status": "closed",
             "proves": ["p1"], "does_not_prove": ["n1"]},
            {"kind": "issue", "subject": "X", "at": "2026-11-30T11:00:00+08:00",
             "actor_kind": "operator", "status": "draft", "proves": [], "does_not_prove": []}]
    g = by_subject(recs)
    # 1) empty seat must be unsigned and must not claim third-party witnesses
    h1, b1 = compose(amb_empty, "X", subject_facts(g["X"]))
    ok1 = b1["signed"] is False and "第三方见证 0 条" in b1["verified"]
    # 2) signed seat flips the stamp
    h2, b2 = compose(amb_on, "X", subject_facts(g["X"]))
    ok2 = b2["signed"] is True
    # 3) draft must be named in the "did not verify" half
    ok3 = "issue" in b1["not_verified"]
    # 4) digest changes when a record changes
    recs2 = json.loads(json.dumps(recs)); recs2[0]["at"] = "2026-11-30T12:00:00+08:00"
    _, b3 = compose(amb_empty, "X", subject_facts(by_subject(recs2)["X"]))
    ok4 = b3["digest"] != b1["digest"]
    return all([ok1, ok2, ok3, ok4]), (ok1, ok2, ok3, ok4)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--ambassadors")
    ap.add_argument("--records")
    ap.add_argument("--out", default=".")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        ok, d = selftest()
        print("selftest", "ok" if ok else "FAILED", d)
        return 0 if ok else 1
    if not (a.ambassadors and a.records):
        ap.error("--ambassadors and --records are required (or --selftest)")
    os.makedirs(a.out, exist_ok=True)
    ambs = json.load(open(a.ambassadors, encoding="utf-8"))["ambassadors"]
    g = by_subject(load_records(a.records))
    allv = {}
    for amb in ambs:
        drafts = []
        for s in amb["subjects"]:
            if s not in g:
                continue
            drafts.append(compose(amb, s, subject_facts(g[s])))
        p = render(amb, drafts, a.out)
        allv[amb["id"]] = [b for _, b in drafts]
        print("%s（%s）：%d 份发声稿%s → %s" % (
            amb["name"], amb["domain"], len(drafts),
            "" if amb.get("name_signed") else "（未签，不可外发）", os.path.basename(p)))
    json.dump(allv, open(os.path.join(a.out, "voices.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
