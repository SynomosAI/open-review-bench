#!/usr/bin/env python3
"""Two lock files, because two things can be poisoned quietly.

  gap-cards/cards-lock.json   — the cards file as published: digest, count, status mix
  records/ledger-lock.json    — the ledger's head: row count and last digest

A lock is not a signature: whoever can edit the file can edit the lock too. Its
job is to make a *quiet* edit loud, and to make truncation visible — the chain
alone cannot see a prefix removed, because a prefix is still a valid chain.

    python locks.py --write cards      # after a deliberate card change
    python locks.py --write records
    python locks.py --verify           # 0 = both match, 3 = drifted
"""

import hashlib
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
CARDS = os.path.join(HERE, "gap-cards", "gap_cards.json")
CARDS_LOCK = os.path.join(HERE, "gap-cards", "cards-lock.json")
RECORDS = os.path.join(HERE, "records", "all.jsonl")
RECORDS_LOCK = os.path.join(HERE, "records", "ledger-lock.json")


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def cards_state(path=None):
    raw = open(path or CARDS, "rb").read()
    cards = json.loads(raw.decode("utf-8"))
    mix = {"covered": 0, "analogous": 0, "out_of_scope": 0}
    for c in cards:
        mix[c["status"]] = mix.get(c["status"], 0) + 1
    return {"sha256": sha256_bytes(raw), "cards": len(cards), "status_mix": mix}


def row_digest(row):
    """Recompute the digest a row claims, from its own content."""
    body = {k: v for k, v in row.items() if k != "digest"}
    canon = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return "sha256:" + hashlib.sha256(canon.encode("utf-8")).hexdigest()


def records_state(path=None):
    rows = [json.loads(l) for l in open(path or RECORDS, encoding="utf-8") if l.strip()]
    recomputed = [row_digest(r) for r in rows]
    broken = [i + 1 for i, (r, d) in enumerate(zip(rows, recomputed)) if r.get("digest") != d]
    return {"rows": len(rows), "head": rows[-1]["digest"] if rows else None,
            "head_recomputed": recomputed[-1] if recomputed else None,
            "rows_not_self_consistent": broken,
            "subjects": sorted({r["subject"] for r in rows})}


def write_cards():
    state = cards_state()
    state["note"] = ("Anything that changes this file must run `python locks.py --write cards` "
                     "in a commit that says why. The lock is a tripwire, not a signature.")
    state["at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    json.dump(state, open(CARDS_LOCK, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return state


def write_records():
    state = records_state()
    state["note"] = "Truncation of the ledger is visible here even when the remaining chain is valid."
    state["at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    json.dump(state, open(RECORDS_LOCK, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return state


def verify(cards=None, cards_lock=None, records=None, records_lock=None):
    problems = []
    cards_lock = cards_lock or CARDS_LOCK
    records_lock = records_lock or RECORDS_LOCK
    if not os.path.exists(cards_lock):
        problems.append("cards-lock.json is missing")
    else:
        lock = json.load(open(cards_lock, encoding="utf-8"))
        now = cards_state(cards)
        if now["sha256"] != lock["sha256"]:
            problems.append("cards file digest drifted from the lock (a card was edited without saying why)")
        if now["cards"] != lock["cards"]:
            problems.append("card count changed: %d now, %d locked" % (now["cards"], lock["cards"]))
        if now["status_mix"] != lock["status_mix"]:
            problems.append("status mix changed: %s now, %s locked" % (now["status_mix"], lock["status_mix"]))
    if not os.path.exists(records_lock):
        problems.append("ledger-lock.json is missing")
    else:
        lock = json.load(open(records_lock, encoding="utf-8"))
        now = records_state(records)
        if now["rows"] < lock["rows"]:
            problems.append("ledger shrank: %d rows now, %d locked (truncation)" % (now["rows"], lock["rows"]))
        elif now["rows"] > lock["rows"]:
            problems.append("ledger grew to %d rows, lock says %d: run --write records if intended" % (now["rows"], lock["rows"]))
        if now["rows_not_self_consistent"]:
            problems.append("rows whose content no longer matches their own digest: %s"
                            % now["rows_not_self_consistent"])
        if lock["rows"] and now["head_recomputed"] != lock["head"]:
            problems.append("the ledger head changed: content was rewritten in place, count unchanged")
    for p in problems:
        print("FAIL " + p)
    print("%d problems" % len(problems))
    return 0 if not problems else 3


def main(argv=None):
    argv = argv or sys.argv[1:]
    if "--verify" in argv or not argv:
        return verify()
    if "--write" in argv:
        target = argv[argv.index("--write") + 1]
        if target == "cards":
            print(json.dumps(write_cards(), ensure_ascii=False))
        elif target == "records":
            print(json.dumps(write_records(), ensure_ascii=False))
        else:
            print("unknown target: %s" % target)
            return 2
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
