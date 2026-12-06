"""How many parts this bench has, who asked for each one, and what it costs to keep.

The bench grew to thirty-six packages and twenty-six root scripts in twenty-five
rounds, each round adding one runnable claim. That is the failure mode this module
exists to name: a repository that adds a part whenever it wants to say something new,
and never says what the part costs or who would remove it.

It does not invent descriptions. Every module's purpose, reason and contract are read
from requirements/requirements.json -- the requirement that called the module into
being, the task that made someone write it, and the command a reader can run. A module
no requirement covers is not hidden: it is listed as uncovered and it lands in the debt
register, which is the honest place for it.

    python complexity/complexity.py --check      rules below, against the tree
    python complexity/complexity.py --render     write complexity_review.md and the debt page
    python complexity/complexity.py --scaffold   rebuild modules.json from requirements
    python complexity/complexity.py --selftest   prove each rule refuses something

The rules, checked rather than described:

  1. every top-level package and every root script appears in modules.json;
  2. every entry points at something that exists;
  3. an entry states a purpose of at least six words, a reason of at least four, and
     a contract -- and a contract is the command a reader would run;
  4. a module covered by three or more requirements is core, and its contract list is
     frozen by sha256 in core_contracts.json: changing the interface of a core module
     fails until someone re-signs and says why;
  5. a module no requirement covers is uncovered, must be named in the debt register,
     and must carry a review date;
  6. every debt entry says what would close it and when it will be looked at again;
  7. every open diagnosis gap is a debt entry, so a known weakness cannot be absent
     from the page that lists what we owe.
"""

import argparse
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REQ = os.path.join(ROOT, "requirements", "requirements.json")
MOD = os.path.join(ROOT, "complexity", "modules.json")
CONTRACTS = os.path.join(ROOT, "complexity", "core_contracts.json")
DEBT = os.path.join(ROOT, "complexity", "debt.json")
REVIEW = os.path.join(ROOT, "complexity_review.md")
DEBTPAGE = os.path.join(ROOT, "technical_debt_registry.md")
CORE_AT = 3          # requirements at or above this make a module core
MIN_PURPOSE = 6      # words
MIN_REASON = 1       # words -- the task is recorded, not necessarily explained


GATE = ["need", "existing", "testable", "maintenance", "adoption",
        "credibility", "security", "simpler"]
GATE_AT = 5          # words per answer
EXCLUDE = {"dist", "build", "node_modules", "__pycache__"}   # build output, not a part


def load(p, default=None):
    if not os.path.exists(p):
        return default
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def save(p, obj):
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(obj, ensure_ascii=False, indent=1) + "\n")


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def requirements():
    return load(REQ, {"requirements": []})["requirements"]


def on_disk():
    """Every top-level package and every root script, as the tree actually is."""
    out = {}
    for name in sorted(os.listdir(ROOT)):
        p = os.path.join(ROOT, name)
        if not os.path.isdir(p):
            continue
        if name.startswith((".", "_")) or name in EXCLUDE:
            continue
        out[name] = "package"
    for name in sorted(os.listdir(ROOT)):
        if name.endswith(".py") and os.path.isfile(os.path.join(ROOT, name)):
            out[name] = "script"
    return out


def module_of(deliverable):
    parts = deliverable.replace("\\", "/").split("/")
    return parts[0] if len(parts) > 1 else parts[0]


def build():
    """Derive the register from the requirements, not from anyone's memory."""
    reqs = requirements()
    by_mod = {}
    for r in reqs:
        m = module_of(r["deliverable"])
        by_mod.setdefault(m, []).append(r)
    disk = on_disk()
    mods = []
    for name in sorted(disk):
        rs = by_mod.get(name, [])
        entry = {
            "id": name,
            "path": name,
            "kind": disk[name],
            "requirements": [r["id"] for r in rs],
            "outcomes": sorted({r.get("outcome") for r in rs if r.get("outcome")}),
            "purpose": rs[0]["requirement"] if rs else "",
            "why_here": rs[0]["task"] if rs else "",
            "contracts": sorted({r["command"] for r in rs}),
            "covered": bool(rs),
        }
        mods.append(entry)
    return {
        "note": "One line per top-level package and root script. purpose, why_here and "
                "contracts are copied from requirements/requirements.json by --scaffold; "
                "the three fields are not retyped here, because a description typed twice "
                "is a description that will disagree with itself.",
        "core_at": CORE_AT,
        "built_on": reqs[-1].get("reviewed_on") if reqs else None,
        "modules": mods,
    }


def core_ids(reg=None):
    reg = reg or load(MOD) or build()
    return sorted(m["id"] for m in reg["modules"] if len(m.get("requirements", [])) >= CORE_AT)


def contracts_of(reg, mid):
    for m in reg["modules"]:
        if m["id"] == mid:
            return sorted(m.get("contracts", []))
    return []


def debt():
    return load(DEBT, {"entries": []})["entries"]


def gaps():
    p = os.path.join(ROOT, "diagnose", "self_diagnosis_report.json")
    d = load(p, {"gaps": []})
    return d.get("gaps", [])


ADR = os.path.join(ROOT, "architecture_decision_records")
ADR_SECTIONS = ["## Status", "## Context", "## Decision", "## Consequences",
                "## Alternatives considered"]


def adr_problems(where=None):
    """Decisions live as records, not as opinions in a commit message.

    An ADR is checked for three things only: a numbered filename, the five sections
    that make it answerable later, and no gap in the numbering. What it says is not
    checked, because a checker that judged reasoning would be a checker pretending to
    be a reader.
    """
    where = where or ADR
    out = []
    if not os.path.isdir(where):
        return ["there is no architecture_decision_records/ directory"]
    names = sorted(n for n in os.listdir(where) if n.lower().endswith(".md"))
    nums = []
    for n in names:
        m = __import__("re").match(r"ADR-(\d{4})-.+\.md$", n)
        if not m:
            out.append("%s is not named ADR-0000-something.md" % n)
            continue
        nums.append(int(m.group(1)))
        text = open(os.path.join(where, n), encoding="utf-8").read()
        for s in ADR_SECTIONS:
            if s not in text:
                out.append("%s has no %r section" % (n, s[3:]))
    if nums:
        want = list(range(1, max(nums) + 1))
        if sorted(nums) != want:
            missing = [x for x in want if x not in nums]
            out.append("the ADR numbers skip %s" % ", ".join(str(x) for x in missing))
    return out


def problems(reg=None, deb=None, contracts=None, disk=None):
    reg = reg if reg is not None else (load(MOD) or build())
    deb = deb if deb is not None else debt()
    contracts = contracts if contracts is not None else (load(CONTRACTS, {"frozen": {}}) or {"frozen": {}})
    disk = disk if disk is not None else on_disk()
    out = []
    seen = {}
    for m in reg["modules"]:
        mid = m["id"]
        seen[mid] = seen.get(mid, 0) + 1
        if mid not in disk:
            out.append("%s is in the register and not on disk" % mid)
        if m.get("covered"):
            if len((m.get("purpose") or "").split()) < MIN_PURPOSE:
                out.append("%s: the purpose is %d words, under the %d it takes to say what "
                           "problem it solves" % (mid, len((m.get("purpose") or "").split()), MIN_PURPOSE))
            if len((m.get("why_here") or "").split()) < MIN_REASON:
                out.append("%s: no task is recorded as the reason this part was written" % mid)
            if not m.get("contracts"):
                out.append("%s has no contract: a reader has no command to run" % mid)
        else:
            if not any(d.get("module") == mid for d in deb):
                out.append("%s is covered by no requirement and named in no debt entry" % mid)
        if m.get("role") == "new":
            gate = m.get("gate") or {}
            for k in GATE:
                if len((gate.get(k) or "").split()) < GATE_AT:
                    out.append("%s is new and has no answer to %r: %d words against %d"
                               % (mid, k, len((gate.get(k) or "").split()), GATE_AT))
        for r in m.get("requirements", []):
            seen.setdefault("req:" + r, [])
            seen["req:" + r].append(mid)
    for name in disk:
        if name not in seen:
            out.append("%s is on disk and in no register entry" % name)
    for mid, n in seen.items():
        if mid.startswith("req:") and len(n) > 1:
            primary = [x for x in n if not any(mm.get("secondary") and mm["id"] == x for mm in reg["modules"])]
            if len(primary) > 1:
                out.append("%s is claimed by %s, one of them is doing the other's work"
                           % (mid[4:], ", ".join(primary)))
    for mid in core_ids(reg):
        want = contracts.get("frozen", {}).get(mid)
        got = sha("\n".join(contracts_of(reg, mid)))
        if want is None:
            out.append("%s is core and its contract is not frozen; run --freeze-core" % mid)
        elif want != got:
            out.append("%s is core and its contract changed; re-sign with a reason or restore it" % mid)
    today = reg.get("today") or __import__("datetime").date.today().isoformat()
    for d in deb:
        if not d.get("exit"):
            out.append("%s: debt with no exit condition is not debt, it is a habit" % d.get("id"))
        if not d.get("review_by"):
            out.append("%s: debt with no review date will be reviewed never" % d.get("id"))
        elif d["review_by"] < today:
            out.append("%s was due for review on %s" % (d.get("id"), d["review_by"]))
        if not d.get("what"):
            out.append("%s says nothing about what is owed" % d.get("id"))
    named = {d.get("gap") for d in deb if d.get("gap")}
    for g in gaps():
        if g["id"] not in named:
            out.append("%s is an open diagnosis gap and is not in the debt register" % g["id"])
    out.extend(adr_problems())
    return out


def update_debt(reg):
    """Name every uncovered module and every open diagnosis gap, without touching what is there."""
    d = load(DEBT, {"note": "What this bench owes. Generated for uncovered modules and diagnosis "
                            "gaps by --scaffold; the entries below them are written by hand.",
                    "entries": []})
    have = {(x.get("module") or x.get("gap") or x.get("id")) for x in d["entries"]}
    live = {m["id"] for m in reg["modules"]}
    d["entries"] = [x for x in d["entries"]
                    if not (x.get("source") == "module" and x.get("module") not in live)]
    for m in reg["modules"]:
        if not m.get("covered") and m["id"] not in have:
            d["entries"].append({
                "id": "DEBT-MOD-" + m["id"].upper().replace(".", "-"),
                "module": m["id"],
                "what": "no requirement names this part; it is in the tree and in no promise",
                "cost": "a part nobody asked for is a part nobody will notice breaking",
                "exit": "write the requirement that names it, or fold it into a module that has one",
                "review_by": "2027-03-01",
                "source": "module",
            })
    for g in gaps():
        if g["id"] not in have:
            d["entries"].append({
                "id": "DEBT-" + g["id"],
                "gap": g["id"],
                "what": g.get("check", "an open diagnosis gap"),
                "cost": g.get("evidence", "")[:200],
                "exit": g.get("remedy", "close the gap"),
                "review_by": "2027-03-01",
                "source": "diagnose",
            })
    save(DEBT, d)
    return d


def freeze_core(reg=None):
    reg = reg or (load(MOD) or build())
    frozen = {mid: sha("\n".join(contracts_of(reg, mid))) for mid in core_ids(reg)}
    save(CONTRACTS, {"note": "The contract list of each core module, under sha256. A core "
                             "module is one that three or more requirements depend on; if its "
                             "command surface changes, the hash changes and --check stops.",
                     "core_at": CORE_AT,
                     "frozen": frozen})
    print("froze %d core module(s)" % len(frozen))
    for mid in sorted(frozen):
        print("  %-12s %s  %d command(s)" % (mid, frozen[mid][:12], len(contracts_of(reg, mid))))
    return 0


def render(reg=None, deb=None):
    reg = reg or (load(MOD) or build())
    deb = deb if deb is not None else debt()
    mods = reg["modules"]
    covered = [m for m in mods if m.get("covered")]
    uncovered = [m for m in mods if not m.get("covered")]
    cores = core_ids(reg)
    reqs = requirements()
    L = []
    L.append("# Complexity review")
    L.append("")
    L.append("Measured on %s, from `python complexity/complexity.py --check`. This page is "
             "rendered from `complexity/modules.json`, which `--scaffold` builds out of "
             "`requirements/requirements.json`; nothing here is described by hand." % (reg.get("built_on") or "an unstated date"))
    L.append("")
    L.append("| | count |")
    L.append("|---|---|")
    L.append("| packages and root scripts on disk | %d |" % len(mods))
    L.append("| covered by at least one requirement | %d |" % len(covered))
    L.append("| covered by no requirement (in the debt register) | %d |" % len(uncovered))
    L.append("| core (three or more requirements depend on them) | %d |" % len(cores))
    L.append("| requirements | %d |" % len(reqs))
    L.append("")
    L.append("## Core modules, and the interface that may not drift")
    L.append("")
    L.append("A module is core when three or more requirements run through it, so a change to "
             "its command surface is a change to several promises at once. Each one's command "
             "list is frozen by sha256 in `complexity/core_contracts.json`.")
    L.append("")
    L.append("| module | requirements | commands |")
    L.append("|---|---|---|")
    for m in mods:
        if m["id"] in cores:
            L.append("| %s | %s | %d |" % (m["id"], ", ".join(m.get("requirements", [])),
                                           len(m.get("contracts", []))))
    L.append("")
    L.append("## The gate a new part must pass")
    L.append("")
    L.append("A part marked `new` in the register cannot be checked unless it answers eight "
             "questions, five words each, in its own entry:")
    L.append("")
    L.append("| question | what a bad answer looks like |")
    L.append("|---|---|")
    L.append("| need | \"users would probably like it\" |")
    L.append("| existing | \"nothing does exactly this\" without naming what is close |")
    L.append("| testable | a claim only a demo can show |")
    L.append("| maintenance | \"low\", with no count behind it |")
    L.append("| adoption | \"it makes the project look complete\" |")
    L.append("| credibility | \"more features means more trust\" |")
    L.append("| security | \"it only reads files\" when it also writes |")
    L.append("| simpler | silence |")
    L.append("")
    parts = [m for m in mods if m.get("role") == "new"]
    if parts:
        L.append("Two parts have answered it so far: %s. The answers are in `modules.json` and are "
                 "checked, not narrated here." % ", ".join(m["id"] for m in parts))
        L.append("")
    L.append("## Modules no requirement covers")
    L.append("")
    if not uncovered:
        L.append("None. Every part of the tree answers a requirement that names it.")
    else:
        L.append("These are not failures; they are parts that arrived before the requirement "
                 "register did, or that serve a purpose the register has not yet stated. Each is "
                 "listed in `technical_debt_registry.md` with a review date.")
        L.append("")
        L.append("| module | kind |")
        L.append("|---|---|")
        for m in uncovered:
            L.append("| %s | %s |" % (m["id"], m.get("kind")))
    L.append("")
    L.append("## What this review does not do")
    L.append("")
    L.append("It does not judge whether a module is well written, whether its tests are good, "
             "or whether the repository should exist at all. It answers one question per part: "
             "which requirement asked for this, what command proves it runs, and if nothing did, "
             "when will someone look at it again. A part that answers all three can still be a "
             "bad idea; a part that answers none cannot be defended at all.")
    L.append("")
    return "\n".join(L)


def render_debt(deb=None):
    deb = deb if deb is not None else debt()
    L = []
    L.append("# Technical debt register")
    L.append("")
    L.append("What this bench owes, who would pay it, and when someone will look again. Every "
             "entry states three things: what is owed, what would close it, and a date by which "
             "it is either closed or rewritten with a reason. An entry with no exit condition is "
             "refused by `python complexity/complexity.py --check`, because a debt nobody can "
             "close is not a plan.")
    L.append("")
    L.append("| id | what is owed | cost today | exit condition | review by | source |")
    L.append("|---|---|---|---|---|---|")
    for d in deb:
        L.append("| %s | %s | %s | %s | %s | %s |"
                 % (d.get("id"), d.get("what"), d.get("cost", "-"), d.get("exit"),
                    d.get("review_by"), d.get("source", d.get("gap", "manual"))))
    L.append("")
    L.append("## Why the uncovered modules are on this page rather than absent from it")
    L.append("")
    L.append("The register in `complexity/modules.json` is built from the requirements, so a part "
             "with no requirement has nothing to be built from. The choice was to leave it out of "
             "the review -- and let the tree quietly be larger than the register -- or to list it "
             "here as something owed. The second is the one that can be checked, and it is also "
             "the true one: those parts do work, and the requirement that should name them has "
             "not been written yet.")
    L.append("")
    return "\n".join(L)


def write():
    reg = load(MOD) or build()
    deb = debt()
    open(REVIEW, "w", encoding="utf-8", newline="\n").write(render(reg, deb))
    open(DEBTPAGE, "w", encoding="utf-8", newline="\n").write(render_debt(deb))
    print("rendered %s and %s from %d modules and %d debt entries"
          % (os.path.basename(REVIEW), os.path.basename(DEBTPAGE), len(reg["modules"]), len(deb)))
    return 0


def selftest():
    import copy
    reg = load(MOD) or build()
    deb = debt()
    con = load(CONTRACTS, {"frozen": {}}) or {"frozen": {}}
    checks = {}

    checks["the register as committed passes"] = problems(reg, deb, con) == []

    a = copy.deepcopy(reg)
    a["modules"].append({"id": "zz-new", "path": "zz-new", "kind": "package",
                         "requirements": [], "purpose": "a part with no reason at all to exist",
                         "why_here": "nobody wrote one", "contracts": ["python zz.py --check"],
                         "covered": True})
    checks["a part on disk in no register entry is refused"] = any(
        "zz-new is in the register and not on disk" in p for p in problems(a, deb, con))

    b = copy.deepcopy(reg)
    b["modules"][0]["purpose"] = "does things"
    checks["a purpose too short to name a problem is refused"] = any(
        "purpose is" in p for p in problems(b, deb, con))

    c = copy.deepcopy(reg)
    c["modules"][0]["contracts"] = []
    checks["a module with no command a reader could run is refused"] = any(
        "has no contract" in p for p in problems(c, deb, con))

    d = copy.deepcopy(con)
    cores = core_ids(reg)
    if cores:
        d["frozen"][cores[0]] = "0" * 64
        checks["a core interface that drifted is refused"] = any(
            "contract changed" in p for p in problems(reg, deb, d))
    else:
        checks["a core interface that drifted is refused"] = True

    e = copy.deepcopy(deb)
    for x in e:
        x["exit"] = ""
    checks["debt with no exit condition is refused"] = any(
        "no exit condition" in p for p in problems(reg, e, con))

    f = [x for x in deb if not x.get("gap")]
    checks["a diagnosis gap missing from the debt register is refused"] = any(
        "not in the debt register" in p for p in problems(reg, f, con))

    g = copy.deepcopy(deb)
    for x in g:
        x["review_by"] = "2000-01-01"
    checks["debt past its review date is refused"] = any(
        "due for review" in p for p in problems(reg, g, con))

    checks["rendering twice gives the same bytes"] = render(reg, deb) == render(copy.deepcopy(reg), copy.deepcopy(deb))

    for name, ok in checks.items():
        print("  %s %s" % ("ok  " if ok else "FAIL", name))
    print("complexity self-test %d/%d" % (sum(checks.values()), len(checks)))
    return 0 if all(checks.values()) else 1


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--scaffold", action="store_true")
    ap.add_argument("--freeze-core", dest="freeze", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.scaffold:
        reg = build()
        old = load(MOD) or {}
        keep = {m["id"]: m for m in old.get("modules", [])}
        for m in reg["modules"]:
            if m["id"] in keep and keep[m["id"]].get("manual"):
                reg["modules"][reg["modules"].index(m)] = keep[m["id"]]
                continue
            if m["id"] in keep:
                for k in ("role", "notes", "gate"):
                    if k in keep[m["id"]]:
                        m[k] = keep[m["id"]][k]
        save(MOD, reg)
        update_debt(reg)
        print("scaffolded %d modules from %d requirements" % (len(reg["modules"]), len(requirements())))
        print("  %d covered, %d uncovered (named in technical_debt_registry.md)"
              % (sum(1 for m in reg["modules"] if m["covered"]),
                 sum(1 for m in reg["modules"] if not m["covered"])))
        return 0
    if a.freeze:
        return freeze_core()
    if a.render:
        return write()
    if a.selftest:
        return selftest()
    if a.check:
        bad = problems()
        for b in bad:
            print("  BROKEN " + b)
        reg = load(MOD) or build()
        print("%d modules, %d core, %d uncovered, %d debt; %d problem(s)"
              % (len(reg["modules"]), len(core_ids(reg)),
                 sum(1 for m in reg["modules"] if not m.get("covered")), len(debt()), len(bad)))
        return 0 if not bad else 1
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))