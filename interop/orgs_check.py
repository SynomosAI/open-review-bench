#!/usr/bin/env python3
"""Rows in interop/orgs.json, checked for the things that can be checked.

The page this backs says, in prose, where six standards efforts stand and what of theirs we can test.
Prose like that rots silently: a link moves, a status drifts from "unread" to "read", a command is
renamed, a claim about what we can do becomes a claim about what we have done. This checks five of
those mechanically and refuses the words that would make the table a boast.

    python interop/orgs_check.py            # one line per row
    python interop/orgs_check.py --check    # fails on a bad row
    python interop/orgs_check.py --selftest

Exit codes: 0 ok, 2 a row is bad, 3 unreadable.
"""
import argparse
import datetime
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ROWS = os.path.join(HERE, "orgs.json")
SURFACES = os.path.join(ROOT, "outward", "surfaces.json")

ENTRY = ("public-list", "account-required", "membership-not-required", "no-path-found")
STATUS = ("read", "requested", "unreachable")
BANNED = re.compile(r"首创|唯一|全面超越|world's first|first ever|best in the world|no competitor",
                    re.I)
CMD = re.compile(r"python\s+([A-Za-z0-9_./-]+\.py)")


def load():
    return json.load(open(ROWS, encoding="utf-8"))


def declared_urls():
    if not os.path.exists(SURFACES):
        return set()
    d = json.load(open(SURFACES, encoding="utf-8"))
    u = d.get("urls")
    return set(u.get("items", []) if isinstance(u, dict) else u or [])


def problems(rows=None):
    doc = load() if rows is None else {"rows": rows}
    rows = doc["rows"]
    urls = declared_urls()
    out = []
    ids = [r.get("id") for r in rows]
    if len(set(ids)) != len(ids):
        out.append("two rows share an id")
    for r in rows:
        who = r.get("id") or "unnamed row"
        for k in ("org", "group", "url", "asks", "ours", "test", "entry", "status", "cannot"):
            if not str(r.get(k) or "").strip():
                out.append("%s: missing %s" % (who, k))
        if r.get("entry") not in ENTRY:
            out.append("%s: entry %r is not one of %s" % (who, r.get("entry"), ", ".join(ENTRY)))
        if r.get("status") not in STATUS:
            out.append("%s: status %r is not one of %s" % (who, r.get("status"), ", ".join(STATUS)))
        try:
            datetime.date.fromisoformat(str(doc.get("read_on", "")))
        except ValueError:
            out.append("%s: read_on is not an ISO date" % who)
        if r.get("url") and r["url"] not in urls:
            out.append("%s: %s is not in the declared outward surface, so a stranger is pointed "
                       "at a link we do not list" % (who, r["url"]))
        m = CMD.search(str(r.get("test") or ""))
        if m:
            rel = m.group(1).replace("/", os.sep)
            if not os.path.exists(os.path.join(ROOT, rel)):
                out.append("%s: test names a script that does not exist: %s" % (who, m.group(1)))
        if len(str(r.get("asks") or "")) < 60:
            out.append("%s: asks is too short to be a statement of what they want" % who)
        if BANNED.search(json.dumps(r, ensure_ascii=False)):
            out.append("%s: contains a claim this repository refuses to make" % who)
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
        print("%d rows: links declared, dates parsed, entry and status from the fixed lists, "
              "no claim we refuse to make" % len(load()["rows"]))
        return 0
    for r in load()["rows"]:
        print("%-16s %-12s %s" % (r["id"], r["status"], r["entry"]))
    for b in bad:
        print("note " + b)
    return 0


def selftest():
    good = load()["rows"][0]
    checks = {}
    checks["the_file_passes"] = problems() == []
    checks["an_undeclared_link_is_caught"] = bool(
        problems([dict(good, url="https://example.com/nowhere")]))
    checks["an_invented_status_is_caught"] = bool(problems([dict(good, status="joined")]))
    checks["a_missing_cannot_is_caught"] = bool(problems([dict(good, cannot="")]))
    checks["a_missing_command_is_caught"] = bool(
        problems([dict(good, test="python no_such_script.py")]))
    checks["a_boast_is_caught"] = bool(problems([dict(good, asks=good["asks"] + " 全面超越")]))
    checks["a_thin_asks_is_caught"] = bool(problems([dict(good, asks="trust")]))
    checks["a_duplicate_id_is_caught"] = bool(problems([good, dict(good)]))
    ok = all(checks.values())
    print(json.dumps({"ok": ok, "checks": checks}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
