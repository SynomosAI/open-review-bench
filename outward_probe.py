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
from concurrent.futures import TimeoutError as FuturesTimeout

HERE = os.path.dirname(os.path.abspath(__file__))
SURF = os.path.join(HERE, "outward", "surfaces.json")
OUT = os.path.join(HERE, "outward", "last-probe.json")
UA = {"User-Agent": "open-review-bench/outward-probe", "Accept": "*/*"}
DOOR = re.compile(r"(/login|/signin|/sign-in|/auth/|paywall|captcha)", re.I)
# A URL that answers GET with 404 because it only answers POST is not a page that is gone. Saying so
# once, with the reason, is a decision; leaving it to a per-run judgement is how a receipt starts
# meaning whatever the last run wanted it to mean.
POST_ONLY = {
    "http://timestamp.digicert.com":
        "an RFC 3161 endpoint: it takes a POST with a TimeStampReq and answers a GET with 404 by "
        "design, so this status is the endpoint working, not a page missing",
}

MAX_AGE = dt.timedelta(days=14)


def declared():
    d = json.load(open(SURF, encoding="utf-8"))
    return sorted(d["urls"]["items"])


def one(url, tries=3, timeout=20, pause=5):
    """Fetch one URL and say which of three things happened.

    `reached` used to mean "the server answered", 404 included, so a declared page that had been
    deleted read as reached and the receipt overstated the surface. A server that answers 404 has
    answered, and what it answered is that the page is not there: that is `answered_error`, not
    `reached`. A server that never answers is `unreachable_this_run`, and no answer is a claim too,
    so it takes three looks with a pause between them before it is written down -- on 2026-12-05 a
    single fetch said a competitor's page had lost a sentence it had never lost, and the same haste
    here would have written off a page that one retry would have found.

    The whole attempt has a wall-clock bound of its own. `timeout=` bounds a socket, not a name
    lookup: a resolver that never answers made a one-minute probe of 91 URLs run for an hour and
    never write its receipt, which is the worst outcome available -- no receipt, no failure, and a
    green-looking file from the day before. A probe that cannot finish is `unreachable_this_run`
    like any other, and says so.
    """
    budget = timeout * tries + pause * tries + 30
    with ThreadPoolExecutor(max_workers=1) as ex:
        fut = ex.submit(_one, url, tries, timeout, pause)
        try:
            return fut.result(timeout=budget)
        except FuturesTimeout:
            rec = {"url": url, "checked_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
                   "looks": tries, "errors": ["no return within %ds" % budget], "status": 0,
                   "final_url": url, "bytes": 0, "door": False,
                   "outcome": "unreachable_this_run", "error": "no return within %ds" % budget}
            return rec


def _one(url, tries=3, timeout=20, pause=5):
    rec = {"url": url, "checked_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
           "looks": 0, "errors": []}
    for attempt in range(tries):
        rec["looks"] = attempt + 1
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read(400000)
                rec.update(status=r.status, final_url=r.geturl(), bytes=len(body),
                           door=bool(DOOR.search(r.geturl() or "")), outcome="reached")
                return rec
        except urllib.error.HTTPError as e:
            rec["errors"].append("HTTP %s" % e.code)
            # A 404 says the page is not there. A 500 says the server is having a bad minute, and
            # one bad minute is not evidence about a page. Treating them alike wrote a declared
            # page off after a single 500 on 2026-12-06, while the same URL answered 200 to curl
            # seconds later. 4xx (outside 429) is an answer; 5xx and 429 are not, and are looked at
            # again with the same patience as a connection that never opens.
            if e.code < 500 and e.code != 429:
                rec.update(status=e.code, final_url=getattr(e, "url", url), bytes=0,
                           door=bool(DOOR.search(getattr(e, "url", url) or "")),
                           outcome="answered_error")
                return rec
            if attempt + 1 < tries:
                time.sleep(pause)
                continue
            rec.update(status=e.code, final_url=getattr(e, "url", url), bytes=0, door=False,
                       outcome="unreachable_this_run", error=rec["errors"][-1])
            return rec
        except Exception as e:  # noqa: BLE001
            rec["errors"].append(type(e).__name__)
            if attempt + 1 < tries:
                time.sleep(pause)
    rec.update(status=0, final_url=url, bytes=0, door=False, outcome="unreachable_this_run",
               error=rec["errors"][-1] if rec["errors"] else None)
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
            "answered_error": sum(1 for r in rows if r["outcome"] == "answered_error"),
            "unreachable_this_run": sum(1 for r in rows if r["outcome"] == "unreachable_this_run"),
            "login_door": sum(1 for r in rows if r.get("door")),
            "looked_more_than_once": sum(1 for r in rows if (r.get("looks") or 0) > 1),
        },
        "rows": rows,
    }
    json.dump(doc, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("%d urls: %d reached, %d answered with an error, %d unreachable after repeats, "
          "%d login doors, %d needed more than one look -> outward/last-probe.json" % (
              doc["universe"], doc["counts"]["reached"], doc["counts"]["answered_error"],
              doc["counts"]["unreachable_this_run"], doc["counts"]["login_door"],
              doc["counts"]["looked_more_than_once"]))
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
        # A declared page that answers 404 is a declared page that is not there. Reading that as
        # "reached" made the receipt claim a surface the reader would not find.
        if r.get("outcome") == "answered_error":
            why = POST_ONLY.get(r["url"])
            if why and r.get("status") in (404, 405):
                pass
            else:
                bad.append("declared page answered %s, so it is not there: %s"
                           % (r.get("status"), r["url"]))
        if r.get("outcome") not in ("reached", "answered_error", "unreachable_this_run"):
            bad.append("outcome %r is not one of the three this probe can report: %s"
                       % (r.get("outcome"), r["url"]))
        if r.get("outcome") == "unreachable_this_run" and (r.get("looks") or 0) < 2:
            bad.append("written off after %s look, not confirmed: %s"
                       % (r.get("looks"), r["url"]))
    counts = d.get("counts") or {}
    if counts:
        summed = sum(counts.get(k, 0) for k in ("reached", "answered_error",
                                                "unreachable_this_run"))
        if summed != len(d.get("rows", [])):
            bad.append("the counts add up to %d and there are %d rows"
                       % (summed, len(d.get("rows", []))))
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
    # The two claims this probe used to make for free: that a 404 is a reach, and that one failed
    # look is enough to write a page off. Both are asserted here as things check() must refuse.
    def mutated(change):
        m = json.loads(json.dumps(d))
        change(m)
        p = os.path.join(HERE, "outward", "_tmp_probe.json")
        json.dump(m, open(p, "w", encoding="utf-8"))
        saved, globals()["OUT"] = OUT, p
        try:
            return check()
        finally:
            globals()["OUT"] = saved
            os.remove(p)

    def as_404(m):
        row = next(r for r in m["rows"] if r["url"] not in POST_ONLY)
        row.update(outcome="answered_error", status=404)
        m["counts"]["reached"] -= 1
        m["counts"]["answered_error"] = m["counts"].get("answered_error", 0) + 1

    checks.append(("a declared page that answered 404 is refused",
                   mutated(as_404) != []))

    def post_only_404(m):
        row = next((r for r in m["rows"] if r["url"] in POST_ONLY), None)
        if row is None:
            return False
        if row.get("outcome") == "answered_error" and row.get("status") == 404:
            return check_of(m) == []
        before = (row.get("outcome"), row.get("status"))
        row.update(outcome="answered_error", status=404)
        m["counts"]["reached"] -= 1
        m["counts"]["answered_error"] = m["counts"].get("answered_error", 0) + 1
        return check_of(m) == [] if before[0] == "reached" else True

    def check_of(m):
        p = os.path.join(HERE, "outward", "_tmp_probe2.json")
        json.dump(m, open(p, "w", encoding="utf-8"))
        saved, globals()["OUT"] = OUT, p
        try:
            return check()
        finally:
            globals()["OUT"] = saved
            os.remove(p)

    checks.append(("a post-only endpoint's 404 is recorded and not refused",
                   post_only_404(json.loads(json.dumps(d)))))

    def one_look(m):
        m["rows"][-1].update(outcome="unreachable_this_run", looks=1, status=0)

    checks.append(("a page written off after one look is refused",
                   mutated(one_look) != []))

    def miscount(m):
        m["counts"]["reached"] += 1

    checks.append(("counts that do not add up are refused", mutated(miscount) != []))

    # What a status code means, tested against a server that gives one on purpose.
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    def server(code):
        class H(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(code)
                self.send_header("Content-Length", "1")
                self.end_headers()
                self.wfile.write(b"x")

            def log_message(self, *a):
                pass

        srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        return srv, "http://127.0.0.1:%d/page" % srv.server_port

    srv, u = server(500)
    try:
        r = one(u, tries=2, timeout=5, pause=0)
        checks.append(("a 500 is looked at twice and recorded as no answer, not as a missing page",
                       r["outcome"] == "unreachable_this_run" and r["status"] == 500 and r["looks"] == 2))
    finally:
        srv.shutdown()
        srv.server_close()

    srv, u = server(404)
    try:
        r = one(u, tries=3, timeout=5, pause=0)
        checks.append(("a 404 is an answer, taken once, and called missing",
                       r["outcome"] == "answered_error" and r["status"] == 404 and r["looks"] == 1))
    finally:
        srv.shutdown()
        srv.server_close()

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
