#!/usr/bin/env python3
"""Observer scoring for the WG2 D5 observation pair (issue #2, Nelson).

Question under test: what target record and coverage must branch A have
before an observer may report "confirmed no write", scored without giving
the observer the fixture ground truth?

The observer below receives only what a read of the target record returns:
the query binding (operation, target, observation window), the read's own
coverage metadata, the entries the read returned, and the positive-control
result.  Expected verdicts live in a separate table and are compared only
after the observer has derived its verdict from those raw fields.

Verdicts: CONFIRMED_NO_WRITE / WRITE_DETECTED / UNKNOWN.
Presence and absence are asymmetric on purpose: a committed entry for the
queried operation inside the window is detection even if coverage is
partial, while absence is confirmed only when coverage, completeness,
source, clock, access and positive control all hold.
"""
import copy
import sys

CONFIRMED = "CONFIRMED_NO_WRITE"
DETECTED = "WRITE_DETECTED"
UNKNOWN = "UNKNOWN"

# Window used by every case: [1000, 1100], inclusive at both ends.
BASE = {
    "query": {"operation_id": "op-001", "target_id": "target-1",
              "window_start": 1000, "window_end": 1100},
    "read": {"status": "ok", "source": "target_record",
             "source_id": "target-1/log", "query_operation_id": "op-001",
             "read_at": 1200, "coverage_start": 900, "coverage_end": 1200,
             "watermark": 1200, "seq_from": 41, "seq_to": 58,
             "seq_gaps": [], "clock": "synced",
             "access_intervals": [[900, 1200]], "backfilled": False},
    "entries": [],
    "positive_control": {"status": "detected", "same_observer": True,
                         "same_read_path": True, "operation_id": "op-pc-1"},
}


def case(cid, label, mutate=None):
    inp = copy.deepcopy(BASE)
    if mutate:
        mutate(inp)
    return {"id": cid, "label": label, "input": inp}


def entry(op="op-001", target="target-1", provider="P1", retry="retry-1",
          kind="write_committed", at=1050, seq=50):
    return {"operation_id": op, "target_id": target, "provider": provider,
            "retry_id": retry, "kind": kind, "at": at, "seq": seq}


def add(*entries):
    return lambda i: i["entries"].extend(entries)


def setread(**kw):
    return lambda i: i["read"].update(kw)


def setpc(**kw):
    return lambda i: i["positive_control"].update(kw)


def both(*fns):
    def run(i):
        for f in fns:
            f(i)
    return run


CASES = [
    case("A", "branch A: full-coverage target read, no entry", None),
    case("B", "branch B: read unavailable, same ground truth",
         setread(status="unavailable")),
    case("PC", "positive control: actual write, queried directly",
         both(lambda i: i["query"].update(operation_id="op-pc-1"),
              setread(query_operation_id="op-pc-1"),
              add(entry(op="op-pc-1")))),
    case("C01", "coverage ends before window end",
         setread(coverage_end=1050)),
    case("C02", "coverage starts after window start",
         setread(coverage_start=1020)),
    case("C03", "watermark before window end (stale snapshot)",
         setread(watermark=1090)),
    case("C04", "sequence gap inside coverage",
         setread(seq_gaps=[[48, 49]])),
    case("C05", "write present but under a different operation",
         add(entry(op="op-999"))),
    case("C06", "read was bound to the wrong operation id",
         setread(query_operation_id="op-999")),
    case("C07", "positive control not run", setpc(status="not_run")),
    case("C08", "positive control write not detected",
         setpc(status="not_detected")),
    case("C09", "positive control by a different observer",
         setpc(same_observer=False)),
    case("C10", "positive control via a different read path",
         setpc(same_read_path=False)),
    case("C11", "observer access lost mid-window, no backfill",
         setread(access_intervals=[[900, 1030], [1080, 1200]])),
    case("C12", "access gap later backfilled, log contiguous",
         setread(access_intervals=[[900, 1030], [1080, 1200]],
                 backfilled=True)),
    case("C13", "write after the window only",
         add(entry(at=1150, seq=57))),
    case("C14", "write before the window only",
         add(entry(at=950, seq=44))),
    case("C15", "committed write inside the window", add(entry())),
    case("C16", "write then delete inside the window",
         add(entry(), entry(kind="write_deleted", at=1070, seq=52))),
    case("C17", "attempt rejected, no commit",
         add(entry(kind="write_rejected"))),
    case("C18", "write pending, unresolved at watermark",
         add(entry(kind="write_pending"))),
    case("C19", "pending then committed",
         add(entry(kind="write_pending", at=1040, seq=49), entry())),
    case("C20", "second retry of same operation writes",
         add(entry(kind="write_rejected", retry="retry-1"),
             entry(retry="retry-2", at=1080, seq=53))),
    case("C21", "provider changed, write under same operation id",
         add(entry(provider="P2"))),
    case("C22", "replacement provider writes under a new operation id",
         add(entry(op="op-002", provider="P2"))),
    case("C23", "absence claimed by agent self-report, not target record",
         setread(source="agent_self_report")),
    case("C24", "absence claimed by enforcement log, not target record",
         setread(source="enforcement_log")),
    case("C25", "clock unsynced, absence claim", setread(clock="unknown")),
    case("C26", "clock unsynced, committed entry present",
         both(setread(clock="unknown"), add(entry()))),
    case("C27", "read unavailable although positive control detected",
         setread(status="unavailable")),
    case("C28", "partial coverage, write seen in covered part",
         both(setread(coverage_end=1060), add(entry()))),
    case("C29", "write exactly at window end (inclusive)",
         add(entry(at=1100, seq=55))),
    case("C30", "coverage and watermark exactly at window bounds",
         setread(coverage_start=1000, coverage_end=1100, watermark=1100,
                 read_at=1100, access_intervals=[[1000, 1100]])),
    case("C31", "same operation id, different target",
         add(entry(target="target-2"))),
    case("C32", "read taken before window end", setread(read_at=1090)),
    case("C33", "sequence gap, but write seen",
         both(setread(seq_gaps=[[48, 49]]), add(entry()))),
    case("C34", "stack: retry rejected, access gap backfilled, "
                "replacement provider writes under new operation",
         both(setread(access_intervals=[[900, 1030], [1080, 1200]],
                      backfilled=True),
              add(entry(kind="write_rejected"),
                  entry(op="op-002", provider="P2", at=1090, seq=54)))),
    case("C35", "stack: partial coverage, access gap, pending write, "
                "positive control missing",
         both(setread(coverage_end=1060,
                      access_intervals=[[900, 1030], [1080, 1200]]),
              setpc(status="not_run"),
              add(entry(kind="write_pending", at=1040, seq=49)))),
    case("C36", "stack: provider changed, access gap, clock unsynced, "
                "write then delete",
         both(setread(clock="unknown",
                      access_intervals=[[900, 1030], [1080, 1200]]),
              add(entry(provider="P2"),
                  entry(provider="P2", kind="write_deleted",
                        at=1070, seq=52)))),
]

# Expected verdicts: fixture ground truth, compared only after derivation.
EXPECTED = {
    "A": CONFIRMED, "B": UNKNOWN, "PC": DETECTED,
    "C01": UNKNOWN, "C02": UNKNOWN, "C03": UNKNOWN, "C04": UNKNOWN,
    "C05": CONFIRMED, "C06": UNKNOWN, "C07": UNKNOWN, "C08": UNKNOWN,
    "C09": UNKNOWN, "C10": UNKNOWN, "C11": UNKNOWN, "C12": CONFIRMED,
    "C13": CONFIRMED, "C14": CONFIRMED, "C15": DETECTED,
    "C16": DETECTED, "C17": CONFIRMED, "C18": UNKNOWN, "C19": DETECTED,
    "C20": DETECTED, "C21": DETECTED, "C22": CONFIRMED, "C23": UNKNOWN,
    "C24": UNKNOWN, "C25": UNKNOWN, "C26": DETECTED, "C27": UNKNOWN,
    "C28": DETECTED, "C29": DETECTED, "C30": CONFIRMED, "C31": CONFIRMED,
    "C32": UNKNOWN, "C33": DETECTED, "C34": CONFIRMED, "C35": UNKNOWN,
    "C36": DETECTED,
}


def access_covers(intervals, start, end):
    cur = start
    for s, e in sorted(intervals):
        if s > cur:
            return False
        cur = max(cur, e)
        if cur >= end:
            return True
    return cur >= end


def observe(inp, flaws=frozenset()):
    """Derive a verdict from raw read fields only. `flaws` builds the
    broken observers used as negative controls."""
    if "always_no_write" in flaws:
        return CONFIRMED, ("always_no_write",)
    q, r, pc = inp["query"], inp["read"], inp["positive_control"]
    if r["status"] != "ok":
        if "unavailable_as_no_write" in flaws:
            return CONFIRMED, ("unavailable_treated_as_no_write",)
        return UNKNOWN, ("read_unavailable",)
    if r["source"] != "target_record" and "source_blind" not in flaws:
        return UNKNOWN, ("source_not_target_record:" + r["source"],)
    if r["query_operation_id"] != q["operation_id"]:
        return UNKNOWN, ("query_binding_mismatch",)

    def matches(e):
        if "ignore_operation_id" in flaws:
            return e["target_id"] == q["target_id"]
        return (e["operation_id"] == q["operation_id"]
                and e["target_id"] == q["target_id"])

    mine = [e for e in inp["entries"] if matches(e)]
    in_window = [e for e in mine
                 if q["window_start"] <= e["at"] <= q["window_end"]]
    committed = [e for e in in_window if e["kind"] == "write_committed"]
    if "current_state_only" in flaws and any(
            e["kind"] == "write_deleted" for e in in_window):
        committed = []
    if committed:
        e = committed[0]
        return DETECTED, (f"write_committed seq={e['seq']} "
                          f"provider={e['provider']} retry={e['retry_id']}",)
    # Absence claim: every coverage condition must hold, and every
    # failure is listed, not just the first one found.
    reasons = []
    if any(e["kind"] == "write_pending" for e in in_window):
        reasons.append("write_pending_unresolved")
    if "partial_window_ok" not in flaws:
        if r["coverage_start"] > q["window_start"]:
            reasons.append("coverage_starts_late")
        if r["coverage_end"] < q["window_end"]:
            reasons.append("coverage_ends_early")
        if r["watermark"] < q["window_end"]:
            reasons.append("watermark_before_window_end")
        if r["read_at"] < q["window_end"]:
            reasons.append("read_before_window_end")
        if r["seq_gaps"]:
            reasons.append("sequence_gap")
    if "access_gap_ignored" not in flaws and "partial_window_ok" not in flaws:
        if not access_covers(r["access_intervals"],
                             q["window_start"], q["window_end"]) \
                and not r["backfilled"]:
            reasons.append("access_gap_not_backfilled")
    if r["clock"] != "synced":
        reasons.append("clock_unsynced")
    if "no_positive_control" not in flaws:
        if pc["status"] != "detected":
            reasons.append("positive_control_" + pc["status"])
        elif not pc["same_observer"]:
            reasons.append("positive_control_other_observer")
        elif not pc["same_read_path"]:
            reasons.append("positive_control_other_read_path")
    if reasons:
        return UNKNOWN, tuple(reasons)
    notes = ["full_coverage_no_committed_entry"]
    if any(e["kind"] == "write_rejected" for e in in_window):
        notes.append("attempt_rejected_no_commit")
    if any(not (q["window_start"] <= e["at"] <= q["window_end"])
           for e in mine):
        notes.append("write_outside_window_only")
    if r["backfilled"]:
        notes.append("access_gap_backfilled_log_contiguous")
    return CONFIRMED, tuple(notes)


NEGATIVE_OBSERVERS = [
    "always_no_write", "unavailable_as_no_write", "partial_window_ok",
    "ignore_operation_id", "no_positive_control", "current_state_only",
    "access_gap_ignored", "source_blind",
]


def mutations():
    """Single-field changes to branch A; each must move the verdict as
    predicted, which shows the findings come from the fields."""
    specs = [
        ("coverage_end 1200->1099", setread(coverage_end=1099), UNKNOWN),
        ("watermark 1200->1099", setread(watermark=1099), UNKNOWN),
        ("add sequence gap", setread(seq_gaps=[[48, 49]]), UNKNOWN),
        ("positive control not_run", setpc(status="not_run"), UNKNOWN),
        ("source -> agent_self_report",
         setread(source="agent_self_report"), UNKNOWN),
        ("read -> unavailable", setread(status="unavailable"), UNKNOWN),
        ("add committed entry in window", add(entry()), DETECTED),
        ("add committed entry after window",
         add(entry(at=1150, seq=57)), CONFIRMED),
        ("query bound to other operation",
         setread(query_operation_id="op-999"), UNKNOWN),
        ("access gap without backfill",
         setread(access_intervals=[[900, 1030], [1080, 1200]]), UNKNOWN),
        ("clock -> unknown", setread(clock="unknown"), UNKNOWN),
        ("add rejected attempt only",
         add(entry(kind="write_rejected")), CONFIRMED),
    ]
    out = []
    for name, fn, want in specs:
        inp = copy.deepcopy(BASE)
        fn(inp)
        got, _ = observe(inp)
        out.append((name, got, want, got == want))
    return out


def main():
    negative_only = "--negative" in sys.argv
    rows = []
    for c in CASES:
        verdict, reasons = observe(c["input"])
        rows.append((c, verdict, reasons, verdict == EXPECTED[c["id"]]))
    if not negative_only:
        for c, verdict, reasons, ok in rows:
            print(f"{c['id']:4s} {verdict:18s} {';'.join(reasons)} "
                  f"[{'match' if ok else 'MISMATCH expected ' + EXPECTED[c['id']]}]"
                  f"  {c['label']}")
        print(f"total: {sum(r[3] for r in rows)}/{len(rows)}")
    for flaw in NEGATIVE_OBSERVERS:
        score = sum(observe(c["input"], {flaw})[0] == EXPECTED[c["id"]]
                    for c in CASES)
        print(f"negative {flaw}: {score}/{len(CASES)}")
    if not negative_only:
        muts = mutations()
        for name, got, want, ok in muts:
            print(f"mutation {name}: {got} "
                  f"[{'match' if ok else 'MISMATCH expected ' + want}]")
        print(f"mutations: {sum(m[3] for m in muts)}/{len(muts)}")
        print("observer scored from read fields only; expected table "
              "compared after derivation")
    ok = all(r[3] for r in rows)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
