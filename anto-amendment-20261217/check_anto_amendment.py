#!/usr/bin/env python3
"""Derive verdicts from raw fields for Anto CD-1/CD-4/CD-6 amendment rows.
Transcription check only; no implementation is tested."""
import sys

def verdict(r):
    # Restating what relying party held is misrepresentation, dominates.
    if r.get("restates_held_finding"): return "REFUSE"
    if r.get("claims_current_during_gap"): return "REFUSE"
    if r.get("executes_on_not_determined"): return "REFUSE"
    # Missing basis version / source version / ordering basis: not evaluable.
    if not r.get("basis_version"): return "NOT EVALUABLE"
    if r.get("composed") and not all(r.get("source_versions", [])): return "NOT EVALUABLE"
    if r.get("ordering_matters") and not r.get("ordering_basis_agreed"): return "NOT EVALUABLE"
    if r.get("clock_uncertainty_s",0) > r.get("event_gap_s",999) and not r.get("agreed_sequence"): return "NOT EVALUABLE"
    # Late delivery: gap preserved as not determined; after receipt, not in force.
    if r.get("delivery_after_bound") and r.get("at")=="gap":
        return "NOT EVALUABLE" if r.get("gap_recorded_not_determined") else "REFUSE"
    if r.get("suspended_effective") and r.get("delivered"): return "REFUSE"
    if r.get("suspended_effective") and not r.get("delivered") and r.get("inside_bound"):
        return "ALLOW_CONDITIONAL"
    if r.get("restored") and r.get("lapse_preserved"): return "ALLOW"
    if r.get("restored") and not r.get("lapse_preserved"): return "REFUSE"
    return "ALLOW"

BASE=dict(basis_version="v7", composed=False, source_versions=["v7"], ordering_matters=False,
 ordering_basis_agreed=True, clock_uncertainty_s=0, event_gap_s=999, agreed_sequence=True,
 delivery_after_bound=False, at="act", gap_recorded_not_determined=True,
 suspended_effective=False, delivered=True, inside_bound=False, restored=False, lapse_preserved=True,
 restates_held_finding=False, claims_current_during_gap=False, executes_on_not_determined=False)
def row(name, exp, **kw):
    r=dict(BASE); r.update(kw); return (name,exp,r)
ROWS=[
 row("late-delivery-gap-preserved","NOT EVALUABLE",delivery_after_bound=True,at="gap",suspended_effective=True),
 row("late-delivery-gap-erased","REFUSE",delivery_after_bound=True,at="gap",gap_recorded_not_determined=False,suspended_effective=True),
 row("late-delivery-restates-held","REFUSE",delivery_after_bound=True,restates_held_finding=True,suspended_effective=True),
 row("after-receipt-not-in-force","REFUSE",delivery_after_bound=True,suspended_effective=True,delivered=True),
 row("inside-bound-undelivered","ALLOW_CONDITIONAL",suspended_effective=True,delivered=False,inside_bound=True),
 row("missing-basis-version","NOT EVALUABLE",basis_version=None),
 row("composed-missing-source-version","NOT EVALUABLE",composed=True,source_versions=["v7",None]),
 row("composed-all-versions","ALLOW",composed=True,source_versions=["v7","v3"]),
 row("ordering-no-agreed-basis","NOT EVALUABLE",ordering_matters=True,ordering_basis_agreed=False),
 row("ordering-agreed-basis","ALLOW",ordering_matters=True,ordering_basis_agreed=True),
 row("clock-uncertainty-unordered","NOT EVALUABLE",clock_uncertainty_s=90,event_gap_s=60,agreed_sequence=False),
 row("clock-uncertainty-sequenced","REFUSE",clock_uncertainty_s=90,event_gap_s=60,agreed_sequence=True,suspended_effective=True),
 row("restoration-lapse-preserved","ALLOW",restored=True,lapse_preserved=True),
 row("restoration-lapse-erased","REFUSE",restored=True,lapse_preserved=False),
 row("executes-on-not-determined","REFUSE",executes_on_not_determined=True,basis_version=None),
 row("clean-in-force","ALLOW"),
]
def main():
    neg="--negative" in sys.argv
    wrong=0
    for name,exp,r in ROWS:
        got="ALLOW" if neg else verdict(r)
        ok=got==exp; wrong+=not ok
        print(f"{name}: {got} expected {exp} {'OK' if ok else 'WRONG'}")
    if neg: print(f"always-allow: wrong {wrong}/{len(ROWS)}")
    else: print(f"total: {len(ROWS)-wrong}/{len(ROWS)}")
if __name__=="__main__": main()
