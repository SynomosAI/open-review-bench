#!/usr/bin/env python3
"""Ambassador auto-review: each ambassador gets a queue for their own domain.

An ambassador is a seat with a domain, not a person. The queue is built by reading
records only; nothing is written back, nothing is signed, nothing is sent.

What the automation may do (and does):
  - pull every record about the subjects in that domain;
  - compute readiness per subject (missing kinds, third-party witnesses);
  - flag age (no record for N days), drafts never submitted, issues with no fix,
    defects that fire but that our bench cannot decide;
  - rank them and print, for each item, "what only you can do".

What it may not do:
  - approve anything, change an expectation, mark a witness, or send a message.
    Those are human acts with a signature; an agent producing them would be self-attestation.

Usage:
  python ambassador_review.py --ambassadors ambassadors.json --records records.jsonl --out out
  python ambassador_review.py --selftest
"""
import argparse
import datetime as dt
import json
import os
import sys

STALE_DAYS = 30
REQUIRED = ["run", "coverage", "issue", "fix", "witness", "approval"]


def parse_at(s):
    return dt.datetime.fromisoformat(s)


def days_since(s, now=None):
    now = now or dt.datetime.now().astimezone()
    at = parse_at(s)
    if at.tzinfo is None:
        at = at.replace(tzinfo=now.tzinfo)
    return (now - at).days


def load_records(path):
    recs = []
    for line in open(path, encoding="utf-8"):
        if line.strip():
            recs.append(json.loads(line))
    return recs


def group(recs):
    g = {}
    for r in recs:
        g.setdefault(r["subject"], []).append(r)
    for k in g:
        g[k].sort(key=lambda x: x["at"])
    return g


def assess(subject, rs, now=None):
    have = {r["kind"] for r in rs}
    missing = [k for k in REQUIRED if k not in have]
    third = [r for r in rs if r.get("actor_kind") == "third-party" and r["kind"] == "witness"
             and r.get("status") == "confirmed"]
    drafts = [r for r in rs if r.get("status") == "draft"]
    open_drafts = [r["kind"] for r in drafts]
    last_at = max(r["at"] for r in rs)
    age = days_since(last_at, now)
    return {
        "subject": subject,
        "records": len(rs),
        "have": sorted(have),
        "missing": missing,
        "third_party_witnesses": len(third),
        "drafts_never_submitted": open_drafts,
        "last_record": last_at,
        "days_idle": age,
        "stale": age > STALE_DAYS,
        "ready": not missing and bool(third),
    }


def queue_for(amb, grouped, now=None):
    items = []
    for s in amb["subjects"]:
        rs = grouped.get(s)
        if not rs:
            items.append({"subject": s, "priority": 1, "kind": "no-record",
                          "what": "this subject has no record at all in the domain",
                          "only_human": "decide whether it should exist, then ask for a run"})
            continue
        a = assess(s, rs, now)
        if a["missing"]:
            items.append({"subject": s, "priority": 2, "kind": "not-ready",
                          "what": "missing " + ", ".join(a["missing"]),
                          "only_human": "supply or refuse the missing kind; automation cannot mint a witness or an approval"})
        if a["drafts_never_submitted"]:
            items.append({"subject": s, "priority": 2, "kind": "draft",
                          "what": "draft never submitted: " + ", ".join(a["drafts_never_submitted"]),
                          "only_human": "decide to send it, or say why it stays a draft"})
        if a["stale"]:
            items.append({"subject": s, "priority": 3, "kind": "stale",
                          "what": "no record for %d days" % a["days_idle"],
                          "only_human": "confirm the state is still what the old record says"})
        items.append({"subject": s, "priority": 4, "kind": "reviewable",
                      "what": "ready for your read" if a["ready"] else "can be read, not yet approvable",
                      "only_human": "read it and record what you actually checked"})
    # dedupe by (subject, kind), keep order by priority
    seen, out = set(), []
    for it in sorted(items, key=lambda x: x["priority"]):
        key = (it["subject"], it["kind"])
        if key in seen:
            continue
        seen.add(key)
        out.append(it)
    return out


def render(amb, q, outdir):
    lines = ["# 大使预审队列 · %s（%s）" % (amb["name"], amb["domain"]), "",
             "生成于 %s ｜ 域内对象 %d 个 ｜ 待办 %d 条" % (
                 dt.datetime.now().astimezone().isoformat(timespec="seconds"), len(amb["subjects"]), len(q)),
             "",
             "| 优先级 | 对象 | 事项 | 只有你能做 |", "|---|---|---|---|"]
    for it in q:
        lines.append("| P%d | %s | %s | %s |" % (it["priority"], it["subject"], it["what"], it["only_human"]))
    lines += ["", "## 这份预审不做什么", "",
              "- 不批准、不签名、不改期望值、不标记见证：这些是人的动作，机器代做就是自证。",
              "- 不发送任何东西；上面每一条都要你亲手处置。",
              "- 只读记录；它不在你的域里写任何一个字。"]
    p = os.path.join(outdir, "queue_%s.md" % amb["id"])
    open(p, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    return p


def selftest():
    now = dt.datetime(2026, 12, 1, 12, 0, tzinfo=dt.timezone(dt.timedelta(hours=8)))
    recs = [
        {"kind": "run", "subject": "A", "at": "2026-11-30T10:00:00+08:00", "actor_kind": "operator", "status": "closed"},
        {"kind": "issue", "subject": "A", "at": "2026-11-30T11:00:00+08:00", "actor_kind": "operator", "status": "draft"},
        {"kind": "run", "subject": "B", "at": "2026-09-01T10:00:00+08:00", "actor_kind": "operator", "status": "closed"},
    ]
    g = group(recs)
    amb = {"id": "t", "name": "T", "domain": "test", "subjects": ["A", "B", "C"]}
    q = queue_for(amb, g, now)
    kinds = {x["kind"] for x in q}
    # A must show not-ready + draft + reviewable; B must show stale; C must show no-record
    ok = ({"no-record", "not-ready", "draft", "stale", "reviewable"} <= kinds
          and any(x["kind"] == "no-record" and x["subject"] == "C" for x in q)
          and any(x["kind"] == "stale" and x["subject"] == "B" for x in q))
    # ranking: P1 first
    ok = ok and q[0]["priority"] == 1
    return ok, q


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--ambassadors")
    ap.add_argument("--records")
    ap.add_argument("--out", default=".")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        ok, q = selftest()
        print("selftest", "ok" if ok else "FAILED", "items=%d" % len(q))
        return 0 if ok else 1
    if not (a.ambassadors and a.records):
        ap.error("--ambassadors and --records are required (or --selftest)")
    os.makedirs(a.out, exist_ok=True)
    ambs = json.load(open(a.ambassadors, encoding="utf-8"))["ambassadors"]
    g = group(load_records(a.records))
    qj = {}
    for amb in ambs:
        q = queue_for(amb, g)
        p = render(amb, q, a.out)
        qj[amb["id"]] = q
        print("%s (%s): %d items -> %s" % (amb["name"], amb["domain"], len(q), os.path.basename(p)))
    json.dump(qj, open(os.path.join(a.out, "queues.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
