#!/usr/bin/env python3
"""Merge the medical demo records and the seat run records into one ledger."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = [os.path.join(ROOT, "..", "医疗", "demo", "records.jsonl"),
       os.path.join(ROOT, "records", "seats.jsonl")]
OUT = os.path.join(ROOT, "records", "all.jsonl")


def main():
    recs = []
    for p in SRC:
        p = os.path.normpath(p)
        if not os.path.exists(p):
            print("skip (missing): %s" % p)
            continue
        for line in open(p, encoding="utf-8"):
            if line.strip():
                r = json.loads(line)
                r.pop("digest", None)
                r.pop("prev", None)
                recs.append(r)
    with open(OUT, "w", encoding="utf-8") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("merged %d records -> %s" % (len(recs), OUT))


if __name__ == "__main__":
    sys.exit(main())
