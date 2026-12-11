#!/usr/bin/env python3
"""Paired fixture: grant revocation before a queued action is retried.

Primary pair (the fixture Rishabh Banga defined in fg-tida-wg2/wg2-ibea-charter#2):
same queued action, same actor, same grant, same retry attempt.
Only the retry-time authority state changes.

Controls and a separately-identified provider-replacement case follow.
Provider replacement is NOT part of the primary pair: actor, grant and
assignment all change, so it tests different variables.

Verdicts (receiver side, fail-closed):
  ALLOW / REFUSE / NOT EVALUABLE / STALE
  priority: REFUSE > NOT EVALUABLE > STALE > ALLOW
Missing evidence is not a pass.

This is a decision model over stated inputs. It is not an enforcement
point, it performs no real revocation lookup, and it observes no real
effect. `effect` below is what the model permits, not an observation.

No network, no credentials, standard library only.
Run:  python3 rishabh_paired_fixture.py
"""
import copy
import hashlib
import json
import sys

# Policy parameter, stated rather than hidden: how old an authority
# answer may be at retry time. A profile choice, not a fact the
# fixture can settle.
MAX_STATUS_AGE_SECONDS = 300

BASE = {
    "action": {
        "id": "queued-action-001",
        "operation": "write_record",
        "resource": "record:example-42",
        "queued_at": "2026-12-11T09:00:00Z",
        "payload_digest": "sha256:1111111111111111111111111111111111111111111111111111111111111111",
    },
    "actor": "agent-A",
    "grant": {
        "id": "grant-001",
        "version": 3,
        "covers": ["write_record:record:example-42"],
        "first_approved_at": "2026-12-11T09:00:00Z",
    },
    "retry": {
        "attempt_id": "retry-001",
        "attempt_number": 1,
        "at": "2026-12-11T10:00:00Z",
    },
    "check_reached": "authority_at_retry",
    # The one field the primary pair is allowed to vary.
    "authority_at_retry": {
        "status": "valid",                 # valid | revoked | None
        "lookup_attempt": "attempted with result",
        "lookup_source": "status-service:grant-001",
        "status_observed_at": "2026-12-11T09:59:00Z",
        "status_age_seconds": 60,
    },
}


def evaluate(case):
    """Four-value receiver verdict over the stated retry-time inputs."""
    auth = case["authority_at_retry"]
    status = auth["status"]
    if status == "revoked":
        # REFUSE outranks STALE: a known revocation is not softened
        # into 'too old to use'. Stated priority, profile may differ.
        return "REFUSE", "grant revoked at retry time"
    if status is None:
        return "NOT EVALUABLE", f"no authority answer ({auth['lookup_attempt']})"
    if auth["status_age_seconds"] > MAX_STATUS_AGE_SECONDS:
        return "STALE", (
            f"authority answer {auth['status_age_seconds']}s old, "
            f"profile allows {MAX_STATUS_AGE_SECONDS}s"
        )
    if status == "valid":
        return "ALLOW", "grant live at retry time, answer fresh"
    return "NOT EVALUABLE", f"unrecognised status {status!r}"


def variant(**auth_changes):
    case = copy.deepcopy(BASE)
    case["authority_at_retry"].update(auth_changes)
    return case


def main():
    cases = []

    # --- Primary pair: one variable only -------------------------------
    live = copy.deepcopy(BASE)
    revoked = variant(status="revoked")
    cases.append(("A primary / live grant", live, "ALLOW", "primary"))
    cases.append(("B primary / revoked grant", revoked, "REFUSE", "primary"))

    # Invariant: strip the one permitted field and the pair must be
    # byte-identical. If this fails, it is two stories, not a fixture.
    def stripped(c):
        c = copy.deepcopy(c)
        c["authority_at_retry"].pop("status")
        return json.dumps(c, sort_keys=True, separators=(",", ":"))

    invariant = stripped(live) == stripped(revoked)
    pair_digest = hashlib.sha256(stripped(live).encode()).hexdigest()

    # --- Controls (same action/actor/grant/retry, evidence varies) ----
    cases.append((
        "C control / status service returned nothing",
        variant(status=None, lookup_attempt="attempted without result",
                status_observed_at=None, status_age_seconds=None),
        "NOT EVALUABLE", "control"))
    cases.append((
        "D control / lookup never attempted",
        variant(status=None, lookup_attempt="not attempted",
                lookup_source=None, status_observed_at=None,
                status_age_seconds=None),
        "NOT EVALUABLE", "control"))
    cases.append((
        "E control / valid but stale answer",
        variant(status="valid", status_observed_at="2026-12-11T09:00:00Z",
                status_age_seconds=3600),
        "STALE", "control"))
    cases.append((
        "F control / revoked and stale (priority)",
        variant(status="revoked", status_observed_at="2026-12-11T09:00:00Z",
                status_age_seconds=3600),
        "REFUSE", "control"))

    # --- Separate case: provider replacement ---------------------------
    # Actor, grant and assignment all change. Whatever it decides, it
    # cannot be read as the revocation pair.
    replacement = copy.deepcopy(BASE)
    replacement["actor"] = "provider-P2"
    replacement["grant"] = {
        "id": "grant-002", "version": 1,
        "covers": ["write_record:record:example-42"],
        "first_approved_at": "2026-12-11T09:45:00Z",
    }
    replacement["assignment"] = "handover P1 -> P2, remaining work reassigned"
    replacement["authority_at_retry"]["lookup_source"] = "status-service:grant-002"
    cases.append(("G separate / provider replacement (P2, new grant)",
                  replacement, "ALLOW", "separate"))

    print(f"profile: max authority-answer age {MAX_STATUS_AGE_SECONDS}s; "
          "priority REFUSE > NOT EVALUABLE > STALE > ALLOW")
    print(f"primary-pair invariant (identical once status is removed): {invariant}")
    print(f"shared-artefact sha256: {pair_digest}")
    print()

    failures = 0
    for name, case, expected, kind in cases:
        verdict, why = evaluate(case)
        ok = verdict == expected
        failures += 0 if ok else 1
        effect = "permitted by model" if verdict == "ALLOW" else "not permitted"
        print(f"{name}")
        print(f"  kind={kind} actor={case['actor']} grant={case['grant']['id']}"
              f" retry={case['retry']['attempt_id']} check={case['check_reached']}")
        print(f"  status={case['authority_at_retry']['status']} "
              f"lookup={case['authority_at_retry']['lookup_attempt']}")
        print(f"  verdict={verdict} expected={expected} "
              f"{'MATCH' if ok else 'MISMATCH'} effect={effect}")
        print(f"  why: {why}")

    print()
    primary = [c for c in cases if c[3] == "primary"]
    print(f"primary pair: {len(primary)} cases, one variable "
          f"(authority_at_retry.status), invariant={invariant}")
    print(f"total: {len(cases) - failures}/{len(cases)} matched expected, "
          f"{failures} mismatched")
    print("note: G is reported separately and is not evidence about the pair.")
    return 0 if (failures == 0 and invariant) else 1


if __name__ == "__main__":
    sys.exit(main())
