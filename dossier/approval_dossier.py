#!/usr/bin/env python3
"""Approval dossier: pull every historical record about one subject into one file.

Use it when a standard, a use case or a check is about to go for approval. The dossier
is the answer to "show me everything that happened": runs, defect reports, fixes,
coverage judgements, witnesses, votes and approvals, in time order, each tied to a
digest, with a single hash over the whole file.

Design rules, same as everywhere else in this bench:
  - a record whose digest does not match its own body is refused, not repaired;
  - a gap in the chain (prev != previous record's digest) is refused;
  - the dossier never upgrades an L1 dry run into third-party evidence;
  - "ready for approval" is computed, not typed: missing kinds are named.

Record format (JSON Lines, one object per line):

  {"kind": "run|coverage|issue|fix|witness|vote|approval|note",
   "subject": "FG-TIDA-WG0-056",
   "at": "2026-12-01T12:00:00+08:00",
   "actor": "who", "actor_kind": "human|ai|operator|third-party",
   "status": "draft|submitted|confirmed|closed",
   "summary": "one line",
   "evidence": {"path": "...", "sha256": "..."},
   "proves": ["..."], "does_not_prove": ["..."]}

`digest` and `prev` are added by `seal`; the digest covers every other field.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import sys

KINDS = ("run", "coverage", "issue", "fix", "witness", "vote", "approval", "note")
# what an approval of a standard / use case is expected to be able to show
REQUIRED = {
    "run": "at least one test run on the subject",
    "coverage": "a coverage judgement saying what we do and do not decide",
    "issue": "any defect we found, written down",
    "fix": "what changed in response, or why nothing did",
    "witness": "an attestation from someone with no connection to us",
    "approval": "a signed decision within a declared scope",
}


def canon(body):
    return json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest(body):
    return "sha256:" + hashlib.sha256(canon(body).encode()).hexdigest()


def load(path):
    recs = []
    for i, line in enumerate(open(path, encoding="utf-8"), 1):
        line = line.strip()
        if not line:
            continue
        r = json.loads(line)
        r["_line"] = i
        recs.append(r)
    return recs


def verify(recs):
    """Return (errors, sealed). Refuses rather than repairs."""
    errors = []
    prev = None
    for r in recs:
        body = {k: v for k, v in r.items() if k not in ("digest", "_line")}
        d = digest(body)
        ln = r.get("_line", "?")
        if r.get("digest") != d:
            errors.append("line %s: digest mismatch (body hashes to %s, record says %s)"
                          % (ln, d, r.get("digest")))
        if prev is not None and r.get("prev") != prev:
            errors.append("line %s: prev is %s, expected %s" % (ln, r.get("prev"), prev))
        prev = r.get("digest")
    return errors


def seal(recs):
    """Add digest/prev in time order. Idempotent if already sealed."""
    prev = None
    out = []
    for r in sorted(recs, key=lambda x: x["at"]):
        r = {k: v for k, v in r.items() if k not in ("digest", "prev", "_line")}
        body = dict(r)
        body["prev"] = prev
        r["prev"] = prev
        r["digest"] = digest(body)
        prev = r["digest"]
        out.append(r)
    return out


def readiness(recs):
    have = {r["kind"] for r in recs}
    missing = [k for k in REQUIRED if k not in have]
    third_party = [r for r in recs if r.get("actor_kind") == "third-party"
                   and r["kind"] == "witness" and r.get("status") == "confirmed"]
    return {
        "required": REQUIRED,
        "have": sorted(have),
        "missing": missing,
        "third_party_witnesses": len(third_party),
        "ready": not missing and bool(third_party),
        "note": ("ready" if (not missing and third_party) else
                 "not ready: " + ("missing kinds " + ", ".join(missing) if missing else "")
                 + ("" if third_party else ("; " if missing else "") + "no confirmed third-party witness")),
    }


def build(recs, subject):
    sel = [r for r in recs if r["subject"] == subject]
    sel = sorted(sel, key=lambda x: (x["at"], x.get("_line", 0)))
    # The timestamp is the newest record's own `at`, never the wall clock: a dossier
    # that carries "generated now" cannot be rebuilt byte for byte by anyone, and a
    # digest nobody can reproduce is not evidence. Empty subject -> no timestamp.
    as_of = sel[-1]["at"] if sel else None
    return {
        "format": "uibc/approval-dossier/1",
        "subject": subject,
        "as_of": as_of,
        "operator": "same operator unless a record says otherwise",
        "records": [{k: v for k, v in r.items() if k != "_line"} for r in sel],
        "readiness": readiness(sel),
        "count": len(sel),
    }


def to_md(doc, chain_ok):
    lines = ["# Approval dossier — %s" % doc["subject"], "",
             "as of %s ｜ %d records ｜ chain %s" % (
                 doc["as_of"] or "no records", doc["count"], "intact" if chain_ok else "BROKEN (refused)"),
             "",
             "| at | kind | actor | status | summary |",
             "|---|---|---|---|---|"]
    for r in doc["records"]:
        lines.append("| %s | %s | %s (%s) | %s | %s |" % (
            r["at"], r["kind"], r["actor"], r.get("actor_kind", "?"),
            r.get("status", "-"), r["summary"].replace("|", "/")))
    lines += ["", "## What this dossier proves", ""]
    p = sorted({x for r in doc["records"] for x in r.get("proves", [])})
    lines += ["- " + x for x in p] or ["- nothing stated"]
    lines += ["", "## What it does not prove", ""]
    q = sorted({x for r in doc["records"] for x in r.get("does_not_prove", [])})
    lines += ["- " + x for x in q] or ["- not stated - treat as unproven"]
    rd = doc["readiness"]
    lines += ["", "## Readiness for approval", "", "`%s`" % rd["note"], ""]
    for k, why in rd["required"].items():
        mark = "yes" if k in rd["have"] else "MISSING"
        lines.append("- %s: %s — %s" % (k, mark, why))
    lines += ["", "Third-party witnesses (confirmed): %d" % rd["third_party_witnesses"],
              "", "A dossier is a collection, not a verdict. It carries what was recorded; it does not",
              "turn a same-operator run into outside evidence."]
    return "\n".join(lines) + "\n"


def write(doc, recs, outdir, chain_ok):
    os.makedirs(outdir, exist_ok=True)
    j = os.path.join(outdir, "dossier.json")
    m = os.path.join(outdir, "dossier.md")
    with open(j, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2, sort_keys=True)
    with open(m, "w", encoding="utf-8") as f:
        f.write(to_md(doc, chain_ok))
    h = hashlib.sha256(open(j, "rb").read()).hexdigest()
    with open(os.path.join(outdir, "DOSSIER.sha256"), "w", encoding="utf-8") as f:
        f.write("%s  dossier.json\n" % h)
    return j, m, h


def selftest():
    recs = [
        {"kind": "run", "subject": "T-1", "at": "2026-12-01T10:00:00+08:00", "actor": "op",
         "actor_kind": "operator", "status": "closed", "summary": "run", "proves": ["p"], "does_not_prove": []},
        {"kind": "coverage", "subject": "T-1", "at": "2026-12-01T10:05:00+08:00", "actor": "op",
         "actor_kind": "operator", "status": "closed", "summary": "cov", "proves": [], "does_not_prove": []},
        {"kind": "witness", "subject": "T-1", "at": "2026-12-01T10:10:00+08:00", "actor": "out",
         "actor_kind": "third-party", "status": "confirmed", "summary": "wit", "proves": [], "does_not_prove": []},
    ]
    s = seal(recs)
    ok = verify(s) == []
    tampered = json.loads(json.dumps(s))
    tampered[1]["summary"] = "changed"
    refused = verify(tampered) != []
    gap = json.loads(json.dumps(s))
    gap[2]["prev"] = None
    refused2 = verify(gap) != []
    doc = build(s, "T-1")
    ready_gate = doc["readiness"]["ready"] is False  # issue/fix/approval missing
    return ok and refused and refused2 and ready_gate, (ok, refused, refused2, doc["readiness"]["missing"])


def main(argv=None):
    ap = argparse.ArgumentParser(description="approval dossier for one subject")
    ap.add_argument("--records", help="jsonl file with records")
    ap.add_argument("--subject", help="subject id, e.g. FG-TIDA-WG0-056")
    ap.add_argument("--out", default=".")
    ap.add_argument("--seal", action="store_true", help="seal a records file in place (adds digest/prev)")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)

    if a.selftest:
        ok, detail = selftest()
        print("selftest", "ok" if ok else "FAILED", detail)
        return 0 if ok else 1
    if a.seal:
        if not a.records:
            ap.error("--seal needs --records")
        recs = load(a.records)
        sealed = seal(recs)
        with open(a.records, "w", encoding="utf-8") as f:
            for r in sealed:
                f.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
        print("sealed %d records into %s" % (len(sealed), a.records))
        if not a.subject:
            return 0
        recs = sealed
    if not (a.records and a.subject):
        ap.error("--records and --subject are required (or --selftest)")

    recs = load(a.records) if not a.seal else recs

    errors = verify(recs)
    if errors:
        print("REFUSED — the record chain does not hold:")
        for e in errors:
            print("  " + e)
        print("A dossier built on a broken chain is worse than no dossier.")
        return 2

    doc = build(recs, a.subject)
    if doc["count"] == 0:
        print("no records for subject %r; nothing to hand over" % a.subject)
        return 3
    j, m, h = write(doc, recs, a.out, True)
    print("dossier %s: %d records, chain intact, dossier.json sha256 %s" % (a.subject, doc["count"], h))
    print("readiness: %s" % doc["readiness"]["note"])
    print("wrote %s and %s" % (j, m))
    return 0


if __name__ == "__main__":
    sys.exit(main())
