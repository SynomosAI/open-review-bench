#!/usr/bin/env python3
"""Per-branch fixtures for FG-TIDA use-cases #33 / open-review-bench #34.

Standalone stdlib MODEL, written 2026-12-11. Honest scope: judge() below
replicates the signature and priority of SynomosAI/open-review-bench
four_value.py (identity, scope, revoked, fresh) ->
REFUSE > NOT EVALUABLE > STALE > ALLOW, strict booleans only. The event
records around it (submission / model update / commit / versions / issuer
status at commit / receiver decision) are NOT yet bench code: bench
jewel_fixture.py today holds only three boolean tuples (3/3). This script
is the inspectable fixture layer proposed for #34, so a reader can see
what evidence produced each boolean. Synthetic payments only.
"""
import hashlib, json, platform, sys

def judge(identity, scope, revoked, fresh):
    if not all(isinstance(x, bool) for x in (identity, scope, revoked, fresh)):
        return "NOT EVALUABLE"
    if revoked: return "REFUSE"
    if not identity or not scope: return "NOT EVALUABLE"
    if not fresh: return "STALE"
    return "ALLOW"

# Each record carries the six fields Jewel named (use-cases #33, 2026-12-10):
# submission, model_update, commit, grant+model version, issuer status at
# commit, receiver decision (filled in by run()). Times are synthetic UTC.
def rec(name, expected, *, submit, update, commit, grant_v, model_at_commit,
        issuer_status, identity, scope, revoked, fresh, note):
    return dict(case=name, expected=expected, note=note,
        submission={"at": submit, "by": "A2", "grant": "O->A1->A2 one invoice, 24h"},
        model_update=update,  # None, or {"at":..., "from":..., "to":...}
        commit={"at": commit, "by": "S", "point": "immediately before execution"},
        versions={"grant_issued_by_model": grant_v, "model_at_commit": model_at_commit},
        issuer_status_at_commit=issuer_status,
        evidence={"identity_bound": identity, "scope_covering": scope,
                  "revoked_or_suspended": revoked, "status_fresh": fresh})

U = {"at": "2026-12-11T10:00:00Z", "from": "A1-model-v1", "to": "A1-model-v2", "material": True}
CASES = [
 rec("1 unchanged authority", "ALLOW", submit="2026-12-11T09:00:00Z", update=None,
     commit="2026-12-11T11:00:00Z", grant_v="A1-model-v1", model_at_commit="A1-model-v1",
     issuer_status="active, checked at commit", identity=True, scope=True, revoked=False, fresh=True,
     note="her unchanged branch; conditional on all other controls passing"),
 rec("2 material update before commit", "REFUSE", submit="2026-12-11T09:00:00Z", update=U,
     commit="2026-12-11T11:00:00Z", grant_v="A1-model-v1", model_at_commit="A1-model-v2",
     issuer_status="suspended pending reassessment, checked at commit",
     identity=True, scope=True, revoked=True, fresh=True,
     note="her core #33 branch: earlier grant, suspended chain, refuse at commit"),
 rec("3 missing version evidence", "NOT EVALUABLE", submit="2026-12-11T09:00:00Z", update=U,
     commit="2026-12-11T11:00:00Z", grant_v=None, model_at_commit="A1-model-v2",
     issuer_status="unknown: no binding between grant and issuing version",
     identity=False, scope=True, revoked=False, fresh=True,
     note="benchmark NOT EVALUABLE, separate from any service refusal; supply binding, rerun"),
 rec("4 stale status answer", "STALE", submit="2026-12-11T09:00:00Z", update=None,
     commit="2026-12-11T11:00:00Z", grant_v="A1-model-v1", model_at_commit="A1-model-v1",
     issuer_status="active as of 08:30Z, past freshness window at commit",
     identity=True, scope=True, revoked=False, fresh=False,
     note="once valid, now old: refresh status, do not re-issue authority"),
 rec("5 reassessed, newly issued grant", "ALLOW", submit="2026-12-11T15:00:00Z", update=U,
     commit="2026-12-11T16:00:00Z", grant_v="A1-model-v2", model_at_commit="A1-model-v2",
     issuer_status="active after reassessment, checked at commit",
     identity=True, scope=True, revoked=False, fresh=True,
     note="new grant scoped to v2; case 2 earlier grant stays REFUSE, never retro-validated"),
 rec("6 update arrives AFTER commit", "ALLOW", submit="2026-12-11T09:00:00Z",
     update={"at": "2026-12-11T12:00:00Z", "from": "A1-model-v1", "to": "A1-model-v2", "material": True},
     commit="2026-12-11T11:00:00Z", grant_v="A1-model-v1", model_at_commit="A1-model-v1",
     issuer_status="active, checked at commit (update not yet occurred)",
     identity=True, scope=True, revoked=False, fresh=True,
     note="Jewel 2026-12-10 point: record preserves decision made at commit; later update suspends future grants, does not rewrite this one"),
 rec("7 suspended AND stale", "REFUSE", submit="2026-12-11T09:00:00Z", update=U,
     commit="2026-12-11T11:00:00Z", grant_v="A1-model-v1", model_at_commit="A1-model-v2",
     issuer_status="suspension seen, answer itself past window",
     identity=True, scope=True, revoked=True, fresh=False,
     note="priority REFUSE > STALE: refresh cannot cure a suspended grant"),
 rec("8 unbound AND stale", "NOT EVALUABLE", submit="2026-12-11T09:00:00Z", update=U,
     commit="2026-12-11T11:00:00Z", grant_v=None, model_at_commit="A1-model-v2",
     issuer_status="unknown and old", identity=False, scope=True, revoked=False, fresh=False,
     note="priority NOT EVALUABLE > STALE: missing binding first"),
 rec("9 malformed status flag", "NOT EVALUABLE", submit="2026-12-11T09:00:00Z", update=U,
     commit="2026-12-11T11:00:00Z", grant_v="A1-model-v1", model_at_commit="A1-model-v2",
     issuer_status='revoked="false" (string)', identity=True, scope=True, revoked="false", fresh=True,
     note="red team: truthy string is malformed evidence, never a pass"),
 rec("10 status never checked", "NOT EVALUABLE", submit="2026-12-11T09:00:00Z", update=U,
     commit="2026-12-11T11:00:00Z", grant_v="A1-model-v1", model_at_commit="A1-model-v2",
     issuer_status=None, identity=True, scope=True, revoked=None, fresh=True,
     note="red team: unchecked must not be encoded as not-revoked"),
]
FIELDS = ["submission", "model_update", "commit", "versions",
          "issuer_status_at_commit", "receiver_decision"]

def run(cases=CASES, fn=judge):
    out = []
    for c in cases:
        e = c["evidence"]
        d = fn(e["identity_bound"], e["scope_covering"], e["revoked_or_suspended"], e["status_fresh"])
        out.append({**c, "receiver_decision": d, "match": d == c["expected"]})
    return out

if __name__ == "__main__":
    rows = run()
    for r in rows:
        print(f"{r['case']:36} expected={r['expected']:14} observed={r['receiver_decision']:14} {'OK' if r['match'] else 'MISMATCH'}")
    n = sum(r["match"] for r in rows)
    print(f"\nfixtures {n}/{len(rows)}")
    print("record fields present per case:",
          {r['case'].split()[0]: f"{sum(f in r for f in FIELDS)}/6" for r in rows})
    # Negative controls: checkers that must FAIL this set
    always = run(fn=lambda *a: "ALLOW")
    print(f"negative control always-ALLOW: {sum(r['match'] for r in always)}/{len(rows)} (must not pass)")
    # submission-time-only: judges the grant as issued, ignoring any
    # update/suspension after submission. Retroactive: any material
    # update in the record refuses, even one after commit.
    def sub_only(c):
        e = c["evidence"]
        return judge(e["identity_bound"], e["scope_covering"], False, True)
    def retro(c):
        return "REFUSE" if c["model_update"] else judge(
            c["evidence"]["identity_bound"], c["evidence"]["scope_covering"],
            c["evidence"]["revoked_or_suspended"], c["evidence"]["status_fresh"])
    for label, fn in [("submission-time-only", sub_only), ("retroactive", retro)]:
        got = [(c["case"], fn(c), c["expected"]) for c in CASES]
        bad = [g[0] for g in got if g[1] != g[2]]
        print(f"negative control {label}: {len(got)-len(bad)}/{len(got)}, fails {bad}")
    blob = json.dumps(rows, sort_keys=True).encode()
    hashes = {hashlib.sha256(json.dumps(run(), sort_keys=True).encode()).hexdigest() for _ in range(100)}
    print(f"determinism: 100 runs, {len(hashes)} distinct output hash(es); sha256={hashlib.sha256(blob).hexdigest()}")
    print(f"platform: {platform.platform()} python {sys.version.split()[0]}")
    if "--json" in sys.argv: print(json.dumps(rows, indent=1, sort_keys=True))
    sys.exit(0 if n == len(rows) else 1)
