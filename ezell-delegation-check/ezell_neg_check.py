#!/usr/bin/env python3
"""Runnable checker for draft-ezell-wimse-delegation-interop-profile-00
Section 7 negative matrix NEG-01..12, plus boundary/stacked/extra cases,
A4 cycle-key cases and A6 evidence cases. Stdlib only, deterministic.
Model: tokens are dicts; signatures are real HMAC-SHA256 over canonical
JSON with test keys registered per issuer role (TDA vs workload).
Verdicts: ALLOW / REFUSE / NOT EVALUABLE / STALE,
priority REFUSE > NOT EVALUABLE > STALE > ALLOW.
HTTP mapping per draft S4.1: policy 401/403, availability 503.
"""
import hashlib, hmac, json, sys

NOW = 1_800_000_000
MAX_STATUS_AGE = 300
KEYS = {"tda-key-1": b"tda-test-key", "workload-key-1": b"workload-test-key",
        "attacker-key": b"attacker-test-key"}
TDA = {"https://tda.example": {"keys": {"tda-key-1"}, "algs": {"ES256"},
       "depth_ceiling": 2, "scope_ceiling": {("org/project-alpha/docs", "repo:read"),
                                              ("org/project-alpha/docs", "repo:write")}}}

def canon(d): return json.dumps(d, sort_keys=True, separators=(",", ":")).encode()
def sign(tok, key_id):
    body = {k: v for k, v in tok.items() if k not in ("sig", "key_id", "alg")}
    tok = dict(tok); tok["key_id"] = key_id
    tok["sig"] = hmac.new(KEYS[key_id], canon(body), hashlib.sha256).hexdigest()
    return tok
def sig_ok(tok):
    body = {k: v for k, v in tok.items() if k not in ("sig", "key_id", "alg")}
    exp = hmac.new(KEYS.get(tok.get("key_id"), b""), canon(body), hashlib.sha256).hexdigest()
    return hmac.compare_digest(exp, tok.get("sig", ""))
def par_hash(tok):
    body = {k: v for k, v in tok.items() if k != "sig"}
    return hashlib.sha256(canon(body)).hexdigest()

def base_chain():
    dt0 = sign({"iss": "https://tda.example", "sub": "user-1", "aud": "tool-a",
                "del_depth": 0, "del_max_depth": 2, "exp": NOW + 3600, "iat": NOW - 60,
                "jti": "root-1", "alg": "ES256",
                "scope": [["org/project-alpha/docs", "repo:read"]],
                "cnf_jkt": "holder-key-1"}, "tda-key-1")
    dt1 = sign({"iss": "https://tda.example", "sub": "user-1", "aud": "tool-a",
                "del_depth": 1, "del_max_depth": 2, "exp": NOW + 1800, "iat": NOW - 30,
                "jti": "leaf-1", "alg": "ES256", "par_hash": par_hash(dt0),
                "scope": [["org/project-alpha/docs", "repo:read"]],
                "cnf_jkt": "holder-key-1"}, "tda-key-1")
    return [dt0, dt1]

def gate(chain, *, aud="tool-a", dpop=None, status_age=10, status_reachable=True,
         revoked=(), seen_jti=(), seen_dpop_jti=(), high_impact=False,
         single_use=False, unknown_constraint=False, delegator_revoked_at=None,
         refresh_outcome="none"):
    """Return (verdict, http, reason_code, findings, downstream_calls)."""
    findings = []  # (verdict, http, reason)
    if dpop is None:
        dpop = {"jkt": "holder-key-1", "htm": "POST", "htu": "https://tool-a/invoke",
                "ath_ok": True, "jti": "dpop-1"}
    for i, tok in enumerate(chain):
        tda = TDA.get(tok["iss"])
        if tda is None or tok.get("key_id") not in tda["keys"]:
            findings.append(("REFUSE", 401, "untrusted_issuer")); continue
        if tok.get("alg") not in tda["algs"]:
            findings.append(("REFUSE", 401, "unsupported_alg")); continue
        if not sig_ok(tok):
            findings.append(("REFUSE", 401, "invalid_signature"))
        if i > 0 and tok.get("par_hash") != par_hash(chain[i-1]):
            findings.append(("REFUSE", 401, "par_hash_mismatch"))
        if tok["sub"] != chain[0]["sub"]:
            findings.append(("REFUSE", 403, "sub_mismatch"))
        if i > 0:
            parent_scope = {tuple(s) for s in chain[i-1]["scope"]}
            if not {tuple(s) for s in tok["scope"]} <= parent_scope:
                findings.append(("REFUSE", 403, "scope_escalation"))
            if tok.get("del_max_depth", 0) > chain[i-1].get("del_max_depth", 0):
                findings.append(("REFUSE", 403, "depth_exceeded"))
            if tok["exp"] > chain[i-1]["exp"]:
                findings.append(("REFUSE", 403, "exp_widened"))
        if tok["jti"] in revoked:
            findings.append(("REFUSE", 403, "revoked"))
    n = len(chain) - 1
    eff_max = min(chain[0]["del_max_depth"], TDA[chain[0]["iss"]]["depth_ceiling"])
    if not n < eff_max:
        findings.append(("REFUSE", 403, "depth_exceeded"))
    if chain[-1]["aud"] != aud:
        findings.append(("REFUSE", 403, "aud_mismatch"))
    if unknown_constraint:
        findings.append(("REFUSE", 403, "unknown_constraint"))
    if delegator_revoked_at is not None and chain[-1]["iat"] > delegator_revoked_at:
        findings.append(("REFUSE", 403, "issued_after_revocation"))
    # holder proof
    if not dpop or dpop.get("jkt") != chain[-1].get("cnf_jkt"):
        findings.append(("REFUSE", 401, "cnf_invalid"))
    elif dpop.get("htm") != "POST" or dpop.get("htu") != "https://tool-a/invoke" \
            or not dpop.get("ath_ok") or dpop.get("jti") in seen_dpop_jti:
        findings.append(("REFUSE", 401, "dpop_invalid"))
    if single_use and chain[-1]["jti"] in seen_jti:
        findings.append(("REFUSE", 401, "jti_replay"))
    # freshness: draft S4.2/S7 NEG-08 lumps stale+unreachable into 503 revocation_stale.
    # We keep wire behaviour, but split verdict: reachable-but-old = STALE,
    # unreachable (no evidence) = NOT EVALUABLE.
    if status_age > MAX_STATUS_AGE and not status_reachable:
        findings.append(("STALE", 503, "revocation_stale"))
        findings.append(("NOT EVALUABLE", 503, "revocation_unreachable"))
    elif not status_reachable and high_impact and not single_use:
        findings.append(("NOT EVALUABLE", 503, "revocation_unreachable"))
    elif status_age > MAX_STATUS_AGE and status_reachable:
        # Mikhail's two BND-03 companions. Keep a separate audit outcome.
        if refresh_outcome == "current":
            pass  # refresh succeeds with current, non-revoked status
        elif refresh_outcome == "timeout":
            findings.append(("STALE", 503, "revocation_stale"))
            findings.append(("NOT EVALUABLE", 503, "revocation_unreachable"))
        elif refresh_outcome == "too_old":
            findings.append(("STALE", 503, "revocation_stale"))
        else:
            findings.append(("NOT EVALUABLE", 503, "revocation_unreachable"))
    if not findings:
        return ("ALLOW", 200, "allow", [], 1)
    prio = {"REFUSE": 3, "NOT EVALUABLE": 2, "STALE": 1, "ALLOW": 0}
    top = max(findings, key=lambda f: prio[f[0]])
    return (top[0], top[1], top[2], findings, 0)

def mutate(chain, idx, **kw):
    c = [dict(t) for t in chain]; c[idx].update(kw)
    key = kw.pop("key_id", c[idx].get("key_id", "tda-key-1")) if "key_id" in kw else c[idx].get("key_id", "tda-key-1")
    return [sign(t, t.get("key_id", "tda-key-1")) if j == idx else t for j, t in enumerate(c)]

CASES = []
def case(cid, expect_verdict, expect_http, expect_reason, fn):
    CASES.append((cid, expect_verdict, expect_http, expect_reason, fn))

def build():
    b = base_chain()
    case("POS-01 valid chain", "ALLOW", 200, "allow", lambda: gate(base_chain()))
    case("NEG-01 scope escalation", "REFUSE", 403, "scope_escalation",
         lambda: gate(mutate(b, 1, scope=[["org/project-alpha/secrets", "repo:write"]])))
    deep = base_chain(); dt2 = sign({**deep[1], "del_depth": 2, "jti": "leaf-2",
        "par_hash": par_hash(deep[1])}, "tda-key-1")
    case("NEG-02 depth exceeded", "REFUSE", 403, "depth_exceeded",
         lambda: gate(deep + [dt2]))
    tampered_parent = [dict(b[0], scope=[["org/project-alpha/docs", "repo:write"]]), b[1]]
    tampered_parent[0] = sign(tampered_parent[0], "tda-key-1")
    case("NEG-03 par_hash mismatch", "REFUSE", 401, "par_hash_mismatch",
         lambda: gate(tampered_parent))
    case("NEG-04 sub mismatch", "REFUSE", 403, "sub_mismatch",
         lambda: gate(mutate(b, 1, sub="user-2")))
    case("NEG-05 aud mismatch", "REFUSE", 403, "aud_mismatch",
         lambda: gate(base_chain(), aud="tool-b"))
    case("NEG-06 workload key substitution", "REFUSE", 401, "untrusted_issuer",
         lambda: gate([b[0], sign({k: v for k, v in b[1].items() if k not in ("sig", "key_id")}, "workload-key-1")]))
    case("NEG-07 cnf proof missing", "REFUSE", 401, "cnf_invalid",
         lambda: gate(base_chain(), dpop={"jkt": "other", "htm": "POST",
             "htu": "https://tool-a/invoke", "ath_ok": True, "jti": "dpop-9"}))
    case("NEG-08 stale+unreachable", "NOT EVALUABLE", 503, "revocation_unreachable",
         lambda: gate(base_chain(), status_age=MAX_STATUS_AGE + 1, status_reachable=False))
    bad_sig = [b[0], dict(b[1], sig="00" * 32)]
    case("NEG-09 invalid child signature", "REFUSE", 401, "invalid_signature",
         lambda: gate(bad_sig))
    case("NEG-10 unsupported alg", "REFUSE", 401, "unsupported_alg",
         lambda: gate(mutate(b, 1, alg="none")))
    case("NEG-11 jti replay", "REFUSE", 401, "jti_replay",
         lambda: gate(base_chain(), single_use=True, seen_jti=("leaf-1",)))
    case("NEG-12 dpop target mismatch", "REFUSE", 401, "dpop_invalid",
         lambda: gate(base_chain(), dpop={"jkt": "holder-key-1", "htm": "GET",
             "htu": "https://tool-a/invoke", "ath_ok": True, "jti": "dpop-2"}))
    # boundary freshness
    case("BND-01 age=max-1 unreachable", "ALLOW", 200, "allow",
         lambda: gate(base_chain(), status_age=MAX_STATUS_AGE - 1, status_reachable=False))
    case("BND-02 age=max unreachable", "ALLOW", 200, "allow",
         lambda: gate(base_chain(), status_age=MAX_STATUS_AGE, status_reachable=False))
    case("BND-03 age=max+1 reachable(refresh)", "ALLOW", 200, "allow",
         lambda: gate(base_chain(), status_age=MAX_STATUS_AGE + 1, status_reachable=True, refresh_outcome="current"))
    case("BND-04 high-impact cached-only unreachable", "NOT EVALUABLE", 503, "revocation_unreachable",
         lambda: gate(base_chain(), status_age=10, status_reachable=False, high_impact=True))
    case("BND-05 age=max+1 refresh timeout", "NOT EVALUABLE", 503, "revocation_unreachable",
         lambda: gate(base_chain(), status_age=MAX_STATUS_AGE + 1, status_reachable=True, refresh_outcome="timeout"))
    case("BND-06 age=max+1 refresh returns still too old", "STALE", 503, "revocation_stale",
         lambda: gate(base_chain(), status_age=MAX_STATUS_AGE + 1, status_reachable=True, refresh_outcome="too_old"))
    # stacked hardest: escalation + stale/unreachable + replay
    case("STACK-01 escalation+stale+replay", "REFUSE", 403, "scope_escalation",
         lambda: gate(mutate(b, 1, scope=[["org/project-alpha/secrets", "repo:write"]]),
                      status_age=MAX_STATUS_AGE + 600, status_reachable=False,
                      single_use=True, seen_jti=("leaf-1",)))
    # extra candidates beyond NEG table
    case("EXT-01 issued after delegator revoked", "REFUSE", 403, "issued_after_revocation",
         lambda: gate(base_chain(), delegator_revoked_at=NOW - 3600))
    case("EXT-02 ancestor revoked, leaf fresh", "REFUSE", 403, "revoked",
         lambda: gate(base_chain(), revoked=("root-1",)))
    case("EXT-03 unknown constraint", "REFUSE", 403, "unknown_constraint",
         lambda: gate(base_chain(), unknown_constraint=True))
    case("EXT-04 exp widened", "REFUSE", 403, "exp_widened",
         lambda: gate(mutate(b, 1, exp=NOW + 7200)))
    fork_a = sign({**b[1], "jti": "fork-a"}, "tda-key-1")
    fork_b = sign({**b[1], "jti": "fork-b"}, "tda-key-1")
    case("EXT-05 forked children both valid alone", "ALLOW", 200, "allow",
         lambda: (gate([b[0], fork_a])[0], 200, "allow", [], 1)
                 if gate([b[0], fork_b])[0] == "ALLOW" else gate([b[0], fork_b]))

def a4_cycle():
    # chain of (agent_id, instance, key): keys compared three ways
    scenarios = {
        "true cycle same agent+key": [("A", "i1", "k1"), ("B", "i2", "k2"), ("A", "i1", "k1")],
        "legal revisit diff instance+key": [("A", "i1", "k1"), ("B", "i2", "k2"), ("A", "i3", "k3")],
        "renamed same key (evasion)": [("A", "i1", "k1"), ("B", "i2", "k2"), ("A2", "i9", "k1")],
    }
    keys = {"agent_id": lambda x: x[0], "key": lambda x: x[2],
            "agent+instance+key": lambda x: x}
    out = {}
    for name, chain in scenarios.items():
        out[name] = {kn: ("CYCLE" if len({kf(x) for x in chain}) < len(chain) else "ok")
                     for kn, kf in keys.items()}
    return out

def a6_evidence():
    recs = {
        "no evidence record": None,
        "evidence stale (age>bound)": {"policy_digest": "p1", "age": 9999, "result": "confined"},
        "digest mismatch": {"policy_digest": "p2", "age": 10, "result": "confined"},
        "fresh matching evidence": {"policy_digest": "p1", "age": 10, "result": "confined"},
    }
    out = {}
    for name, r in recs.items():
        if r is None: out[name] = "NOT EVALUABLE"
        elif r["policy_digest"] != "p1": out[name] = "REFUSE"
        elif r["age"] > MAX_STATUS_AGE: out[name] = "STALE"
        else: out[name] = "ALLOW"
    return out

def main():
    build()
    passed = 0; always_allow_correct = 0
    for cid, ev, eh, er, fn in CASES:
        verdict, http, reason, findings, downstream = fn()
        ok = (verdict, http, reason) == (ev, eh, er) and (downstream == (1 if ev == "ALLOW" else 0))
        passed += ok
        if ev == "ALLOW": always_allow_correct += 1
        extra = ""
        if cid.startswith("STACK"):
            extra = f" findings={len(findings)}:{[f[2] for f in findings]}"
        print(f"{cid}: verdict={verdict} http={http} reason={reason} downstream={downstream} "
              f"expect={ev}/{eh}/{er} {'PASS' if ok else 'FAIL'}{extra}")
    print(f"NEG+boundary+extra: {passed}/{len(CASES)}")
    print(f"always-ALLOW control correct on {always_allow_correct}/{len(CASES)} "
          f"(fails all {len(CASES)-always_allow_correct} negative cases)")
    print("A4 cycle-key table:")
    for name, row in a4_cycle().items(): print(f"  {name}: {row}")
    print("A6 evidence table:")
    for name, v in a6_evidence().items(): print(f"  {name}: {v}")
    return 0 if passed == len(CASES) else 1

if __name__ == "__main__":
    sys.exit(main())
