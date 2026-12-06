#!/usr/bin/env python3
"""Gap cards: one card per UC30 field the bench cannot decide, written so someone else can close it.

A gap card is not a defect report against UC30. It is our own admission plus a route:
  - what the field asks for, in our own words;
  - why we cannot decide it (no equivalent stage / needs a party we do not have);
  - who could decide it;
  - the exact command to rerun once they do.

The markdown output is bilingual on purpose: English table first, Chinese table second.
Field-level statuses are our own coverage judgement; they are not UC30's verdicts.

Source of the 19-field list: uc30/check_uc30.py SEQ, read 2026-12-01.
"""
import argparse
import datetime
import json
import os
import sys

F = "out_of_scope"
A = "analogous"
C = "covered"

# Which claim in docs/theory-advantage.md this card illustrates. Three claims exist there;
# a card that illustrates none says "none" rather than being forced into the nearest one.
# Keys are the three sections of that page; values are what the card shows about it.
THEORY = {
    "phase": "§1 a level hides the phase that is short; a card does not",
    "no-trust": "§2 nothing in the answer requires trusting us",
    "unit-of-interop": "§3 the unit of interoperability is a gap, not a certificate",
    "none": "not used by any claim on that page",
}

# field -> which of the three sections it illustrates
THEORY_OF = {
    # phase: the card exists because a stage is declared or traced but not evidenced
    "stage_declared": "phase",
    "stage_evidence": "phase",
    "stage_trace": "phase",
    "stakeholder_evidence": "phase",
    "jurisdiction_evidence": "phase",
    # no-trust: the card is about who vouches, not about what we computed
    "registry_root": "no-trust",
    "authority_ref": "no-trust",
    "verifier_declared": "no-trust",
    "passport_subject": "no-trust",
    # unit-of-interop: the card is a field that must be present for two parties to compare at all
    "scope_present": "unit-of-interop",
    "scope_covers_act": "unit-of-interop",
    "independent_replay": "no-trust",
    "receipt_size_binding": "no-trust",
    "policy_eval": "unit-of-interop",
    "policy_ref": "no-trust",
}

# field, status, ours(EN), why(EN), who(EN), ours(ZH), why(ZH), who(ZH)
CARDS = [
    ("registry_root", A,
     "S5 ledger root", "Analogous: we keep a subject-level hash root, but the signing subject is the operator, not a registry authority",
     "any reviewer holding registry authority",
     "S5 台账根", "同构：我们有 subject 级哈希根，但签名主体是操作者而非注册机构", "任何有注册机构权限的评审人"),
    ("duplicate_item", F,
     "none", "UC30 decides whether the same item was booked twice; our ledger groups by subject and does not deduplicate",
     "ledger owner",
     "无对应", "UC30 要判同一事项被重复入账；我们的台账按 subject 分组，不做去重判定", "台账所有者"),
    ("inclusion", A,
     "S13 inclusion decision", "Analogous: inclusion scope is written by a person; we do not decide whether a member ought to be included",
     "reviewer",
     "S13 纳入判定", "同构：纳入范围由人写，我们不判该成员是否该被纳入", "评审人"),
    ("claim", F,
     "none", "UC30 decides whether the claim itself is out of scope; we only record claims, deciding overreach needs a domain expert",
     "domain expert / compliance",
     "无对应", "UC30 判声明本身是否越界；我们只记录声明，判越界需领域专家", "领域专家 / 合规"),
    ("state_version", A,
     "S3 state version", "Analogous: versions can be compared, but we do not define the rules for advancing them",
     "protocol owner",
     "S3 状态版本", "同构：状态版本可比对，但我们不定义版本推进规则", "协议所有者"),
    ("grantee_enrolled", A,
     "S2 subject enrolment", "Analogous: subject records are queryable; whether a grantee is enrolled must be judged by the registry",
     "registry authority",
     "S2 主体在册", "同构：主体在册可查，授权对象是否在册需注册机构判", "注册机构"),
    ("scope_present", C,
     "S2 scope field", "We require scope; this is not a gap",
     "—",
     "S2 scope 字段", "我们要求 scope 必填；此处不是缺口", "—"),
    ("grant_current", A,
     "S19 validity window", "Analogous: expiry is queryable, but the timezone and grace period for 'current' are set by the protocol",
     "protocol owner",
     "S19 时效", "同构：能查到期时间，但『当前』的判定时区/宽限由协议定", "协议所有者"),
    ("producer_enrolled", A,
     "S2 producer enrolment", "As above: enrolment of the producer needs the registry",
     "registry authority",
     "S2 生产者在册", "同构同上，授权生产者是否在册需注册机构判", "注册机构"),
    ("authority_ref", F,
     "none", "UC30 requires a reference to the specific authorizing clause; we have no clause library",
     "standards drafting group",
     "无对应", "UC30 要求指到具体授权条款；我们没有条款库", "标准起草组"),
    ("scope_covers_act", F,
     "none", "Deciding whether an act falls inside a scope is a semantic judgement; a machine can only list it as undecidable",
     "protocol author / reviewer",
     "无对应", "判『此行为是否落在该 scope 内』属语义判断，机器只能列判不了", "协议作者 / 评审人"),
    ("order", F,
     "none", "UC30 judges whether the order of events is legal; we sort by arrival time and do not judge legality",
     "process owner",
     "无对应", "UC30 判事件顺序是否合法；我们按到达时间排序，不判合法性", "流程所有者"),
    ("stage_declared", C,
     "S17 stage declaration", "We have a stage field and can check that it is present",
     "—",
     "S17 阶段声明", "我们有阶段字段并可校验存在性", "—"),
    ("stage_evidence", F,
     "none", "What evidence each stage must carry needs an industry stage list; we only have samples",
     "domain expert (medical)",
     "无对应", "每个阶段该带什么证据，需要行业阶段清单；我们只有样例", "行业专家（医疗域）"),
    ("stage_trace", A,
     "S17 stage trace", "Analogous: stage records can be chained, but we cannot judge whether a stage was actually completed",
     "reviewer",
     "S17 阶段追溯", "同构：能串起阶段记录，但不能判阶段是否真的做完", "评审人"),
    ("stakeholder_evidence", F,
     "none", "Evidence from stakeholders cannot be judged without a source",
     "independent witness",
     "无对应", "利益相关方证据没有来源就无从判", "第三方见证人"),
    ("jurisdiction_evidence", F,
     "none", "Jurisdiction evidence needs a legal judgement",
     "legal counsel",
     "无对应", "法域证据需法律判断", "法律顾问"),
    ("passport_subject", A,
     "S2 subject passport", "Analogous: subject identity is queryable, but passport ownership rules are undefined",
     "passport issuer",
     "S2 主体护照", "同构：主体标识可查，护照归属规则未定义", "护照签发人"),
    ("verifier_declared", A,
     "S10 verifier declaration", "Analogous: a verifier version can be declared, but whether an external verifier conforms needs external recognition",
     "external reviewer / accreditation body",
     "S10 判器声明", "同构：判器版本可声明，但外部判器是否符合规范需外部认定", "外部评审 / 认可机构"),
    # GAP-20 is not a UC30 field. Added 2026-12-05 so that a sentence about an
    # outside replay of an evidence kit lands on a card instead of on HUMAN.
    ("independent_replay", A,
     "one outside replay on two environments (r12)",
     "Analogous: we keep who ran a kit and on what, but whether a run is independent of us is not something we decide - prior contact, the same account or a shared machine all bear on it",
     "a third party with no prior relationship to us, or an organisation able to attest to the replayer's independence",
     "一次外部复跑、两台环境（r12）",
     "同构：我们留有『谁在什么环境跑的』记录，但『该次跑是否独立于我们』我们不判——既往往来、同一账号、同一台机都会影响",
     "与我们无往来的第三方，或能证明复跑者独立性的机构"),
    ("receipt_size_binding", A,
     "checkpoint-bound receipt (our reader refuses a size without a signed head)",
     "Analogous: a receipt keeps tree size and leaf index in the unprotected header, so the signature does not bind them; we bind them with a signed checkpoint, but a receipt on its own cannot be fixed by a reader",
     "the SCITT/COSE specification authors, or a transparency service that signs size and index into the protected header",
     "需签名的 checkpoint 才绑得住（我们的读器拒绝无签名头时的尺寸）",
     "同构：收据把树尺寸与叶序放在未保护头，签名不覆盖它们；我们靠签名 checkpoint 绑住，但单张收据不是读器能修的",
     "SCITT/COSE 规范作者，或把尺寸与叶序签进保护头的透明服务"),
    ("policy_eval", C,
     "receipt policy.inputs: the engine by its own byte hash, the inputs by one recomputable root",
     "Covered for the half we can compute: the receipt names the engine by the sha256 of the checker that ran and the inputs by one root over the 67 fixture files, which a reader rebuilds with sha256sum and sort; it does not name a separate policy document, because here the checker is the policy",
     "the policy owner of any table that cites a policy document separate from the code",
     "回执的 policy.inputs：引擎按自身字节哈希、输入按一个可重算的根",
     "可算的那半边已覆盖：回执用跑过的检查器的 sha256 指明引擎，用 67 个夹具文件的一个根指明输入，读者可用 sha256sum 与 sort 重建；它不指独立政策文档，因为在这个台子上检查器就是政策",
     "任何引用与代码分离的政策文档的表的政策所有者"),
    ("policy_ref", F,
     "none",
     "A signed policy version needs a signer who is not the author. Every version we could sign ourselves would carry the defect this card describes, so the field is left open rather than filled with a self-signature",
     "an issuing body that signs the policy version, or a reader willing to treat our requirement verdicts as its policy",
     "无对应",
     "被签发的政策版本需要一个不是作者的签发方；我们自己能签的每个版本都会带上这张卡所描述的那个缺陷，所以留空，而不是用自签填上",
     "签发政策版本的机构，或愿意把我们要求行的 verdict 当作其政策的读者"),
]

RERUN = "python gap-cards/gap_cards.py --out .  # or, from outside, run uc30/check_uc30.py in its own directory"


def counts(rows):
    return (len(rows), sum(1 for r in rows if r["status"] == C),
            sum(1 for r in rows if r["status"] == A), sum(1 for r in rows if r["status"] == F))


def build(outdir):
    rows = []
    for i, (field, status, ours_en, why_en, who_en, ours_zh, why_zh, who_zh) in enumerate(CARDS, 1):
        rows.append({
            "card": "GAP-%02d" % i, "field": field, "status": status,
            "our_equivalent": ours_zh, "why_undecidable": why_zh, "who_could_close": who_zh,
            "our_equivalent_en": ours_en, "why_undecidable_en": why_en, "who_could_close_en": who_en,
            "rerun": RERUN,
            "theory": THEORY_OF.get(field, "none"),
            "proves": [], "does_not_prove": ["that the field is decidable by us",
                                             "that the defect belongs to UC30"],
        })
    open(os.path.join(outdir, "gap_cards.json"), "w", encoding="utf-8").write(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n")

    ts = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    n, c, a, f = counts(rows)
    L = [
        "# Gap cards · %d fields: UC30's 19, plus one for replay claims" % n,
        "",
        "> Generated %s · %d cards · covered %d / analogous %d / undecidable %d" % (ts, n, c, a, f),
        "> 生成于 %s · %d 张卡 · 覆盖 %d / 同构 %d / 判不了 %d" % (ts, n, c, a, f),
        "",
        "> This is us naming our own limits, not a finding against UC30. Each card states why we cannot",
        "> decide it, who can, and how to rerun once they do.",
        "> 这是我们的自我点名，不是对 UC30 的缺陷认定。每张卡都写明：凭什么判不了、谁判得了、补上后怎么复跑。",
        "",
        "> `independent_replay` (GAP-%02d) is not a UC30 field. It was added on 2026-12-05 so that a" % n,
        "> sentence about an outside replay lands on a card instead of on `HUMAN`. It states that we",
        "> cannot decide independence - not that we decided it.",
        "> `independent_replay`（GAP-%02d）不是 UC30 字段，2026-12-05 补入，只为让『外部复跑』这类句子" % n,
        "> 落在卡上而不是落在 `HUMAN`。它说的是我们判不了独立性，不是我们判过了。",
        "",
        "| Card | Field | Status | What we have | Why we cannot decide | Who can close it | Theory |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        L.append("| %s | `%s` | %s | %s | %s | %s | %s |" % (
            r["card"], r["field"], r["status"], r["our_equivalent_en"],
            r["why_undecidable_en"], r["who_could_close_en"], THEORY[r["theory"]]))
    L += ["", "## Rerun / 复跑", "", "`" + RERUN + "`", "",
          "---", "",
          "# 缺口卡 · %d 个字段：UC30 十九个，加一个 SCITT 复跑" % n, "",
          "| 卡号 | 字段 | 状态 | 我们的对应 | 为什么判不了 | 谁来关门 | 对应理论 |",
          "|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append("| %s | `%s` | %s | %s | %s | %s | %s |" % (
            r["card"], r["field"], r["status"], r["our_equivalent"],
            r["why_undecidable"], r["who_could_close"], THEORY[r["theory"]]))
    L += ["", "人类签核位：________________（留空，直到持有人亲手签）"]
    open(os.path.join(outdir, "gap_cards.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    return len(rows)


def selftest():
    import tempfile
    tmp = tempfile.mkdtemp()
    n = build(tmp)
    rows = json.load(open(os.path.join(tmp, "gap_cards.json"), encoding="utf-8"))
    md = open(os.path.join(tmp, "gap_cards.md"), encoding="utf-8").read()
    _, c, a, f = counts(rows)
    checks = {
        "card_count_matches_table": n == len(CARDS),
        "every_card_has_owner": all(r["who_could_close"] for r in rows if r["status"] != C),
        "every_card_has_rerun": all(r["rerun"] for r in rows),
        "theory_values_known": all(r["theory"] in THEORY for r in rows),
        "theory_is_partial_on_purpose": sum(1 for r in rows if r["theory"] != "none") < len(rows),
        "no_false_claim": all(not r["proves"] for r in rows),
        "bilingual": all(r["why_undecidable_en"] and r["who_could_close_en"] for r in rows),
        "english_first": md.index("| Card |") < md.index("| 卡号 |"),
        "counts_sum_to_card_count": c + a + f == n,
    }
    print(json.dumps({"ok": all(checks.values()), "checks": checks,
                      "counts": {"covered": c, "analogous": a, "undecidable": f}},
                     ensure_ascii=False, indent=2))
    return 0 if all(checks.values()) else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=".")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    os.makedirs(a.out, exist_ok=True)
    n = build(a.out)
    print("wrote %d gap cards to %s" % (n, a.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
