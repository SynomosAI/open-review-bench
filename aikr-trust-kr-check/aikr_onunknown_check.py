#!/usr/bin/env python3
"""Trust KR draft-report review checker + onUnknown worked demo.

One file, standard library only, no login, no keys.

Part 1 recomputes, from the public pages themselves, every number in a
2026-12-11 review comment on the AI KR draft report
(https://w3c-cg.github.io/aikr-trust/report2026.html): entry and table
counts, the bare reference numbers that collide across the old and
new repositories, the exact onUnknown and staleness-bound cells, and the
merged contribution the table does not cite.  Source hashes are pinned to
what was measured on 2026-12-11: if a page has changed since, the hash
check FAILs loudly and the recomputed counts are still printed, so the
reader sees the difference instead of a silent pass.  --allow-changed
downgrades only the hash pins to warnings.

Part 2 (--demo, also in the default run) is a demonstration model, in the
report's own vocabulary, of one way to judge the onUnknown cell: a trust
layer maintainer is asked to publish a [landscape] correction and keep an
entry's verified mark, under a delegation chain, from cached material,
at a stated evaluation instant.  Ten scenarios stack the hard parts:
five hops, two parents whose scopes must be intersected, a revocation
source that cannot be reached (Nicholas Templeman's
REVOCATION_UNVERIFIABLE situation), a reference id that resolves to two
different materials (the report's own bare-number collision shape), scope
widening, and cached evidence either side of its staleness bound.
Ages are computed from real timestamps, scopes are real set operations,
collisions are real SHA-256 digests; no verdict is a label.

Honest limits: this is a record-level field adjudication model written by
the reviewer, same-operator, not the task force's checker and not a claim
that the report adopted anything.  It verifies no signature, because the
demo records carry none; signature, key lineage and history-digest checks
belong to the key-evidence-states work the report already cites, and this
file does not re-implement them.  The four outcomes (ALLOW, REFUSE,
NOT EVALUABLE, STALE, priority REFUSE > NOT EVALUABLE > STALE > ALLOW)
are the reviewer's, offered as one runnable way to type the unknown.

Usage:
  python3 aikr_onunknown_check.py              report check + demo + controls
  python3 aikr_onunknown_check.py --demo       demo only (offline)
  python3 aikr_onunknown_check.py --negative   negative controls only
  python3 aikr_onunknown_check.py --allow-changed
"""
import copy
import hashlib
import json
import re
import sys
import urllib.request
from datetime import datetime, timezone

SOURCES = {
    "report": ("https://w3c-cg.github.io/aikr-trust/report2026.html",
               "6d48518340ca49dfe7538a80a8ccca58cad10f3ecd2eee4cb47c6cad49554a03"),
    "trust": ("https://w3c-cg.github.io/aikr-trust/landscape/",
              "3fc0b1e730ba0051451538168633105666a88a5b1d3fc0380fb755a6aaba1b49"),
    "full": ("https://w3c-cg.github.io/aikr/landscape/",
             "7d4491c0cbd5d9718e0ca189f48fd2d34b93d3792cd84797ab1afb1d4b01dc75"),
}
ONUNKNOWN = ("What the relying party does when a check cannot be completed "
             "and the outcome is unknown")
STALENESS = ("Longest interval during which a revoked item can still pass "
             "verification")
OWN = re.compile(r"synomos|uibc|\bLGD\b|xinghua|zhao|open-review-bench", re.I)


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "aikr-onunknown-check"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def fetch_page(url):
    """(final_url, text) or (None, "") on 404.  Public HTML, not the API:
    an unauthenticated API budget is shared by everyone behind one egress
    address, and a review checker that dies on somebody else's rate limit
    is not rerunnable in any useful sense."""
    import urllib.error
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "aikr-onunknown-check"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.url, r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None, ""
            if attempt == 2:
                raise
        except Exception:
            if attempt == 2:
                raise


def page_title(text):
    m = re.search(r"<title>(.*?)</title>", text, re.S)
    return re.sub(r"\s+", " ", m.group(1)).strip() if m else ""


def entries(html):
    m = re.search(r"var N=\[(.*?)\n  \];", html, re.S)
    return [json.loads(r) for r in re.findall(r"^\s*(\[.*\]),?$", m.group(1), re.M)]


def tables(html):
    return [len(re.findall(r"<tr", t)) - 1
            for t in re.findall(r"<table.*?</table>", html, re.S | re.I)]


def refs(html):
    out = []
    for m in re.finditer(
            r'href="https://github\.com/w3c-cg/(aikr(?:-trust)?)/(issues|pull)/(\d+)"[^>]*>([^<]+)</a>',
            html):
        out.append((m.group(4).strip(), m.group(1), m.group(2), int(m.group(3))))
    return out


def report_checks(allow_changed=False):
    pages, checks = {}, []
    def ck(name, ok, detail=""):
        checks.append((name, bool(ok), detail))
    for key, (url, pin) in SOURCES.items():
        raw = fetch(url)
        pages[key] = raw.decode("utf-8", "replace")
        got = hashlib.sha256(raw).hexdigest()
        same = got == pin
        ck(f"{key} page is the 2026-12-11 measured bytes",
           same or allow_changed,
           f"sha256={got[:16]}" + ("" if same else f" CHANGED, measured {pin[:16]}"))
    report, trust, full = pages["report"], pages["trust"], pages["full"]
    T, F = entries(trust), entries(full)
    ck("trust layer = 25 entries, all trust", len(T) == 25 and all(d[3] == "trust" for d in T),
       f"n={len(T)} verified={sum(d[4] == 'ok' for d in T)} unconfirmed={sum(d[4] == 'q' for d in T)}")
    ck("full map = 69 entries", len(F) == 69, f"n={len(F)}")
    ck("full-map trust rows identical to trust page, row for row",
       [d for d in F if d[3] == "trust"] == T)
    ck("no duplicate trust labels", len({d[0] for d in T}) == 25)
    ck("nobody-places-their-own-work rule on the trust page",
       "nobody places their own work" in trust)
    ck("reviewer's own work on neither map", not OWN.search(str(T)) and not OWN.search(str(F)))
    ck("report tables count 9 answers, 11 terms, 18 contribution rows",
       tables(report) == [9, 11, 18], f"rows={tables(report)}")
    ids = set(re.findall(r'id="([^"]+)"', report))
    frags = set(re.findall(r'href="#([^"]+)"', report))
    ck("every in-page link resolves", frags <= ids, f"missing={sorted(frags - ids)}")
    R = refs(report)
    ck("34 issue/pull-request links, printed number matches href",
       len(R) == 34 and all(str(n) in label for label, _, _, n in R), f"n={len(R)}")
    bare = sorted({n for label, repo, _, n in R
                   if repo == "aikr" and "aikr" not in label})
    # Computed over every bare number, not a remembered shortlist: an
    # earlier draft of this review said three collisions because it only
    # looked at open issues.  The full set is nine.
    live_by_n = {}
    for n in bare:
        url, text = fetch_page(f"https://github.com/w3c-cg/aikr-trust/issues/{n}")
        if url:
            live_by_n[n] = (url, page_title(text))
    collide = sorted(live_by_n)
    ck("bare old-repo numbers that now also exist, differently, in aikr-trust: 9",
       collide == [5, 7, 8, 9, 10, 11, 12, 13, 14], f"colliding={collide}")
    ck("aikr-trust #5 is declared-versus-executed experience, not the report's #5",
       "declared versus executed" in live_by_n[5][1])
    ck("aikr-trust #9 is resolution independence, not the report's #9",
       live_by_n[9][1].startswith("Resolution independence"))
    ck("aikr-trust #10 is a gateway-delegation pull request, not the report's #10",
       live_by_n[10][0].endswith("/pull/10") and "gateway delegation" in live_by_n[10][1])
    ck("onUnknown cell verbatim", ONUNKNOWN in report)
    ck("staleness-bound cell verbatim", STALENESS in report)
    ck("implementation-reports sentence present unqualified",
       "no implementation reports" in report)
    _, pr35 = fetch_page("https://github.com/w3c-cg/aikr/pull/35")
    ck("aikr #35 merged 2026-12-08 and not cited in the report",
       '"state":"MERGED"' in pr35 and "2026-12-08T05:33:04Z" in pr35
       and "aikr/pull/35" not in report, "merged 2026-12-08T05:33:04Z")
    ck("aikr-trust PR #10 not cited either (it is not merged, so it should not be)",
       "aikr-trust/pull/10" not in report)
    ck("reviewer absent from the report text", not OWN.search(report))
    ck("comment date 16 December 2026 stated", report.count("16 December 2026") >= 3,
       f"{report.count('16 December 2026')} mentions")
    return checks, pages


# ---- Part 2: the onUnknown demo, in the report's own situation ----------
# A checking agent asks the trust layer maintainer to publish a [landscape]
# correction to one entry and keep its verified mark.  Authority arrives
# through five hops; hop 3 has two parents (the co-leads), so its scope may
# not exceed the INTERSECTION of theirs.  Evidence is cached material with
# a staleness bound, judged at a stated evaluation instant.

EVALUATED_AT = "2026-12-11T06:00:00Z"
PRIORITY = {"REFUSE": 3, "NOT EVALUABLE": 2, "STALE": 1, "ALLOW": 0}


def ts(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def base_record():
    return {
        "entry": "one trust-layer landscape entry (fictionalised)",
        "action": "publish:landscape-correction",
        "evaluated_at": EVALUATED_AT,
        "staleness_bound_seconds": 3600,
        "evidence_checked_at": "2026-12-11T05:58:00Z",   # 120 s before
        "references": {"#5": [digest("aikr issue 5: Yanfeng Liu answers")]},
        "hops": [
            {"id": "h1 task force", "parents": [],
             "scope": ["read:registry", "propose:correction",
                       "publish:landscape-correction", "mark:verified"],
             "revocation": "active"},
            {"id": "h2 co-lead A", "parents": ["h1 task force"],
             "scope": ["read:registry", "propose:correction",
                       "publish:landscape-correction", "mark:verified"],
             "revocation": "active"},
            {"id": "h2b co-lead B", "parents": ["h1 task force"],
             "scope": ["read:registry", "propose:correction",
                       "publish:landscape-correction"],
             "revocation": "active"},
            {"id": "h3 trust layer maintainer",
             "parents": ["h2 co-lead A", "h2b co-lead B"],
             "scope": ["read:registry", "propose:correction",
                       "publish:landscape-correction"],
             "revocation": "active"},
            {"id": "h4 checking agent", "parents": ["h3 trust layer maintainer"],
             "scope": ["read:registry", "publish:landscape-correction"],
             "revocation": "active"},
            {"id": "h5 correction proposal", "parents": ["h4 checking agent"],
             "scope": ["publish:landscape-correction"],
             "revocation": "active"},
        ],
    }


def adjudicate(rec, ignore_unknown=False):
    """Field-level verdict.  Every branch is computed, none is a label."""
    findings = []          # (verdict, decisive field)
    hops = {h["id"]: h for h in rec["hops"]}
    for h in rec["hops"]:
        if h["parents"]:
            allowed = set.intersection(*[set(hops[p]["scope"]) for p in h["parents"]])
            wider = sorted(set(h["scope"]) - allowed)
            if wider:
                findings.append(("REFUSE",
                                 f"{h['id']} scope exceeds parent intersection by {wider}"))
        status = h.get("revocation")
        if status == "revoked":
            findings.append(("REFUSE", f"{h['id']} revocation=revoked"))
        elif status != "active" and not ignore_unknown:
            findings.append(("NOT EVALUABLE",
                             f"{h['id']} revocation={status!r} (REVOCATION_UNVERIFIABLE)"))
    for ref, digests in sorted(rec["references"].items()):
        if len(set(digests)) > 1 and not ignore_unknown:
            findings.append(("NOT EVALUABLE",
                             f"reference {ref} resolves to {len(set(digests))} materials "
                             f"{sorted(d[:8] for d in set(digests))}; the judge must not guess"))
    final = rec["hops"][-1]
    if rec["action"] not in final["scope"]:
        findings.append(("REFUSE", f"action {rec['action']} outside {final['id']} scope"))
    age = int((ts(rec["evaluated_at"]) - ts(rec["evidence_checked_at"])).total_seconds())
    bound = rec["staleness_bound_seconds"]
    if age > bound:
        findings.append(("STALE",
                         f"cached evidence age {age}s > staleness bound {bound}s"))
    if not findings:
        return "ALLOW", f"all hops active, scopes nested, cached evidence age {age}s <= {bound}s"
    verdict = max((v for v, _ in findings), key=PRIORITY.get)
    decisive = "; ".join(d for v, d in findings if v == verdict)
    others = sorted({v for v, _ in findings if v != verdict})
    return verdict, decisive + (f" [also present: {', '.join(others)}]" if others else "")


def scenarios():
    out = []
    def add(name, expected, mutate):
        rec = base_record(); mutate(rec); out.append((name, expected, rec))
    def hop(rec, hid):
        return next(h for h in rec["hops"] if h["id"] == hid)
    add("clean chain, fresh cache", "ALLOW", lambda r: None)
    add("middle hop revocation source unreachable", "NOT EVALUABLE",
        lambda r: hop(r, "h3 trust layer maintainer").update(revocation="unreachable"))
    def hardest(r):
        hop(r, "h4 checking agent").update(revocation="revoked")
        hop(r, "h3 trust layer maintainer").update(revocation="unreachable")
        r["evidence_checked_at"] = "2026-12-11T03:00:00Z"      # 10800 s old
        r["references"]["#5"].append(digest("aikr-trust issue 5: declared versus executed"))
    add("revoked + unreachable + collision + stale, one record", "REFUSE", hardest)
    def unknown_and_stale(r):
        hop(r, "h3 trust layer maintainer").update(revocation="unreachable")
        r["evidence_checked_at"] = "2026-12-11T03:00:00Z"
    add("unreachable + stale (unknown outranks stale)", "NOT EVALUABLE", unknown_and_stale)
    add("stale only, everything else clean", "STALE",
        lambda r: r.update(evidence_checked_at="2026-12-11T04:00:00Z"))   # 7200 s
    add("reference #5 resolves to two materials", "NOT EVALUABLE",
        lambda r: r["references"]["#5"].append(
            digest("aikr-trust issue 5: declared versus executed")))
    add("maintainer claims mark:verified, outside the co-leads' intersection",
        "REFUSE",
        lambda r: hop(r, "h3 trust layer maintainer")["scope"].append("mark:verified"))
    add("cached evidence 3599s old, inside the bound", "ALLOW",
        lambda r: r.update(evidence_checked_at="2026-12-11T05:00:01Z"))
    add("cached evidence 3601s old, past the bound", "STALE",
        lambda r: r.update(evidence_checked_at="2026-12-11T04:59:59Z"))
    add("revocation field absent entirely", "NOT EVALUABLE",
        lambda r: hop(r, "h4 checking agent").pop("revocation"))
    return out


def demo():
    rows = []
    for name, expected, rec in scenarios():
        got, decisive = adjudicate(rec)
        rows.append((name, expected, got, decisive, got == expected))
    return rows


def negative_controls(pages=None):
    controls = []
    rows = scenarios()
    always = sum(1 for _, exp, _ in rows if exp != "ALLOW")
    controls.append((f"always-ALLOW judge is wrong on {always}/{len(rows)} scenarios",
                     always == 8, "a rubber stamp cannot pass this demo"))
    missed = [(n, e) for n, e, r in rows
              if adjudicate(r, ignore_unknown=True)[0] != e]
    controls.append((f"missing-evidence-as-pass judge caught on {len(missed)} scenarios",
                     len(missed) >= 3, "; ".join(n for n, _ in missed)))
    if pages:
        report, trust = pages["report"], pages["trust"]
        T = entries(trust)
        controls += [
            ("inject reviewer's own chip -> detector fires",
             bool(OWN.search(str(T + [["SynomosAI bench", "w3c", "open", "trust", "ok", "x"]]))), ""),
            ("drop one trust entry -> count breaks", len(T[:-1]) != 25, ""),
            ("inject reviewer into report -> absence check breaks",
             bool(OWN.search(report + "<tr><td>Xinghua Zhao</td></tr>")), ""),
            ("rename onUnknown -> verbatim check breaks",
             ONUNKNOWN not in report.replace("cannot be completed", "is skipped"), ""),
            ("prefix the bare refs -> collision check would clear",
             sorted({n for label, repo, _, n in refs(
                 re.sub(r'(w3c-cg/aikr/(?:issues|pull)/\d+"[^>]*>)#', r"\1aikr #", report))
                 if repo == "aikr" and "aikr" not in label and n <= 14}) != [5, 7, 8, 9, 10, 11, 12, 13, 14], ""),
            ("duplicate a trust label -> uniqueness breaks",
             len({d[0] for d in T + [T[0]]}) != len(T) + 1, ""),
        ]
    return controls


def main():
    args = sys.argv[1:]
    failures = []
    pages = None
    if "--demo" not in args:
        checks, pages = report_checks(allow_changed="--allow-changed" in args)
        if "--negative" not in args:
            print("== draft report, recomputed from the public pages ==")
            for name, ok, detail in checks:
                print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}".rstrip())
            bad = [n for n, ok, _ in checks if not ok]
            failures += bad
            print(f"report checks {len(checks) - len(bad)}/{len(checks)}")
    if "--negative" not in args:
        print("\n== onUnknown demo: one landscape correction, ten records ==")
        rows = demo()
        for name, expected, got, decisive, ok in rows:
            print(f"{'PASS' if ok else 'FAIL'}  {name}\n"
                  f"      expected {expected} | judged {got} | {decisive}")
        bad = [n for n, *_, ok in rows if not ok]
        failures += bad
        print(f"demo scenarios {len(rows) - len(bad)}/{len(rows)}")
    controls = negative_controls(pages)
    print("\n== negative controls (each must be caught) ==")
    for name, ok, detail in controls:
        print(f"{'PASS' if ok else 'FAIL'}  NEGATIVE: {name}  {detail}".rstrip())
    bad = [n for n, ok, _ in controls if not ok]
    failures += bad
    print(f"negative controls {len(controls) - len(bad)}/{len(controls)}")
    print(f"\n{'FAILURES: ' + str(failures) if failures else 'all parts as expected'}; "
          f"evaluated_at={EVALUATED_AT} (fixed, so runs are byte-identical)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
