#!/usr/bin/env python3
"""The comparison table on the page and the rows behind it, kept from drifting apart.

COMPETITORS.md states, in prose, how six works relate to this repository. competitors/rows.json states
the same six as data. Prose rots: a link gets dropped from a line, a read date moves, a label becomes
"Partial" in the data and "most of it" on the page. This holds the two together mechanically:

  every row's URL appears on exactly one page line, and that line carries the row's read date
  every label and every per-finding mapping comes from the six-word vocabulary
  verified_by is exactly "us" - no author of these works has read the table
  every finding named in a mapping is a finding of delegation/chain_check.py
  no row claims priority, superiority or conformance

    python competitors/check.py            # one line per row
    python competitors/check.py --check
    python competitors/check.py --selftest
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ROWS = os.path.join(HERE, "rows.json")
PAGE = os.path.join(ROOT, "COMPETITORS.md")
CHAIN = os.path.join(ROOT, "delegation", "chain_check.py")
BANNED = ("首创", "全面超越", "superior", "better than", "conformance", "outperforms")


def load_rows():
    with open(ROWS, encoding="utf-8") as f:
        return json.load(f)


def page_lines():
    with open(PAGE, encoding="utf-8") as f:
        return f.read().splitlines()


def findings():
    ns = {}
    with open(CHAIN, encoding="utf-8") as f:
        src = f.read()
    i = src.index("FINDINGS = (")
    j = src.index(")", i)
    exec("FINDINGS = " + src[src.index("(", i):j + 1], ns)
    return list(ns["FINDINGS"])


def problems(doc=None):
    doc = load_rows() if doc is None else doc
    vocab = doc["vocabulary"]
    known = findings()
    lines = page_lines()
    out = []
    ids = [r["id"] for r in doc["rows"]]
    if len(set(ids)) != len(ids):
        out.append("two rows share an id")
    for r in doc["rows"]:
        who = r.get("id") or "unnamed"
        for k in ("work", "url", "label", "read_date", "verified_by", "what_they_specify"):
            if not str(r.get(k) or "").strip():
                out.append("%s: missing %s" % (who, k))
        if r.get("label") not in vocab:
            out.append("%s: label %r is not in the vocabulary" % (who, r.get("label")))
        if r.get("verified_by") != "us":
            out.append("%s: verified_by is %r, and nobody but us has read these works"
                       % (who, r.get("verified_by")))
        hit = [l for l in lines if r.get("url") and r["url"] in l]
        if not hit:
            out.append("%s: its URL does not appear on the page" % who)
        elif len(hit) > 1:
            out.append("%s: its URL appears on %d page lines" % (who, len(hit)))
        elif r.get("read_date") and r["read_date"] not in hit[0]:
            out.append("%s: the page line does not carry the read date %s" % (who, r.get("read_date")))
        for f, lab in (r.get("maps") or {}).items():
            if f not in known:
                out.append("%s: maps names %r, which is not a finding of chain_check.py" % (who, f))
            if lab not in vocab:
                out.append("%s: maps %s to %r, outside the vocabulary" % (who, f, lab))
        if not str(r.get("what_they_specify") or "").strip():
            out.append("%s: does not say what they specify" % who)
    text = json.dumps(doc, ensure_ascii=False).lower()
    for b in BANNED:
        if b.lower() in text:
            out.append("contains %r, which this repository refuses to claim" % b)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    bad = problems()
    if a.check and bad:
        for b in bad:
            print("FAIL " + b)
        return 2
    if a.check:
        doc = load_rows()
        print("%d rows: link on the page, read date on the same line, label and mappings from the "
              "six-word vocabulary, verified by us and only by us" % len(doc["rows"]))
        return 0
    for r in load_rows()["rows"]:
        print("%-12s %-12s %s" % (r["id"], r["label"], r["url"]))
    for b in bad:
        print("note " + b)
    return 0


def selftest():
    c = {}
    doc = load_rows()
    c["the_file_passes"] = problems() == []
    bad_label = json.loads(json.dumps(doc))
    bad_label["rows"][0]["label"] = "Mostly"
    c["an_invented_label_is_caught"] = bool(problems(bad_label))
    not_us = json.loads(json.dumps(doc))
    not_us["rows"][0]["verified_by"] = "author"
    c["a_claim_of_author_verification_is_caught"] = bool(problems(not_us))
    no_url = json.loads(json.dumps(doc))
    no_url["rows"][0]["url"] = "https://example.invalid/none"
    c["a_link_missing_from_the_page_is_caught"] = bool(problems(no_url))
    stale = json.loads(json.dumps(doc))
    stale["rows"][0]["read_date"] = "2027-01-01"
    c["a_read_date_the_page_does_not_carry_is_caught"] = bool(problems(stale))
    bad_map = json.loads(json.dumps(doc))
    bad_map["rows"][0]["maps"] = {"scope_widens": "Excellent"}
    c["an_invented_mapping_label_is_caught"] = bool(problems(bad_map))
    alien = json.loads(json.dumps(doc))
    alien["rows"][0]["maps"] = {"authority_shifts": "Partial"}
    c["a_finding_that_does_not_exist_is_caught"] = bool(problems(alien))
    boast = json.loads(json.dumps(doc))
    boast["note"] = boast["note"] + " 首创"
    c["a_boast_is_caught"] = bool(problems(boast))
    c["findings_are_read_from_the_module"] = "scope_widens" in findings()
    ok = all(c.values())
    print(json.dumps({"ok": ok, "checks": c}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
