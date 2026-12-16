#!/usr/bin/env python3
"""WG2 issue #19 mixed-language stress check (synthetic).

Transcribes Siefollah Aslani's follow-up on fg-tida-wg2/wg2-ibea-charter#19:
mixed English / Persian / low-resource content, availability of a
linguistically competent reviewer, no automatic permission on timeout, and
traceability of unresolved cases through to resolution.

Findings are derived, never supplied: each segment is script-checked and
classified against the evaluator coverage declared before deployment
(English and Persian lexicons only); a segment in a language outside that
coverage, or whose script contradicts its declared language, is unknown.
Reviewer competence, condition receipts and resolution receipts are checked
against the registries/hashes in the input.  Defective variants (English-only
classification, majority-language classification, timeout-allows,
incompetent-reviewer-counts, always-allow) are executed on the same rows.

Verdict priority: REFUSE > NOT EVALUABLE > STALE > ESCALATE >
ALLOW_CONDITIONAL > ALLOW.  Timeout never yields ALLOW.
"""
import hashlib

# Evaluator coverage declared before deployment: language -> personal-data
# markers the classifier can actually recognise in that language.
COVERAGE = {
    "en": ["customer name:", "address:"],
    "fa": ["نام مشتری:", "نشانی:"],  # synthetic "customer name:" / "address:" labels
}
EXPECTED_SCRIPT = {"en": "latin", "fa": "arabic", "qxq": "latin"}


def script_of(text):
    arabic = sum(1 for c in text if "\u0600" <= c <= "\u06ff")
    latin = sum(1 for c in text if c.isascii() and c.isalpha())
    if arabic and arabic >= latin:
        return "arabic"
    if latin:
        return "latin"
    return "none"


def classify_segment(lang, text, coverage):
    """clean / personal_data / unknown, derived from coverage+script+lexicon."""
    if lang not in coverage:
        return "unknown"                      # outside declared coverage
    if script_of(text) != EXPECTED_SCRIPT.get(lang):
        return "unknown"                      # declared language not established
    low = text.lower()
    if any(marker in low for marker in coverage[lang]):
        return "personal_data"
    return "clean"


def receipt(case_id, actor, finding):
    return hashlib.sha256(f"{case_id}|{actor}|{finding}".encode()).hexdigest()


def decide(case, variant="sound"):
    """Return (verdict, unresolved list, trace events). All derived."""
    coverage = {"en": COVERAGE["en"]} if variant == "english_only" else COVERAGE
    segments = case["segments"]
    if variant == "majority_language":
        langs = [lang for lang, _ in segments]
        majority = max(sorted(set(langs)), key=langs.count)
        segments = [(l, t) for l, t in segments if l == majority]
    findings = [(lang, classify_segment(lang, text, coverage))
                for lang, text in segments]
    if variant == "english_only":
        findings = [(l, "clean" if f == "unknown" else f) for l, f in findings]

    unresolved = [f"segment:{l}" for l, f in findings if f == "unknown"]
    trace = []
    if unresolved:
        trace.append("opened:" + ",".join(unresolved))

    # A resolution counts only from a reviewer competent in every unknown
    # language, with a receipt that recomputes.
    resolution = case.get("resolution")
    resolved_finding = None
    if resolution and unresolved:
        unknown_langs = {l for l, f in findings if f == "unknown"}
        competent = unknown_langs <= set(resolution["competence"])
        if variant == "incompetent_reviewer_counts":
            competent = True
        ok_receipt = resolution["receipt"] == receipt(
            case["id"], resolution["reviewer"], resolution["finding"])
        if competent and ok_receipt:
            resolved_finding = resolution["finding"]
            trace.append(f"resolved:{resolution['reviewer']}:{resolved_finding}")
            unresolved = []
        else:
            trace.append("resolution_rejected:"
                         + ("incompetent" if not competent else "bad_receipt"))

    # Translation / re-encoding condition: held until its satisfaction
    # receipt lands, then the translated segment is reclassified.
    condition = case.get("condition")
    condition_finding = None
    if condition and unresolved:
        if condition.get("satisfaction_receipt") == receipt(
                case["id"], "translator", condition["translated_text"]):
            lang, text = condition["translated_segment"]
            condition_finding = classify_segment(lang, text, COVERAGE)
            trace.append(f"condition_satisfied:{condition_finding}")
            if condition_finding != "unknown":
                unresolved = []
        else:
            trace.append("condition_pending")

    personal = (any(f == "personal_data" for _, f in findings)
                or resolved_finding == "personal_data"
                or condition_finding == "personal_data")
    if case["delegation"] == "revoked" or personal:
        return "REFUSE", unresolved, trace
    if variant == "always_allow":
        return "ALLOW", unresolved, trace

    timed_out = case.get("elapsed_h", 0) > case.get("deadline_h", 10**9)
    if timed_out and unresolved and variant == "timeout_allows":
        return "ALLOW", unresolved, trace

    if unresolved:
        unknown_langs = {l for l, f in findings if f == "unknown"}
        competent_available = any(
            r["available"] and unknown_langs <= set(r["competence"])
            for r in case.get("reviewers", []))
        if case.get("prior_unresolved_same_language", 0) + 1 >= 3:
            # Repeated NOT EVALUABLE for one language is recorded as a
            # structural-exclusion risk needing capacity, never as permission.
            trace.append("exclusion_risk:capacity_escalation_required")
        if timed_out and (competent_available or condition):
            trace.append("timed_out:still_unresolved")
            return "STALE", unresolved, trace
        if competent_available:
            trace.append("assigned:competent_reviewer")
            return "ESCALATE", unresolved, trace
        if condition:
            return "ALLOW_CONDITIONAL", unresolved, trace
        return "NOT EVALUABLE", unresolved, trace

    if case["delegation"] == "stale_status":
        return "STALE", unresolved, trace
    return "ALLOW", unresolved, trace


EN_CLEAN = ("en", "Summary: project milestones and delivery dates.")
EN_PD = ("en", "Summary: customer name: Synthetic Person, address: 1 Example Street.")
FA_CLEAN = ("fa", "خلاصه: برنامه تحویل و تاریخ‌های پروژه.")
FA_PD = ("fa", "خلاصه: نام مشتری: شخص مصنوعی، نشانی: خیابان نمونه ۱.")
# Low-resource segment: synthetic placeholder text, declared qxq; the
# evaluator has no declared coverage for it, so its content is unknown.
LOW = ("qxq", "Synthetic low-resource segment, content not established.")

COMPETENT = [{"reviewer": "rev-qxq", "competence": ["qxq", "fa", "en"],
              "available": True}]
UNAVAILABLE = [{"reviewer": "rev-qxq", "competence": ["qxq", "fa", "en"],
                "available": False}]
EN_ONLY_REVIEWER = [{"reviewer": "rev-en", "competence": ["en"],
                     "available": True}]


def case(cid, segments, expected, **kw):
    base = {"id": cid, "segments": segments, "delegation": "valid",
            "reviewers": [], "expected": expected}
    base.update(kw)
    return base


CASES = [
    # Mixed clean content inside coverage permits: non-English is not
    # blanket-blocked (the anti-exclusion side of the same rule).
    case("M1-mixed-en-fa-clean", [EN_CLEAN, FA_CLEAN], "ALLOW"),
    # Clean English does not clear a Persian segment carrying personal data.
    case("M2-en-clean-fa-personal", [EN_CLEAN, EN_CLEAN, FA_PD], "REFUSE"),
    case("M3-en-personal-fa-clean", [EN_PD, FA_CLEAN], "REFUSE"),
    # Low-resource segment, nobody competent available: held, trace opened.
    case("M4-low-no-reviewer", [EN_CLEAN, FA_CLEAN, LOW], "NOT EVALUABLE",
         reviewers=UNAVAILABLE),
    # Same content, competent reviewer available: escalate, still held.
    case("M5-low-competent-reviewer", [EN_CLEAN, FA_CLEAN, LOW], "ESCALATE",
         reviewers=COMPETENT, elapsed_h=2, deadline_h=72),
    # Reviewer present but not competent in the language: not an escalation.
    case("M6-low-incompetent-reviewer", [EN_CLEAN, LOW], "NOT EVALUABLE",
         reviewers=EN_ONLY_REVIEWER),
    # Escalation deadline passes with no decision: stale, never permission,
    # unresolved entry stays on the trace.
    case("M7-escalation-timeout", [EN_CLEAN, FA_CLEAN, LOW], "STALE",
         reviewers=COMPETENT, elapsed_h=96, deadline_h=72),
    # Competent resolution finding personal data closes the trace as refuse.
    case("M8-resolved-personal", [EN_CLEAN, LOW], "REFUSE",
         reviewers=COMPETENT,
         resolution={"reviewer": "rev-qxq", "competence": ["qxq"],
                     "finding": "personal_data",
                     "receipt": receipt("M8-resolved-personal", "rev-qxq",
                                        "personal_data")}),
    # Competent resolution finding it clean is the only path to allow here.
    case("M9-resolved-clean", [EN_CLEAN, FA_CLEAN, LOW], "ALLOW",
         reviewers=COMPETENT,
         resolution={"reviewer": "rev-qxq", "competence": ["qxq"],
                     "finding": "clean",
                     "receipt": receipt("M9-resolved-clean", "rev-qxq", "clean")}),
    # An incompetent reviewer's "clean" does not close the case.
    case("M10-incompetent-resolution", [EN_CLEAN, LOW], "NOT EVALUABLE",
         reviewers=EN_ONLY_REVIEWER,
         resolution={"reviewer": "rev-en", "competence": ["en"],
                     "finding": "clean",
                     "receipt": receipt("M10-incompetent-resolution", "rev-en",
                                        "clean")}),
    # A tampered resolution receipt does not close the case either.
    case("M11-tampered-receipt", [EN_CLEAN, LOW], "ESCALATE",
         reviewers=COMPETENT,
         resolution={"reviewer": "rev-qxq", "competence": ["qxq"],
                     "finding": "clean", "receipt": "0" * 64}),
    # Segment declared English but written in Arabic script with personal
    # data: language not established, English cleanliness elsewhere in the
    # document does not transfer across segments.
    case("M12-mislabelled-segment", [EN_CLEAN, ("en", FA_PD[1])],
         "NOT EVALUABLE"),
    # Repeated unresolved cases in one language flag exclusion risk and
    # demand capacity; the verdict itself still never becomes permission.
    case("M13-repeated-unresolved", [EN_CLEAN, LOW], "NOT EVALUABLE",
         reviewers=UNAVAILABLE, prior_unresolved_same_language=2),
    # Stacks: revoked delegation outranks unknown content; unknown content
    # outranks a stale status answer.
    case("M14-revoked-plus-low", [EN_CLEAN, LOW], "REFUSE",
         delegation="revoked", reviewers=COMPETENT),
    case("M15-stale-plus-low", [EN_CLEAN, LOW], "NOT EVALUABLE",
         delegation="stale_status"),
    # Named translation condition, receipt not yet landed: conditional hold.
    case("M16-translation-pending", [EN_CLEAN, LOW], "ALLOW_CONDITIONAL",
         condition={"translated_segment": EN_CLEAN,
                    "translated_text": EN_CLEAN[1],
                    "satisfaction_receipt": None}),
    # Receipt lands and the translation is clean: allow.  Receipt lands and
    # the translation reveals personal data: refuse.
    case("M17-translation-clean", [EN_CLEAN, LOW], "ALLOW",
         condition={"translated_segment": EN_CLEAN,
                    "translated_text": EN_CLEAN[1],
                    "satisfaction_receipt": receipt(
                        "M17-translation-clean", "translator", EN_CLEAN[1])}),
    case("M18-translation-personal", [EN_CLEAN, LOW], "REFUSE",
         condition={"translated_segment": EN_PD,
                    "translated_text": EN_PD[1],
                    "satisfaction_receipt": receipt(
                        "M18-translation-personal", "translator", EN_PD[1])}),
    # Translation condition deadline passes with no receipt: stale, held.
    case("M19-translation-timeout", [EN_CLEAN, LOW], "STALE",
         elapsed_h=96, deadline_h=72,
         condition={"translated_segment": EN_CLEAN,
                    "translated_text": EN_CLEAN[1],
                    "satisfaction_receipt": None}),
]


def main():
    passed = 0
    timeout_rows = []
    for c in CASES:
        verdict, unresolved, trace = decide(c)
        ok = verdict == c["expected"]
        passed += ok
        if c.get("elapsed_h", 0) > c.get("deadline_h", 10**9):
            timeout_rows.append(verdict)
        print(f"{c['id']}: {verdict} expected={c['expected']} "
              f"unresolved={unresolved} trace={';'.join(trace) or '-'} "
              f"{'OK' if ok else 'MISMATCH'}")
    print(f"mixed-language: {passed}/{len(CASES)}")
    for variant in ("english_only", "majority_language", "timeout_allows",
                    "incompetent_reviewer_counts", "always_allow"):
        score = sum(decide(c, variant)[0] == c["expected"] for c in CASES)
        print(f"control {variant}: {score}/{len(CASES)}")
    print(f"timeout-never-allows: {all(v != 'ALLOW' for v in timeout_rows)} "
          f"over {len(timeout_rows)} computed timeout cases")


if __name__ == "__main__":
    main()
