"""A local rule may tighten the core and may never loosen it.

The roadmap has carried `local rules never override the global core` as **not yet** since the first
round, with the reason beside it: *there is no local layer, so the question is open rather than
answered*. Three other rows sit behind that one -- regional extensions, local rules marked with
source and scope, and an institution adding local controls -- and all four are waiting on the same
missing thing.

This file writes the layer, and writes it in the only order that makes the sentence true. The core
comes first: a short list of rules, three of them floors, each one a probe that this tree can answer
right now. A jurisdiction then arrives with a file, and every rule in it is one of two things --
`tighten` an existing core rule, or `add` a rule the core never had. There is no third effect. A
file that says `loosen`, `waive` or `override` is refused before anything else is read, because the
sentence on the roadmap is not "local rules usually do not override" and a mechanism that can only
answer "usually" is not the mechanism that sentence is about.

Four refusals, each one a way a local layer goes wrong:

  * a rule with no source -- a local rule that cannot be traced to a statute, a standard or a
    written institutional decision is a preference wearing a jurisdiction's name;
  * a rule with no scope -- "applies here" with no paths is a rule about nothing, and it will keep
    applying to nothing for as long as nobody looks;
  * a scope that covers no file in the tree -- the same failure one step later, and the step that
    is easy to miss because the file looks authoritative;
  * a rule that moves a floor -- the report, its signature, the census and the deletion record are
    floors. A jurisdiction may keep them longer. It may not keep them shorter, and it may not
    replace the probe that proves they are there.

What it deliberately does not do: it does not import a jurisdiction's law. It records the citation a
person gave, checks that the citation is present and that the rule only tightens, and leaves the
question of whether the citation says what the rule claims to the reader. A file that checked that
would be a lawyer, and this is a checker.

  python local/local.py --check                       every jurisdiction, over this tree
  python local/local.py --resolve eu                  the rules in force in one jurisdiction
  python local/local.py --render                      writes local/LOCAL.md from the data
  python local/local.py --selftest                    the cases, each a rule broken on purpose
"""

import fnmatch
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CORE = os.path.join(HERE, "core.json")
JURISDICTIONS = os.path.join(HERE, "jurisdictions")

CORE_REQUIRED = ("id", "says", "probe")
LOCAL_REQUIRED = ("id", "effect", "says", "source", "scope", "basis")
EFFECTS = ("tighten", "add")
# Words that mean "this rule is meant to reach past the core". They are named rather than inferred,
# so a file that uses one gets a refusal that quotes it back instead of a generic schema error.
FORBIDDEN_EFFECTS = ("loosen", "waive", "override", "replace", "exempt")
PROBE_KINDS = ("file_exists", "no_file", "json_field")


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def tree_files(root=None):
    """Every file the checker is allowed to talk about: the published tree, without .git."""
    root = root or ROOT
    out = []
    for base, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if d not in (".git", "__pycache__", ".pytest_cache", "out", "_local")]
        for n in names:
            rel = os.path.relpath(os.path.join(base, n), root).replace("\\", "/")
            out.append(rel)
    return sorted(out)


def probe_holds(rule, files, root=None):
    """Whether a core rule is true of this tree. Returns (ok, why)."""
    root = root or ROOT
    kind = rule["probe"].get("kind")
    if kind not in PROBE_KINDS:
        return False, "unknown probe kind %r" % (kind,)
    if kind == "file_exists":
        hits = [f for f in files if fnmatch.fnmatch(f, rule["probe"]["match"])]
        least = int(rule["probe"].get("min", 1))
        return len(hits) >= least, "%d file(s) match %s" % (len(hits), rule["probe"]["match"])
    if kind == "no_file":
        hits = [f for f in files if fnmatch.fnmatch(f, rule["probe"]["match"])]
        return not hits, "%d file(s) match %s" % (len(hits), rule["probe"]["match"])
    # json_field
    path = os.path.join(root, rule["probe"]["file"])
    if not os.path.exists(path):
        return False, "%s is not here" % rule["probe"]["file"]
    try:
        node = read_json(path)
    except Exception as e:
        return False, "%s does not parse: %s" % (rule["probe"]["file"], e)
    for key in rule["probe"]["path"].split("."):
        if isinstance(node, dict) and key in node:
            node = node[key]
        else:
            return False, "%s has no %s" % (rule["probe"]["file"], rule["probe"]["path"])
    if rule["probe"].get("nonempty"):
        return (node not in (None, "", [], {}), "%s = %r" % (rule["probe"]["path"], node))
    want = rule["probe"].get("equals")
    return node == want, "%s = %r" % (rule["probe"]["path"], node)


def check_core(core, files, root=None):
    bad = []
    seen = set()
    for r in core.get("rules") or []:
        for k in CORE_REQUIRED:
            if not r.get(k):
                bad.append("core rule %s has no %s" % (r.get("id") or "(no id)", k))
        if r.get("id") in seen:
            bad.append("core rule %s is written twice" % r.get("id"))
        seen.add(r.get("id"))
        if r.get("floor") and not r.get("why_floor"):
            bad.append("core rule %s is a floor with no sentence saying why" % r.get("id"))
        ok, why = probe_holds(r, files, root)
        if not ok:
            bad.append("core rule %s is not true of this tree: %s" % (r.get("id"), why))
    return bad


def scope_files(scope, files):
    hits = set()
    for pat in scope or []:
        hits.update(f for f in files if fnmatch.fnmatch(f, pat))
    return sorted(hits)


def check_jurisdiction(j, core, files, root=None):
    """Every way one jurisdiction file can be wrong. Returns (problems, rules_in_force)."""
    bad = []
    name = (j.get("jurisdiction") or "").strip()
    if not name:
        bad.append("a jurisdiction file with no name in it")
        return bad, []
    core_by_id = {r["id"]: r for r in core.get("rules") or []}
    force = []
    seen = set()
    for r in j.get("rules") or []:
        rid = r.get("id") or "(no id)"
        for k in LOCAL_REQUIRED:
            if not r.get(k):
                bad.append("%s: %s has no %s" % (name, rid, k))
        if rid in seen:
            bad.append("%s: %s is written twice" % (name, rid))
        seen.add(rid)
        effect = (r.get("effect") or "").strip()
        if effect in FORBIDDEN_EFFECTS:
            # Named, quoted, and refused before scope is even read: this is the rule the roadmap row
            # is about, and it should be the first thing a reader sees, not the third.
            bad.append("%s: %s says %r -- a local rule may tighten the core, never loosen it"
                       % (name, rid, effect))
            continue
        if effect not in EFFECTS:
            bad.append("%s: %s has effect %r, which is neither tighten nor add" % (name, rid, effect))
            continue
        if effect == "add" and not rid.startswith(name + "."):
            bad.append("%s: %s adds a rule under another jurisdiction's name" % (name, rid))
        if effect == "tighten":
            target = r.get("target")
            if target not in core_by_id:
                bad.append("%s: %s tightens %r, which is not a core rule" % (name, rid, target))
                continue
            base = core_by_id[target]
            if base.get("floor"):
                allowed = base.get("may_tighten") or []
                given = set((r.get("set") or {}).keys())
                extra = given - set(allowed)
                if extra:
                    bad.append("%s: %s changes %s on a floor, which a jurisdiction may not do"
                               % (name, rid, ", ".join(sorted(extra))))
                    continue
                if "keep_days" in given and int(r["set"]["keep_days"]) < int(base.get("keep_days", 0)):
                    bad.append("%s: %s shortens a floor from %s to %s days"
                               % (name, rid, base.get("keep_days"), r["set"]["keep_days"]))
                    continue
        cover = scope_files(r.get("scope"), files)
        if not cover:
            bad.append("%s: %s has a scope that covers no file in this tree" % (name, rid))
            continue
        force.append({"id": rid, "effect": effect, "target": r.get("target"),
                      "files": len(cover), "source": r.get("source")})
    return bad, force


def load_jurisdictions(folder=None):
    folder = folder or JURISDICTIONS
    out = []
    if not os.path.isdir(folder):
        return out
    for n in sorted(os.listdir(folder)):
        if n.endswith(".json"):
            out.append((n, read_json(os.path.join(folder, n))))
    return out


def problems(core=None, jurisdictions=None, files=None, root=None):
    core = core if core is not None else read_json(CORE)
    jurisdictions = jurisdictions if jurisdictions is not None else load_jurisdictions()
    files = files if files is not None else tree_files(root)
    bad = check_core(core, files, root)
    for _, j in jurisdictions:
        got, _force = check_jurisdiction(j, core, files, root)
        bad.extend(got)
    if not jurisdictions:
        bad.append("no jurisdiction file: a layer with no file in it cannot be read")
    return bad


def render(core, jurisdictions, files):
    lines = ["# Local rules, and the core they may not reach", ""]
    lines.append("Generated by `python local/local.py --render`. Do not edit by hand: the file is a "
                 "reading of `local/core.json` and `local/jurisdictions/*.json`.")
    lines.append("")
    lines.append("## The core")
    lines.append("")
    lines.append("| rule | floor | says | true of this tree |")
    lines.append("| --- | --- | --- | --- |")
    for r in core.get("rules") or []:
        ok, why = probe_holds(r, files)
        lines.append("| `%s` | %s | %s | %s |"
                     % (r["id"], "yes" if r.get("floor") else "no", r["says"],
                        "yes" if ok else "**no** — " + why))
    lines.append("")
    lines.append("## Jurisdictions")
    lines.append("")
    for _, j in jurisdictions:
        name = j.get("jurisdiction")
        bad, force = check_jurisdiction(j, core, files)
        lines.append("### %s" % name)
        lines.append("")
        if j.get("about"):
            lines.append(j["about"])
            lines.append("")
        lines.append("| rule | effect | target | files in scope | source |")
        lines.append("| --- | --- | --- | --- | --- |")
        for f in force:
            lines.append("| `%s` | %s | %s | %d | %s |"
                         % (f["id"], f["effect"], ("`%s`" % f["target"]) if f["target"] else "—",
                            f["files"], f["source"]))
        lines.append("")
        if bad:
            lines.append("**%d refused:**" % len(bad))
            for b in bad:
                lines.append("- " + b)
        else:
            lines.append("Nothing refused: every rule here tightens or adds.")
        lines.append("")
    lines.append("## What this page cannot say")
    lines.append("")
    lines.append("It does not read the law. A `source` is the citation a person gave, checked for "
                 "presence, not for meaning. Whether the citation says what the rule claims is a "
                 "question for a reader, and this page is not one.")
    lines.append("")
    return "\n".join(lines)


def run(policy_path=None, folder=None, files=None, root=None):
    core = read_json(policy_path or CORE)
    js = load_jurisdictions(folder)
    files = files if files is not None else tree_files(root)
    return core, js, files


def selftest():
    checks = []
    files = ["reports/ORB-REPORT-0001.json", "reports/ORB-REPORT-0001.json.sig",
             "publish/evidence-manifest.json", "docs/local.md"]

    def core():
        return {"rules": [
            {"id": "core.report.signed", "says": "a report carries a signature beside it", "floor": True,
             "why_floor": "a report nobody can check is a document", "keep_days": 3650,
             "may_tighten": ["keep_days"],
             "probe": {"kind": "file_exists", "match": "reports/*.json.sig"}},
            {"id": "core.census.present", "says": "the census is in the tree", "floor": True,
             "why_floor": "without it no file can be checked against anything",
             "probe": {"kind": "file_exists", "match": "publish/evidence-manifest.json"}},
            {"id": "core.pages.english", "says": "the public pages are English", "floor": False,
             "probe": {"kind": "no_file", "match": "*.tmp"}},
        ]}

    def jur(name, rules):
        return {"jurisdiction": name, "rules": rules}

    def good():
        return {"id": "eu.keep_longer", "effect": "tighten", "target": "core.report.signed",
                "says": "keep the report for ten years", "source": "Regulation (EU) 910/2014 art. 25",
                "scope": ["reports/*"], "basis": "the citation states ten years", "set": {"keep_days": 3650}}

    def check(label, cond):
        checks.append((label, bool(cond)))

    base = core()
    ok, _ = check_jurisdiction(jur("eu", [good()]), base, files)
    check("a rule that tightens a floor within what the floor allows is accepted", ok == [])

    bad, _ = check_jurisdiction(jur("eu", [dict(good(), effect="loosen")]), base, files)
    check("a rule that says loosen is refused, and the word is quoted back",
          bad and "loosen" in bad[0])

    bad, _ = check_jurisdiction(jur("eu", [dict(good(), effect="override")]), base, files)
    check("a rule that says override is refused", bad and "override" in bad[0])

    bad, _ = check_jurisdiction(jur("eu", [dict(good(), effect="waive")]), base, files)
    check("a rule that says waive is refused", bad and "waive" in bad[0])

    short = dict(good(), set={"keep_days": 30})
    bad, _ = check_jurisdiction(jur("eu", [short]), base, files)
    check("a rule that shortens a floor is refused, and the numbers are in the sentence",
          bad and "shortens" in bad[0])

    wrong = dict(good(), set={"signed_by": "anyone"})
    bad, _ = check_jurisdiction(jur("eu", [wrong]), base, files)
    check("a rule that changes a field the floor did not open is refused", bad and "floor" in bad[0])

    no_source = dict(good(), source="")
    bad, _ = check_jurisdiction(jur("eu", [no_source]), base, files)
    check("a rule with no source is refused", any("no source" in b for b in bad))

    empty_scope = dict(good(), scope=[])
    bad, _ = check_jurisdiction(jur("eu", [empty_scope]), base, files)
    check("a rule whose scope matches no file is refused", any("covers no file" in b for b in bad))

    borrowed = dict(good(), id="us-ca.keep_longer", effect="add")
    bad, _ = check_jurisdiction(jur("eu", [borrowed]), base, files)
    check("a rule added under another jurisdiction's name is refused", any("another" in b for b in bad))

    unknown = dict(good(), target="core.not_a_rule")
    bad, _ = check_jurisdiction(jur("eu", [unknown]), base, files)
    check("tightening a rule the core does not have is refused", any("not a core rule" in b for b in bad))

    _, force_eu = check_jurisdiction(jur("eu", [good()]), base, files)
    _, force_us = check_jurisdiction(
        jur("us-ca", [dict(good(), id="us-ca.extra", effect="add", target=None,
                           scope=["docs/*"])]), base, files)
    check("one jurisdiction's rules are not in force in another", len(force_eu) == 1 and len(force_us) == 1
          and force_eu[0]["id"] != force_us[0]["id"])

    ghost = dict(base, rules=[dict(base["rules"][0], probe={"kind": "file_exists", "match": "nothing/*.sig"})])
    check("a core rule that is false of the tree is refused", bool(check_core(ghost, files)))

    no_why = dict(base, rules=[dict(base["rules"][0], why_floor="")])
    check("a floor with no sentence saying why is refused", bool(check_core(no_why, files)))

    check("the core in this tree passes its own probes", check_core(read_json(CORE), tree_files()) == [])

    failed = [l for l, c in checks if not c]
    for l, c in checks:
        print("  %s %s" % ("ok  " if c else "FAIL", l))
    print("%d/%d checks" % (len(checks) - len(failed), len(checks)))
    return 1 if failed else 0


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "--check"
    # Two paths a station can hand over: another core, and another folder of jurisdiction files. Both
    # exist so the four refusals can be exercised on disk rather than described in a comment.
    core_path = CORE
    folder = JURISDICTIONS
    if "--core" in argv:
        core_path = argv[argv.index("--core") + 1]
    if "--jurisdictions" in argv:
        folder = argv[argv.index("--jurisdictions") + 1]
    if cmd == "--selftest":
        return selftest()
    if cmd == "--check":
        got = problems(core=read_json(core_path), jurisdictions=load_jurisdictions(folder))
        for g in got:
            print(g)
        if got:
            print("%d problem(s)" % len(got), file=sys.stderr)
            return 1
        core = read_json(core_path)
        js = load_jurisdictions(folder)
        floors = len([r for r in core["rules"] if r.get("floor")])
        rules = sum(len(j.get("rules") or []) for _, j in js)
        print("%d core rule(s), %d of them floors; %d jurisdiction(s), %d local rule(s); 0 problem(s)"
              % (len(core["rules"]), floors, len(js), rules))
        return 0
    if cmd == "--resolve":
        if len(argv) < 3:
            print("usage: local.py --resolve <jurisdiction>", file=sys.stderr)
            return 2
        want = argv[2]
        core = read_json(CORE)
        js = dict((j.get("jurisdiction"), (n, j)) for n, j in load_jurisdictions())
        if want not in js:
            print("no jurisdiction named %r" % want, file=sys.stderr)
            return 1
        files = tree_files()
        bad, force = check_jurisdiction(js[want][1], core, files)
        for b in bad:
            print("refused: " + b)
        print("%d core rule(s) in force plus %d local rule(s) for %s" % (len(core["rules"]), len(force), want))
        for f in force:
            print("  %-10s %-28s %d file(s)" % (f["effect"], f["id"], f["files"]))
        return 1 if bad else 0
    if cmd == "--render":
        core = read_json(CORE)
        js = load_jurisdictions()
        files = tree_files()
        p = os.path.join(HERE, "LOCAL.md")
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(render(core, js, files))
        print("rendered %s: %d core rule(s), %d jurisdiction(s)"
              % (os.path.join("local", "LOCAL.md"), len(core["rules"]), len(js)))
        return 0
    print("usage: local.py --check | --resolve <name> | --render | --selftest", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))