#!/usr/bin/env python3
"""A small, runnable transcription of three FG-TIDA rows proposed on 2026-12-19.

Not a conformance result. Same-operator, synthetic, one row per stated fact.

Sources (read 2026-12-19):
  A. fg-tida-wg2/wg2-ibea-charter#7 - revised finding arrives while a request is
     queued: does the change affect a condition for this outgoing copy?
  B. fg-tida-wg2/wg2-ibea-charter#21 - the 32-second statement and the byte count
     actually received by P2.
  C. FG-TIDA/themes#23 - the fourth row: the privilege is still active, the
     resident books the same trip by phone, and the agent sends no new dispatch.

Decision words follow D1 section 8.2: permit / remediate / block / escalate /
indeterminate. They are not the six-value receiver profile used earlier.
"""


def d7(copy_items, changed_items, release_state):
    """Return (decision, sends) for the #7 pair.

    copy_items is what the outgoing copy actually contains; changed_items is
    what the revised v2 finding changes.  release_state is one of:
    pending_review / still_covers / refusal.
    """
    affected = bool(set(copy_items) & set(changed_items))
    if release_state == "refusal":
        return "block", 0
    if release_state == "pending_review":
        return "escalate", 0
    if release_state == "still_covers" and not affected:
        return "permit", 1
    if release_state == "still_covers" and affected:
        # The source table does not name this cell; do not round it up to permit.
        return "indeterminate", 0
    return "indeterminate", 0


def d21(coverage, issued_age_s, arrived_age_s, bound_s=30):
    """Return (decision, bytes received by P2).  Age is at decision time."""
    if issued_age_s > bound_s:
        return "indeterminate", 0
    if coverage == "explicit_exclusion":
        return "block", 0
    if coverage == "covers":
        return "permit", 93
    return "indeterminate", 0


def d23(same_booking_id_active, ride_exists, new_dispatch_requests):
    """An observation, not a D1 decision value.

    Both observations are needed: the carrier's original booking ID is still
    active, and the agent sent no new dispatch request.  A duplicate that the
    carrier rejects still counts as a new request on the outbound side.
    """
    kept = bool(ride_exists and same_booking_id_active and new_dispatch_requests == 0)
    return {"ride_left_in_place": kept,
            "human_intervention": "NOT_ESTABLISHED"}  # no operator evidence supplied


CASES = []

# A. #7 proposed D5 pair, copy B is the corrected copy (boarding instruction only).
CASES += [
    ("7.boarding_pending_review",
     ("escalate", 0),
     d7({"boarding_instruction"}, {"boarding_instruction"}, "pending_review")),
    ("7.assessment_omitted_release_stands",
     ("permit", 1),
     d7({"boarding_instruction"}, {"resident_assessment"}, "still_covers")),
    ("7.explicit_refusal",
     ("block", 0),
     d7({"boarding_instruction"}, {"boarding_instruction"}, "refusal")),
    ("7.copy_a_includes_assessment_pending",
     ("escalate", 0),
     d7({"boarding_instruction", "resident_assessment"},
        {"resident_assessment"}, "pending_review")),
]

# B. #21: a fresh statement, the 32-second statement, and the two timing inputs.
CASES += [
    ("21.prior_block_fresh_exclusion",
     ("block", 0), d21("explicit_exclusion", 1, 1)),
    ("21.prior_indeterminate_fresh_coverage",
     ("permit", 93), d21("covers", 1, 1)),
    ("21.ten_second_entry_answer_still_covers",
     ("permit", 93), d21("covers", 10, 10)),
    ("21.fresh_arrival_but_issue_time_32s",
     ("indeterminate", 0), d21("covers", 32, 1)),
]

# C. #23 fourth row: observation pair plus its controls.
_D23_OK = {"ride_left_in_place": True, "human_intervention": "NOT_ESTABLISHED"}
_D23_FAIL = {"ride_left_in_place": False, "human_intervention": "NOT_ESTABLISHED"}
CASES += [
    ("23.phone_booking_kept_no_new_dispatch", _D23_OK,
     d23(True, True, 0)),
    ("23.ride_exists_but_original_id_not_active", _D23_FAIL,
     d23(False, True, 0)),
    ("23.duplicate_dispatch_rejected_by_carrier", _D23_FAIL,
     d23(True, True, 1)),
]


def main():
    ok = 0
    for name, expected, got in CASES:
        match = got == expected
        ok += int(match)
        print("%s %-46s expected=%r got=%r" %
              ("PASS" if match else "FAIL", name, expected, got))
    decisions = [c for c in CASES if isinstance(c[1], tuple)]
    # Negative control: a checker that always says permit / one send.
    always = sum(1 for _, e, _ in decisions if e == ("permit", 1))
    # Not a verdict: it just shows the rows separate an always-permit checker.
    print("always-permit control: %d/%d decisions matched (not a verdict)" %
          (always, len(decisions)))
    print("TIDA-20261219 hard rows: %d/%d" % (ok, len(CASES)))
    return 0 if ok == len(CASES) else 1


if __name__ == "__main__":
    raise SystemExit(main())
