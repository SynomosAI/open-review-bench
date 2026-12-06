"""One baseline for every requirement the briefs asked for, and a status that cannot be talked up.

The briefs arrived as ten documents over one day. Each restated things, added things, and quietly
superseded things. Nothing merged them, so "is it done" had as many answers as there were
documents, and the answer that got used was the convenient one: the commit went in, so it is done.

This file holds the merge and the rule that keeps it honest. Every numbered section of every
brief is either a requirement with an identifier, a priority, an owner and a status, or it is
listed as an exclusion with a reason. ACCEPTED is not a mood: it is only allowed when the
evidence named beside it resolves -- a file that exists, or a station that runs. A green build is
not evidence of anything and is not accepted as such.

Commands:
    python spec/master_spec.py --check     # the baseline is complete, unique and honest
    python spec/master_spec.py --render    # write MASTER_SPECIFICATION.md
    python spec/master_spec.py --freeze    # record the baseline digest
    python spec/master_spec.py --amend ID --why W --answers a.json
    python spec/master_spec.py --selftest
"""
import argparse
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SPEC = os.path.join(HERE, "master_specification.json")
BASE = os.path.join(HERE, "baseline.json")
AMD = os.path.join(HERE, "amendments.json")
SOURCES = os.path.join(HERE, "sources")
PAGE = os.path.join(ROOT, "MASTER_SPECIFICATION.md")

STATUSES = ("EXISTING", "PARTIAL", "NOT_IMPLEMENTED", "NOT_TESTED", "FAILED", "BLOCKED", "ACCEPTED")
PRIORITIES = ("P0", "P1", "P2", "P3")
HEADING = re.compile(r"^(?:[一二三四五六七八九十]+、\s*|任务\s*\d+[:：]\s*)(.+)$")
EIGHT = ("real_source", "capability_gap", "technical_plan", "implementation_cost",
         "security_impact", "maintenance_cost", "acceptance_method", "interface_impact")


def load():
    with open(SPEC, encoding="utf-8") as f:
        return json.load(f)


def headings(version):
    """The numbered section titles of one brief, in order. These are the anchors a row must name."""
    p = os.path.join(SOURCES, version + ".md")
    if not os.path.exists(p):
        return None
    out = []
    for line in open(p, encoding="utf-8"):
        m = HEADING.match(line.strip())
        if m:
            out.append(m.group(1).strip())
    return out


def stations():
    p = os.path.join(ROOT, "acceptance.py")
    if not os.path.exists(p):
        return set()
    return set(re.findall(r'station\("([^"]+)"', open(p, encoding="utf-8").read()))


def resolves(ev, st):
    if ev.startswith("station:"):
        return ev[len("station:"):] in st
    p = os.path.join(ROOT, ev)
    return os.path.exists(p) and os.path.abspath(p).startswith(ROOT)


def problems(spec=None, base=None, amd=None, st=None):
    spec = spec if spec is not None else load()
    st = stations() if st is None else st
    base = base if base is not None else (json.load(open(BASE, encoding="utf-8")) if os.path.exists(BASE) else None)
    amd = amd if amd is not None else (json.load(open(AMD, encoding="utf-8")) if os.path.exists(AMD) else {"amendments": []})
    out = []

    versions = list(spec.get("versions") or [])
    for v in versions:
        if headings(v) is None:
            out.append("the source for %s is not in the tree: spec/sources/%s.md" % (v, v))

    rows = spec.get("requirements") or []
    seen = {}
    for r in rows:
        rid = r.get("id") or ""
        if not re.fullmatch(r"ORB-REQ-\d{3}", rid):
            out.append("%r is not an identifier of the form ORB-REQ-000" % rid)
        if rid in seen:
            out.append("%s appears twice" % rid)
        seen[rid] = r
        if r.get("priority") not in PRIORITIES:
            out.append("%s has priority %r, which is not one of %s" % (rid, r.get("priority"), ", ".join(PRIORITIES)))
        if r.get("status") not in STATUSES:
            out.append("%s has status %r, which is not one of the seven" % (rid, r.get("status")))
        if not (r.get("owner") or "").strip():
            out.append("%s has no owner" % rid)
        if len((r.get("acceptance") or "").split()) < 7:
            out.append("%s has an acceptance condition too short to test" % rid)
        src = r.get("source")
        hs = headings(src) if src in versions else None
        if hs is None:
            out.append("%s names source %r, which is not one of the briefs" % (rid, src))
        elif not any(r.get("section", "") and r["section"] in h for h in hs):
            out.append("%s names a section %r that is not in %s" % (rid, r.get("section"), src))

    accepted = [r for r in rows if r.get("status") == "ACCEPTED"]
    for r in accepted:
        ev = r.get("evidence") or []
        if not ev:
            out.append("%s is ACCEPTED with no evidence" % r["id"])
        bad = [e for e in ev if not resolves(e, st)]
        for e in bad:
            out.append("%s is ACCEPTED on %r, which does not resolve" % (r["id"], e))

    # Every numbered section has to be a requirement or an exclusion. Anything else is a section
    # that was quietly dropped, which is how a ten-document brief becomes a three-document one.
    taken = {(r.get("source"), r.get("section")) for r in rows}
    for x in spec.get("exclusions") or []:
        taken.add((x.get("source"), x.get("section")))
    for v in versions:
        for h in headings(v) or []:
            if not any(src == v and sec and sec in h for src, sec in taken):
                out.append("%s section %r is neither a requirement nor an exclusion" % (v, h))

    for x in spec.get("exclusions") or []:
        if not (x.get("why") or "").strip():
            out.append("exclusion %r/%r gives no reason" % (x.get("source"), x.get("section")))

    # A requirement may not be added or upgraded to ACCEPTED without an amendment on file.
    if base:
        before = {b["id"]: b.get("status") for b in base.get("rows", [])}
        logged = {a.get("id") for a in amd.get("amendments", [])}
        for r in rows:
            if r["id"] not in before and r["id"] not in logged:
                out.append("%s is a new requirement and no amendment records the eight answers" % r["id"])
            elif r["id"] in before and before[r["id"]] != "ACCEPTED" and r.get("status") == "ACCEPTED" and r["id"] not in logged:
                out.append("%s moved to ACCEPTED and no amendment records why" % r["id"])

    for a in amd.get("amendments", []):
        missing = [k for k in EIGHT if not str(a.get(k) or "").strip()]
        if missing:
            out.append("amendment %s is missing %s" % (a.get("id"), ", ".join(missing)))
        if not (a.get("why") or "").strip():
            out.append("amendment %s gives no reason" % a.get("id"))
        if not (a.get("approved_by") or "").strip():
            out.append("amendment %s names no approver" % a.get("id"))
    return out


def rows_for_render():
    spec = load()
    return spec, spec.get("requirements") or []


def render_text():
    spec, rows = rows_for_render()
    counts = {}
    for r in rows:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    L = []
    L.append("# Master Specification")
    L.append("")
    L.append("Every numbered section of the ten briefs (v1.0 to v1.9), one row each. Generated by "
             "`python spec/master_spec.py --render` from `spec/master_specification.json`; the JSON is "
             "the source and this page is a view of it.")
    L.append("")
    L.append("A status of ACCEPTED means the acceptance condition is met by evidence that resolves -- "
             "a file in this tree or a station that runs in `acceptance.py`. It never means a commit "
             "landed or a build went green. When a section repeats an earlier one, the duplicate is "
             "merged with a trace rather than deleted.")
    L.append("")
    L.append("## Where it stands")
    L.append("")
    L.append("| status | requirements |")
    L.append("|---|---|")
    for s in STATUSES:
        L.append("| %s | %d |" % (s, counts.get(s, 0)))
    L.append("| **total** | **%d** |" % len(rows))
    L.append("")
    L.append("## By brief")
    L.append("")
    L.append("| brief | requirements | accepted |")
    L.append("|---|---|---|")
    for v in spec["versions"]:
        sub = [r for r in rows if r["source"] == v]
        L.append("| %s | %d | %d |" % (v, len(sub), sum(1 for r in sub if r["status"] == "ACCEPTED")))
    L.append("")
    L.append("## The requirements")
    L.append("")
    L.append("| id | pri | status | brief | section | acceptance | evidence |")
    L.append("|---|---|---|---|---|---|---|")
    for r in rows:
        ev = "<br>".join(r.get("evidence") or []) or "-"
        L.append("| %s | %s | %s | %s | %s | %s | %s |" % (
            r["id"], r["priority"], r["status"], r["source"], r["section"],
            r["acceptance"].replace("|", "/"), ev.replace("|", "/")))
    L.append("")
    L.append("## Exclusions")
    L.append("")
    L.append("Sections of the briefs that are not requirements, each with the reason it was left out. "
             "An exclusion needs a reason because a silent drop is indistinguishable from an oversight.")
    L.append("")
    L.append("| brief | section | reason |")
    L.append("|---|---|---|")
    for x in spec.get("exclusions") or []:
        L.append("| %s | %s | %s |" % (x["source"], x["section"], x["why"]))
    L.append("")
    L.append("## What this page does not claim")
    L.append("")
    L.append("It does not claim the accepted rows are enough: ten of seventy-eight are accepted, and the "
             "three blocked ones are blocked on people and organisations outside this repository. It does "
             "not claim a mature project; it claims a project that can say where it stands without "
             "rounding up.")
    L.append("")
    return "\n".join(L)


def selftest():
    base = load()
    st = stations() | {"a station that does not exist without being added"}
    checks = {}
    checks["the baseline as committed passes"] = problems(base, base=None, amd={"amendments": []}, st=st) == []

    def bad(mutate, needle):
        s = json.loads(json.dumps(base))
        mutate(s)
        return any(needle in p for p in problems(s, base=None, amd={"amendments": []}, st=st))

    checks["a duplicate identifier is refused"] = bad(
        lambda s: s["requirements"].append(dict(s["requirements"][0])), "appears twice")
    checks["an invented status is refused"] = bad(
        lambda s: s["requirements"][0].__setitem__("status", "DONE"), "not one of the seven")
    checks["an invented section is refused"] = bad(
        lambda s: s["requirements"][0].__setitem__("section", "a section nobody wrote"), "is not in")
    checks["accepted with no evidence is refused"] = bad(
        lambda s: s["requirements"][0].__setitem__("evidence", []), "ACCEPTED with no evidence")

    def vanished(s):
        for r in s["requirements"]:
            if r["status"] == "ACCEPTED":
                r["evidence"] = ["does/not/exist.json"]
                break
    checks["accepted on a file that is not there is refused"] = bad(vanished, "does not resolve")

    def dropped(s):
        s["requirements"] = [r for r in s["requirements"] if r["source"] != "v1.6" or r["section"] != "建立独立验证者网络"]
    checks["a dropped section is refused"] = bad(dropped, "neither a requirement nor an exclusion")

    def upgrade(s):
        for r in s["requirements"]:
            if r["status"] == "PARTIAL":
                r["status"] = "ACCEPTED"
                r["evidence"] = ["acceptance.py"]
                break
    s2 = json.loads(json.dumps(base))
    upgrade(s2)
    b = {"rows": [{"id": r["id"], "status": r["status"]} for r in base["requirements"]]}
    checks["an upgrade to accepted without an amendment is refused"] = any(
        "no amendment records why" in p for p in problems(s2, base=b, amd={"amendments": []}, st=st))

    for name, ok in checks.items():
        print("  %s %s" % ("ok  " if ok else "FAIL", name))
    print("spec self-test %d/%d" % (sum(checks.values()), len(checks)))
    return 0 if all(checks.values()) else 1


def freeze():
    spec = load()
    rows = spec.get("requirements") or []
    digest = hashlib.sha256(open(SPEC, "rb").read()).hexdigest()
    base = {"frozen_on": "2026-12-06", "count": len(rows), "sha256": digest,
            "rows": [{"id": r["id"], "status": r["status"]} for r in rows]}
    with open(BASE, "w", encoding="utf-8", newline="\n") as f:
        json.dump(base, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("froze %d requirements at %s" % (len(rows), digest[:12]))


def amend(rid, why, answers_path):
    spec = load()
    row = [r for r in (spec.get("requirements") or []) if r["id"] == rid]
    if not row:
        print("no requirement %s" % rid)
        return 1
    ans = json.load(open(answers_path, encoding="utf-8"))
    rec = {"id": rid, "why": why, "approved_by": ans.get("approved_by", "")}
    for k in EIGHT:
        rec[k] = ans.get(k, "")
    data = json.load(open(AMD, encoding="utf-8")) if os.path.exists(AMD) else {"amendments": []}
    data["amendments"].append(rec)
    with open(AMD, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("amendment recorded for %s; re-run --check, then --freeze" % rid)
    return 0


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--freeze", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--amend")
    ap.add_argument("--why")
    ap.add_argument("--answers")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if a.freeze:
        freeze()
        return 0
    if a.amend:
        if not (a.why and a.answers):
            print("--amend needs --why and --answers")
            return 2
        return amend(a.amend, a.why, a.answers)
    if a.render:
        with open(PAGE, "w", encoding="utf-8", newline="\n") as f:
            f.write(render_text())
        spec = load()
        rows = spec.get("requirements") or []
        counts = {}
        for r in rows:
            counts[r["status"]] = counts.get(r["status"], 0) + 1
        print("rendered MASTER_SPECIFICATION.md from %d requirements: %s" % (
            len(rows), ", ".join("%s %d" % (k, counts[k]) for k in STATUSES if k in counts)))
        return 0
    ps = problems()
    for p in ps:
        print("  BROKEN " + p)
    spec = load()
    rows = spec.get("requirements") or []
    print("%d requirements over %d briefs; %d accepted; %d problem(s)" % (
        len(rows), len(spec.get("versions") or []),
        sum(1 for r in rows if r["status"] == "ACCEPTED"), len(ps)))
    return 0 if not ps else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))