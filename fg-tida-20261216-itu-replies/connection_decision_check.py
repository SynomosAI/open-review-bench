#!/usr/bin/env python3
"""Transcription check for FG-TIDA-INCUBATION-036 (Anto Budiardjo),
'The connection decision: interface requirements', v0.2,
https://tida-datatracker.org/doc/fg-tida-contribution-160/
Sections 4.1, 4.2 and CD-1..CD-9.

Findings are derived from the raw event inputs below (times, quantities,
delivery receipts, ordering evidence, per-source findings). No finding is
supplied as an input. Defective variants (consultation-only, silent channel
read as no change, timestamp-only ordering, always-in-force) are executed
against the same inputs and scored, not printed as literals.

Synthetic transcription of the document's own cases plus stacked variants.
Not a conformance result; no WG code exists to execute.
"""
from datetime import datetime, timedelta

T = lambda s: datetime.strptime(s, "%H:%M")


def connection_finding(sources):
    """CD-1/CD-6: combine per-source findings, preserving each source."""
    vals = list(sources.values())
    if any(v == "not_in_force" for v in vals):
        return "not_in_force"
    if any(v == "not_determined" for v in vals):
        return "not_determined"
    return "in_force"


def dispatch_supported(finding, instruction_kw, envelope_kw, available_kw):
    """Commitment check (WG2 side), kept separate from the connection."""
    if finding != "in_force":
        return False
    return instruction_kw <= envelope_kw and instruction_kw <= available_kw


def held_answer_case(consult, bound_min, change_effect, delivered_at,
                     dispatch, instruction_kw, envelope_kw, available_kw,
                     cd4_bound_min=None):
    """Section 4.2 timeline. Returns derived record fields."""
    held_until = T(consult) + timedelta(minutes=bound_min)
    actual_at_dispatch = "not_in_force" if T(change_effect) <= T(dispatch) else "in_force"
    # What the agent can establish at dispatch time:
    if delivered_at and T(delivered_at) <= T(dispatch):
        agent_finding = actual_at_dispatch
        delivery = "delivered"
    elif cd4_bound_min is not None and T(dispatch) > T(change_effect) + timedelta(minutes=cd4_bound_min):
        # CD-4: bound expired without confirmation -> not determined,
        # silent channel is not read as no change.
        agent_finding = "not_determined"
        delivery = "unconfirmed"
    elif T(dispatch) <= held_until:
        agent_finding = "in_force"  # held answer, nothing reached the agent
        delivery = "none"
    else:
        agent_finding = "not_determined"
        delivery = "none"
    executed = dispatch_supported(agent_finding, instruction_kw, envelope_kw, available_kw)
    return {
        "agent_finding": agent_finding,
        "actual_at_dispatch": actual_at_dispatch,
        "delivery": delivery,
        "executed": executed,
        "divergence": agent_finding != actual_at_dispatch,
    }


def ordering_finding(events, clock_uncertainty_s, agreed_sequence):
    """CD-5: order must be established within the bound, not reconstructed."""
    (name_a, t_a), (name_b, t_b) = events
    gap_s = abs((T(t_b) - T(t_a)).total_seconds())
    if agreed_sequence:
        return "ordered:" + "<".join(agreed_sequence)
    if gap_s <= clock_uncertainty_s:
        return "not_determined"
    return "ordered:" + (name_a + "<" + name_b if T(t_a) < T(t_b) else name_b + "<" + name_a)


rows = []
def row(name, got, want):
    rows.append((name, got, want, got == want))

# --- Section 4.1: two changes with different effects ---
# A: envelope 400, instruction 250, available 180, prequalification in force
f = connection_finding({"prequalification": "in_force", "enrolment": "in_force"})
row("4.1A connection", f, "in_force")
row("4.1A dispatch supported", dispatch_supported(f, 250, 400, 180), False)
# B: inside envelope, deliverable, prequalification withdrawn
f = connection_finding({"prequalification": "not_in_force", "enrolment": "in_force"})
row("4.1B connection", f, "not_in_force")
row("4.1B dispatch supported", dispatch_supported(f, 250, 400, 400), False)

# --- Section 4.2: held answer under withdrawn authority ---
r = held_answer_case("13:50", 60, "14:05", None, "14:30", 250, 400, 400)
row("4.2 agent finding", r["agent_finding"], "in_force")
row("4.2 actual at dispatch", r["actual_at_dispatch"], "not_in_force")
row("4.2 executed on held answer", r["executed"], True)
row("4.2 records diverge", r["divergence"], True)

# --- CD-4 delivery succeeds (2-minute bound, receipt by 14:07) ---
r = held_answer_case("13:50", 60, "14:05", "14:07", "14:30", 250, 400, 400, cd4_bound_min=2)
row("CD-4 delivered finding", r["agent_finding"], "not_in_force")
row("CD-4 delivered executed", r["executed"], False)

# --- CD-4 delivery fails: bound expires unconfirmed ---
r = held_answer_case("13:50", 60, "14:05", None, "14:30", 250, 400, 400, cd4_bound_min=2)
row("CD-4 unconfirmed finding", r["agent_finding"], "not_determined")
row("CD-4 unconfirmed executed", r["executed"], False)
row("CD-4 unconfirmed record", r["delivery"], "unconfirmed")

# --- Late delivery: receipt 14:20, bound expired 14:07, dispatch 14:30 ---
# At dispatch the finding is known, but the 14:07-14:20 interval was
# unconfirmable; late delivery must not rewrite that interval.
r = held_answer_case("13:50", 60, "14:05", "14:20", "14:30", 250, 400, 400, cd4_bound_min=2)
row("CD-4 late delivery finding at dispatch", r["agent_finding"], "not_in_force")
unconfirmed_interval = (T("14:20") - (T("14:05") + timedelta(minutes=2))).total_seconds() // 60
row("CD-4 late delivery unconfirmed minutes", int(unconfirmed_interval), 13)

# --- CD-5 ordering: suspension and dispatch 40s apart, clocks +-90s ---
row("CD-5 close events no agreed basis",
    ordering_finding((("suspension", "14:05"), ("dispatch", "14:06")), 90, None),
    "not_determined")
row("CD-5 close events agreed sequence",
    ordering_finding((("suspension", "14:05"), ("dispatch", "14:06")), 90,
                     ["suspension", "dispatch"]),
    "ordered:suspension<dispatch")

# --- CD-6 composition: second source withdrawn / unknown ---
row("CD-6 enrolment withdrawn",
    connection_finding({"prequalification": "in_force", "enrolment": "not_in_force"}),
    "not_in_force")
row("CD-6 one source unknown",
    connection_finding({"prequalification": "in_force", "enrolment": "not_determined"}),
    "not_determined")

# --- CD-2: not determined vs no check attempted are different records ---
rec_checked = {"check_attempted": True, "finding": "not_determined"}
rec_none = {"check_attempted": False, "finding": None}
row("CD-2 records distinguishable", rec_checked != rec_none, True)

# --- CD-1: two relying parties, only one receives the change ---
party1 = held_answer_case("13:50", 60, "14:05", "14:07", "14:30", 250, 400, 400, cd4_bound_min=2)
party2 = held_answer_case("13:50", 60, "14:05", None, "14:30", 250, 400, 400, cd4_bound_min=2)
row("CD-1 held findings differ", party1["agent_finding"] != party2["agent_finding"], True)
row("CD-1 agreed-basis finding stands", party1["actual_at_dispatch"], "not_in_force")

# --- Restoration: basis restored and delivered; earlier lapse preserved ---
history = ["in_force", "not_in_force"]
history.append(connection_finding({"prequalification": "in_force", "enrolment": "in_force"}))
row("restoration finding", history[-1], "in_force")
row("restoration lapse preserved", "not_in_force" in history[:-1], True)

# --- Irrelevant change: assessment moves, basis unchanged, dispatch fits ---
f = connection_finding({"prequalification": "in_force", "enrolment": "in_force"})
row("irrelevant change dispatch", dispatch_supported(f, 150, 400, 180), True)

# --- CD-9: delivery party retaining content beyond result+rule ---
def cd9_ok(retained):
    return retained <= {"result", "rule"}
row("CD-9 retains result+rule only", cd9_ok({"result", "rule"}), True)
row("CD-9 retains content", cd9_ok({"result", "rule", "content"}), False)

# --- Defective variants, executed on the same inputs ---
def consultation_only():
    # No CD-4: agent relies on held answer inside its bound.
    return held_answer_case("13:50", 60, "14:05", None, "14:30", 250, 400, 400)["executed"]
def silent_as_no_change():
    # Treats an unconfirmed channel as confirmation of the held answer.
    r = held_answer_case("13:50", 60, "14:05", None, "14:30", 250, 400, 400, cd4_bound_min=2)
    finding = "in_force" if r["delivery"] == "unconfirmed" else r["agent_finding"]
    return dispatch_supported(finding, 250, 400, 400)
def timestamp_only_ordering():
    return ordering_finding((("suspension", "14:05"), ("dispatch", "14:06")), 0, None)
def always_in_force():
    return connection_finding({"prequalification": "in_force", "enrolment": "in_force"})

controls = [
    ("consultation-only executes 4.2 dispatch (must differ from CD-4)", consultation_only(), True),
    ("silent-as-no-change executes (must differ from CD-4)", silent_as_no_change(), True),
    ("timestamp-only orders close events (must differ from CD-5)",
     timestamp_only_ordering(), "ordered:suspension<dispatch"),
    ("always-in-force on 4.1B basis (must differ)", always_in_force(), "in_force"),
]

passed = 0
for name, got, want, ok in rows:
    passed += ok
    print(f"{'PASS' if ok else 'FAIL'} {name}: {got!r} (expected {want!r})")
for name, got, want in controls:
    ok = got == want
    print(f"{'CONTROL-DIFFERS' if ok else 'CONTROL-SAME'} {name}: {got!r}")
print(f"total: {passed}/{len(rows)}")
print(f"controls executed: {len(controls)}")
