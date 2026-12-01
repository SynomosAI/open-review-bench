#!/usr/bin/env python3
"""Check the role map and render it, so permissions are a file rather than a habit.

The map answers two questions that used to be answered by memory:
  - which contribution owns which artifact (one artifact, one owner);
  - which role may sign, publish, approve, cite, or speak for a contribution.

Invariants enforced here
  1. every account named as an owner exists in `accounts`;
  2. exactly one contribution owns an artifact — no shared custody;
  3. every listed artifact exists on disk, except in contributions marked in progress,
     where an empty list is allowed and the status line must say why;
  4. no role may both cite and approve (the drafter is not the approver);
  5. `echo` may never sign, publish, approve, be a source, or speak for a contribution;
  6. a contribution with `may_speak` naming a role must name only roles that exist;
  7. `C9` may sit unassigned, but then it must say so — silence is not a decision.

    python roles/role_map.py            # check + write roles-report.md
    python roles/role_map.py --selftest
"""

import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NEVER_FOR_ECHO = ["sign", "publish", "approve", "be the source of an external document",
                  "speak for a contribution", "file into a working group"]
NUMBER = re.compile(r"^FG-TIDA-(WG[0-2])-\d{3}$")


def load():
    return json.load(open(os.path.join(HERE, "role-map.json"), encoding="utf-8"))


def validate(rm):
    problems = []
    accounts = rm["accounts"]
    roles = rm["roles"]
    groups = rm.get("groups", {})
    owned = {}

    for ex in rm.get("issued_numbers_held_elsewhere", {}).get("examples", []):
        if not NUMBER.match(ex["number"]):
            problems.append("example number %r is not FG-TIDA-WGx-nnn" % ex["number"])

    for c in rm["contributions"]:
        if c.get("wg") not in groups:
            problems.append("%s has no working group (%r)" % (c["id"], c.get("wg")))
        num = c.get("number", "not issued")
        if num != "not issued":
            m = NUMBER.match(num)
            if not m:
                problems.append("%s number %r is not FG-TIDA-WGx-nnn" % (c["id"], num))
            elif m.group(1) != c.get("wg"):
                problems.append("%s number says %s but the working group is %s" % (
                    c["id"], m.group(1), c.get("wg")))
            if "holder" not in c.get("may_speak", []):
                problems.append("%s has a number but no role may speak for it" % c["id"])
        if c["owner"] == "unassigned":
            if not c.get("status"):
                problems.append("%s is unassigned with no reason" % c["id"])
        elif c["owner"] not in accounts:
            problems.append("%s owner %r is not an account" % (c["id"], c["owner"]))
        for who in c.get("may_speak", []):
            if who not in roles:
                problems.append("%s may_speak names an unknown role %r" % (c["id"], who))
        if c["owner"] == "unassigned" and not c.get("status"):
            problems.append("%s is unassigned with no reason" % c["id"])
        arts = c.get("artifacts", [])
        if not arts:
            why = c.get("status", "")
            if c["owner"] != "unassigned" and not ("in progress" in why or "not held" in why):
                problems.append("%s has no artifact and no in-progress note" % c["id"])
        for a in arts:
            if a in owned:
                problems.append("%s is claimed by both %s and %s" % (a, owned[a], c["id"]))
            owned[a] = c["id"]
            if not os.path.exists(os.path.join(ROOT, a.replace("/", os.sep))):
                problems.append("%s names a missing artifact: %s" % (c["id"], a))

    for name, r in roles.items():
        can = set(r["can"])
        if {"cite", "approve"} <= can and name != "holder":
            problems.append("%s both cites and approves" % name)
    echo = roles["echo"]
    for forbidden in NEVER_FOR_ECHO:
        if forbidden in echo["can"]:
            problems.append("echo is allowed to %s" % forbidden)
        if forbidden not in echo["cannot"]:
            problems.append("echo's deny list does not name %r" % forbidden)
    for name in ("seat", "echo", "outsider", "reviewer"):
        if roles[name].get("passport"):
            problems.append("%s is given a passport" % name)
    return problems


def render(rm):
    out = io.StringIO()
    out.write("# Roles and permissions\n\n")
    out.write("Generated from `roles/role-map.json`. One artifact has one owner; a role that "
              "may draft may not approve; a contribution names one working group and, once "
              "issued, one `FG-TIDA-WGx-nnn` number.\n\n")
    out.write("## Working groups\n\n| group | name | what it takes |\n| --- | --- | --- |\n")
    for gid, g in rm.get("groups", {}).items():
        out.write("| %s | %s | %s |\n" % (gid, g["name"], g["what_it_takes"]))
    out.write("\n## Contributions\n\n| id | group number | WG | contribution | tier | owner | artifacts | may speak | status |\n")
    out.write("| --- | --- | --- | --- | --- | --- | --- | --- | --- |\n")
    for c in rm["contributions"]:
        arts = c.get("artifacts") or []
        owner_cell = c["owner"] if c["owner"] == "unassigned" else "%s (`%s`)" % (
            c["owner"], rm["accounts"][c["owner"]]["handle"])
        out.write("| `%s` | %s | %s | %s | %s | %s | %s | %s | %s |\n" % (
            c["id"], c.get("number", "not issued"), c.get("wg", "-"), c["title"], c["tier"], owner_cell,
            ", ".join("`%s`" % a for a in arts) or "none",
            ", ".join(c.get("may_speak") or []) or "nobody yet",
            c.get("status", "active")))
    out.write("\n## Numbers already issued to sibling packages\n\n")
    out.write("| package | number |\n| --- | --- |\n")
    for ex in rm.get("issued_numbers_held_elsewhere", {}).get("examples", []):
        out.write("| %s | `%s` |\n" % (ex["package"], ex["number"]))
    out.write("\n## Roles\n\n| role | who | passport | can | cannot |\n| --- | --- | --- | --- | --- |\n")
    for name, r in rm["roles"].items():
        out.write("| `%s` | %s | %s | %s | %s |\n" % (
            name, r["who"], "yes" if r.get("passport") else "no",
            ", ".join(r["can"]), ", ".join(r["cannot"])))
    out.write("\n## What the map does not decide\n\n")
    out.write("- The host organisation (`SynomosAI`) hosts the repository and is not a source "
              "of any contribution. Hosting is not authorship, and no contribution is signed "
              "by the host.\n")
    out.write("- `C9` is the bench itself as an SDO input. It is unassigned on purpose: "
              "folding it into `C2` or registering it separately is a decision for the holder, "
              "and until then nothing may be filed under it.\n")
    out.write("- A role with `passport: no` cannot become a reviewer by being described as one; "
              "the reviewer role exists only when a filing exists.\n")
    return out.getvalue()


def selftest():
    rm = load()
    bad = []
    if validate(rm):
        bad.append("the shipped map does not validate")

    m = json.loads(json.dumps(rm))
    m["contributions"][0]["owner"] = "nobody"
    if not any("not an account" in p for p in validate(m)):
        bad.append("an owner that is not an account was accepted")

    m = json.loads(json.dumps(rm))
    m["contributions"][1]["artifacts"].append(m["contributions"][0]["artifacts"][0])
    if not any("claimed by both" in p for p in validate(m)):
        bad.append("an artifact with two owners was accepted")

    m = json.loads(json.dumps(rm))
    m["roles"]["echo"]["can"].append("sign")
    if not any("echo is allowed to sign" in p for p in validate(m)):
        bad.append("echo was allowed to sign")

    m = json.loads(json.dumps(rm))
    m["roles"]["seat"]["can"].append("approve")
    if not any("both cites and approves" in p for p in validate(m)):
        bad.append("a seat was allowed to approve")

    m = json.loads(json.dumps(rm))
    m["contributions"][0]["artifacts"].append("no/such/file.py")
    if not any("missing artifact" in p for p in validate(m)):
        bad.append("a missing artifact was accepted")

    for msg in bad:
        print("FAIL " + msg)
    print("6 checks %s" % ("passed" if not bad else "failed"))
    return 0 if not bad else 1


def main(argv=None):
    argv = argv or sys.argv[1:]
    if "--selftest" in argv:
        return selftest()
    rm = load()
    problems = validate(rm)
    if problems:
        for p in problems:
            print("FAIL " + p)
        return 1
    open(os.path.join(ROOT, "roles-report.md"), "w", encoding="utf-8", newline="\n").write(render(rm))
    print("%d contributions, %d roles -> roles-report.md" % (len(rm["contributions"]), len(rm["roles"])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
