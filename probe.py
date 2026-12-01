#!/usr/bin/env python3
"""probe.py -- the bench answers one line, by itself, without an LLM.

Someone opens a review-request issue and says one sentence. This script takes that
sentence, matches it against the things the bench already knows (the 19 gap cards, the
recorded subjects, the seat list), and writes a reply that says exactly one of three
things:

  known-gap      we already admit we cannot decide this; here is who can, and the card
  known-subject  we hold records for this subject; here is how to pull the dossier
  unknown        we do not hold anything matching; here is what to paste so a person can act

It never claims to have reviewed anything, and it never says a finding is valid.
Deterministic string matching only: same text in, same answer out, no API key, no network.

Usage:
    python probe.py --text "the stage_evidence field is not checked" --out /tmp
    python probe.py --selftest
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MACHINE_STAMP = "**Echo** · machine reply · not a review, not a verdict"

FOOTER = """---
**Echo** — the bench's echo. Round R0, no seat, no passport.

- **Duty**: say which of the 19 gap cards your sentence lands on, which dossier to pull, or what is missing. Nothing else.
- **May**: read issues · post exactly one comment per issue · read this repository.
- **May not**: approve · mark anything covered · create a record · label · close · merge · speak as a person.
- **Cost of being wrong**: it can only misplace you on a card, and it prints the card so you can check by hand.
- **No model, no key**: a deterministic string match, reproducible with `python probe.py --text "<your sentence>"`.

A person, if one answers, speaks in a separate comment. Only a signed human reply can become an approval."""

# 中文侧的口语词 -> 缺口卡字段。英文侧直接按字段名与卡内英文词匹配。
ZH_ALIASES = {
    "去重": "duplicate_item", "重复入账": "duplicate_item", "重复": "duplicate_item",
    "声明": "claim", "越界": "claim",
    "授权条款": "authority_ref", "条款": "authority_ref",
    "法域": "jurisdiction_evidence", "司法辖区": "jurisdiction_evidence", "跨境": "jurisdiction_evidence",
    "利益相关方": "stakeholder_evidence", "见证": "stakeholder_evidence",
    "顺序": "order", "时序": "order",
    "阶段证据": "stage_evidence", "阶段": "stage_trace",
    "护照": "passport_subject",
    "判器": "verifier_declared", "verifier": "verifier_declared",
    "在册": "grantee_enrolled", "注册机构": "registry_root",
    "纳入": "inclusion",
    "时效": "grant_current", "到期": "grant_current",
    "版本": "state_version",
    "scope": "scope_present", "范围": "scope_covers_act",
    "生产者": "producer_enrolled",
}


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def tokens(text):
    t = text.lower()
    words = set(re.findall(r"[a-z][a-z0-9_\-]{2,}", t))
    cjk = set(re.findall(r"[\u4e00-\u9fff]{2,}", t))
    return words, cjk


# 泛词不算证据：一个 issue 里几乎必然出现的词，不能用来判定"命中"
STOP = {
    "field", "fields", "never", "check", "checks", "checked", "which", "there", "thing", "things",
    "does", "have", "what", "when", "with", "this", "that", "from", "they", "them", "should",
    "could", "would", "about", "into", "need", "needs", "only", "just", "then", "than", "because",
    "record", "records", "value", "values", "missing", "present", "case", "cases", "test", "tests",
    "review", "reviewer", "issue", "please", "still", "same", "here", "make", "made", "your",
}


def match(text, gaps, subjects):
    words, cjk = tokens(text)
    hits = []
    low = text.lower()
    for row in gaps:
        field = row["field"]
        en = (row.get("why_undecidable_en", "") + " " + row.get("our_equivalent_en", "")).lower()
        score = 0
        if field.lower() in low:
            score += 3
        for w in words:
            if w in STOP or len(w) < 6:
                continue
            if w in en:
                score += 1
        for zh, mapped in ZH_ALIASES.items():
            if mapped == field and any(zh in c for c in cjk):
                score += 2
        if score >= 2:
            hits.append((score, row))
    hits.sort(key=lambda x: -x[0])
    seen, cards = set(), []
    for _, row in hits:
        if row["card"] not in seen:
            seen.add(row["card"])
            cards.append(row)

    subj_hits = [s for s in subjects if any(w in s.lower() for w in words) or any(c in s for c in cjk)]
    return cards, subj_hits


def reply(text, gaps, subjects, records_path):
    cards, subj = match(text, gaps, subjects)
    lines = [MACHINE_STAMP, ""]
    if not text.strip():
        lines += ["I read nothing. Say what the object is: a clause, a case id, or one behaviour.",
                  "", "Rerun: `python seat_voice.py --selftest`"]
        return "unknown-empty", "\n".join(lines + ["", FOOTER])

    if cards:
        lines.append("**This lands on a gap we already admit**")
        lines.append("")
        for r in cards[:3]:
            lines.append("- `%s` (%s) — %s" % (r["field"], r["card"], r["status"]))
            lines.append("  - what we have: %s" % (r.get("our_equivalent_en") or "none"))
            lines.append("  - why we cannot decide: %s" % (r.get("why_undecidable_en") or "not written down"))
            lines.append("  - who could close it: %s" % (r.get("who_could_close_en") or "not named"))
        lines += ["", "Full table: [`gap-cards/gap_cards.md`](../blob/main/gap-cards/gap_cards.md)",
                  "", "Rerun: `python gap-cards/gap_cards.py --selftest`"]
        return "known-gap", "\n".join(lines + ["", FOOTER])

    if subj:
        lines.append("**Records we hold for this subject**")
        lines += ["- `%s`" % s for s in subj[:3]]
        lines += ["", "Pull the whole history in one go:", "",
                  "```bash",
                  "python dossier/approval_dossier.py --records %s --subject '%s' --out out/x"
                  % (records_path, subj[0]), "```"]
        return "known-subject", "\n".join(lines + ["", FOOTER])

    lines += ["**Nothing matched. A person has to look.**", "",
              "Add three things and a human can act:",
              "1. the object — which clause, which case id, or which behaviour;",
              "2. where the evidence sits — file and line, or one command and its output;",
              "3. how far you can go — just this sentence / you reran it / you will witness independently.",
              "", "Until it is wired into the chain this creates no record and counts as no coverage.",
              "", "Rerun: `python seat_voice.py --selftest`"]
    return "unknown", "\n".join(lines + ["", FOOTER])


def selftest():
    gaps = load_json(os.path.join(HERE, "gap-cards", "gap_cards.json"))
    subjects = sorted({r.get("subject") for r in
                       [json.loads(l) for l in open(os.path.join(HERE, "records", "all.jsonl"), encoding="utf-8") if l.strip()]
                       if r.get("subject")})
    checks = {}
    k1, t1 = reply("the stage_evidence field is never checked", gaps, subjects, "records/all.jsonl")
    checks["english_gap_field_hits_card"] = k1 == "known-gap" and "stage_evidence" in t1
    k2, t2 = reply("我们这一条重复入账了没有", gaps, subjects, "records/all.jsonl")
    checks["chinese_alias_hits_card"] = k2 == "known-gap" and "duplicate_item" in t2
    k3, t3 = reply("something nobody has ever heard of: zzz qqq", gaps, subjects, "records/all.jsonl")
    checks["unknown_goes_to_a_human"] = k3 == "unknown" and "a person has to look" in t3.lower()
    k4, t4 = reply("", gaps, subjects, "records/all.jsonl")
    checks["empty_asks_for_object"] = k4 == "unknown-empty"
    alltext = t1 + t2 + t3 + t4
    checks["never_claims_a_verdict"] = "not a verdict" in alltext.lower() and "not a review" in alltext.lower()
    checks["states_its_permissions"] = alltext.count("May not") == 4 and "approve" in alltext
    checks["deterministic"] = reply("stage_evidence", gaps, subjects, "records/all.jsonl")[1] == \
                               reply("stage_evidence", gaps, subjects, "records/all.jsonl")[1]
    print(json.dumps({"ok": all(checks.values()), "checks": checks}, ensure_ascii=False, indent=2))
    return 0 if all(checks.values()) else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", default="")
    ap.add_argument("--text-file", default="")
    ap.add_argument("--out", default=".")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if a.text_file:
        with open(a.text_file, encoding="utf-8", errors="replace") as f:
            a.text = f.read()
    gaps = load_json(os.path.join(HERE, "gap-cards", "gap_cards.json"))
    recs = [json.loads(l) for l in open(os.path.join(HERE, "records", "all.jsonl"), encoding="utf-8") if l.strip()]
    subjects = sorted({r.get("subject") for r in recs if r.get("subject")})
    kind, body = reply(a.text, gaps, subjects, "records/all.jsonl")
    os.makedirs(a.out, exist_ok=True)
    open(os.path.join(a.out, "reply.md"), "w", encoding="utf-8").write(body + "\n")
    open(os.path.join(a.out, "probe.json"), "w", encoding="utf-8").write(
        json.dumps({"kind": kind, "matched_cards": [r["field"] for r in match(a.text, gaps, subjects)[0]]},
                   ensure_ascii=False, indent=2) + "\n")
    print(kind)
    return 0


if __name__ == "__main__":
    sys.exit(main())
