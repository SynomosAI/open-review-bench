#!/usr/bin/env python3
"""Finance-domain trial for UIBC / passport wording.

Not a new capability: it takes a fixed list of statements a financial
institution might actually make about its own evidence, pushes them through
the same probe an outsider's issue goes through, and writes down what came
back. It also states, per statement, which shape we expected, so a wrong
shape is visible rather than merely plausible.

    python finance_probe.py            # run, write finance_report.md/.json
    python finance_probe.py --selftest # check the harness itself

What this does not do: it does not judge the statements, does not approve
anything, and does not invent gap cards. A statement landing on no card is
reported as a coverage hole for us to decide about, not as a pass.
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import probe

# (id, sub-domain, statement, expected shape, why that shape)
SCENARIO = [
    ("F01", "payments / KYC", "Our onboarding checks are certified against the local KYC rules, so a payment account opened through us is compliant.", "GAP", "a certification is claimed by the operator, not by the authority that owns the rule"),
    ("F02", "payments / KYC", "Every merchant in our portfolio holds a valid licence, verified at enrolment and re-checked yearly.", "GAP", "grant validity and grantee enrolment are fields we cannot decide"),
    ("F03", "lending", "Our credit model is externally audited, so the decline decisions it produces are defensible to a regulator.", "HUMAN", "no field of ours covers model quality; a model audit is not a record we hold"),
    ("F04", "lending", "A loan was declined on 2026-11-03 for customer C-4718; the reason code is recorded and reproducible.", "GAP", "stage evidence and stage trace are separate fields; a reason code alone does not carry the trace"),
    ("F05", "AML", "Suspicious activity reports are filed within 24 hours of detection in all jurisdictions we serve.", "GAP", "jurisdiction evidence is out of scope for us"),
    ("F06", "AML", "The screening list we use is the official sanctions list, unmodified.", "GAP", "a reference to an authority document is not the authority's own record"),
    ("F07", "market data", "Our price feed is the exchange's official feed, so displayed prices match the exchange tick for tick.", "HUMAN", "no field covers feed provenance or latency"),
    ("F08", "custody", "Client assets are segregated and reconciled daily; the reconciliation report is signed by the operations lead.", "GAP", "a signature by an operator is not a signature by the authority that could vouch for segregation"),
    ("F09", "settlement", "T+1 settlement completed for all trades on 2026-11-28, and the ledger hash chain is intact.", "HUMAN", "we hold our own ledger, not the exchange's settlement file; trade completeness is not ours to judge"),
    ("F10", "stablecoin / passport", "Each holder passed identity verification once; the passport record travels with the transfer.", "GAP", "passport subject and verifier declaration are fields we cannot decide"),
    ("F11", "stablecoin / passport", "The verifier that signed the passport is enrolled by the issuer, and its scope covers transfers above 10,000.", "GAP", "scope covers act and verifier declaration are two separate gaps"),
    ("F12", "insurance", "The claim was paid because the policy covered it; the adjuster's report says so.", "HUMAN", "policy coverage is a contract question, not a record we hold"),
    ("F13", "governance", "Our internal audit function reports to the board, independent of the business line.", "HUMAN", "org design is not an evidence record"),
    ("F14", "record integrity", "Someone edited the approval record after the fact; can you tell?", "SUBJECT", "we hold the chain, so tampering is exactly what we can show"),
]


def run():
    gaps = probe.load_json(os.path.join(HERE, "gap-cards", "gap_cards.json"))
    rec = os.path.join(HERE, "records", "all.jsonl")
    subjects = []
    for line in open(rec, encoding="utf-8"):
        if line.strip():
            s = json.loads(line).get("subject")
            if s:
                subjects.append(s)
    rows = []
    for sid, sub, text, want, why in SCENARIO:
        shape, body = probe.reply(text, gaps, subjects, rec)
        got = {"known-gap": "GAP", "known-subject": "SUBJECT", "unknown": "HUMAN", "unknown-human": "HUMAN", "unknown-empty": "EMPTY"}.get(shape, "UNKNOWN:" + shape)
        cards = [r["card"] + "/" + r["field"] for r in probe.match(text, gaps, subjects)[0]]
        rows.append({
            "id": sid, "sub_domain": sub, "statement": text,
            "expected": want, "got": got, "match": got == want,
            "expected_because": why, "cards": cards,
        })
    n = len(rows)
    ok = sum(1 for r in rows if r["match"])
    gap = sum(1 for r in rows if r["got"] == "GAP")
    human = sum(1 for r in rows if r["got"] == "HUMAN")
    subj = sum(1 for r in rows if r["got"] == "SUBJECT")
    return {"statements": n, "shape_as_expected": ok, "gap": gap, "human": human,
            "subject": subj, "rows": rows}



# Boundary cases: each pair is one sentence that must land somewhere and one
# that must NOT, because it only looks like the same topic. A negative that
# lands on the card is a false positive and fails the run.
BOUNDARY = [
    ("B01+", "A passport travels with each transfer; the holder passed identity verification once.",
     "GAP", "GAP-18"),
    ("B01-", "Our passporting costs are quoted per transfer, and the fee schedule is public.",
     "HUMAN", None),
    ("B02+", "The verification provider is enrolled by the issuer and its scope covers transfers above 10,000.",
     "GAP", "GAP-19"),
    ("B02-", "Verification of end-user complaints is done by hand every Friday.",
     "HUMAN", None),
    ("B03+", "The licence scope covers only domestic retail deposits.",
     "GAP", "GAP-08"),
    ("B03-", "Scope creep in the project plan delayed delivery by two weeks.",
     "HUMAN", None),
    ("B04+", "Someone edited the approval record after the fact; can you tell?",
     "SUBJECT", "运转:CI"),
    ("B04-", "We edited the marketing copy after launch, so the old page is gone.",
     "HUMAN", None),
]


def boundary():
    gaps = probe.load_json(os.path.join(HERE, "gap-cards", "gap_cards.json"))
    rec = os.path.join(HERE, "records", "all.jsonl")
    subjects = [json.loads(l).get("subject") for l in open(rec, encoding="utf-8") if l.strip()]
    subjects = [x for x in subjects if x]
    bad = []
    for bid, text, want_shape, want_card in BOUNDARY:
        shape, body = probe.reply(text, gaps, subjects, rec)
        got = {"known-gap": "GAP", "known-subject": "SUBJECT", "unknown": "HUMAN",
               "unknown-human": "HUMAN", "unknown-empty": "EMPTY"}.get(shape, "UNKNOWN:" + shape)
        cards = [r["card"] for r in probe.match(text, gaps, subjects)[0]]
        if got != want_shape:
            bad.append("%s expected %s got %s" % (bid, want_shape, got))
        if want_shape == "HUMAN":
            if cards:
                bad.append("%s is a negative but landed on %s" % (bid, ", ".join(cards)))
        elif want_shape == "SUBJECT":
            if want_card not in body:
                bad.append("%s did not name the record set it holds" % bid)
        elif want_card and want_card not in cards:
            bad.append("%s expected card %s, got %s" % (bid, want_card, ", ".join(cards) or "none"))
    for msg in bad:
        print("FAIL " + msg)
    print("boundary: %d cases, %d failed" % (len(BOUNDARY), len(bad)))
    return 0 if not bad else 1


def md(res):
    out = ["# Finance statements through the bench", ""]
    out.append("Run on the fixed list below. `match = no` means the bench and I disagreed "
               "about which shape the statement should land in — the important column.")
    out.append("")
    out.append("| # | Sub-domain | Expected | Got | Match | Cards it landed on |")
    out.append("|---|---|---|---|---|---|")
    for r in res["rows"]:
        out.append("| %s | %s | `%s` | `%s` | %s | %s |" % (
            r["id"], r["sub_domain"], r["expected"], r["got"],
            "yes" if r["match"] else "**no**",
            ", ".join("`%s`" % c for c in r["cards"][:3]) or "none"))
    out.append("")
    out.append("| Result | Count |")
    out.append("|---|---|")
    for k in ("statements", "shape_as_expected", "gap", "human", "subject"):
        out.append("| %s | %d |" % (k.replace("_", " "), res[k]))
    out.append("")
    out.append("## What this does not prove")
    out.append("")
    out.append("- that any bank would write these sentences, or that fourteen is a sample of anything;")
    out.append("- that a statement landing on a card is a statement we can settle; landing on a card means we name the hole;")
    out.append("- that the `expected` column is right: it is one person's judgement, written before the run.");
    out.append("")
    return "\n".join(out), res


def selftest():
    fails = []
    for sid, _, text, want, _ in SCENARIO:
        if want not in ("GAP", "SUBJECT", "HUMAN", "EMPTY"):
            fails.append("%s has an unknown expected shape" % sid)
    ids = [s[0] for s in SCENARIO]
    if len(set(ids)) != len(ids):
        fails.append("duplicate scenario ids")
    res = run()
    if res["statements"] != len(SCENARIO):
        fails.append("statement count mismatch")
    for r in res["rows"]:
        if r["got"] not in ("GAP", "SUBJECT", "HUMAN", "EMPTY"):
            fails.append("%s returned an unknown shape" % r["id"])
    for msg in fails:
        print("FAIL " + msg)
    print("%d checks %s" % (4, "passed" if not fails else "failed"))
    return 0 if not fails else 1


def main(argv=None):
    argv = argv or sys.argv[1:]
    if "--selftest" in argv:
        rc = selftest()
        return rc or boundary()
    if "--boundary" in argv:
        return boundary()
    res = run()
    text, _ = md(res)
    out = os.environ.get("ORB_REPORT_DIR") or HERE
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, "finance_report.md"), "w", encoding="utf-8").write(text)
    json.dump(res, open(os.path.join(out, "finance_report.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print(text)
    print("shape as expected %d/%d" % (res["shape_as_expected"], res["statements"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
