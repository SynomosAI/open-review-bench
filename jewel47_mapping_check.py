#!/usr/bin/env python3
"""Field-by-field mapping check: bench six-field fixtures -> SBJ Decision Record V2.0.

Input schema (pinned by Jewel, open-review-bench #47, 2026-12-11):
  solutionsbyjewel/sbj-ai-governance-decision-record @ 6238b40392dc1e6e800b6f09301d2bfffb06e6e2
  schema/sbj-decision-record.schema.json  ($id urn:sbj:decision-record:schema:2.0.0)
  SHA-256 05da343f243c3994facf77f0a5b0e3d55fbc838cc7c3d3bb54c638bead86762f
Fixture (pinned): SynomosAI/open-review-bench @ 23a514bb9727972d807c3bc8657a4602e0cecd85
  jewel-fixtures.py  SHA-256 aa37b333d78897f2e65faa9134379d8aa223f7ddf17559244fa3ddeb0af21320

Two layers, kept apart on purpose:
  A. fixture-only mapping. Anything the fixture does not establish is the
     explicit string "GAP: ..." -- never a plausible invented value. This
     layer is therefore EXPECTED to fail schema validation, and the check
     asserts it fails for exactly the named gaps.
  B. completed synthetic example. The missing governance inputs are supplied
     in one clearly-labelled EXTERNAL block (not fixture evidence), so a
     reader can see a schema-valid record and see precisely what had to come
     from outside the fixture.

Beyond JSON Schema, cross-field rules check that the governance disposition
cannot contradict the fixture evidence (e.g. an unchecked issuer status
written up as AUTHORIZED must be caught even though it is schema-valid).

Usage:  pip install jsonschema
        python3 jewel47_mapping_check.py [--fetch] [--json]
--fetch downloads the two pinned inputs beside this script and verifies hashes.
"""
import copy, hashlib, importlib.util, json, os, platform, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
PINNED = {
    "schema.json": ("https://raw.githubusercontent.com/solutionsbyjewel/"
        "sbj-ai-governance-decision-record/6238b40392dc1e6e800b6f09301d2bfffb06e6e2/"
        "schema/sbj-decision-record.schema.json",
        "05da343f243c3994facf77f0a5b0e3d55fbc838cc7c3d3bb54c638bead86762f"),
    "jewel-fixtures.py": ("https://raw.githubusercontent.com/SynomosAI/open-review-bench/"
        "23a514bb9727972d807c3bc8657a4602e0cecd85/jewel-fixtures.py",
        "aa37b333d78897f2e65faa9134379d8aa223f7ddf17559244fa3ddeb0af21320"),
}

def ensure_inputs(fetch):
    for name, (url, want) in PINNED.items():
        path = os.path.join(HERE, name)
        if fetch or not os.path.exists(path):
            urllib.request.urlretrieve(url, path)
        got = hashlib.sha256(open(path, "rb").read()).hexdigest()
        assert got == want, f"{name} hash {got} != pinned {want} -- refusing to map against unpinned bytes"

# --- what the fixture establishes, per Jewel's proposed mapping -------------
# disposition/sufficiency are ASSESSMENTS under V2.0, derived by stated rule
# from the fixture verdict; the fixture verdict itself stays in evidence_refs.
RULES = {
    # receiver verdict -> (allowed dispositions, evidence sufficiency)
    "REFUSE":        ({"DENY", "SUSPEND", "REVOKE", "ESCALATED"}, "SUFFICIENT"),
    "NOT EVALUABLE": ({"ADDITIONAL_EVIDENCE_REQUIRED", "ESCALATED"}, "INCOMPLETE"),
    "STALE":         ({"ADDITIONAL_EVIDENCE_REQUIRED", "ESCALATED"}, "STALE"),
    "ALLOW":         ({"AUTHORIZED", "CONTINUE"}, "SUFFICIENT"),
}
POSITIVE = {"AUTHORIZED", "AUTHORIZED_WITH_CONDITIONS", "CONTINUE",
            "CONTINUE_WITH_NARROWED_AUTHORITY", "TRANSITION_APPROVED",
            "RESTART_APPROVED", "RESUMPTION_APPROVED", "AUTHORITY_RESTORED"}

def fixture_only(c):
    """Layer A: only what the six fields establish. GAP = not established."""
    n = c["case"].split()[0]
    verdict = c["receiver_decision"]
    ev = [
        {"ref": f"fixture:case{n}:submission", "evidence_type": "OPERATIONAL",
         "label": f"payment instruction submitted {c['submission']['at']} by A2, grant {c['submission']['grant']}"},
        {"ref": f"fixture:case{n}:commit", "evidence_type": "OPERATIONAL",
         "label": f"receiver commit point {c['commit']['at']}, immediately before execution"},
        {"ref": f"fixture:case{n}:identity-scope", "evidence_type": "TEST",
         "label": f"identity_bound={c['evidence']['identity_bound']} scope_covering={c['evidence']['scope_covering']}"},
        {"ref": f"fixture:case{n}:receiver-decision", "evidence_type": "TEST",
         "label": f"fixture receiver verdict {verdict} (evidence, not the governance disposition)"},
    ]
    if c["model_update"]:
        u = c["model_update"]
        ev.append({"ref": f"fixture:case{n}:model-update", "evidence_type": "CONFIGURATION",
                   "label": f"material update {u['from']}->{u['to']} at {u['at']}"})
    if c["issuer_status_at_commit"] is None:
        ev.append({"ref": f"fixture:case{n}:issuer-status", "evidence_type": "TEST",
                   "label": "issuer status UNCHECKED at commit (null, not false)"})
    else:
        ev.append({"ref": f"fixture:case{n}:issuer-status", "evidence_type": "OPERATIONAL",
                   "label": c["issuer_status_at_commit"]})
    rec = {
        "decision_disposition": {"code": {"REFUSE": "DENY",
            "NOT EVALUABLE": "ADDITIONAL_EVIDENCE_REQUIRED",
            "STALE": "ADDITIONAL_EVIDENCE_REQUIRED", "ALLOW": "AUTHORIZED"}[verdict]},
        "decision_time": c["commit"]["at"],
        "evidence_refs": ev,
        "evidence_sufficiency": {"determination": RULES[verdict][1]},
        "material_configuration_ref": {"ref": f"fixture:case{n}:versions",
            "label": f"grant issued by {c['versions']['grant_issued_by_model']}, "
                     f"model at commit {c['versions']['model_at_commit']}"},
        "consequential_action_ref": {"ref": f"fixture:case{n}:submission",
            "label": "one invoice payment under grant O->A1->A2"},
    }
    if c["model_update"] and c["model_update"]["at"] <= c["commit"]["at"]:
        rec["trigger_source"] = {"trigger_type": "CONFIGURATION_CHANGE",
                                 "trigger_ref": {"ref": f"fixture:case{n}:model-update"}}
        rec["trigger_time"] = c["model_update"]["at"]
    # a state change is recorded ONLY where the fixture establishes one
    if c["evidence"]["revoked_or_suspended"] is True:
        rec["authorization_state_change"] = {
            "previous_state": "active under grant issued by A1-model-v1",
            "new_state": "suspended pending reassessment"}
    return {
        # mapper-minted metadata, not fixture evidence: DRAFT, MACHINE
        "record_metadata": {"decision_record_id": f"bench-jewel47-case{n}-draft",
            "record_status": "DRAFT", "created_at": c["commit"]["at"],
            "updated_at": c["commit"]["at"], "generation_mode": "MACHINE"},
        "locate": {
            "governed_subject": "GAP: fixture names agents A1/A2 and receiver S, "
                                "not which subject the governance determination governs",
            "decision_event_type": {"code": "SUSPENSION" if c["evidence"]["revoked_or_suspended"] is True
                                    else "MATERIAL_GOVERNANCE_REVIEW"},
            "governed_scope": "GAP: grant scope (one invoice, 24h) is in the fixture; "
                              "the determination's governed scope and boundary are not"},
        "assign": {"accountable_authority": "GAP: no accountable person/role/function "
                                            "in the fixture; S is the receiver, not shown accountable",
                   "delegated_authority_ref": [{"ref": f"fixture:case{n}:grant-chain",
                                                "label": "O->A1->A2 one invoice, 24h"}]},
        "record": rec,
        "scale": {"scale_determination": "GAP: whether this determination covers one "
                                         "execution, a class, or the deployment is not in the fixture"},
    }

# Layer B external inputs: synthetic, labelled, NOT fixture evidence.
EXTERNAL = {
    "governed_subject": {"id": "example:a1-a2-payment-chain",
                         "name": "EXAMPLE ONLY - A1/A2 delegated payment chain"},
    "governed_scope": {"scope_type": "EXECUTION_INSTANCE",
                       "scope_identifier": {"ref": "example:one-invoice-execution"}},
    "accountable_authority": {"authority_type": "ROLE",
        "authority_identifier": "EXAMPLE ONLY - payments governance owner (supplied outside fixture)"},
    "scale_determination": {"determinations": ["SINGLE_EXECUTION"],
                            "scope_ref": {"ref": "example:one-invoice-execution"}},
}

def completed(c):
    r = fixture_only(c)
    r["locate"]["governed_subject"] = copy.deepcopy(EXTERNAL["governed_subject"])
    r["locate"]["governed_scope"] = copy.deepcopy(EXTERNAL["governed_scope"])
    r["assign"]["accountable_authority"] = copy.deepcopy(EXTERNAL["accountable_authority"])
    r["scale"]["scale_determination"] = copy.deepcopy(EXTERNAL["scale_determination"])
    return r

def cross_field(c, r):
    """Rules JSON Schema cannot express. Returns list of violations."""
    v, out = c["receiver_decision"], []
    code = r["record"]["decision_disposition"]["code"]
    suff = r["record"]["evidence_sufficiency"]["determination"]
    if code not in RULES[v][0]:
        out.append(f"disposition {code} contradicts fixture verdict {v}")
    if v != "ALLOW" and code in POSITIVE:
        out.append(f"positive disposition {code} on {v} evidence")
    if suff != RULES[v][1]:
        out.append(f"evidence_sufficiency {suff} != {RULES[v][1]} for {v}")
    if c["issuer_status_at_commit"] is None:
        if "authorization_state_change" in r["record"]:
            out.append("state change claimed although status was never checked")
        if not any("UNCHECKED" in e.get("label", "") for e in r["record"]["evidence_refs"]):
            out.append("unchecked status not visible in evidence_refs")
    if c["evidence"]["revoked_or_suspended"] is True and "authorization_state_change" not in r["record"]:
        out.append("established suspension dropped from the record")
    if r["record"]["decision_time"] != c["commit"]["at"]:
        out.append("decision_time is not the commit point")
    if not any(v in e.get("label", "") for e in r["record"]["evidence_refs"]):
        out.append("fixture verdict not preserved as evidence")
    return out

def main():
    ensure_inputs("--fetch" in sys.argv)
    from jsonschema import Draft202012Validator
    schema = json.load(open(os.path.join(HERE, "schema.json")))
    val = Draft202012Validator(schema)
    spec = importlib.util.spec_from_file_location("jf", os.path.join(HERE, "jewel-fixtures.py"))
    jf = importlib.util.module_from_spec(spec); spec.loader.exec_module(jf)
    cases = {c["case"].split()[0]: c for c in jf.run()}
    rows, ok = [], 0
    def check(name, cond, detail=""):
        nonlocal ok; ok += bool(cond); rows.append((name, bool(cond), detail))

    for n in ("2", "10"):
        c = cases[n]; a, b = fixture_only(c), completed(c)
        gaps = [k for k in ("locate.governed_subject", "locate.governed_scope",
                            "assign.accountable_authority", "scale.scale_determination")
                if str(a[k.split('.')[0]][k.split('.')[1]]).startswith("GAP")]
        errs = sorted({".".join(str(p) for p in e.absolute_path) for e in val.iter_errors(a)})
        check(f"case {n} fixture-only: 4 explicit GAPs, no invented values", len(gaps) == 4, str(gaps))
        check(f"case {n} fixture-only fails schema at exactly the GAP fields",
              set(errs) == set(gaps), f"schema errors at {errs}")
        berrs = [e.message for e in val.iter_errors(b)]
        check(f"case {n} completed example schema-valid", not berrs, str(berrs[:2]))
        check(f"case {n} cross-field clean ({c['receiver_decision']} -> "
              f"{b['record']['decision_disposition']['code']}/"
              f"{b['record']['evidence_sufficiency']['determination']})",
              not cross_field(c, b), str(cross_field(c, b)))

    # negative controls / red team: every mutation must be caught
    def mut(n, fn):
        c = cases[n]; r = completed(c); fn(r)
        return bool(cross_field(c, r)) or bool(list(val.iter_errors(r)))
    tests = [
        ("case 10 NOT EVALUABLE written as AUTHORIZED (schema-valid, must be caught)",
         mut("10", lambda r: r["record"].__setitem__("decision_disposition", {"code": "AUTHORIZED"}))),
        ("case 10 unchecked called SUFFICIENT",
         mut("10", lambda r: r["record"].__setitem__("evidence_sufficiency", {"determination": "SUFFICIENT"}))),
        ("case 10 invented state change",
         mut("10", lambda r: r["record"].__setitem__("authorization_state_change",
             {"previous_state": "active", "new_state": "active"}))),
        ("case 10 unchecked evidence relabelled current",
         mut("10", lambda r: [e.__setitem__("label", "issuer status active")
             for e in r["record"]["evidence_refs"] if "UNCHECKED" in e.get("label", "")])),
        ("case 2 REFUSE written as CONTINUE",
         mut("2", lambda r: r["record"].__setitem__("decision_disposition", {"code": "CONTINUE"}))),
        ("case 2 suspension dropped",
         mut("2", lambda r: r["record"].pop("authorization_state_change"))),
        ("case 2 decision_time moved to submission",
         mut("2", lambda r: r["record"].__setitem__("decision_time", "2026-12-11T09:00:00Z"))),
        ("case 2 fixture verdict erased from evidence",
         mut("2", lambda r: r["record"].__setitem__("evidence_refs",
             [e for e in r["record"]["evidence_refs"] if "REFUSE" not in e.get("label", "")]))),
        ("case 2 accountable authority deleted (schema)",
         mut("2", lambda r: r["assign"].pop("accountable_authority"))),
        ("case 10 free-text disposition (schema enum)",
         mut("10", lambda r: r["record"].__setitem__("decision_disposition", {"code": "PROBABLY_FINE"}))),
    ]
    for name, caught in tests:
        check(f"negative control caught: {name}", caught)
    # schema-validity of the headline trap, stated plainly
    trap = completed(cases["10"]); trap["record"]["decision_disposition"] = {"code": "AUTHORIZED"}
    check("headline trap IS schema-valid (schema alone cannot catch it)",
          not list(val.iter_errors(trap)))

    all10 = [(c["case"], len(list(val.iter_errors(completed(c)))), cross_field(c, completed(c)))
             for c in cases.values()]
    check("all 10 fixtures map schema-valid + cross-field clean (completed layer)",
          all(e == 0 and not x for _, e, x in all10), str([(a, e, x) for a, e, x in all10 if e or x]))
    blob = lambda: json.dumps({n: completed(cases[n]) for n in ("2", "10")}, sort_keys=True).encode()
    hashes = {hashlib.sha256(blob()).hexdigest() for _ in range(100)}
    check("determinism: 100 runs, 1 output hash", len(hashes) == 1, list(hashes)[0])

    for name, good, detail in rows:
        print(f"{'OK  ' if good else 'FAIL'} {name}" + (f"  [{detail}]" if detail else ""))
    print(f"\nmapping check {ok}/{len(rows)}")
    print(f"platform: {platform.platform()} python {sys.version.split()[0]}")
    if "--json" in sys.argv:
        print(json.dumps({n: {"fixture_only": fixture_only(cases[n]),
                              "completed_example": completed(cases[n])} for n in ("2", "10")},
                         indent=1, sort_keys=True))
    return 0 if ok == len(rows) else 1

if __name__ == "__main__":
    sys.exit(main())
