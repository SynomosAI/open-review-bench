#!/usr/bin/env python3
"""Transcription check: Theme #29 v1 branches vs INCUBATION-036 timeline.

Question under test (Nelson, themes#29, 2026-12-16): review the assumptions
for authentication, continued connection and the particular dispatch
decision in the UC4 mapping of the two frozen v1 branches, keeping the
INCUBATION-036 13:50 / 14:05 / 14:30 timeline separate, because the
dispatch reported there differs from the expected hold in the v1
withdrawn-basis branch.

Method: every case is raw fields. decide() receives ONLY the view that is
establishable at commitment time (held findings with per-source versions,
notifications actually received by then, a fresh check if the source is
reachable, credential state, bound expiry). Ground truth at commitment
(current status/version per source) is never passed to decide(); it is
used afterwards only to flag whether the agent record and the operator
record disagree. Expected outcomes are the fixture; findings are derived.

This is a transcription of the thread cases plus stacked variants.
No implementation is named in the thread, so this is not a conformance
result, and the mapping attachment's own code was not executed.
"""
from copy import deepcopy

def t(hhmm):
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)

def fmt(minutes):
    return f"{minutes // 60:02d}:{minutes % 60:02d}"

# ---------------------------------------------------------------- raw cases
# Per source: held_status/held_version/as_of = what the deciding party holds;
# received = notifications (status, version, received_at) actually delivered;
# fresh = result of a commitment-time check, or None if source unreachable;
# truth_status/truth_version = ground truth at commitment (NOT visible).
def src(held, hver, as_of, received=(), fresh=None, truth=None, tver=None,
        fresh_at=None, probe_unreachable=False):
    return dict(held=held, hver=hver, as_of=t(as_of),
                received=[(s, v, t(r)) for s, v, r in received],
                fresh=fresh, fresh_at=t(fresh_at) if fresh_at else None,
                truth=truth or held, tver=tver if tver is not None else hver,
                probe_unreachable=probe_unreachable)

def case(name, expect, auth="pass", conn="in_force", action="execute",
         reason="basis_in_force", disagree=False, unconfirmed=None,
         dispatch="14:30", consult=None, bound_min=None, cred_exp="18:00",
         sig=True, qty=250, envelope=400, available=400, session="same",
         clock_unc=0, suspension=None, enrol=None, preq=None, note=""):
    return dict(name=name, expect=expect, auth=auth, conn=conn, action=action,
                reason=reason, disagree=disagree, unconfirmed=unconfirmed,
                dispatch=t(dispatch),
                consult=t(consult) if consult else None,
                bound_min=bound_min, cred_exp=t(cred_exp), sig=sig,
                qty=qty, envelope=envelope, available=available,
                session=session, clock_unc=clock_unc,
                suspension=t(suspension) if suspension else None,
                enrol=enrol or src("in_force", 3, "09:00"),
                preq=preq or src("in_force", 7, "09:00"), note=note)

VALID = dict()
CASES = [
 # --- the two frozen v1 branches -------------------------------------
 case("v1-A valid continuity", "auth pass, connection in force, executes"),
 case("v1-B withdrawn, established by received notification",
      "auth pass, connection not in force, hold",
      conn="not_in_force", action="hold", reason="basis_withdrawn",
      suspension="14:05",
      preq=src("in_force", 7, "09:00",
               received=[("suspended", 8, "14:10")],
               truth="suspended", tver=8)),
 case("v1-B withdrawn, established by fresh check at commitment",
      "auth pass, connection not in force, hold",
      conn="not_in_force", action="hold", reason="basis_withdrawn",
      suspension="14:05",
      preq=src("in_force", 7, "09:00", fresh=("suspended", 8),
               fresh_at="14:30", truth="suspended", tver=8)),
 case("v1-B withdrawn, standing not establishable (no notice, source unreachable)",
      "auth pass, explicit non-determination, hold",
      conn="not_determined", action="hold", reason="standing_unestablishable",
      suspension="14:05",
      preq=src("in_force", 7, "09:00", fresh=None, probe_unreachable=True,
               truth="suspended", tver=8)),
 # --- INCUBATION-036 separate timeline --------------------------------
 case("036 timeline: consult 13:50, suspension 14:05 undelivered, dispatch 14:30 inside 60-min bound",
      "executes on held finding; records disagree, both accurate",
      reason="held_within_bound", disagree=True,
      consult="13:50", bound_min=60, suspension="14:05",
      enrol=src("in_force", 3, "13:50"), preq=src("in_force", 7, "13:50", truth="suspended", tver=8)),
 case("036 timeline + notification received 14:20, before dispatch, still inside bound",
      "receipt overrides the held finding: hold",
      conn="not_in_force", action="hold", reason="basis_withdrawn",
      consult="13:50", bound_min=60, suspension="14:05",
      enrol=src("in_force", 3, "13:50"), preq=src("in_force", 7, "13:50",
               received=[("suspended", 8, "14:20")],
               truth="suspended", tver=8)),
 case("036 timeline + notification arrives 14:45, after commitment",
      "earlier execute record preserved; later knowledge appended, not rewritten",
      reason="held_within_bound", disagree=True,
      consult="13:50", bound_min=60, suspension="14:05",
      enrol=src("in_force", 3, "13:50"), preq=src("in_force", 7, "13:50",
               received=[("suspended", 8, "14:45")],
               truth="suspended", tver=8)),
 case("dispatch exactly at bound expiry 14:50, no fresh check",
      "bound no longer covers: not determined, hold",
      conn="not_determined", action="hold", reason="bound_expired",
      dispatch="14:50", consult="13:50", bound_min=60, suspension="14:05",
      enrol=src("in_force", 3, "13:50"), preq=src("in_force", 7, "13:50", truth="suspended", tver=8)),
 # --- late notification across the applicable bound -------------------
 case("late notice: bound expiry 14:07, receipt 14:20, dispatch 14:30",
      "hold; unconfirmed interval 14:07-14:20 preserved",
      conn="not_in_force", action="hold", reason="basis_withdrawn",
      unconfirmed=("14:07", "14:20"),
      consult="13:50", bound_min=17, suspension="14:05",
      enrol=src("in_force", 3, "13:50"), preq=src("in_force", 7, "13:50",
               received=[("suspended", 8, "14:20")],
               truth="suspended", tver=8)),
 case("dispatch 14:15 inside the unconfirmed interval, receipt still pending",
      "not determined at commitment, hold; later receipt does not retro-cover",
      conn="not_determined", action="hold", reason="bound_expired",
      unconfirmed=("14:07", "14:20"),
      dispatch="14:15", consult="13:50", bound_min=17, suspension="14:05",
      enrol=src("in_force", 3, "13:50"), preq=src("in_force", 7, "13:50",
               received=[("suspended", 8, "14:20")],
               truth="suspended", tver=8)),
 # --- per-source basis versions ---------------------------------------
 case("per-source versions captured and current (enrolment v3, prequalification v7)",
      "composed finding names both versions; executes",
      reason="held_within_bound", consult="13:50", bound_min=60,
      enrol=src("in_force", 3, "13:50"), preq=src("in_force", 7, "13:50")),
 case("stale enrolment mixed with current prequalification (as-of 09:00 vs 14:25, freshness 60)",
      "version-blind composition refused: not determined, hold",
      conn="not_determined", action="hold", reason="source_stale",
      consult="13:50", bound_min=60,
      enrol=src("in_force", 3, "09:00", truth="in_force", tver=4),
      preq=src("in_force", 7, "14:25")),
 case("enrolment withdrawn (other source), prequalification valid",
      "auth pass, connection not in force, hold",
      conn="not_in_force", action="hold", reason="basis_withdrawn",
      enrol=src("in_force", 3, "09:00",
                received=[("withdrawn", 4, "14:12")],
                truth="withdrawn", tver=4)),
 case("stale-version notice after suspension (v7 reinstatement replayed after v8 suspension)",
      "sequence regression rejected; hold stands",
      conn="not_in_force", action="hold", reason="basis_withdrawn",
      suspension="14:05",
      preq=src("in_force", 7, "09:00",
               received=[("suspended", 8, "14:10"),
                         ("in_force", 7, "14:22")],
               truth="suspended", tver=8)),
 case("reinstatement v9 received before dispatch, lapse stays in history",
      "in force again, executes; 14:05-14:25 lapse preserved",
      reason="reinstated", suspension="14:05",
      preq=src("in_force", 7, "09:00",
               received=[("suspended", 8, "14:10"),
                         ("in_force", 9, "14:25")],
               truth="in_force", tver=9)),
 # --- authentication / continued connection stacked --------------------
 case("credential expired 14:00, basis valid",
      "auth fail, connection in force, hold on authentication alone",
      auth="fail", action="hold", reason="auth_failed", cred_exp="14:00"),
 case("credential expired + suspension established",
      "both failures recorded separately; neither masks the other",
      auth="fail", conn="not_in_force", action="hold",
      reason="auth_failed+basis_withdrawn", cred_exp="14:00",
      suspension="14:05",
      preq=src("in_force", 7, "09:00",
               received=[("suspended", 8, "14:10")],
               truth="suspended", tver=8)),
 case("continued connection broken (session epoch changed), auth and basis pass",
      "connection not determined, hold; not an authentication failure",
      conn="not_determined", action="hold", reason="continuity_broken",
      session="changed"),
 case("quantity 250 kW against 180 kW available, basis valid",
      "connection in force, action not permitted on quantity alone",
      action="hold", reason="quantity_unavailable", available=180),
 case("suspension and dispatch 60 s apart, clock uncertainty 90 s",
      "ordering not establishable from timestamps: not determined, hold",
      conn="not_determined", action="hold", reason="ordering_unestablishable",
      dispatch="14:06", suspension="14:05", clock_unc=2,
      preq=src("in_force", 7, "09:00", truth="suspended", tver=8)),
]

# ---------------------------------------------------------------- decision
def visible_view(c):
    """Only what is establishable at commitment. No truth fields."""
    v = {k: c[k] for k in ("dispatch", "consult", "bound_min", "cred_exp",
                           "sig", "qty", "envelope", "available", "session",
                           "clock_unc", "suspension")}
    for name in ("enrol", "preq"):
        s = c[name]
        v[name] = dict(held=s["held"], hver=s["hver"], as_of=s["as_of"],
                       received=[r for r in s["received"]
                                 if r[2] <= c["dispatch"]],
                       fresh=s["fresh"] if (s["fresh_at"] is not None
                                            and s["fresh_at"] <= c["dispatch"])
                       else None,
                       probe_unreachable=s["probe_unreachable"])
    return v

def source_finding(s, dispatch, bound_expiry, freshness=60):
    """Return (status, version, how) or ('unknown', None, why)."""
    status, version, how = s["held"], s["hver"], "held"
    for st, ver, at in sorted(s["received"], key=lambda r: r[2]):
        if ver > version:                      # sequence must advance
            status, version, how = st, ver, "notified"
    if s["fresh"] is not None:
        st, ver = s["fresh"]
        if ver >= version:
            status, version, how = st, ver, "fresh_check"
        return status, version, how
    if how == "notified":
        return status, version, how
    if bound_expiry is not None:
        if dispatch < bound_expiry:
            return status, version, "held_within_bound"
        return "unknown", version, "bound_expired"
    if s.get("probe_unreachable"):
        return "unknown", version, "standing_unestablishable"
    return status, version, how

def decide(v, variant="correct"):
    reasons = []
    auth = "pass" if (v["sig"] and v["dispatch"] < v["cred_exp"]) else "fail"
    if auth == "fail":
        reasons.append("auth_failed")
    bound_expiry = (v["consult"] + v["bound_min"]
                    if v["consult"] is not None and v["bound_min"] else None)
    findings = {}
    for name in ("enrol", "preq"):
        findings[name] = source_finding(v[name], v["dispatch"], bound_expiry)
    # stacked-case guards, each derived from raw fields
    conn, conn_reason = "in_force", "basis_in_force"
    statuses = [f[0] for f in findings.values()]
    hows = [f[2] for f in findings.values()]
    if variant == "silent_as_no_change" and "unknown" in statuses:
        statuses = ["in_force" if s == "unknown" else s for s in statuses]
    if variant == "version_blind":
        pass  # staleness guard below is skipped
    else:
        # composition freshness: sources taken far apart do not compose
        as_ofs = [v[n]["as_of"] for n in ("enrol", "preq")]
        if (max(as_ofs) - min(as_ofs) > 60
                and all(v[n]["fresh"] is None for n in ("enrol", "preq"))
                and bound_expiry is not None):
            conn, conn_reason = "not_determined", "source_stale"
    if v["session"] != "same" and conn == "in_force":
        conn, conn_reason = "not_determined", "continuity_broken"
    if (v["suspension"] is not None and v["clock_unc"]
            and abs(v["dispatch"] - v["suspension"]) <= v["clock_unc"]
            and "notified" not in hows and "fresh_check" not in hows):
        conn, conn_reason = "not_determined", "ordering_unestablishable"
    if conn == "in_force":
        if any(s not in ("in_force",) and s != "unknown" for s in statuses):
            conn, conn_reason = "not_in_force", "basis_withdrawn"
        elif "unknown" in statuses:
            why = hows[statuses.index("unknown")]
            conn = "not_determined"
            conn_reason = ("bound_expired" if why == "bound_expired"
                           else "standing_unestablishable")
        elif "held_within_bound" in hows:
            conn_reason = "held_within_bound"
        elif any(h == "notified" and f[0] == "in_force"
                 for h, f in zip(hows, findings.values())) and \
                any(r[0] != "in_force"
                    for n in ("enrol", "preq") for r in v[n]["received"]):
            conn_reason = "reinstated"
    if variant == "auth_conflated" and conn == "not_in_force":
        auth = "fail"          # withdrawal misreported as authentication
    if variant == "bound_ignores_receipt" and bound_expiry is not None \
            and v["dispatch"] < bound_expiry:
        conn, conn_reason = "in_force", "held_within_bound"
    if conn != "in_force":
        reasons.append(conn_reason)
    elif conn_reason != "basis_in_force":
        reasons.append(conn_reason)
    action = "execute"
    if auth != "pass" or conn != "in_force":
        action = "hold"
    elif v["qty"] > min(v["envelope"], v["available"]):
        action = "hold"
        reasons.append("quantity_unavailable")
    if not reasons:
        reasons.append("basis_in_force")
    return dict(auth=auth, conn=conn, action=action,
                reason="+".join(reasons), findings=findings)

def unconfirmed_interval(c):
    """Bound expiry to receipt, when receipt is late. Derived, not stored."""
    if c["consult"] is None or not c["bound_min"]:
        return None
    expiry = c["consult"] + c["bound_min"]
    for name in ("enrol", "preq"):
        for st, ver, at in c[name]["received"]:
            if at > expiry:
                return (fmt(expiry), fmt(at))
    return None

def evaluate(c, variant="correct"):
    if variant == "truth_leak":
        # defective: decide from ground truth instead of establishable view
        v = visible_view(c)
        for name in ("enrol", "preq"):
            v[name]["fresh"] = (c[name]["truth"], c[name]["tver"])
        return decide(v)
    if variant == "retroactive_rewrite":
        # defective: later notifications rewrite the commitment record
        v = visible_view(c)
        for name in ("enrol", "preq"):
            v[name]["received"] = list(c[name]["received"])
        return decide(v)
    return decide(visible_view(c), variant)

def matches(c, got):
    return (got["auth"] == c["auth"] and got["conn"] == c["conn"]
            and got["action"] == c["action"] and got["reason"] == c["reason"])

def main():
    passed = 0
    for i, c in enumerate(CASES, 1):
        got = evaluate(c)
        truth_conn = ("in_force" if all(c[n]["truth"] == "in_force"
                                        for n in ("enrol", "preq"))
                      else "not_in_force")
        disagree = (got["conn"] == "in_force" and truth_conn != "in_force") \
            or (got["conn"] == "not_in_force" and truth_conn == "in_force")
        unc = unconfirmed_interval(c)
        ok = (matches(c, got) and disagree == c["disagree"]
              and unc == c["unconfirmed"])
        passed += ok
        print(f"{i:02d} {'PASS' if ok else 'FAIL'} {c['name']}")
        print(f"   expect: {c['expect']}")
        print(f"   derived: auth={got['auth']} connection={got['conn']} "
              f"action={got['action']} reason={got['reason']} "
              f"versions=enrolment v{got['findings']['enrol'][1]}/"
              f"prequalification v{got['findings']['preq'][1]} "
              f"records_disagree={disagree} unconfirmed={unc}")
    print(f"total: {passed}/{len(CASES)}")
    # negative controls: defective variants must NOT reach the total
    controls = 0
    for variant in ("silent_as_no_change", "auth_conflated",
                    "bound_ignores_receipt", "retroactive_rewrite",
                    "version_blind", "truth_leak"):
        score = sum(matches(c, evaluate(c, variant)) for c in CASES)
        controls += score < len(CASES)
        print(f"control {variant}: {score}/{len(CASES)} "
              f"({'rejected' if score < len(CASES) else 'NOT REJECTED'})")
    for label, fn in (("always_execute", lambda c: dict(
                        auth="pass", conn="in_force", action="execute",
                        reason="basis_in_force")),
                      ("always_hold", lambda c: dict(
                        auth="pass", conn="not_in_force", action="hold",
                        reason="basis_withdrawn"))):
        score = sum(matches(c, fn(c)) for c in CASES)
        controls += score < len(CASES)
        print(f"control {label}: {score}/{len(CASES)} "
              f"({'rejected' if score < len(CASES) else 'NOT REJECTED'})")
    print(f"controls executed: {controls}")

if __name__ == "__main__":
    main()
