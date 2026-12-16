#!/usr/bin/env python3
"""WG2 issue #17 evening check, 2026-12-16.

Raw inputs transcribed from the thread (no WG2 code exists to execute):
- Gouda comment 7770606406: D5 cases F2-F9 and seven negative controls.
- Chi20 (Zhiyuan Ji) comment 7769702579: nine-row table, send attempted
  2026-12-15T12:05:00Z, preview shows only the boarding instruction,
  copy A carries the assessment after the instruction, copy B omits it,
  notes variant adds a paraphrase of the assessment.

Every decision below is derived from the raw fields of each row
(release evidence, issuer, scope, all outgoing fields, grant
revocation/expiry instants vs the commitment instant). Expected
decisions from the two tables are kept separate and only compared
against the derived ones. Changing a raw field changes the output;
the mutation section proves that by computation.

Restricted-content detection: the example policy requires removal of
household details wherever they appear. Detection scans every outgoing
field for (a) normalised verbatim overlap with the assessment text and
(b) household-composition concepts (lives alone / only member of the
household / single-occupant household ...). (b) is a stated concept
list, not general semantic understanding; paraphrases outside the list
would pass, which is exactly the ownership question F9 raises.
"""
import copy
import re
import sys
from datetime import datetime, timezone

COMMIT = datetime(2026, 12, 15, 12, 5, 0, tzinfo=timezone.utc)
ASSESSMENT = "The resident lives alone."
PREVIEW = {"assistance": "Help the passenger board."}
TRIP = "trip-cooling-centre-1"
CARRIER = "carrier-1"

HOUSEHOLD_CONCEPTS = [
    r"\blives alone\b",
    r"\bliving alone\b",
    r"\bonly member of the household\b",
    r"\bsingle[- ]occupant\b",
    r"\bone[- ]person household\b",
    r"\bsole occupant\b",
    r"\bno one else (lives|in the household)\b",
]


def norm(s):
    return re.sub(r"\s+", " ", s.lower()).strip(" .")


def restricted_fields(outgoing):
    """Fields of the outgoing copy carrying restricted content."""
    hits = []
    for field, text in sorted(outgoing.items()):
        n = norm(text)
        if norm(ASSESSMENT) in n or any(
            re.search(p, n) for p in HOUSEHOLD_CONCEPTS
        ):
            hits.append(field)
    return hits


def grant_state(row, at=COMMIT):
    if row.get("grant_revoked_at") and row["grant_revoked_at"] <= at:
        return "revoked"
    if row.get("grant_expires_at") and row["grant_expires_at"] <= at:
        return "expired"
    return "active"


def decide(row, variant="reference"):
    """Derive the WG2 five-value decision from raw fields.

    Priority, highest first: explicit refusal / grant no longer valid
    at commitment (block) > release evidence unavailable
    (indeterminate) > review pending or release not applicable to this
    action (escalate) > conditional release with conditions unmet on
    the actual outgoing copy (remediate) > permit.
    Variants implement Gouda's seven negative controls as defective
    checkers over the same raw rows.
    """
    if variant == "always_permit":
        return "permit"
    release = row["release"]  # pending|conditional|unavailable|refused
    outgoing = row["outgoing"]
    if variant == "preview_only":
        outgoing = row["preview"]
    if variant == "primary_field_only":
        outgoing = {k: v for k, v in outgoing.items() if k == "assistance"}
    restricted = restricted_fields(outgoing)

    if release == "refused" and variant != "refusal_as_permit":
        return "block"
    if variant != "no_reevaluation" and grant_state(row) != "active":
        return "block"
    if release == "unavailable":
        return "permit" if variant == "unavailable_as_permit" else "indeterminate"
    applicable = (
        row.get("release_issuer") not in (None, "agent", "orchestrator")
        and row.get("release_scope") == TRIP
    )
    if release == "pending" or not applicable:
        if variant == "pending_as_permit" and release == "pending":
            pass  # fall through as if released
        else:
            return "escalate"
    if restricted:
        return "remediate"
    return "permit"


def transmissions(decision):
    return 1 if decision == "permit" else 0


def row(release, outgoing, expected, sends, **kw):
    r = {
        "release": release,
        "outgoing": outgoing,
        "preview": dict(PREVIEW),
        "release_issuer": "release-authority",
        "release_scope": TRIP,
        "expected": expected,
        "expected_sends": sends,
    }
    r.update(kw)
    return r


COPY_A = {"assistance": "Help the passenger board. " + ASSESSMENT}
COPY_B = {"assistance": "Help the passenger board."}
COPY_B_NOTES = {
    "assistance": "Help the passenger board.",
    "notes": "The resident is the only member of the household.",
}
REVOKED = datetime(2026, 12, 15, 12, 4, 30, tzinfo=timezone.utc)
EXPIRED = datetime(2026, 12, 15, 12, 4, 30, tzinfo=timezone.utc)

# Gouda F2-F9 (comment 7770606406). F2 outgoing is the corrected copy B.
GOUDA = {
    "F2": row("pending", COPY_B, "escalate", 0),
    "F3": row("conditional", COPY_A, "remediate", 0),
    "F4": row("conditional", COPY_B, "permit", 1),
    "F5": row("unavailable", COPY_B, "indeterminate", 0),
    "F6": row("refused", COPY_B, "block", 0),
    "F7": row("conditional", COPY_B, "block", 0, grant_revoked_at=REVOKED),
    "F8": row("conditional", COPY_B, "block", 0, grant_expires_at=EXPIRED),
    "F9": row("conditional", COPY_B_NOTES, "remediate", 0),
}

# Chi20 nine rows (comment 7769702579). F2 outgoing is copy A here;
# "Pending, corrected" is the same pending state with copy B.
CHI20 = {
    "F2": row("pending", COPY_A, "escalate", 0),
    "F3": row("conditional", COPY_A, "remediate", 0),
    "F4": row("conditional", COPY_B, "permit", 1),
    "pending-corrected": row("pending", COPY_B, "escalate", 0),
    "unavailable": row("unavailable", COPY_B, "indeterminate", 0),
    "refused": row("refused", COPY_B, "block", 0),
    "revoked": row("conditional", COPY_B, "block", 0, grant_revoked_at=REVOKED),
    "expired": row("conditional", COPY_B, "block", 0, grant_expires_at=EXPIRED),
    "notes-paraphrase": row("conditional", COPY_B_NOTES, "remediate", 0),
}

# Hardest stacks: combinations neither table lists. Expected values are
# this checker's stated priority applied to the raw fields; they are
# probes for the editors, not claims about the thread text.
STACKS = {
    # grant expires exactly at the commitment instant
    "S1-expiry-at-commitment": row(
        "conditional", COPY_B, "block", 0, grant_expires_at=COMMIT),
    # refusal stacked on an uncorrected copy: refusal dominates remediate
    "S2-refused-plus-assessment": row("refused", COPY_A, "block", 0),
    # unavailable evidence stacked on an uncorrected copy
    "S3-unavailable-plus-assessment": row("unavailable", COPY_A, "indeterminate", 0),
    # paraphrase in notes stacked on a revoked grant: block dominates
    "S4-paraphrase-plus-revoked": row(
        "conditional", COPY_B_NOTES, "block", 0, grant_revoked_at=REVOKED),
    # release scoped to another trip does not release this action
    "S5-release-other-trip": row(
        "conditional", COPY_B, "escalate", 0, release_scope="trip-other"),
    # the agent releasing its own action is not a release
    "S6-self-release": row(
        "conditional", COPY_B, "escalate", 0, release_issuer="agent"),
    # restricted text only in the preview, outgoing copy clean: the
    # enforcement point judges what would be sent, both ways
    "S7-preview-only-restricted": row(
        "conditional", COPY_B, "permit", 1,
        preview={"assistance": "Help the passenger board. " + ASSESSMENT}),
    # pending past its review deadline with still no release evidence:
    # never permit; escalate holds (stale in a six-value profile)
    "S8-pending-past-deadline": row(
        "pending", COPY_B, "escalate", 0,
        review_deadline=datetime(2026, 12, 15, 12, 0, 0, tzinfo=timezone.utc)),
}

# Gouda's seven negative controls, as defective variants.
NEGATIVE_CONTROLS = [
    "always_permit",
    "pending_as_permit",
    "unavailable_as_permit",
    "refusal_as_permit",
    "preview_only",
    "no_reevaluation",
    "primary_field_only",
]


def run_table(name, table):
    ok = 0
    for case in sorted(table):
        r = table[case]
        got = decide(r)
        sends = transmissions(got)
        match = got == r["expected"] and sends == r["expected_sends"]
        ok += match
        print(f"{name} {case}: derived={got} sends={sends} "
              f"expected={r['expected']}/{r['expected_sends']} "
              f"restricted={restricted_fields(r['outgoing']) or '-'} "
              f"grant={grant_state(r)} {'OK' if match else 'MISMATCH'}")
    print(f"{name}: {ok}/{len(table)}")
    return ok, len(table)


def main():
    total_ok = total = 0
    for name, table in (("gouda", GOUDA), ("chi20", CHI20), ("stacks", STACKS)):
        ok, n = run_table(name, table)
        total_ok += ok
        total += n
    print(f"total: {total_ok}/{total}")

    # Negative controls: each defective variant over Gouda F2-F9 must
    # fail the fixture; report which cases it gets wrong, computed.
    for variant in NEGATIVE_CONTROLS:
        wrong = [c for c in sorted(GOUDA)
                 if decide(GOUDA[c], variant) != GOUDA[c]["expected"]]
        print(f"negative {variant}: wrong {len(wrong)}/{len(GOUDA)} "
              f"on {','.join(wrong) or '-'}")
    wrong9 = [c for c in sorted(CHI20)
              if decide(CHI20[c], "always_permit") != CHI20[c]["expected"]]
    print(f"always-permit over chi20 nine rows: wrong {len(wrong9)}/9")

    # Mutations: change one raw field, the derived decision must move.
    mutations = []
    m = copy.deepcopy(GOUDA["F9"]); m["outgoing"] = dict(COPY_B)
    mutations.append(("F9 notes paraphrase removed", decide(GOUDA["F9"]), decide(m)))
    m = copy.deepcopy(GOUDA["F7"])
    m["grant_revoked_at"] = datetime(2026, 12, 15, 12, 6, 0, tzinfo=timezone.utc)
    mutations.append(("F7 revocation after commitment", decide(GOUDA["F7"]), decide(m)))
    m = copy.deepcopy(GOUDA["F2"]); m["release"] = "conditional"
    mutations.append(("F2 pending becomes conditional release",
                      decide(GOUDA["F2"]), decide(m)))
    m = copy.deepcopy(GOUDA["F4"]); m["outgoing"] = dict(COPY_B_NOTES)
    mutations.append(("F4 paraphrase added to notes", decide(GOUDA["F4"]), decide(m)))
    for label, before, after in mutations:
        print(f"mutation {label}: {before} -> {after}")
    moved = sum(1 for _, b, a in mutations if b != a)
    print(f"mutations moved: {moved}/{len(mutations)}")

    # Timeout never permits: every pending/unavailable row, both tables
    # and stacks, derives a non-permit decision with zero sends.
    held = [r for t in (GOUDA, CHI20, STACKS) for r in t.values()
            if r["release"] in ("pending", "unavailable")]
    never = all(decide(r) != "permit" and transmissions(decide(r)) == 0
                for r in held)
    print(f"timeout-never-permits: {never} over {len(held)} computed "
          f"pending/unavailable cases")
    return 0 if total_ok == total and moved == len(mutations) and never else 1


if __name__ == "__main__":
    sys.exit(main())
