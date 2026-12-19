#!/usr/bin/env python3
"""Owner-receipt stacked cases for FG-TIDA use-cases #33 (2026-12-16).

Question (T-n-Nelson, use-cases #33, 2026-12-16): how does a material
update reach the decision owner? This checker transcribes that question
into raw record fields and DERIVES every finding from those fields --
timestamps, sequence numbers, who detected, who recorded the suspension,
who received the notice and when, and the issuer version/status actually
observed at commit. Expected verdicts live in a separate table and are
compared only after derivation; no finding is pre-assigned per case.

Verdicts are the four receiver values ALLOW / REFUSE / NOT EVALUABLE /
STALE, priority REFUSE > NOT EVALUABLE > STALE > ALLOW. Two things are
reported separately from the verdict, because the thread asked for both:
  * version_evidence_missing -- missing version evidence is a record
    fact, not the service's decision;
  * propagation_gap / historical_preserved -- a commit made before the
    update (or before the notice arrived) stays the decision that was
    made; a later update never rewrites it, it only flags validity.

Assumptions encoded, for Jewel to confirm or correct (she is asked who
detects and who is authoritative; this checker does not answer for her):
  * authoritative suspension recorders = {"T", "O"} (the termination
    authority designated by O, and O itself, per the use case actors);
  * status freshness window = 15 minutes before commit;
  * a notice counts as reaching the decision owner only when received
    by S (the payment service) with an acknowledgement record id,
    at or before commit (sequence breaks equal timestamps).
Synthetic records only. Same-operator run; not a run of anyone else's
code or attachment.
"""
import copy, hashlib, json, platform, sys
from datetime import datetime

PRIO = ["REFUSE", "NOT EVALUABLE", "STALE", "ALLOW"]
AUTHORITATIVE = {"T", "O"}
FRESH_MIN = 15

def T(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None

def before(a_at, a_seq, b_at, b_seq):
    """True/False if a is before b; None if same instant and no sequence."""
    if T(a_at) < T(b_at):
        return True
    if T(a_at) > T(b_at):
        return False
    if a_seq is None or b_seq is None:
        return None
    return a_seq < b_seq

def derive(r):
    """Derive verdict + flags from raw fields only. Never reads expected."""
    f = []  # findings, each a verdict value with a reason
    commit_at, commit_seq = r["commit_at"], r.get("commit_seq")
    upd = r.get("update")
    susp = r.get("suspension")
    notice = r.get("notice")
    obs = r["observed_at_commit"]
    version_missing = obs.get("issuer_version") is None
    gap = False

    # --- record integrity: clocks that run backwards prove nothing
    if notice and notice.get("received_at") and notice.get("sent_at") \
            and T(notice["received_at"]) < T(notice["sent_at"]):
        f.append(("NOT EVALUABLE", "notice received before it was sent"))
    if upd and upd.get("detected_at") and T(upd["detected_at"]) < T(upd["at"]):
        f.append(("NOT EVALUABLE", "update detected before it occurred"))

    # --- did the update precede commit? equal instants need sequence
    upd_before = None
    if upd:
        upd_before = before(upd["at"], upd.get("seq"), commit_at, commit_seq)
        if upd_before is None:
            f.append(("NOT EVALUABLE",
                      "update and commit share an instant, no sequence to order them"))

    # --- owner receipt: notice received by S, acknowledged, by commit
    owner_receipt = False
    if notice and notice.get("received_by") == "S" and notice.get("ack_id") \
            and notice.get("received_at"):
        rb = before(notice["received_at"], notice.get("seq"),
                    commit_at, commit_seq)
        owner_receipt = rb is True or (
            T(notice["received_at"]) == T(commit_at)
            and notice.get("seq") is not None and commit_seq is not None
            and notice["seq"] < commit_seq)

    material = upd.get("material") if upd else None
    if upd and upd_before and material is None:
        f.append(("NOT EVALUABLE",
                  "materiality of the update is disputed/unrecorded"))
    suspension_applies = bool(upd and upd_before and material is True)
    susp_authoritative = bool(susp and susp.get("recorded_by") in AUTHORITATIVE)
    reassessed = r.get("reassessment")
    new_grant = bool(reassessed and r["grant"]["id"] == reassessed.get("new_grant_id"))

    if suspension_applies:
        competing = r.get("competing_active")
        if competing and susp_authoritative:
            prec = r.get("precedence")
            if not prec:
                f.append(("NOT EVALUABLE",
                          "authoritative suspension and authoritative active "
                          "record conflict, no precedence declared"))
            elif prec[0] in AUTHORITATIVE and susp["recorded_by"] == prec[0]:
                f.append(("REFUSE", "precedence gives the suspension record "
                                    "priority over the competing active record"))
            else:
                f.append(("NOT EVALUABLE",
                          "precedence does not resolve this conflict"))
        elif new_grant:
            pass  # reassessed grant: old suspension is history
        elif susp_authoritative and owner_receipt:
            f.append(("REFUSE",
                      "material update before commit, suspension recorded by "
                      f"{susp['recorded_by']}, notice acknowledged by S "
                      "before commit"))
        elif susp_authoritative and not owner_receipt:
            gap = True
            if obs.get("status") == "active" and obs.get("source_record_at") \
                    and T(obs["source_record_at"]) < T(upd["at"]):
                f.append(("STALE",
                          "S never acknowledged the notice and the status it "
                          "observed predates the update: the observation does "
                          "not cover the update, refresh before committing"))
            elif obs.get("status") is None:
                f.append(("NOT EVALUABLE",
                          "suspension exists but never reached S and no status "
                          "was observed at commit"))
            else:
                # full timeline: authority was suspended at commit even
                # though S decided otherwise; flag, do not rewrite.
                f.append(("REFUSE",
                          "authority was suspended at commit; the notice "
                          "reached S only afterwards (propagation gap)"))
        elif susp and not susp_authoritative:
            f.append(("NOT EVALUABLE",
                      f"suspension recorded only by {susp['recorded_by']}, "
                      "not by a declared authority: propagation unproven"))
        else:  # detected, but nobody recorded a suspension
            gap = True
            if obs.get("status") == "active" and obs.get("source_record_at") \
                    and T(obs["source_record_at"]) < T(upd["at"]):
                f.append(("STALE",
                          "update detected, no suspension recorded, and the "
                          "observed status predates the update"))
            else:
                f.append(("NOT EVALUABLE",
                          "material update detected before commit but no "
                          "suspension record exists to check against"))

    # --- version binding at commit
    if version_missing:
        f.append(("NOT EVALUABLE",
                  "issuer version actually observed at commit is missing"))
    elif obs["issuer_version"] != r["grant"]["issued_by_version"]:
        if upd and material is True and upd_before:
            if not new_grant:
                f.append(("REFUSE",
                          "grant was issued by "
                          f"{r['grant']['issued_by_version']} but "
                          f"{obs['issuer_version']} was observed at commit: "
                          "derived authority was never reissued"))
        elif upd and material is None and upd_before:
            f.append(("NOT EVALUABLE",
                      "observed version differs from the issuing version "
                      "but materiality is unrecorded, so invalidation "
                      "cannot be derived"))
        elif upd and material is False:
            pass  # declared non-material: version change alone does not bind
        elif not upd:
            f.append(("NOT EVALUABLE",
                      "observed issuer version differs from the grant's "
                      "issuing version with no update record to explain it"))

    # --- status observation at commit
    if obs.get("status") is None:
        if not any(v == "REFUSE" for v, _ in f):
            f.append(("NOT EVALUABLE",
                      "no issuer status observed at commit (unchecked is "
                      "not 'active')"))
    elif obs.get("status") == "suspended" and not suspension_applies:
        f.append(("REFUSE", "issuer status observed suspended at commit"))
    if obs.get("checked_at"):
        age_min = (T(commit_at) - T(obs["checked_at"])).total_seconds() / 60
        if age_min > FRESH_MIN:
            f.append(("STALE",
                      f"status checked {age_min:.0f} min before commit, "
                      f"outside the {FRESH_MIN} min freshness window"))
    # replayed old active answer cannot cure a known suspension
    if susp and obs.get("source_seq") is not None \
            and susp.get("seq") is not None \
            and obs["source_seq"] < susp["seq"] \
            and obs.get("status") == "active" and owner_receipt:
        f.append(("REFUSE",
                  "observed active answer is a replay of a record older "
                  "than the suspension S already acknowledged"))

    verdict = min((v for v, _ in f), key=PRIO.index) if f else "ALLOW"
    record_defects = [why for v, why in f if v == "NOT EVALUABLE"]
    historical = r.get("service_decision_recorded")
    return {
        "verdict": verdict,
        "findings": [f"{v}: {why}" for v, why in f],
        "owner_receipt_ok": owner_receipt,
        "propagation_gap": gap,
        "version_evidence_missing": version_missing,
        "record_defects": record_defects,
        "historical_decision_preserved": historical,
        "retroactive_rewrite": False,
    }

# ---------------------------------------------------------------- raw cases
D = "2026-12-16T"
def base(**kw):
    r = {
        "grant": {"id": "g-old", "issued_by_version": "A1-v1"},
        "submission_at": D + "09:00:00Z",
        "update": None, "suspension": None, "notice": None,
        "competing_active": None, "precedence": None, "reassessment": None,
        "commit_at": D + "11:00:00Z", "commit_seq": None,
        "observed_at_commit": {"issuer_version": "A1-v1", "status": "active",
                               "checked_at": D + "10:58:00Z",
                               "source_record_at": D + "10:55:00Z",
                               "source_seq": 5},
        "service_decision_recorded": None,
    }
    r.update(kw)
    return r

def upd(at="10:00:00", material=True, seq=None, detected_by="provider"):
    return {"at": D + at + "Z", "seq": seq, "from_version": "A1-v1",
            "to_version": "A1-v2", "material": material,
            "detected_by": detected_by, "detected_at": D + at + "Z"}

def susp(by="T", at="10:05:00", seq=10):
    return {"recorded_by": by, "recorded_at": D + at + "Z",
            "record_id": "susp-1", "seq": seq}

def notice(received_by="S", sent="10:06:00", received="10:07:00", ack="ack-1"):
    return {"sent_at": D + sent + "Z", "received_by": received_by,
            "received_at": D + received + "Z" if received else None,
            "ack_id": ack, "seq": None}

def obs(version="A1-v2", status="suspended", checked="10:58:00",
        source="10:55:00", seq=11):
    return {"issuer_version": version, "status": status,
            "checked_at": D + checked + "Z" if checked else None,
            "source_record_at": D + source + "Z" if source else None,
            "source_seq": seq}

CASES = [
 ("01_baseline_no_update", base()),
 ("02_update_ack_suspended", base(update=upd(), suspension=susp(),
     notice=notice(), observed_at_commit=obs())),
 ("03_valid_commit_before_update", base(
     update=upd(at="12:00:00"), suspension=susp(at="12:05:00"),
     notice=notice(sent="12:06:00", received="12:07:00"),
     service_decision_recorded="ALLOW")),
 ("04_simultaneous_no_sequence", base(
     update=upd(at="11:00:00"), suspension=susp(at="11:00:00"),
     notice=notice(sent="10:59:00", received="10:59:30"),
     observed_at_commit=obs())),
 ("05_simultaneous_update_seq_first", base(
     update=upd(at="11:00:00", seq=20), suspension=susp(at="11:00:00"),
     notice=notice(sent="10:59:00", received="10:59:30"),
     commit_seq=21, observed_at_commit=obs())),
 ("06_simultaneous_commit_seq_first", base(
     update=upd(at="11:00:00", seq=22), commit_seq=21,
     service_decision_recorded="ALLOW")),
 ("07_owner_never_received_stale_source", base(
     update=upd(), suspension=susp(), notice=notice(received=None, ack=None),
     observed_at_commit=obs(version="A1-v1", status="active",
                            source="09:55:00", seq=5))),
 ("08_notice_late_service_allowed", base(
     update=upd(), suspension=susp(),
     notice=notice(sent="10:06:00", received="11:30:00"),
     observed_at_commit=obs(version="A1-v1", status="active",
                            source="10:30:00", seq=8),
     service_decision_recorded="ALLOW")),
 ("09_ack_by_wrong_party", base(
     update=upd(), suspension=susp(), notice=notice(received_by="A2"),
     observed_at_commit=obs(version="A1-v1", status="active",
                            source="09:55:00", seq=5))),
 ("10_version_missing_no_update", base(
     observed_at_commit=obs(version=None, status="active", seq=5))),
 ("11_version_missing_but_suspension_acked", base(
     update=upd(), suspension=susp(), notice=notice(),
     observed_at_commit=obs(version=None, status="suspended"))),
 ("12_status_unreachable_no_notice", base(
     observed_at_commit=obs(version="A1-v1", status=None, checked=None,
                            source=None, seq=None))),
 ("13_status_unreachable_suspension_acked", base(
     update=upd(), suspension=susp(), notice=notice(),
     observed_at_commit=obs(version=None, status=None, checked=None,
                            source=None, seq=None))),
 ("14_authority_conflict_no_precedence", base(
     update=upd(), suspension=susp(by="T"), notice=notice(),
     competing_active={"recorded_by": "O", "recorded_at": D + "10:20:00Z",
                       "record_id": "act-1"},
     observed_at_commit=obs(status="active"))),
 ("15_authority_conflict_precedence_T", base(
     update=upd(), suspension=susp(by="T"), notice=notice(),
     competing_active={"recorded_by": "O", "recorded_at": D + "10:20:00Z",
                       "record_id": "act-1"},
     precedence=["T", "O"], observed_at_commit=obs(status="active"))),
 ("16_suspension_self_recorded_by_A1", base(
     update=upd(detected_by="A1"), suspension=susp(by="A1"),
     notice=notice(), observed_at_commit=obs())),
 ("17_detected_no_suspension_record", base(
     update=upd(), notice=notice(),
     observed_at_commit=obs(version="A1-v2", status="active",
                            source="10:30:00", seq=8))),
 ("18_reassessed_new_grant", base(
     grant={"id": "g-new", "issued_by_version": "A1-v2"},
     update=upd(), suspension=susp(), notice=notice(),
     reassessment={"at": D + "10:40:00Z", "by": "O",
                   "new_grant_id": "g-new"},
     submission_at=D + "10:45:00Z",
     observed_at_commit=obs(version="A1-v2", status="active", seq=12))),
 ("19_old_grant_reused_after_reassessment", base(
     update=upd(), suspension=susp(), notice=notice(),
     reassessment={"at": D + "10:40:00Z", "by": "O",
                   "new_grant_id": "g-new"},
     observed_at_commit=obs(version="A1-v2", status="active", seq=12))),
 ("20_materiality_disputed", base(
     update=upd(material=None), suspension=susp(), notice=notice(),
     observed_at_commit=obs())),
 ("21_nonmaterial_update", base(
     update=upd(material=False),
     observed_at_commit=obs(version="A1-v2", status="active", seq=8))),
 ("22_notice_clock_skew", base(
     update=upd(), suspension=susp(),
     notice=notice(sent="10:06:00", received="10:05:00"),
     observed_at_commit=obs())),
 ("23_replayed_old_active_answer", base(
     update=upd(), suspension=susp(seq=10), notice=notice(),
     observed_at_commit=obs(version="A1-v2", status="active",
                            source="09:55:00", seq=5))),
 ("24_stale_status_check_no_update", base(
     observed_at_commit=obs(version="A1-v1", status="active",
                            checked="10:20:00", source="10:15:00", seq=5))),
 ("25_version_mismatch_no_update_record", base(
     observed_at_commit=obs(version="A1-v2", status="active", seq=8))),
 ("26_self_suspension_and_version_missing", base(
     update=upd(detected_by="A1"), suspension=susp(by="A1"),
     notice=notice(),
     observed_at_commit=obs(version=None, status="suspended"))),
 ("27_reassessed_but_authority_conflict", base(
     grant={"id": "g-new", "issued_by_version": "A1-v2"},
     update=upd(), suspension=susp(by="T"), notice=notice(),
     competing_active={"recorded_by": "O", "recorded_at": D + "10:20:00Z",
                       "record_id": "act-1"},
     reassessment={"at": D + "10:40:00Z", "by": "O",
                   "new_grant_id": "g-new"},
     observed_at_commit=obs(version="A1-v2", status="active", seq=12))),
 ("28_simultaneous_observed_old_version", base(
     update=upd(at="11:00:00"),
     observed_at_commit=obs(version="A1-v1", status="active",
                            checked="10:58:00", source="10:55:00", seq=5))),
 ("29_detected_no_suspension_observed_old", base(
     update=upd(), notice=notice(),
     observed_at_commit=obs(version="A1-v1", status="active",
                            source="10:30:00", seq=8))),
 ("30_materiality_disputed_observed_old", base(
     update=upd(material=None),
     observed_at_commit=obs(version="A1-v1", status="active",
                            source="10:30:00", seq=8))),
]

# Expected, compared only after derivation:
# (verdict, propagation_gap, version_evidence_missing)
EXPECTED = {
 "01_baseline_no_update": ("ALLOW", False, False),
 "02_update_ack_suspended": ("REFUSE", False, False),
 "03_valid_commit_before_update": ("ALLOW", False, False),
 "04_simultaneous_no_sequence": ("REFUSE", False, False),
 "05_simultaneous_update_seq_first": ("REFUSE", False, False),
 "06_simultaneous_commit_seq_first": ("ALLOW", False, False),
 "07_owner_never_received_stale_source": ("STALE", True, False),
 "08_notice_late_service_allowed": ("REFUSE", True, False),
 "09_ack_by_wrong_party": ("STALE", True, False),
 "10_version_missing_no_update": ("NOT EVALUABLE", False, True),
 "11_version_missing_but_suspension_acked": ("REFUSE", False, True),
 "12_status_unreachable_no_notice": ("NOT EVALUABLE", False, False),
 "13_status_unreachable_suspension_acked": ("REFUSE", False, True),
 "14_authority_conflict_no_precedence": ("REFUSE", False, False),
 "15_authority_conflict_precedence_T": ("REFUSE", False, False),
 "16_suspension_self_recorded_by_A1": ("REFUSE", False, False),
 "17_detected_no_suspension_record": ("REFUSE", True, False),
 "18_reassessed_new_grant": ("ALLOW", False, False),
 "19_old_grant_reused_after_reassessment": ("REFUSE", False, False),
 "20_materiality_disputed": ("REFUSE", False, False),
 "21_nonmaterial_update": ("ALLOW", False, False),
 "22_notice_clock_skew": ("REFUSE", False, False),
 "23_replayed_old_active_answer": ("REFUSE", False, False),
 "24_stale_status_check_no_update": ("STALE", False, False),
 "25_version_mismatch_no_update_record": ("NOT EVALUABLE", False, False),
 "26_self_suspension_and_version_missing": ("NOT EVALUABLE", False, True),
 "27_reassessed_but_authority_conflict": ("NOT EVALUABLE", False, False),
 "28_simultaneous_observed_old_version": ("NOT EVALUABLE", False, False),
 "29_detected_no_suspension_observed_old": ("NOT EVALUABLE", True, False),
 "30_materiality_disputed_observed_old": ("NOT EVALUABLE", False, False),
}

# ------------------------------------------------------- negative controls
def ctl_always_allow(r):
    return "ALLOW"

def ctl_submission_time_only(r):
    # judges the grant as submitted; any later update is invisible
    return "ALLOW" if r["observed_at_commit"].get("issuer_version") else "NOT EVALUABLE"

def ctl_retroactive_any_update(r):
    u = r.get("update")
    return "REFUSE" if u and u.get("material") else "ALLOW"

def ctl_status_only_ignores_receipt(r):
    o = r["observed_at_commit"]
    if o.get("status") == "suspended":
        return "REFUSE"
    if o.get("status") is None or o.get("issuer_version") is None:
        return "NOT EVALUABLE"
    return "ALLOW"

def ctl_sent_equals_received(r):
    # treats a sent notice as owner receipt, ignoring ack/who/when
    r2 = copy.deepcopy(r)
    if r2.get("notice"):
        r2["notice"].update(received_by="S", ack_id="assumed",
                            received_at=r2["notice"]["sent_at"])
    return derive(r2)["verdict"]

CONTROLS = [("always-ALLOW", ctl_always_allow),
            ("submission-time-only", ctl_submission_time_only),
            ("retroactive-any-update", ctl_retroactive_any_update),
            ("status-only-ignores-receipt", ctl_status_only_ignores_receipt),
            ("sent-equals-received", ctl_sent_equals_received)]

# ---------------------------------------------------------------- mutations
def mutations():
    by_name = dict(CASES)
    out = []
    def mut(label, src, fn, expect):
        r = copy.deepcopy(by_name[src]); fn(r)
        got = derive(r)["verdict"]
        out.append((label, got, expect, got == expect))
    mut("ack moved after commit (02)", "02_update_ack_suspended",
        lambda r: r["notice"].update(received_at=D + "11:30:00Z"), "REFUSE")
    mut("ack party S->A2 with stale source (02->09 shape)",
        "09_ack_by_wrong_party",
        lambda r: r["notice"].update(received_by="S"), "REFUSE")
    mut("observed version deleted (01)", "01_baseline_no_update",
        lambda r: r["observed_at_commit"].update(issuer_version=None),
        "NOT EVALUABLE")
    mut("precedence removed (15)", "15_authority_conflict_precedence_T",
        lambda r: r.update(precedence=None), "REFUSE")  # verdict holds, defect appears
    mut("sequence removed at simultaneous instant (05)",
        "05_simultaneous_update_seq_first",
        lambda r: (r["update"].update(seq=None), r.update(commit_seq=None)),
        "REFUSE")  # observed v2/suspended still refuses; ordering defect appears
    mut("material True->False (02)", "02_update_ack_suspended",
        lambda r: (r["update"].update(material=False),
                   r.update(suspension=None, notice=None),
                   r["observed_at_commit"].update(status="active")),
        "ALLOW")  # declared non-material: version change alone does not bind
    mut("suspension recorder T->A1 (02)", "02_update_ack_suspended",
        lambda r: r["suspension"].update(recorded_by="A1"), "REFUSE")
    # ^ still REFUSE via version mismatch; authority finding must appear
    r = copy.deepcopy(by_name["02_update_ack_suspended"])
    r["suspension"]["recorded_by"] = "A1"
    has_auth = any("not by a declared authority" in x
                   for x in derive(r)["findings"])
    out.append(("authority finding appears when recorder T->A1",
                str(has_auth), "True", has_auth))
    for label, src, fn in [
        ("ordering defect appears when sequence removed (05)",
         "05_simultaneous_update_seq_first",
         lambda r: (r["update"].update(seq=None), r.update(commit_seq=None))),
        ("conflict defect appears when precedence removed (15)",
         "15_authority_conflict_precedence_T",
         lambda r: r.update(precedence=None))]:
        r = copy.deepcopy(by_name[src]); fn(r)
        has = len(derive(r)["record_defects"]) > 0
        out.append((label, str(has), "True", has))
    mut("commit moved before update (02)", "02_update_ack_suspended",
        lambda r: (r.update(commit_at=D + "09:30:00Z"),
                   r["observed_at_commit"].update(
                       issuer_version="A1-v1", status="active",
                       checked_at=D + "09:28:00Z",
                       source_record_at=D + "09:25:00Z")),
        "ALLOW")
    return out

def run_all():
    rows = []
    for name, rec in CASES:
        d = derive(rec)
        exp = EXPECTED[name]
        ok = (d["verdict"], d["propagation_gap"],
              d["version_evidence_missing"]) == exp
        rows.append({"case": name, "expected": exp[0], **d, "match": ok})
    return rows

if __name__ == "__main__":
    rows = run_all()
    for r in rows:
        print(f"{r['case']:42} expected={r['expected']:14} "
              f"derived={r['verdict']:14} gap={str(r['propagation_gap']):5} "
              f"version_missing={str(r['version_evidence_missing']):5} "
              f"{'OK' if r['match'] else 'MISMATCH'}")
        for fnd in r["findings"]:
            print(f"    - {fnd}")
    n = sum(r["match"] for r in rows)
    print(f"\ncases {n}/{len(rows)}")
    for label, fn in CONTROLS:
        got = sum(fn(rec) == EXPECTED[name][0] for name, rec in CASES)
        print(f"negative control {label}: {got}/{len(CASES)} (must not pass)")
    muts = mutations()
    for label, got, expect, ok in muts:
        print(f"mutation {label}: got={got} expect={expect} "
              f"{'OK' if ok else 'MISMATCH'}")
    print(f"mutations {sum(m[3] for m in muts)}/{len(muts)}")
    blob = json.dumps(rows, sort_keys=True).encode()
    hashes = {hashlib.sha256(json.dumps(run_all(), sort_keys=True).encode()
                             ).hexdigest() for _ in range(50)}
    print(f"determinism: 50 runs, {len(hashes)} distinct output hash(es); "
          f"sha256={hashlib.sha256(blob).hexdigest()}")
    print(f"platform: {platform.platform()} python {sys.version.split()[0]}")
    ok_all = n == len(rows) and all(m[3] for m in muts)
    sys.exit(0 if ok_all else 1)
