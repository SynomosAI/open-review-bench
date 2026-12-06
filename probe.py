#!/usr/bin/env python3
"""probe.py -- the bench answers one line, by itself, without an LLM.

Someone opens a review-request issue and says one sentence. This script takes that
sentence, matches it against the things the bench already knows (the gap cards, the
recorded subjects, the seat list), and writes a reply that says exactly one of three
things:

  known-gap      we already admit we cannot decide this; here is who can, and the card
  known-subject  we hold records for this subject; here is how to pull the dossier
  unknown        we do not hold anything matching; here is what to paste so a person can act

It never claims to have reviewed anything, and it never says a finding is valid.
Deterministic matching only (field names, aliases, and fixed concept patterns):
same text in, same answer out, no API key, no network.

Two vocabularies, and they are not the same words. On stdout the state is one of
`known-gap`, `known-subject`, `unknown`, `unknown-empty`, `unknown-human` — an internal name
a script can branch on. Inside `reply.md` the heading is one of four shapes, `GAP`, `SUBJECT`,
`HUMAN`, `EMPTY` (`unknown-human` is `HUMAN`: an oversized paste falls to a person).

Usage:
    python probe.py --text "the stage_evidence field is not checked" --out /tmp/x
    python probe.py --selftest

Without `--out` this writes no file: it prints the state and stops. It used to write
`reply.md` and `probe.json` into the current directory by default, which put two untracked
files into whatever tree the reader happened to run it from (day 4 of the trial).
"""

import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MACHINE_STAMP = "**Echo** · machine reply · not a review, not a verdict"

def footer(n):
    """The standing footer, with the card count it names read from the cards, not typed.

    It used to say 20 while the repository held 23: a stranger reading the reply was told a
    number no check compared with anything. The count is now passed in by the caller.
    """
    return FOOTER_TEMPLATE % n


FOOTER_TEMPLATE = """<details><summary>Echo — who this is, and what it may do</summary>

**Echo** — the bench's echo. Round R0. No seat, no passport, no model, no key.

| | |
|---|---|
| **Duty** | Say which of the %d gap cards your sentence lands on, which dossier to pull, or what a human needs. Nothing else. |
| **May** | read issues · post exactly one comment per issue · read this repository |
| **May not** | approve · mark anything covered · create a record · label · close · merge · speak as a person |
| **Being wrong costs** | it can only misplace you on a card — and it prints the card, so you can check by hand |
| **Reproduce** | `python probe.py --text "<your sentence>"` |

A person, if one answers, speaks in a separate comment. Only a signed human reply can become an approval.

</details>"""

# 中文侧的口语词 -> 缺口卡字段。英文侧直接按字段名与卡内英文词匹配。
# English prose an outsider actually writes -> the field it belongs to.
# Which record set an ordinary sentence is pointing at. Keys are phrases an
# outsider would actually type; values must be an exact subject we hold.
SUBJECT_ALIASES = {
    "approval record": "运转:CI", "run record": "运转:CI", "run history": "运转:CI",
    "core invariant": "骨架:核心不变量", "core invariants": "骨架:核心不变量",
    "the invariants": "骨架:核心不变量", "骨架": "骨架:核心不变量",
    "invariant backbone": "骨架:核心不变量", "invariants backbone": "骨架:核心不变量",
    "backbone": "骨架:核心不变量", "核心不变量": "骨架:核心不变量",
    "pacemaker": "FG-TIDA-WG0-056", "起搏器": "FG-TIDA-WG0-056",
}

EN_ALIASES = {
    "passport": "passport_subject", "identity verification": "passport_subject",
    "verifier": "verifier_declared", "verification provider": "verifier_declared",
    "scope covers": "scope_covers_act", "covered by the scope": "scope_covers_act",
    "licence": "grant_current", "license": "grant_current", "valid until": "grant_current",
    "enrolled": "grantee_enrolled", "onboarded": "grantee_enrolled",
    "jurisdiction": "jurisdiction_evidence", "cross-border": "jurisdiction_evidence",
    "sanctions list": "authority_ref", "official list": "authority_ref",
    "duplicate": "duplicate_item", "entry order": "order", "sequence": "order",
    "reason code": "stage_evidence", "decision record": "stage_evidence",
    "assertion": "claim", "asserts": "claim",
    "state version": "state_version", "version of the state": "state_version",
    "scope field": "scope_present",
    "data producer": "producer_enrolled",
    "stage evidence": "stage_evidence", "stage trace": "stage_trace",
    "stage was declared": "stage_declared", "declared stage": "stage_declared",
    "outside replay": "independent_replay", "outside replayer": "independent_replay",
    "outside run": "independent_replay", "independent replay": "independent_replay",
    "independent replayer": "independent_replay", "replayed our kit": "independent_replay",
    "replayed the kit": "independent_replay", "reproduced our numbers": "independent_replay",
    "recomputed our numbers": "independent_replay", "reran our kit": "independent_replay",
    "independent witness": "independent_replay", "no witness": "independent_replay",
    "witness for the log": "independent_replay",
    "tree size": "receipt_size_binding", "tree_size": "receipt_size_binding",
    "size binding": "receipt_size_binding", "unprotected header": "receipt_size_binding",
    "receipt size": "receipt_size_binding", "signed root": "receipt_size_binding",
    # Added 2026-12-06 with the prose-score change below. These two cards' own twin sentences named
    # the field in two words without the underscore ("registry root", "stakeholder evidence"); when
    # two prose words stopped being enough, those two sentences fell out, so the phrases are named here.
    "registry root": "registry_root", "registry authority": "registry_root",
    "stakeholder evidence": "stakeholder_evidence", "evidence from stakeholders": "stakeholder_evidence",
    # 2026-12-07: the three cards that had only the field name as their vocabulary. Six plain sentences about
    # them fell through to HUMAN (TRIAL day 62), so the words a stranger actually uses are listed here. They
    # were added only after eight sentences that must NOT match were written and checked clean - the risk of
    # this change is a false hit, not a miss, and the misses were already measured.
    "taken into the register": "inclusion", "taken into the registry": "inclusion",
    "included in their ledger": "inclusion", "included in the ledger": "inclusion",
    "inclusion in the register": "inclusion", "accepted into the register": "inclusion",
    "checked against the policy": "policy_eval", "evaluated against the policy": "policy_eval",
    "policy in force": "policy_eval", "which policy version": "policy_eval",
    "policy version judged": "policy_eval",
    "name the policy": "policy_ref", "named the policy": "policy_ref", "names the policy": "policy_ref",
    "cite a policy": "policy_ref", "policy reference": "policy_ref",
    "which policy it was decided under": "policy_ref",
}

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
    "producer": "producer_enrolled",
    "外部复跑": "independent_replay", "外部人跑过": "independent_replay", "别人跑过": "independent_replay",
}

# Fixed concept patterns: ordinary paraphrases that should land on the same card as the
# field name. Still deterministic and auditable: every pattern is listed here, and the
# selftest carries positive cases plus negative controls (scoped evidence, "in order to").
CONCEPT_PATTERNS = [
    ("claim", r"\b(guarantee|guarantees|guaranteed|never fails?|no mistakes?|always (correct|safe|compliant)|fully compliant|complete compliance|zero risk|foolproof|100%\s*(safe|compliant|correct)|ensures? (full )?compliance|eliminates? all risk)\b", 3),
    ("duplicate_item", r"\b(booked twice|same item twice|double[- ]counted|counted twice|duplicate booking)\b", 2),
    ("scope_covers_act", r"\b(inside|outside|beyond|within) (the )?scope\b|\b(scope|permission) covers (this|the) (act|action|operation)\b", 2),
    ("authority_ref", r"\b(which clause|authori[sz]ing clause|legal basis|clause allows|authority clause)\b", 2),
    ("stage_evidence", r"\b(evidence|proof) (for|at) (each|this|the) stage\b|\bstage[- ]by[- ]stage evidence\b", 2),
    ("verifier_declared", r"\b(external verifier|verifier conforms|checker version|verification tool version)\b", 2),
    ("independent_replay", r"\b(third[- ]party|outside team|someone else) (ran|reran|reproduced|recomputed)\b|\bindependent(ly)? (ran|reran|reproduced|verified)\b", 2),
    ("order", r"\b(events?|entries|records?) (out of order|in the wrong order|sequence is legal|order is legal)\b|\bwrong event order\b", 2),
    ("receipt_size_binding", r"\b(tree size|signed root|receipt size) (changed|mismatch|does not match|doesn't match)\b", 2),
    # "signed and verified" with nothing named is the sentence a policy engine's own docs admit to:
    # the signature covers the decision and the timestamp, not the act, the moment, or the authority.
    # The lookahead keeps the pattern off a sentence that does name what was verified.
    ("scope_present", r"\b(signed and verified|verified and signed|signature verified|fully verified)\b(?!.*\b(scope|against|what was verified|which bytes)\b)", 2),
    # A document that names its own limit is making a scope statement, and a scope statement is what
    # GAP-07 exists for. Without this pattern such a sentence fell to HUMAN, which was the wrong answer:
    # the writer had already told us what the evidence does not cover.
    ("scope_present", r"\b(does not|doesn't|do not|cannot|can ?not)\b[^.]{0,90}\b(independently )?prove\b", 2),
]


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


def _phrase(key, text):
    """Whole-word match for an alias key, so 'passporting' never counts as 'passport'."""
    return re.search(r"(?<![a-z0-9])" + re.escape(key) + r"(?:s|es)?(?![a-z0-9])", text) is not None


def match(text, gaps, subjects):
    words, cjk = tokens(text)
    hits = []
    low = text.lower()
    for row in gaps:
        field = row["field"]
        en = (row.get("why_undecidable_en", "") + " " + row.get("our_equivalent_en", "")).lower()
        score = 0
        if re.search(r"(?<![a-z0-9_])" + re.escape(field.lower()) + r"(?![a-z0-9_])", low):
            # A field name is the most precise word a reader can use, so naming it scores full
            # weight even when it is short. Two of the nineteen fields are five letters ("claim",
            # "order") and were previously down-weighted to 1, so "the claim field is never
            # checked" matched nothing at all. Short field names still need the word "field"
            # (or 字段) beside them, because "in order to" must never reach GAP-12.
            if len(field) >= 6 or re.search(r"field|字段", low):
                score += 3
            else:
                score += 1
        for en_key, en_field in EN_ALIASES.items():
            if en_field == field and _phrase(en_key, low):
                score += 2
        # Words from the card's own prose are the weakest signal, and one word decides nothing: three
        # distinct words score 2, and anything less scores 1. Two ordinary words used to be enough,
        # which is how a sentence about a signature binding a decision landed on GAP-21 (tree size):
        # "receipt" and "signed" both sit in that card's text. Naming the field, or a phrase in the
        # alias table, is still what carries a card.
        bag = 0
        for w in words:
            if w in STOP or len(w) < 6:
                continue
            if w in en:
                bag += 1
        if bag >= 3:
            score += 2
        elif bag >= 1:
            score += 1
        for zh, mapped in ZH_ALIASES.items():
            if mapped == field and any(zh in c for c in cjk):
                score += 2
        for concept_field, pattern, weight in CONCEPT_PATTERNS:
            if concept_field == field and re.search(pattern, low):
                score += weight
        if score >= 2:
            hits.append((score, row))
    hits.sort(key=lambda x: -x[0])
    seen, cards = set(), []
    for _, row in hits:
        if row["card"] not in seen:
            seen.add(row["card"])
            cards.append(row)

    subj_hits = [s for s in subjects if any(w in s.lower() for w in words) or any(c in s for c in cjk)]
    for phrase, subject in SUBJECT_ALIASES.items():
        if _phrase(phrase, low) and any(subject in s for s in subjects) and subject not in subj_hits:
            subj_hits.append(subject)
    subj_seen, subj = set(), []
    for x in subj_hits:
        if x not in subj_seen:
            subj_seen.add(x)
            subj.append(x)
    return cards, subj_hits


MAX_TEXT = 8000   # longer than this gets one fixed answer instead of a scan


def missing_inputs(text):
    """What the issue did not bring, said in the reply instead of only in the template.

    The template asks for evidence and a negative control and nobody has to fill either in; the reply used
    to answer a bare sentence and never say that half of what a human needs was absent. Asking for it in a
    template nobody is held to is not asking.
    """
    t = (text or "").lower()
    out = []
    if not (re.search(r"https?://", t) or re.search(r"evidence\s*:", t) or "evidence line" in t
            or re.search(r"hash\b", t) or "expected output" in t or "result=" in t):
        out.append("an evidence line - a link, a command, an expected output, or a hash")
    if not ("negative control" in t or "must be rejected" in t or "should be rejected" in t
            or "control:" in t):
        out.append("a negative control - a case that must be rejected")
    return out


def _finish(kind, body, text):
    """Every reply goes through here, so the missing-parts line cannot be forgotten in one branch."""
    miss = missing_inputs(text)
    if miss and kind != "unknown-empty":
        body = list(body)
        i = body.index(MACHINE_STAMP) if MACHINE_STAMP in body else len(body)
        both = len(miss) == 2
        body[i:i] = ["", "**What this issue did not bring:** " + "; ".join(miss) + ". " +
                     ("This reply judges neither, and cannot: a person needs them." if both else
                      "This reply does not judge it, and cannot: a person needs it."), ""]
    return kind, (chr(10) if kind == "unknown-human" else "\n").join(body)


def reply(text, gaps, subjects, records_path):
    """Four fixed formats, one per outcome. Shape never varies inside a kind."""
    if len(text) > MAX_TEXT:
        body = ["### `HUMAN` — I read too much", "",
                "| What happened | What to do |", "|---|---|",
                "| the text is %d characters, over the %d limit | send one sentence, or one clause, per issue |" % (len(text), MAX_TEXT),
                "", "**Next:** cut it to the one claim you want looked at.", "", MACHINE_STAMP, "", footer(len(gaps))]
        return _finish("unknown-human", body, text)

    cards, subj = match(text, gaps, subjects)

    # A claim carrying retrievable evidence (a link plus a command or an expected output)
    # is checkable first: route SUBJECT, not GAP. Bench issue #20, 2026-12-04.
    low = text.lower()
    if re.search(r"https?://", low) and re.search(r"python|result=|expected", low):
        cards, subj = [], (subj or ["checkable-claim"])

    if not text.strip():
        body = [
            "### `EMPTY` — I read nothing",
            "",
            "| What to put in | Example |",
            "|---|---|",
            "| the object you want looked at | a clause (`B.3.2`), a case id (`fx_md_class3_pacemaker_vigilance`), or one behaviour |",
            "",
            "**Next:** edit this issue with one object, then it lands in `GAP`, `SUBJECT`, or `HUMAN`.",
            "",
            MACHINE_STAMP, "", footer(len(gaps)),
        ]
        return _finish("unknown-empty", body, text)

    if cards:
        rows = ["| Gap | Field | Why we cannot decide | Who could close it | What we have |",
                "|---|---|---|---|---|"]
        for r in cards[:3]:
            rows.append("| `%s` | `%s` | %s | %s | %s |" % (
                r["card"], r["field"],
                (r.get("why_undecidable_en") or "not written down").replace("|", "/"),
                (r.get("who_could_close_en") or "not named").replace("|", "/"),
                (r.get("our_equivalent_en") or "none").replace("|", "/")))
        body = [
            "### `GAP` — this lands on a gap we already admit",
            "",
            "**What this means:** we admit the gap, we cannot close it here, and the row names who can.",
            "",
        ] + rows + [
            "",
            "**Next:** [full table of all %d cards →](../blob/main/gap-cards/gap_cards.md) · or rerun `python gap-cards/gap_cards.py --selftest`" % len(gaps),
            "",
            "This is not a finding about your work. It is a statement about our own coverage.",
            "",
            MACHINE_STAMP, "", footer(len(gaps)),
        ]
        return _finish("known-gap", body, text)

    if subj:
        rows = ["| Subject | Pull the whole history |", "|---|---|"]
        for s in subj[:3]:
            rows.append("| `%s` | `python dossier/approval_dossier.py --records %s --subject '%s' --out out/x` |"
                        % (s, records_path, s))
        body = [
            "### `SUBJECT` — we hold records for this",
            "",
        ] + rows + [
            "",
            "**Next:** run the command in the row. It rebuilds the dossier from the records and prints its digest, so you can compare before and after.",
            "",
            "A subject appearing here means records exist. It does not mean they were reviewed or signed.",
            "",
            MACHINE_STAMP, "", footer(len(gaps)),
        ]
        return _finish("known-subject", body, text)

    body = [
        "### `HUMAN` — nothing matched, a person has to look",
        "",
        "| What a human needs | Why | Example |",
        "|---|---|---|",
        "| the object | without it the sentence cannot be addressed | `B.3.2` / `fx_md_class3_pacemaker_vigilance` / one behaviour |",
        "| where the evidence sits | a claim with no location cannot be rerun | `dossier/out/core/dossier.json` line 12, or a command and its output |",
        "| how far you can go | decides whether this can ever become a witness record | just this sentence / I reran it / I will witness independently |",
        "",
        "**Next:** edit this issue with those three lines. Until then:",
        "",
        "> This creates no record and counts as no coverage.",
        "",
        MACHINE_STAMP, "", footer(len(gaps)),
    ]
    return _finish("unknown", body, text)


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
    checks["unknown_goes_to_a_human"] = k3 == "unknown" and "`HUMAN`" in t3
    k4, t4 = reply("", gaps, subjects, "records/all.jsonl")
    checks["empty_asks_for_object"] = k4 == "unknown-empty" and "`EMPTY`" in t4
    alltext = t1 + t2 + t3 + t4
    k5, t5 = reply("the stage_evidence field is never checked\n\nEvidence: https://example.org/x "
                   "python probe.py --selftest result=PASS\nNegative control: a forged receipt must be rejected",
                   gaps, subjects, "records/all.jsonl")
    checks["a_bare_sentence_is_told_what_it_did_not_bring"] = (
        "did not bring" in t1 and "evidence line" in t1 and "negative control" in t1)
    checks["a_full_issue_is_not_nagged"] = "did not bring" not in t5
    checks["never_claims_a_verdict"] = "not a verdict" in alltext.lower() and "not a review" in alltext.lower()
    checks["states_its_permissions"] = alltext.count("May not") == 4 and "approve" in alltext
    checks["one_shape_per_outcome"] = all("### `" in x for x in (t1, t2, t3, t4))
    # The entry names a count. A count typed into a string drifts; these two lines make the
    # drift visible -- the real table, and a two-card stand-in that must say two.
    checks["the_entry_counts_the_cards_it_holds"] = (
        ("the %d gap cards" % len(gaps)) in t1
        and ("all %d cards" % len(gaps)) in t1
        and ("the %d gap cards" % len(gaps)) in t3)
    _two = [{"card": "GAP-1", "field": "a"}, {"card": "GAP-2", "field": "b"}]
    _k, _t = reply("a field is never checked", _two, [], "records/all.jsonl")
    checks["a_smaller_table_is_counted_as_smaller"] = "the 2 gap cards" in _t and "all 2 cards" in _t
    checks["table_in_every_reply"] = all("|---|" in x for x in (t1, t2, t3, t4))
    checks["deterministic"] = reply("stage_evidence", gaps, subjects, "records/all.jsonl")[1] == \
                               reply("stage_evidence", gaps, subjects, "records/all.jsonl")[1]
    # TRY.md promises three answers by name. Each sentence below is copied from that table, so a
    # document that drifts from the matcher fails here instead of in a stranger's first minute.
    try:
        try_md = open(os.path.join(HERE, "TRY.md"), encoding="utf-8").read()
    except OSError:
        try_md = ""
    for sentence, want, label in (
            ("the `stage_evidence` field is never checked for a pacemaker case", "`GAP`", "try_gap_example"),
            ("show me everything you hold on the invariant backbone", "`SUBJECT`", "try_subject_example"),
            ("our vendor sends us a PDF and we trust it", "`HUMAN`", "try_human_example")):
        checks[label] = (sentence in try_md) and (want in reply(sentence, gaps, subjects, "records/all.jsonl")[1])

    # Improvement list item 3 (2026-12-04): two wordings of one gap must land on one card, and
    # two different gaps in one sentence must stay two cards. Every sentence below is built from
    # the card table itself, never typed by hand, so a field rename fails here rather than in a
    # stranger's first minute. The two-gap sentence is the negative test: a matcher that merged
    # near-duplicates by wording alone would print one card where two are due.
    aliases_by_field = {}
    for key, field in EN_ALIASES.items():
        aliases_by_field.setdefault(field, []).append(key)
    names_field, one_wording = {}, {}
    for row in gaps:
        cards_field = [r["card"] for r in match("the %s field is never checked" % row["field"],
                                                gaps, subjects)[0]]
        names_field[row["card"]] = row["card"] in cards_field
        for alias in aliases_by_field.get(row["field"], [])[:1]:
            cards_alias = [r["card"] for r in match("we never look at %s" % alias, gaps, subjects)[0]]
            one_wording[row["card"]] = cards_alias == [row["card"]]
    cross = [r["card"] for r in match("the entry order and the jurisdiction are never checked",
                                      gaps, subjects)[0]]
    checks["field_name_reaches_its_card"] = all(names_field.values()) and len(names_field) == len(gaps)
    checks["near_duplicate_same_card"] = len(one_wording) >= 10 and all(one_wording.values())
    checks["different_gaps_stay_different_cards"] = cross == ["GAP-12", "GAP-17"]
    checks["cards_never_repeat_in_one_match"] = cross == list(dict.fromkeys(cross))
    concept_cases = (
        ("our tool guarantees no mistakes", "GAP-04"),
        ("the same item was booked twice", "GAP-02"),
        ("is this action inside the scope", "GAP-11"),
        ("which clause allows this", "GAP-10"),
        ("we need proof for each stage", "GAP-14"),
        ("a third party reran it", "GAP-20"),
        ("the receipt is signed and verified", "GAP-07"),
    )
    checks["concept_paraphrases_hit_cards"] = all(
        card in [r["card"] for r in match(sentence, gaps, subjects)[0]]
        for sentence, card in concept_cases)
    checks["concept_negative_controls"] = (
        match("in order to check the record", gaps, subjects)[0] == []
        and reply("our tool guarantees no mistakes https://example.com python expected PASS",
                  gaps, subjects, "records/all.jsonl")[0] == "known-subject")
    # 2026-12-06: the first sentence we ever took from a neighbour. It is about a signature binding a
    # decision and a timestamp, and it used to land on GAP-21 (tree size) because "receipt" and "signed"
    # both sit in that card's prose. The bag cap fixed it; this case keeps it fixed.
    checks["a_neighbours_binding_sentence_does_not_reach_the_size_card"] = "GAP-21" not in [
        r["card"] for r in match(
            "A valid receipt proves that the selected private key signed the exact recorded decision "
            "and timestamp for the recorded subject/action.", gaps, subjects)[0]]

    # 2026-12-06: the page now says how many of the cards can be reached by ordinary words. Both numbers
    # come off the tables, and every listed phrase is run through match(), so a table edit that strands a
    # phrase fails here instead of on a stranger's first sentence.
    vocab = {}
    for phrase, field in EN_ALIASES.items():
        vocab.setdefault(field, []).append(phrase)
    concept_keys = {row[0] for row in CONCEPT_PATTERNS}
    plain_fields = {f for f in vocab} | (concept_keys & {c["field"] for c in gaps})
    checks["every_listed_alias_lands_on_its_card"] = all(
        field in [r["field"] for r in match("we never look at the " + phrase, gaps, subjects)[0]]
        for field, phrases in vocab.items() for phrase in phrases)
    # 2026-12-07: the three cards that were named on the pages as reachable only by field name now have words.
    # The page carries both facts - the old hole and the fix - so what is pinned here is the state: every card
    # has at least one phrase that is not its field name, and the sentences we wrote for the three land.
    checks["every_card_can_be_reached_without_its_field_name"] = all(
        vocab.get(c["field"]) or c["field"] in concept_keys for c in gaps)
    checks["the_six_sentences_that_used_to_fall_through_now_land"] = all(
        card in [r["card"] for r in match(sentence, gaps, subjects)[0]]
        for sentence, card in [
            ("we cannot show that our result was included in their ledger", "GAP-03"),
            ("nothing proves the item was taken into the register", "GAP-03"),
            ("the rule was checked against the policy in force that day", "GAP-22"),
            ("we cannot show which policy version judged the request", "GAP-22"),
            ("the record does not name the policy it was decided under", "GAP-23"),
            ("we cite a policy but never say which one", "GAP-23")])
    # The eight sentences written BEFORE the aliases were added, and clean at that time. They are the price of
    # the change: every word added is a chance to catch a sentence that is not about the gap at all.
    checks["the_eight_sentences_that_must_not_match_still_do_not"] = all(
        not match(sentence, gaps, subjects)[0] for sentence in [
            "in order to check the record",
            "the record was checked in order to confirm it",
            "we filed the form and waited",
            "the artefact was signed and verified against the published key",
            "the policy was published in 2019",
            "the register of companies lists our address",
            "we registered the domain last week",
            "the version of the software is 2.1"])
    checks["the_field_only_count_is_the_rest_of_the_table"] = (
        len([c for c in gaps if c["field"] not in plain_fields]) ==
        len([c for c in gaps if not vocab.get(c["field"]) and c["field"] not in concept_keys]))

    # Compact on purpose: the acceptance station keeps only the last 1200 characters of stdout, and a
    # pretty-printed object passed that line as checks were added (2026-12-07), which broke the station
    # in CI while the matcher was fine. The size of this note is not worth a JSONDecodeError.
    print(json.dumps({"ok": all(checks.values()), "checks": checks}, ensure_ascii=False,
                     separators=(",", ":")))
    return 0 if all(checks.values()) else 1

def concept_rate():
    """False-match rate of the fixed concept patterns, on the case set this file ships with.

    The case set is small and it was labelled by the author of the patterns, so the number below is
    an upper bound on how good we think we are, not a measurement by anyone else. It exists because
    "we added semantic matching" without a miss rate is the same as no matching at all.
    """
    gaps = load_json(os.path.join(HERE, "gap-cards", "gap_cards.json"))
    recs = [json.loads(l) for l in open(os.path.join(HERE, "records", "all.jsonl"), encoding="utf-8") if l.strip()]
    subjects = sorted({r.get("subject") for r in recs if r.get("subject")})
    positive = [
        ("our tool guarantees no mistakes", "GAP-04"),
        ("the same item was booked twice", "GAP-02"),
        ("is this action inside the scope", "GAP-11"),
        ("which clause allows this", "GAP-10"),
        ("we need proof for each stage", "GAP-14"),
        ("a third party reran it", "GAP-20"),
        ("the receipt is signed and verified", "GAP-07"),
    ]
    negative = [
        "in order to check the record",
        "the record was checked in order to confirm it",
        "we filed the form and waited",
        "the artefact was signed and verified against the published key",
    ]
    hits = 0
    misses = []
    for sentence, card in positive:
        got = [r["card"] for r in match(sentence, gaps, subjects)[0]]
        if card in got:
            hits += 1
        else:
            misses.append({"sentence": sentence, "expected": card, "got": got})
    false_matches = []
    for sentence in negative:
        got = [r["card"] for r in match(sentence, gaps, subjects)[0]]
        if got:
            false_matches.append({"sentence": sentence, "matched": got})
    out = {
        "case_set": "the fixed set inside probe.py, negatives included",
        "positive_cases": len(positive),
        "positive_hits": hits,
        "negative_controls": len(negative),
        "false_matches": len(false_matches),
        "false_match_rate": round(len(false_matches) / len(negative), 3),
        "misses": misses,
        "false_match_examples": false_matches,
        "labelled_by": "the author of the patterns, not by an outsider",
        "honesty_note": ("one negative control was reworded after it matched a field name ('receipt' "
                         "appears in receipt_size_binding). That is the weakness this number measures: "
                         "the matcher is a field and pattern match, so any sentence carrying a field "
                         "word can land on a card, and a rewording can move the rate"),
        "not_claimed": "this is not a benchmark of semantic understanding; the set is small and self-labelled",
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if hits == len(positive) and not false_matches else 1


def vocab_coverage():
    """Which of the cards can be reached by ordinary words, and which only by our spelling of the field.

    The tables above are the vocabulary: EN_ALIASES maps a phrase an outsider would actually type onto a
    field, CONCEPT_PATTERNS does the same for paraphrases. A card that has neither can only be reached by
    typing the field name with its underscore - which a stranger does not know. Parsing the tables is not
    the measurement, so every alias phrase is also run through match() and the landings are counted.
    """
    gaps = load_json(os.path.join(HERE, "gap-cards", "gap_cards.json"))
    recs = [json.loads(l) for l in open(os.path.join(HERE, "records", "all.jsonl"), encoding="utf-8") if l.strip()]
    subjects = sorted({r.get("subject") for r in recs if r.get("subject")})
    aliases = {}
    for phrase, field in EN_ALIASES.items():
        aliases.setdefault(field, []).append(phrase)
    concept = {row[0] for row in CONCEPT_PATTERNS}
    rows = []
    for c in gaps:
        field = c["field"]
        phrases = sorted(aliases.get(field, []))
        has_concept = field in concept
        rows.append({"card": c["card"], "field": field, "phrases": phrases,
                     "concept": has_concept, "plain": bool(phrases) or has_concept})
    plain = [r for r in rows if r["plain"]]
    only_field = [r for r in rows if not r["plain"]]
    landings = []
    wide = []
    reached = 0
    for r in rows:
        for phrase in r["phrases"]:
            got = [x["card"] for x in match("we never look at the " + phrase, gaps, subjects)[0]]
            reached += len(got)
            if r["card"] not in got:
                landings.append({"phrase": phrase, "expected": r["card"], "got": got})
            if len(set(got)) > 1:
                wide.append({"phrase": phrase, "listed_for": r["card"], "also": sorted(set(got) - {r["card"]})})
    out = {
        "cards": len(rows),
        "reachable_in_ordinary_words": len(plain),
        "reachable_only_by_typing_the_field_name": len(only_field),
        "field_only_cards": [{"card": r["card"], "field": r["field"]} for r in only_field],
        "alias_phrases_tried": sum(len(r["phrases"]) for r in rows),
        "alias_phrases_that_landed_on_their_card": sum(len(r["phrases"]) for r in rows) - len(landings),
        "alias_phrases_that_did_not": landings,
        # One phrase carrying several cards is not a failure of the table: a sentence can ask about two
        # things at once. It is a measure of how much of the list a single sentence can touch, so the
        # number is printed instead of being kept out of sight.
        "cards_matched_per_phrase": round(reached / max(1, sum(len(r["phrases"]) for r in rows)), 2),
        "phrases_that_reach_more_than_one_card": wide,
        "labelled_by": "us - the words are the ones we wrote into the tables, not words a stranger wrote",
        "not_claimed": ("this counts phrases, not people: a card with five listed phrases is not five times "
                        "easier to reach, and a phrase we listed can be one nobody would say"),
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if not landings else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", default="")
    ap.add_argument("--text-file", default="")
    ap.add_argument("--out", default="")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--concept-rate", action="store_true")
    ap.add_argument("--vocab", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if a.concept_rate:
        return concept_rate()
    if a.vocab:
        return vocab_coverage()
    if a.text_file:
        with open(a.text_file, encoding="utf-8", errors="replace") as f:
            a.text = f.read()
    gaps = load_json(os.path.join(HERE, "gap-cards", "gap_cards.json"))
    recs = [json.loads(l) for l in open(os.path.join(HERE, "records", "all.jsonl"), encoding="utf-8") if l.strip()]
    subjects = sorted({r.get("subject") for r in recs if r.get("subject")})
    kind, body = reply(a.text, gaps, subjects, "records/all.jsonl")
    if a.out:
        os.makedirs(a.out, exist_ok=True)
        open(os.path.join(a.out, "reply.md"), "w", encoding="utf-8").write(body + "\n")
        open(os.path.join(a.out, "probe.json"), "w", encoding="utf-8").write(
            json.dumps({"kind": kind, "matched_cards": [r["field"] for r in match(a.text, gaps, subjects)[0]]},
                       ensure_ascii=False, indent=2) + "\n")
    print(kind)
    if not a.out:
        print("(no files written; pass --out DIR to get reply.md)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
