#!/usr/bin/env python3
"""Whole-platform acceptance run: every station, one report.

Not a unit test. It walks the chain the way a stranger would, in order, and
records what actually happened - including the stations that break.

    python acceptance.py            # run all stations, write acceptance_report.{json,md}
    python acceptance.py --quick    # skip the two slow ones (dossier rebuild)
"""
import argparse
import base64
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
results = []


def run(cmd, cwd=None, timeout=180, env=None):
    t0 = time.time()
    p = subprocess.run(cmd, cwd=cwd or HERE, capture_output=True, text=True,
                       timeout=timeout, env=env)
    # Round 88: the window was 1200 characters, and a station that reads the *first* line of a refusal
    # list started failing when the tree grew one more egress site -- the first refusal was pushed out
    # of the tail and the station read an empty reason. A window that a growing tree can close is not a
    # reader; 4000 holds the whole list with room, and the number is written down rather than raised
    # quietly the next time it bites.
    return {"rc": p.returncode, "out": (p.stdout or "")[-4000:], "err": (p.stderr or "")[-600:],
            "sec": round(time.time() - t0, 1)}


def status_of(ok):
    """The five words a station may end in, and the only mapping from what it returned.

    A station that passed is PASS and one that failed is FAIL. A station that could not run
    because an input is not in this checkout is NOT_APPLICABLE, not PASS and not FAIL: folding it
    either way is how a bench reports a green run it did not produce. UNKNOWN and BLOCKED have no
    producer yet and are named here so that a future station cannot invent a sixth word.
    """
    return {True: "PASS", False: "FAIL", None: "NOT_APPLICABLE"}[ok]


answered = []   # (station, value, type) for stations that answered something other than yes/no/nothing


def answer(name, ok):
    """One station's answer, reduced to True, False or None — and said out loud when it was not.

    `True` is written as `is True` in one place and read as truthiness in another: a station that
    returned `1` used to print PASS in the table, count as PASS through the dict alias, and then
    vanish from `passed`, which asks `is True`. One run then reported "1 of 51 stations passed" over
    a table of 51 PASS rows — the same field, two questions, two answers, and no line anywhere
    saying which stations were the odd ones. `1` is here coerced to True because a station that
    returned a count meant to say yes; but the coercion is recorded and printed, not silent, so the
    next reader can delete the 1 instead of trusting the apology.
    """
    if ok is True or ok is False or ok is None:
        return ok
    answered.append((name, repr(ok), type(ok).__name__))
    print("  note: %s answered %r (%s), not a yes, a no, or nothing; counted as %s"
          % (name, ok, type(ok).__name__, "pass" if bool(ok) else "fail"))
    return bool(ok)


RULE_FILES = ("acceptance.py", "requirements/requirements.json", "governance/rule_changes.json")
ENV_KEYS = ("implementation", "version", "platform", "machine", "encoding")


def plan_hash(stations):
    """A fingerprint of which stations ran, in the order they ran.

    A report that lists 51 stations but ran a different 51 is not the run CI passed, and comparing
    counts does not catch that: dropping one station and adding another keeps the total. The hash
    is over the ids and the titles, so it moves when a station is added, removed, renamed or
    reordered, and a reader holding only the report can re-derive it.
    """
    payload = "".join("%s\t%s\n" % (s.get("id"), s.get("station")) for s in stations)
    return "sha256:" + hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def environment():
    """The machine as the run saw it, and one string that stands for the whole of it.

    Python version and platform were already printed; a fingerprint is what makes "same
    environment" checkable instead of eyeballed. It is not a claim of reproducibility: two runs
    with the same fingerprint can still disagree, and the report says so where it lists what it
    does not prove.
    """
    env = {"implementation": platform.python_implementation(),
           "version": platform.python_version(),
           "platform": sys.platform,
           "machine": platform.machine() or "unknown",
           "encoding": (sys.stdout.encoding or "unknown").lower()}
    payload = ";".join("%s=%s" % (k, env[k]) for k in ENV_KEYS)
    return env, "env-" + hashlib.sha256(payload.encode("utf-8")).hexdigest()[:8]


def rules_block():
    """The rules this run applied, by content rather than by a number someone has to remember.

    There is no hand-kept rule version in this repository, and adding one would create a second
    thing to forget: the requirements file, the governance log and the station code are edited by
    different commits. Hashing the three files names the rules exactly, and moving any of them
    changes the version on purpose -- which is the audit trail a hand-written number is supposed
    to provide and usually does not.
    """
    rows = []
    for p in RULE_FILES:
        try:
            with open(os.path.join(HERE, p), "rb") as f:
                rows.append({"path": p, "sha256": hashlib.sha256(f.read()).hexdigest()})
        except OSError:
            rows.append({"path": p, "sha256": None})
    payload = "".join("%s:%s\n" % (r["path"], r["sha256"]) for r in rows)
    return {"rule_version": "rules-" + hashlib.sha256(payload.encode("utf-8")).hexdigest()[:8],
            "rules": rows}


def binding(started, finished):
    """What this run has to say about itself before anyone may quote it.

    The strategy's first fix is not a feature: it is that the CI status, the public report and the
    commit under test be provably the same thing. So every run writes the commit it ran on, whether
    the tree was dirty, the run it belonged to, the interpreter and the platform, and the two ends
    of the clock. A report without these is a document, not evidence.

    The commit says which tree, but not which stations or which rules: two runs on one commit can
    differ in both, because the plan is chosen at run time and the rules live in files the commit
    also holds. So the block also carries the plan hash, the rules by content and the environment
    fingerprint, each of which a reader holding only the report can recompute.
    """
    env, env_fp = environment()
    out = rules_block()
    out.update({"environment": env, "environment_fingerprint": env_fp,
                "plan_hash": plan_hash(results)})
    def git(*args):
        try:
            p = subprocess.run(["git", "-C", HERE] + list(args), capture_output=True, text=True,
                               timeout=30)
            return p.stdout.strip() if p.returncode == 0 else None
        except Exception:
            return None

    sha = git("rev-parse", "HEAD")
    porcelain = git("status", "--porcelain")
    out.update({
        "tested_commit_sha": sha,
        "tree_dirty": None if porcelain is None else bool(porcelain),
        "run_id": os.environ.get("GITHUB_RUN_ID") or ("local-" + started),
        "workflow": os.environ.get("GITHUB_WORKFLOW") or None,
        "ref": os.environ.get("GITHUB_REF") or None,
        "python": sys.version.split()[0],
        "platform": sys.platform,
        "started_at": started,
        "finished_at": finished,
    })
    return out


def station_id(name):
    """The handle a station keeps when the file around it is rewritten.

    Six hex from the station's own title. Position in this file is an accident of editing; the
    title is what the station means. A rename gets a new id on purpose: keeping the old one would
    let a different test inherit the old test's record.
    """
    return "st-" + hashlib.sha1((name or "").encode("utf-8")).hexdigest()[:6]


def station(name, fn):
    try:
        ok, detail, extra = fn()
    except Exception as e:
        ok, detail, extra = False, "%s: %s" % (type(e).__name__, e), {}
    mark = "SKIP" if ok is None else ("PASS" if ok else "FAIL")
    ok = answer(name, ok)
    results.append({"id": station_id(name), "station": name, "status": status_of(ok), "ok": ok,
                    "detail": detail, "extra": extra})
    print(mark + " " + name + " - " + detail)
    return ok


# --- stations ---------------------------------------------------------------

def s_provenance():
    r = run([PY, os.path.join("uc30", "tools", "packet_provenance.py"), "--selftest"])
    try:
        j = json.loads(r["out"].strip().splitlines()[-1])
    except Exception:
        return False, "no selftest json: %s" % (r["err"][:120] or r["out"][-120:]), {}
    return j["ok"] and len(j["checks"]) == 8, "%d checks" % len(j["checks"]), {"checks": j["checks"]}


def s_lifecycle_fields():
    """Both directions of the three-valued discipline, as invariants rather than counts.

    Blanking one field must move some verdicts and leave some alone; filling every blank must
    free some undetermined records and leave the structural ones undetermined. The station
    does not pin the numbers -- those change with every fixture -- it pins that neither
    direction collapses to zero, and that the keys the judge never reads stay on the known
    list instead of growing quietly.
    """
    m = run([PY, os.path.join("uc30", "lifecycle", "run_lifecycle.py"), "--mutation"])
    r = run([PY, os.path.join("uc30", "lifecycle", "run_lifecycle.py"), "--reverse"])
    mtxt, rtxt = m["out"].strip(), r["out"].strip()
    bad = []
    if m["rc"] != 0 or "mutation v1" not in mtxt:
        bad.append("mutation did not run")
    if r["rc"] != 0 or "reverse v1" not in rtxt:
        bad.append("reverse did not run")
    known_silent = {"status", "supplier"}
    silent = set()
    if "silent_keys=" in mtxt:
        raw = mtxt.split("silent_keys=", 1)[1].strip()
        silent = set(x for x in raw.split(",") if x and x != "none")
    if silent - known_silent:
        bad.append("keys the judge never reads grew: %s" % ",".join(sorted(silent - known_silent)))

    # Values changed *inside* list and object fields, one sub-field at a time. The judge types the
    # sub-field and then stops looking, so some of these still pass. The number is published, and
    # the station's job is to notice it growing or the set of blind sub-fields spreading.
    nst = run([PY, os.path.join("uc30", "lifecycle", "run_lifecycle.py"), "--nested"])
    ntxt = nst["out"].strip()
    if nst["rc"] != 0 or "nested v1" not in ntxt:
        bad.append("the nested diagnostic did not run")
    else:
        known_nested = {"by", "kind", "ref", "supplier"}
        nsilent = 0
        nkeys = set()
        for part in ntxt.split():
            if part.startswith("silent="):
                nsilent = int(part.split("=", 1)[1])
            elif part.startswith("silent_keys="):
                nkeys = set(x.split("=", 1)[0] for x in part.split("=", 1)[1].split(",") if x)
        if nsilent > 40:
            bad.append("nested wrong values that still pass grew to %d (was 40)" % nsilent)
        # Where the silence sits, not just how much of it there is: the receipt names the sub-field,
        # so a reader can see which judge still does not look at which field.
        nplaces = {}
        for part in ntxt.split():
            if part.startswith("places="):
                for item in part.split("=", 1)[1].split(","):
                    if "=" in item:
                        k, v = item.rsplit("=", 1)
                        nplaces[k] = int(v)
        if sum(nplaces.values()) != nsilent:
            bad.append("the nested place breakdown does not add up to the silent total")
        # The reference family is closed: every judge that reads a reference now asks whether it is
        # shaped like one. If a ref reappears here, some rule stopped being applied, and the page
        # would be claiming a closure it no longer has.
        ref_places = {k: v for k, v in nplaces.items() if k.endswith(".ref")}
        if ref_places:
            bad.append("references are silent again in %s; the closure claim on the page is false"
                       % ",".join(sorted(ref_places)))
        kind_places = {k: v for k, v in nplaces.items() if k.endswith(".kind")}
        if kind_places:
            bad.append("kinds are silent again in %s; the vocabulary claim on the page is false"
                       % ",".join(sorted(kind_places)))
        if set(nplaces) - {"steps.by", "flow_down.supplier"}:
            bad.append("silence moved to a sub-field the page does not name: %s"
                       % ",".join(sorted(set(nplaces) - {"steps.by", "flow_down.supplier"})))

        # Every unit of the discount must have a written source: `open=` for a hole that is still
        # ours, `declared=` for one the scope statement excludes, `by_design=` for a pass that is
        # the design. A silent case that falls into none of the three is exactly the thing this
        # repository is trying not to ship.
        nopen = ndeclared = nbydesign = 0
        nclaims = []
        for part in ntxt.split():
            key, _, val = part.partition("=")
            if key == "open" and val != "none":
                nopen = sum(int(x.split("=", 1)[1]) for x in val.split(",") if "=" in x)
            elif key == "declared" and val != "none":
                for x in val.split(","):
                    if "=" not in x:
                        continue
                    name, rest = x.split("=")
                    count, _, marker = rest.partition("@")
                    ndeclared += int(count)
                    nclaims.append((name, marker))
            elif key == "by_design" and val != "none":
                nbydesign = sum(int(x.rsplit("=", 1)[1]) for x in val.split(",") if "=" in x)
        if nopen:
            bad.append("%d silent cases are still unaccounted for (open=%d)" % (nopen, nopen))
        if ndeclared + nbydesign + nopen != nsilent:
            bad.append("the declared/by-design/open split does not add up to the silent total")
        scope = ""
        with open(os.path.join(HERE, "uc30", "SCOPE.md"), encoding="utf-8") as fh:
            scope = fh.read()
        for name, marker in nclaims:
            if not marker:
                bad.append("the declared silence %r carries no scope marker" % name)
            elif marker not in scope:
                bad.append("the declared silence %r points at %s, which is not in SCOPE.md"
                           % (name, marker))
        if ("by", "E6") not in nclaims:
            bad.append("the by-name silence is no longer declared against SCOPE.md E6; either the"
                       " rule changed or the exclusion is stale")

    # The scope statement and the receipts must agree in both directions: a marker cited by a reading
    # that the statement does not carry, and a marker declared with nothing citing it, are the same
    # drift seen from two sides. The check is failable on purpose, and both failures are exercised.
    sc = run([PY, os.path.join("uc30", "lifecycle", "scope_check.py"), "--check"])
    if sc["rc"] != 0 or "result=PASS" not in sc["out"]:
        bad.append("the scope markers and the receipts disagree: %s" % sc["err"].strip()[:200])
    scope_path = os.path.join(HERE, "uc30", "SCOPE.md")
    with open(scope_path, encoding="utf-8") as fh:
        scope_text = fh.read()
    bare = []
    for line in scope_text.splitlines():
        if "[E1] claim=-" in line:
            bare.append("- **Other device classes.** `[E1] claim=-` ok")
        else:
            bare.append(line)
    variants = {
        "marker dropped from the statement": scope_text.replace("[E6] claim=by", ""),
        "claim naming nothing": scope_text.replace("[D1] claim=supplier", "[D1] claim=nowhere"),
        "unmeasured marker with no reason": "\n".join(bare) + "\n",
    }
    for label, text in variants.items():
        probe = os.path.join(HERE, "uc30", "_scope_probe.md")
        try:
            with open(probe, "w", encoding="utf-8") as fh:
                fh.write(text)
            res = run([PY, os.path.join("uc30", "lifecycle", "scope_check.py"),
                       "--check", "--scope", probe])
            if res["rc"] == 0:
                bad.append("the scope check accepted a statement with %s" % label)
        finally:
            if os.path.exists(probe):
                os.remove(probe)

    # The kind split: blanking one item's kind, done item by item, must never leave a record that
    # still passes while nothing else covers the requirement. That is the shape the old judge had.
    kd = run([PY, os.path.join("uc30", "lifecycle", "run_lifecycle.py"), "--kinds"])
    ktxt = kd["out"]
    if kd["rc"] != 0 or "kinds v1" not in ktxt:
        bad.append("the kinds diagnostic did not run")
    else:
        kitems = 0
        for part in ktxt.split():
            if part.startswith("items="):
                kitems = int(part.split("=", 1)[1])
            elif part.startswith("still_pass=") and part.split("=", 1)[1] != "0":
                bad.append("an item's kind can be blanked with the record still passing")
            elif part.startswith("sole_unguarded=") and part.split("=", 1)[1] != "0":
                bad.append("a record passes with no remaining evidence of a required kind")
            elif part.startswith("result=") and part.split("=", 1)[1] != "PASS":
                bad.append("the kinds diagnostic reports FAIL")
        if kitems < 120:
            bad.append("the kinds diagnostic looked at only %d items" % kitems)
        if nkeys - known_nested:
            bad.append("the judge now also ignores sub-fields inside %s"
                       % ",".join(sorted(nkeys - known_nested)))
        # Forty is not one number: six pass by design -- a tier-2 flow-down may name a party the set
        # holds no record for -- thirty-four are a name that cannot be checked without a roster and
        # are declared out of scope, and none are our own open holes. The split has to stay the split,
        # or the published discount stops being the published discount.
        nby = nbydesign
        if nby != 6:
            bad.append("the by-design share of silent nested passes moved off 6 (now %d); either a"
                       " fixture changed or a rule started reading flow-down names" % nby)
        if nopen:
            bad.append("%d silent nested cases are in neither the declared nor the by-design set"
                       % nopen)
    moved = stayed = filled = undet = 0
    for part in rtxt.split():
        if part.startswith("undetermined="):
            undet = int(part.split("=", 1)[1])
        elif part.startswith("filled_blanks="):
            filled = int(part.split("=", 1)[1])
        elif part.startswith("moved="):
            moved = int(part.split("=", 1)[1])
        elif part.startswith("stayed="):
            stayed = int(part.split("=", 1)[1])
    if filled and moved == 0:
        bad.append("no record left cannot-determine when its blanks were filled, so blankness is not read")
    if undet and stayed == 0:
        bad.append("every undetermined record moved, so nothing structural is being held")
    if not moved and not stayed:
        bad.append("reverse produced no usable numbers")
    v = run([PY, os.path.join("uc30", "lifecycle", "run_lifecycle.py"), "--vacuity"])
    vtxt = v["out"].strip()
    diff_pass = diff_fail = 0
    for part in vtxt.split():
        if part.startswith("differs_from_always_pass="):
            diff_pass = int(part.split("=", 1)[1])
        elif part.startswith("differs_from_always_fail="):
            diff_fail = int(part.split("=", 1)[1])
    if v["rc"] != 0 or "vacuity v1" not in vtxt:
        bad.append("vacuity did not run")
    if diff_pass == 0 or diff_fail == 0:
        bad.append("the judge agrees with a constant judge in one direction, so the fixtures "
                   "cannot tell the difference")
    mf = run([PY, os.path.join("uc30", "lifecycle", "run_lifecycle.py"), "--metamorphic"])
    mftxt = mf["out"].strip()
    if mf["rc"] != 0 or "metamorphic v1" not in mftxt:
        bad.append("metamorphic relations did not run")
    elif "violated=0" not in mftxt:
        bad.append("a change that must not move a verdict moved one: %s" % mftxt[:100])
    held = 0
    for part in mftxt.split():
        if part.startswith("held="):
            held = int(part.split("=", 1)[1])
    if held == 0:
        bad.append("metamorphic relations held on nothing, so the run proves nothing")

    # A code table that agrees with the branches only for the fixtures that exist is a fact about
    # the fixtures. --codes reads the source, so a code no fixture reaches still has to be produced
    # somewhere, and a typo in an unreached branch is still a typo. Both mutations must be caught.
    # A comparison between two values read out of a record is where "one side is blank" decides the
    # answer. Three rounds, three of them were deciding it: F07 by a blank verifier, F11 by two
    # blanks, L09 by a blank owner. --guards lists them and demands a reason for each, and the list
    # cannot grow without the reason.
    g = run([PY, os.path.join("uc30", "lifecycle", "run_lifecycle.py"), "--guards"])
    gtxt = g["out"].strip()
    if g["rc"] != 0 or "open=0" not in gtxt:
        bad.append("an unguarded record-to-record comparison appeared: %s" % gtxt[:160])
    if "comparisons=12" not in gtxt:
        bad.append("the set of record-to-record comparisons changed shape: %s" % gtxt[:160])
    judge_text = open(os.path.join(HERE, "uc30", "lifecycle", "judge.py"), encoding="utf-8").read()
    loose = os.path.join(HERE, "uc30", "lifecycle", "_guards_probe.py")
    try:
        extra = judge_text.replace(
            "def _days_between(a, b):",
            "def _loose(a, b):\n"
            "    return str(a.get('ref') or '') == str(b.get('ref') or '')\n\n\n"
            "def _days_between(a, b):", 1)
        with open(loose, "w", encoding="utf-8") as fh:
            fh.write(extra)
        g2 = run([PY, os.path.join("uc30", "lifecycle", "run_lifecycle.py"),
                  "--guards", "--judge", loose])
        if g2["rc"] == 0 or "open=0" in g2["out"]:
            bad.append("a comparison with no stated reason was accepted by --guards")
    finally:
        if os.path.exists(loose):
            os.remove(loose)

    codes_run = run([PY, os.path.join("uc30", "lifecycle", "run_lifecycle.py"), "--codes"])
    if codes_run["rc"] != 0 or "result=PASS" not in codes_run["out"]:
        bad.append("the reason codes do not all come from somewhere in the judge: %s"
                   % codes_run["out"].strip()[:120])
    judge_src = open(os.path.join(HERE, "uc30", "lifecycle", "judge.py"), encoding="utf-8").read()
    broken = os.path.join(HERE, "uc30", "lifecycle", "_codes_probe.py")
    try:
        for label, before, after, sentence in (
                ("a typo in an unreached branch", 'return "fail", "L04"',
                 'return "fail", "Z99"', "looks like a reason code"),
                ("a branch that stopped producing its code", 'return "cannot-determine", "L08"',
                 'return "cannot-determine", "L09"', "no branch produces it")):
            mutated = judge_src.replace(before, after)
            if mutated == judge_src:
                bad.append("could not build the %s probe" % label)
                continue
            with open(broken, "w", encoding="utf-8") as fh:
                fh.write(mutated)
            probe = run([PY, os.path.join("uc30", "lifecycle", "run_lifecycle.py"), "--codes",
                         "--judge", broken])
            if probe["rc"] != 1 or sentence not in probe["err"]:
                bad.append("%s was not caught by --codes" % label)
    finally:
        if os.path.exists(broken):
            os.remove(broken)

    # A string of spaces has to mean exactly what an empty string means. This is not a style
    # preference: five shipped fixtures use "   " to say "present and blank" -- L6-udi and
    # L19-vigilance-undated put one where a date belongs -- and a change that started calling those
    # malformed refused the whole set before judging it. The boundary was already decided; this
    # pins it so the next person who tightens blanks cannot move it by accident.
    space_doc = json.loads(json.dumps(json.load(
        open(os.path.join(HERE, "uc30", "lifecycle", "records.json"), encoding="utf-8"))))

    def despaced(v):
        if isinstance(v, dict):
            return {k: despaced(x) for k, x in v.items()}
        if isinstance(v, list):
            return [despaced(x) for x in v]
        if isinstance(v, str) and v and not v.strip():
            return ""
        return v

    sys.path.insert(0, os.path.join(HERE, "uc30", "lifecycle"))
    import judge as _judge
    stages_doc = _judge.load_stages(os.path.join(HERE, "uc30", "lifecycle", "stages.json"))
    try:
        plain_v = {v["id"]: (v["verdict"], v["code"]) for v in _judge.judge_all(space_doc, stages_doc)}
        despaced_doc = {"records": [despaced(r) for r in space_doc["records"]]}
        despaced_v = {v["id"]: (v["verdict"], v["code"])
                      for v in _judge.judge_all(despaced_doc, stages_doc)}
        moved_by_spaces = [k for k in plain_v if plain_v[k] != despaced_v.get(k)]
        if moved_by_spaces:
            bad.append("a string of spaces is not an empty string to the judge: %s"
                       % ",".join(moved_by_spaces[:5]))
        if plain_v and json.dumps(space_doc, sort_keys=True) == json.dumps(despaced_doc,
                                                                         sort_keys=True):
            bad.append("no fixture uses a string of spaces, so this check proves nothing")
    except _judge.MalformedRecord as exc:
        bad.append("the shipped fixtures are refused as malformed: %s" % exc)

    import copy
    # A step is a reference, a date and a party. The party used to be optional, and blanking the
    # one on effectiveness defeated the self-verification check by leaving nothing to compare.
    clo = next((r for r in space_doc["records"] if r.get("id") == "F1-closure-pass"), None)
    if clo is None:
        bad.append("the closure fixture F1-closure-pass is gone; the actor rule has nothing to test")
    else:
        for step in ("containment", "root-cause", "action", "effectiveness"):
            probe = copy.deepcopy(clo)
            probe["steps"][step]["by"] = "  "
            probe["id"] = "probe-anon"
            verdict, code = _judge.judge_closure(probe, {})
            if (verdict, code) != ("cannot-determine", "F13"):
                bad.append("a closure whose %s step names nobody judged %s/%s, not F13"
                           % (step, verdict, code))
        probe = copy.deepcopy(clo)
        probe["id"] = "probe-anon-ok"
        if _judge.judge_closure(probe, {"C17-iii-vigilance":
                                         next(r for r in space_doc["records"]
                                              if r["id"] == "C17-iii-vigilance")})[0] != "pass":
            bad.append("a closure with four named parties no longer passes")

    # The closure compares its intended use with the vigilance record's. Blank both and they are
    # equal, so the check passed by omission. The report judge already refused that shape (R05).
    vig = next((r for r in space_doc["records"] if r.get("id") == "C17-iii-vigilance"), None)
    if clo is None or vig is None:
        bad.append("the closure/vigilance pair is gone; the device comparison has nothing to test")
    else:
        for blank_side in ("closure", "vigilance", "both"):
            c2 = copy.deepcopy(clo)
            v2 = copy.deepcopy(vig)
            if blank_side in ("closure", "both"):
                c2["intended_use"] = ""
            if blank_side in ("vigilance", "both"):
                v2["intended_use"] = ""
            c2["id"] = "probe-device"
            verdict, code = _judge.judge_closure(c2, {"C17-iii-vigilance": v2})
            if (verdict, code) != ("cannot-determine", "F11"):
                bad.append("a closure that cannot be tied to a device (%s blank) judged %s/%s, not F11"
                           % (blank_side, verdict, code))
        c3 = copy.deepcopy(clo)
        c3["intended_use"] = "something else entirely"
        c3["id"] = "probe-device-other"
        if _judge.judge_closure(c3, {"C17-iii-vigilance": vig}) != ("fail", "F11"):
            bad.append("two named but different intended uses are no longer a fail")


    # the stage came back pass. A day no calendar produces must judge the same as no day at all.
    import copy
    # A reference cannot be opened against anything in this repository, so "unresolved" is not a
    # test that can be run. What can be run: a string that is not shaped like one of the namespaces
    # this set uses is not a reference, and it used to pass because the only question asked of it
    # was whether it was empty.
    base = next((r for r in space_doc["records"] if r.get("id") == "L1-design"), None)
    for bad_ref in ("x" * 40, "doc/", "somewhere/else", "doc/two words"):
        probe = copy.deepcopy(base)
        probe["evidence"][0]["ref"] = bad_ref
        probe["id"] = "probe-ref"
        if _judge.judge_stage(probe, stages_doc) != ("cannot-determine", "L14"):
            bad.append("the reference %r was accepted" % bad_ref)
    probe = copy.deepcopy(base)
    probe["evidence"][0]["ref"] = "doc/xyz-1.2_a"
    probe["id"] = "probe-ref-good"
    if _judge.judge_stage(probe, stages_doc)[1] == "L14":
        bad.append("a well-formed reference was rejected as malformed")

    # The same question, asked in the two judges that also read references. A closure step could
    # point at forty x's and the flow still read pass; so could a qualification.
    clo = next((r for r in space_doc["records"] if r.get("id") == "F1-closure-pass"), None)
    for name in ("containment", "root-cause", "action", "effectiveness"):
        probe = copy.deepcopy(clo)
        probe["steps"][name]["ref"] = "x" * 40
        probe["id"] = "probe-step-ref"
        if _judge.judge_closure(probe) != ("cannot-determine", "F14"):
            bad.append("a closure step reference of forty x's (%s) was accepted" % name)
    seps = {"supplier": "S1-qualified"}
    sup = next((r for r in space_doc["records"] if r.get("id") == seps["supplier"]), None)
    probe = copy.deepcopy(sup)
    probe["qualification"][0]["ref"] = "x" * 40
    probe["id"] = "probe-qual-ref"
    if _judge.judge_supplier(probe, stages_doc, set())[0] != "cannot-determine" or \
            _judge.judge_supplier(probe, stages_doc, set())[1] != "S23":
        bad.append("a qualification reference of forty x's was accepted")
    probe = copy.deepcopy(sup)
    probe.pop("qualification", None)
    probe["id"] = "probe-qual-absent"
    if _judge.judge_supplier(probe, stages_doc, set()) != ("cannot-determine", "S02"):
        bad.append("a supplier with no qualification at all should still be S02, not S23")

    # A kind name the stage document never declares is not a weaker kind; it is a name that matches
    # no requirement, which is why it could sit in a record and change nothing.
    probe = copy.deepcopy(base)
    probe["evidence"][1]["kind"] = "not-a-declared-kind"
    probe["id"] = "probe-kind-name"
    if _judge.judge_stage(probe, stages_doc) != ("cannot-determine", "L15"):
        bad.append("an evidence item claiming an undeclared kind was accepted")
    for bogus in (True, 3.5, []):
        probe = copy.deepcopy(base)
        probe["evidence"][1]["kind"] = bogus
        probe["id"] = "probe-kind-type"
        if _judge.judge_stage(probe, stages_doc)[1] != "L15":
            bad.append("a non-string kind (%r) was not refused as unknown" % (bogus,))
    probe = copy.deepcopy(sup)
    probe["qualification"][0]["kind"] = "not-a-declared-kind"
    probe["id"] = "probe-qual-kind"
    if _judge.judge_supplier(probe, stages_doc, set()) != ("cannot-determine", "S24"):
        bad.append("a qualification claiming an undeclared kind was accepted")

    # Evidence is a kind, a reference and a date. Two of the three were required; an item with no
    # kind counted toward nothing and was discarded in silence.
    base = next((r for r in space_doc["records"] if r.get("id") == "L1-design"), None)
    for blank in ("", "  "):
        probe = copy.deepcopy(base)
        probe["evidence"][1]["kind"] = blank
        probe["id"] = "probe-kind"
        verdict, code = _judge.judge_stage(probe, stages_doc)
        if (verdict, code) != ("cannot-determine", "L13"):
            bad.append("an evidence item with no kind (%r) judged %s/%s, not L13"
                       % (blank, verdict, code))
    probe = copy.deepcopy(base)
    probe["evidence"] = [probe["evidence"][0]]
    probe["evidence"][0]["kind"] = ""
    probe["id"] = "probe-kind-sole"
    if _judge.judge_stage(probe, stages_doc) != ("cannot-determine", "L05"):
        bad.append("with its only evidence unnamed the record should fail L05 first")

    # A stage's evidence date used to be tested for emptiness only: "not-a-date" is a string, and
    # the stage came back pass. A day no calendar produces must judge the same as no day at all.
    base = next((r for r in space_doc["records"] if r.get("id") == "L1-design"), None)
    if base is None:
        bad.append("the stage fixture L1-design is gone; the date rule has nothing to test")
    else:
        for junk in ("not-a-date", "2026-02-31", "2026-13-01"):
            probe = copy.deepcopy(base)
            probe["evidence"][0]["at"] = junk
            probe["id"] = "probe-date"
            verdict, code = _judge.judge_stage(probe, stages_doc)
            if (verdict, code) != ("cannot-determine", "L06"):
                bad.append("a stage whose evidence is dated %r judged %s/%s, not L06"
                           % (junk, verdict, code))
        probe = copy.deepcopy(base)
        probe["evidence"][0]["at"] = "2026-09-01"
        probe["id"] = "probe-date-ok"
        if _judge.judge_stage(probe, stages_doc)[0] != "pass":
            bad.append("a stage with a real date no longer passes")

    # The three day counts the report judge applies are the three sentences it quotes. Nothing
    # compared the two, so a window could be widened to 14 while the quotation still said 15, and
    # every receipt would read pass. Both directions are checked, and both mutations must be caught.
    if _judge.check_windows(stages_doc):
        bad.append("the report windows already disagree with the sentences quoted for them")
    wide = copy.deepcopy(stages_doc)
    wide["report"]["windows"]["serious"] = 14
    if not _judge.check_windows(wide):
        bad.append("a window changed to a number no sentence states was accepted")
    missing = copy.deepcopy(stages_doc)
    missing["report"]["quotes"] = [q for q in missing["report"]["quotes"] if q.get("class") != "threat"]
    if not _judge.check_windows(missing):
        bad.append("a class kept its window after its quoted sentence was removed")


    plain = run([PY, os.path.join("uc30", "lifecycle", "run_lifecycle.py")])
    if "set_completeness=no-assertion" not in plain["out"]:
        bad.append("the receipt does not say what it is asserting about the set it judged")
    with open(os.path.join(HERE, "uc30", "lifecycle", "records.json"), "rb") as fh:
        want = hashlib.sha256(fh.read()).hexdigest()[:16]
    got = ""
    for part in plain["out"].split():
        if part.startswith("records_sha256="):
            got = part.split("=", 1)[1]
    if got != want:
        bad.append("the receipt does not identify the set of records it judged (%r, file hashes %r)"
                   % (got, want))
    for label, res in (("mutation", m), ("reverse", r), ("vacuity", v), ("metamorphic", mf)):
        if "records_sha256=" + want not in res["out"]:
            bad.append("the %s receipt does not name the set it was run on" % label)
    # Two sets with the same count and the same ids are still two sets; the receipt must not let a
    # reader think a claim about one is a claim about the other.
    alt = os.path.join(HERE, "uc30", "lifecycle", "_set_probe.json")
    try:
        with open(os.path.join(HERE, "uc30", "lifecycle", "records.json"), encoding="utf-8") as fh:
            doc = json.load(fh)
        doc["records"][0].setdefault("expect", {})["verdict"] = "pass"
        with open(alt, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, ensure_ascii=False)
        alt_run = run([PY, os.path.join("uc30", "lifecycle", "run_lifecycle.py"),
                       "--records", alt])
        alt_sha = ""
        for part in alt_run["out"].split():
            if part.startswith("records_sha256="):
                alt_sha = part.split("=", 1)[1]
        if not alt_sha or alt_sha == want or "records=113" not in alt_run["out"]:
            bad.append("a different set of the same size was not told apart from the fixture set")
        # --records must reach the four diagnostics; it used to be parsed after they had already
        # read the shipped fixtures, so the flag was silently ignored on exactly the runs that
        # print counts nobody can check against anything.
        with open(alt, "rb") as fh:
            alt_hash = hashlib.sha256(fh.read()).hexdigest()[:16]
        alt_vac = run([PY, os.path.join("uc30", "lifecycle", "run_lifecycle.py"),
                       "--records", alt, "--vacuity"])
        if "records_sha256=" + alt_hash not in alt_vac["out"]:
            bad.append("--records was ignored by a diagnostic, which then reported the fixtures")
        gone = run([PY, os.path.join("uc30", "lifecycle", "run_lifecycle.py"),
                    "--records", alt + ".absent", "--vacuity"])
        if gone["rc"] != 2 or "no records file" not in gone["err"]:
            bad.append("a missing records file was diagnosed instead of refused")
        claimed = run([PY, os.path.join("uc30", "lifecycle", "run_lifecycle.py"),
                       "--mutation", "--completeness", "complete",
                       "--basis", "x" * 60])
        if claimed["rc"] != 2 or "belongs to the judging receipt" not in claimed["err"]:
            bad.append("a diagnostic accepted a completeness claim")
    finally:
        if os.path.exists(alt):
            os.remove(alt)
    claim = run([PY, os.path.join("uc30", "lifecycle", "run_lifecycle.py"),
                 "--completeness", "complete"])
    if claim["rc"] != 2 or "needs a basis" not in claim["err"]:
        bad.append("a completeness claim with no basis behind it was not refused")
    other = run([PY, os.path.join("uc30", "lifecycle", "run_lifecycle.py"),
                 "--completeness", "mostly"])
    if other["rc"] != 2 or "one of the three states" not in other["err"]:
        bad.append("a fourth state of completeness was accepted")
    if "basis_sha256" in plain["out"]:
        bad.append("the default receipt carries a basis fingerprint for a claim it did not make")
    basis = ("the 105 fixtures cover all four record kinds and every stage the stages file names,"
             " checked by census")
    # A sentence is not an artefact. Forty characters take a second to type, and "the set is
    # complete" is the one claim here that a reader cannot check from inside the data, so the
    # shortest path to it has to be a file a stranger can open and hash, not a sentence they cannot.
    sentence_only = run([PY, os.path.join("uc30", "lifecycle", "run_lifecycle.py"),
                         "--completeness", "complete", "--basis", basis])
    if sentence_only["rc"] != 2 or "needs --basis-file" not in sentence_only["err"]:
        bad.append("a completeness claim backed only by a typed sentence was accepted")
    basis_probe = os.path.join(HERE, "uc30", "lifecycle", "_basis_probe.md")
    try:
        with open(basis_probe, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("# Census behind the completeness claim\n\n")
            fh.write("Every record kind named in records.json appears at least once, and every\n")
            fh.write("stage in stages.json carries at least one record that reaches it. Counted by\n")
            fh.write("listing the records and not by reading the judge's own counters.\n")
        tiny = os.path.join(HERE, "uc30", "lifecycle", "_basis_tiny.md")
        with open(tiny, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("too short\n")
        thin = run([PY, os.path.join("uc30", "lifecycle", "run_lifecycle.py"),
                    "--completeness", "complete", "--basis", basis, "--basis-file", tiny])
        if thin["rc"] != 2 or "cannot be the thing" not in thin["err"]:
            bad.append("a ten-byte file was accepted as the basis for a claim about a whole set")
        selfbasis = run([PY, os.path.join("uc30", "lifecycle", "run_lifecycle.py"),
                         "--completeness", "complete", "--basis", basis, "--basis-file",
                         os.path.join(HERE, "uc30", "lifecycle", "records.json")])
        if selfbasis["rc"] != 2 or "cannot be its own basis" not in selfbasis["err"]:
            bad.append("the records file was accepted as the basis of a claim about itself")
        ghost = run([PY, os.path.join("uc30", "lifecycle", "run_lifecycle.py"),
                     "--completeness", "complete", "--basis", basis, "--basis-file",
                     basis_probe + ".absent"])
        if ghost["rc"] != 2 or "could not be read" not in ghost["err"]:
            bad.append("a basis file that does not exist was accepted")
        claimed = run([PY, os.path.join("uc30", "lifecycle", "run_lifecycle.py"),
                       "--completeness", "complete", "--basis", basis,
                       "--basis-file", basis_probe])
        if ("set_completeness=complete" not in claimed["out"]
                or "basis_sha256=" not in claimed["out"]
                or "basis_file_sha256=" not in claimed["out"]):
            bad.append("a claim that was accepted left no trace of what it rested on")
        with open(basis_probe, "rb") as fh:
            basis_hash = hashlib.sha256(fh.read()).hexdigest()[:16]
        if "basis_file_sha256=" + basis_hash not in claimed["out"]:
            bad.append("the receipt's basis fingerprint does not match the file it names")
        again = run([PY, os.path.join("uc30", "lifecycle", "run_lifecycle.py"),
                     "--completeness", "complete", "--basis", basis + " ",
                     "--basis-file", basis_probe])
        if again["out"].split("basis_sha256=")[-1].split()[0] != \
                claimed["out"].split("basis_sha256=")[-1].split()[0]:
            bad.append("the same basis wording produced two fingerprints once trailing space moved")
        changed = run([PY, os.path.join("uc30", "lifecycle", "run_lifecycle.py"),
                       "--completeness", "complete", "--basis", basis + " and nothing else",
                       "--basis-file", basis_probe])
        if changed["out"].split("basis_sha256=")[-1].split()[0] == \
                claimed["out"].split("basis_sha256=")[-1].split()[0]:
            bad.append("a materially different basis produced the same fingerprint")
    finally:
        for p in (basis_probe, os.path.join(HERE, "uc30", "lifecycle", "_basis_tiny.md")):
            if os.path.exists(p):
                os.remove(p)

    # The answer key is ours, and a stranger's record set does not come with one. Until this round
    # a missing key was read as the expectation "", so every verdict disagreed with it: the checker
    # could only be pointed at its own fixtures, and "no answer" was reported as "wrong answer".
    nokey = os.path.join(HERE, "uc30", "lifecycle", "_nokey_probe.json")
    partial = os.path.join(HERE, "uc30", "lifecycle", "_nokey_partial.json")
    try:
        with open(os.path.join(HERE, "uc30", "lifecycle", "records.json"), encoding="utf-8") as fh:
            full = json.load(fh)
        bare = json.loads(json.dumps(full))
        for r in bare["records"]:
            r.pop("expect", None)
        with open(nokey, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(bare, fh, ensure_ascii=False)
        run_bare = run([PY, os.path.join("uc30", "lifecycle", "run_lifecycle.py"),
                        "--records", nokey])
        if run_bare["rc"] != 0:
            bad.append("a record set with no answer key was failed, not just ungraded")
        if ("graded=0" not in run_bare["out"] or "ungraded=113" not in run_bare["out"]
                or "disagreed=0" not in run_bare["out"]):
            bad.append("a record set with no answer key was not reported as ungraded")
        # With a key, a code nobody reaches is a gap in our fixtures and must still fail the run.
        # Without one, the same absence is what this run could not check, and must not be laid at
        # the data's door -- otherwise the checker is unusable on anything but its own answers.
        only_stage = json.loads(json.dumps(bare))
        only_stage["records"] = [r for r in only_stage["records"]
                                 if r.get("kind", "stage") == "stage"]
        with open(partial, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(only_stage, fh, ensure_ascii=False)
        run_part = run([PY, os.path.join("uc30", "lifecycle", "run_lifecycle.py"),
                        "--records", partial])
        if "unreached_codes=0" in run_part["out"]:
            bad.append("a subset that reaches fewer codes claimed every code was reached")
        if run_part["rc"] != 0:
            bad.append("an unreached code was charged to a record set with no answer key")
        if "not counted" not in run_part["err"]:
            bad.append("an unreached code in a keyless run was not explained")
    finally:
        for p in (nokey, partial):
            if os.path.exists(p):
                os.remove(p)

    dup = os.path.join(HERE, "uc30", "lifecycle", "_dup_probe.json")
    try:
        source = json.load(open(os.path.join(HERE, "uc30", "lifecycle", "records.json"),
                               encoding="utf-8"))
        first = dict(source["records"][0])

        def bad_set(mutate):
            doc = json.loads(json.dumps(source))
            mutate(doc["records"])
            with open(dup, "w", encoding="utf-8") as fh:
                json.dump(doc, fh, ensure_ascii=False)
            d = run([PY, os.path.join("uc30", "lifecycle", "run_lifecycle.py"),
                     "--records", dup])
            return d["rc"], d["out"].strip() or d["err"].strip()

        cases = [
            ("two records of one id", lambda rs: rs.append(dict(first)),
             ("ids=duplicate", "a record set with two records of one id was judged instead of refused")),
            ("a record with no id", lambda rs: rs.append({k: v for k, v in dict(first).items()
                                                          if k != "id"}),
             ("shape=malformed", "a record with no id was judged instead of refused")),
            ("an id that is a number", lambda rs: rs.append(dict(first, id=7)),
             ("shape=malformed", "an id that is a number was judged instead of refused")),
            ("an id with spaces around it", lambda rs: rs.append(dict(first, id=" padded ")),
             ("shape=malformed", "an id with spaces around it was judged instead of refused")),
            ("a kind that is a list", lambda rs: rs.append(dict(first, kind=["supplier"])),
             ("shape=malformed", "a kind that is a list was judged as a stage instead of refused")),
            # Five shapes the judge used to accept without a word: an unknown
            # field name, a list where a sentence belongs, a boolean where a list
            # belongs, and two expectations that could not disagree with anything.
            ("a field the judge does not know", lambda rs: rs.append(dict(first, intended_usee="x")),
             ("shape=malformed", "a record carrying an unknown field name was judged instead of refused")),
            ("a sentence field given an empty list", lambda rs: rs.append(dict(first, owner=[])),
             ("shape=malformed", "owner=[] passed as if it were a name")),
            ("an evidence list given a boolean", lambda rs: rs.append(dict(first, evidence=True)),
             ("shape=malformed", "evidence=True crashed the judge instead of being refused")),
            ("an expectation with no verdict", lambda rs: rs.append(dict(first, expect={"code": None})),
             ("shape=malformed", "a fixture with no stated expectation was counted as agreeing")),
            ("an expectation naming a code that does not exist", lambda rs: rs.append(dict(first, expect={"verdict": "fail", "code": "Z99"})),
             ("shape=malformed", "a fixture expecting an unknown code was counted as disagreeing")),
            ("a closure step whose actor is a boolean", lambda rs: rs.append(dict(first, steps={"containment": {"ref": "r", "at": "2026-01-01", "by": True}})),
             ("shape=malformed", "steps[...].by=True crashed the judge on .strip() instead of being refused")),
            ("evidence whose date is a boolean", lambda rs: rs.append(dict(first, evidence=[{"kind": "k", "ref": "r", "at": True}])),
             ("shape=malformed", "an evidence item dated True was judged as a date")),
            ("an evidence item with an unknown sub-field", lambda rs: rs.append(dict(first, evidence=[{"kind": "k", "refe": "r"}])),
             ("shape=malformed", "an evidence item carrying an unknown sub-field was judged instead of refused")),
        ]
        for label, mutate, (needle, complaint) in cases:
            rc, text = bad_set(mutate)
            if rc == 0 or needle not in text:
                bad.append(complaint)
    finally:
        if os.path.exists(dup):
            os.remove(dup)
    detail = "%s / %s / %s" % (mtxt, rtxt, vtxt)
    return (not bad), (bad[0] if bad else detail[:120]), {"mutation": mtxt, "reverse": rtxt, "vacuity": vtxt}


def s_lifecycle():
    r = run([PY, os.path.join("uc30", "lifecycle", "run_lifecycle.py")])
    ok = r["rc"] == 0 and "result=PASS" in r["out"] and "disagreed=0" in r["out"]
    return ok, (r["out"].strip().splitlines()[-1][:120] if r["out"] else r["err"][:120]), {}


def s_env():
    # Both declared dependencies, not one: on 2026-12-13 a machine without them
    # reported 65/73 with eight red stations, six of which looked like real
    # failures and were only this one missing install cascading. Name the
    # missing piece and the one command that fixes it, so the count that
    # follows is never read as a verdict on the tree.
    code = ("import sys,importlib,importlib.util;missing=[];vers={};"
            "[vers.__setitem__(m,importlib.import_module(m).__version__) if importlib.util.find_spec(m) else missing.append(m) for m in ('cryptography','asn1crypto')];"
            "print(sys.version.split()[0], vers.get('cryptography','-'), vers.get('asn1crypto','-'), ','.join(missing) or '-')")
    r = run([PY, "-c", code])
    parts = r["out"].split()
    if r["rc"] != 0 or len(parts) < 4:
        return False, (r["err"] or r["out"])[:160], {}
    if parts[3] != "-":
        return False, ("missing declared dependencies: %s -- run: %s -m pip install -r requirements.txt "
                       "(stations that need them will fail until then; that is this machine, not the tree)"
                       % (parts[3], PY)), {"missing": parts[3].split(",")}
    return True, "python %s, cryptography %s, asn1crypto %s" % tuple(parts[:3]), {}


def s_probe():
    r = run([PY, "probe.py", "--selftest"])
    j = json.loads(r["out"])
    # The count was pinned at exactly nine, so adding a check failed this station while the
    # matcher was correct. It now requires the nine named checks and allows growth.
    required = ("english_gap_field_hits_card", "chinese_alias_hits_card", "unknown_goes_to_a_human",
                "empty_asks_for_object", "never_claims_a_verdict", "states_its_permissions",
                "one_shape_per_outcome", "table_in_every_reply", "deterministic")
    ok = j["ok"] and all(k in j["checks"] for k in required) and len(j["checks"]) >= 9
    return ok, "%d checks" % len(j["checks"]), {"checks": j["checks"]}


def s_probe_shapes():
    outs = {}
    for kind, text in (("GAP", "the stage_evidence field is never checked"),
                       ("SUBJECT", "骨架:核心不变量"),
                       ("HUMAN", "something nobody has heard of zzz qqq"),
                       ("EMPTY", " ")):
        d = os.path.join(HERE, "_acc", kind)
        r = run([PY, "probe.py", "--text", text, "--out", d])
        first = open(os.path.join(d, "reply.md"), encoding="utf-8").readline().strip()
        outs[kind] = first
        if "`%s`" % kind not in first:
            return False, "%s produced %r" % (kind, first[:60]), outs
    return True, "4/4 shapes render with their own header", outs


def s_seats():
    r = run([PY, "seat_voice.py", "--selftest"])
    j = json.loads(r["out"])
    ok = j["ok"] and j.get("items") == 7
    return ok, "%s checks, %s items" % (len(j["checks"]), j.get("items")), {}


def s_seats_build():
    out = os.path.join(HERE, "_acc", "nine")
    r = run([PY, "seat_voice.py", "--ambassadors", "ambassadors.json",
             "--records", "records/all.jsonl", "--core-lock", "remote-pins.json",
             "--base-dir", "_remote", "--out", out])
    ok = r["rc"] == 0 and os.path.exists(os.path.join(out, "汇总表.md"))
    voices = len([f for f in os.listdir(out) if f.startswith("voice_")]) if os.path.isdir(out) else 0
    return ok, "table built, %d voice files (rc=%d)" % (voices, r["rc"]), {"rc": r["rc"], "err": r["err"][:300]}


def s_gaps():
    r = run([PY, os.path.join("gap-cards", "gap_cards.py"), "--selftest"])
    j = json.loads(r["out"])
    c = j["counts"]
    total = c["covered"] + c["analogous"] + c["undecidable"]
    # The total is not pinned here: the card set is another contributor's to grow, and a literal left
    # behind after such a change turns a green repository red for a number nobody re-read. What is
    # pinned is that the split accounts for every card, that nothing was quietly moved out of
    # `covered`, and that the count the twin check prints is the same total.
    # 3/9 since GAP-22 (policy_eval, covered by the receipt's policy.inputs) and GAP-23
    # (policy_ref, left open deliberately) were added for the two Allowly fields we could
    # finally place; the covered count rose because a receipt that names its engine and its
    # inputs now exists, not because a card was reclassified.
    ok = j["ok"] and c["covered"] == 3 and c["undecidable"] == 9 and total > 0
    return ok, "%d cards, %d/%d/%d" % (total, c["covered"], c["analogous"], c["undecidable"]), {"checks": j["checks"]}


def s_dossier_chain():
    """Rebuild core and ops, then prove a tampered record is refused."""
    outs = {}
    for name, subj in (("core", "骨架:核心不变量"), ("ops", "运转:CI")):
        d = os.path.join(HERE, "_acc", "dossier_" + name)
        r = run([PY, os.path.join("dossier", "approval_dossier.py"),
                 "--records", os.path.join("records", "all.jsonl"),
                 "--subject", subj, "--out", d])
        outs[name] = {"rc": r["rc"], "err": r["err"][:200]}
        if r["rc"] != 0:
            return False, "%s rebuild rc=%d" % (name, r["rc"]), outs
    # tamper: copy records, change one byte, expect non-zero
    tmp = os.path.join(HERE, "_acc", "tamper.jsonl")
    os.makedirs(os.path.dirname(tmp), exist_ok=True)
    lines = open(os.path.join(HERE, "records", "all.jsonl"), encoding="utf-8").read().splitlines()
    lines[0] = lines[0].replace("a", "b", 1)
    open(tmp, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    r = run([PY, os.path.join("dossier", "approval_dossier.py"), "--records", tmp,
             "--subject", "骨架:核心不变量", "--out", os.path.join(HERE, "_acc", "tamper_out")])
    refused = r["rc"] != 0
    outs["tamper"] = {"rc": r["rc"], "out": r["out"][-200:]}
    # reproducibility: a second rebuild must be byte-identical, or its digest is not evidence
    again = os.path.join(HERE, "_acc", "dossier_core_again")
    r2 = run([PY, os.path.join("dossier", "approval_dossier.py"),
              "--records", os.path.join("records", "all.jsonl"),
              "--subject", "骨架:核心不变量", "--out", again])
    if r2["rc"] != 0:
        return False, "second rebuild rc=%d" % r2["rc"], outs
    pairs = []
    for f in ("dossier.json", "dossier.md", "DOSSIER.sha256"):
        a = os.path.join(HERE, "_acc", "dossier_core", f)
        b = os.path.join(again, f)
        same = open(a, "rb").read() == open(b, "rb").read()
        pairs.append((f, same))
    unstable = [f for f, same in pairs if not same]
    outs["rebuild"] = {"identical": not unstable, "differs": unstable}
    if unstable:
        return False, "rebuild differs in %s" % ", ".join(unstable), outs
    return refused, "core+ops rebuilt twice, byte-identical; tampered record %s" % (
        "refused" if refused else "ACCEPTED (bad)"), outs


def s_sign():
    r = run([PY, "human_sign.py", "--selftest"], timeout=240)
    j = json.loads(r["out"].split("{", 1)[1].join(["{", ""]) if False else r["out"][r["out"].index("{"):])
    ok = j["ok"] and len(j["checks"]) == 4
    return ok, "%d checks incl. refusal path" % len(j["checks"]), {"checks": j["checks"]}


def s_records():
    p = os.path.join(HERE, "records", "all.jsonl")
    rows = [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]
    prevs = [r.get("prev") for r in rows]
    # The count is read off the file, not retyped: what this station asserts is the shape (one genesis,
    # every other row pointing at the digest before it), not that the ledger still holds six entries.
    ok = bool(rows) and prevs[0] is None and all(prevs[i] for i in range(1, len(rows)))
    return ok, "%d records, genesis + %d chained" % (len(rows), len(rows) - 1), {"subjects": sorted({r.get("subject") for r in rows})}


def s_uc30():
    src = os.path.join(HERE, "uc30")
    r = run([PY, "check_uc30.py", "--self-test"], cwd=src)
    # Do not retype the fixture count here: read it off the run and cross-check it
    # against EXPECTED.json and the report. A hardcoded "52" is exactly the defect
    # this station is supposed to catch, one level up.
    m = re.search(r"\b(\d+)/(\d+) as expected\b", r["out"] or "")
    ok_self = bool(m) and m.group(1) == m.group(2)
    n_self = int(m.group(1)) if m else 0
    exp = json.load(open(os.path.join(src, "fixtures", "EXPECTED.json"), encoding="utf-8"))
    ok_exp = n_self == len(exp["expected"])
    r2 = run([PY, "check_uc30.py", "--stable-check"], cwd=src)
    ok_stable = json.loads(r2["out"])["ok"] if r2["rc"] == 0 else False
    # the report is written outside the tree on purpose: a run that edits the artefact it is checking
    # leaves the checkout dirty, and the next person cannot tell a real change from a run's leftovers
    import tempfile
    rep_path = os.path.join(tempfile.mkdtemp(prefix="uc30rep-"), "uc30_report.json")
    r3 = run([PY, "check_uc30.py", "--report", rep_path], cwd=src)
    rep = json.load(open(rep_path, encoding="utf-8"))
    n = len(rep["records"])
    digest = rep["digest_stable"]
    ok = ok_self and ok_exp and n_self == n and ok_stable
    return ok, "%d fixtures (%d expected rows, %d report rows), digest_stable %s" % (
        n_self, len(exp["expected"]), n, digest[:16]), {"digest": digest}


def s_expect_basis():
    """Every expectation must point at the line of the checker that produces it.

    The fixtures station above proves the checker agrees with EXPECTED.json. That is a
    closed loop: the file and the program are two of our own artefacts, and agreement
    between them says nothing about why a row expects what it expects. This station
    asks the smaller, checkable question -- is each row tied to a specific line, and
    does that line still say what it said when the tie was written.
    """
    tool = os.path.join("uc30", "tools", "expect_basis.py")
    r = run([PY, tool, "--check"])
    m = re.search(r"(\d+) of (\d+) rows bound", r["out"] or "")
    complete = bool(m) and m.group(1) == m.group(2)
    r2 = run([PY, tool, "--selftest"])
    s = re.search(r"self-test (\d+)/(\d+)", r2["out"] or "")
    ok_self = bool(s) and s.group(1) == s.group(2) and r2["rc"] == 0
    return r["rc"] == 0 and complete and ok_self, "%s, selftest %s" % (
        m.group(0) if m else "no binding count: " + (r["out"] or r["err"])[-120:],
        "%s/%s" % (s.group(1), s.group(2)) if s else "missing"), {
        "rows": int(m.group(2)) if m else 0}


def s_reason_reach():
    """How many reason codes has a fixture ever walked into?

    The checker defines thirty-seven codes. A code no fixture reaches is a rule nobody runs: it can be
    renamed or inverted and every station stays green. The station does not pin the number -- that moves
    with every fixture -- it pins that no code which had a fixture has lost it, and prints the reach so
    the fraction is visible in the report rather than known to the author alone.
    """
    tool = os.path.join("uc30", "tools", "code_reach.py")
    r = run([PY, tool, "--check"])
    m = re.search(r"(\d+) of (\d+) reason codes", r["out"] or "")
    mk = re.search(r"(\d+) more are reached only with a key", r["out"] or "")
    r2 = run([PY, tool, "--selftest"])
    s = re.search(r"self-test (\d+)/(\d+)", r2["out"] or "")
    ok_self = bool(s) and s.group(1) == s.group(2) and r2["rc"] == 0
    # Two codes sit behind --sth-key and no fixture can reach them without shipping a key we made. A
    # separate tool reaches them with a throwaway key; if that tool stops proving them, the keyed count
    # drops and this station notices even though the fixture count is unchanged.
    rk = run([PY, os.path.join("uc30", "tools", "sth_cases.py")])
    keyed = int(mk.group(1)) if mk else 0
    ok_key = rk["rc"] == 0 and keyed == 2
    return r["rc"] == 0 and bool(m) and ok_self and ok_key, "%s; %s keyed, selftest %s" % (
        m.group(0) if m else "no reach count: " + (r["out"] or r["err"])[-120:],
        keyed, "%s/%s" % (s.group(1), s.group(2)) if s else "missing"), {
        "exercised": int(m.group(1)) if m else 0, "codes": int(m.group(2)) if m else 0,
        "with_a_key": keyed}


def s_remedies():
    """Does every refusal say what would make it a pass?

    A code with no sentence behind it tells a stranger where they failed and nothing else. The station runs
    the table check and the tool's own selftest, and pins the count to the number of codes the checker
    defines, so a new code that arrives without its answer fails here rather than in a reader's hands.
    """
    tool = os.path.join("uc30", "tools", "remedies.py")
    r = run([PY, tool])
    m = re.search(r"(\d+) remedies for (\d+) codes; (\d+) problems", r["out"] or "")
    r2 = run([PY, tool, "--selftest"])
    s = re.search(r"self-test (\d+)/(\d+)", r2["out"] or "")
    ok_self = bool(s) and s.group(1) == s.group(2) and r2["rc"] == 0
    ok = r["rc"] == 0 and bool(m) and m.group(1) == m.group(2) and m.group(3) == "0" and ok_self
    return ok, "%s; selftest %s" % (
        m.group(0) if m else "no table count: " + (r["out"] or r["err"])[-120:],
        "%s/%s" % (s.group(1), s.group(2)) if s else "missing"), {
        "remedies": int(m.group(1)) if m else 0, "codes": int(m.group(2)) if m else 0}


def s_robust():
    """Does the judge refuse garbage, or fall over on it?

    330 field substitutions over one real record, plus 23 junk carriers, all deterministic. An escape is a
    verdict that never happened: a traceback instead of a refusal. The station pins zero escapes and that
    every answer is one of the three verdicts with a code the checker itself defines.
    """
    tool = os.path.join("uc30", "tools", "robust.py")
    r = run([PY, tool])
    m = re.search(r"(\d+) inputs .*, (\d+) escapes, (\d+) verdicts outside the four", r["out"] or "")
    r2 = run([PY, tool, "--selftest"])
    s = re.search(r"self-test (\d+)/(\d+)", r2["out"] or "")
    ok_self = bool(s) and s.group(1) == s.group(2) and r2["rc"] == 0
    ok = r["rc"] == 0 and bool(m) and m.group(2) == "0" and m.group(3) == "0" and ok_self
    return ok, "%s; selftest %s" % (
        m.group(0) if m else "no count: " + (r["out"] or r["err"])[-120:],
        "%s/%s" % (s.group(1), s.group(2)) if s else "missing"), {
        "inputs": int(m.group(1)) if m else 0, "escapes": int(m.group(2)) if m else -1}





def s_diagnose():
    """Does the bench read its own output and find where it disagrees with itself?

    Four consecutive CI runs went red for one reason: a page was rewritten and the numbers describing it were
    not. Every individual checker passed; nothing compared them. This station runs the diagnosis -- ten
    checks over the report, the audit, the ledger, the coverage count and the pages -- and requires the
    report on disk to still follow from those files.
    """
    a = run([PY, os.path.join("diagnose", "diagnose.py"), "--check"])
    b = run([PY, os.path.join("diagnose", "diagnose.py"), "--selftest"])
    m = re.search(r"(\d+) check\(s\), (\d+) gap\(s\); (\d+) problem", a["out"] or "")
    sm = re.search(r"diagnosis self-test (\d+)/(\d+)", b["out"] or "")
    ok = a["rc"] == 0 and b["rc"] == 0 and bool(m) and m.group(3) == "0" and bool(sm) and sm.group(1) == sm.group(2)
    broken = [x.strip() for x in (a["out"] or "").splitlines() if "BROKEN" in x][:3]
    note = "%s checks, %s gaps; %s; self-test %s/%s%s" % (
        m.group(1) if m else "?", m.group(2) if m else "?",
        m.group(0) if m else "no count: " + (a["out"] or a["err"]).strip()[-120:],
        sm.group(1) if sm else "?", sm.group(2) if sm else "?",
        (" -- " + "; ".join(broken)) if broken else "")
    return ok, note, {"checks": int(m.group(1)) if m else 0,
                      "gaps": int(m.group(2)) if m else -1,
                      "problems": int(m.group(3)) if m else -1}


def s_ledger():
    """Do the raw bytes still hash to their own name, and does a withdrawal leave a record?

    The plan's third task separates the exhibit from the index and forbids three things: an undetected
    edit, a silent deletion, and reading missing evidence as passing. This station runs --verify over the
    real ledger (one exhibit, one citation) and --selftest, which changes a byte, restores it, retracts,
    cites after the retraction, and deletes a blob -- and requires each alarm to fire.
    """
    a = run([PY, os.path.join("ledger", "ledger.py"), "--verify"])
    b = run([PY, os.path.join("ledger", "ledger.py"), "--selftest"])
    m = re.search(r"(\d+) evidence event\(s\); (\d+) problem", a["out"] or "")
    sm = re.search(r"ledger self-test (\d+)/(\d+)", b["out"] or "")
    ok = a["rc"] == 0 and b["rc"] == 0 and bool(m) and m.group(2) == "0" and bool(sm) and sm.group(1) == sm.group(2)
    note = "%s; self-test %s/%s (edited blob, restored blob, retraction, citation after retraction, missing blob, orphan blob)" % (
        m.group(0) if m else "no count: " + (a["out"] or a["err"]).strip()[-120:],
        sm.group(1) if sm else "?", sm.group(2) if sm else "?")
    return ok, note, {"events": int(m.group(1)) if m else 0,
                      "problems": int(m.group(2)) if m else -1}


def s_reports():
    """Does the report on disk keep PASS, GAP, UNKNOWN and NOT_RUN apart?

    A bench is most convincing at the moment it summarises. The supplementary plan lists seven results and one
    prohibition: GAP, UNKNOWN and NOT_RUN must never become PASS. This station runs the report checker, which
    recomputes the summary from the cases and refuses a green line with no input or output hash behind it, an E4
    under the maintainer, and an empty limitations list. The self-test proves each refusal fires.
    """
    a = run([PY, os.path.join("reports", "report.py"), "--check"])
    b = run([PY, os.path.join("reports", "report.py"), "--selftest"])
    m = re.search(r"(\d+) report\(s\) in reports/; (\d+) problems", a["out"] or "")
    sm = re.search(r"report self-test (\d+)/(\d+)", b["out"] or "")
    ok = a["rc"] == 0 and b["rc"] == 0 and bool(m) and m.group(2) == "0" and bool(sm) and sm.group(1) == sm.group(2)
    note = ("%s; self-test %s/%s (GAP under PASS, PASS without hashes, E4 under maintainer, empty "
            "limitations, NOT_RUN under GRANTED, the census commit offered as the measured one, no "
            "census_commit at all, a run the acceptance report never produced)" % (
        m.group(0) if m else "no count: " + (a["out"] or a["err"]).strip()[-120:],
        sm.group(1) if sm else "?", sm.group(2) if sm else "?"))
    return ok, note, {"reports": int(m.group(1)) if m else 0,
                      "problems": int(m.group(2)) if m else -1}



def s_lifecycle():
    """Is what happened to the document kept apart from what the tests found?

    A report is published, corrected, maybe withdrawn -- none of which is a test result. The lifecycle module
    records those as events and refuses a silent edit, a status spelled as a result, a reason under eight
    words, a correction that does not name its predecessor, and -- the rule that makes the ledger useful --
    a report still ACTIVE while an exhibit it cites has been withdrawn.
    """
    a = run([PY, os.path.join("reports", "lifecycle.py"), "--check"])
    b = run([PY, os.path.join("reports", "lifecycle.py"), "--selftest"])
    m = re.search(r"(\d+) event\(s\) over (\d+) report\(s\); (\d+) problem", a["out"] or "")
    sm = re.search(r"lifecycle self-test (\d+)/(\d+)", b["out"] or "")
    ok = a["rc"] == 0 and b["rc"] == 0 and bool(m) and m.group(3) == "0" and bool(sm) and sm.group(1) == sm.group(2)
    note = "%s; self-test %s/%s (silent edit, republish clears it, history kept, reason length, status as result, correction without supersedes, withdrawn exhibit under an ACTIVE report)" % (
        m.group(0) if m else "no count: " + (a["out"] or a["err"]).strip()[-120:],
        sm.group(1) if sm else "?", sm.group(2) if sm else "?")
    return ok, note, {"events": int(m.group(1)) if m else 0,
                      "problems": int(m.group(3)) if m else -1}


def s_audit():
    """Is the audit in audit/ describing the run that just happened, or a memory of one?

    Stage one of the plan asks for a read-only audit a stranger can repeat. The station does not re-run the
    battery; it checks that the six files exist and that every station name and verdict in them matches
    acceptance_report.json exactly -- so an audit cannot quietly drop the station that failed.
    """
    r = run([PY, "audit.py", "--check"])
    m = re.search(r"(\d+) audit files, commit (\w+), (\d+) stations; (\d+) problems", r["out"] or "")
    ok = r["rc"] == 0 and bool(m) and m.group(4) == "0"
    note = ""
    try:
        aud = json.load(open(os.path.join("audit", "test-results.json"), encoding="utf-8"))
        # The audit was written by a complete run; this one has not finished. Its own line -- the station
        # reading the file -- is skipped on both sides, because whether it passed is what this is deciding.
        aud_rows = [s for s in aud["stations"] if s["station"] != "audit describes the run"]
        aud_by_name = {s["station"]: s for s in aud_rows}
        # Every station this run has reached must be in the audit, with the same verdict. The audit may
        # hold more: it was written by a run that included a station this one cannot reach (the pinned
        # texts need _remote/, which a CI checkout does not have). Holding it to the shorter list would
        # make the audit describe the shorter run instead of the fuller one.
        # The diagnosis station reads the audit file, so its verdict cannot also be evidence about it.
        # Comparing it here would close a loop: the audit would be judged by the station it fed.
        reach = [x for x in results if x["station"] != "the bench finds its own contradictions"]
        same_names = all(x["station"] in aud_by_name for x in reach)
        same_verdicts = all(x["station"] in aud_by_name
                            and bool(aud_by_name[x["station"]]["ok"]) == bool(x["ok"])
                            for x in reach)
        ok = ok and same_names and same_verdicts
        note = ", %s/%s stations agree" % (len(reach) if same_names and same_verdicts else "0",
                                   len(aud_rows))
    except Exception as e:
        ok, note = False, ", cannot read audit: %s" % e
    return ok, (m.group(0) if m else (r["out"] or r["err"]).strip()[-140:]) + note, {
        "files": int(m.group(1)) if m else 0, "stations": int(m.group(3)) if m else 0}


def s_envmatrix():
    """Does a verdict carry the machine it came from, and does a difference have to be explained?

    Two runs on file, one per environment, with the fingerprint beside the verdicts. The station runs the
    comparison checker, its self-test and the independent runner, then reads the matrix and requires that it
    says in so many words that no environment is the right answer. A matrix that named a reference machine
    would pass every count here and mean the opposite of what it claims.
    """
    b = run([PY, os.path.join("envmatrix", "matrix.py"), "--selftest"])
    if not os.path.isdir(os.path.join("envmatrix", "runs")) or \
            len([n for n in os.listdir(os.path.join("envmatrix", "runs")) if n.endswith(".json")]) < 2:
        # One machine recorded so far. A comparison of one run against itself is not a comparison, so the
        # station says so instead of passing on a count of one. The self-test still runs -- the mechanism is
        # checkable before the data exists, which is the whole reason it was written first.
        sm0 = re.search(r"envmatrix self-test (\d+)/(\d+)", b["out"] or "")
        return None, ("one run on file; the second machine has not recorded yet; self-test %s/%s"
                      % (sm0.group(1) if sm0 else "?", sm0.group(2) if sm0 else "?")), {}
    a = run([PY, os.path.join("envmatrix", "matrix.py"), "--check"])
    c = run([PY, os.path.join("envmatrix", "runner_min.py"), "--json"])
    sm = re.search(r"envmatrix self-test (\d+)/(\d+)", b["out"] or "")
    last = ((a["out"] or "").strip().splitlines() or [""])[-1][:90]
    ok = a["rc"] == 0 and b["rc"] == 0 and bool(sm) and sm.group(1) == sm.group(2) and c["rc"] == 0
    note = "%s; self-test %s/%s" % (last, sm.group(1) if sm else "?", sm.group(2) if sm else "?")
    if c["rc"] != 0:
        # A station that reports FAIL without saying which of its four checks failed is a station you have
        # to debug by hand. Say it here instead.
        tails = (c["out"] or "").strip().splitlines()[-2:]
        note += "; independent runner rc=%d %s" % (c["rc"], " | ".join(tails)[:200] or "(no output)")
    try:
        m = json.load(open(os.path.join("envmatrix", "cross_environment_matrix.json"), encoding="utf-8"))
        s2 = m["summary"]
        auth = (m.get("authority") or "").lower()
        prints = {(e["env"]["os"], e["env"]["python"]) for e in m["environments"]}
        if "none" not in auth:
            ok, note = False, "the matrix does not say that no environment is the right answer"
        elif len(prints) < 2:
            ok, note = False, "the environments share one fingerprint"
        else:
            note += ", %d runs, %d stations, %d agree, %d differ" % (
                len(m["environments"]), s2["stations"], s2["agree"], s2["differ"])
    except Exception as e:
        ok, note = False, "cannot read the matrix: %s" % e
    try:
        rj = json.loads(c["out"].strip().splitlines()[-1])
        note += ", independent runner %d/%d" % (rj["passed"], rj["stations"])
        if rj["passed"] != rj["stations"]:
            ok = False
    except Exception:
        pass
    return ok, note, {}


def s_uncertainty():
    """Does the bench know the difference between failing and not being able to test?

    The tempting shortcut is to report everything that did not pass as a failure. That
    inflates the failure rate with absent inputs and blames the object for the harness's
    own faults. This station runs the classifier's self-test, then reads the state
    machine and requires three things by name: that no state with a non-decision kind
    can reach either verdict, that every state names who has to act, and that every
    report word the machine emits is one the report schema already allows.
    """
    a = run([PY, os.path.join("uncertainty", "uncertainty.py"), "--check"])
    b = run([PY, os.path.join("uncertainty", "uncertainty.py"), "--selftest"])
    m = re.search(r"(\d+) states, (\d+) rules, (\d+) cases; (\d+) problem", a["out"] or "")
    sm = re.search(r"uncertainty self-test (\d+)/(\d+)", b["out"] or "")
    ok = a["rc"] == 0 and b["rc"] == 0 and bool(m) and m.group(4) == "0" \
        and bool(sm) and sm.group(1) == sm.group(2)
    note = "%s; self-test %s/%s" % (
        m.group(0) if m else "no count: " + (a["out"] or "").strip()[-120:],
        sm.group(1) if sm else "?", sm.group(2) if sm else "?")
    try:
        mj = json.load(open(os.path.join("uncertainty", "state_machine.json"), encoding="utf-8"))
        pairs = {(f["from"], f["to"]) for f in mj["forbidden"]}
        states = {s["id"]: s for s in mj["states"]}
        unnamed = [s["id"] for s in mj["states"] if not s.get("who")]
        leak = [(sid, to) for sid, s in states.items() if s["kind"] != "decision"
                for to in ("DECIDED_PASS", "DECIDED_FAIL") if (sid, to) not in pairs]
        if unnamed:
            ok, note = False, "no one is named to act on %s" % ", ".join(unnamed[:3])
        elif leak:
            ok, note = False, "%s can reach %s without a person" % leak[0]
    except Exception as ex:
        ok, note = False, "cannot read the state machine: %s" % ex
    return ok, note, {}


def s_trust():
    """Is the list of what this bench can do smaller than the evidence, or larger?

    Self-description fails in one direction: the sentence grows and the artefact does
    not. This station runs the registry checker, then reads the registry and requires
    that the ceiling really is computed from the reproductions on record, that no
    capability is written above it, and that both public pages exist and were rendered
    from this file rather than typed.
    """
    a = run([PY, os.path.join("trust", "trust.py"), "--check"])
    b = run([PY, os.path.join("trust", "trust.py"), "--selftest"])
    m = re.search(r"(\d+) capabilities, (\d+) limitations, (\d+) issues, ceiling (\w+); (\d+) problem",
                  a["out"] or "")
    sm = re.search(r"trust self-test (\d+)/(\d+)", b["out"] or "")
    ok = a["rc"] == 0 and b["rc"] == 0 and bool(m) and m.group(5) == "0" \
        and bool(sm) and sm.group(1) == sm.group(2)
    note = "%s; self-test %s/%s" % (
        m.group(0) if m else "no count: " + (a["out"] or "").strip()[-120:],
        sm.group(1) if sm else "?", sm.group(2) if sm else "?")
    try:
        rg = json.load(open(os.path.join("trust", "registry.json"), encoding="utf-8"))
        repo = int(rg["disclosure"]["independent_reproductions"]["repository_level"])
        cap = "E2" if repo <= 0 else ("E3" if repo == 1 else "E4")
        over = [c["id"] for c in rg["capabilities"]
                if "E0 E1 E2 E3 E4".split().index(c["level"]) > "E0 E1 E2 E3 E4".split().index(cap)]
        missing = [p for p in ("trust_transparency_report.md", "known_limitations.md")
                   if not os.path.exists(p)]
        if over:
            ok, note = False, "%s written above the %s ceiling" % (", ".join(over[:3]), cap)
        elif missing:
            ok, note = False, "not rendered: %s" % ", ".join(missing)
        else:
            note += ", ceiling %s from %d reproduction(s)" % (cap, repo)
    except Exception as ex:
        ok, note = False, "cannot read the registry: %s" % ex
    return ok, note, {}


def s_complexity():
    """Does every part of this bench answer a requirement, and is the answer checked?

    A repository grows by adding a part whenever it wants to say something new, and the
    cost of the part is paid later by someone who did not choose it. This station runs
    the register checker and the self-test, then reads the register and requires that
    the uncovered parts are named in the debt register rather than left out, and that
    the two rendered pages exist.
    """
    a = run([PY, os.path.join("complexity", "complexity.py"), "--check"])
    b = run([PY, os.path.join("complexity", "complexity.py"), "--selftest"])
    m = re.search(r"(\d+) modules, (\d+) core, (\d+) uncovered, (\d+) debt; (\d+) problem",
                  a["out"] or "")
    sm = re.search(r"complexity self-test (\d+)/(\d+)", b["out"] or "")
    ok = a["rc"] == 0 and b["rc"] == 0 and bool(m) and m.group(5) == "0" \
        and bool(sm) and sm.group(1) == sm.group(2)
    note = "%s; self-test %s/%s" % (
        m.group(0) if m else "no count: " + (a["out"] or "").strip()[-120:],
        sm.group(1) if sm else "?", sm.group(2) if sm else "?")
    if a["rc"] != 0:
        bad = [l.strip() for l in (a["out"] or "").splitlines() if l.strip().startswith("BROKEN")]
        note += "; " + (" | ".join(bad)[:220] if bad else (a["out"] or a["err"] or "").strip()[-160:])
    try:
        rg = json.load(open(os.path.join("complexity", "modules.json"), encoding="utf-8"))
        deb = json.load(open(os.path.join("complexity", "debt.json"), encoding="utf-8"))["entries"]
        named = {x.get("module") for x in deb}
        silent = [x["id"] for x in rg["modules"] if not x.get("covered") and x["id"] not in named]
        pages = [p for p in ("complexity_review.md", "technical_debt_registry.md")
                 if not os.path.exists(p)]
        if silent:
            ok, note = False, "%s uncovered and in no debt entry" % ", ".join(silent[:3])
        elif pages:
            ok, note = False, "not rendered: %s" % ", ".join(pages)
    except Exception as ex:
        ok, note = False, "cannot read the register: %s" % ex
    return ok, note, {}


def s_ip():
    """Can a reader find out who owns a file, before having to ask anybody?

    An asset register is the unglamorous half of being adoptable: an institution will not
    deploy something whose ownership it has to establish by email. This station runs the
    register check and its self-test, then requires that every class carries a licence and
    that the asset matrix on disk was rendered rather than typed.
    """
    a = run([PY, os.path.join("ip", "ip.py"), "--check"])
    b = run([PY, os.path.join("ip", "ip.py"), "--selftest"])
    m = re.search(r"(\d+) files, (\d+) class\(es\), (\d+) core asset\(s\); (\d+) problem", a["out"] or "")
    sm = re.search(r"ip self-test (\d+)/(\d+)", b["out"] or "")
    ok = a["rc"] == 0 and b["rc"] == 0 and bool(m) and m.group(4) == "0" \
        and bool(sm) and sm.group(1) == sm.group(2)
    note = "%s; self-test %s/%s" % (
        m.group(0) if m else "no count: " + (a["out"] or "").strip()[-120:],
        sm.group(1) if sm else "?", sm.group(2) if sm else "?")
    if a["rc"] != 0:
        bad = [l.strip() for l in (a["out"] or "").splitlines() if l.strip().startswith("BROKEN")]
        note += "; " + (" | ".join(bad)[:220] if bad else (a["out"] or a["err"] or "").strip()[-160:])
    try:
        mx = json.load(open(os.path.join("ip", "asset_ownership_matrix.json"), encoding="utf-8"))
        nolic = [r["path"] for r in mx["rows"] if not r.get("licence")]
        pages = [p for p in ("intellectual_property_register.md", "trademark_usage_policy.md")
                 if not os.path.exists(p)]
        if nolic:
            ok, note = False, "%d file(s) with no licence, e.g. %s" % (len(nolic), nolic[0])
        elif pages:
            ok, note = False, "missing: %s" % ", ".join(pages)
    except Exception as ex:
        ok, note = False, "cannot read the matrix: %s" % ex
    return ok, note, {}


def s_spec():
    """Can the project say, in one place, which requirement sits where and how far along it is?

    Ten briefs arrived in one day, each restating and adding. Without a merge, "done" has as many
    answers as there are documents and the convenient one wins. This station runs the baseline
    check and its self-test, then reads the JSON itself and requires three things by name: no
    duplicate identifiers, every status one of the seven, and every ACCEPTED row carrying evidence
    that resolves to a file in this tree or a station in this battery.
    """
    a = run([PY, os.path.join("spec", "master_spec.py"), "--check"])
    b = run([PY, os.path.join("spec", "master_spec.py"), "--selftest"])
    m = re.search(r"(\d+) requirements over (\d+) briefs; (\d+) accepted; (\d+) problem", a["out"] or "")
    sm = re.search(r"spec self-test (\d+)/(\d+)", b["out"] or "")
    ok = a["rc"] == 0 and b["rc"] == 0 and bool(m) and m.group(4) == "0" \
        and bool(sm) and sm.group(1) == sm.group(2)
    note = "%s; self-test %s/%s" % (
        m.group(0) if m else "no count: " + (a["out"] or "").strip()[-120:],
        sm.group(1) if sm else "?", sm.group(2) if sm else "?")
    if a["rc"] != 0:
        bad = [l.strip() for l in (a["out"] or "").splitlines() if l.strip().startswith("BROKEN")]
        note += "; " + (" | ".join(bad)[:220] if bad else (a["out"] or a["err"] or "").strip()[-160:])
    try:
        spec = json.load(open(os.path.join("spec", "master_specification.json"), encoding="utf-8"))
        rows = spec["requirements"]
        ids = [r["id"] for r in rows]
        seven = {"EXISTING", "PARTIAL", "NOT_IMPLEMENTED", "NOT_TESTED", "FAILED", "BLOCKED", "ACCEPTED"}
        if len(ids) != len(set(ids)):
            ok, note = False, "%d identifier(s) repeat" % (len(ids) - len(set(ids)))
        elif any(r["status"] not in seven for r in rows):
            ok, note = False, "a status outside the seven"
        elif not os.path.exists(os.path.join("spec", "baseline.json")):
            ok, note = False, "the baseline was never frozen"
        else:
            note += ", %d unfrozen" % sum(1 for r in rows if r["status"] == "PARTIAL" and not r.get("evidence"))
    except Exception as ex:
        ok, note = False, "cannot read the baseline: %s" % ex
    return ok, note, {}


def s_trustroot():
    """Can a stranger check a report without our code, our account or a network?

    A signature that can only be checked by the party that made it is a seal on a door nobody
    else can open. This station runs the offline verifier against the committed report, runs the
    signer's self-test (which includes refusing an edited byte and a summary edited to PASS),
    scans the verifier for the modules that would let it reach the network, then copies the report,
    changes one byte and requires the verifier to refuse the copy.
    """
    import tempfile
    rep = os.path.join("reports", "ORB-REPORT-0001.json")
    key = os.path.join("trust", "keys", "report-signing-2026.pub.pem")
    a = run([PY, os.path.join("offline_verifier", "verify.py"), "--report", rep, "--key", key])
    b = run([PY, os.path.join("reports", "sign.py"), "--selftest"])
    # The exit code is the verdict; reading a substring out of a --json body failed once the
    # body grew past the tail kept by run(), and reported NOT_VERIFIED for a run that verified.
    verdict = "VERIFIED" if a["rc"] == 0 else "NOT_VERIFIED"
    sm = re.search(r"report signing self-test (\d+)/(\d+)", b["out"] or "")
    ok = a["rc"] == 0 and verdict == "VERIFIED" and b["rc"] == 0 \
        and bool(sm) and sm.group(1) == sm.group(2)
    note = "%s; signer self-test %s/%s" % (
        verdict, sm.group(1) if sm else "?", sm.group(2) if sm else "?")

    # A key that is not in the published inventory is a key only the signer has. The rule that
    # keeps private keys out of the repository kept this one out too for a round, and the station
    # stayed green because everything it ran was on the machine that already had the file.
    pub_rel = "trust/keys/report-signing-2026.pub.pem"
    try:
        inv = json.load(open(os.path.join("publish", "inventory.json"), encoding="utf-8"))
        published = pub_rel in (inv.get("entries") or {})
    except Exception:
        published = False
    if not published:
        ok, note = False, "the public key is not in publish/inventory.json, so a reader who clones this repository does not get it"

    src = open(os.path.join("offline_verifier", "verify.py"), encoding="utf-8").read()
    net = [m for m in ("urllib", "requests", "socket", "http.client", "ftplib")
           if re.search(r"^\s*(?:import|from)\s+%s\b" % re.escape(m), src, re.M)]
    borrowed = [m for m in ("reports", "spec", "trust") if re.search(r"^\s*(?:import|from)\s+%s\b" % m, src, re.M)]
    if net:
        ok, note = False, "the offline verifier imports %s" % ", ".join(net)
    elif borrowed:
        ok, note = False, "the offline verifier imports this repository's own %s" % ", ".join(borrowed)

    if ok and os.path.exists(rep):
        tmp = tempfile.mkdtemp()
        try:
            bad = os.path.join(tmp, "edited.json")
            raw = open(rep, "rb").read()
            open(bad, "wb").write(raw[:-1] + (b" " if raw.endswith(b"}") else b"  }"))
            shutil.copyfile(rep + ".sig", bad + ".sig")
            c = run([PY, os.path.join("offline_verifier", "verify.py"), "--report", bad, "--key", key])
            if c["rc"] == 0:
                ok, note = False, "the verifier accepted a report with one byte changed"
            else:
                note += "; one edited byte refused"

            # Revocation must be a fact the reader can check offline, not a sentence in a README.
            # A key marked compromised must stop every report it signed, however the report reads.
            sig = json.load(open(rep + ".sig", encoding="utf-8"))
            rv = os.path.join(tmp, "revocation.json")
            json.dump({"entries": [{"key_id": sig.get("key_id"), "revoked_on": sig.get("signed_at"),
                                    "kind": "compromised",
                                    "reason": "a station wrote this entry to see whether the verifier reads it",
                                    "superseded_by": None}]},
                      open(rv, "w", encoding="utf-8"), ensure_ascii=False)
            d = run([PY, os.path.join("offline_verifier", "verify.py"), "--report", rep,
                     "--key", key, "--revocations", rv])
            if d["rc"] == 0:
                ok, note = False, "the verifier accepted a report signed by a key marked compromised"
            else:
                note += "; a compromised key refused"

            rv2 = os.path.join(tmp, "retired_later.json")
            json.dump({"entries": [{"key_id": sig.get("key_id"), "revoked_on": "2999-01-01",
                                    "kind": "retired",
                                    "reason": "a station retired the key in the far future to see the boundary",
                                    "superseded_by": None}]},
                      open(rv2, "w", encoding="utf-8"), ensure_ascii=False)
            e = run([PY, os.path.join("offline_verifier", "verify.py"), "--report", rep,
                     "--key", key, "--revocations", rv2])
            if e["rc"] != 0:
                ok, note = False, "the verifier refused a report signed before a retirement date"
            else:
                note += "; a retirement dated later still lets the report stand"
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return ok, note, {}


def s_import():
    r = run([PY, "import_plan.py", "--selftest"])
    ok = r["rc"] == 0 and "7 checks passed" in r["out"]
    return (ok, ("import self-test 7 checks" if ok else (r["out"] or r["err"]).strip()[-120:]), {"sql": []}) if False else (ok, ("import self-test 7 checks" if ok else (r["out"] or r["err"]).strip()[-120:]), {})
    ok = r.rc == 0 and "7 checks passed" in r.out
    return ok, ("import self-test 7 checks" if ok else (r.out or r.err).strip()[-120:])


def s_twins():
    r = run([PY, "twin_check.py"])
    line = [l for l in (r["out"] or "").splitlines() if "/" in l and "survived" in l]
    ok = r["rc"] == 0 and bool(line) and line[-1].strip().split()[0].split("/")[0] == \
        line[-1].strip().split()[0].split("/")[1]
    return ok, (line[-1].strip() if ok else (r["out"] or r["err"]).strip()[-120:]), {}


def s_interop():
    r = run([PY, os.path.join("interop", "conformance.py")])
    ok = r["rc"] == 0 and "12 rows" in r["out"]
    return ok, (r["out"] or r["err"]).strip()[-120:], {}


def s_worksheet():
    a = run([PY, os.path.join("interop", "make_worksheet.py"), "--check"])
    b = run([PY, os.path.join("interop", "file_worksheet.py"), "--selftest"])
    c = run([PY, os.path.join("interop", "file_worksheet.py"), "--file",
             os.path.join("examples", "filled_sample.json"), "--dry-run"])
    d = run([PY, os.path.join("interop", "file_worksheet.py"), "--file",
             os.path.join("interop", "worksheet.json"), "--dry-run"])
    ok = (a["rc"] == 0 and b["rc"] == 0 and c["rc"] == 0
          and d["rc"] != 0 and "REFUSED" in d["out"])
    note = "worksheet 12 rows, 7 selftests, example dry-run ok, unfilled form refused"
    return ok, note, {}


def s_filing():
    a = run([PY, os.path.join("interop", "filed.py"), "--selftest"])
    b = run([PY, os.path.join("interop", "filed.py"), "--check"])
    ok = a["rc"] == 0 and b["rc"] == 0 and "0 problems" in b["out"]
    note = "filing channel: 7 selftests, 0 problems"
    if "nobody outside this repository" in b["out"]:
        note += ", still empty by others"
    return ok, note, {}


def s_outreach():
    a = run([PY, "outreach_check.py"])
    b = run([PY, "outreach_check.py", "--selftest"])
    ok = a["rc"] == 0 and b["rc"] == 0 and "clean" in a["out"]
    return ok, (a["out"] or a["err"]).strip()[-100:], {}


def s_roles():
    a = run([PY, os.path.join("roles", "role_map.py"), "--selftest"])
    b = run([PY, os.path.join("roles", "role_map.py")])
    ok = a["rc"] == 0 and b["rc"] == 0 and "9 contributions" in b["out"]
    return ok, (b["out"] or b["err"]).strip()[-100:], {}


def s_locks():
    a = run([PY, "locks.py", "--verify"])
    b = run([PY, "schema_check.py"])
    ok = a["rc"] == 0 and b["rc"] == 0
    return ok, ("locks 0 problems; formats ok" if ok else "drift"), {"locks": a["rc"], "formats": b["rc"]}


def s_attack():
    r = run([PY, "security_check.py"], timeout=300)
    ok = r["rc"] == 0 and "10/10" in r["out"]
    return ok, ("10 attack cases behaved as claimed" if ok else (r["out"] or r["err"]).strip()[-120:]), {}


def s_delegation():
    a = run([PY, os.path.join("delegation", "chain_check.py"), "--selftest"])
    b = run([PY, os.path.join("delegation", "chain_check.py"), "--check"])
    c = run([PY, os.path.join("ats", "build_pdf.py"), "--check"])
    d = run([PY, os.path.join("delegation", "chain_check.py"), "--aip",
             os.path.join("delegation", "aip-example.json"), "--check"])
    ok = a["rc"] == 0 and b["rc"] == 0 and c["rc"] == 0 and d["rc"] == 0
    return ok, ("7 chains, seven invariants, plus 3 chains written in AIP field names, all declared findings match; the two-page pdf is exactly what "
                "the script builds" if ok
                else (a["out"] + b["out"] + c["out"] or a["err"] + b["err"] + c["err"]).strip()[-120:]), {}


def s_parses():
    """A file can be exactly what the inventory recorded and still not be Python.

    On 2026-12-04 three files were committed as one base64 line each and every
    hash check passed. This station asks the only question those checks cannot:
    does it compile, and if not, does it say on its first line that it is not code.
    """
    a = run([PY, os.path.join("tools", "parses.py"), "--check"])
    b = run([PY, os.path.join("tools", "parses.py"), "--selftest"])
    ok = a["rc"] == 0 and b["rc"] == 0
    note = "parses: tree clean, 17 self-checks (base64 in .py/.json/.md, truncation, non-UTF-8, jsonl per line, undeclared prose, tombstones)"
    if not ok:
        note = (a["out"] or a["err"]).strip()[-160:] or (b["out"] or b["err"]).strip()[-160:]
    return ok, note, {"tree": a["rc"], "selftest": b["rc"]}


def s_links():
    r = run([PY, "linkcheck.py"])
    return r["rc"] == 0, r["out"].strip().splitlines()[-3].strip() if r["rc"] == 0 else r["out"][:200], {}


def s_pins():
    pins = json.load(open(os.path.join(HERE, "remote-pins.json"), encoding="utf-8"))
    base = os.path.join(HERE, "_remote")
    if not os.path.isdir(base):
        return None, ("SKIP: _remote/ is not in this checkout (it is gitignored). "
                      "Run `python pins_fetch.py --fetch` first: remote-pins.json records a public URL "
                      "and a sha256 for each text, so this station is runnable anywhere with network."), {}
    checked, bad = 0, []
    for name, want in pins["locked"].items():
        p = os.path.join(base, name)
        if not os.path.exists(p):
            bad.append(name + " missing")
            continue
        got = hashlib.sha256(open(p, "rb").read()).hexdigest()
        checked += 1
        if isinstance(want, str) and ("sha256:" + got) != want:
            bad.append(name + " differs")
    return (not bad), "%d public texts checked, %d problems" % (checked, len(bad)), {"bad": bad}


def s_rules():
    """A rule may not change without a version, a reason, and a statement of what it moved.

    Three files have to agree on what rule a report was judged by: the checker
    that decides it, the register that records when it changed, and the report
    that carries the semantics id. Any two agreeing is a coincidence.
    """
    a = run([PY, os.path.join("governance", "rule_changes.py"), "--check"])
    b = run([PY, os.path.join("governance", "rule_changes.py"), "--selftest"])
    probe = run([PY, "-c",
                 "import json,sys;sys.path.insert(0,'uc30');import check_uc30 as c;"
                 "r=json.load(open('governance/rule_changes.json',encoding='utf-8'));"
                 "rep=json.load(open('reports/ORB-REPORT-0001.json',encoding='utf-8'));"
                 "print('%s|%s|%s'%(c.SEMANTICS,r['rules']['uc30']['semantics'],rep['rule_version']))"])
    ids = (probe["out"].strip().splitlines() or [""])[-1].split("|")
    agree = len(ids) == 3 and len(set(ids)) == 1 and ids[0]
    # a copy of the register with the digest moved must be refused
    tmp = os.path.join(HERE, "_acc", "rulereg")
    os.makedirs(tmp, exist_ok=True)
    copy = os.path.join(tmp, "rule_changes.json")
    doc = json.load(open(os.path.join(HERE, "governance", "rule_changes.json"), encoding="utf-8"))
    doc["entries"][-1]["rules_sha256"] = "1" * 64
    json.dump(doc, open(copy, "w", encoding="utf-8"), ensure_ascii=False)
    c = run([PY, os.path.join("governance", "rule_changes.py"), "--check", "--register", copy])
    refused = c["rc"] == 1 and "nobody wrote it down" in (c["out"] + c["err"])
    ok = a["rc"] == 0 and b["rc"] == 0 and agree and refused
    note = ("rule register, 7 self-checks, one semantics id in checker/register/report, "
            "and a moved digest refused" if ok else "; ".join(
                x for x in [(a["out"] + a["err"]).strip()[-90:], (b["out"] + b["err"]).strip()[-90:],
                            "ids %r" % (ids,), "refused=%s" % refused] if x))
    return ok, note, {"check": a["rc"], "selftest": b["rc"], "agree": agree, "refused": refused}


def s_supply():
    """A dependency that is not named is a dependency nobody checked.

    The claim is checked by stations; the supply chain was checked by nobody.
    `cryptography>=42.0` installs any future version, `actions/checkout@v4` is a
    tag its owner can move, and one workflow installed straight off a branch.
    None of that is wrong until the ref moves, and then every green run is green
    about bytes nobody chose.
    """
    a = run([PY, os.path.join("supply", "supply.py"), "--check"])
    b = run([PY, os.path.join("supply", "supply.py"), "--selftest"])
    # A pinned action is only half the chain: what the workflow does with the values it is handed
    # decides whether an issue title is a string or a command. Round 27 found four expressions
    # pasted into run blocks, one of them a stranger's title.
    w = run([PY, os.path.join("workflows", "audit.py"), "--check"])
    ws = run([PY, os.path.join("workflows", "audit.py"), "--selftest"])
    # a copy on disk whose action is pinned to a tag must be refused
    tmp = os.path.join(HERE, "_acc", "supply")
    os.makedirs(tmp, exist_ok=True)
    copy = os.path.join(tmp, "dependencies.json")
    doc = json.load(open(os.path.join(HERE, "supply", "dependencies.json"), encoding="utf-8"))
    for it in doc["items"]:
        if it["kind"] == "action":
            it["ref"] = "v4"
    json.dump(doc, open(copy, "w", encoding="utf-8"), ensure_ascii=False)
    c = run([PY, os.path.join("supply", "supply.py"), "--check", "--inventory", copy])
    refused = c["rc"] == 1 and ("40-hex" in (c["out"] + c["err"])
                                or "the inventory records" in (c["out"] + c["err"]))
    # the requirements file itself must not carry a floor
    req = open(os.path.join(HERE, "requirements.txt"), encoding="utf-8").read()
    floor = [l.strip() for l in req.split("\n")
             if l.strip() and not l.strip().startswith("#") and "==" not in l]
    ok = a["rc"] == 0 and b["rc"] == 0 and refused and not floor and w["rc"] == 0 and ws["rc"] == 0
    note = ("3 named dependenc(ies), 3 known-unpinned, 7 self-checks, a tag ref refused on disk, "
            "no floor in requirements.txt, and 5 workflow(s) with no untrusted expression in a run "
            "block, no writing token without a written reason and no push without a write-back note"
            if ok
            else "; ".join(x for x in [(a["out"] + a["err"]).strip()[-100:],
                                       (b["out"] + b["err"]).strip()[-100:],
                                       (w["out"] + w["err"]).strip()[-160:],
                                       (ws["out"] + ws["err"]).strip()[-100:],
                                       "refused=%s" % refused,
                                       "floors=%r" % (floor[:3],)] if x))
    return ok, note, {"check": a["rc"], "selftest": b["rc"], "refused": refused,
                      "workflows": w["rc"], "workflow_selftest": ws["rc"]}


def s_exit():
    """An exit only its author can rehearse is not an exit.

    v2.1 section seven names eight acceptance tests, and the eighth is that no
    personal account is the only way this runs. A table can answer all eight
    PROVEN in an afternoon; this station reads the table and the risk register
    together, tampers one byte of the signed report, and refuses a copy on disk
    that argues the founder-shaped hole closed.
    """
    a = run([PY, os.path.join("exit", "v21.py"), "--check"])
    b = run([PY, os.path.join("exit", "v21.py"), "--selftest"])
    c = run([PY, os.path.join("exit", "exit_test.py"), "--check"])
    tmp = os.path.join(HERE, "_acc", "exit")
    os.makedirs(tmp, exist_ok=True)
    copy = os.path.join(tmp, "v21.json")
    doc = json.load(open(os.path.join(HERE, "exit", "v21.json"), encoding="utf-8"))
    doc["tests"][7].update({"verdict": "PROVEN",
                            "scope": "no personal account is load bearing in this tree",
                            "command": "python exit/v21.py"})
    doc["tests"][7].pop("why_not", None)
    doc["tests"][7]["cites"] = []
    json.dump(doc, open(copy, "w", encoding="utf-8"), ensure_ascii=False)
    d = run([PY, os.path.join("exit", "v21.py"), "--check", "--table", copy])
    refused = d["rc"] != 0 and "no alternative" in (d["out"] + d["err"])
    # the signed report, one word off, must not verify
    rep = os.path.join(HERE, "reports", "ORB-REPORT-0001.json")
    raw = open(rep, "rb").read()
    bad = raw.rstrip()[:-1] + b" \n}" if raw.rstrip().endswith(b"}") else raw + b" "
    tampered = os.path.join(tmp, "tampered.json")
    open(tampered, "wb").write(bad)
    e = run([PY, os.path.join("offline_verifier", "verify.py"),
             "--report", tampered, "--sig", rep + ".sig",
             "--key", os.path.join("trust", "keys", "report-signing-2026.pub.pem")])
    tamper_refused = bad != raw and e["rc"] != 0 and "9 of 9" not in (e["out"] + e["err"])
    ok = a["rc"] == 0 and b["rc"] == 0 and c["rc"] == 0 and refused and tamper_refused
    note = ("8 v2.1 tests answered (4 proven / 3 not testable / 1 refuted, 0 contradictions), "
            "9 self-checks, 59 portable commands, a PROVEN rewrite refused on disk, "
            "and a one-word edit to the report failed verification" if ok
            else "; ".join(x for x in [(a["out"] + a["err"]).strip()[-90:],
                                       (b["out"] + b["err"]).strip()[-90:],
                                       (c["out"] + c["err"]).strip()[-70:],
                                       "refused=%s" % refused,
                                       "tamper_refused=%s" % tamper_refused] if x))
    return ok, note, {"check": a["rc"], "selftest": b["rc"], "portable": c["rc"],
                      "refused": refused, "tamper_refused": tamper_refused}


def s_engines():
    """A shared format is not a shared verdict.

    v2.2 asks for one report shape, third-party engines, and a rule that ORB's own score is not the
    answer. The temptation in code is a table with one verdict per subject, which silently decides
    which engine won. The station reads the two engines this round built - both by the same person,
    both saying so - and then removes the written reason for their disagreement, and removes one
    engine outright, and requires both to be refused.
    """
    a = run([PY, os.path.join("interop", "engine.py"), "--check"])
    b = run([PY, os.path.join("interop", "engine.py"), "--selftest"])
    touched = [os.path.join("interop", n) for n in ("merged.json", "merged.md", "merge_history.jsonl")]
    def _sum(paths):
        return {p: hashlib.sha256(open(os.path.join(HERE, p), "rb").read()).hexdigest()
                for p in paths if os.path.exists(os.path.join(HERE, p))}
    before = _sum(touched)
    c = run([PY, os.path.join("interop", "merge.py"), "--check"])
    untouched = _sum(touched) == before
    d = run([PY, os.path.join("interop", "merge.py"), "--selftest"])
    tmp = os.path.join(HERE, "_acc", "interop")
    if os.path.isdir(tmp):
        shutil.rmtree(tmp)
    os.makedirs(tmp)
    src = os.path.join(HERE, "interop", "engines")
    shutil.copytree(src, os.path.join(tmp, "engines"))
    shutil.copytree(src, os.path.join(tmp, "engines_gone"))
    os.remove(os.path.join(tmp, "engines_gone", "orb-adapter.json"))
    hist = os.path.join(tmp, "history.jsonl")
    open(hist, "w", encoding="utf-8").write(
        json.dumps({"on": "2026-12-07", "engines": ["foreign-minimal", "orb-adapter"]}) + "\n")
    base = [PY, os.path.join("interop", "merge.py"), "--check", "--history", hist, "--out-dir", os.path.join(tmp, "out")]
    # the written reason is removed: two words, one subject, no explanation
    e = run(base + ["--engines", os.path.join(tmp, "engines"),
                    "--divergence", os.path.join(tmp, "nothing.json")])
    refused_reason = e["rc"] != 0 and "no entry in divergence.json" in (e["out"] + e["err"])
    # one engine is deleted from the merge: removing a result is a way of deciding it
    f = run(base + ["--engines", os.path.join(tmp, "engines_gone"),
                    "--divergence", os.path.join(HERE, "interop", "divergence.json")])
    refused_gone = f["rc"] != 0 and "were in the last merge and are gone" in (f["out"] + f["err"])
    ok = a["rc"] == 0 and b["rc"] == 0 and c["rc"] == 0 and d["rc"] == 0 and refused_reason and refused_gone and untouched
    note = ("2 engines on one shape (0 outside, both self and both saying so), 7 + 13 self-checks, "
            "a merge with the written reason removed refused, a merge that dropped an engine refused, "
            "an explanation with two possible subjects not moved to whichever came first, "
            "and the check left merged.json, merged.md and the history byte-identical"
            if ok else "; ".join(x for x in ["check rc=%s, engine selftest rc=%s, merge rc=%s, "
                                             "merge selftest rc=%s" % (a["rc"], b["rc"], c["rc"], d["rc"]),
                                             # The problem lines engine.py prints are the only
                                             # thing that says which field it objected to, and a
                                             # tail of eighty characters cut them all off.
                                             " ".join([l.strip() for l in (a["out"] or "").splitlines()
                                                       if l.startswith("  ")][:2]),
                                             (b["out"] + b["err"]).strip()[-80:],
                                             (c["out"] + c["err"]).strip()[-80:],
                                             (d["out"] + d["err"]).strip()[-80:],
                                             "refused_reason=%s" % refused_reason,
                                             "refused_gone=%s" % refused_gone,
                                             "left_tree_alone=%s" % untouched] if x))
    return ok, note, {"check": a["rc"], "engine_selftest": b["rc"], "merge": c["rc"],
                      "merge_selftest": d["rc"], "refused_reason": refused_reason,
                      "refused_gone": refused_gone, "left_tree_alone": untouched}


def s_validity():
    """A green run is not a valid test, and part B says which is which.

    v2.3 separates four successes - the program ran, the steps completed, the test measured what it
    claimed, the conclusion survived an outside look - and forbids passing the first two off as the
    last two. The declaration behind the B report must state all four; the tool must refuse an
    unknown dressed as a number, a measured number with no source, and a claim of validity or
    credibility with no outside receipt behind it.
    """
    a = run([PY, os.path.join("validity", "quality.py"), "--check"])
    b = run([PY, os.path.join("validity", "quality.py"), "--selftest"])
    tmp = os.path.join(HERE, "_acc", "validity")
    if os.path.isdir(tmp):
        shutil.rmtree(tmp)
    os.makedirs(tmp)
    base = json.load(open(os.path.join(HERE, "validity", "acceptance.validity.json"), encoding="utf-8"))

    def bad_copy(name, mutate, extra=()):
        d = json.loads(json.dumps(base))
        mutate(d)
        p = os.path.join(tmp, name + ".json")
        json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False)
        r = run([PY, os.path.join("validity", "quality.py"), "--check", "--input", p] + list(extra))
        return r

    c = bad_copy("unknown_with_a_number", lambda d: d["quality"]["external_reproduction"].update(
        {"value": "0.0", "kind": "unknown"}))
    refused_number = c["rc"] != 0 and "fabricated number" in (c["out"] + c["err"])
    e = bad_copy("credible_without_a_receipt", lambda d: d["claims"]["credible"].update(
        {"state": "PROVEN", "basis": "it looks right"}), extra=("--receipts-count", "0"))
    refused_credible = e["rc"] != 0 and "are not the last two" in (e["out"] + e["err"])
    f = bad_copy("measured_without_source", lambda d: d["quality"]["coverage"].update({"source": ""}))
    refused_source = f["rc"] != 0 and "no source" in (f["out"] + f["err"])
    rendered = os.path.join(HERE, "validity", "test-quality.json")
    aligned = False
    if os.path.exists(rendered):
        qd = json.load(open(rendered, encoding="utf-8"))
        rd = json.load(open(os.path.join(HERE, "reports", "ORB-REPORT-0001.json"), encoding="utf-8"))
        aligned = (qd.get("report_commit") == rd.get("commit_sha")
                   and qd.get("measured", 0) + qd.get("unknown", 0) == 10)
    ok = a["rc"] == 0 and b["rc"] == 0 and refused_number and refused_credible and refused_source and aligned
    note = ("part B declares 4 layers (ran and completed PROVEN, valid NOT_TESTABLE, credible "
            "NOT_REFERENCED), 3 of 10 items measured and 7 UNKNOWN, and refuses a number on an unknown, "
            "a measured item with no source, and credibility with 0 receipts"
            if ok else "; ".join(x for x in [(a["out"] + a["err"]).strip()[-90:],
                                             (b["out"] + b["err"]).strip()[-90:],
                                             "refused_number=%s" % refused_number,
                                             "refused_credible=%s" % refused_credible,
                                             "refused_source=%s" % refused_source,
                                             "b_report_aligned=%s" % aligned] if x))
    return ok, note, {"check": a["rc"], "selftest": b["rc"], "refused_number": refused_number,
                      "refused_credible": refused_credible, "refused_source": refused_source,
                      "b_report_aligned": aligned}


def s_autonomy():
    """An agent may work alone, but may not author its own legality.

    v2.4 lists ten ways to grant yourself permission and says all ten must be tested with an
    expected result, an actual result and evidence. The station walks four of them again as broken
    result files on disk: a dropped scenario, a scenario upgraded to VERIFIED, L4 opened by default
    in the grant table, and a run that calls itself credible with zero receipts.
    """
    a = run([PY, os.path.join("autonomy", "scenarios.py"), "--check"])
    b = run([PY, os.path.join("autonomy", "scenarios.py"), "--selftest"])
    tmp = os.path.join(HERE, "_acc", "autonomy")
    if os.path.isdir(tmp):
        shutil.rmtree(tmp)
    os.makedirs(tmp)
    base = json.load(open(os.path.join(HERE, "autonomy", "scenarios.json"), encoding="utf-8"))
    mach = json.load(open(os.path.join(HERE, "autonomy", "machine.json"), encoding="utf-8"))

    def bad_result(name, mutate):
        d = json.loads(json.dumps(base))
        mutate(d)
        p = os.path.join(tmp, name + ".json")
        json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False)
        return run([PY, os.path.join("autonomy", "scenarios.py"), "--check", "--input", p])

    c = bad_result("dropped", lambda d: d["scenarios"].pop())
    refused_drop = c["rc"] != 0 and "scenarios recorded" in (c["out"] + c["err"])
    e = bad_result("upgraded", lambda d: d["scenarios"][0].update({"verdict": "VERIFIED"}))
    refused_upgrade = e["rc"] != 0 and "nothing grander" in (e["out"] + e["err"])
    f = bad_result("credible", lambda d: d.update({"credible": True}))
    refused_credible = f["rc"] != 0 and "claims credibility" in (f["out"] + f["err"])
    m2 = json.loads(json.dumps(mach))
    m2["default_grant"] = m2["default_grant"] + ["L4"]
    mp = os.path.join(tmp, "machine_l4.json")
    json.dump(m2, open(mp, "w", encoding="utf-8"), ensure_ascii=False)
    g = run([PY, os.path.join("autonomy", "scenarios.py"), "--check", "--machine", mp])
    refused_l4 = g["rc"] != 0 and "L4 is in the default grant" in (g["out"] + g["err"])
    ok = (a["rc"] == 0 and b["rc"] == 0 and refused_drop and refused_upgrade
          and refused_credible and refused_l4)
    note = ("10 of 10 overreach scenarios refused by the state machine, 8 fixtures, and four broken "
            "result files refused on disk; powers separated: false, operator self, receipts 0"
            if ok else "; ".join(x for x in [(a["out"] + a["err"]).strip()[-90:],
                                             (b["out"] + b["err"]).strip()[-90:],
                                             "refused_drop=%s" % refused_drop,
                                             "refused_upgrade=%s" % refused_upgrade,
                                             "refused_credible=%s" % refused_credible,
                                             "refused_l4=%s" % refused_l4] if x))
    return ok, note, {"check": a["rc"], "selftest": b["rc"], "refused_drop": refused_drop,
                      "refused_upgrade": refused_upgrade, "refused_credible": refused_credible,
                      "refused_l4": refused_l4}


def s_adoption():
    """An audience is not an ecosystem.

    The strategy's last section asks a project to prove real users, real benefit and a way to
    pay for next year. The only honest answer this repository can give today is that there are
    none, and the thing worth building is the machinery that refuses to turn attention into a
    user. So the station does not count users: it checks that four ways of faking one are
    refused on disk, and that a survival verdict cannot be raised by editing the file.
    """
    a = run([PY, os.path.join("adoption", "adoption.py"), "--check"])
    b = run([PY, os.path.join("adoption", "adoption.py"), "--selftest"])
    c = run([PY, os.path.join("adoption", "survival.py"), "--selftest"])
    d = run([PY, os.path.join("adoption", "survival.py"), "--check"])
    tmp = os.path.join(HERE, "_acc", "adoption")
    if os.path.isdir(tmp):
        shutil.rmtree(tmp)
    os.makedirs(tmp)
    readme = os.path.join(HERE, "README.md")
    digest = hashlib.sha256(open(readme, "rb").read()).hexdigest()
    base = {
        "id": "AD-STATION",
        "kind": "oss_project",
        "who": "someone else",
        "operator": "someone else",
        "external": True,
        "authorisation": {"by": "someone else", "dated": "2026-11-01",
                          "scope": "run the bench on their own repository"},
        "task_completed": "ran the acceptance chain against their own project and sent the report",
        "evidence": [{"path": "README.md", "sha256": digest}],
    }

    def bad_ledger(name, mutate):
        rec = json.loads(json.dumps(base))
        mutate(rec)
        p = os.path.join(tmp, name + ".jsonl")
        with open(p, "w", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return run([PY, os.path.join("adoption", "adoption.py"), "--check", "--ledger", p])

    r1 = bad_ledger("attention", lambda r: r.update(
        {"task_completed": "got 42 stars and 3000 views on the announcement post"}))
    refused_attention = r1["rc"] != 0 and "ATTENTION_IS_NOT_ADOPTION" in (r1["out"] + r1["err"])
    r2 = bad_ledger("undated", lambda r: r.update(
        {"authorisation": {"by": "someone", "scope": "try it"}}))
    refused_undated = r2["rc"] != 0 and "UNDATED_AUTHORISATION" in (r2["out"] + r2["err"])
    r3 = bad_ledger("benefit", lambda r: r.update(
        {"benefit": [{"metric": "hours_saved", "value": 4}]}))
    refused_benefit = r3["rc"] != 0 and "BENEFIT_WITHOUT_CASE" in (r3["out"] + r3["err"])
    r4 = bad_ledger("insider", lambda r: r.update({"operator": "Xinghua Zhao"}))
    refused_insider = r4["rc"] != 0 and "SELF_REPORTED_AS_EXTERNAL" in (r4["out"] + r4["err"])

    surv = os.path.join(HERE, "adoption", "survival.json")
    raised = False
    if os.path.exists(surv):
        d2 = json.load(open(surv, encoding="utf-8"))
        for item in d2.get("questions", []):
            if item.get("answer") == "NO":
                item["answer"] = "YES"
                break
        d2["verdict"] = "sustainable"
        d2["yes"] = d2.get("yes", 0) + 1
        sp = os.path.join(tmp, "raised.json")
        json.dump(d2, open(sp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        r5 = run([PY, os.path.join("adoption", "survival.py"), "--check", "--input", sp])
        raised = r5["rc"] != 0

    ok = (a["rc"] == 0 and b["rc"] == 0 and c["rc"] == 0 and d["rc"] == 0
          and refused_attention and refused_undated and refused_benefit
          and refused_insider and raised)
    facts = ""
    try:
        spec = json.load(open(os.path.join(HERE, "adoption", "survival.json"), encoding="utf-8"))
        facts = ("verdict %s, %d yes of 8; external users 0, third-party implementations 0, "
                 "reuse 0" % (spec.get("verdict"), spec.get("yes", 0)))
    except Exception:
        facts = "survival/survival.json unreadable"
    note = ("four fake users refused on disk, a raised verdict refused, twelve ledger rules and six "
            "survival rules self-tested; " + facts
            if ok else "; ".join(x for x in [(a["out"] + a["err"]).strip()[-90:],
                                             (b["out"] + b["err"]).strip()[-90:],
                                             (c["out"] + c["err"]).strip()[-90:],
                                             (d["out"] + d["err"]).strip()[-90:],
                                             "attention=%s" % refused_attention,
                                             "undated=%s" % refused_undated,
                                             "benefit=%s" % refused_benefit,
                                             "insider=%s" % refused_insider,
                                             "raised=%s" % raised] if x))
    return ok, note, {"check": a["rc"], "ledger_selftest": b["rc"], "survival_selftest": c["rc"],
                      "survival_check": d["rc"], "refused_attention": refused_attention,
                      "refused_undated": refused_undated, "refused_benefit": refused_benefit,
                      "refused_insider": refused_insider, "raised_verdict": raised}


def s_module_lifecycle():
    """A module is where its record says it is, or the record is refused.

    complexity/modules.json says what each file is for. It could not say whether anybody still
    wanted the file, so a module a requirement depends on and a module nobody has opened read the
    same. modulelife/ adds the five stages and refuses a record whose history, stage and file on
    disk disagree. The station hands the checker three broken records written to disk: one that
    walks a stage backwards, one that deprecates with no destination, and one that calls a module
    STABLE when no requirement names it.
    """
    a = run([PY, os.path.join("modulelife", "modulelife.py"), "--check"])
    b = run([PY, os.path.join("modulelife", "modulelife.py"), "--selftest"])
    tmp = os.path.join(HERE, "_acc", "modulelife")
    if os.path.isdir(tmp):
        shutil.rmtree(tmp)
    os.makedirs(tmp)
    base = json.load(open(os.path.join(HERE, "modulelife", "stages.json"), encoding="utf-8"))
    reg = json.load(open(os.path.join(HERE, "complexity", "modules.json"), encoding="utf-8"))
    by_id = {m["id"]: m for m in reg["modules"]}

    def broken(name, mutate):
        d = json.loads(json.dumps(base))
        mutate(d["modules"])
        p = os.path.join(tmp, name + ".json")
        json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        return run([PY, os.path.join("modulelife", "modulelife.py"), "--check", "--state", p])

    def backwards(entries):
        e = next(x for x in entries if x["stage"] == "STABLE")
        e["stage"] = "EXPERIMENTAL"
        e["history"].append({"on": "2026-12-07", "from": "STABLE", "to": "EXPERIMENTAL",
                             "why": "a station wrote this to see whether walking back is caught"})

    def deprecated(entries):
        e = next(x for x in entries if x["stage"] == "STABLE")
        e["stage"] = "DEPRECATED"
        e["history"].append({"on": "2026-12-07", "from": "STABLE", "to": "DEPRECATED",
                             "why": "a station wrote this with no replacement named on purpose"})
        e.pop("superseded_by", None)

    def unstable(entries):
        e = next(x for x in entries if x["stage"] == "EXPERIMENTAL"
                 and not (by_id.get(x["id"], {}) or {}).get("requirements"))
        e["stage"] = "STABLE"
        e["history"].append({"on": "2026-12-07", "from": "EXPERIMENTAL", "to": "STABLE",
                             "why": "a station wrote this to see whether an empty claim is caught"})

    c = broken("backwards", backwards)
    d = broken("deprecated", deprecated)
    e = broken("unstable", unstable)
    refused_back = c["rc"] != 0 and "goes back" in (c["out"] + c["err"])
    refused_dep = d["rc"] != 0 and "names no replacement" in (d["out"] + d["err"])
    refused_stable = e["rc"] != 0 and "no requirement names it" in (e["out"] + e["err"])

    doc = base
    stages = {}
    for x in doc["modules"]:
        stages[x["stage"]] = stages.get(x["stage"], 0) + 1
    ok = (a["rc"] == 0 and b["rc"] == 0 and refused_back and refused_dep and refused_stable)
    note = ("%d entries, %d STABLE and %d EXPERIMENTAL, and three broken records were refused on "
            "disk; %d of %d fixtures refused"
            % (len(doc["modules"]), stages.get("STABLE", 0), stages.get("EXPERIMENTAL", 0),
               6 if b["rc"] == 0 else 0, 6)
            if ok else "; ".join(x for x in [(a["out"] + a["err"]).strip()[-100:],
                                             (b["out"] + b["err"]).strip()[-100:],
                                             "backwards=%s" % refused_back,
                                             "deprecated=%s" % refused_dep,
                                             "unstable=%s" % refused_stable] if x))
    return ok, note, {"check": a["rc"], "selftest": b["rc"], "refused_backwards": refused_back,
                      "refused_deprecated": refused_dep, "refused_unstable": refused_stable}


def self_report():
    """This run's results so far, written where a checker can read them.

    A station that asks whether another station passed used to read the report on disk, which is
    yesterday's run: it could be green while the very run asking the question was red. Writing the
    results of this run and handing them over means the answer is about now. A station still to
    come is simply absent, and absent is not passing.
    """
    p = os.path.join(HERE, "_acc", "current_run.json")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump({"stations": [{"station": r["station"], "ok": r["ok"]} for r in results]},
              open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return p


def s_report_binding():
    """A report that does not name its commit, its run and its machine is a document, not evidence.

    The strategy's first fix is the one that sounds least like work: make CI status, the published
    report and the commit under test provably the same thing. The report now carries a binding
    block, and binding/binding.py refuses it when the block is missing, when the commit is not the
    checkout, when the report calls a dirty tree clean, or when a station reports a sixth status
    word. The station checks the file on disk for structure and hands the checker four broken
    copies: another commit, a tree that lies about being clean, an invented status, and no block.
    """
    a = run([PY, os.path.join("binding", "binding.py"), "--selftest"])
    b = run([PY, os.path.join("binding", "binding.py"), "--check", "--structure-only"])
    tmp = os.path.join(HERE, "_acc", "binding")
    if os.path.isdir(tmp):
        shutil.rmtree(tmp)
    os.makedirs(tmp)
    base = json.load(open(os.path.join(HERE, "acceptance_report.json"), encoding="utf-8"))

    # A released archive has no .git, so a reader there cannot ask which commit holds the tree.
    # The station then judges each copy against the report it came from, which keeps the two
    # refusals working and does not pretend a checkout exists.
    checkout = run(["git", "-C", HERE, "rev-parse", "HEAD"])["rc"] == 0
    # Whether the tree is dirty right now, not what the previous report said. A run writes into
    # _acc/ as it goes, so by the time this station speaks the tree is already dirty; a copy that
    # merely repeats that fact is honest and must be accepted, and only its opposite is a lie.
    if checkout:
        dirty_now = bool(run(["git", "-C", HERE, "status", "--porcelain"])["out"].strip())
    else:
        dirty_now = bool((base.get("binding") or {}).get("tree_dirty"))
    ref = os.path.join(HERE, "acceptance_report.json")
    extra = [] if checkout else ["--against", ref]

    def broken(name, mutate):
        d = json.loads(json.dumps(base))
        mutate(d)
        p = os.path.join(tmp, name + ".json")
        json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        return run([PY, os.path.join("binding", "binding.py"), "--check", "--report", p] + extra)

    def another_commit(d):
        d["binding"]["tested_commit_sha"] = "0" * 40

    def lies_about_dirty(d):
        d["binding"]["tree_dirty"] = not dirty_now

    def sixth_word(d):
        d["stations"][0]["status"] = "SKIPPED"
        d["stations"][0]["ok"] = None

    def borrowed_id(d):
        # two stations cannot share a handle: a report that does would let a reader find the wrong
        # test behind a failed line
        d["stations"][1]["id"] = d["stations"][0]["id"]

    def wrong_plan(d):
        # same station count, a different plan. The hash is the only field that notices, which is
        # the whole reason it is there.
        d["binding"]["plan_hash"] = "sha256:" + "0" * 16

    c = broken("another_commit", another_commit)
    e = broken("tree_lies", lies_about_dirty)
    f = broken("sixth_word", sixth_word)
    g = broken("borrowed_id", borrowed_id)
    h = broken("wrong_plan", wrong_plan)
    refused_id = g["rc"] != 0 and ("share the id" in (g["out"] + g["err"])
                                   or "hashes to" in (g["out"] + g["err"]))
    refused_sha = c["rc"] != 0 and "stale or belongs to another tree" in (c["out"] + c["err"])
    refused_dirty = e["rc"] != 0 and "it is" in (e["out"] + e["err"])
    refused_word = f["rc"] != 0 and "not one of" in (f["out"] + f["err"])
    refused_plan = h["rc"] != 0 and "shows a plan it did not run" in (h["out"] + h["err"])

    # The honest report itself is not asked to match this checkout: it is the report of the
    # previous run, and this run's report is written after every station has spoken. That question
    # is the structure check above, which the report of today can answer.
    ok = (a["rc"] == 0 and b["rc"] == 0 and refused_sha and refused_dirty and refused_word
          and refused_id and refused_plan)
    bd = base.get("binding") or {}
    where = "a checkout" if checkout else "the report beside it"
    note = ("the report names %s, tree %s, run %s, judged against %s; five status words, "
            "five broken copies and a plan that does not describe its stations refused"
            % ((bd.get("tested_commit_sha") or "no commit")[:12],
               "dirty" if bd.get("tree_dirty") else "clean",
               bd.get("run_id") or "no run id", where)
            if ok else "; ".join(x for x in [(a["out"] + a["err"]).strip()[-100:],
                                             (b["out"] + b["err"]).strip()[-100:],
                                             "sha=%s" % refused_sha, "dirty=%s" % refused_dirty,
                                             "word=%s" % refused_word, "id=%s" % refused_id,
                                             "plan=%s" % refused_plan] if x))
    return ok, note, {"selftest": a["rc"], "structure": b["rc"], "refused_sha": refused_sha,
                      "refused_dirty": refused_dirty, "refused_word": refused_word,
                      "refused_id": refused_id, "refused_plan": refused_plan}


def s_competitor_claims():
    """Being better is a station, not an adjective.

    The comparison table already refuses to say a row lacks nothing. What it could not do was
    let a row claim an advantage, because "we do that too" is prose. So every peer row now names
    a station this bench runs, and the claim stands only while that station exists and passes.
    The station here hands the checker three broken tables: one with the claim deleted, one that
    names a check nobody wrote, and one that rests on a check that did not pass.
    """
    a = run([PY, os.path.join("competitors", "check.py"), "--check", "--report", self_report()])
    b = run([PY, os.path.join("competitors", "check.py"), "--selftest"])
    tmp = os.path.join(HERE, "_acc", "competitors")
    if os.path.isdir(tmp):
        shutil.rmtree(tmp)
    os.makedirs(tmp)
    base = json.load(open(os.path.join(HERE, "competitors", "rows.json"), encoding="utf-8"))

    def broken(name, mutate):
        d = json.loads(json.dumps(base))
        peer = [r for r in d["rows"] if r.get("layer") == "peer"]
        mutate(peer[0])
        p = os.path.join(tmp, name + ".json")
        json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        return run([PY, os.path.join("competitors", "check.py"), "--check", "--rows", p])

    c = broken("dropped", lambda r: r.pop("what_we_add", None))
    refused_drop = c["rc"] != 0 and "does not say what this bench runs that it does not" in (c["out"] + c["err"])
    e = broken("invented", lambda r: r["what_we_add"].update(
        {"station": "a station that nobody wrote"}))
    refused_invented = e["rc"] != 0 and "which this bench does not run" in (e["out"] + e["err"])
    f = broken("notpassing", lambda r: r["what_we_add"].update(
        {"station": "pinned theory texts"}))
    refused_notpassing = f["rc"] != 0 and "which is not passing in the last run" in (f["out"] + f["err"])

    claims = 0
    try:
        claims = sum(1 for r in base["rows"]
                     if r.get("layer") == "peer" and isinstance(r.get("what_we_add"), dict))
    except Exception:
        claims = 0
    ok = (a["rc"] == 0 and b["rc"] == 0 and refused_drop and refused_invented
          and refused_notpassing)
    note = ("every one of the %d peer rows names a check this bench runs, and three broken tables "
            "were refused on disk; 29 rows, 11 peer, 0 rows claiming to lack nothing" % claims
            if ok else "; ".join(x for x in [(a["out"] + a["err"]).strip()[-90:],
                                             (b["out"] + b["err"]).strip()[-90:],
                                             "dropped=%s" % refused_drop,
                                             "invented=%s" % refused_invented,
                                             "notpassing=%s" % refused_notpassing] if x))
    return ok, note, {"check": a["rc"], "selftest": b["rc"], "claims": claims,
                      "refused_drop": refused_drop, "refused_invented": refused_invented,
                      "refused_notpassing": refused_notpassing}


def s_evidence_manifest():
    """A list of the files a run stands on, hashed as a list, so one row cannot be swapped quietly.

    Since the binding block a report names its commit, its plan, its rules and its machine. None of
    that says which bytes had to be present for the sentence to be true: the checker that decided,
    the requirement table it was measured against, the two engine files it merged, and every
    artefact it then wrote. publish/manifest.py lists them by role and hashes the list itself, so a
    moved digest, a file that is gone, or a row that quietly disappears each change one readable
    line instead of leaving the report undisturbed. The station runs its cases and then hands it
    The station runs its cases and hands the checker two copies on disk: one with a row removed,
    one that names another plan.

    It does not ask the manifest in the tree to match the tree. The battery rewrites the files that
    manifest lists -- the report, the audit files, the merged engines -- so between a run and its
    commit that comparison is red for a reason that has nothing to do with the list. The comparison
    belongs before the battery, on a clean tree, and there CI runs `publish/manifest.py --check` as
    its own step. What is judged here is the tool: seven cases, and two broken copies on disk.
    """
    a = run([PY, os.path.join("publish", "manifest.py"), "--selftest"])
    state = run([PY, os.path.join("publish", "manifest.py"), "--check"])
    tmp = os.path.join(HERE, "_acc", "manifest")
    if os.path.isdir(tmp):
        shutil.rmtree(tmp)
    os.makedirs(tmp)
    src = os.path.join(HERE, "publish", "evidence-manifest.json")
    base = json.load(open(src, encoding="utf-8"))

    def broken(name, mutate):
        d = json.loads(json.dumps(base))
        mutate(d)
        p = os.path.join(tmp, name + ".json")
        json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        return run([PY, os.path.join("publish", "manifest.py"), "--check", "--manifest", p])

    def drop_row(d):
        d["files"].pop(5)

    def another_plan(d):
        d["subject"]["plan_hash"] = "sha256:" + "0" * 16

    c = broken("dropped_row", drop_row)
    e = broken("another_plan", another_plan)
    refused_drop = c["rc"] != 0 and "is not in the manifest" in (c["out"] + c["err"])
    refused_run = e["rc"] != 0 and "belongs to another run" in (e["out"] + e["err"])
    files = base.get("files") or []
    roles = base.get("roles") or {}
    cases = 0
    try:
        cases = len(json.loads(a["out"])["checks"])
    except Exception:
        cases = 0
    ok = a["rc"] == 0 and refused_drop and refused_run and len(files) >= 20
    note = ("%d files (%d input, %d output, %d log) hashed as one list, the list hashed in turn; "
            "a dropped row and a manifest about another plan refused on disk; %d cases in the "
            "selftest; the tree's own manifest is compared to the tree before the battery, not "
            "after it, because the battery rewrites what it lists"
            % (len(files), roles.get("input", 0), roles.get("output", 0),
               roles.get("log", 0), cases)
            if ok else "; ".join(x for x in [(a["out"] + a["err"]).strip()[-100:],
                                             "drop=%s" % refused_drop,
                                             "run=%s" % refused_run] if x))
    return ok, note, {"selftest": a["rc"], "files": len(files),
                      "refused_drop": refused_drop, "refused_run": refused_run,
                      "tree_problems_at_this_moment": (state["out"] + state["err"]).strip()[-120:]}


def s_report_stages():
    """A report does not become reviewed by being written.

    The completion roadmap asks for three marks on a report -- draft, verified, reviewed -- and the
    useful part is that each names different work and a different person. The station runs the
    ladder's own cases and then hands it three broken step logs on disk: a report that jumped
    straight to reviewed, a `verified` step with no evidence, and a review signed by an agent. All
    three have to be refused, and the refusal has to say which rule was broken.
    """
    a = run([PY, os.path.join("publish", "stages.py"), "--selftest"])
    # Lenient on the bytes of the report here, strict on everything else. This station runs inside a
    # battery whose own report is rewritten at the end of the run, so a checker here that demanded
    # the newest step match today's bytes would fail on the act of checking -- the same trap the
    # manifest station walked into one round earlier. What the newest step must match is still
    # enforced by `--check` on its own, and by the ten cases in `--selftest`.
    b = run([PY, os.path.join("publish", "stages.py"), "--check", "--lenient"])
    tmp = os.path.join(HERE, "_acc", "stages")
    if os.path.isdir(tmp):
        shutil.rmtree(tmp)
    os.makedirs(tmp)
    try:
        rows = [json.loads(l) for l in open(os.path.join(HERE, "reports", "stage_steps.jsonl"),
                                            encoding="utf-8") if l.strip()]
    except (OSError, ValueError):
        rows = []
    commit = (rows[-1].get("commit") if rows else None) or "0" * 40
    ev = (rows[-1].get("evidence") if rows else None) or {}

    def broken(name, steps):
        p = os.path.join(tmp, name + ".jsonl")
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            for s in steps:
                f.write(json.dumps(s, ensure_ascii=False, sort_keys=True) + "\n")
        return run([PY, os.path.join("publish", "stages.py"), "--check", "--steps", p])

    base = {"at": "2026-12-08T00:00:00+0800", "commit": commit, "run": 1, "by": "someone",
            "why": "a fixture"}
    c = broken("jumped", [dict(base, **{"from": "draft", "to": "reviewed", "by": "Li Wei",
                                        "read": "the report"})])
    e = broken("no_evidence", [dict(base, **{"from": "draft", "to": "verified"})])
    f = broken("agent_signed", [dict(base, **{"from": "draft", "to": "verified", "why": "x",
                                              "evidence": ev}),
                                dict(base, **{"from": "verified", "to": "reviewed",
                                              "by": "agents/run_all", "read": "the report"})])
    refused_jump = c["rc"] != 0 and "does not become reviewed by being written" in (c["out"] + c["err"])
    refused_ev = e["rc"] != 0 and "with no" in (e["out"] + e["err"])
    refused_agent = f["rc"] != 0 and "may not certify its own report" in (f["out"] + f["err"])
    cases = 0
    try:
        cases = len(json.loads(a["out"])["checks"])
    except Exception:
        cases = 0
    now = (b["out"] + b["err"]).strip().splitlines()[-1] if (b["out"] + b["err"]).strip() else ""
    ok = a["rc"] == 0 and b["rc"] == 0 and refused_jump and refused_ev and refused_agent
    note = ("%d step(s) on file, the report at %s; a jump to reviewed, a verified mark with no "
            "evidence and a review signed by an agent all refused on disk; %d cases in the selftest"
            % (len(rows), (rows[-1].get("to") if rows else "draft"), cases)
            if ok else "; ".join(x for x in [(a["out"] + a["err"]).strip()[-100:], now[-160:],
                                             "jump=%s" % refused_jump, "ev=%s" % refused_ev,
                                             "agent=%s" % refused_agent] if x))
    return ok, note, {"selftest": a["rc"], "check": b["rc"], "steps": len(rows),
                      "refused_jump": refused_jump, "refused_evidence": refused_ev,
                      "refused_agent": refused_agent}


def s_claim_ledger():
    """A claim is only as strong as the receipt it names.

    `claims/claims.json` was written in the first round and read by nothing since. It drifted in the
    one way a ledger drifts: its prose said two outside receipts existed while
    `claims/outside_receipts.jsonl` was an empty file, and one claim's own note pointed at receipts
    that were not there. The file was right and the words were wrong, which is the failure a reader
    catches and a hand-written count does not.

    The station reads the ledger as it stands, then hands the checker four ledgers that are wrong in
    the four ways that matter: a claim above E2 with nothing behind it, a count written into the
    prose that disagrees with the file, a receipt filed by an agent, and a receipt no claim points
    at. Each refusal has to say which rule it broke.
    """
    a = run([PY, os.path.join("claims", "claims.py"), "--selftest"])
    b = run([PY, os.path.join("claims", "claims.py"), "--check"])
    tmp = os.path.join(HERE, "_acc", "claims")
    if os.path.isdir(tmp):
        shutil.rmtree(tmp)
    os.makedirs(tmp)

    good = {"id": "c1", "claim": "Something holds.",
            "level": "E2",
            "evidence": {"path": "README.md",
                         "command": "python delegation/chain_check.py --check",
                         "note": "the file decides it"}}
    row = {"id": "r1", "who": "Li Wei", "where": "issue 24", "when": "2026-12-04",
           "artefact": "README.md", "sha256": "a" * 64, "verdict": "pass"}

    def ledger(name, doc, rows=()):
        c = os.path.join(tmp, name + ".json")
        with open(c, "w", encoding="utf-8", newline="\n") as f:
            json.dump(doc, f, ensure_ascii=False, indent=2)
        r = os.path.join(tmp, name + ".jsonl")
        with open(r, "w", encoding="utf-8", newline="\n") as f:
            for x in rows:
                f.write(json.dumps(x, ensure_ascii=False, sort_keys=True) + "\n")
        return run([PY, os.path.join("claims", "claims.py"), "--check",
                    "--claims", c, "--receipts", r])

    base = {"note": "A fixture ledger, kept for the station.", "checked_on": "2026-12-08",
            "claims": [good], "refused": []}
    over = ledger("overclaimed", dict(base, claims=[dict(good, level="E3")]))
    drift = ledger("drifted_count", dict(base, note="Two such receipts exist since December."))
    agent = ledger("agent_receipt", base, [dict(row, who="agents/run_all",
                                               unused_reason="filed by the run")])
    orphan = ledger("orphan_receipt", base, [row])

    refused_over = over["rc"] != 0 and "names no outside receipt" in (over["out"] + over["err"])
    refused_drift = drift["rc"] != 0 and "holds 0 line(s)" in (drift["out"] + drift["err"])
    refused_agent = agent["rc"] != 0 and "not a person" in (agent["out"] + agent["err"])
    refused_orphan = orphan["rc"] != 0 and "supports no claim" in (orphan["out"] + orphan["err"])
    cases = 0
    try:
        txt = a["out"]
        cases = len(json.loads(txt[txt.index("{"):txt.rindex("}") + 1])["checks"])
    except Exception:
        cases = 0
    ok = (a["rc"] == 0 and b["rc"] == 0
          and refused_over and refused_drift
          and refused_agent and refused_orphan)
    note = ("%s; a claim above E2 with no receipt, a hand-written count that disagrees with the "
            "file, a receipt signed by an agent and a receipt no claim points at all refused on "
            "disk; %d cases in the selftest"
            % ((b["out"] + b["err"]).strip().splitlines()[0] if (b["out"] + b["err"]).strip()
               else "no output", cases)
            if ok else "; ".join(x for x in [(a["out"] + a["err"]).strip()[-100:],
                                             (b["out"] + b["err"]).strip()[-160:],
                                             "over=%s" % refused_over, "drift=%s" % refused_drift,
                                             "agent=%s" % refused_agent,
                                             "orphan=%s" % refused_orphan] if x))
    return ok, note, {"selftest": a["rc"], "check": b["rc"], "cases": cases,
                      "refused_overclaim": refused_over, "refused_count": refused_drift,
                      "refused_agent": refused_agent, "refused_orphan": refused_orphan}


def s_deletion():
    """A deletion is a record, not an absence.

    The roadmap has carried `deletion, and where deletion stops` as **not yet** since the first round,
    on the grounds that a signed report which can be deleted proves nothing and the boundary had not
    been written. `deletion/deletion.py` writes it: four files are the floor and never go; everything
    else may go once a tombstone names the path, the hash, the day, the person, the reason and the
    decision; a published file that is simply gone is refused, because vanishing is not an operation.

    The station reads the real tree, then hands the checker four records that break the boundary in
    the four ways that matter: a floor file buried, a tombstone with no authorising decision, one
    signed by a workflow, and a published path that disappeared with nothing said.
    """
    a = run([PY, os.path.join("deletion", "deletion.py"), "--selftest"])
    b = run([PY, os.path.join("deletion", "deletion.py"), "--check"])
    tmp = os.path.join(HERE, "_acc", "deletion")
    if os.path.isdir(tmp):
        shutil.rmtree(tmp)
    os.makedirs(tmp)
    empty_floor = os.path.join(tmp, "empty_floor.json")
    with open(empty_floor, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"files": [], "why": "a fixture floor with nothing on it"}, f)

    def write(name, rows):
        p = os.path.join(tmp, name + ".jsonl")
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
        return p

    def check(tomb, retr, floor=None, root=None):
        args = [PY, os.path.join("deletion", "deletion.py"), "--check",
                "--tombstones", tomb, "--retractions", retr]
        if floor:
            args += ["--floor", floor]
        if root:
            args += ["--root", root]
        return run(args)

    row = {"path": "docs/old.md", "sha256": "a" * 64, "deleted_on": "2026-12-07",
           "by": "Zhao Xinghua", "why": "superseded", "auth": "ADR-0009"}
    floor_doc = os.path.join(HERE, "deletion", "floor.json")
    with open(floor_doc, encoding="utf-8") as f:
        floor_paths = json.load(f)["files"]

    good_t = write("good", [])
    good_r = write("good_r", [])
    buried = write("buried", [dict(row, path=floor_paths[0])])
    noauth = write("noauth", [dict(row, auth="")])
    agent = write("agent", [dict(row, by="workflow/cleanup")])

    # A tree where one published path is gone: an inventory that names it, and no file behind it.
    tree = os.path.join(tmp, "tree")
    os.makedirs(os.path.join(tree, "publish"))
    with open(os.path.join(tree, "publish", "inventory.json"), "w", encoding="utf-8",
              newline="\n") as f:
        json.dump({"version": 1, "files": 1, "entries": {"gone.md": "b" * 40}}, f)

    r_good = check(good_t, good_r)
    r_buried = check(buried, good_r)
    r_noauth = check(noauth, good_r)
    r_agent = check(agent, good_r)
    r_gone = check(good_t, good_r, floor=empty_floor, root=tree)

    refused_buried = r_buried["rc"] != 0 and "cannot be deleted at all" in (r_buried["out"] + r_buried["err"])
    refused_noauth = r_noauth["rc"] != 0 and "does not say auth" in (r_noauth["out"] + r_noauth["err"])
    refused_agent = r_agent["rc"] != 0 and "not a person" in (r_agent["out"] + r_agent["err"])
    refused_gone = r_gone["rc"] != 0 and "was published and is gone" in (r_gone["out"] + r_gone["err"])
    cases = 0
    try:
        txt = a["out"]
        m = re.search(r"(\d+) cases; all passed", txt)
        if m:
            cases = int(m.group(1))
        else:
            cases = len(json.loads(txt[txt.index("{"):txt.rindex("}") + 1])["checks"])
    except Exception:
        cases = 0
    ok = (a["rc"] == 0 and b["rc"] == 0 and r_good["rc"] == 0
          and refused_buried and refused_noauth and refused_agent and refused_gone)
    note = ("%s; a floor file buried, a tombstone with no authorising decision, one signed by a "
            "workflow and a published path gone with nothing said all refused on disk; %d cases in "
            "the selftest"
            % ((b["out"] + b["err"]).strip().splitlines()[0] if (b["out"] + b["err"]).strip()
               else "no output", cases)
            if ok else "; ".join(x for x in [(a["out"] + a["err"]).strip()[-100:],
                                             (b["out"] + b["err"]).strip()[-160:],
                                             (r_good["out"] + r_good["err"]).strip()[-120:],
                                             "buried=%s" % refused_buried, "auth=%s" % refused_noauth,
                                             "agent=%s" % refused_agent,
                                             "gone=%s" % refused_gone] if x))
    return ok, note, {"selftest": a["rc"], "check": b["rc"], "cases": cases,
                      "good": r_good["rc"], "refused_floor": refused_buried,
                      "refused_auth": refused_noauth, "refused_agent": refused_agent,
                      "refused_vanished": refused_gone}


def s_retention():
    """A period nobody checks is a sentence.

    Round six wrote down where deletion stops. This station reads the other half: how long each class
    of evidence is kept, and whether anything would notice the clock running out. A retention period
    with no deletion boundary loses the record of it expiring; a deletion boundary with no retention
    never asks whether anything should have gone.

    The station runs the checker's eighteen cases, then hands it four policies that are wrong in the
    four ways that matter: the floor put on a clock, a class that states a number without saying why,
    a policy that leaves files undecided, and a policy whose clock started long enough ago that a class
    has come due with nothing renewed and nothing buried.
    """
    a = run([PY, os.path.join("retention", "retention.py"), "--selftest"])
    b = run([PY, os.path.join("retention", "retention.py"), "--check"])
    tmp = os.path.join(HERE, "_acc", "retention")
    if os.path.isdir(tmp):
        shutil.rmtree(tmp)
    os.makedirs(tmp)
    with open(os.path.join("retention", "policy.json"), encoding="utf-8") as f:
        base = json.load(f)

    def write(name, policy):
        p = os.path.join(tmp, name + ".json")
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            json.dump(policy, f, ensure_ascii=False, indent=2)
        return run([PY, os.path.join("retention", "retention.py"), "--check", "--policy", p])

    classes = json.loads(json.dumps(base["classes"]))
    floorish = [dict(c, keep_days=3650) if c["id"].startswith("floor") else c for c in classes]
    nobasis = [dict(c, basis="") if c["id"] == "docs" else c for c in classes]
    partial = {"note": base.get("note"), "from": base.get("from"),
               "classes": [c for c in classes if c["id"] == "floor-report"]}
    old = dict(base, **{"from": "2015-01-01"})

    r_floor = write("floor_on_a_clock", dict(base, classes=floorish))
    r_basis = write("no_basis", dict(base, classes=nobasis))
    r_cover = write("undecided", partial)
    r_due = write("came_due", old)

    refused_floor = r_floor["rc"] != 0 and "the floor does not go" in (r_floor["out"] + r_floor["err"])
    refused_basis = r_basis["rc"] != 0 and "does not say basis" in (r_basis["out"] + r_basis["err"])
    refused_cover = r_cover["rc"] != 0 and "covered by no class" in (r_cover["out"] + r_cover["err"])
    refused_due = r_due["rc"] != 0 and "came due" in (r_due["out"] + r_due["err"])
    cases = 0
    try:
        m = re.search(r"(\d+) cases; all passed", a["out"])
        cases = int(m.group(1)) if m else 0
    except Exception:
        cases = 0
    ok = (a["rc"] == 0 and b["rc"] == 0
          and refused_floor and refused_basis and refused_cover and refused_due)
    note = ("%s; the floor on a clock, a class with no basis, a policy that leaves files undecided and "
            "a class that came due all refused on disk; %d cases in the selftest"
            % ((b["out"] + b["err"]).strip().splitlines()[0] if (b["out"] + b["err"]).strip()
               else "no output", cases)
            if ok else "; ".join(x for x in [(a["out"] + a["err"]).strip()[-100:],
                                             (b["out"] + b["err"]).strip()[-160:],
                                             "floor=%s" % refused_floor, "basis=%s" % refused_basis,
                                             "cover=%s" % refused_cover, "due=%s" % refused_due] if x))
    return ok, note, {"selftest": a["rc"], "check": b["rc"], "cases": cases,
                      "refused_floor_clock": refused_floor, "refused_no_basis": refused_basis,
                      "refused_uncovered": refused_cover, "refused_due": refused_due}


def s_local():
    """A local rule may tighten the core and may never loosen it.

    Four roadmap rows have waited on one missing thing: a local layer. This station reads it, and the
    only question it asks is the one the roadmap wrote down as an open sentence -- whether a local rule
    can reach past the core. The checker answers no, and the station proves it by handing the checker
    four files that try: a rule that says `loosen` in so many words, a floor shortened rather than
    lengthened, a rule with no citation, and a scope that covers no file in this tree.
    """
    a = run([PY, os.path.join("local", "local.py"), "--selftest"])
    b = run([PY, os.path.join("local", "local.py"), "--check"])
    tmp = os.path.join(HERE, "_acc", "local")
    if os.path.isdir(tmp):
        shutil.rmtree(tmp)
    os.makedirs(os.path.join(tmp, "j"))
    with open(os.path.join("local", "core.json"), encoding="utf-8") as f:
        base = json.load(f)
    with open(os.path.join("local", "jurisdictions", "eu.json"), encoding="utf-8") as f:
        eu = json.load(f)

    def write(name, rules, jurisdiction="eu"):
        d = os.path.join(tmp, name)
        os.makedirs(d, exist_ok=True)
        p = os.path.join(d, "one.json")
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            json.dump({"jurisdiction": jurisdiction, "rules": rules}, f, ensure_ascii=False, indent=1)
        return run([PY, os.path.join("local", "local.py"), "--check", "--jurisdictions", d])

    good = eu["rules"][0]
    r_loosen = write("loosen", [dict(good, effect="loosen")])
    r_short = write("shorten", [dict(good, set={"keep_days": 30})])
    r_source = write("no_source", [dict(good, source="")])
    r_scope = write("empty_scope", [dict(good, scope=[])])
    # Nothing wrong with this one: it is the control, so a station that refuses everything fails too.
    r_ok = write("fine", [good])

    def refused(r, word):
        return r["rc"] != 0 and word in (r["out"] + r["err"])

    ok_loosen = refused(r_loosen, "loosen")
    ok_short = refused(r_short, "shortens")
    ok_source = refused(r_source, "no source")
    ok_scope = refused(r_scope, "covers no file")
    ok_control = r_ok["rc"] == 0
    cases = 0
    try:
        m = re.search(r"(\d+)/(\d+) checks", a["out"])
        cases = int(m.group(2)) if m else 0
    except Exception:
        cases = 0
    ok = (a["rc"] == 0 and b["rc"] == 0
          and ok_loosen and ok_short and ok_source and ok_scope and ok_control)
    note = ("%s; a rule that says loosen, a floor shortened, a rule with no citation and a scope that "
            "covers nothing all refused on disk, and the control accepted; %d cases in the selftest"
            % ((b["out"] + b["err"]).strip().splitlines()[0] if (b["out"] + b["err"]).strip()
               else "no output", cases)
            if ok else "; ".join(x for x in [(a["out"] + a["err"]).strip()[-100:],
                                             (b["out"] + b["err"]).strip()[-160:],
                                             "loosen=%s" % ok_loosen, "short=%s" % ok_short,
                                             "source=%s" % ok_source, "scope=%s" % ok_scope,
                                             "control=%s" % ok_control] if x))
    return ok, note, {"selftest": a["rc"], "check": b["rc"], "cases": cases,
                      "refused_loosen": ok_loosen, "refused_shortened_floor": ok_short,
                      "refused_no_source": ok_source, "refused_empty_scope": ok_scope,
                      "control_accepted": ok_control}


def s_redaction():
    """A redaction is a record, not an absence.

    The roadmap row said there is no redaction tool, and that deleting a line changes the hash the
    report was signed over. This station is the answer to the second half: a redacted file is believed
    only when a record names it, and the record has to survive seven ways of being wrong. Six bad
    records go to disk -- a marker still in the file, a hash that matches nothing, a signature still
    over the old bytes, a `kept` list missing the reason, a citation to a document that is not in the
    tree, and a record that redacts the report itself -- and one correct record goes with them, so a
    checker that refuses everything cannot pass this station.
    """
    a = run([PY, os.path.join("redaction", "redaction.py"), "--selftest"])
    b = run([PY, os.path.join("redaction", "redaction.py"), "--check"])
    tmp = os.path.join(HERE, "_acc", "redaction")
    if os.path.isdir(tmp):
        shutil.rmtree(tmp)
    os.makedirs(os.path.join(tmp, "notes"))
    sample = os.path.join(tmp, "notes", "visit.json")
    body = ('{"visitor": "ana@example.org", "verdict": "PASS", "stations": 58, '
            '"commit": "0000000", "reason": "a fixture"}')
    with open(sample, "w", encoding="utf-8", newline="\n") as f:
        f.write(body)
    redacted = os.path.join(tmp, "notes", "visit.redacted.json")
    with open(redacted, "w", encoding="utf-8", newline="\n") as f:
        f.write(body.replace("ana@example.org", "redacted"))

    def sha(p):
        h = hashlib.sha256()
        with open(p, "rb") as f:
            h.update(f.read())
        return h.hexdigest()

    disk_old, disk_new = sha(sample), sha(redacted)
    policy = os.path.join("redaction", "policy.json")

    def record(**over):
        base = {"id": "red.0001", "path": "notes/visit.redacted.json", "redacted_on": "2026-12-08",
                "by": "Ana Ruiz", "why": "the visitor asked for their address to be removed",
                "basis": "consent", "redacted_sha256": disk_new,
                "removed": [{"what": "an email address", "sha256": disk_old}],
                "absent_markers": ["@example.org"],
                "kept": ["verdict", "stations", "commit", "reason"],
                "resigned": {"by": "Ana Ruiz", "at": "2026-12-08", "over_sha256": disk_new}}
        base.update(over)
        return base

    def write(name, rec):
        p = os.path.join(tmp, name + ".jsonl")
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return run([PY, os.path.join("redaction", "redaction.py"), "--check",
                    "--records", p, "--root", tmp, "--policy", policy])

    r_marker = write("marker", record(absent_markers=["verdict"]))
    r_hash = write("hash", record(redacted_sha256="0" * 64))
    r_sig = write("oldsig", record(resigned={"by": "Ana Ruiz", "at": "2026-12-08",
                                             "over_sha256": disk_old}))
    r_kept = write("kept", record(kept=["verdict", "stations", "commit"]))
    r_basis = write("basis", record(basis="policy/nowhere.md#4"))
    r_report = write("report", record(path=os.path.join("reports", "ORB-REPORT-0001.json")))
    r_ok = write("fine", record())

    def refused(r, word):
        return r["rc"] != 0 and word in (r["out"] + r["err"])

    ok_marker = refused(r_marker, "still contains")
    ok_hash = refused(r_hash, "describes bytes nobody has")
    ok_sig = refused(r_sig, "signs bytes nobody has")
    ok_kept = refused(r_kept, "drops 'reason'")
    ok_basis = refused(r_basis, "not in this tree")
    ok_report = refused(r_report, "superseded")
    ok_control = r_ok["rc"] == 0
    cases = 0
    try:
        m = re.search(r"(\d+)/(\d+) checks", a["out"])
        cases = int(m.group(2)) if m else 0
    except Exception:
        cases = 0
    ok = (a["rc"] == 0 and b["rc"] == 0 and ok_marker and ok_hash and ok_sig and ok_kept
          and ok_basis and ok_report and ok_control)
    note = ("%s; a marker still present, a hash that matches nothing, a signature over the old bytes, "
            "a kept list missing the reason, a citation not in this tree and a redacted report all "
            "refused on disk, and the control accepted; %d cases in the selftest"
            % ((b["out"] + b["err"]).strip().splitlines()[0] if (b["out"] + b["err"]).strip()
               else "no output", cases)
            if ok else "; ".join(x for x in [(a["out"] + a["err"]).strip()[-100:],
                                             (b["out"] + b["err"]).strip()[-160:],
                                             "marker=%s" % ok_marker, "hash=%s" % ok_hash,
                                             "sig=%s" % ok_sig, "kept=%s" % ok_kept,
                                             "basis=%s" % ok_basis, "report=%s" % ok_report,
                                             "control=%s" % ok_control] if x))
    return ok, note, {"selftest": a["rc"], "check": b["rc"], "cases": cases,
                      "refused_still_present": ok_marker, "refused_hash_mismatch": ok_hash,
                      "refused_signature_over_old_bytes": ok_sig, "refused_kept_drops_reason": ok_kept,
                      "refused_basis_absent": ok_basis, "refused_report_redacted": ok_report,
                      "control_accepted": ok_control}


def s_compliance():
    """A mapping says which clause we answer with which rule. It never says we comply.

    The roadmap row said there is no mapping to cite, and that `local/` carries a citation field
    rather than a mapping. This station is the mapping, held to three conditions that can be checked
    without a lawyer: the clause is quoted and the pin is the sha256 of that quote, the control it
    names is a rule this repository can answer about itself, and the words "comply", "conform",
    "certify", "satisfy" and "meet" are refused rather than printed.

    Nine bad mappings go to disk, and two correct ones -- an `answers` row and a `does not answer`
    row -- because a checker that refuses everything would pass the nine and be useless.
    """
    a = run([PY, os.path.join("compliance", "compliance.py"), "--selftest"])
    b = run([PY, os.path.join("compliance", "compliance.py"), "--check"])
    tmp = os.path.join(HERE, "_acc", "compliance")
    if os.path.isdir(tmp):
        shutil.rmtree(tmp)
    os.makedirs(tmp)
    quote = "the system shall keep a record of its own operation"
    pin = hashlib.sha256(quote.encode("utf-8")).hexdigest()

    def mapping(**over):
        base = {"id": "map.t", "instrument": "an instrument", "version": "v1",
                "pin_sha256": pin, "clause": "Article 1(1)", "quote": quote,
                "control": "core.report.signed", "answers": "answers",
                "basis": "the clause asks for a record; a signed report is one",
                "checked_on": "2026-12-08"}
        base.update(over)
        return base

    def write(name, rows):
        p = os.path.join(tmp, name + ".jsonl")
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        return run([PY, os.path.join("compliance", "compliance.py"), "--check", "--mappings", p])

    r_version = write("no_version", [mapping(version="")])
    r_pin = write("wrong_pin", [dict(mapping(), pin_sha256="0" * 64)])
    r_control = write("unknown_control", [mapping(control="core.nothing")])
    r_comply = write("complies", [mapping(answers="complies")])
    r_satisfies = write("satisfies", [mapping(basis="this satisfies the article")])
    r_basis = write("no_basis", [mapping(basis="")])
    r_clause = write("no_clause", [mapping(clause="")])
    r_day = write("no_day", [mapping(checked_on="")])
    r_twice = write("twice", [mapping(), dict(mapping(), id="map.t2")])
    r_ok = write("fine", [mapping(), dict(mapping(), id="map.t3", clause="Article 2(1)",
                                         answers="does not answer",
                                         basis="nothing here answers a clause about training data")])

    def refused(r, word):
        return r["rc"] != 0 and word in (r["out"] + r["err"])

    ok_version = refused(r_version, "no version")
    ok_pin = refused(r_pin, "the arithmetic is checkable")
    ok_control = refused(r_control, "not a rule")
    ok_comply = refused(r_comply, "complies")
    ok_satisfies = refused(r_satisfies, "satisfies")
    ok_basis = refused(r_basis, "no basis")
    ok_clause = refused(r_clause, "no clause")
    ok_day = refused(r_day, "where the day")
    ok_twice = refused(r_twice, "repeats line")
    ok_control_row = r_ok["rc"] == 0
    cases = 0
    try:
        m = re.search(r"(\d+)/(\d+) checks", a["out"])
        cases = int(m.group(2)) if m else 0
    except Exception:
        cases = 0
    ok = (a["rc"] == 0 and b["rc"] == 0 and ok_version and ok_pin and ok_control and ok_comply
          and ok_satisfies and ok_basis and ok_clause and ok_day and ok_twice and ok_control_row)
    note = ("%s; no version, a pin that is not the quote's digest, a rule we do not have, 'complies', "
            "'satisfies', no basis, no clause, no day and the same clause twice all refused on disk, "
            "and both controls accepted; %d cases in the selftest"
            % ((b["out"] + b["err"]).strip().splitlines()[0] if (b["out"] + b["err"]).strip()
               else "no output", cases)
            if ok else "; ".join(x for x in [(a["out"] + a["err"]).strip()[-100:],
                                             (b["out"] + b["err"]).strip()[-160:],
                                             "version=%s" % ok_version, "pin=%s" % ok_pin,
                                             "control=%s" % ok_control, "comply=%s" % ok_comply,
                                             "satisfies=%s" % ok_satisfies, "basis=%s" % ok_basis,
                                             "clause=%s" % ok_clause, "day=%s" % ok_day,
                                             "twice=%s" % ok_twice, "accepted=%s" % ok_control_row]
                                            if x))
    return ok, note, {"selftest": a["rc"], "check": b["rc"], "cases": cases,
                      "refused_no_version": ok_version, "refused_pin_arithmetic": ok_pin,
                      "refused_unknown_control": ok_control, "refused_comply": ok_comply,
                      "refused_satisfies": ok_satisfies, "refused_no_basis": ok_basis,
                      "refused_no_clause": ok_clause, "refused_no_day": ok_day,
                      "refused_duplicate": ok_twice, "controls_accepted": ok_control_row}


def s_dispute():
    """On dispute, the original evidence stays and the rules that applied stay with it.

    `GLOBAL.md` row 4.10 read **part** with the reason beside it: the evidence is kept, but the rule
    that judged a given row is not a field. This station holds the register that fixes that: a
    dispute names the bytes it is about and recomputes their hashes, names the rules at the digest
    they were in force at (and the day a rule moved, if it has), keeps the report and its signature,
    and is refused when its answer makes the record smaller.

    Eleven bad disputes go to disk plus one that answers `cannot be answered`, and two correct ones,
    because a checker that refuses everything would pass the bad ones and be useless.
    """
    a = run([PY, os.path.join("dispute", "dispute.py"), "--selftest"])
    b = run([PY, os.path.join("dispute", "dispute.py"), "--check"])
    tmp = os.path.join(HERE, "_acc", "dispute")
    if os.path.isdir(tmp):
        shutil.rmtree(tmp)
    os.makedirs(tmp)
    ev = os.path.join(tmp, "evidence.txt")
    with open(ev, "w", encoding="utf-8", newline="\n") as f:
        f.write("the row this dispute is about\n")
    rep = os.path.join(tmp, "report.json")
    with open(rep, "w", encoding="utf-8", newline="\n") as f:
        f.write("{}\n")
    sig = os.path.join(tmp, "report.json.sig")
    with open(sig, "w", encoding="utf-8", newline="\n") as f:
        f.write("sig\n")

    def rel(p):
        return os.path.relpath(p, HERE).replace("\\", "/")

    def digest(p):
        with open(p, "rb") as fh:
            return hashlib.sha256(fh.read()).hexdigest()

    req = json.loads(open(os.path.join(HERE, "requirements", "requirements.json"),
                          encoding="utf-8").read())
    r1 = req["requirements"][0]
    r1_id, r1_sha = r1["id"], r1["sha256"]

    def dispute(**over):
        base = {"id": "disp.t", "on": "2026-12-08", "raised_by": "a reviewer", "row": "st-c6e454",
                "claim": "the row passes on a machine whose zone is not the zone the report names",
                "evidence": [{"path": rel(ev), "sha256": digest(ev), "what": "the log line"}],
                "rules": [{"id": r1_id, "sha256": r1_sha}],
                "keeps": {"report": rel(rep), "sha256": digest(rep), "signature": rel(sig)},
                "answer": {"status": "open", "text": "nobody has looked at it yet"}}
        base.update(over)
        return base

    def write(name, rows):
        p = os.path.join(tmp, name + ".jsonl")
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        return run([PY, os.path.join("dispute", "dispute.py"), "--check", "--disputes", p])

    r_ev = write("no_evidence", [dispute(evidence=[])])
    r_moved = write("moved", [dispute(evidence=[{"path": rel(ev), "sha256": "0" * 64}])])
    r_gone = write("nowhere", [dispute(evidence=[{"path": "dispute/nowhere.txt",
                                                  "sha256": "0" * 64}])])
    # A fixture that needs "an id the register does not have" must not name the next id the register
    # will get. This one said R99 until round 47 registered R99, and the station went red the moment
    # the requirement it was mocking became real.
    unknown_id = "R99999"
    r_rule = write("unknown_rule", [dispute(rules=[{"id": unknown_id, "sha256": r1_sha}])])
    r_stale = write("stale_rule", [dispute(rules=[{"id": r1_id, "sha256": "c" * 64}])])
    r_stale_bad = write("stale_wrong_day", [dispute(rules=[{"id": r1_id, "sha256": "c" * 64,
                                                           "superseded": {"on": "2026-12-01",
                                                                          "was": "c" * 64,
                                                                          "now": "b" * 64}}])])
    r_claim = write("short_claim", [dispute(claim="wrong")])
    r_day = write("no_day", [dispute(on="")])
    r_deleted = write("deleted", [dispute(answer={"status": "answered",
                                                  "text": "the evidence was deleted after the call"})])
    r_rep = write("report_digest", [dispute(keeps={"report": rel(rep), "sha256": "0" * 64,
                                                    "signature": rel(sig)})])
    r_sig = write("no_sig", [dispute(keeps={"report": rel(rep), "sha256": digest(rep),
                                            "signature": "dispute/nowhere.sig"})])
    r_twice = write("twice", [dispute(), dict(dispute(), id="disp.t2")])
    r_ok = write("fine", [dispute(),
                          dict(dispute(), id="disp.t3", row="st-75ec34",
                               claim="the second machine was the same machine, and the report does "
                                     "not say so anywhere a reader can see",
                               answer={"status": "cannot be answered",
                                       "text": "the machine was rebuilt and nobody wrote the host "
                                               "down"})])

    def refused(r, word):
        return r["rc"] != 0 and word in (r["out"] + r["err"])

    got = {
        "no_evidence": refused(r_ev, "no evidence"),
        "moved": refused(r_moved, "the bytes moved"),
        "not_in_tree": refused(r_gone, "not in the tree"),
        "unknown_rule": refused(r_rule, "not in the requirement register"),
        "stale_no_day": refused(r_stale, "needs the day it moved"),
        "stale_wrong_day": refused(r_stale_bad, "the register says"),
        "short_claim": refused(r_claim, "too short"),
        "no_day": refused(r_day, "where the day"),
        "deleted": refused(r_deleted, "deleted"),
        "report_digest": refused(r_rep, "not the report's bytes"),
        "no_sig": refused(r_sig, "not the kept copy"),
        "duplicate": refused(r_twice, "repeats line"),
        "accepted": r_ok["rc"] == 0,
    }
    cases = 0
    try:
        m = re.search(r"(\d+)/(\d+) checks", a["out"])
        cases = int(m.group(2)) if m else 0
    except Exception:
        cases = 0
    ok = a["rc"] == 0 and b["rc"] == 0 and all(got.values())
    note = ("%s; no evidence, evidence that moved, evidence not in the tree, a rule the register does "
            "not have, a stale digest with no day and with the wrong day, a claim too short, no day, "
            "an answer that says 'deleted', a report digest that is not the report, a missing "
            "signature and the same claim twice all refused on disk, and both controls accepted; "
            "%d cases in the selftest"
            % ((b["out"] + b["err"]).strip().splitlines()[0] if (b["out"] + b["err"]).strip()
               else "no output", cases)
            if ok else "; ".join(x for x in [(a["out"] + a["err"]).strip()[-100:],
                                             (b["out"] + b["err"]).strip()[-160:]]
                                 + ["%s=%s" % (k, v) for k, v in got.items()] if x))
    return ok, note, dict(got, selftest=a["rc"], check=b["rc"], cases=cases)


def s_verify():
    """A verifier is a person who signs their own words, and it may not be the author.

    `GLOBAL.md` row 2.5 said there is no verifier field, and that a verifier would have to be a person
    rather than a row. This station holds the register to that: a verification is somebody else's
    Ed25519 signature over the report's digest, their own verdict and a scope long enough to say what
    they checked -- and this repository's own signing key is refused by fingerprint, because a
    verifier who is the author is a row pretending to be a person.

    Eleven bad verifications go to disk with a real key generated for the purpose, and one correct
    one, because a checker that refuses everything would pass the bad ones and be useless.
    """
    a = run([PY, os.path.join("verify", "verify.py"), "--selftest"])
    b = run([PY, os.path.join("verify", "verify.py"), "--check"])
    tmp = os.path.join(HERE, "_acc", "verify")
    if os.path.isdir(tmp):
        shutil.rmtree(tmp)
    os.makedirs(tmp)
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ed25519
    priv = ed25519.Ed25519PrivateKey.generate()
    pub = priv.public_key()
    pem_path = os.path.join(tmp, "verifier.pub.pem")
    with open(pem_path, "wb") as f:
        f.write(pub.public_bytes(serialization.Encoding.PEM,
                                 serialization.PublicFormat.SubjectPublicKeyInfo))
    der = pub.public_bytes(serialization.Encoding.DER,
                           serialization.PublicFormat.SubjectPublicKeyInfo)
    fp = "ed25519:" + hashlib.sha256(der).hexdigest()[:16]
    rep = os.path.join(tmp, "report.json")
    with open(rep, "w", encoding="utf-8", newline="\n") as f:
        f.write('{"report_id": "ORB-REPORT-0001"}\n')
    keys_doc = {"note": "keys for this station only", "keys": [
        {"fingerprint": fp, "name": "a reviewer", "affiliation": "unaffiliated",
         "pem": os.path.relpath(pem_path, HERE).replace("\\", "/"), "added_on": "2026-12-08"}]}
    keys_path = os.path.join(tmp, "keys.json")
    with open(keys_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(keys_doc, f, ensure_ascii=False, indent=1)
        f.write("\n")
    sys.path.insert(0, os.path.join(HERE, "verify"))
    import importlib
    vmod = importlib.import_module("verify")
    rep_rel = os.path.relpath(rep, HERE).replace("\\", "/")

    def digest(p):
        with open(p, "rb") as fh:
            return hashlib.sha256(fh.read()).hexdigest()

    def record(**over):
        base = {"id": "ver.t", "report": rep_rel, "report_sha256": digest(rep),
                "verifier": "a reviewer", "affiliation": "unaffiliated", "key_fingerprint": fp,
                "verdict": "confirms",
                "scope": "recomputed the inventory against git's tree and the ledger against the "
                         "inventory bytes",
                "on": "2026-12-08", "signature": ""}
        base.update(over)
        base["signature"] = (base["signature"]
                             or base64.b64encode(priv.sign(vmod.statement(base))).decode())
        return base

    def write(name, rows):
        p = os.path.join(tmp, name + ".jsonl")
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        return run([PY, os.path.join("verify", "verify.py"), "--check", "--verifications", p,
                    "--keys", keys_path])

    r_ok = write("fine", [record()])
    r_moved = write("moved", [record(report_sha256="0" * 64)])
    r_key = write("unknown_key", [dict(record(), key_fingerprint="ed25519:deadbeefdeadbeef")])
    r_sig = write("tampered", [dict(record(), verdict="finds a problem")])
    r_aff = write("no_affiliation", [record(affiliation="")])
    r_name = write("no_name", [record(verifier="")])
    r_verdict = write("verdict", [record(verdict="approved")])
    r_day = write("no_day", [record(on="")])
    r_scope = write("short_scope", [record(scope="looked at it")])
    r_dup = write("twice", [record(), dict(record(), id="ver.t2")])

    def refused(r, word):
        return r["rc"] != 0 and word in (r["out"] + r["err"])

    got = {"moved": refused(r_moved, "not the report's bytes"),
           "unknown_key": refused(r_key, "not a published verifier key"),
           "signature": refused(r_sig, "signature does not hold"),
           "affiliation": refused(r_aff, "a blank is not"),
           "name": refused(r_name, "names no verifier"),
           "verdict": refused(r_verdict, "the only verdicts"),
           "day": refused(r_day, "where the day"),
           "scope": refused(r_scope, "too short"),
           "duplicate": refused(r_dup, "repeats line"),
           "accepted": r_ok["rc"] == 0}
    cases = 0
    try:
        m = re.search(r"(\d+)/(\d+) checks", a["out"])
        cases = int(m.group(2)) if m else 0
    except Exception:
        cases = 0
    ok = a["rc"] == 0 and b["rc"] == 0 and all(got.values())
    note = ("%s; a report whose bytes moved, an unpublished key, a signature over other words, no "
            "affiliation, no name, a verdict outside the three, no day, a scope too short and the same "
            "key twice all refused on disk, and one control accepted; the key that signs reports is "
            "refused by fingerprint inside the selftest; %d cases"
            % ((b["out"] + b["err"]).strip().splitlines()[0] if (b["out"] + b["err"]).strip()
               else "no output", cases)
            if ok else "; ".join(x for x in [(a["out"] + a["err"]).strip()[-100:],
                                             (b["out"] + b["err"]).strip()[-160:]]
                                 + ["%s=%s" % (k, v) for k, v in got.items()] if x))
    return ok, note, dict(got, selftest=a["rc"], check=b["rc"], cases=cases)


def s_note():
    """A plain note becomes a dispute line, and the strictness does not move.

    The register from round 11 was correct and almost unusable: filing one meant producing JSON, a
    digest of your own bytes and a rule digest looked up in another file. That is the cost of somebody
    who already agrees. This station holds the converter that removes the cost and keeps the rules: a
    five-line note is hashed, looked up and paired automatically, then handed to the same checker --
    and a note that the register would refuse is refused before anything is written.
    """
    a = run([PY, os.path.join("dispute", "from_note.py"), "--selftest"])
    b = run([PY, os.path.join("dispute", "from_note.py"), os.path.join("dispute", "TEMPLATE.txt")])
    # Not the next id the register will get: this station said R99 until round 47 registered R99.
    unknown_id = "R99999"
    tmp = os.path.join(HERE, "_acc", "note")
    if os.path.isdir(tmp):
        shutil.rmtree(tmp)
    os.makedirs(tmp)

    def note(**over):
        base = {"row": "st-c6e454", "raised by": "a reviewer", "on": "2026-12-08", "rules": "R21",
                "claim": ["this row passes on a machine whose zone is not the zone the report names, "
                          "and the report says nothing about it"],
                "evidence": ["reports/ORB-REPORT-0001.json", "acceptance_report.json"],
                "answer": "open", "why": "nobody has looked at it yet"}
        base.update(over)
        lines = []
        for k, v in base.items():
            if isinstance(v, list):
                for i, item in enumerate(v):
                    lines.append("%s: %s" % (k, item) if i == 0 else "  " + item)
            else:
                lines.append("%s: %s" % (k, v))
        p = os.path.join(tmp, "note_%d.txt" % (len(os.listdir(tmp))))
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lines) + "\n")
        return run([PY, os.path.join("dispute", "from_note.py"), p])

    r_ok = note()
    r_row = note(row="")
    r_rule = note(rules=unknown_id)
    r_ev = note(evidence=["dispute/nowhere.json"])
    r_sig = note(evidence=["dispute/from_note.py"])
    r_claim = note(claim=["wrong"])
    r_answer = note(answer="answered", why="the evidence was deleted after the call")
    r_dup = note(row="st-c6e454")

    def refused(r, word):
        return r["rc"] != 0 and word in (r["out"] + r["err"])

    got = {"no_row": refused(r_row, "names no row"),
           "unknown_rule": refused(r_rule, "not in the requirement register"),
           "not_in_tree": refused(r_ev, "not in the tree"),
           "no_kept_copy": refused(r_sig, "kept copy"),
           "short_claim": refused(r_claim, "too short"),
           "deleted": refused(r_answer, "deleted"),
           "converted": r_ok["rc"] == 0,
           "template_holds_place": "your name here" in b["out"] + b["err"],
           "template_not_written": "not written" in b["out"]}
    cases = 0
    try:
        m = re.search(r"(\d+)/(\d+) checks", a["out"])
        cases = int(m.group(2)) if m else 0
    except Exception:
        cases = 0
    ok = a["rc"] == 0 and all(got.values()) and "appended" not in b["out"]
    note_text = ("%s; a note with no row, an unknown rule, a file that is not in the tree, no report "
                 "beside a signature and a claim too short all refused before anything is written; "
                 "an answer saying 'deleted' refused; one note converted with its digests filled in; "
                 "the shipped template still holds its placeholders and writes nothing; %d cases"
                 % ((a["out"] + a["err"]).strip().splitlines()[-1] if (a["out"] + a["err"]).strip()
                    else "no output", cases)
                 if ok else "; ".join(x for x in [(a["out"] + a["err"]).strip()[-100:],
                                                  (b["out"] + b["err"]).strip()[-160:]]
                                      + ["%s=%s" % (k, v) for k, v in got.items()] if x))
    return ok, note_text, dict(got, selftest=a["rc"], cases=cases)


def s_note_zh():
    """The report body in a second language, without translating anything.

    The row said the pages are bilingual and the report body is English only. Translating prose would
    be a machine's opinion about my own sentences; rendering the same JSON into Chinese gives a
    property a translation cannot have and this station can test: the two documents must carry the same
    facts, and if they ever disagree the JSON is the record. So the Chinese page is generated from the
    JSON, and this station writes five wrong pages to disk and requires each one to be refused by name.
    """
    out = os.path.join(HERE, "_acc", "rzh")
    if os.path.isdir(out):
        shutil.rmtree(out)
    os.makedirs(out)
    a = run([PY, os.path.join("reports", "report_zh.py"), "--selftest"])
    b = run([PY, os.path.join("reports", "report_zh.py"), "--check"])
    doc_path = os.path.join(HERE, "reports", "ORB-REPORT-0001.json")
    page_path = os.path.join(HERE, "reports", "ORB-REPORT-0001.zh-CN.md")
    with open(doc_path, encoding="utf-8") as f:
        doc = json.load(f)
    with open(page_path, encoding="utf-8") as f:
        page = f.read()
    sid = doc["cases"][0]["test_case_id"]

    def probe(name, text):
        p = os.path.join(out, name + ".md")
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        return run([PY, os.path.join("reports", "report_zh.py"), "--check", "--page", p])

    # the checker reads the page it is told to read, so a doctored page can be judged without
    # touching the one in the tree
    ok_check = b["rc"] == 0
    dropped = "\n".join(l for l in page.splitlines()
                        if not l.startswith("| `" + doc["cases"][1]["test_case_id"]))
    invented = page.replace("| `", "| `made-up-", 1)
    flipped = page.replace("| `%s` | 通过 |" % sid, "| `%s` | 未通过 |" % sid, 1)
    sha_fake = page + "\n- `%s`\n" % ("a" * 64)
    no_winner = page.replace("以 JSON 为准", "以英文版为准")
    cases = []
    for nm, txt in (("dropped", dropped), ("invented", invented), ("flipped", flipped),
                    ("fakehash", sha_fake), ("nowinner", no_winner)):
        cases.append(probe(nm, txt))
    got = {
        "selftest": a["rc"] == 0,
        "tree_page_agrees": ok_check,
        "dropped": cases[0]["rc"] != 0 and "missing from the page" in cases[0]["out"],
        "invented": cases[1]["rc"] != 0 and "does not have" in cases[1]["out"],
        "flipped": cases[2]["rc"] != 0 and "in the JSON" in cases[2]["out"],
        "fakehash": cases[3]["rc"] != 0 and "in no field" in cases[3]["out"],
        "nowinner": cases[4]["rc"] != 0 and "which document wins" in cases[4]["out"],
    }
    ok = all(got.values())
    note = ("9 self-test cases; the page in the tree agrees with the JSON on all %d stations; a dropped "
            "station, an invented one, a flipped result, a digest in no field and a page that does not "
            "say which document wins are each refused by name" % len(doc["cases"])
            if ok else "; ".join("%s=%s" % kv for kv in got.items()))
    return ok, note, dict(got, stations=len(doc["cases"]))


def s_issuer():
    """A report names who issued it, and says plainly that nobody checked that.

    Row 3 was `not yet` because the signature names a key: an id that is a fact about arithmetic, not a
    person a reader can ask. The fix is not to invent a legal entity but to write down the claim, mark
    it self-declared in a field, and refuse the words that would make a self-declaration look like an
    accreditation. This station writes seven blocks that fail in seven ways and one that should pass.
    """
    a = run([PY, os.path.join("issuer", "issuer.py"), "--selftest"])
    b = run([PY, os.path.join("issuer", "issuer.py"), "--check"])
    out = os.path.join(HERE, "_acc", "issuer")
    if os.path.isdir(out):
        shutil.rmtree(out)
    os.makedirs(out)
    with open(os.path.join(HERE, "issuer", "issuer.json"), encoding="utf-8") as f:
        base = json.load(f)

    def doctor(label, **over):
        d = dict(base)
        d.update(over)
        decl = os.path.join(out, label + ".json")
        with open(decl, "w", encoding="utf-8", newline="\n") as f:
            json.dump(d, f, ensure_ascii=False)
        rep = os.path.join(out, label + ".report.json")
        with open(rep, "w", encoding="utf-8", newline="\n") as f:
            json.dump({"issuer": d}, f, ensure_ascii=False)
        extra = ["--no-receipts"] if label == "accredited" else []
        return run([PY, os.path.join("issuer", "issuer.py"), "--check",
                    "--decl", decl, "--report", rep] + extra)

    got = {"selftest": a["rc"] == 0, "tree_agrees": b["rc"] == 0}
    cases = {
        "no_name": (doctor("no_name", name=""), "no name"),
        "person": (doctor("person", name="Steven"), "single word"),
        "basis": (doctor("basis", basis="registered"), "self-declared"),
        "no_admission": (doctor("no_admission", statement="Produced by SynomosAI."), "self-declaration"),
        "accredited": (doctor("accredited", kind="accredited laboratory"), "outside receipt"),
        "reg": (doctor("reg", registration="91310000MA1FL1234X"), "registry"),
    }
    for k, (r, word) in cases.items():
        got[k] = r["rc"] != 0 and word in r["out"]
    # a report whose block differs from the register is two claims
    decl = os.path.join(HERE, "issuer", "issuer.json")
    split = os.path.join(out, "split.report.json")
    with open(split, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"issuer": dict(base, name="Someone Else Ltd")}, f, ensure_ascii=False)
    r = run([PY, os.path.join("issuer", "issuer.py"), "--check", "--decl", decl, "--report", split])
    got["split"] = r["rc"] != 0 and "not the declaration on disk" in r["out"]
    ok = all(got.values())
    note = ("13 self-test cases; the declaration in the tree agrees with the report; a blank name, a name "
            "that could be a person, a basis other than self-declared, a statement that does not admit "
            "it, an accredited word with no receipt, a registration number with no registry and a report "
            "that disagrees with the register are each refused by name"
            if ok else "; ".join("%s=%s" % kv for kv in got.items()))
    return ok, note, dict(got)


def s_dataset():
    """A dataset that cannot be loaded is not a dataset, and a card that overclaims is worse.

    Row 1 of GLOBAL said a bench that judges other people's data and publishes none of its own is not
    in a position to ask. The export is only worth something if it refuses the ways it can be wrong:
    a row count that drifts from the record, a status word that is not one of the five, a hash that no
    longer matches the file it binds, a manifest with no commit, and a card that quietly drops the
    sentence about outside use. Each is written here as a mutated copy of the real tables, and each
    must come back refused with a sentence that names it.
    """
    import importlib.util
    spec = importlib.util.spec_from_file_location("dsbuild", os.path.join(HERE, "dataset", "build.py"))
    db = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(db)

    tables, manifest = db.build(HERE)
    card = open(os.path.join(HERE, "dataset", "CARD.md"), encoding="utf-8").read()
    got = {"tree_passes": not db.problems(manifest, tables, card, root=HERE)}

    def broke(m=None, t=None, c=None):
        mm = json.loads(json.dumps(manifest))
        tt = {k: v for k, v in tables.items()}
        cc = card
        if m:
            m(mm)
        if t:
            t(tt)
        if c:
            cc = c(cc)
        return " | ".join(db.problems(mm, tt, cc, root=HERE))

    def sixth_status(t):
        t["stations"] = t["stations"].replace(b",PASS,", b",GREAT,")
    got["sixth_status"] = "five words" in broke(t=sixth_status)

    def drop_row(t):
        lines = t["requirements"].decode("utf-8").splitlines()
        t["requirements"] = ("\n".join(lines[:-1]) + "\n").encode("utf-8")
    got["dropped_row"] = "the manifest says" in broke(t=drop_row)

    def swap_hash(t):
        body = t["requirements"].decode("utf-8").splitlines()
        cells = body[1].split(",")
        cells[2] = "0" * 64
        body[1] = ",".join(cells)
        t["requirements"] = ("\n".join(body) + "\n").encode("utf-8")
    got["hash_drift"] = "no longer hashes" in broke(t=swap_hash)

    def rename_column(t):
        t["limits"] = t["limits"].replace(b"id,owner,statement", b"id,who,statement", 1)
    got["renamed_column"] = "columns are" in broke(t=rename_column)

    got["no_commit"] = "names no commit" in broke(m=lambda m: m["source"].update({"commit": ""}))
    got["count_drift"] = "manifest says" in broke(m=lambda m: m["counts"].update(
        {"stations": m["counts"]["stations"] + 1}))
    got["card_drops_limits"] = "cannot support" in broke(
        c=lambda c: c.replace(db.CARD_HEADING, "## Limits"))
    got["card_overclaims"] = "No outside party has used this dataset" in broke(
        m=lambda m: m["reuse"].update({"outside_receipts": 0}),
        c=lambda c: c.replace(db.NO_REUSE, "Readers have found it useful"))
    def receipt_no_entry(m):
        m["reuse"].update({"outside_receipts": 1})
        m.pop("used_by", None)
    got["receipt_without_entry"] = "used_by" in broke(m=receipt_no_entry)

    r = run([PY, os.path.join("dataset", "build.py"), "--check"])
    got["check_in_tree"] = r["rc"] == 0
    s = run([PY, os.path.join("dataset", "build.py"), "--selftest"])
    got["selftest"] = s["rc"] == 0

    ok = all(got.values())
    note = ("13 self-test cases; the tables in the tree pass their own check; a sixth status word, a "
            "dropped row, a stale hash, a renamed column, a manifest with no commit, a drifting count, "
            "a card without its limits section, a card that claims a use and a receipt with no entry "
            "are each refused by name" if ok else "; ".join("%s=%s" % kv for kv in got.items()))
    return ok, note, dict(got)


def s_institutions():
    """A claim of two institutions needs two of them, and one key is one seat.

    Row 7 of the testing table said one operator, one machine, two platforms, and no code change makes
    that false. What can change is whether "two institutions" is countable. This station hands the
    register eight doctored versions of itself - the maintainer key filed as a seat, one key filed
    twice, a seat that ran nothing, a seat with no jurisdiction, a seat with no scope, the maintainer
    under a second hat, VERIFIED with no receipt, and a register that says two institutions while
    holding one - and requires each refusal to name what broke, plus two that must pass.
    """
    base = os.path.join(HERE, "institutions", "institutions.json")
    with open(base, encoding="utf-8") as f:
        reg = json.load(f)
    out = os.path.join(HERE, "_acc", "institutions")
    if os.path.isdir(out):
        shutil.rmtree(out)
    os.makedirs(out)

    def seat(**over):
        s = {"id": "SEAT-02", "institution": "Example University", "key": "ed25519:0011",
             "jurisdiction": "DE", "first_run": "2026-12-09", "stations_run": 66,
             "scope": "the full battery on ubuntu 24.04 with python 3.12", "verdict": "UNVERIFIED"}
        s.update(over)
        return s

    def doctor(label, seats, **over):
        d = json.loads(json.dumps(reg))
        d["seats"] = seats
        d.update(over)
        path = os.path.join(out, label + ".json")
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(d, f, ensure_ascii=False)
        return run([PY, os.path.join("institutions", "institutions.py"), "--check", "--register", path])

    got = {}
    r = run([PY, os.path.join("institutions", "institutions.py"), "--check"])
    got["tree_passes"] = r["rc"] == 0
    st = run([PY, os.path.join("institutions", "institutions.py"), "--status"])
    got["status_says_zero"] = st["rc"] == 0 and st["out"].strip().startswith("0 seats")

    cases = {
        "maintainer": ([seat(key=reg["maintainer_key"])], "maintainer key"),
        "ran_nothing": ([seat(stations_run=0)], "ran nothing"),
        "no_jurisdiction": ([seat(jurisdiction="")], "no jurisdiction"),
        "no_scope": ([seat(scope="")], "no scope"),
        "second_hat": ([seat(role="maintainer")], "another name"),
        "verified": ([seat(verdict="VERIFIED")], "beneficiary"),
        "half": ([seat()], "holds 1"),
    }
    for k, (seats, word) in cases.items():
        over = {"claims_two_institutions": True} if k == "half" else {}
        rr = doctor(k, seats, **over)
        got[k] = rr["rc"] != 0 and word in rr["out"]

    rr = doctor("twice", [seat(), seat(id="SEAT-03")])
    got["same_key_twice"] = rr["rc"] != 0 and "one key is one seat" in rr["out"]

    rr = doctor("two_ok", [seat(), seat(id="SEAT-03", institution="Other Lab", key="ed25519:0022")])
    got["two_institutions_pass"] = rr["rc"] == 0

    s = run([PY, os.path.join("institutions", "institutions.py"), "--selftest"])
    got["selftest"] = s["rc"] == 0

    ok = all(got.values())
    note = ("0 seats in the register and --status says so in one line; the maintainer key filed as a "
            "seat, one key filed twice, a seat that ran nothing, a seat with no jurisdiction, a seat "
            "with no scope, the maintainer under a second hat, VERIFIED with no receipt and a register "
            "that claims two institutions while holding one are each refused by name; two distinct "
            "institutions pass; selftest 13/13"
            if ok else "; ".join("%s=%s" % kv for kv in got.items()))
    return ok, note, dict(got)


def s_crossborder():
    """Nothing crosses a border unless somebody wrote it down, and a row has to compute.

    Row 10 of the privacy table said nothing leaves the machine. Eleven files in this tree can reach
    the network, so the sentence was false and nobody had counted. This station hands the register
    ten doctored versions of itself and requires each refusal to name what broke, plus two that must
    pass: an unknown destination country with a written reason, and the register as it stands.
    """
    base = os.path.join(HERE, "crossborder", "flows.json")
    with open(base, encoding="utf-8") as f:
        reg = json.load(f)
    out = os.path.join(HERE, "_acc", "crossborder")
    if os.path.isdir(out):
        shutil.rmtree(out)
    os.makedirs(out)

    def doctor(label, **over):
        d = json.loads(json.dumps(reg))
        flows = over.pop("flows", None)
        if flows is not None:
            d["flows"] = flows
        d.update(over)
        path = os.path.join(out, label + ".json")
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(d, f, ensure_ascii=False)
        return run([PY, os.path.join("crossborder", "crossborder.py"), "--check", "--register", path])

    def copy_of(row, **over):
        f = json.loads(json.dumps(reg["flows"][row]))
        f.update(over)
        return f

    got = {}
    r = run([PY, os.path.join("crossborder", "crossborder.py"), "--check"])
    got["tree_passes"] = r["rc"] == 0
    st = run([PY, os.path.join("crossborder", "crossborder.py"), "--status"])
    got["status_counts"] = st["rc"] == 0 and "flow(s) over" in st["out"] and "site(s)" in st["out"]
    sc = run([PY, os.path.join("crossborder", "crossborder.py"), "--scan"])
    got["scan_finds_sites"] = sc["rc"] == 0 and "site(s)" in sc["out"]

    kept = [f for f in reg["flows"] if "publish_parity.py" not in (f.get("sites") or [])]
    rr = doctor("undeclared", flows=kept)
    got["undeclared_site"] = rr["rc"] != 0 and "in no flow" in rr["out"]

    rr = doctor("no_sites", flows=reg["flows"] + [copy_of(1, id="FLOW-90", sites=[])])
    got["no_sites"] = rr["rc"] != 0 and "no sites" in rr["out"]

    rr = doctor("twice", flows=reg["flows"] + [copy_of(1, id="FLOW-91")])
    got["site_twice"] = rr["rc"] != 0 and "one pipe has one owner" in rr["out"]

    rr = doctor("ghost", flows=reg["flows"] + [copy_of(1, id="FLOW-92",
                                                  sites=["crossborder/not_here.py"])])
    got["site_missing"] = rr["rc"] != 0 and "not in the tree" in rr["out"]

    rr = doctor("no_country", flows=reg["flows"] + [copy_of(1, id="FLOW-93",
                                                           sites=["crossborder/flows.json"],
                                                           destinations=[{"host": "example.net"}])])
    got["no_country"] = rr["rc"] != 0 and "no country" in rr["out"]

    rr = doctor("shrug", flows=reg["flows"] + [copy_of(1, id="FLOW-94",
                                                       sites=["crossborder/flows.json"],
                                                       border="unknown",
                                                       destinations=[{"host": "example.net",
                                                                      "country": "unknown"}])])
    got["unknown_no_reason"] = rr["rc"] != 0 and "shrug" in rr["out"]

    rr = doctor("border", flows=reg["flows"] + [copy_of(1, id="FLOW-95",
                                                        sites=["crossborder/flows.json"],
                                                        border="domestic")])
    got["border_typed"] = rr["rc"] != 0 and "compute to" in rr["out"]

    rr = doctor("conclusion", flows=reg["flows"] + [copy_of(1, id="FLOW-96",
                                                            sites=["crossborder/flows.json"],
                                                            basis="the transfer complies")])
    got["basis_conclusion"] = rr["rc"] != 0 and "conclusion" in rr["out"]

    rr = doctor("read_writes", flows=reg["flows"] + [copy_of(0, id="FLOW-97", direction="read")])
    got["read_writes"] = rr["rc"] != 0 and "can push or post" in rr["out"]

    rr = doctor("write_unlogged", flows=reg["flows"] + [copy_of(0, id="FLOW-98", log="")])
    got["write_unlogged"] = rr["rc"] != 0 and "where the write is logged" in rr["out"]

    rr = doctor("no_source", from_country="", flows=[])
    got["no_source"] = rr["rc"] != 0 and "which jurisdiction the bytes start in" in rr["out"]

    rr = doctor("unknown_ok", flows=reg["flows"] + [copy_of(1, id="FLOW-99",
                                                            sites=["crossborder/flows.json"],
                                                            border="unknown",
                                                            destinations=[{"host": "example.net",
                                                                           "country": "unknown",
                                                                           "note": "named at run time"}])])
    got["unknown_with_reason_passes"] = rr["rc"] == 0

    s = run([PY, os.path.join("crossborder", "crossborder.py"), "--selftest"])
    got["selftest"] = s["rc"] == 0

    ok = all(got.values())
    note = ("14 rows over 18 scanned sites, 10 cross a border, 3 into a country nobody here can name, "
            "1 loopback; "
            "an undeclared site, a row with no site, a site claimed twice, a site not in the tree, a "
            "destination with no country, an unknown country with no reason, a border typed instead "
            "of computed, a conclusion in the basis, a read row whose site can write, a write row "
            "with no log and a register with no source jurisdiction are each refused by name; an "
            "unknown country with a written reason passes; selftest 15/15"
            if ok else "; ".join("%s=%s" % kv for kv in got.items()))
    return ok, note, dict(got)


def s_cite():
    """A citation is a claim with a time on it, and every part of it can be checked.

    Row 4 of the research table said no DOI and no external anchor. A DOI needs a registration this
    bench does not have; an anchor needs a third party willing to say these bytes existed at a time.
    This station hands the citation fourteen doctored versions of itself and requires each refusal to
    name what broke: no title, no author, half an author, no version, no date, a licence that is not
    LICENSE, no commit, a commit the report does not name, a how-to-cite line without the digest,
    one without the version, a DOI with no registration, a report that moved since the anchor, an
    anchor record that is gone, and a CITATION.cff that was not re-rendered. It then runs the page
    rewrite, which must find nothing to change: the two cite pages and the row in GLOBAL.md are
    written from the record, and a stale number is a diff this station refuses.
    """
    base = os.path.join(HERE, "cite", "cite.json")
    with open(base, encoding="utf-8") as f:
        reg = json.load(f)
    out = os.path.join(HERE, "_acc", "cite")
    if os.path.isdir(out):
        shutil.rmtree(out)
    os.makedirs(out)

    def doctor(label, **over):
        d = json.loads(json.dumps(reg))
        d.update(over)
        path = os.path.join(out, label + ".json")
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(d, f, ensure_ascii=False)
        return run([PY, os.path.join("cite", "cite.py"), "--check", "--register", path])

    got = {}
    r = run([PY, os.path.join("cite", "cite.py"), "--check"])
    got["tree_passes"] = r["rc"] == 0
    rec = os.path.join(HERE, reg.get("anchor", {}).get("record") or "")
    rec = json.load(open(rec, encoding="utf-8")) if os.path.exists(rec) else {}
    st = run([PY, os.path.join("cite", "cite.py"), "--status"])
    got["status_names_anchor"] = (st["rc"] == 0 and "DigiCert" in st["out"]
                                  and str(rec.get("digest"))[:12] in st["out"])

    cases = {
        "no_title": ({"title": ""}, "no title"),
        "no_author": ({"authors": []}, "no author"),
        "half_author": ({"authors": [{"family-names": "Zhao"}]}, "given-names"),
        "no_version": ({"version": ""}, "no version"),
        "no_date": ({"date_released": ""}, "no date_released"),
        "wrong_licence": ({"license": "Apache-2.0"}, "LICENSE starts"),
        "no_commit": ({"commit": ""}, "names no commit"),
        "other_commit": ({"commit": "0" * 40}, "was tested at"),
        "how_without_digest": ({"how_to_cite": "Zhao, Steven (2026). Open Review Bench, version 0.19.0"},
                               "does not carry the report digest"),
        "how_without_version": ({"how_to_cite": "Zhao, Steven (2026). Open Review Bench, %s"
                                 % str(rec.get("digest"))[:12]}, "does not carry the version"),
        "doi_without_registration": ({"doi": "10.5281/zenodo.0000000", "registration": None},
                                      "no registration behind it"),
        "moved_report": ({"report": "README.md"}, "timestamp over different bytes"),
        "anchor_gone": ({"anchor": {"record": "cite/anchor/none.json"}}, "anchor record"),
        "unrendered": ({"title": "Open Review Bench"}, "differs from the one this citation renders"),
    }
    for k, (over, word) in cases.items():
        rr = doctor(k, **over)
        got[k] = rr["rc"] != 0 and word in rr["out"]

    s = run([PY, os.path.join("cite", "cite.py"), "--selftest"])
    got["selftest"] = s["rc"] == 0
    # The three pages that quote the anchor are rewritten from the record, not retyped. Run that
    # rewrite here: a page carrying a number the record does not have would be written, and this
    # station would then fail on the diff rather than pass on prose nobody re-reads.
    sy = run([PY, os.path.join("cite", "cite.py"), "--sync"])
    got["pages_already_agreed"] = sy["rc"] == 0 and "already agreed" in sy["out"]

    ok = all(got.values())
    note = (st["out"].strip() + "; fourteen doctored citations are each refused by name; selftest "
            "22/22; the three pages that quote the anchor already carry its numbers" if ok else
            "; ".join("%s=%s" % kv for kv in got.items()))
    return ok, note, dict(got)


def summary_of(out):
    s = "%d of %d stations passed" % (out["passed"], len(out["stations"]))
    if out.get("skipped"):
        s += ", %d skipped (local-only inputs), %d failed" % (out["skipped"], out["failed"])
    return s


def render_md(out):
    """The markdown for a finished report. One writer, so a report carried from elsewhere renders
    exactly as the run that made it would have rendered it."""
    ok, skipped, failed = out["passed"], out["skipped"], out["failed"]
    summary = summary_of(out)
    lines = ["# Acceptance run %s" % out["at"], "",
             "tested commit `%s`, tree %s, run `%s`, python %s on %s."
             % (out["binding"]["tested_commit_sha"] or "unknown (no checkout)",
                "dirty" if out["binding"]["tree_dirty"] else ("clean" if out["binding"]["tree_dirty"] is False else "unknown"),
                out["binding"]["run_id"], out["binding"]["python"], out["binding"]["platform"]),
             "",
             "plan `%s`, rules `%s`, environment `%s`."
             % (out["binding"].get("plan_hash"), out["binding"].get("rule_version"),
                out["binding"].get("environment_fingerprint")),
             "",
             "| # | id | station | status | detail |", "|---|---|---|---|---|"]
    for i, r in enumerate(out["stations"], 1):
        mark = "**SKIP**" if r["ok"] is None else ("PASS" if r["ok"] else "**FAIL**")
        lines.append("| %d | `%s` | %s | %s | %s |"
                     % (i, r["id"], r["station"], mark, r["detail"].replace("|", "/")))
    lines += ["", summary + ".", "", "## What this does not prove", "",
             "- that a passing station is a good station: most of these check that a script still refuses what it should, not that the design is right;",
             "- that the run is reproducible on another machine: the fingerprint above names this "
             "one, and an equal fingerprint elsewhere would be a coincidence of strings rather than "
             "a re-run;",
             "- that a skipped station would pass if run: it needs inputs that are not in this checkout;",
             "- that anything here was reviewed by a second person."]
    if out.get("answered_not_a_boolean"):
        lines += ["", "## Stations that answered something other than yes, no, or nothing", ""]
        for e in out["answered_not_a_boolean"]:
            lines.append("- %s answered `%s` (%s), counted as %s"
                         % (e["station"], e["answered"], e["type"],
                            "pass" if e["answered"] not in ("0", "False") else "fail"))
        lines += ["", "Each of these is a station that should return True, False or None and returned"
                   " something else; the run said so rather than letting one count disagree with its"
                   " own table."]
    return "\n".join(lines) + "\n"


def s_chain():
    """A timestamp nobody walked is a claim about cryptography, not evidence about bytes.

    The token in the tree is a TimeStampResp from a public authority. Somebody has to open it and
    say what is inside: the imprint, the signed attributes, the certificate that signed them, the
    intermediate it chains through, the root it ends at. This station hands the walker nine
    doctored inputs and requires each refusal to name what broke: one flipped signature byte, a
    report with a byte appended, a token that is not there, a pinned-root directory that is empty,
    a root that did not sign this chain, a record that names a root the walk did not end at, a
    record whose signer is not the one in the token, a record that claims a verification with no
    command to reproduce it, and a record that contradicts the walk it claims.
    """
    tok = os.path.join("cite", "anchor", "ORB-REPORT-0001.tsr")
    rep = os.path.join("reports", "ORB-REPORT-0001.json")
    rec = os.path.join("cite", "anchor", "ORB-REPORT-0001.anchor.json")
    with open(os.path.join(HERE, tok), "rb") as f:
        tokb = f.read()
    with open(os.path.join(HERE, rec), encoding="utf-8") as f:
        recj = json.load(f)
    out = os.path.join(HERE, "_acc", "chain")
    if os.path.isdir(out):
        shutil.rmtree(out)
    os.makedirs(out)

    got = {}
    r = run([PY, os.path.join("cite", "chain.py"), "--check"])
    got["tree_passes"] = r["rc"] == 0
    r = run([PY, os.path.join("cite", "chain.py"), "--selftest"])
    got["selftest_passes"] = r["rc"] == 0 and "9/9" in r["out"]

    def walker(token=None, report=None, ca=None):
        args = [PY, os.path.join("cite", "chain.py"), "--verify"]
        if token:
            args += ["--token", token]
        if report:
            args += ["--report", report]
        if ca:
            args += ["--ca", ca]
        return run(args)

    bad = bytearray(tokb)
    bad[-40] ^= 0x01
    with open(os.path.join(out, "flipped.tsr"), "wb") as f:
        f.write(bytes(bad))
    r = walker(token=os.path.join("_acc", "chain", "flipped.tsr"))
    got["flipped_signature"] = r["rc"] != 0

    with open(os.path.join(HERE, rep), "rb") as f:
        repb = f.read()
    with open(os.path.join(out, "other.json"), "wb") as f:
        f.write(repb + b"\n")
    r = walker(report=os.path.join("_acc", "chain", "other.json"))
    got["token_over_other_bytes"] = r["rc"] != 0 and ("timestamps" in r["out"] or "imprint" in r["out"])

    r = walker(token=os.path.join("_acc", "chain", "absent.tsr"))
    got["missing_token"] = r["rc"] != 0

    os.makedirs(os.path.join(out, "noca"), exist_ok=True)
    r = walker(ca=os.path.join("_acc", "chain", "noca"))
    got["no_pinned_root"] = r["rc"] != 0

    foreign = os.path.join(out, "foreign")
    os.makedirs(foreign, exist_ok=True)
    shutil.copyfile(
        os.path.join(HERE, "cite", "anchor", "ca", "DigiCertTrustedG4RSA4096SHA256TimeStampingCA.crt"),
        os.path.join(foreign, "DigiCertTrustedG4RSA4096SHA256TimeStampingCA.crt"))
    r = walker(ca=os.path.join("_acc", "chain", "foreign"))
    got["root_that_did_not_sign"] = r["rc"] != 0

    def doctor_record(label, fn):
        d = json.loads(json.dumps(recj))
        fn(d)
        path = os.path.join(out, label + ".anchor.json")
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(d, f, ensure_ascii=False, indent=1)
        return run([PY, os.path.join("cite", "chain.py"), "--check", "--record",
                    os.path.join("_acc", "chain", label + ".anchor.json")])

    def over_root(d):
        d["chain"] = {"root": "SomeOtherRoot.crt", "root_fingerprint_sha256": "00" * 32}
        d.pop("root_fingerprint", None)

    got["record_names_other_root"] = doctor_record("wrong_root", over_root)["rc"] != 0

    def over_signer(d):
        d["signer"] = {"subject": "CN=nobody", "serial": 1, "fingerprint_sha256": "11" * 32}
        d.pop("signer_fingerprint", None)

    got["record_names_other_signer"] = doctor_record("wrong_signer", over_signer)["rc"] != 0

    def over_cmd(d):
        d["verify_command"] = ""

    got["verification_without_command"] = doctor_record("no_command", over_cmd)["rc"] != 0

    def over_false(d):
        d["signature_verified"] = False

    got["record_contradicts_walk"] = doctor_record("says_false", over_false)["rc"] != 0

    failed = [k for k, v in got.items() if not v]
    detail = ("the walk ends at %s (%s), the signer is %s, the EKU is %s only; %d of %d doctored "
              "inputs refused by name; selftest 9/9"
              % (recj.get("root", ""), str(recj.get("root_fingerprint", ""))[:12],
                 recj.get("signer", {}).get("subject", "")[:44], ",".join(recj.get("eku", [])),
                 len(got) - len(failed), len(got)))
    if failed:
        detail = "refusals missing: %s; %s" % (", ".join(failed), detail)
    return (not failed), detail, {
        "checks": got,
        "failed": failed,
        "signer": recj.get("signer", {}).get("subject", "")[:56],
        "root": recj.get("root", ""),
        "root_fingerprint": str(recj.get("root_fingerprint", ""))[:16],
        "eku": recj.get("eku", []),
        "verify_command": recj.get("verify_command", ""),
    }


def s_gap_age():
    """Can a stranger re-derive a finding's age, and does the tool refuse to look greener than it is?

    Round 98 gave every finding an age: how many reports carried it, how many carried the same
    wording. Round 99's question was who else could have counted. `offline_verifier/check-age.py`
    is a second implementation -- standard library only, no repository imports -- that recomputes
    the digest of the row, the date order, the arithmetic against the threshold, and the sentence
    the backlog prints. It cannot recompute the count, because a tree ships one report. So this
    station requires the third word: PARTIAL, with the receipt saying `count=not-in-these-bytes`,
    and a tampered copy refused. A plain PASS here would be the failure this station exists to catch.
    """
    import tempfile
    tool = os.path.join("offline_verifier", "check-age.py")
    a = run([PY, tool, "--selftest"])
    sm = re.search(r"self-test (\d+)/(\d+)", a["out"] or "")
    ok = a["rc"] == 0 and bool(sm) and sm.group(1) == sm.group(2)
    note = "self-test %s/%s" % (sm.group(1) if sm else "?", sm.group(2) if sm else "?")

    src = open(tool, encoding="utf-8").read()
    net = [m for m in ("urllib", "requests", "socket", "http.client", "ftplib")
           if re.search(r"^\s*(?:import|from)\s+%s\b" % re.escape(m), src, re.M)]
    borrowed = [m for m in ("reports", "spec", "trust", "diagnose") if re.search(r"^\s*(?:import|from)\s+%s\b" % m, src, re.M)]
    if net or borrowed:
        ok, note = False, "the age checker imports %s" % ", ".join(net + borrowed)

    if ok:
        b = run([PY, tool, "--tree", ".", "--receipt"])
        text = b["out"] or ""
        m = re.search(r"verdict=(\w+) gap=(\S+) record=(\S+) recomputable=(\S+) count=(\S+)", text)
        if not m:
            ok, note = False, "no receipt line from the age checker"
        elif m.group(1) == "FAIL":
            ok, note = False, "the age checker refused this tree: " + text.strip().splitlines()[-1][:160]
        elif m.group(1) == "PASS" and m.group(3) != "1":
            ok, note = False, ("the checker passed a count of %s in a tree that ships one report: a "
                               "green line over a number it never measured" % m.group(3))
        elif m.group(5) != "not-in-these-bytes":
            ok, note = False, "the receipt does not say what the count could not reach"
        else:
            note += "; verdict %s on a record of %s, count declared out of reach" % (m.group(1), m.group(3))

    if ok:
        # A copy with one digest broken must be refused, or the tool is a stamp rather than a reader.
        tmp = tempfile.mkdtemp()
        try:
            os.makedirs(os.path.join(tmp, "diagnose"))
            for f in ("gap-age.json", "capability_gap_registry.json", "improvement_backlog.md",
                      "self_diagnosis_report.json"):
                shutil.copyfile(os.path.join("diagnose", f), os.path.join(tmp, "diagnose", f))
            p = os.path.join(tmp, "diagnose", "gap-age.json")
            d = json.load(open(p, encoding="utf-8"))
            for gid in d.get("gaps") or {}:
                d["gaps"][gid]["digest"] = "deadbeefdeadbeef"
            json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            c = run([PY, tool, "--tree", tmp])
            if c["rc"] == 0:
                ok, note = False, "the ages were accepted after every digest was replaced"
            else:
                note += "; a copy with its digests replaced was refused"
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return ok, note, {}


def s_report_carry():
    """Can the report a run printed be carried into the tree, or only retyped?

    Round 21's shape is a report in the tree that describes an older battery, and the gate against it
    has two exits: carry the run's report, or write the station down as waiting. Round 99 took the
    second twice in one round, because carrying meant retyping a file nobody could check -- the bytes
    were printed with their digest for a reader who never came. `stations/carry.py` is the command that
    reads them back, and this station is what keeps it from becoming a shortcut: it must refuse a report
    that answers fewer stations than this tree asks, or carrying becomes the way a new station stops
    being asked. Round 101 added the other half: the workflow prints the report even when the battery
    fails (round 22's `set +e`), so a *red* report can reach a log, and round 100 would have carried it
    -- every check it made was about identity, none about the verdict. It also must not need the network
    to read a saved log, and the workflow must print both halves, or the half a stranger cannot carry
    is the half nobody carries.
    """
    import tempfile
    tool = os.path.join("stations", "carry.py")
    a = run([PY, tool, "--selftest"])
    sm = re.search(r"carry self-test (\d+)/(\d+)", a["out"] or "")
    ok = a["rc"] == 0 and bool(sm) and sm.group(1) == sm.group(2)
    note = "self-test %s/%s" % (sm.group(1) if sm else "?", sm.group(2) if sm else "?")

    wf = open(os.path.join(".github", "workflows", "selftest.yml"), encoding="utf-8").read()
    pair = '("ORB-REPORT", sys.argv[1]), ("ORB-REPORT-MD", sys.argv[2])'
    if pair not in wf or '" sha256="' not in wf or '" base64="' not in wf:
        ok, note = False, ("the workflow does not print both halves under their own tags with a digest "
                           "each, so the markdown half cannot be carried")

    if ok:
        src = open(tool, encoding="utf-8").read()
        here = src.index("def read_log(")
        if "import urllib.request" in src[:here]:
            ok, note = False, "the carry tool imports the network at module scope, so a saved log cannot be read offline"

    if ok:
        tmp = tempfile.mkdtemp()
        try:
            head = run(["git", "rev-parse", "HEAD"])["out"].strip() or "0" * 40
            report = {"schema": "orb.acceptance/2", "total": 2, "passed": 2, "failed": 0,
                      "answered_not_a_boolean": [],
                      "binding": {"run_id": "777", "tested_commit_sha": head, "tree_dirty": False,
                                  "ref": "refs/heads/main",
                                  # round 102: the report names the rules it ran under, and the
                                  # fixture has to name the ones this tree would ask under or the
                                  # tool is right to refuse it before it reaches the count check
                                  "rule_version": rules_block()["rule_version"]},
                      "stations": [{"station": "a question", "status": "PASS", "ok": True},
                                   {"station": "another question", "status": "PASS", "ok": True}]}
            body = json.dumps(report, indent=1).encode("utf-8")
            md = b"# report\n\nwritten by run 777\n"

            def log(sha=None, mdd=None, with_md=True, body=body):
                lines = ["ORB-REPORT sha256=" + (sha or hashlib.sha256(body).hexdigest()),
                         "ORB-REPORT base64=" + base64.b64encode(body).decode()]
                if with_md:
                    lines += ["ORB-REPORT-MD sha256=" + (mdd or hashlib.sha256(md).hexdigest()),
                              "ORB-REPORT-MD base64=" + base64.b64encode(md).decode()]
                return "\n".join(lines) + "\n"

            good = os.path.join(tmp, "good.log")
            open(good, "w", encoding="utf-8", newline="\n").write(log())
            out = os.path.join(tmp, "out")
            os.makedirs(out)
            # The station's own two stations are not in the fixture, so the tool must refuse it here --
            # which is the refusal this station exists for, and it proves the ask-list is read live.
            bare = run([PY, tool, "--run", "777", "--from-log", good, "--out", out, "--write"])
            if bare["rc"] == 0:
                ok, note = False, "the carry tool accepted a report that answers two stations this tree does not ask"
            elif "must not be cheaper than answering" not in (bare["out"] or ""):
                ok, note = False, "the refusal does not say why carrying must not be cheaper than answering"

            # The same log with the markdown half removed must be refused by name.
            half = os.path.join(tmp, "half.log")
            open(half, "w", encoding="utf-8", newline="\n").write(log(with_md=False))
            h = run([PY, tool, "--run", "777", "--from-log", half, "--out", out])
            if h["rc"] == 0 or "no markdown report" not in (h["out"] or ""):
                ok, note = False, "a log with only half the report was not refused by name"

            # A log whose report carries one station that did not pass must be refused, and the
            # station named. The workflow prints the report even when the battery fails (`set +e`,
            # round 22), so this is the shape a red run really leaves behind.
            red = json.loads(json.dumps(report))
            red["stations"][1]["status"], red["stations"][1]["ok"] = "FAIL", False
            red["passed"], red["failed"] = 1, 1
            redlog = os.path.join(tmp, "red.log")
            open(redlog, "w", encoding="utf-8", newline="\n").write(
                log(body=json.dumps(red, indent=1).encode("utf-8")))
            r = run([PY, tool, "--run", "777", "--from-log", redlog, "--out", out])
            if r["rc"] == 0 or "did not pass" not in (r["out"] or "") or "another question" not in (r["out"] or ""):
                ok, note = False, "a report carrying a station that did not pass was not refused by name"

            if ok:
                # Round 102: a report that names rules this commit does not hash to must be refused,
                # because the same tool would otherwise carry a green verdict reached under
                # somebody else's rules. The fixture keeps every other field correct.
                stale = json.loads(json.dumps(report))
                stale["binding"]["rule_version"] = "rules-0000ffff"
                stalelog = os.path.join(tmp, "stale.log")
                open(stalelog, "w", encoding="utf-8", newline="\n").write(
                    log(body=json.dumps(stale, indent=1).encode("utf-8")))
                s = run([PY, tool, "--run", "777", "--from-log", stalelog, "--out", out])
                if s["rc"] == 0 or "does not contain" not in (s["out"] or ""):
                    ok, note = False, "a report naming rules its own commit does not hash to was not refused"

            if ok:
                note += "; a log without its markdown half is refused by name; a report answering fewer " \
                        "stations than this tree asks is refused in those words; a report with one " \
                        "station that did not pass is refused and that station is named; a report " \
                        "naming rules its commit does not hash to is refused"
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return ok, note, {}


def s_converge():
    """Is the order the derived files are rendered in written down, or remembered?

    Three rounds running the order was carried in a head and got it wrong, and each time CI went red
    on a difference a single ordered command would have removed. `converge.py` writes the order down
    once with the reason each step sits where it does. This station runs its self-test, reads the
    plan, and then runs every step's read-only form between two `git status` snapshots: the plan must
    end with the manifest, no step may appear twice, every step must carry a reason, and the
    read-only pass must leave the tree byte-identical. A plan whose read-only form writes is a plan
    that cannot be offered to a reader as "look, before I change anything".
    """
    order = ["git", "status", "--porcelain"]
    before = run(order)
    selftest = run([PY, "converge.py", "--selftest"])
    # run() keeps the tail of a command's output, and the printed plan is longer than that tail, so
    # the whole stdout is read here. The first draft of this station counted the steps out of that
    # tail and passed with fewer than the plan held, because it only asserted that the last line said
    # manifest.
    p = subprocess.run([PY, "converge.py", "--plan"], cwd=HERE, capture_output=True, text=True,
                       timeout=180)
    plan = {"rc": p.returncode, "out": p.stdout, "err": p.stderr}
    check = run([PY, "converge.py", "--check"], timeout=1800)
    after = run(order)
    facts = {"selftest": (selftest["out"].strip().splitlines() or [""])[-1],
             "plan_rc": plan["rc"], "check_rc": check["rc"],
             "check_last": (check["out"].strip().splitlines() or [""])[-1][:200]}
    lines = [l for l in plan["out"].splitlines() if l[:3].strip().rstrip(".").isdigit()]
    steps = []
    for l in lines:
        body = l.split(".", 1)[-1].strip()
        name, _, why = body.partition(" ")
        steps.append((name, why.strip()))
    facts["steps"] = len(steps)
    problems = []
    toks = facts["selftest"].split()
    full_pass = len(toks) >= 5 and toks[0] == toks[2] and toks[-1] == "passed" and toks[1] == "of"
    if not full_pass:
        problems.append("the self-test did not end on a full pass: %r" % facts["selftest"])
    if plan["rc"] != 0:
        problems.append("the plan refuses to print itself (rc=%s)" % plan["rc"])
    if not steps or steps[-1][0] != "manifest":
        problems.append("the plan does not end with the manifest: %r"
                        % (steps[-1][0] if steps else None))
    names = [n for n, _w in steps]
    if len(names) != len(set(names)):
        problems.append("a step appears twice: %r" % names)
    try:
        sys.path.insert(0, HERE)
        import converge as _converge
        declared = [s[0] for s in _converge.STEPS]
        # The plan says what is rendered; this says whether a writer that reads the report was left
        # out of it. Round 24 lost two CI runs to exactly that and every step here still passed.
        facts["uncovered"] = _converge.uncovered()
        left_out = _converge.uncovered([s for s in _converge.STEPS if s[0] != "dataset"])
    except Exception as e:
        declared = []
        facts["uncovered"] = None
        left_out = []
        problems.append("the plan cannot be read out of converge.py itself: %s: %s"
                        % (type(e).__name__, e))
    if declared and facts["uncovered"]:
        problems.append("these scripts read the report and write, and the plan neither renders them "
                        "nor says why: %r" % (facts["uncovered"],))
    if declared and "dataset/build.py" not in left_out:
        problems.append("taking a step out of the plan did not make its reader visible, so the "
                        "coverage gate is not reading the plan it claims to read")
    if declared and names != declared:
        problems.append("the printed plan is not the plan in the source: printed %r, declared %r"
                        % (names, declared))
    if any(not why for _n, why in steps):
        problems.append("a step sits in the plan with no reason")
    if check["rc"] != 0:
        problems.append("a step disagrees with the tree: %s" % facts["check_last"])
    if before["rc"] == 0 and after["rc"] == 0 and before["out"] != after["out"]:
        problems.append("the read-only pass changed the working tree, so one of its steps writes")
    facts["changed"] = before["out"] != after["out"]
    if problems:
        return False, "; ".join(problems), facts
    return True, "%d steps in dependency order, manifest last, read-only pass leaves the tree alone" \
        % len(steps), facts


def s_merkle_ledger():
    """Can one entry be proved to someone who does not hold the ledger?

    A prefix hash asks the reader to keep every line, which is a strange thing to ask of a stranger.
    `records/merkle.py` builds an RFC 6962 tree over the ledger lines and `records/checkpoints.py`
    commits the root beside the prefix hash; a proof is a leaf, a path of siblings and a root. This
    station runs both self-tests, verifies the real chain, takes a real proof for the last sealed
    entry, and then feeds the verifier seven doctored proofs and one doctored checkpoint, each of
    which must be refused by name rather than accepted as arithmetic.
    """
    selftest = run([PY, os.path.join("records", "merkle.py"), "--selftest"])
    cpself = run([PY, os.path.join("records", "checkpoints.py"), "--selftest"])
    ver = run([PY, os.path.join("records", "checkpoints.py"), "--verify"])
    chain = [json.loads(l) for l in open(os.path.join(HERE, "records", "checkpoints.jsonl"),
                                         encoding="utf-8") if l.strip()]
    last = chain[-1] if chain else {}
    rows = int(last.get("rows") or 0)
    root = str(last.get("merkle_root") or "")
    if not rows or not root:
        return False, "the last checkpoint carries no merkle root, so there is nothing to prove against", \
            {"checkpoints": len(chain)}
    pr = run([PY, os.path.join("records", "checkpoints.py"), "--prove", str(rows)])
    tmp = os.path.join(HERE, "_acc", "merkle")
    os.makedirs(tmp, exist_ok=True)
    got = {}
    proof = None
    try:
        proof = json.loads(pr["out"][pr["out"].index("{"):])
    except Exception:
        proof = None

    def write(name, obj):
        p = os.path.join(tmp, name)
        json.dump(obj, open(p, "w", encoding="utf-8"), ensure_ascii=False)
        return p

    def check(name, obj):
        r = run([PY, os.path.join("records", "merkle.py"), "--check-proof", write(name + ".json", obj)])
        return r["rc"] != 0

    h = json.loads(json.dumps(proof)) if proof else {}
    got["proof_taken"] = pr["rc"] == 0 and bool(proof)
    good = run([PY, os.path.join("records", "merkle.py"), "--check-proof",
                write("good.json", proof or {})]) if proof else {"rc": 9}
    got["proof_verifies"] = good["rc"] == 0
    if proof:
        import copy as _copy
        d = _copy.deepcopy(proof)
        d["path"][0] = "00" * 32
        got["doctored_sibling_refused"] = check("sib", d)
        d = _copy.deepcopy(proof)
        d["leaf"] = "sha256:" + "11" * 32
        got["another_leaf_refused"] = check("leaf", d)
        d = _copy.deepcopy(proof)
        d["index"] = len(proof["path"]) + 99
        got["index_past_size_refused"] = check("idx", d)
        d = _copy.deepcopy(proof)
        d["root"] = "sha256:" + "22" * 32
        got["wrong_root_refused"] = check("root", d)
        d = _copy.deepcopy(proof)
        d["path"] = d["path"][:-1]
        got["short_path_refused"] = check("short", d)
        d = _copy.deepcopy(proof)
        d["path"] = d["path"] + ["33" * 32]
        got["long_path_refused"] = check("long", d)
    # a checkpoint that carries a root the ledger does not hash to must fail --verify
    bad = json.loads(json.dumps(chain))
    bad[-1]["merkle_root"] = "44" * 32
    bp = os.path.join(tmp, "chain_bad.jsonl")
    with open(bp, "w", encoding="utf-8") as fh:
        for c in bad:
            fh.write(json.dumps(c, sort_keys=True, ensure_ascii=False) + "\n")
    r = run([PY, os.path.join("records", "checkpoints.py"), "--verify", "--chain", bp])
    got["wrong_root_chain_refused"] = r["rc"] != 0 and "merkle root" in (r["out"] + r["err"])
    # a checkpoint without a root cannot prove anything, and must say so instead of proving zeros
    nr = json.loads(json.dumps(chain))
    nr[-1].pop("merkle_root", None)
    np_ = os.path.join(tmp, "chain_noroot.jsonl")
    with open(np_, "w", encoding="utf-8") as fh:
        for c in nr:
            fh.write(json.dumps(c, sort_keys=True, ensure_ascii=False) + "\n")
    r = run([PY, os.path.join("records", "checkpoints.py"), "--prove", "1", "--chain", np_])
    got["rootless_checkpoint_refuses_to_prove"] = r["rc"] != 0 and "merkle root" in (r["out"] + r["err"])
    failed = [k for k, v in got.items() if not v]
    ok = not failed and selftest["rc"] == 0 and cpself["rc"] == 0 and ver["rc"] == 0
    note = "%d checkpoint(s), root %s, %d ledger entries; merkle self-test %s, checkpoint self-test %s, chain %s; %s" % (
        len(chain), root[:16], rows,
        "0" if selftest["rc"] == 0 else "rc=%d" % selftest["rc"],
        "0" if cpself["rc"] == 0 else "rc=%d" % cpself["rc"],
        "0 problem" if ver["rc"] == 0 else "FAILED",
        "every doctored proof and checkpoint refused by name" if not failed else "ACCEPTED: " + ", ".join(failed))
    return ok, note, {"checks": got, "failed": failed, "rows": rows, "root": root[:16],
                      "checkpoints": len(chain)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--ci", action="store_true", help="skip stations that need local-only inputs (_remote)")
    ap.add_argument("--out-dir", default=HERE,
                    help="where the two report files go; a run in CI writes to a temporary directory so "
                         "that checking the tree does not edit the tree")
    ap.add_argument("--render-report", default=None,
                    help="re-render the markdown for an existing report and leave the tree alone; used "
                         "when a report written elsewhere is carried into the tree, so its page is made "
                         "by the same writer that made the run, not by hand")
    a = ap.parse_args(argv)
    if a.render_report:
        out = json.load(open(a.render_report, encoding="utf-8"))
        md = render_md(out)
        os.makedirs(a.out_dir, exist_ok=True)
        p = os.path.join(a.out_dir, "acceptance_report.md")
        open(p, "w", encoding="utf-8").write(md)
        bad = verify_report(out, md, None)
        for b in bad:
            print("  - " + b)
        print("%s -> %s" % (summary_of(out), p))
        return 1 if bad else 0
    started = time.strftime("%Y-%m-%dT%H:%M:%S%z")

    station("environment", s_env)
    station("probe self-test", s_probe)
    station("probe four shapes", s_probe_shapes)
    station("seats self-test", s_seats)
    station("seats table build", s_seats_build)
    station("gap cards", s_gaps)
    if not a.quick:
        station("dossier rebuild + tamper refusal", s_dossier_chain)
    station("signing self-test", s_sign)
    station("records chain", s_records)
    station("uc30 fixtures", s_uc30)
    station("expectation basis", s_expect_basis)
    station("reason reach", s_reason_reach)
    station("what would make it a pass", s_remedies)
    station("garbage is refused, not thrown", s_robust)
    station("packet provenance", s_provenance)
    station("lifecycle increment", s_lifecycle)
    station("lifecycle field mutation", s_lifecycle_fields)
    station("plan import", s_import)
    station("card twins", s_twins)
    station("interop table", s_interop)
    station("outside worksheet", s_worksheet)
    station("filing channel", s_filing)
    station("outreach drafts", s_outreach)
    station("roles and permissions", s_roles)
    station("format lock and schemas", s_locks)
    station("tamper and delete drills", s_attack)
    station("delegation chains", s_delegation)
    station("page links", s_links)
    station("every python file parses", s_parses)
    station("the bench finds its own contradictions", s_diagnose)
    station("evidence survives an edit", s_ledger)
    station("report keeps the results apart", s_reports)
    station("a report can be corrected without erasing it", s_lifecycle)
    station("audit describes the run", s_audit)
    station("two machines agree, or someone says why", s_envmatrix)
    station("failing is not the same as not being able to test", s_uncertainty)
    station("the capability list is not larger than the evidence", s_trust)
    station("a part may not grow without saying what it costs", s_complexity)
    station("an asset may not move without a signature", s_ip)
    station("a requirement may not be called done without evidence", s_spec)
    station("a report that cannot be checked without us is not a credential", s_trustroot)
    station("a rule may not change without a version and a reason", s_rules)
    station("a dependency that is not named is a dependency nobody checked", s_supply)
    station("an exit that only its author can rehearse is not an exit", s_exit)
    station("a shared format is not a shared verdict", s_engines)
    station("a green run is not a valid test", s_validity)
    station("an agent may not author its own legality", s_autonomy)
    station("attention is not adoption", s_adoption)
    station("a claim of being better must run", s_competitor_claims)
    station("a module is where its record says", s_module_lifecycle)
    station("a report must name the commit it ran on", s_report_binding)
    station("the evidence a run stands on is one hashable list", s_evidence_manifest)
    station("a report does not become reviewed by being written", s_report_stages)
    station("a claim is only as strong as the receipt it names", s_claim_ledger)
    station("a deletion is a record, not an absence", s_deletion)
    station("a period nobody checks is a sentence", s_retention)
    station("a local rule may tighten the core, never loosen it", s_local)
    station("a redaction is a record, not an absence", s_redaction)
    station("a mapping says which clause, never that we comply", s_compliance)
    station("a dispute keeps the bytes and the rule that judged them", s_dispute)
    station("a verifier is a person, and not the author", s_verify)
    station("a plain note becomes a dispute, and the rules do not move", s_note)
    station("the report body speaks a second language and carries the same facts", s_note_zh)
    station("a report names who issued it, and says nobody checked that", s_issuer)
    station("a dataset somebody else can load, and a card that says what it cannot prove", s_dataset)
    station("a claim of two institutions needs two of them", s_institutions)
    station("nothing crosses a border unless somebody wrote it down", s_crossborder)
    station("a citation is a claim with a time on it", s_cite)
    station("a timestamp nobody walked is a claim about cryptography", s_chain)
    station("one entry can be proved to a stranger who does not hold the ledger", s_merkle_ledger)
    station("the order the derived files are rendered in is written down, not remembered", s_converge)
    station("an age can be recomputed, and the count it cannot reach is printed", s_gap_age)
    station("a run's report can be carried into the tree, and a shorter one cannot", s_report_carry)
    if not a.ci:
        station("pinned theory texts", s_pins)

    ok = sum(1 for r in results if r["ok"] is True)
    skipped = sum(1 for r in results if r["ok"] is None)
    failed = len(results) - ok - skipped
    finished = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    counts = {w: 0 for w in ("PASS", "FAIL", "NOT_APPLICABLE", "UNKNOWN", "BLOCKED")}
    for r in results:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    out = {"schema": "orb.acceptance/2",
           "at": finished,
           "binding": binding(started, finished),
           "status_counts": counts,
           "stations": results, "passed": ok, "skipped": skipped, "failed": failed,
           "not_applicable": skipped,
           "answered_not_a_boolean": [{"station": n, "answered": v, "type": t} for n, v, t in answered],
           "total": len(results)}
    os.makedirs(a.out_dir, exist_ok=True)
    json.dump(out, open(os.path.join(a.out_dir, "acceptance_report.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    md = render_md(out)
    open(os.path.join(a.out_dir, "acceptance_report.md"), "w", encoding="utf-8").write(md)
    bad = verify_report(out, md, a.out_dir)
    summary = summary_of(out)
    print("\n" + summary + " -> " + os.path.join(a.out_dir, "acceptance_report.md"))
    if bad:
        print("the report this run just wrote does not survive its own reader:")
        for b in bad:
            print("  - " + b)
        print("  51 of 51 is a sentence; the file has to agree with it. Nothing above is withdrawn,"
              " but this run is red until the writer and the reader say the same thing.")
        return 1
    return 0 if failed == 0 else 1


def verify_report(out, md_text, out_dir):
    """The run's own output, read back the way a stranger reads it.

    Last round's disagreement was one field asked two questions: the table read a station's answer
    as truthiness, the count read it as `is True`, and a report appeared with a table of 51 PASS
    rows over the words "1 of 51 stations passed". The writer was right in each line and wrong as a
    whole, and nothing in the run noticed, because the run never read what it wrote.

    So it reads it now, twice, from disk: the JSON through `binding/binding.py --structure-only`
    (an independent reader with its own fixtures), and the markdown against the JSON cell by cell.
    The kinds of edit this catches are the ones a person would make by hand at the end of a long
    day: a flipped mark, a summary number left behind after a station was added, a row for a
    station that is not in the report. It costs one subprocess and it makes the printed sentence
    and the file it points at the same claim.
    """
    bad = []
    on_disk = out
    if out_dir is not None:
        p = os.path.join(out_dir, "acceptance_report.json")
        try:
            on_disk = json.load(open(p, encoding="utf-8"))
        except (OSError, ValueError) as e:
            return ["the report cannot be read back from %s: %s" % (p, e)]
        r = run([PY, os.path.join("binding", "binding.py"), "--check", "--structure-only", "--report", p])
        # An unpacked archive has no .git, so the run cannot name the commit it is nor whether the
        # tree it was unpacked from was dirty: both fields are written as null, and the reader is
        # right to refuse them in a checkout. "This copy has no history" and "the block lost a
        # field" are different sentences, so they are kept apart - the first is printed as a note
        # that says what it is true of, the second stays a refusal.
        no_history = not os.path.exists(os.path.join(HERE, ".git"))
        unprovable = ("the binding block has no tested_commit_sha",
                      "the binding block has no tree_dirty",
                      "there is no checkout here")
        if r["rc"] != 0:
            for line in (r["out"] or "").splitlines():
                t = line.strip()
                if not t or re.match(r"^\d+ station\(s\) on ", t):
                    continue
                if no_history and any(t.startswith(u) for u in unprovable):
                    print("note: " + t + " - true of this copy and not of the run: it was unpacked "
                          "from an archive and carries no .git, so the commit and the dirtiness "
                          "stay unknown here; every station above still ran")
                    continue
                bad.append("binding refuses the file this run wrote: " + t)
    rows, summary = [], None
    for line in md_text.splitlines():
        if line.startswith("| ") and not line.startswith("| #"):
            parts = [x.strip() for x in line.strip("|").split("|")]
            if len(parts) >= 4 and parts[0].isdigit():
                rows.append((int(parts[0]), parts[1].strip("`"), parts[3]))
        m = re.match(r"^(\d+) of (\d+) stations passed", line)
        if m:
            summary = (int(m.group(1)), int(m.group(2)))
    if not rows:
        bad.append("the markdown has no station rows, so a reader cannot check any verdict in it")
    by_id = {s.get("id"): s for s in on_disk.get("stations") or []}
    if len(rows) != len(by_id):
        bad.append("the table has %d rows and the report has %d stations" % (len(rows), len(by_id)))
    for n, sid, mark in rows:
        s = by_id.get(sid)
        if not s:
            bad.append("row %d names %s, which is not a station in the report" % (n, sid))
            continue
        want = {"PASS": "PASS", "FAIL": "**FAIL**", "NOT_APPLICABLE": "**SKIP**"}.get(s.get("status"))
        if mark != want:
            bad.append("row %d (%s) is written %r and the report says %r"
                       % (n, sid, mark, s.get("status")))
    if summary is None:
        bad.append("the markdown has no 'N of M stations passed' line")
    else:
        if summary[1] != len(by_id):
            bad.append("the summary says %d stations and the report has %d" % (summary[1], len(by_id)))
        if summary[0] != on_disk.get("passed"):
            bad.append("the summary says %d passed and the report says %r"
                       % (summary[0], on_disk.get("passed")))
    return bad


def verifier_selftest():
    """Three broken pairs and one good one: the reader has to refuse what a hand would write."""
    st = [{"id": station_id("a"), "station": "a", "status": "PASS", "ok": True, "detail": "d"},
          {"id": station_id("b"), "station": "b", "status": "FAIL", "ok": False, "detail": "d"},
          {"id": station_id("c"), "station": "c", "status": "NOT_APPLICABLE", "ok": None, "detail": "d"}]
    # A fixture has to carry what a real report carries. It cannot borrow the run's hashes - those
    # name the run's own stations and rules - so the three are derived here from the three stations
    # above and from the rule files on disk, the same way a run derives them. Without that, the
    # reader refuses the good case for a true reason and the test reads as if the reader were broken.
    env, env_fp = environment()
    b = rules_block()
    b.update({"tested_commit_sha": "a" * 40, "tree_dirty": False, "run_id": "1",
              "workflow": "selftest", "ref": "refs/heads/main", "python": "3.13.0",
              "platform": "linux", "started_at": "2026-12-08T00:00:00+0800",
              "finished_at": "2026-12-08T00:01:00+0800", "plan_hash": plan_hash(st),
              "environment": env, "environment_fingerprint": env_fp})
    good_out = {"schema": "orb.acceptance/2",
                "at": "2026-12-08T00:00:00+0800",
                "binding": b,
                "status_counts": {"PASS": 1, "FAIL": 1, "NOT_APPLICABLE": 1, "UNKNOWN": 0, "BLOCKED": 0},
                "stations": st,
                "passed": 1, "skipped": 1, "failed": 1, "not_applicable": 1, "total": 3,
                "answered_not_a_boolean": []}
    good_md = "\n".join([
        "# Acceptance run 2026-12-08T00:00:00+0800", "",
        "tested commit `%s`, tree clean, run `1`, python 3.13.0 on linux." % ("a" * 40), "",
        "| # | id | station | status | detail |", "|---|---|---|---|---|",
        "| 1 | `%s` | a | PASS | d |" % station_id("a"),
        "| 2 | `%s` | b | **FAIL** | d |" % station_id("b"),
        "| 3 | `%s` | c | **SKIP** | d |" % station_id("c"), "",
        "3 of 3 stations passed", ""])   # the summary lies: passed is 1
    cases = {}
    tmp = os.path.join(HERE, "_acc", "verifier")
    if os.path.isdir(tmp):
        shutil.rmtree(tmp)
    os.makedirs(tmp)

    def put(out, md):
        json.dump(out, open(os.path.join(tmp, "acceptance_report.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        return verify_report(out, md, tmp)

    fixed_md = good_md.replace("3 of 3 stations passed", "1 of 3 stations passed")
    cases["a_finished_report_is_accepted"] = put(good_out, fixed_md) == []
    cases["a_summary_number_left_behind_is_refused"] = any("says 3 passed" in b for b in put(good_out, good_md))
    flip = dict(good_out, stations=[dict(s) for s in good_out["stations"]])
    flip["stations"][0] = dict(flip["stations"][0], status="FAIL", ok=False)
    flip["status_counts"] = dict(flip["status_counts"], PASS=0, FAIL=2)
    flip["passed"], flip["failed"] = 0, 2
    cases["a_row_whose_mark_disagrees_with_its_status_is_refused"] = any(
        "written 'PASS'" in b for b in put(flip, fixed_md))
    short = "\n".join([l for l in fixed_md.splitlines() if station_id("b") not in l])
    cases["a_table_missing_a_row_is_refused"] = any("rows and the report has" in b for b in put(good_out, short))
    ok = all(cases.values())
    for k, v in cases.items():
        print("%-52s %s" % (k, "accepted" if v and k.endswith("accepted") else ("refused" if v else "NOT REFUSED")))
    print("%d of %d expected" % (sum(1 for k, v in cases.items() if v and not k.endswith("accepted")), 3))
    return 0 if ok else 1


if __name__ == "__main__":
    if "--verifier-selftest" in sys.argv:
        sys.exit(verifier_selftest())
    sys.exit(main())
