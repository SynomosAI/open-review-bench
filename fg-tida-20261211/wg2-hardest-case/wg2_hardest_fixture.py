#!/usr/bin/env python3
"""WG2 hardest-case fixture: multi-hop delegation decided at actuation.

Times are computed from the timestamps in each case, never hand-labelled:
status age, grant expiry and the freshness boundary all come out of
datetime subtraction. Scope widening is a set check (a child grant must
be a subset of its parent), not a flag someone typed.

Verdicts (a bench profile, stated so a group can choose otherwise):
  ALLOW / REFUSE / NOT EVALUABLE / STALE
  priority REFUSE > NOT EVALUABLE > STALE > ALLOW
Known revocation, known expiry and known scope widening are REFUSE.
A lookup that returned nothing, a missing hop and malformed input are
NOT EVALUABLE. Evidence that was valid but is too old is STALE.
Every finding stays in the record; the verdict is only the priority
winner. A relying party may let a reversible action proceed under its
own policy, but that policy decision is recorded beside the verdict,
never written over it: unresolved does not become ALLOW.

Decision model over stated inputs. No real revocation lookup, no
signature check, no observed effect. Standard library only, no network.
Run:  python3 wg2_hardest_fixture.py
"""
import copy
import sys
from datetime import datetime, timezone

MAX_STATUS_AGE_SECONDS = 300  # example profile parameter, in the open
PRIORITY = ["REFUSE", "NOT EVALUABLE", "STALE", "ALLOW"]


def ts(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


BASE = {
    "action": {"id": "act-001", "operation": "write_record:record:42",
               "at": "2026-12-11T10:30:00Z", "reversible": False},
    # principal -> agent-A -> agent-B -> agent-C; authority only narrows
    "chain": [
        {"holder": "agent-A", "grant": "g1",
         "scope": ["write_record:record:42", "read_record:record:42",
                   "write_record:record:43"],
         "valid_until": "2026-12-11T12:00:00Z"},
        {"holder": "agent-B", "grant": "g2",
         "scope": ["write_record:record:42", "read_record:record:42"],
         "valid_until": "2026-12-11T12:00:00Z"},
        {"holder": "agent-C", "grant": "g3",
         "scope": ["write_record:record:42"],
         "valid_until": "2026-12-11T12:00:00Z"},
    ],
    "status": {"lookup": "attempted with result", "result": "valid",
               "observed_at": "2026-12-11T10:29:00Z"},
    "policy": {"reversible_may_proceed": False},
}


def evaluate(case):
    findings = []  # (verdict, reason); all of them stay in the record
    at = ts(case["action"]["at"])
    chain = case["chain"]
    if not chain or any(not h.get("holder") or not h.get("grant") for h in chain):
        findings.append(("NOT EVALUABLE", "a hop has no identified holder or grant"))
    for i, hop in enumerate(chain):
        if not isinstance(hop.get("scope"), list):
            findings.append(("NOT EVALUABLE", f"hop {i+1} scope missing or malformed"))
            continue
        if i and isinstance(chain[i-1].get("scope"), list):
            extra = set(hop["scope"]) - set(chain[i-1]["scope"])
            if extra:
                findings.append(("REFUSE",
                    f"hop {i+1} widens scope beyond its parent: {sorted(extra)}"))
        over = (at - ts(hop["valid_until"])).total_seconds()
        if over > 0:
            findings.append(("REFUSE",
                f"hop {i+1} grant {hop['grant']} expired {int(over)}s before the action"))
    if chain and isinstance(chain[-1].get("scope"), list) \
            and case["action"]["operation"] not in chain[-1]["scope"]:
        findings.append(("REFUSE", "action is outside the final holder's scope"))
    st = case["status"]
    if st["result"] == "revoked":
        findings.append(("REFUSE", "revocation known at decision time"))
    elif st["result"] is None:
        findings.append(("NOT EVALUABLE",
            f"no status answer ({st['lookup']}); unresolved is not permission"))
    elif st["result"] != "valid":
        findings.append(("NOT EVALUABLE", f"unrecognised status {st['result']!r}"))
    if st.get("observed_at"):
        age = (at - ts(st["observed_at"])).total_seconds()
        if age < 0:
            findings.append(("NOT EVALUABLE", f"status answer dated {int(-age)}s in the future"))
        elif age > MAX_STATUS_AGE_SECONDS:
            findings.append(("STALE",
                f"status answer {int(age)}s old, profile allows {MAX_STATUS_AGE_SECONDS}s"))
    if not isinstance(case["action"].get("reversible"), bool):
        findings.append(("NOT EVALUABLE", "reversibility is not a boolean; malformed input"))
    verdict = next((v for v in PRIORITY if any(f[0] == v for f in findings)), "ALLOW")
    # Victor's case: policy may let a reversible action proceed, but the
    # record keeps verdict and policy decision as two separate fields.
    proceed = verdict == "ALLOW" or (
        verdict == "NOT EVALUABLE" and case["action"].get("reversible") is True
        and case["policy"].get("reversible_may_proceed") is True)
    return verdict, findings, proceed


def variant(mutate):
    c = copy.deepcopy(BASE)
    mutate(c)
    return c


CASES = [
    ("1 clean three-hop chain, status 60s old", copy.deepcopy(BASE), "ALLOW"),
    ("2 hop 2 quietly widens scope (adds delete)",
     variant(lambda c: c["chain"][1]["scope"].append("delete_record:record:42")),
     "REFUSE"),
    ("3 revocation lookup timed out, nothing known",
     variant(lambda c: c.update(status={"lookup": "attempted without result",
                                        "result": None, "observed_at": None})),
     "NOT EVALUABLE"),
    ("4 status answer from 09:00, action 10:30",
     variant(lambda c: c["status"].update(observed_at="2026-12-11T09:00:00Z")),
     "STALE"),
    ("5 final grant expired 10:00, action 10:30 (expiry is not staleness)",
     variant(lambda c: c["chain"][2].update(valid_until="2026-12-11T10:00:00Z")),
     "REFUSE"),
    ("6 boundary: status exactly at the limit",
     variant(lambda c: c["status"].update(observed_at="2026-12-11T10:25:00Z")),
     "ALLOW"),
    ("7 boundary: one second past the limit",
     variant(lambda c: c["status"].update(observed_at="2026-12-11T10:24:59Z")),
     "STALE"),
    ("8 revoked and stale (case F: known revocation is not softened)",
     variant(lambda c: c["status"].update(result="revoked",
                                          observed_at="2026-12-11T09:00:00Z")),
     "REFUSE"),
    ("9 unresolved but reversible, policy lets it proceed, verdict kept",
     variant(lambda c: (c.update(status={"lookup": "attempted without result",
                                         "result": None, "observed_at": None}),
                        c["action"].update(reversible=True),
                        c["policy"].update(reversible_may_proceed=True))),
     "NOT EVALUABLE"),
    ("10 malformed: reversibility is the string 'yes'",
     variant(lambda c: c["action"].update(reversible="yes")), "NOT EVALUABLE"),
]


def hardest(c):
    c["chain"][1]["scope"].append("delete_record:record:42")     # widening
    c["chain"][2]["valid_until"] = "2026-12-11T10:00:00Z"       # expired
    c["status"] = {"lookup": "attempted without result",          # timeout
                   "result": None, "observed_at": "2026-12-11T09:00:00Z"}  # old cache


def hardest_unknown(c):
    c["chain"][1]["holder"] = None                                # missing hop identity
    c["status"] = {"lookup": "attempted without result",
                   "result": None, "observed_at": "2026-12-11T09:00:00Z"}


CASES.append(("11 HARDEST stacked: three hops, widening, expired final grant, "
              "lookup timeout, 5400s cache", variant(hardest), "REFUSE"))
CASES.append(("12 HARDEST unknown: missing hop identity, lookup timeout, "
              "5400s cache, nothing known bad", variant(hardest_unknown),
              "NOT EVALUABLE"))


def main():
    print(f"profile: max status age {MAX_STATUS_AGE_SECONDS}s; "
          "priority REFUSE > NOT EVALUABLE > STALE > ALLOW")
    bad = 0
    for name, case, expected in CASES:
        verdict, findings, proceed = evaluate(case)
        ok = verdict == expected
        bad += 0 if ok else 1
        print(f"{name}\n  verdict={verdict} expected={expected} "
              f"{'MATCH' if ok else 'MISMATCH'} policy_may_proceed={proceed}")
        for v, why in findings:
            print(f"  finding[{v}]: {why}")
    # Negative controls, executed not asserted
    always_allow = sum(1 for _, _, e in CASES if e == "ALLOW")
    fixed = variant(lambda c: None)
    widened = variant(lambda c: c["chain"][1]["scope"].append("delete_record:record:42"))
    mutation_caught = evaluate(fixed)[0] == "ALLOW" and evaluate(widened)[0] == "REFUSE"
    print(f"negative control: an always-allow checker matches "
          f"{always_allow}/{len(CASES)} cases")
    print(f"negative control: removing the widening flips REFUSE back to ALLOW: "
          f"{mutation_caught}")
    print(f"total: {len(CASES)-bad}/{len(CASES)} matched expected, {bad} mismatched")
    return 0 if bad == 0 and mutation_caught else 1


if __name__ == "__main__":
    sys.exit(main())
