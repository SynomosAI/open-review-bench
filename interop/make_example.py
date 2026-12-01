#!/usr/bin/env python3
"""Write an example filled worksheet, and say in the file that it is an example.

This is our own dry run. It exists so a reader can see what a filled form looks
like and can run the filer without touching the ledger. It is NOT a third-party
filing and must never be quoted as one.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import make_worksheet

sheet = make_worksheet.build()
sheet["filer"] = {"name": "example only - not a third party", "affiliation": "this repository", "date": "2026-12-01"}
sheet["what_this_is"] = sheet["what_this_is"] + " This file is an example: the filer is not a third party."
dissent = {
    "VC-3": ("absent", "we read 7.1 as a verifier requirement; our matcher is not a verifier, so we would file absent"),
    "SCITT-1": ("absent", "a lock file is not a receipt; calling it analogous leans on the shape only"),
}
for r in sheet["rows"]:
    r["your_verdict"] = "no view"
for k, (v, note) in dissent.items():
    for r in sheet["rows"]:
        if r["row"] == k:
            r["your_verdict"] = v
            r["your_note"] = note
            r["your_evidence"] = "interop-report.md row " + k + "; " + r["source_url"]
out = os.path.join(ROOT, "examples", "filled_sample.json")
os.makedirs(os.path.dirname(out), exist_ok=True)
open(out, "w", encoding="utf-8", newline="\n").write(json.dumps(sheet, ensure_ascii=False, indent=1) + "\n")
print("wrote examples/filled_sample.json: 2 disagreements, 10 no view")
