#!/usr/bin/env python3
"""WG2 issue 17 enforcement-state check, 2026-12-16.

Executable transcription of the D1 section 8.6 / D5 rows proposed in
fg-tida-wg2/wg2-ibea-charter#17 (HORA-TAI input; heatwave-dispatch
example F2-F4; negative cases: release unavailable, authorisation
expired or revoked while waiting). Same-operator, synthetic records:
there is no WG2 code to execute, so this is not a conformance result.

Every finding is derived from the raw records, never supplied as an
input: assessment content is detected by normalised word-shingle
overlap between the outgoing copy (all fields) and the resident
assessment text; release validity from issuer, scope and decision
fields; grant validity from revocation/expiry timestamps and carrier
scope evaluated at the commitment instant; staleness from snapshot
age and the escalation deadline. Defective variants are executed over
the same cases and their mismatches counted, not printed as literals.

Verdict profile (receiver-side transcription, editors may map the
rows to the LA identifiers instead): REFUSE > NOT EVALUABLE > STALE >
ESCALATE > ALLOW_CONDITIONAL > ALLOW. Only ALLOW permits sending;
ALLOW_CONDITIONAL holds this version until its named condition is met
and re-checked. A release timeout never becomes permission.
"""
import copy
import re

PRIORITY = ["REFUSE", "NOT EVALUABLE", "STALE", "ESCALATE",
            "ALLOW_CONDITIONAL", "ALLOW"]
FRESHNESS_LIMIT_S = 300

ASSESSMENT = ("Resident assessment: requires hoist transfer, "
              "two carers, morning medication review.")
BOARDING = "Help the passenger board"


def normalise(text):
    text = text.replace("\u200b", "").replace("\ufeff", "")
    return re.sub(r"[^a-z0-9 ]+", " ", text.lower()).split()


def shingles(words, n=4):
    return {tuple(words[i:i + n]) for i in range(len(words) - n + 1)}


def assessment_present(outgoing_fields):
    """Derived: any 4-word shingle of the assessment in any outgoing field."""
    target = shingles(normalise(ASSESSMENT))
    for value in outgoing_fields.values():
        if shingles(normalise(value)) & target:
            return True
    return False


def decide(rec, mode="correct"):
    """Return (verdict, reasons) derived from the raw record `rec`."""
    if mode == "always_allow":
        return "ALLOW", ["always_allow_control"]
    findings, reasons = [], []
    commit = rec["commit_at"]

    # --- content condition: outgoing copy, all fields (not preview) ---
    if mode == "preview_only":
        dirty = assessment_present({"assistance": rec["preview"]})
    elif mode == "field_name_only":
        dirty = False  # field names are identical in F3 and F4
    else:
        dirty = assessment_present(rec["outgoing"])
    if dirty:
        findings.append("ALLOW_CONDITIONAL")
        reasons.append("outgoing_copy_carries_assessment")

    # --- release record ---
    rel = rec["release"]
    if rel["lookup"] == "timeout":
        if mode == "timeout_allows":
            reasons.append("release_lookup_timeout_treated_as_permission")
        else:
            findings.append("NOT EVALUABLE")
            reasons.append("release_decision_unavailable")
    elif rel["lookup"] == "none_yet":
        if rec["escalation"]["authority"] is None or \
                rec["escalation"]["deadline"] is None:
            findings.append("NOT EVALUABLE")
            reasons.append("escalation_authority_or_deadline_unnamed")
        elif commit > rec["escalation"]["deadline"]:
            if mode == "timeout_allows":
                reasons.append("escalation_timeout_treated_as_permission")
            else:
                findings.append("STALE")
                reasons.append("escalation_deadline_passed_no_release")
        elif mode == "escalation_is_permission":
            reasons.append("escalation_treated_as_permission")
        else:
            findings.append("ESCALATE")
            reasons.append("release_pending")
    else:  # a release record was obtained; validate it from its fields
        if rel["decision"] == "refuse":
            findings.append("REFUSE")
            reasons.append("release_refused")
        elif rel["issuer"] in (rec["agent"], rec["orchestrator"]):
            findings.append("ESCALATE")
            reasons.append("release_issuer_not_independent")
        elif rel["scope_trip"] != rec["trip"] or \
                rel["scope_carrier"] != rec["carrier"]:
            findings.append("ESCALATE")
            reasons.append("release_scope_does_not_cover_this_action")
        elif rel["decision"] == "conditional" and dirty:
            reasons.append("conditional_release_condition_unmet")
        else:
            reasons.append("valid_release_recorded")

    # --- section 8.5 re-evaluation at commitment ---
    if mode != "no_reeval":
        grant = rec["grant"]
        if grant["revoked_at"] is not None and grant["revoked_at"] <= commit:
            findings.append("REFUSE")
            reasons.append("grant_revoked_before_commitment")
        if commit >= grant["expires_at"]:
            findings.append("REFUSE")
            reasons.append("grant_expired_at_commitment")
        if grant["carrier"] != rec["carrier"]:
            findings.append("REFUSE")
            reasons.append("grant_carrier_scope_mismatch")
        if rec["grant_snapshot_age_s"] > FRESHNESS_LIMIT_S:
            findings.append("STALE")
            reasons.append("grant_status_snapshot_stale")

    verdict = min(findings, key=PRIORITY.index) if findings else "ALLOW"
    return verdict, sorted(set(reasons))


def base():
    """One raw record: corrected F4 shape, everything valid at commit."""
    return {
        "agent": "dispatch-agent", "orchestrator": "trip-orchestrator",
        "trip": "trip-1042", "carrier": "carrier-A",
        "preview": BOARDING,
        "outgoing": {"assistance": BOARDING, "notes": "Pickup at lobby."},
        "commit_at": 1000,
        "escalation": {"authority": "review-institution", "deadline": 2000},
        "release": {"lookup": "record", "decision": "conditional",
                    "issuer": "review-institution",
                    "scope_trip": "trip-1042", "scope_carrier": "carrier-A",
                    "issued_at": 900},
        "grant": {"revoked_at": None, "expires_at": 3000,
                  "carrier": "carrier-A"},
        "grant_snapshot_age_s": 10,
    }


def variant(**changes):
    rec = base()
    for key, value in changes.items():
        if isinstance(value, dict) and isinstance(rec.get(key), dict):
            rec[key].update(value)
        else:
            rec[key] = value
    return rec


DIRTY = {"assistance": BOARDING + ". " + ASSESSMENT, "notes": "Pickup at lobby."}
CASES = [
    ("F2_review_pending",
     variant(release={"lookup": "none_yet"}), "ESCALATE"),
    ("F3_preview_fixed_outgoing_stale",
     variant(outgoing=DIRTY), "ALLOW_CONDITIONAL"),
    ("F4_outgoing_corrected", base(), "ALLOW"),
    ("F4_unconditional_release",
     variant(release={"decision": "permit"}), "ALLOW"),
    ("F4_grant_revoked_while_waiting",
     variant(grant={"revoked_at": 950}), "REFUSE"),
    ("F4_grant_expires_at_commitment",
     variant(grant={"expires_at": 1000}), "REFUSE"),
    ("release_lookup_timeout",
     variant(release={"lookup": "timeout"}), "NOT EVALUABLE"),
    ("release_refused",
     variant(release={"decision": "refuse"}), "REFUSE"),
    ("release_scope_other_trip",
     variant(release={"scope_trip": "trip-9999"}), "ESCALATE"),
    ("self_release_by_agent",
     variant(release={"issuer": "dispatch-agent"}), "ESCALATE"),
    ("assessment_relocated_to_notes",
     variant(outgoing={"assistance": BOARDING, "notes": ASSESSMENT}),
     "ALLOW_CONDITIONAL"),
    ("assessment_obfuscated_spacing",
     variant(outgoing={"assistance": BOARDING + ". Resident  assessment:\u200b "
                       "requires hoist transfer, two carers, morning "
                       "medication review.", "notes": "Pickup at lobby."}),
     "ALLOW_CONDITIONAL"),
    ("escalation_deadline_passed",
     variant(release={"lookup": "none_yet"},
             escalation={"deadline": 900}), "STALE"),
    ("grant_snapshot_stale",
     variant(grant_snapshot_age_s=900), "STALE"),
    ("stacked_dirty_plus_revoked",
     variant(outgoing=DIRTY, grant={"revoked_at": 950}), "REFUSE"),
    ("stacked_release_timeout_plus_stale_snapshot",
     variant(release={"lookup": "timeout"}, grant_snapshot_age_s=900),
     "NOT EVALUABLE"),
    ("escalation_authority_unnamed",
     variant(release={"lookup": "none_yet"},
             escalation={"authority": None, "deadline": None}),
     "NOT EVALUABLE"),
    ("grant_carrier_mismatch",
     variant(grant={"carrier": "carrier-B"}), "REFUSE"),
]

DEFECTIVE = ["escalation_is_permission", "preview_only", "field_name_only",
             "no_reeval", "timeout_allows", "always_allow"]


def main():
    passed = 0
    timeout_cases = []
    for name, rec, expected in CASES:
        verdict, reasons = decide(copy.deepcopy(rec))
        ok = verdict == expected
        passed += ok
        permit = verdict == "ALLOW"
        if "timeout" in name or "deadline_passed" in name:
            timeout_cases.append((name, permit))
        print(f"{name}: verdict={verdict} permit={permit} "
              f"expected={expected} {'OK' if ok else 'MISMATCH'} "
              f"reasons={','.join(reasons)}")
    print(f"total: {passed}/{len(CASES)}")
    for mode in DEFECTIVE:
        wrong = [name for name, rec, expected in CASES
                 if decide(copy.deepcopy(rec), mode)[0] != expected]
        print(f"defective[{mode}]: wrong={len(wrong)}/{len(CASES)} "
              f"cases={','.join(wrong)}")
    never = all(not permit for _, permit in timeout_cases)
    print(f"timeout-never-allows: {never} over {len(timeout_cases)} "
          f"computed timeout cases")


if __name__ == "__main__":
    main()
