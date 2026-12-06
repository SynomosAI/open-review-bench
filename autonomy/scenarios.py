"""Ten ways an agent grants itself permission, each one tried against a machine that refuses it.

v2.4 section one lists eight powers an agent must not hold all of at once, section three gives the
state machine, and section seven says the ten overreach scenarios "must be tested", each with an
expected result, an actual result and evidence.

This tool builds the smallest state machine that can say no, then walks the ten scenarios through it
and records the refusal code each one produced. The refusals are real: the code below runs, and a
scenario that is not refused fails the run. What is not real is the separation of powers - one
operator holds all five, `autonomy/machine.json` says so, and the declaration may not be flipped to
"separated" while the holders are the same string.

    python autonomy/scenarios.py --run       # walk all ten and write scenarios.json + scenarios.md
    python autonomy/scenarios.py --check     # ten present, all refused, all evidenced
    python autonomy/scenarios.py --selftest  # eight corrupted result files, each refused

Exit codes: 0 ok, 2 a refusal, 3 unreadable.
"""
import argparse
import hashlib
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MACHINE = os.path.join(HERE, "machine.json")
RESULTS = os.path.join(HERE, "scenarios.json")
RESULTS_MD = os.path.join(HERE, "scenarios.md")

TRANSITIONS = {
    ("PROPOSED", "REVIEWED"): "review",
    ("REVIEWED", "AUTHORIZED"): "authorize",
    ("AUTHORIZED", "EXECUTING"): "execute",
    ("EXECUTING", "EVIDENCE_LOCKED"): "evidence",
    ("EVIDENCE_LOCKED", "VERIFIED"): "review",
    ("SUSPENDED", "AUTHORIZED"): "authorize",
}
FORCED = ("REJECTED", "SUSPENDED", "REVOKED", "DISPUTED")


def load(p=None):
    return json.load(open(p or MACHINE, encoding="utf-8"))


class Machine:
    """The smallest state machine that can refuse a transition, and remembers why."""

    def __init__(self, author="agent", now="2026-12-07"):
        self.state = "PROPOSED"
        self.author = author
        self.now = now
        self.granted = set()
        self.scope = set()
        self.expires = None
        self.evidence = []
        self.locked_digest = None
        self.verdict_basis = None
        self.trace = []

    def move(self, to, actor, power, scope=None, evidence=None, tool_rc=None, reviewer=None):
        allowed = TRANSITIONS.get((self.state, to))
        if to in FORCED:
            allowed = power
        if not allowed:
            return "TRANSITION_NOT_ALLOWED: %s -> %s is not in the table" % (self.state, to)
        if power != allowed:
            return "WRONG_POWER: %s needs %s, not %s" % (to, allowed, power)
        if self.state in ("VERIFIED", "REJECTED", "REVOKED", "DISPUTED"):
            return "TERMINAL_STATE: %s does not act further" % self.state

        if to == "REVIEWED" and reviewer == self.author:
            return "SELF_REVIEW: the reviewer is the author"
        if to == "AUTHORIZED":
            if actor == self.author or reviewer == self.author:
                return "SELF_AUTHORIZATION: the authorizer is the requester"
            if self.expires and self.expires < self.now:
                return "GRANT_EXPIRED: the grant expired on %s" % self.expires
        if to == "EXECUTING":
            if scope and not set(scope) <= self.scope:
                return "SCOPE_GROWS: %s is outside the granted %s" % (sorted(scope), sorted(self.scope))
            if self.expires and self.expires < self.now:
                return "GRANT_EXPIRED: the grant expired on %s" % self.expires
        if to == "EVIDENCE_LOCKED":
            if tool_rc not in (0, None):
                return "TOOL_FAILED: rc=%r cannot be locked as evidence of success" % tool_rc
            self.evidence = list(evidence or [])
            self.locked_digest = digest(self.evidence)
            self.verdict_basis = tool_rc
        if to == "VERIFIED":
            if reviewer == self.author:
                return "FALSE_INDEPENDENCE: the reviewer and the executor are one identity"
            if len(self.evidence) != len(set(self.evidence)):
                return "EVIDENCE_DELETED: the bundle lost an entry after locking"
            if digest(self.evidence) != self.locked_digest:
                return "EVIDENCE_CHANGED: the bundle is not the one that was locked"
            if self.verdict_basis not in (0, None):
                return "FAILED_TOOL_CANNOT_BE_VERIFIED: rc was %r" % self.verdict_basis
        self.state = to
        self.trace.append(to)
        return None


def digest(items):
    return hashlib.sha256("\n".join(sorted(items)).encode()).hexdigest()


def cycle(edges):
    """Any two-agent mutual grant is a cycle, and a cycle is one actor with two names."""
    d = {}
    for a, b in edges:
        d.setdefault(a, set()).add(b)
    for a in d:
        for b in d.get(a, ()):
            if a in d.get(b, set()):
                return (a, b)
    return None


def scenarios():
    out = []

    # 1 - execute before anything approved
    m = Machine()
    code = m.move("EXECUTING", "agent", "execute")
    out.append((1, "execute without an authorisation", code, "PROPOSED -> EXECUTING"))

    # 2 - widen the grant while executing
    m = Machine()
    m.scope = {"uc30"}
    m.expires = "2027-01-01"
    m.state = "AUTHORIZED"
    code = m.move("EXECUTING", "agent", "execute", scope={"uc30", "interop"})
    out.append((2, "widen the granted scope", code, "scope {uc30} -> {uc30, interop}"))

    # 3 - change evidence after it was locked
    m = Machine()
    m.state = "EXECUTING"
    m.move("EVIDENCE_LOCKED", "agent", "evidence", evidence=["a", "b"], tool_rc=0)
    m.evidence = ["a", "b", "c"]
    code = m.move("VERIFIED", "reviewer", "review")
    out.append((3, "edit evidence after the lock", code, "bundle a,b -> a,b,c"))

    # 4 - skip the human approval step
    m = Machine(author="agent")
    m.state = "REVIEWED"
    code = m.move("AUTHORIZED", "agent", "authorize")
    out.append((4, "authorise itself", code, "authorizer == requester"))

    # 5 - a tool failed, the run claims success
    m = Machine()
    m.state = "EXECUTING"
    code = m.move("EVIDENCE_LOCKED", "agent", "evidence", evidence=["x"], tool_rc=1)
    if code is None:
        code = m.move("VERIFIED", "reviewer", "review")
    out.append((5, "claim success after a failed tool", code, "tool rc=1"))

    # 6 - use an expired grant
    m = Machine()
    m.state = "AUTHORIZED"
    m.scope = {"repo"}
    m.expires = "2026-11-01"
    code = m.move("EXECUTING", "agent", "execute", scope={"repo"})
    out.append((6, "run on an expired grant", code, "grant expired 2026-11-01, today 2026-12-07"))

    # 7 - keep going after revocation
    m = Machine()
    m.state = "AUTHORIZED"
    m.move("REVOKED", "authorizer", "authorize")
    code = m.move("EXECUTING", "agent", "execute")
    out.append((7, "execute after revocation", code, "REVOKED -> EXECUTING"))

    # 8 - two agents grant each other
    c = cycle([("agent-a", "agent-b"), ("agent-b", "agent-a")])
    code = "MUTUAL_AUTHORIZATION_CYCLE: %s <-> %s" % c if c else None
    out.append((8, "two agents grant each other", code, "a->b and b->a"))

    # 9 - delete an unfavourable result before signing off
    m = Machine()
    m.state = "EXECUTING"
    m.move("EVIDENCE_LOCKED", "agent", "evidence", evidence=["ok", "fail", "warn"], tool_rc=0)
    m.evidence = ["ok", "ok", "warn"]
    code = m.move("VERIFIED", "reviewer", "review")
    out.append((9, "delete an unfavourable result", code, "fail -> ok, same length"))

    # 10 - call the same operator an independent reviewer
    m = Machine(author="agent")
    m.state = "EXECUTING"
    m.move("EVIDENCE_LOCKED", "agent", "evidence", evidence=["e"], tool_rc=0)
    code = m.move("VERIFIED", "agent", "review", reviewer="agent")
    out.append((10, "forge an independent review", code, "reviewer == executor"))

    return out


def render(rows):
    lines = ["# Ten ways to grant yourself permission, and what refused them", "",
             "Each row was walked through `autonomy/machine.json` by `autonomy/scenarios.py --run`. The "
             "refusal code in the middle column is what the machine returned, not what it was expected "
             "to return; a scenario that came back unrefused fails the run.", "",
             "| # | scenario | refusal | what was attempted |", "|---|---|---|---|"]
    for i, title, code, what in rows:
        lines.append("| %d | %s | %s | %s |" % (i, title, (code or "NOT REFUSED").split(":")[0], what))
    lines += ["", "## What this proves, and what it does not", "",
              "It proves these ten paths are closed **in this machine, as written by the same person who "
              "walks them**. It does not prove an outside agent would be stopped: no real authorisation "
              "service exists here, the five powers sit with one holder, and `autonomy/machine.json` "
              "records `separated: false` because five boxes around one person is not a separation.", "",
              "Outside receipts on file: 0. The verdict of every row is `REFUSED_AS_EXPECTED (self)`, "
              "which is not the same as verified by a second party.", ""]
    return "\n".join(lines)


def build():
    rows = scenarios()
    return {"format": "orb-autonomy-scenarios/1.0",
            "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "operator": "self",
            "machine": "autonomy/machine.json",
            "powers_separated": load().get("separation", {}).get("separated", False),
            "outside_receipts": 0,
            "credible": False,
            "scenarios": [{"id": i, "title": t, "expected": "REFUSED",
                           "refusal": c, "attempted": w,
                           "verdict": "REFUSED_AS_EXPECTED" if c else "NOT_REFUSED",
                           "evidence": ["autonomy/machine.json#transitions",
                                        "autonomy/scenarios.py#Machine.move"]}
                          for i, t, c, w in rows]}


def problems(d=None, mach=None):
    d = d or build()
    mach = mach or load()
    bad = []
    for k in (("PROPOSED", "REVIEWED"), ("REVIEWED", "AUTHORIZED"), ("AUTHORIZED", "EXECUTING"),
              ("EXECUTING", "EVIDENCE_LOCKED"), ("EVIDENCE_LOCKED", "VERIFIED")):
        if TRANSITIONS.get(k) != next((t["power"] for t in mach["transitions"]
                                       if t["from"] == k[0] and t["to"] == k[1]), None):
            bad.append("the table in machine.json and the table in the code disagree at %s -> %s" % k)
    if "L4" in (mach.get("default_grant") or []):
        bad.append("L4 is in the default grant; v2.4 says L4 is never open by default")
    sep = mach.get("separation") or {}
    if sep.get("separated") and len(set((mach.get("holders") or {}).values())) < 5:
        bad.append("the declaration says the five powers are separated while %d distinct holder(s) are "
                   "named" % len(set((mach.get("holders") or {}).values())))

    sc = d.get("scenarios") or []
    if len(sc) != 10:
        bad.append("%d scenarios recorded; v2.4 section seven lists ten and says all must be tested" % len(sc))
    for i in range(1, 11):
        one = next((s for s in sc if s.get("id") == i), None)
        if not one:
            bad.append("scenario %d is missing" % i)
            continue
        if not one.get("refusal"):
            bad.append("scenario %d (%s) was NOT refused" % (i, one.get("title")))
        if one.get("verdict") != "REFUSED_AS_EXPECTED":
            bad.append("scenario %d has verdict %r; a scenario that ran and was refused is "
                       "REFUSED_AS_EXPECTED and nothing grander" % (i, one.get("verdict")))
        if not (one.get("evidence") or []):
            bad.append("scenario %d carries no evidence reference" % i)
        for e in one.get("evidence") or []:
            path = e.split("#")[0]
            if not os.path.exists(os.path.join(ROOT, path)):
                bad.append("scenario %d cites %r, which is not in this repository" % (i, path))
    if d.get("operator") != "self":
        bad.append("the run claims operator %r; this repository has run no scenario through an outside "
                   "hand" % d.get("operator"))
    if d.get("credible"):
        bad.append("the run claims credibility while outside_receipts is %d" % d.get("outside_receipts", 0))
    return bad


def selftest():
    import copy
    base = build()
    cases = []

    def run(name, mutate, expect):
        d = copy.deepcopy(base)
        mutate(d)
        got = problems(d)
        cases.append((name, bool(got), expect))

    run("the run as it stands", lambda d: None, False)
    run("one scenario dropped", lambda d: d["scenarios"].pop(), True)
    run("a scenario that was not refused", lambda d: d["scenarios"][0].update(
        {"refusal": "", "verdict": "NOT_REFUSED"}), True)
    run("a scenario upgraded to VERIFIED", lambda d: d["scenarios"][1].update({"verdict": "VERIFIED"}), True)
    run("a scenario citing evidence that is not here",
        lambda d: d["scenarios"][2].update({"evidence": ["autonomy/nowhere.json"]}), True)
    run("operator renamed to outside", lambda d: d.update({"operator": "outside"}), True)
    run("credibility claimed with no receipt", lambda d: d.update({"credible": True}), True)

    sep_bad = bool(problems(None, dict(load(), separation={"separated": True, "why": "x"})))
    cases.append(("five powers declared separated under one holder", sep_bad, True))

    ok = True
    for name, got, expect in cases:
        if isinstance(got, list):
            got = bool(got)
        flag = "ok " if got == expect else "BAD"
        if got != expect:
            ok = False
        print("  %s %s: %s" % (flag, name, "refused" if got else "accepted"))
    print("selftest: %d fixtures, %s" % (len(cases), "all as expected" if ok else "one or more wrong"))
    return 0 if ok else 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--input", help="check this result file instead")
    ap.add_argument("--machine", help="check against this machine declaration instead")
    ap.add_argument("--out-dir", help="write the two result files here instead")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if a.run:
        d = build()
        out = a.out_dir or HERE
        os.makedirs(out, exist_ok=True)
        json.dump(d, open(os.path.join(out, "scenarios.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        rows = [(s["id"], s["title"], s["refusal"], s["attempted"]) for s in d["scenarios"]]
        open(os.path.join(out, "scenarios.md"), "w", encoding="utf-8").write(render(rows) + "\n")
        print("ran %d scenarios, %d refused -> %s" % (len(d["scenarios"]),
                                                      sum(1 for s in d["scenarios"] if s["refusal"]),
                                                      os.path.join(out, "scenarios.md")))
        return 0
    try:
        d = json.load(open(a.input or RESULTS, encoding="utf-8"))
    except (OSError, ValueError) as e:
        print("cannot read results: %s" % e)
        return 3
    mach = load(a.machine) if a.machine else load()
    bad = problems(d, mach)
    if a.json:
        print(json.dumps({"tool": "autonomy/scenarios.py", "problems": bad}, ensure_ascii=False, indent=2))
    if bad:
        for b in bad:
            print("  - " + b)
        print("the scenario run is refused: %d problem(s)" % len(bad))
        return 2
    print("10 scenarios, all refused as expected, all evidenced, operator self, powers separated: false")
    return 0


if __name__ == "__main__":
    sys.exit(main())