"""The dependencies this repository would stop working without - and what we would actually do.

A resilience plan that lists only the systems you own is a plan for the easy half. This file lists
the eleven things ORB leans on, including the ones nobody can supply quickly: one founder, one working
copy, one signing key held by one person, no funding, no domain.

The rule is deliberately narrow and cheap: **a dependency whose risk note is blank is refused**.
It does not ask whether the risk is acceptable, whether a recovery plan exists, or whether anybody
has practised one. Those are bigger questions, and this file only makes sure we cannot leave the
answer empty.

    python risk/single_points.py            # the table
    python risk/single_points.py --check    # every point has a risk note, and ids are unique
    python risk/single_points.py --json
    python risk/single_points.py --selftest

Exit codes: 0 ok, 2 a point is undescribed, 3 the file cannot be read.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
POINTS = os.path.join(HERE, "single-points.json")
REQUIRED = ("id", "name", "what_it_is", "has_alternative", "recovery_plan", "risk_note")
# The number of things a single person cannot do for this repository is the number that matters;
# it is stated here once so prose does not get to invent a different one.
SINGLE_PERSON_LIMITS = 4


def problems(data):
    out = []
    points = data.get("points", [])
    ids = [p.get("id") for p in points]
    if len(set(ids)) != len(ids):
        out.append("duplicate point ids: %s" % ", ".join(sorted({i for i in ids if ids.count(i) > 1})))
    for p in points:
        who = p.get("name") or p.get("id") or "unnamed point"
        missing = [k for k in REQUIRED
                   if k != "has_alternative" and str(p.get(k) or "").strip() == ""]
        if p.get("has_alternative") not in (True, False):
            missing.append("has_alternative must be true or false")
        if missing:
            out.append("%s: missing %s" % (who, ", ".join(missing)))
    return out


def render(data):
    points = data.get("points", [])
    without = [p for p in points if p.get("has_alternative") is False]
    lines = ["| dependency | alternative today | what recovery would look like | risk while neither exists |",
             "|---|---|---|---|"]
    for p in points:
        lines.append("| **%s** (%s) | %s | %s | %s |" % (
            p.get("name"), p.get("what_it_is"),
            "yes" if p.get("has_alternative") else "**no**",
            (p.get("recovery_plan") or "").replace("|", "/"),
            (p.get("risk_note") or "").replace("|", "/")))
    lines += ["", "%d dependencies, %d with no alternative today (the cap for one person is %d). "
              "None of the four has a recovery plan that has been practised." %
              (len(points), len(without), SINGLE_PERSON_LIMITS),
              "", data.get("note", "")]
    return "\n".join(lines)


def as_json(data):
    points = data.get("points", [])
    return json.dumps({
        "tool": "risk/single_points.py",
        "points": len(points),
        "without_alternative": [p.get("id") for p in points if p.get("has_alternative") is False],
        "single_person_limits": SINGLE_PERSON_LIMITS,
        "problems": problems(data),
    }, sort_keys=True, ensure_ascii=False, indent=2) + "\n"


def selftest():
    checks = {}
    good = {"points": [{"id": "a", "name": "x", "what_it_is": "y", "has_alternative": False,
                        "recovery_plan": "none", "risk_note": "why it matters"}]}
    checks["a_described_point_passes"] = problems(good) == []
    bad = json.loads(json.dumps(good))
    bad["points"][0]["risk_note"] = "   "
    checks["a_blank_risk_note_is_refused"] = bool(problems(bad))
    missing = json.loads(json.dumps(good))
    del missing["points"][0]["risk_note"]
    checks["a_missing_risk_note_is_refused"] = bool(problems(missing))
    dup = json.loads(json.dumps(good))
    dup["points"].append(dict(good["points"][0]))
    checks["a_duplicate_id_is_refused"] = bool(problems(dup))
    d = json.loads(json.dumps(good))
    d["points"][0]["has_alternative"] = "yes"
    checks["a_string_alternative_is_refused"] = bool(problems(d))
    here = json.load(open(POINTS, encoding="utf-8"))
    checks["the_shipped_file_is_clean"] = problems(here) == []
    checks["the_shipped_file_has_eleven"] = len(here.get("points", [])) == 11
    checks["four_have_no_alternative"] = len([p for p in here["points"]
                                              if p["has_alternative"] is False]) == 4
    ok = all(checks.values())
    print(json.dumps({"ok": ok, "checks": checks}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    try:
        data = json.load(open(POINTS, encoding="utf-8"))
    except (OSError, ValueError) as e:
        print("cannot read %s: %s" % (POINTS, e))
        return 3
    if a.json:
        sys.stdout.write(as_json(data))
        return 0
    bad = problems(data)
    if a.check:
        for b in bad:
            print("FAIL " + b)
        if bad:
            return 2
        print("%d dependencies, every one described" % len(data.get("points", [])))
        return 0
    print(render(data))
    return 0


if __name__ == "__main__":
    sys.exit(main())
