"""Eight acceptance tests that name a verdict, and a check that the verdicts agree with the risk register.

The brief asks for eight tests in section seven. A table that answers PROVEN eight times is the
easy answer and the wrong one: the same repository keeps a register of things that have no
alternative, and one of them is the person writing the table. So this tool reads both files and
refuses the pairs that cannot both be true:

  - a PROVEN test may not cite a single point that has no alternative and no recovery plan
  - a NOT_TESTABLE test must say why, in words long enough to be checked, and cite the point that
    blocks it when a point blocks it
  - a REFUTED test must cite what refutes it
  - any single point that has no alternative and no plan must be cited by some test that is not
    PROVEN, otherwise the register is being ignored rather than answered
  - a PROVEN test must point at a command whose script exists in this tree, and scope itself

    python exit/v21.py            # the eight verdicts
    python exit/v21.py --check    # fails if a verdict and the register disagree
    python exit/v21.py --json
    python exit/v21.py --selftest # nine fixtures, including the one that writes PROVEN eight times

Exit codes: 0 ok, 2 a contradiction, 3 unreadable.
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TABLE = os.path.join(HERE, "v21.json")
POINTS = os.path.join(ROOT, "risk", "single-points.json")
VERDICTS = ("PROVEN", "REFUTED", "NOT_TESTABLE")
SCRIPT = re.compile(r"[A-Za-z0-9_\-/]+\.py")


def load(table_path=None):
    with open(table_path or TABLE, encoding="utf-8") as fh:
        table = json.load(fh)
    with open(POINTS, encoding="utf-8") as fh:
        points = json.load(fh)
    return table, points


def words(text):
    return len([w for w in re.split(r"\s+", str(text or "").strip()) if w])


def no_way_back(plan):
    """A plan that starts with 'none' is not a plan, however much it explains itself after the semicolon."""
    text = str(plan or "").strip().lower()
    return text == "" or re.match(r"^none\b", text) is not None


def unbacked(points):
    """Points that have neither a second holder nor a written way back."""
    out = {}
    for p in points["points"]:
        if not p.get("has_alternative") and no_way_back(p.get("recovery_plan")):
            out[p["id"]] = p
    return out


def problems(table, points):
    bad = []
    tests = table.get("tests") or []
    ids = [t.get("id") for t in tests]
    if sorted(ids) != list(range(1, 9)):
        bad.append(f"the brief names eight tests; this table has {len(tests)} with ids {ids}")
    known = {p["id"] for p in points["points"]}
    for t in tests:
        tid = t.get("id")
        verdict = t.get("verdict")
        if verdict not in VERDICTS:
            bad.append(f"test {tid}: verdict {verdict!r} is not one of {VERDICTS}")
            continue
        cites = t.get("cites") or []
        for c in cites:
            if c not in known:
                bad.append(f"test {tid}: cites {c}, which the risk register does not know")
        if verdict == "PROVEN":
            if words(t.get("scope")) < 4:
                bad.append(f"test {tid}: PROVEN needs a scope of at least four words, so a reader knows what was not covered")
            cmd = str(t.get("command") or "")
            found = SCRIPT.findall(cmd)
            if not found:
                bad.append(f"test {tid}: PROVEN but the evidence names no script that could be re-run")
            for f in found:
                if not os.path.exists(os.path.join(ROOT, f.replace("/", os.sep))):
                    bad.append(f"test {tid}: evidence runs {f}, which is not in this tree")
            for c in cites:
                p = next((x for x in points["points"] if x["id"] == c), None)
                if p and not p.get("has_alternative") and no_way_back(p.get("recovery_plan")):
                    bad.append(f"test {tid}: PROVEN while citing {c} ({p['name']}), which has no alternative and no plan; one of the two is wrong")
        if verdict == "NOT_TESTABLE" and words(t.get("why_not")) < 8:
            bad.append(f"test {tid}: NOT_TESTABLE needs a reason of at least eight words")
        if verdict == "REFUTED" and not cites:
            bad.append(f"test {tid}: REFUTED must cite the point that refutes it")
    cited = {c for t in tests for c in (t.get("cites") or [])}
    for r in table.get("residual") or []:
        if r.get("point") not in known:
            bad.append(f"residual names {r.get('point')!r}, which the risk register does not know")
        if words(r.get("effect")) < 8:
            bad.append(f"residual {r.get('point')}: an effect of at least eight words, or it is a shrug")
        cited.add(r.get("point"))
    for pid, p in unbacked(points).items():
        if pid not in cited:
            bad.append(f"{pid} ({p['name']}) has no alternative and no plan, yet neither a test short of PROVEN nor the residual list cites it")
    return bad


def show(table):
    for t in table["tests"]:
        print(f"{t['id']}. {t['verdict']:<12} {t['statement']}")
        if t["verdict"] == "PROVEN":
            print(f"     scope: {t['scope']}")
        else:
            print(f"     because: {t['why_not']}")
        if t.get("cites"):
            print(f"     register: {', '.join(t['cites'])}")
    counts = {v: sum(1 for t in table["tests"] if t["verdict"] == v) for v in VERDICTS}
    print("\n" + ", ".join(f"{n} {v.lower()}" for v, n in counts.items()))


def selftest():
    table, points = load()
    if problems(table, points):
        print("selftest: the table on disk does not pass its own check")
        for b in problems(table, points):
            print("  -", b)
        return 2
    cases = []

    def run(name, mutate, expect):
        t = json.loads(json.dumps(table))
        mutate(t)
        got = problems(t, points)
        cases.append((name, bool(got), expect, got))

    run("eight proven, nothing cited", lambda t: [t["tests"][i].update({"verdict": "PROVEN", "scope": "the whole thing, as far as we can tell", "command": "python exit/v21.py", "cites": []}) for i in range(8)], True)
    run("test 8 argued back to PROVEN", lambda t: t["tests"][7].update({"verdict": "PROVEN", "scope": "no personal account is load bearing in this tree", "command": "python exit/v21.py"}), True)
    run("a proven test cites the founder", lambda t: t["tests"][0].update({"cites": ["s1"]}), True)
    run("a not-testable test with no reason", lambda t: t["tests"][1].update({"why_not": "nobody asked"}), True)
    run("a refuted test with nothing behind it", lambda t: t["tests"][7].update({"cites": []}), True)
    run("seven tests", lambda t: t["tests"].pop(), True)
    run("a proven test that runs a missing script", lambda t: t["tests"][5].update({"command": "python offline_verifier/nothing.py"}), True)
    run("the table as written", lambda t: None, False)
    run("the table with every citation dropped", lambda t: [x.update({"cites": []}) for x in t["tests"]], True)
    ok = True
    for name, got, expect, detail in cases:
        flag = "ok " if got == expect else "BAD"
        if got != expect:
            ok = False
        print(f"  {flag} {name}: {'rejected' if got else 'accepted'} ({len(detail)} problem(s))")
    print(f"selftest: {len(cases)} fixtures, {'all as expected' if ok else 'one or more wrong'}")
    return 0 if ok else 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--table", help="read this table instead of exit/v21.json, for a station that wants to see a bad copy refused")
    a = ap.parse_args()
    try:
        table, points = load(a.table)
    except Exception as exc:  # noqa: BLE001
        print(f"unreadable: {exc}")
        return 3
    if a.selftest:
        return selftest()
    bad = problems(table, points)
    if a.json:
        print(json.dumps({"problems": bad, "tests": table["tests"]}, ensure_ascii=False, indent=1))
    else:
        show(table)
        if bad:
            print("\ncontradictions:")
            for b in bad:
                print("  -", b)
    if bad:
        return 2
    if a.check:
        n = {v: sum(1 for t in table["tests"] if t["verdict"] == v) for v in VERDICTS}
        print(f"check: {len(table['tests'])} tests, {n['PROVEN']} proven, {n['NOT_TESTABLE']} not testable, {n['REFUTED']} refuted, 0 contradictions")
    return 0


if __name__ == "__main__":
    sys.exit(main())