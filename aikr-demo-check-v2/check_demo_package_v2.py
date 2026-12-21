#!/usr/bin/env python3
"""Adjudicate a demonstration package against the AIKR 11-criterion note.

Version 2 collects every finding instead of returning at the first failure,
so a stacked case shows all of its problems at once.  Verdicts are computed
from record fields and recomputed digests, never pre-assigned.

Core four values, priority REFUSE > NOT EVALUABLE > STALE > ALLOW.
With --six, two further outcomes are available for complete-evidence cases:
ALLOW_CONDITIONAL (a named condition must be met and receipted first) and
ESCALATE (evidence is complete, policy requires a named human decision).
Timeout never turns either into ALLOW.
"""
import hashlib
import json
import sys

CURRENT_GUIDELINE = "v2"
KNOWN_GUIDELINES = {"v1", "v2"}
REQUIRED_CRITERIA = set(range(1, 12))


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def adjudicate(rec, six=False):
    refuse, not_evaluable, stale, escalate, conditional = [], [], [], [], []

    # Evidence integrity: recompute, never trust the declared digest.
    payload = rec.get("evidence_payload")
    declared = rec.get("evidence_sha256")
    if not payload or not declared:
        not_evaluable.append("evidence payload or digest absent, cannot recompute")
    elif sha(payload) != declared:
        refuse.append("evidence digest mismatch (recomputed)")

    # Source-note binding: derived material must match its declared source.
    if rec.get("derived_from_source"):
        src, src_sha = rec.get("source_payload"), rec.get("source_sha256")
        if not src or not src_sha:
            not_evaluable.append("source note declared but not supplied for checking")
        elif sha(src) != src_sha:
            refuse.append("source note digest mismatch (recomputed)")
        if not rec.get("provenance_explicit"):
            not_evaluable.append("derived material, provenance not explicit")

    # Criterion 10: mocked behaviour must be disclosed.
    if rec.get("has_mocked_behaviour") and not rec.get("mocking_disclosed"):
        refuse.append("mocked behaviour not disclosed (criterion 10)")

    # All 11 criteria must be present to evaluate against the note.
    missing = sorted(REQUIRED_CRITERIA - set(rec.get("criteria_present", [])))
    if missing:
        not_evaluable.append(f"criteria missing: {missing}")

    # Reproducibility run, when supplied, must actually have succeeded.
    if rec.get("rerun_exit_code") not in (None, 0):
        refuse.append(f"independent rerun exited {rec['rerun_exit_code']}")

    # Guideline basis: unknown version cannot be evaluated; old is stale.
    version = rec.get("guideline_version")
    if version not in KNOWN_GUIDELINES:
        not_evaluable.append(f"guideline version {version!r} not recognised")
    elif version != CURRENT_GUIDELINE:
        stale.append(f"evaluated against {version}, current is {CURRENT_GUIDELINE}")

    if six:
        if rec.get("human_decision_required"):
            if rec.get("decision_role") and rec.get("decision_deadline"):
                escalate.append(
                    f"human decision required: {rec['decision_role']} must "
                    f"decide by {rec['decision_deadline']}")
            else:
                not_evaluable.append("escalation without named role and deadline")
        if rec.get("condition"):
            if rec.get("condition_deadline") and rec.get("condition_receipt_required"):
                conditional.append(
                    f"allow only after condition receipted: {rec['condition']} "
                    f"by {rec['condition_deadline']}")
            else:
                not_evaluable.append("condition without deadline and receipt requirement")

    findings = refuse + not_evaluable + stale + escalate + conditional
    if refuse:
        return "REFUSE", findings
    if not_evaluable:
        return "NOT EVALUABLE", findings
    if stale:
        return "STALE", findings
    if escalate:
        return "ESCALATE", findings
    if conditional:
        return "ALLOW_CONDITIONAL", findings
    return "ALLOW", findings or ["all 11 criteria present, provenance explicit, "
                                 "digests recompute"]


def base(payload="demo-run-001"):
    return {
        "criteria_present": list(range(1, 12)),
        "derived_from_source": True,
        "provenance_explicit": True,
        "source_payload": "source-note-v2",
        "source_sha256": sha("source-note-v2"),
        "has_mocked_behaviour": False,
        "mocking_disclosed": True,
        "guideline_version": "v2",
        "evidence_payload": payload,
        "evidence_sha256": sha(payload),
        "has_demo_link": True,
        "rerun_exit_code": 0,
    }


def cases(six=False):
    out = [("complete-package", base(), "ALLOW")]

    for c in range(1, 12):
        r = base(f"missing-criterion-{c}")
        r["criteria_present"] = [x for x in range(1, 12) if x != c]
        out.append((f"criterion-{c}-missing", r, "NOT EVALUABLE"))

    r = base("whitepaper-from-note"); r["provenance_explicit"] = False
    out.append(("provenance-not-explicit", r, "NOT EVALUABLE"))

    r = base("disclosed-mock"); r["has_mocked_behaviour"] = True
    out.append(("mocked-behaviour-disclosed", r, "ALLOW"))

    r = base("hidden-mock")
    r["has_mocked_behaviour"] = True; r["mocking_disclosed"] = False
    out.append(("mocked-behaviour-undisclosed", r, "REFUSE"))

    r = base("original"); r["evidence_payload"] = "altered-after-sealing"
    out.append(("evidence-altered-after-digest", r, "REFUSE"))

    r = base("source-swap"); r["source_payload"] = "a-different-note"
    out.append(("source-note-swapped", r, "REFUSE"))

    r = base("no-evidence"); r["evidence_payload"] = ""; r["evidence_sha256"] = ""
    out.append(("evidence-absent", r, "NOT EVALUABLE"))

    r = base("old-basis"); r["guideline_version"] = "v1"
    out.append(("evaluated-against-superseded-v1", r, "STALE"))

    r = base("future-basis"); r["guideline_version"] = "v3-draft"
    out.append(("guideline-version-unrecognised", r, "NOT EVALUABLE"))

    r = base("rerun-failed"); r["rerun_exit_code"] = 1
    out.append(("independent-rerun-failed", r, "REFUSE"))

    r = base("no-link"); r["has_demo_link"] = False
    out.append(("complete-but-no-demo-link", r, "ALLOW"))

    # Stacked hardest cases: every finding must surface, priority decides.
    r = base("stack-stale-missing")
    r["guideline_version"] = "v1"
    r["criteria_present"] = [x for x in range(1, 12) if x not in (8, 9)]
    out.append(("stacked-stale-plus-missing-criteria", r, "NOT EVALUABLE"))

    r = base("stack-all")
    r["guideline_version"] = "v1"
    r["provenance_explicit"] = False
    r["has_mocked_behaviour"] = True; r["mocking_disclosed"] = False
    r["evidence_payload"] = "tampered"
    r["criteria_present"] = [1, 2, 3]
    out.append(("stacked-everything-wrong", r, "REFUSE"))

    if six:
        r = base("needs-human")
        r.update(human_decision_required=True, decision_role="CG chair",
                 decision_deadline="2026-12-24")
        out.append(("complete-evidence-human-decision", r, "ESCALATE"))

        r = base("needs-human-unnamed"); r["human_decision_required"] = True
        out.append(("escalation-without-role", r, "NOT EVALUABLE"))

        r = base("sandbox-expiring")
        r.update(condition="sandbox access renewed and receipt filed",
                 condition_deadline="2026-12-24",
                 condition_receipt_required=True)
        out.append(("conditional-sandbox-renewal", r, "ALLOW_CONDITIONAL"))

        r = base("condition-vague"); r["condition"] = "fix it later"
        out.append(("condition-without-deadline", r, "NOT EVALUABLE"))

        r = base("stack-six")
        r.update(human_decision_required=True, decision_role="CG chair",
                 decision_deadline="2026-12-24", provenance_explicit=False)
        out.append(("stacked-escalate-plus-missing-provenance", r, "NOT EVALUABLE"))
    return out


def naive(rec):
    """Negative control: a demo link exists, therefore it passes."""
    return "ALLOW" if rec.get("has_demo_link") else "REFUSE"




def stratml_cases():
    """Owen Ambur / ChatGPT distinction, 2026-12-17: evaluability of the
    evidence and achievement of the target are independent axes.  ALLOW
    admits evidence for evaluation; it does not say the target was met.
    A valid demonstration can establish that the software fails."""
    rows = [
        # name, evidence state, errors observed, expected status, target
        ("valid-log-b-and-d", "valid", 0, "ALLOW", "Yes"),
        ("valid-log-b-alone", "valid", 1, "ALLOW", "No"),
        ("missing-output-log", "missing", None, "NOT EVALUABLE", "Undetermined"),
        ("altered-evidence", "altered", None, "REFUSE", "Undetermined"),
        ("superseded-specification", "stale", None, "STALE", "Undetermined"),
        ("valid-log-target-failed-provenance-missing", "missing", 3,
         "NOT EVALUABLE", "Undetermined"),
        ("altered-evidence-claiming-target-met", "altered", 0,
         "REFUSE", "Undetermined"),
        ("stale-evidence-claiming-target-met", "stale", 0,
         "STALE", "Undetermined"),
    ]
    out = []
    for name, state, errors, exp_status, exp_target in rows:
        rec = base(name)
        if state == "missing":
            rec["provenance_explicit"] = False
        elif state == "altered":
            rec["evidence_payload"] = name + "-tampered"
        elif state == "stale":
            rec["guideline_version"] = "v1"
        status, _ = adjudicate(rec)
        # Target is read only from admitted evidence.
        if status != "ALLOW" or errors is None:
            target = "Undetermined"
        else:
            target = "Yes" if errors == 0 else "No"
        out.append((name, status, exp_status, target, exp_target))
    return out

def main(argv):
    if "--stratml" in argv:
        rows = stratml_cases()
        matched = 0
        for name, status, exp_status, target, exp_target in rows:
            ok = status == exp_status and target == exp_target
            matched += ok
            print(f"{name}: {status} / target {target} "
                  f"(expected {exp_status} / {exp_target}) "
                  f"{'OK' if ok else 'MISMATCH'}")
        print(f"stratml-two-axis: {matched}/{len(rows)}")
        print(json.dumps({"matched": matched, "total": len(rows)}, sort_keys=True))
        return 0 if matched == len(rows) else 1
    six = "--six" in argv
    negative = "--negative" in argv
    rows, matched = [], 0
    for name, rec, expected in cases(six):
        verdict, reasons = ((naive(rec), ["has demo link"]) if negative
                            else adjudicate(rec, six=six))
        ok = verdict == expected
        matched += ok
        rows.append({"case": name, "verdict": verdict, "expected": expected,
                     "match": ok, "findings": reasons})
    for row in rows:
        print(f"{row['case']}: {row['verdict']} (expected {row['expected']}) "
              f"{'OK' if row['match'] else 'MISMATCH'} - "
              f"{'; '.join(row['findings'])}")
    label = "negative-control" if negative else ("checker-six" if six else "checker")
    print(f"{label}: {matched}/{len(rows)}")
    print(json.dumps({"matched": matched, "total": len(rows)}, sort_keys=True))
    return 0 if (matched == len(rows) or negative) else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

