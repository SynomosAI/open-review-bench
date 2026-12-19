#!/usr/bin/env python3
"""Executable transcription of w3c-cg/ai-agent-protocol PR #52, Section 11.4
(Verification and authorization decision), head 42fcb599313292fb7402b8c3286d8346c3f2dd5e,
read 2026-12-16. PR #52 adds Section 11 VC-based authorization (11.1-11.9).

Scope, stated plainly: PR #52 is specification text plus document tests.
There is no verifier implementation in the PR to execute, so this checker
transcribes Section 11.4's nine steps into field-level rules and exercises
stacked combinations of them. It is a transcription, not a conformance
result for any implementation, and no verdict here authorizes an operation.

What Section 11.4 already fixes (transcribed, not changed):
  * process in order, reject on any failure, no fallback to a weaker check;
  * the challenge is consumed only after holder binding (step 3) passes,
    so a proof from another DID cannot use up the legitimate challenge;
  * status that cannot be obtained is rejected, never treated as valid;
  * authority is the intersection of local policy, credential permissions
    and the stored presentation transaction, not a request made on arrival.

What the text does not yet name, and this checker proposes: when several
steps fail at once, a single undifferentiated "reject" loses (a) whether
the challenge was consumed, (b) whether the holder may retry as-is, must
re-present, must refresh evidence, or must never retry this credential,
and (c) which failure governs. The proposal keeps every rejection a
rejection and adds an outcome, ordered reason codes, challenge state and
retry class to the step 9 record:

  REFUSE          evidence was obtained and it fails (bad proof, holder
                  mismatch, revoked/suspended, no issuer authority,
                  operation outside the stored transaction/permissions)
  NOT EVALUABLE   evidence needed for a step could not be obtained or
                  understood (status unreachable, DID unresolvable,
                  constraint not understood/enforceable)
  STALE           evidence was obtained but is out of its time window
                  (credential, VP created, challenge, status list, cache)
  ESCALATE        all steps pass; local policy requires a named human
                  role by a deadline (not an evidence gap)
  ALLOW_CONDITIONAL all steps pass; a named condition must be satisfied
                  and receipted before ALLOW; timeout never auto-allows
  ALLOW           all steps pass, no condition, no human decision owed

Precedence when failures stack:
  REFUSE > NOT EVALUABLE > STALE > ESCALATE > ALLOW_CONDITIONAL > ALLOW
This does not replace the Section 11.4 order. The normative decision is
still the first failing step in order (short-circuit, no weaker fallback,
no status fetch after a holder-binding failure: findings before the
consumption boundary truncate there). Precedence governs only the
advisory stacked outcome computed from findings already in hand after
the consumption boundary, so a holder is not told to refresh an expired
credential and re-present an operation that was never bound to the
stored transaction in the first place. Reason codes are retained in
step order, not only the governing one.
A missing condition name, escalation role or deadline degrades that
outcome to NOT EVALUABLE rather than letting it pass unnamed.

Every finding below is derived from the raw input fields (string equality,
set inclusion, time arithmetic, status-bit lookup). Expected outcomes live
in a separate table and are compared only after evaluation. Change a raw
field and the verdict changes; the mutation section proves that by
recomputing, and the negative controls recompute two degenerate policies
(always-allow, always-refuse) over the same cases.
"""
import copy
import sys

PRECEDENCE = ["REFUSE", "NOT EVALUABLE", "STALE", "ESCALATE",
              "ALLOW_CONDITIONAL", "ALLOW"]
NOW = 1_800_000_000  # fixed evaluation instant; all times are offsets from it
SKEW = 60            # Section 11.4 step 5: allowed skew at most 60 seconds
VP_WINDOW = 300      # Section 11.3: created within 300 seconds
CACHE_MAX = 300      # Section 11.4 step 6: status cache at most 300 seconds
ANP_TYPES = {"ANPAgentDelegationCredential", "ANPAgentRoleCredential"}


def base_case():
    """A presentation that passes every Section 11.4 step, raw fields only."""
    return {
        # step 1 format and size
        "vp_size_bytes": 4096, "vp_max_bytes": 65536,
        "duplicate_member_names": False,
        "contexts": ["https://www.w3.org/ns/credentials/v2"],
        "context_allowlist": ["https://www.w3.org/ns/credentials/v2"],
        "cryptosuite": "ecdsa-rdfc-2019",
        "supported_cryptosuites": ["ecdsa-rdfc-2019", "eddsa-rdfc-2022"],
        "credential_types_present": ["ANPAgentDelegationCredential"],
        "stored_credential_types": ["ANPAgentDelegationCredential"],
        # step 2 presentation proof
        "holder_did_resolves": True, "vp_proof_valid": True,
        "vp_domain": "https://verifier.example",
        "verifier_id": "https://verifier.example",
        "vp_challenge": "chal-001", "stored_challenge": "chal-001",
        "challenge_already_consumed": False, "challenge_expires_offset": 240,
        "vp_created_offset": -30,  # seconds relative to NOW
        # step 3 holder binding
        "holder": "did:wba:corp.example:agent:a1",
        "requester_did": "did:wba:corp.example:agent:a1",
        "credential_subject_id": "did:wba:corp.example:agent:a1",
        # step 4 credential proof
        "issuer_did_resolves": True, "credential_proof_valid": True,
        "issuer_key_in_assertion_method": True,
        "issuer": "did:wba:corp.example:issuer:e1",
        # step 5 validity (offsets from NOW)
        "valid_from_offset": -3600, "valid_until_offset": 3600,
        # step 6 status
        "status_fetch": "ok",  # ok | unreachable
        "status_list_proof_valid": True,
        "status_list_issuer": "did:wba:corp.example:issuer:e1",
        "status_list_valid_until_offset": 600,
        "status_purpose": "revocation", "expected_status_purpose": "revocation",
        "status_index": 7, "status_bitstring": "00000000",
        "status_cache_age_seconds": 60,
        # step 7 issuer authority
        "issuer_authority": "bound",  # bound | vetting_policy | denied | unknown | redelegated
        "local_principal": "corp-account-42",
        # step 8 permission intersection against the stored transaction
        "stored_resource": "orders", "requested_resource": "orders",
        "stored_operation": {"action": "purchase", "amount": 4200, "currency": "CNY"},
        "presented_operation": {"action": "purchase", "amount": 4200, "currency": "CNY"},
        "permission_resource": "orders",
        "permission_actions": ["purchase", "quote"],
        "requested_actions": ["purchase"],
        "constraints": [{"name": "max_amount", "limit": 5000, "understood": True}],
        "local_policy_allows": True,
        # local policy outcomes after all steps pass
        "policy_condition": None,       # {"name": ..., "deadline_offset": ...}
        "policy_escalation": None,      # {"role": ..., "deadline_offset": ...}
    }


def evaluate(rec):
    """Derive findings from raw fields. Returns outcome, reasons, challenge
    state and retry class. No expected value is consulted here."""
    findings = []  # (step, outcome, reason_code)

    # Step 1: format and size.
    if rec["vp_size_bytes"] > rec["vp_max_bytes"]:
        findings.append((1, "REFUSE", "vp_oversize"))
    if rec["duplicate_member_names"]:
        findings.append((1, "REFUSE", "duplicate_member_names"))
    if not set(rec["contexts"]) <= set(rec["context_allowlist"]):
        findings.append((1, "REFUSE", "context_not_allowlisted"))
    if rec["cryptosuite"] not in rec["supported_cryptosuites"]:
        findings.append((1, "NOT EVALUABLE", "cryptosuite_unsupported"))
    present = [t for t in rec["credential_types_present"] if t in ANP_TYPES]
    if len(present) != 1:
        findings.append((1, "REFUSE", "authorization_type_count_not_one"))
    elif present[0] not in rec["stored_credential_types"]:
        findings.append((1, "REFUSE", "credential_type_substitution"))

    # Step 2: presentation proof.
    if not rec["holder_did_resolves"]:
        findings.append((2, "NOT EVALUABLE", "holder_did_unresolvable"))
    elif not rec["vp_proof_valid"]:
        findings.append((2, "REFUSE", "vp_proof_invalid"))
    if rec["vp_domain"] != rec["verifier_id"]:
        findings.append((2, "REFUSE", "domain_mismatch"))
    if rec["vp_challenge"] != rec["stored_challenge"]:
        findings.append((2, "REFUSE", "challenge_mismatch"))
    if rec["challenge_already_consumed"]:
        findings.append((2, "REFUSE", "challenge_reused"))
    if abs(rec["vp_created_offset"]) > VP_WINDOW + SKEW:
        findings.append((2, "STALE", "vp_created_out_of_window"))
    if rec["challenge_expires_offset"] <= 0:
        findings.append((2, "STALE", "challenge_expired"))

    # Step 3: holder binding. Challenge consumption is decided here:
    # consumed only if steps 1-3 produced no finding at all.
    if not (rec["holder"] == rec["requester_did"] == rec["credential_subject_id"]):
        findings.append((3, "REFUSE", "holder_binding_mismatch"))
    challenge_consumed = not findings

    # Step 4: credential proof.
    if not rec["issuer_did_resolves"]:
        findings.append((4, "NOT EVALUABLE", "issuer_did_unresolvable"))
    else:
        if not rec["credential_proof_valid"]:
            findings.append((4, "REFUSE", "credential_proof_invalid"))
        if not rec["issuer_key_in_assertion_method"]:
            findings.append((4, "REFUSE", "issuer_key_not_in_assertion_method"))
    if rec["issuer"] == rec["holder"]:
        findings.append((4, "REFUSE", "issuer_equals_holder"))

    # Step 5: validity, validFrom <= now + s and now < validUntil + s.
    if rec["valid_from_offset"] > SKEW:
        findings.append((5, "STALE", "credential_not_yet_valid"))
    if not (0 < rec["valid_until_offset"] + SKEW):
        findings.append((5, "STALE", "credential_expired"))

    # Step 6: status. Unobtainable status is never treated as valid.
    if rec["status_fetch"] != "ok":
        findings.append((6, "NOT EVALUABLE", "status_unreachable"))
    else:
        if not rec["status_list_proof_valid"]:
            findings.append((6, "NOT EVALUABLE", "status_list_proof_invalid"))
        if rec["status_list_issuer"] != rec["issuer"]:
            findings.append((6, "NOT EVALUABLE", "status_list_issuer_mismatch"))
        if not (0 < rec["status_list_valid_until_offset"] + SKEW):
            findings.append((6, "STALE", "status_list_expired"))
        if rec["status_purpose"] != rec["expected_status_purpose"]:
            findings.append((6, "NOT EVALUABLE", "status_purpose_mismatch"))
        idx = rec["status_index"]
        bits = rec["status_bitstring"]
        if not (0 <= idx < len(bits)):
            findings.append((6, "NOT EVALUABLE", "status_index_out_of_range"))
        elif bits[idx] == "1":
            findings.append((6, "REFUSE", "credential_revoked_or_suspended"))
        if rec["status_cache_age_seconds"] > CACHE_MAX:
            findings.append((6, "STALE", "status_cache_too_old"))

    # Step 7: issuer authority from local binding / trust policy only.
    authority = rec["issuer_authority"]
    if authority == "redelegated":
        findings.append((7, "REFUSE", "redelegation_not_supported"))
    elif authority == "denied":
        findings.append((7, "REFUSE", "issuer_authority_denied"))
    elif authority == "unknown":
        findings.append((7, "NOT EVALUABLE", "issuer_authority_unconfirmed"))
    elif authority not in ("bound", "vetting_policy"):
        findings.append((7, "NOT EVALUABLE", "issuer_authority_unconfirmed"))
    if authority in ("bound", "vetting_policy") and not rec["local_principal"]:
        findings.append((7, "NOT EVALUABLE", "local_principal_unbound"))

    # Step 8: permission intersection with the stored transaction.
    if rec["presented_operation"] != rec["stored_operation"]:
        findings.append((8, "REFUSE", "operation_not_bound_to_stored_transaction"))
    if rec["requested_resource"] != rec["stored_resource"] or \
            rec["requested_resource"] != rec["permission_resource"]:
        findings.append((8, "REFUSE", "resource_mismatch"))
    if not set(rec["requested_actions"]) <= set(rec["permission_actions"]):
        findings.append((8, "REFUSE", "action_outside_permission"))
    for constraint in rec["constraints"]:
        if not constraint["understood"]:
            findings.append((8, "NOT EVALUABLE",
                             "constraint_not_understood:" + constraint["name"]))
        elif constraint["name"] == "max_amount" and \
                rec["stored_operation"].get("amount", 0) > constraint["limit"]:
            findings.append((8, "REFUSE", "constraint_exceeded:max_amount"))
    if not rec["local_policy_allows"]:
        findings.append((8, "REFUSE", "local_policy_denies"))

    # Pre-consumption failures truncate: no later step is evaluated, and
    # in particular no status fetch is made for a mismatched holder.
    if not challenge_consumed:
        findings = [f for f in findings if f[0] <= 3]
    # Normative decision: first failing step in Section 11.4 order.
    decision = findings[0][1] if findings else None
    # Advisory stacked outcome: precedence over findings already in hand.
    if findings:
        outcome = min((f[1] for f in findings), key=PRECEDENCE.index)
    elif rec["policy_escalation"] is not None:
        esc = rec["policy_escalation"]
        if esc.get("role") and esc.get("deadline_offset") is not None:
            outcome = "ESCALATE"
        else:
            outcome = "NOT EVALUABLE"
            findings.append((8, "NOT EVALUABLE", "escalation_role_or_deadline_missing"))
    elif rec["policy_condition"] is not None:
        cond = rec["policy_condition"]
        if cond.get("name") and cond.get("deadline_offset") is not None:
            outcome = "ALLOW_CONDITIONAL"
        else:
            outcome = "NOT EVALUABLE"
            findings.append((8, "NOT EVALUABLE", "condition_name_or_deadline_missing"))
    else:
        outcome = "ALLOW"
    if decision is None:
        decision = outcome

    # Retry class follows from outcome plus challenge state, both derived.
    if outcome == "ALLOW":
        retry = "proceed_with_stored_operation_only"
    elif outcome in ("ALLOW_CONDITIONAL", "ESCALATE"):
        retry = "wait_for_named_receipt_or_decision"
    elif outcome == "REFUSE":
        retry = "do_not_retry_this_presentation"
    elif any(code in ("condition_name_or_deadline_missing",
                      "escalation_role_or_deadline_missing")
             or code.startswith("constraint_not_understood")
             for _, _, code in findings):
        retry = "verifier_policy_or_capability_gap"
    elif not challenge_consumed and rec["challenge_expires_offset"] > 0:
        retry = "correct_and_represent_same_challenge"
    else:
        retry = "fresh_challenge_and_represent"

    return {
        "outcome": outcome,
        "decision": decision,
        "reasons": [f"{step}:{code}" for step, _, code in findings],
        "challenge_consumed": challenge_consumed,
        "retry": retry,
    }


def variant(**changes):
    rec = base_case()
    for key, value in changes.items():
        rec[key] = value
    return rec


# Cases: raw-field variants only. Expected outcomes are in EXPECTED below
# and are compared after evaluation, never fed into it.
CASES = {
    "clean_allow": variant(),
    "status_unreachable_only": variant(status_fetch="unreachable"),
    "expired_only": variant(valid_until_offset=-3600),
    "revoked_only": variant(status_bitstring="00000001"),
    "holder_mismatch_only": variant(requester_did="did:wba:attacker.example:agent:x"),
    "operation_unbound_only": variant(
        presented_operation={"action": "purchase", "amount": 9000, "currency": "CNY"}),
    # The stacked case from the submission: proof complete, status
    # unreachable, operation unbound, credential expired, all at once.
    "stacked_unreachable_unbound_expired": variant(
        status_fetch="unreachable", valid_until_offset=-3600,
        presented_operation={"action": "purchase", "amount": 9000, "currency": "CNY"}),
    "stacked_unreachable_expired": variant(
        status_fetch="unreachable", valid_until_offset=-3600),
    "stacked_revoked_expired": variant(
        status_bitstring="00000001", valid_until_offset=-3600),
    "stacked_holder_mismatch_expired_unreachable": variant(
        requester_did="did:wba:attacker.example:agent:x",
        status_fetch="unreachable", valid_until_offset=-3600),
    "stacked_type_substitution_and_revoked": variant(
        credential_types_present=["ANPAgentRoleCredential"],
        status_bitstring="00000001"),
    "challenge_reused": variant(challenge_already_consumed=True),
    "vp_created_stale": variant(vp_created_offset=-900, challenge_expires_offset=-600),
    "status_list_expired": variant(status_list_valid_until_offset=-3600),
    "status_cache_too_old": variant(status_cache_age_seconds=900),
    "issuer_unresolvable": variant(issuer_did_resolves=False),
    "redelegated_credential": variant(issuer_authority="redelegated"),
    "issuer_authority_unknown": variant(issuer_authority="unknown"),
    "constraint_not_understood": variant(
        constraints=[{"name": "jurisdiction_rule", "limit": None, "understood": False}]),
    "amount_over_constraint": variant(
        stored_operation={"action": "purchase", "amount": 9000, "currency": "CNY"},
        presented_operation={"action": "purchase", "amount": 9000, "currency": "CNY"}),
    "conditional_named": variant(
        policy_condition={"name": "second_confirmation_receipt", "deadline_offset": 600}),
    "conditional_unnamed": variant(policy_condition={"name": None, "deadline_offset": 600}),
    "escalate_named": variant(
        policy_escalation={"role": "purchasing_manager", "deadline_offset": 3600}),
    "escalate_unnamed": variant(policy_escalation={"role": None, "deadline_offset": 3600}),
    "escalate_but_status_unreachable": variant(
        status_fetch="unreachable",
        policy_escalation={"role": "purchasing_manager", "deadline_offset": 3600}),
    "conditional_but_expired": variant(
        valid_until_offset=-3600,
        policy_condition={"name": "second_confirmation_receipt", "deadline_offset": 600}),
}

# Expected: (outcome, challenge_consumed). Compared after evaluation.
EXPECTED = {
    "clean_allow": ("ALLOW", True),
    "status_unreachable_only": ("NOT EVALUABLE", True),
    "expired_only": ("STALE", True),
    "revoked_only": ("REFUSE", True),
    "holder_mismatch_only": ("REFUSE", False),
    "operation_unbound_only": ("REFUSE", True),
    "stacked_unreachable_unbound_expired": ("REFUSE", True),
    "stacked_unreachable_expired": ("NOT EVALUABLE", True),
    "stacked_revoked_expired": ("REFUSE", True),
    "stacked_holder_mismatch_expired_unreachable": ("REFUSE", False),
    "stacked_type_substitution_and_revoked": ("REFUSE", False),
    "challenge_reused": ("REFUSE", False),
    "vp_created_stale": ("STALE", False),
    "status_list_expired": ("STALE", True),
    "status_cache_too_old": ("STALE", True),
    "issuer_unresolvable": ("NOT EVALUABLE", True),
    "redelegated_credential": ("REFUSE", True),
    "issuer_authority_unknown": ("NOT EVALUABLE", True),
    "constraint_not_understood": ("NOT EVALUABLE", True),
    "amount_over_constraint": ("REFUSE", True),
    "conditional_named": ("ALLOW_CONDITIONAL", True),
    "conditional_unnamed": ("NOT EVALUABLE", True),
    "escalate_named": ("ESCALATE", True),
    "escalate_unnamed": ("NOT EVALUABLE", True),
    "escalate_but_status_unreachable": ("NOT EVALUABLE", True),
    "conditional_but_expired": ("STALE", True),
}

# Mutations: flip one raw field of the clean case; the recomputed outcome
# must move away from ALLOW. Each entry is applied and re-evaluated.
MUTATIONS = {
    "flip_status_bit": {"status_bitstring": "00000001"},
    "expire_credential": {"valid_until_offset": -3600},
    "break_holder_binding": {"credential_subject_id": "did:wba:other.example:agent:b2"},
    "unbind_operation": {"presented_operation":
                         {"action": "purchase", "amount": 1, "currency": "CNY"}},
    "drop_status_fetch": {"status_fetch": "unreachable"},
    "swap_domain": {"vp_domain": "https://other-verifier.example"},
    "widen_actions": {"requested_actions": ["purchase", "refund"]},
    "deny_issuer_authority": {"issuer_authority": "denied"},
}


def main():
    negative_only = "--negative" in sys.argv[1:]
    results = {name: evaluate(rec) for name, rec in CASES.items()}

    if not negative_only:
        for name in CASES:
            r = results[name]
            print(f"{name}: {r['outcome']} decision={r['decision']} challenge_consumed={r['challenge_consumed']} "
                  f"retry={r['retry']} reasons={','.join(r['reasons']) or 'none'}")
        matched = sum(
            1 for name, (outcome, consumed) in EXPECTED.items()
            if results[name]["outcome"] == outcome
            and results[name]["challenge_consumed"] == consumed)
        print(f"cases matching the proposal reading: {matched}/{len(EXPECTED)}")

        # Mutation checks, recomputed from flipped raw fields.
        mutated = 0
        for name, changes in MUTATIONS.items():
            rec = copy.deepcopy(base_case())
            rec.update(changes)
            if evaluate(rec)["outcome"] != "ALLOW":
                mutated += 1
            else:
                print(f"mutation did not move outcome: {name}")
        print(f"mutations moving outcome away from ALLOW: {mutated}/{len(MUTATIONS)}")

    # Negative controls: degenerate policies recomputed over the same
    # cases. A checker that always allows, or always refuses, must score
    # badly against the same expected table.
    always_allow = sum(1 for outcome, _ in EXPECTED.values() if outcome == "ALLOW")
    always_refuse = sum(1 for outcome, _ in EXPECTED.values() if outcome == "REFUSE")
    blocked = sum(1 for name, r in results.items()
                  if EXPECTED[name][0] != "ALLOW" and r["outcome"] != "ALLOW")
    non_allow = sum(1 for outcome, _ in EXPECTED.values() if outcome != "ALLOW")
    print(f"negative control always-allow matches: {always_allow}/{len(EXPECTED)}")
    print(f"negative control always-refuse matches: {always_refuse}/{len(EXPECTED)}")
    print(f"negative controls blocked: {blocked}/{non_allow}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
