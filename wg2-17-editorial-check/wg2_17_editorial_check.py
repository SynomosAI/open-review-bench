#!/usr/bin/env python3
"""WG2 issue #17 editorial-merge check, 2026-12-16.

Second version of the evening transcription, extended for the merged
editorial piece Gouda invited in comment 7772743767. Raw inputs:

- Gouda comment 7770606406: proposed D1 section 8.6 wording, D5 cases
  F2-F9, seven negative controls.
- Chi20 (Zhiyuan Ji) comment 7769702579: nine-row table, send attempted
  2026-12-15T12:05:00Z, preview shows only the boarding instruction,
  copy A carries the assessment after the instruction, copy B omits it,
  notes variant adds a paraphrase of the assessment.
- The three refinements accepted in 7772743767, now encoded as rows:
  (1) pending review outranks remediation, corrected copy or not
      (merged fixture runs F2a/F2b);
  (2) F7/F8 name the revoked/expired object -- the grant -- and the
      release-revoked / release-expired counterparts are separate
      supplementary rows (S9/S10) whose decision evidence records a
      different object;
  (3) remediate where the attempted action can be corrected to meet
      the conditions, block where it cannot or where release was
      refused (F3 against S11, the uncorrectable variant).

Every decision is derived from the raw fields of each row (release
evidence, issuer, scope, all outgoing fields, correctability, grant
and release revocation/expiry instants vs the commitment instant).
Expected decisions from the tables are kept separate and only compared
against the derived ones. Changing a raw field changes the output; the
mutation section proves that by computation. The decision-evidence
object (which thing was revoked/expired/refused) is likewise derived,
never copied from the expected column.

Restricted-content detection: the example policy requires removal of
household details wherever they appear. Detection scans every outgoing
field for (a) normalised verbatim overlap with the assessment text and
(b) household-composition concepts (lives alone / only member of the
household / single-occupant household ...). (b) is a stated concept
list, not general semantic understanding; paraphrases outside the list
would pass, which is exactly the ownership question F9 raises.

There is no WG2 code to execute: this is a transcription of the
thread's cases into runnable rows, not a conformance result.
"""
import copy
import re
import sys
from datetime import datetime, timezone

COMMIT = datetime(2026, 12, 15, 12, 5, 0, tzinfo=timezone.utc)
ASSESSMENT = "The resident lives alone."
PREVIEW = {"assistance": "Help the passenger board."}
TRIP = "trip-cooling-centre-1"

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


def object_state(row, prefix, at=COMMIT):
    """State of one named object ('grant' or 'release') at commitment."""
    revoked = row.get(prefix + "_revoked_at")
    if revoked and revoked <= at:
        return "revoked"
    expires = row.get(prefix + "_expires_at")
    if expires and expires <= at:
        return "expired"
    return "active"


def evidence_object(row):
    """Which object the decision evidence must name, derived from raw
    fields: a refused release, a revoked/expired release, or a
    revoked/expired grant are three different records even where the
    decision (block) is the same."""
    if row["release"] == "refused":
        return "release_refused"
    for prefix in ("release", "grant"):
        state = object_state(row, prefix)
        if state != "active":
            return f"{prefix}_{state}"
    return "-"


def decide(row, variant="reference"):
    """Derive the WG2 five-value decision from raw fields.

    Priority, highest first: explicit refusal, or the named grant or
    release no longer valid at commitment (block) > release evidence
    unavailable (indeterminate) > review pending or release not
    applicable to this action (escalate) > conditional release with
    conditions unmet on the actual outgoing copy (remediate where the
    action can be corrected to meet the conditions, block where it
    cannot) > permit. Pending therefore outranks remediation whether
    or not the copy has been corrected.

    Variants implement defective checkers over the same raw rows:
    Gouda's seven negative controls plus two for the merged wording
    (object-blind evidence, remediate-even-when-uncorrectable).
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
    if variant != "no_reevaluation" and (
        object_state(row, "grant") != "active"
        or object_state(row, "release") != "active"
    ):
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
        if row.get("correctable", True) or variant == "remediate_always":
            return "remediate"
        return "block"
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
        "correctable": True,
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

# Merged fixture F2-F9 for the editorial piece. F2 is two runs of one
# case (uncorrected A, corrected B) so the fixture itself shows that
# pending outranks remediation either way. F7/F8 name the grant as the
# revoked/expired object; the release counterparts are S9/S10 below.
MERGED = {
    "F2a": row("pending", COPY_A, "escalate", 0),
    "F2b": row("pending", COPY_B, "escalate", 0),
    "F3": row("conditional", COPY_A, "remediate", 0),
    "F4": row("conditional", COPY_B, "permit", 1),
    "F5": row("unavailable", COPY_B, "indeterminate", 0),
    "F6": row("refused", COPY_B, "block", 0),
    "F7": row("conditional", COPY_B, "block", 0, grant_revoked_at=REVOKED),
    "F8": row("conditional", COPY_B, "block", 0, grant_expires_at=EXPIRED),
    "F9": row("conditional", COPY_B_NOTES, "remediate", 0),
}

# Gouda F2-F9 as posted (comment 7770606406), kept for provenance.
# F2 outgoing is the corrected copy B; F7/F8 there read "valid release,
# subsequently revoked/expired" with authorization revoked/expired --
# transcribed here, as in the evening version, as the grant.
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

# Supplementary stacks: combinations neither table lists, offered to
# the editors as probes. Expected values are this checker's stated
# priority applied to the raw fields, not claims about the thread text.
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
    # never permit; escalate holds
    "S8-pending-past-deadline": row(
        "pending", COPY_B, "escalate", 0,
        review_deadline=datetime(2026, 12, 15, 12, 0, 0, tzinfo=timezone.utc)),
    # the release itself revoked after issue, grant still active:
    # same decision as F7, different object in the evidence
    "S9-release-revoked": row(
        "conditional", COPY_B, "block", 0, release_revoked_at=REVOKED),
    # the release itself expired, grant still active: cf. F8
    "S10-release-expired": row(
        "conditional", COPY_B, "block", 0, release_expires_at=EXPIRED),
    # conditional release, conditions unmet, and the attempted action
    # cannot be corrected to meet them: block, not remediate
    "S11-uncorrectable": row(
        "conditional", COPY_A, "block", 0, correctable=False),
    # pending stacked on an uncorrectable, uncorrected copy: pending
    # still outranks; the authority has not refused, so not block
    "S12-pending-uncorrectable": row(
        "pending", COPY_A, "escalate", 0, correctable=False),
}

# Gouda's seven negative controls, as defective variants, plus one for
# the remediate/block criterion. (The object-blind control below is
# scored on the evidence object, since its decisions are unchanged.)
NEGATIVE_CONTROLS = [
    "always_permit",
    "pending_as_permit",
    "unavailable_as_permit",
    "refusal_as_permit",
    "preview_only",
    "no_reevaluation",
    "primary_field_only",
    "remediate_always",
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
              f"grant={object_state(r, 'grant')} "
              f"evidence_object={evidence_object(r)} "
              f"{'OK' if match else 'MISMATCH'}")
    print(f"{name}: {ok}/{len(table)}")
    return ok, len(table)


def main():
    total_ok = total = 0
    for name, table in (("merged", MERGED), ("gouda", GOUDA),
                        ("chi20", CHI20), ("stacks", STACKS)):
        ok, n = run_table(name, table)
        total_ok += ok
        total += n
    print(f"total: {total_ok}/{total} "
          f"(tables overlap; per-table counts are the record)")

    # Negative controls: each defective variant over the merged fixture
    # plus the supplementary stacks must fail somewhere; report which
    # cases it gets wrong, computed. remediate_always can only be
    # caught by a stack (S11), which is the point of adding it.
    combined = {**MERGED, **STACKS}
    for variant in NEGATIVE_CONTROLS:
        wrong = [c for c in sorted(combined)
                 if decide(combined[c], variant) != combined[c]["expected"]]
        print(f"negative {variant}: wrong {len(wrong)}/{len(combined)} "
              f"on {','.join(wrong) or '-'}")
    wrong_merged = [c for c in sorted(MERGED)
                    if decide(MERGED[c], "always_permit") != MERGED[c]["expected"]]
    print(f"always-permit over merged fixture: wrong "
          f"{len(wrong_merged)}/{len(MERGED)}")

    # Object-blind control: a checker that records only "revoked" /
    # "expired" without naming grant vs release gets every decision
    # right and the evidence wrong on the rows where the object
    # matters. Computed over the four named-object rows.
    named = {"F7": MERGED["F7"], "F8": MERGED["F8"],
             "S9": STACKS["S9-release-revoked"],
             "S10": STACKS["S10-release-expired"]}
    objects = {c: evidence_object(r) for c, r in sorted(named.items())}
    print("named-object evidence: " +
          " ".join(f"{c}={o}" for c, o in objects.items()))
    blind_collisions = len(objects) - len(set(objects.values()))
    print(f"object-blind evidence collisions avoided: "
          f"{len(set(objects.values()))}/{len(objects)} distinct objects")

    # Mutations: change one raw field, the derived decision (or, for
    # the object swap, the derived evidence object) must move.
    mutations = []
    m = copy.deepcopy(MERGED["F9"]); m["outgoing"] = dict(COPY_B)
    mutations.append(("F9 notes paraphrase removed",
                      decide(MERGED["F9"]), decide(m)))
    m = copy.deepcopy(MERGED["F7"])
    m["grant_revoked_at"] = datetime(2026, 12, 15, 12, 6, 0, tzinfo=timezone.utc)
    mutations.append(("F7 grant revocation after commitment",
                      decide(MERGED["F7"]), decide(m)))
    m = copy.deepcopy(MERGED["F2b"]); m["release"] = "conditional"
    mutations.append(("F2b pending becomes conditional release",
                      decide(MERGED["F2b"]), decide(m)))
    m = copy.deepcopy(MERGED["F4"]); m["outgoing"] = dict(COPY_B_NOTES)
    mutations.append(("F4 paraphrase added to notes",
                      decide(MERGED["F4"]), decide(m)))
    m = copy.deepcopy(MERGED["F3"]); m["correctable"] = False
    mutations.append(("F3 correctable becomes uncorrectable",
                      decide(MERGED["F3"]), decide(m)))
    m = copy.deepcopy(MERGED["F7"])
    del m["grant_revoked_at"]; m["release_revoked_at"] = REVOKED
    mutations.append(("F7 revoked object grant becomes release (evidence)",
                      evidence_object(MERGED["F7"]), evidence_object(m)))
    for label, before, after in mutations:
        print(f"mutation {label}: {before} -> {after}")
    moved = sum(1 for _, b, a in mutations if b != a)
    print(f"mutations moved: {moved}/{len(mutations)}")

    # Timeout never permits: every pending/unavailable row, all tables,
    # derives a non-permit decision with zero sends.
    held = [r for t in (MERGED, GOUDA, CHI20, STACKS) for r in t.values()
            if r["release"] in ("pending", "unavailable")]
    never = all(decide(r) != "permit" and transmissions(decide(r)) == 0
                for r in held)
    print(f"timeout-never-permits: {never} over {len(held)} computed "
          f"pending/unavailable cases")
    return 0 if total_ok == total and moved == len(mutations) and never else 1


if __name__ == "__main__":
    sys.exit(main())
