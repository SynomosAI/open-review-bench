#!/usr/bin/env python3
"""Fetch every URL the repository declares outward, once, and leave a dated receipt.

`outward/surfaces.json` says what the surface is; this says when each part of it was
last reached, or how it failed. The receipt is committed, so a reader can see staleness
without running anything, and CI refuses a receipt that is missing, incomplete, or older
than 14 days — CI itself does no network, because a flaky probe in CI is noise, not proof.

    python outward_probe.py            # probe all declared URLs, write outward/last-probe.json
    python outward_probe.py --check    # receipt complete and younger than 14 days
    python outward_probe.py --selftest # the freshness and coverage rules must be able to fail

Exit codes: 0 ok, 2 receipt missing / incomplete / stale, 3 nothing to probe.
"""

import datetime as dt
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
SURF = os.path.join(HERE, "outward", "surfaces.json")
OUT = os.path.join(HERE, "outward", "last-probe.json")
UA = {"User-Agent": "open-review-bench/outward-probe", "Accept": "*/*"}
DOOR = re.compile(r"(/login|/signin|/sign-in|/auth/|paywall|captcha)", re.I)
MAX_AGE = dt.timedelta(days=14)


def declared():
    d = json.load(open(SURF, encoding="utf-8"))
    return sorted(d["urls"]["items"])


def one(url, tries=2, timeout=15):
    rec = {"url": url, "checked_at": dt.datetime.now().astimezone().isoformat(timespec="seconds")}
    last = None
    for _ in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read(400000)
                rec.update(status=r.status, final_url=r.geturl(), bytes=len(body),
                           door=bool(DOOR.search(r.geturl() or "")), outcome="reached")
                return rec
        except urllib.error.HTTPError as e:
            rec.update(status=e.code, final_url=getattr(e, "url", url), bytes=0,
                       door=bool(DOOR.search(getattr(e, "url", url) or "")), outcome="reached")
            return rec
        except Exception as e:  # noqa: BLE001
            last = type(e).__name__
    rec.update(status=0, final_url=url, bytes=0, door=False, outcome="unreachable_this_run", error=last)
    return rec


def probe():
    urls = declared()
    with ThreadPoolExecutor(max_workers=8) as ex:
        rows = list(ex.map(one, urls))
    doc = {
        "note": "One anonymous GET per declared URL, from one machine on one day. 200 means the server answered; it does not mean the page still says what we cite it for.",
        "probed_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "universe": len(urls),
        "counts": {
            "reached": sum(1 for r in rows if r["outcome"] == "reached"),
            "unreachable_this_run": sum(1 for r in rows if r["outcome"] == "unreachable_this_run"),
            "login_door": sum(1 for r in rows if r.get("door")),
        },
        "rows": rows,
    }
    json.dump(doc, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("%d urls: %d reached, %d unreachable this run, %d login doors -> outward/last-probe.json" % (
        doc["universe"], doc["counts"]["reached"], doc["counts"]["unreachable_this_run"],
        doc["counts"]["login_door"]))
    for r in rows:
        if r["outcome"] != "reached" or r.get("door"):
            print("  %-4s %s %s" % (r["status"], "DOOR" if r.get("door") else "----", r["url"][:100]))
    return 0


def check(now=None):
    if not os.path.exists(OUT):
        return ["no receipt at outward/last-probe.json; run python outward_probe.py"]
    d = json.load(open(OUT, encoding="utf-8"))
    bad = []
    stamped = set(r["url"] for r in d.get("rows", []))
    for u in declared():
        if u not in stamped:
            bad.append("declared but never probed: " + u)
    for r in d.get("rows", []):
        if not r.get("checked_at"):
            bad.append("no checked_at: " + r["url"])
    probed = dt.datetime.fromisoformat(d["probed_at"])
    now = now or dt.datetime.now().astimezone()
    if now - probed > MAX_AGE:
        bad.append("receipt is older than 14 days (%s)" % d["probed_at"])
    return bad


def selftest():
    checks = []
    checks.append(("a receipt covering the surface passes", check() == []))
    d = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {"rows": [], "probed_at": ""}
    e = json.loads(json.dumps(d))
    e["rows"] = e["rows"][1:]
    p = os.path.join(HERE, "outward", "_tmp_probe.json")
    json.dump(e, open(p, "w", encoding="utf-8"))
    try:
        saved, globals()["OUT"] = OUT, p
        checks.append(("a receipt missing one url is refused", check() != []))
    finally:
        globals()["OUT"] = saved
        os.remove(p)
    if d.get("probed_at"):
        old = dt.datetime.fromisoformat(d["probed_at"]) + dt.timedelta(days=30)
        checks.append(("a 30-day-old receipt is refused", check(now=old) != []))
    ok = all(v for _, v in checks)
    for n, v in checks:
        print("%s %s" % ("ok  " if v else "FAIL", n))
    return ok


def main(argv=None):
    argv = argv or sys.argv[1:]
    if "--selftest" in argv:
        return 0 if selftest() else 1
    if "--check" in argv:
        bad = check()
        if bad:
            print("FAIL outward receipt (%d lines)" % len(bad))
            for m in bad[:15]:
                print("  " + m)
            return 2
        d = json.load(open(OUT, encoding="utf-8"))
        print("receipt covers %d urls, probed %s" % (d["universe"], d["probed_at"]))
        return 0
    if not declared():
        print("nothing to probe: outward/surfaces.json lists no urls")
        return 3
    return probe()


if __name__ == "__main__":
    raise SystemExit(main())
