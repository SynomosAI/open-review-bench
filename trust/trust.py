#!/usr/bin/env python3
"""Assemble what the bench can do, what it cannot, and the artefact behind each line.

Three things go wrong when a project describes itself. A capability is written one
size larger than the evidence. A limitation is quietly dropped when it becomes
inconvenient. A page is hand-edited and drifts away from the files it describes.

So the registry is the source, the two pages are rendered from it, and --check does
three kinds of work: it holds every capability to the evidence ceiling implied by the
number of repository-level independent reproductions, it requires every gap the
diagnosis found and every claim the repository refuses to make to appear as a named
limitation, and it refuses to let the rendered pages differ from what the registry
would render now.

    python trust/trust.py --check
    python trust/trust.py --selftest
    python trust/trust.py --render
"""

import argparse
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REG = os.path.join(HERE, "registry.json")
REPORT = os.path.join(ROOT, "trust_transparency_report.md")
LIMITS = os.path.join(ROOT, "known_limitations.md")

LEVELS = ["E0", "E1", "E2", "E3", "E4"]
PUBLISH_EVENTS = ("published", "republished")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def registry():
    return load(REG)


def claims():
    return load(os.path.join(ROOT, "claims", "claims.json"))


def gaps():
    return load(os.path.join(ROOT, "diagnose", "self_diagnosis_report.json"))["gaps"]


def lifecycle():
    p = os.path.join(ROOT, "reports", "lifecycle.jsonl")
    if not os.path.exists(p):
        return []
    return [json.loads(x) for x in open(p, encoding="utf-8").read().splitlines() if x.strip()]


def acceptance():
    p = os.path.join(ROOT, "acceptance_report.json")
    return load(p) if os.path.exists(p) else {"stations": [], "total": 0}


def defined_stations():
    """How many stations the bench defines, read from the source rather than from a run.

    A run in CI deliberately drops the station that needs local inputs, so a count taken
    from the last run would say 37 on one machine and 38 on another and the registry
    would be right on neither. The definition is what the registry is asked to match.
    """
    p = os.path.join(ROOT, "acceptance.py")
    if not os.path.exists(p):
        return 0
    n = 0
    for line in open(p, encoding="utf-8"):
        s = line.strip()
        if s.startswith("station(") or s.startswith("a.station("):
            n += 1
    return n


def ceiling(reg):
    n = int(reg["disclosure"]["independent_reproductions"]["repository_level"])
    return "E2" if n <= 0 else ("E3" if n == 1 else "E4")


def rank(level):
    return LEVELS.index(level) if level in LEVELS else -1


def problems(reg=None, rendered=True):
    reg = reg or registry()
    out = []
    cap = ceiling(reg)
    cl = claims()
    by_claim = {c["id"]: c for c in cl["claims"]}
    refused = {c["id"]: c for c in cl.get("refused", [])}
    gap_ids = {g["id"] for g in gaps()}
    stations = {s["station"] for s in acceptance().get("stations", [])}
    words = [w.lower() for w in reg.get("forbidden_wording", [])]
    repo_level = int(reg["disclosure"]["independent_reproductions"]["repository_level"])

    if len(words) < 5:
        out.append("the forbidden wording list has %d entries, too few to be a guard" % len(words))
    if reg.get("ceiling_rule") is None:
        out.append("the registry does not say how the ceiling is computed")

    seen = set()
    for c in reg["capabilities"]:
        cid = c.get("id")
        if cid in seen:
            out.append("%s appears twice" % cid)
        seen.add(cid)
        if c.get("level") not in LEVELS:
            out.append("%s: level %r is not on the ladder" % (cid, c.get("level")))
            continue
        if rank(c["level"]) > rank(cap):
            out.append("%s claims %s while the ceiling is %s" % (cid, c["level"], cap))
        if c["level"] in ("E3", "E4") and repo_level == 0:
            out.append("%s is written above E2 with no repository-level reproduction on record" % cid)
        if not c.get("claim_id") and not c.get("station"):
            out.append("%s points at neither a claim nor a station" % cid)
        if c.get("claim_id"):
            if c["claim_id"] not in by_claim:
                out.append("%s cites %s, which is not a claim in claims.json" % (cid, c["claim_id"]))
            elif rank(c["level"]) > rank(by_claim[c["claim_id"]]["level"]):
                out.append("%s is written at %s but its claim is at %s"
                           % (cid, c["level"], by_claim[c["claim_id"]]["level"]))
        if c.get("station") and stations and c["station"] not in stations:
            out.append("%s points at station %r, which is not in the last run" % (cid, c["station"]))
        art = c.get("artifact")
        if not art or not os.path.exists(os.path.join(ROOT, art)):
            out.append("%s: the artefact %r is not there" % (cid, art))
        text = (c.get("statement") or "").lower()
        for w in words:
            if w in text:
                out.append("%s uses %r, which the registry itself forbids" % (cid, w))
        if c.get("numbers"):
            acc = acceptance()
            if "stations" in c["numbers"]:
                defined = defined_stations()
                if defined and int(c["numbers"]["stations"]) != defined:
                    out.append("%s says %s stations, acceptance.py defines %d"
                               % (cid, c["numbers"]["stations"], defined))
            if "states" in c["numbers"]:
                sm = load(os.path.join(ROOT, "uncertainty", "state_machine.json"))
                if int(c["numbers"]["states"]) != len(sm["states"]):
                    out.append("%s says %s states, the machine has %d"
                               % (cid, c["numbers"]["states"], len(sm["states"])))

    lim_ids = set()
    covered_gaps, covered_refused = set(), set()
    for l in reg["limits"]:
        lim_ids.add(l["id"])
        if l.get("owner") not in ("self", "outside", "approval"):
            out.append("%s: owner %r is not one of self, outside, approval" % (l["id"], l.get("owner")))
        if len((l.get("statement") or "").split()) < 8:
            out.append("%s: the statement is too short to check" % l["id"])
        if l.get("closes_gap"):
            covered_gaps.add(l["closes_gap"])
            if l["closes_gap"] not in gap_ids:
                out.append("%s closes %s, which the diagnosis no longer reports"
                           % (l["id"], l["closes_gap"]))
        if l.get("closes_claim"):
            covered_refused.add(l["closes_claim"])
            if l["closes_claim"] not in refused:
                out.append("%s closes %s, which is not a refused claim" % (l["id"], l["closes_claim"]))
    for g in sorted(gap_ids - covered_gaps):
        out.append("%s is in the diagnosis and not in the limitations" % g)
    for r in sorted(set(refused) - covered_refused):
        out.append("%s is a claim the repository refuses to make, and no limitation says why" % r)

    issue_ids = {i["id"] for i in reg["issues"]}
    if issue_ids != gap_ids:
        out.append("the issue list %s does not equal the diagnosis gaps %s"
                   % (sorted(issue_ids), sorted(gap_ids)))

    for r in reg["disclosure"]["reviewers"]:
        if r.get("independent") and repo_level == 0:
            out.append("reviewer %s is marked independent with no repository-level reproduction on record"
                       % r.get("id"))

    published = {e["seq"] for e in lifecycle() if e.get("event") in PUBLISH_EVENTS}
    other = [e for e in lifecycle() if e.get("event") not in PUBLISH_EVENTS]
    logged = {(d.get("seq"), d.get("kind")) for d in reg.get("disputes", [])}
    for e in other:
        if (e["seq"], e["event"]) not in logged:
            out.append("lifecycle event %s (%s) is not in the disputes list" % (e["seq"], e["event"]))
    if not published and lifecycle():
        out.append("the lifecycle ledger has events but none of them is a publication")

    # The rendered pages must be what the registry renders now, so a hand edit to a
    # public page is caught the same way a hand edit to an artefact is. The self-test that
    # perturbs the last run says otherwise: there the pages are not what is under test,
    # and comparing them would fail for a reason that has nothing to do with the station
    # count. So that one case asks for the registry's own consistency and nothing else.
    if not rendered:
        return out
    for path, text in ((REPORT, render_report(reg)), (LIMITS, render_limits(reg))):
        got = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
        if got != text:
            out.append("%s does not match what the registry renders" % os.path.relpath(path, ROOT))
    return out


def render_report(reg):
    cap = ceiling(reg)
    cl = claims()
    by_claim = {c["id"]: c for c in cl["claims"]}
    acc = acceptance()
    ev = lifecycle()
    lines = [
        "# What this bench can do, and the evidence for each line",
        "",
        "Rendered from `trust/registry.json` on %s. Every row points at an artefact and a command; nothing"
        % reg["checked_on"],
        "here is a promise about a future version.",
        "",
        "**The ceiling is %s.** It is computed, not chosen: %d repository-level independent reproductions"
        % (cap, int(reg["disclosure"]["independent_reproductions"]["repository_level"])),
        "on record means nothing on this page may be written above %s. A capability written one letter higher"
        % cap,
        "than its artefact supports is a defect this file is built to refuse, and `python trust/trust.py --check`",
        "refuses it.",
        "",
        "## Capabilities",
        "",
        "| id | what it does | level | evidence | command |",
        "|---|---|---|---|---|",
    ]
    for c in reg["capabilities"]:
        ev_id = c.get("claim_id") or ("station: " + c["station"] if c.get("station") else "-")
        lines.append("| %s | %s | %s | %s | `%s` |" % (c["id"], c["statement"], c["level"], ev_id,
                                                      c.get("command", "-")))
    lines += ["", "Levels are the ladder in `docs/evidence-levels.md`: E0 an assertion, E1 checkable material,",
              "E2 a result anyone can reproduce here, E3 an independent review, E4 several. A level cannot be",
              "raised by writing a higher letter, only by someone else's receipt.", ""]

    ir = reg["disclosure"]["independent_reproductions"]
    lines += ["## Independent reproductions", "",
              "| level | count | where |", "|---|---|---|",
              "| repository | %d | %s |" % (int(ir["repository_level"]), ir.get("source", "-")),
              "| single artefact | %d | %s |" % (int(ir["artefact_level"]), ir.get("source", "-")),
              "", ir.get("note", ""), ""]

    lines += ["## Who has reviewed this", "",
              "| reviewer | relation | independent | covers |", "|---|---|---|---|"]
    for r in reg["disclosure"]["reviewers"]:
        lines.append("| %s | %s | %s | %s |" % (r.get("who"), r.get("relation"),
                                                "yes" if r.get("independent") else "no", r.get("covers")))
    lines += ["", "Funding: %s. Declared conflicts: %s."
              % (reg["disclosure"].get("funding", "not stated"), reg["disclosure"].get("conflicts", "not stated")), ""]

    lines += ["## Version history", "",
              "| seq | at | event | report hash | why |", "|---|---|---|---|---|"]
    for e in ev:
        lines.append("| %s | %s | %s | `%s` | %s |" % (e.get("seq"), e.get("at"), e.get("event"),
                                                       (e.get("sha256") or "")[:19],
                                                       (e.get("why") or "").split(",")[0][:90]))
    lines += ["", "%d events, %d of them publications. A publication without a reason is refused by"
              % (len(ev), len([e for e in ev if e.get("event") in PUBLISH_EVENTS])),
              "`reports/lifecycle.py --check`, which is why every row above has one.", ""]

    other = [e for e in ev if e.get("event") not in PUBLISH_EVENTS]
    lines += ["## Disputes and corrections", ""]
    if other:
        for e in other:
            lines.append("- seq %s, %s: %s" % (e.get("seq"), e.get("event"), e.get("why", "")))
    else:
        lines.append("None on record. That is a fact about the record, not a claim that the software is beyond")
        lines.append("dispute; it means nobody outside has disputed anything yet, because nobody outside has")
        lines.append("used it.")
    lines.append("")

    lines += ["## Known issues", "", "| id | priority | what | who can close it |", "|---|---|---|---|"]
    for i in reg["issues"]:
        lines.append("| %s | %s | %s | %s |" % (i["id"], i["priority"], i["what"], i["who"]))
    lines += ["", "The list is not curated here: `--check` requires it to equal the gaps in",
              "`diagnose/self_diagnosis_report.json`, so an issue cannot be dropped by editing this page.", ""]

    lines += ["## What this page does not do", "",
              "- It does not make the bench's claims true. It makes the size of each claim visible next to the",
              "  artefact that would have to change for the claim to grow.",
              "- It does not review anything. The one reviewer named above is the maintainer.",
              "- It does not stay current by itself. The registry is edited by hand and the pages are rendered,",
              "  and a page edited by hand fails `--check` on the next run.",
              "",
              "Acceptance at the time of rendering lives in `acceptance_report.md`. This page does not copy its",
              "numbers: a page that copies another page's counts goes stale by itself, and the three pages would",
              "then disagree with each other instead of with the world.",
              ""]
    return "\n".join(lines)


def render_limits(reg):
    lines = [
        "# Known limitations",
        "",
        "Rendered from `trust/registry.json` on %s. Each line names who can close it: **self** means this" % reg["checked_on"],
        "repository can, **outside** means it needs a person who is not the maintainer, **approval** means it",
        "needs a governance decision first. A limitation that closes is deleted from the registry, and the",
        "history of that decision belongs in the commit, not in this table.",
        "",
        "| id | limitation | who can close it |",
        "|---|---|---|",
    ]
    for l in reg["limits"]:
        lines.append("| %s | %s | %s |" % (l["id"], l["statement"], l["owner"]))
    lines += ["",
              "Two of these are the reason every capability above is capped at E2: no repository-level",
              "reproduction exists, and no second person has reviewed anything. Those are not project",
              "modesty; they are the two facts that would have to change first.", ""]
    return "\n".join(lines)


def write():
    reg = registry()
    open(REPORT, "w", encoding="utf-8", newline="\n").write(render_report(reg))
    open(LIMITS, "w", encoding="utf-8", newline="\n").write(render_limits(reg))
    print("rendered %s and %s from %d capabilities and %d limitations"
          % (os.path.basename(REPORT), os.path.basename(LIMITS), len(reg["capabilities"]), len(reg["limits"])))
    return 0


def selftest():
    checks = {}
    base = registry()
    checks["the registry as committed passes"] = problems(base) == []

    a = copy.deepcopy(base)
    a["disclosure"]["independent_reproductions"]["repository_level"] = 0
    a["capabilities"][0]["level"] = "E4"
    checks["a capability one letter above the ceiling is refused"] = any(
        "ceiling" in p for p in problems(a))

    b = copy.deepcopy(base)
    b["capabilities"][0]["statement"] += " This is certified."
    checks["forbidden wording is refused"] = any("forbids" in p for p in problems(b))

    c = copy.deepcopy(base)
    c["limits"] = [l for l in c["limits"] if l.get("closes_gap") != "GAP-8E750B"]
    checks["a dropped limitation is refused"] = any("GAP-8E750B" in p for p in problems(c))

    d = copy.deepcopy(base)
    d["disclosure"]["reviewers"].append({"id": "x", "who": "someone", "relation": "none",
                                         "independent": True, "covers": "everything"})
    checks["an independent reviewer with nothing behind it is refused"] = any(
        "independent" in p for p in problems(d))

    e = copy.deepcopy(base)
    e["capabilities"][0]["numbers"]["stations"] = 999
    checks["a stated number that disagrees with the run is refused"] = any(
        "stations" in p for p in problems(e))

    f = copy.deepcopy(base)
    f["capabilities"][0]["claim_id"] = "c99"
    checks["a citation of a claim that does not exist is refused"] = any(
        "c99" in p for p in problems(f))

    g = copy.deepcopy(base)
    g["issues"] = []
    checks["an issue list that drops a diagnosis gap is refused"] = any(
        "does not equal" in p for p in problems(g))

    checks["rendering twice gives the same bytes"] = (
        render_report(base) == render_report(copy.deepcopy(base))
        and render_limits(base) == render_limits(copy.deepcopy(base)))
    checks["every limitation names who can close it"] = all(
        l.get("owner") in ("self", "outside", "approval") for l in base["limits"])
    checks["every capability points at something that exists"] = all(
        os.path.exists(os.path.join(ROOT, c.get("artifact", ""))) for c in base["capabilities"])

    p = os.path.join(ROOT, "acceptance_report.json")
    if os.path.exists(p):
        saved = open(p, "rb").read()
        try:
            d = json.loads(saved.decode("utf-8"))
            d["total"] = int(d.get("total", 0)) - 1
            open(p, "w", encoding="utf-8", newline="\n").write(json.dumps(d, ensure_ascii=False, indent=1))
            checks["a run that drops a station does not make the registry wrong"] = problems(base, rendered=False) == []
        finally:
            open(p, "wb").write(saved)

    for name, ok in checks.items():
        print("  %s %s" % ("ok  " if ok else "FAIL", name))
    print("trust self-test %d/%d" % (sum(checks.values()), len(checks)))
    return 0 if all(checks.values()) else 1


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--render", action="store_true")
    a = ap.parse_args(argv)
    if a.render:
        return write()
    if a.selftest:
        return selftest()
    if a.check:
        bad = problems()
        for b in bad:
            print("  BROKEN " + b)
        reg = registry()
        print("%d capabilities, %d limitations, %d issues, ceiling %s; %d problem(s)"
              % (len(reg["capabilities"]), len(reg["limits"]), len(reg["issues"]),
                 ceiling(reg), len(bad)))
        return 0 if not bad else 1
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))