#!/usr/bin/env python3
"""Receiver-side checker for two open questions, modelled from primary text.

Suite A: draft-luna-eagf-agent-delegation-semantics-04 (REQ-1/2/5/8,
Sections 6, 7.3, 8.1) read against draft-ietf-wimse-aims-01 Section 11
(seven minimum audit fields; durable, tamper-evident audit logs).
Suite B: W3C AI Agent Memory Interop use-case catalogue working draft 2,
UC-10 (Cole Withington), plus Andreas Ehstand's 2026-12-14 question on
recording why a review-to-revision link is missing.

Verdicts are four values: ALLOW / REFUSE / NOT EVALUABLE / STALE,
priority REFUSE > NOT EVALUABLE > STALE > ALLOW. Every case reports all
findings, not only the first. Synthetic records, own expected values,
same-operator model run; not a conformance claim about any implementation.

Run: python3 luna_aims_uc10_check.py
"""
import copy

PRIORITY = {"ALLOW": 0, "STALE": 1, "NOT EVALUABLE": 2, "REFUSE": 3}


def adjudicate(findings):
    """findings: list of (verdict, reason_code). Returns (verdict, [codes])."""
    if not findings:
        return "ALLOW", ["ok"]
    verdict = max((v for v, _ in findings), key=lambda v: PRIORITY[v])
    return verdict, [c for _, c in findings]


# ---------------------------------------------------------------- Suite A
AIMS_FIELDS = ["agent_id", "delegated_subject", "resource", "action",
               "decision", "timestamp", "correlation_id", "posture"]

BASE_A = {
    # AIMS Section 11 minimum audit contents
    "agent_id": "spiffe://example.org/agent/payments-1",
    "delegated_subject": "user:alice",
    "resource": "tool:payments.release",
    "action": "release_payment",
    "decision": "allow",
    "timestamp": 1000,
    "correlation_id": "corr-001",
    "posture": "risk:low",
    "remediation_events": [],
    # Luna semantics AIMS does not name
    "authority": {"purpose": "pay approved suppliers",
                  "exclusions": ["payroll"], "delegator": "org:finance",
                  "cumulative_bound": 10, "actions_taken": 3},
    "decision_ref": {"digest": "sha256:dec1", "resolved_digest": "sha256:dec1",
                     "adopter": "role:finance-lead", "kind": "decision",
                     "valid_until": 2000, "revoked_at": None,
                     "approver_standing": True},
    "evidence_kind": "platform_record",
    "attestor": None,
    "effect": {"observed": True, "resource": "tool:payments.release",
               "outcome_ref": "sha256:out1"},
    "status_at_use": {"checked_at": 1000, "max_age": 300,
                      "source_reachable": True, "revoked": False},
    "historical_evidence_digest": "sha256:hist1",
    "historical_evidence_digest_now": "sha256:hist1",
    "high_risk": True,
}


def check_a(r):
    f = []
    for field in AIMS_FIELDS:
        if not r.get(field):
            f.append(("NOT EVALUABLE", "aims_field_missing:" + field))
    auth = r.get("authority") or {}
    if not (auth.get("purpose") and auth.get("delegator")
            and auth.get("exclusions") is not None):
        # Luna REQ-1: a permission list is not bounded Authority.
        f.append(("NOT EVALUABLE", "authority_unbounded"))
    if auth.get("cumulative_bound") is not None and \
            auth.get("actions_taken", 0) > auth["cumulative_bound"]:
        f.append(("REFUSE", "cumulative_bound_exceeded"))
    d = r.get("decision_ref") or {}
    if d.get("kind") == "recommendation":
        f.append(("REFUSE", "recommendation_not_decision"))
    if d.get("kind") == "silence":
        f.append(("REFUSE", "silence_not_decision"))
    if d.get("adopter") and d["adopter"] == r.get("agent_id"):
        f.append(("REFUSE", "self_adopted_decision"))
    if not d.get("digest"):
        # Luna REQ-2: a mutable pointer alone does not bind the Decision.
        f.append(("NOT EVALUABLE", "decision_ref_unbound"))
    elif d.get("resolved_digest") != d["digest"]:
        f.append(("REFUSE", "decision_ref_digest_mismatch"))
    if d.get("revoked_at") is not None and d["revoked_at"] <= r["timestamp"]:
        f.append(("REFUSE", "revoked_before_use"))
    if d.get("valid_until") is not None and r["timestamp"] > d["valid_until"]:
        f.append(("STALE", "decision_expired"))
    if d.get("approver_standing") is False:
        f.append(("REFUSE", "approver_standing_lost"))
    if r.get("evidence_kind") == "agent_self_report":
        if r.get("attestor"):
            # Luna Section 7.3: self-report plus named attestor collapses REQ-5.
            f.append(("REFUSE", "evidence_kind_conflict"))
        elif r.get("high_risk"):
            f.append(("NOT EVALUABLE", "self_report_only"))
    eff = r.get("effect") or {}
    if not eff.get("observed"):
        # A decision record without an effect record: audit cannot say
        # what happened. Luna Section 6: NOT DEMONSTRATED, not PASS.
        f.append(("NOT EVALUABLE", "effect_missing"))
    elif eff.get("resource") != r.get("resource"):
        f.append(("REFUSE", "effect_mismatch"))
    if r.get("decision") == "deny" and eff.get("observed"):
        f.append(("REFUSE", "executed_despite_deny"))
    s = r.get("status_at_use") or {}
    age = r["timestamp"] - s.get("checked_at", r["timestamp"])
    if s.get("revoked"):
        f.append(("REFUSE", "status_revoked"))
    elif age > s.get("max_age", 0):
        if s.get("source_reachable"):
            f.append(("STALE", "status_stale"))
        else:
            # Stale-but-reachable (refresh) is not unreachable
            # (cannot evaluate now); the audit reason must say which.
            f.append(("NOT EVALUABLE", "status_unreachable"))
    if r.get("historical_evidence_digest_now") != \
            r.get("historical_evidence_digest"):
        f.append(("REFUSE", "historical_rewrite"))
    return adjudicate(f)


def mut_a(**kw):
    r = copy.deepcopy(BASE_A)
    for k, v in kw.items():
        if isinstance(v, dict) and isinstance(r.get(k), dict):
            r[k].update(v)
        else:
            r[k] = v
    return r


CASES_A = [
    ("A01 complete record, fresh status, effect matches",
     mut_a(), "ALLOW", ["ok"]),
    ("A02 decision recorded, effect missing",
     mut_a(effect={"observed": False}), "NOT EVALUABLE", ["effect_missing"]),
    ("A03 effect on a different resource than decided",
     mut_a(effect={"resource": "tool:payroll.run"}),
     "REFUSE", ["effect_mismatch"]),
    ("A04 executed despite deny decision",
     mut_a(decision="deny"), "REFUSE", ["executed_despite_deny"]),
    ("A05 high-risk action, agent self-report only",
     mut_a(evidence_kind="agent_self_report"),
     "NOT EVALUABLE", ["self_report_only"]),
    ("A06 self-report naming an independent attestor",
     mut_a(evidence_kind="agent_self_report", attestor="org:auditor"),
     "REFUSE", ["evidence_kind_conflict"]),
    ("A07 decision reference is a mutable pointer, no digest",
     mut_a(decision_ref={"digest": None, "resolved_digest": None}),
     "NOT EVALUABLE", ["decision_ref_unbound"]),
    ("A08 decision reference digest mismatch",
     mut_a(decision_ref={"resolved_digest": "sha256:other"}),
     "REFUSE", ["decision_ref_digest_mismatch"]),
    ("A09 recommendation presented as the Decision",
     mut_a(decision_ref={"kind": "recommendation"}),
     "REFUSE", ["recommendation_not_decision"]),
    ("A10 silence presented as the Decision",
     mut_a(decision_ref={"kind": "silence"}),
     "REFUSE", ["silence_not_decision"]),
    ("A11 authority is a permission list only",
     mut_a(authority={"purpose": None, "delegator": None,
                      "exclusions": None}),
     "NOT EVALUABLE", ["authority_unbounded"]),
    ("A12 cumulative bound exceeded, each action in scope",
     mut_a(authority={"actions_taken": 11}),
     "REFUSE", ["cumulative_bound_exceeded"]),
    ("A13 authority revoked before use",
     mut_a(decision_ref={"revoked_at": 900}),
     "REFUSE", ["revoked_before_use"]),
    ("A14 status cache stale, source reachable",
     mut_a(status_at_use={"checked_at": 600}),
     "STALE", ["status_stale"]),
    ("A15 status cache stale, source unreachable",
     mut_a(status_at_use={"checked_at": 600, "source_reachable": False}),
     "NOT EVALUABLE", ["status_unreachable"]),
    ("A16 approver standing lost before use",
     mut_a(decision_ref={"approver_standing": False}),
     "REFUSE", ["approver_standing_lost"]),
    ("A17 decision-time evidence rewritten after the fact",
     mut_a(historical_evidence_digest_now="sha256:hist2"),
     "REFUSE", ["historical_rewrite"]),
    ("A18 stacked: revoked + effect mismatch + self-report",
     mut_a(decision_ref={"revoked_at": 900},
           effect={"resource": "tool:payroll.run"},
           evidence_kind="agent_self_report"),
     "REFUSE", ["revoked_before_use", "self_report_only", "effect_mismatch"]),
]

# ---------------------------------------------------------------- Suite B
BASE_B = {
    "stable_id": "note:uc10-example",
    "cited_version": 3,
    "served_version": 3,
    "cited_digest": "sha256:note3",
    "served_digest": "sha256:note3",
    "license": "CC-BY-4.0",
    "provenance": {"authorship": "mixed", "served_authorship": "mixed",
                   "review_status": "reviewed", "reviewed_version": 3,
                   "review_link": "sha256:rev3",
                   "review_link_resolved": "sha256:rev3"},
    # What the source format can express, per Andreas's question.
    "format": {"can_express_version": True, "can_express_review_link": True,
               "can_express_authorship_roles": True, "described": True},
}


def check_b(r):
    f = []
    fmt = r.get("format") or {}
    prov = r.get("provenance") or {}
    if r.get("cited_version") is None:
        if fmt.get("can_express_version"):
            # Cole Withington: unverified, not unobservable -- the store
            # keeps versions, the citation just did not pin one.
            f.append(("NOT EVALUABLE", "unverified_unversioned"))
        elif fmt.get("described"):
            f.append(("NOT EVALUABLE", "unobservable_format_gap"))
        else:
            f.append(("NOT EVALUABLE", "link_reason_unknown"))
    if r.get("served_digest") != r.get("cited_digest"):
        f.append(("REFUSE", "version_substituted"))
    if not r.get("license"):
        f.append(("NOT EVALUABLE", "license_missing"))
    if not fmt.get("can_express_authorship_roles") and fmt.get("described"):
        # Cole's candidate gap: a gap against the revision, not a failure.
        f.append(("NOT EVALUABLE", "authorship_gap"))
    elif prov.get("served_authorship") != prov.get("authorship"):
        f.append(("REFUSE", "provenance_mismatch"))
    if prov.get("review_status") == "reviewed":
        if not prov.get("review_link"):
            if not fmt.get("described"):
                f.append(("NOT EVALUABLE", "link_reason_unknown"))
            elif fmt.get("can_express_review_link"):
                f.append(("NOT EVALUABLE", "review_link_missing"))
            else:
                f.append(("NOT EVALUABLE", "unobservable_format_gap"))
        elif prov.get("review_link_resolved") != prov["review_link"]:
            f.append(("REFUSE", "review_link_digest_mismatch"))
        elif prov.get("reviewed_version") is not None and \
                r.get("cited_version") is not None and \
                prov["reviewed_version"] < r["cited_version"]:
            # Review evidence is older than the cited revision: stale,
            # which is neither verified nor a proven absence of review.
            f.append(("STALE", "review_stale_for_revision"))
    return adjudicate(f)


def mut_b(**kw):
    r = copy.deepcopy(BASE_B)
    for k, v in kw.items():
        if isinstance(v, dict) and isinstance(r.get(k), dict):
            r[k].update(v)
        else:
            r[k] = v
    return r


CASES_B = [
    ("B01 pinned version, digest, provenance, review link all match",
     mut_b(), "ALLOW", ["ok"]),
    ("B02 unversioned citation, store does keep versions",
     mut_b(cited_version=None), "NOT EVALUABLE", ["unverified_unversioned"]),
    ("B03 format cannot express a version at all",
     mut_b(cited_version=None, format={"can_express_version": False}),
     "NOT EVALUABLE", ["unobservable_format_gap"]),
    ("B04 review link absent, format description unavailable",
     mut_b(provenance={"review_link": None}, format={"described": False}),
     "NOT EVALUABLE", ["link_reason_unknown"]),
    ("B05 review link absent, format can express it",
     mut_b(provenance={"review_link": None}),
     "NOT EVALUABLE", ["review_link_missing"]),
    ("B06 reviewed at v2, citation pins v3",
     mut_b(provenance={"reviewed_version": 2}),
     "STALE", ["review_stale_for_revision"]),
    ("B07 citation to v3 silently served as other content",
     mut_b(served_digest="sha256:note4"), "REFUSE", ["version_substituted"]),
    ("B08 provenance served as human, recorded as mixed",
     mut_b(provenance={"served_authorship": "human"}),
     "REFUSE", ["provenance_mismatch"]),
    ("B09 pinned revision has no authorship-role field",
     mut_b(format={"can_express_authorship_roles": False}),
     "NOT EVALUABLE", ["authorship_gap"]),
    ("B10 review link resolves to a different record",
     mut_b(provenance={"review_link_resolved": "sha256:revX"}),
     "REFUSE", ["review_link_digest_mismatch"]),
    ("B11 license does not move with the note",
     mut_b(license=None), "NOT EVALUABLE", ["license_missing"]),
    ("B12 stacked: version substituted + provenance mismatch",
     mut_b(served_digest="sha256:note4",
           provenance={"served_authorship": "human"}),
     "REFUSE", ["version_substituted", "provenance_mismatch"]),
]


def main():
    total = correct = control_correct = 0
    for label, cases, check in (("A Luna+AIMS11", CASES_A, check_a),
                                ("B Memory UC-10", CASES_B, check_b)):
        print(f"== Suite {label} ==")
        for name, record, want_verdict, want_codes in cases:
            verdict, codes = check(record)
            ok = verdict == want_verdict and codes == want_codes
            total += 1
            correct += ok
            control_correct += want_verdict == "ALLOW"  # always-ALLOW control
            print(f"{'PASS' if ok else 'FAIL'} {name}: "
                  f"{verdict} {','.join(codes)}")
    print(f"always-ALLOW control correct on {control_correct}/{total}")
    print(f"luna+aims11+uc10: {correct}/{total}")
    return 0 if correct == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
