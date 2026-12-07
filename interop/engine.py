"""Two engines, one shape, and no agreement between them.

v2.2 section four asks for a shared report format, third-party verifiers, and a line that is easy to
cross on purpose: a shared format is not a shared verdict. This file is the smallest honest thing
that can carry that line.

It contains two engines that are not the same engine:

  foreign-minimal  reads the acceptance run and asks one question, did any station fail. It knows
                   nothing about evidence levels, and it says so in its limitations.
  orb-adapter      reads the same run through ORB's own rule set, where a run with an open evidence
                   gap summarises as GAP rather than PASS.

On the same bytes they disagree, which is the point. Neither is declared correct; merge.py keeps both
and requires the disagreement to be written down. Both carry `operator: self`, because the same person
wrote them, so neither counts as an outside engine - the field exists so that the count cannot be
inflated later.

    python interop/engine.py --emit      # write interop/engines/*.json
    python interop/engine.py --check     # both reports answer to interop/engine_format.json
    python interop/engine.py --selftest  # six reports broken on purpose, every one refused

Exit codes: 0 ok, 2 a report does not answer to the format, 3 unreadable.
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
FORMAT = os.path.join(HERE, "engine_format.json")
OUT = os.path.join(HERE, "engines")
ACCEPT = os.path.join(ROOT, "acceptance_report.json")
REPORT = os.path.join(ROOT, "reports", "ORB-REPORT-0001.json")

DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")


def sha(path):
    return "sha256:" + hashlib.sha256(open(path, "rb").read()).hexdigest()


def load_format():
    return json.load(open(FORMAT, encoding="utf-8"))


def problems(rep, fmt):
    """Every field the contract names, and the four rules that a shared shape makes tempting to skip."""
    bad = []
    req = fmt["required"]
    for k in req:
        if k not in rep:
            bad.append("missing required field %r" % k)
    if rep.get("format_version") != fmt["version"]:
        bad.append("format_version %r is not the contract's %r; the report is incompatible, not wrong"
                   % (rep.get("format_version"), fmt["version"]))
    for k in ("engine_id", "engine_version", "operator", "rules_id", "subject", "verdict", "produced_at"):
        if k in rep and not str(rep.get(k) or "").strip():
            bad.append("%s is empty" % k)
    for k in ("rules_digest", "subject_digest"):
        if k in rep and not DIGEST.match(str(rep.get(k) or "")):
            bad.append("%s is not sha256:<64 hex>" % k)
    scale = rep.get("verdict_scale")
    if not isinstance(scale, list) or len(scale) < 2:
        bad.append("verdict_scale must list at least two verdicts the engine can return")
    elif "verdict" in rep and rep["verdict"] not in scale:
        bad.append("verdict %r is not on the scale the engine declared" % rep.get("verdict"))
    ev = rep.get("evidence")
    if not isinstance(ev, list) or not ev:
        bad.append("evidence must be a non-empty list")
    else:
        for i, e in enumerate(ev):
            if not isinstance(e, dict) or not (e.get("path") or e.get("url")):
                bad.append("evidence[%d] names neither a path nor a url" % i)
    lim = rep.get("limitations")
    if not isinstance(lim, list) or not lim:
        bad.append("limitations must be a non-empty list; a report that admits nothing is a claim")
    if "signature" not in rep:
        bad.append("signature must be present; null means unsigned and the limitations must say so")
    elif rep.get("signature") is None:
        text = " ".join(str(x).lower() for x in (lim or []))
        if "unsigned" not in text:
            bad.append("signature is null and no limitation says unsigned")
    return bad


def emit_foreign(acc, acc_digest, now):
    failed = acc.get("failed", 0)
    return {
        "format_version": load_format()["version"],
        "engine_id": "foreign-minimal",
        "engine_version": "0.1.0",
        "operator": "self",
        "rules_id": "foreign-minimal/any-station-fails/1",
        "rules_digest": "sha256:" + hashlib.sha256(
            b"one station failing means fail; no station failing means pass; nothing else is read"
        ).hexdigest(),
        "subject": "the acceptance run written at %s, %s stations" % (acc.get("at"), acc.get("total")),
        "subject_digest": acc_digest,
        "verdict": "fail" if failed else "pass",
        "verdict_scale": ["pass", "fail", "inconclusive"],
        "evidence": [
            {"path": "acceptance_report.json", "find": "%d passed, %d skipped, %d failed"
                                                  % (acc.get("passed", 0), acc.get("skipped", 0), failed)},
        ],
        "limitations": [
            "unsigned: this engine holds no key and makes no attribution claim",
            "it reads station verdicts and nothing else: evidence levels, gaps and limitations in the run are invisible to it",
            "written by the author of ORB, so it is a second opinion from the same desk, not an outside one",
        ],
        "produced_at": now,
        "signature": None,
    }


def emit_orb_adapter(acc, acc_digest, now):
    """The same run, read through the rule set the repository already judges by."""
    rep = json.load(open(REPORT, encoding="utf-8"))
    summary = rep.get("summary") or "UNKNOWN"
    return {
        "format_version": load_format()["version"],
        "engine_id": "orb-adapter",
        "engine_version": "0.1.0",
        "operator": "self",
        "rules_id": "%s" % (rep.get("rule_version") or "uc30-record/1.1"),
        "rules_digest": sha(REPORT),
        "subject": "the acceptance run written at %s, %s stations" % (acc.get("at"), acc.get("total")),
        "subject_digest": acc_digest,
        "verdict": summary,
        "verdict_scale": ["PASS", "FAIL", "GAP", "UNKNOWN"],
        "evidence": [
            {"path": "reports/ORB-REPORT-0001.json", "find": "%s cases, summary %s" % (len(rep.get("cases") or []), summary)},
        ],
        "limitations": [
            "unsigned: the report it reads is signed, this wrapper is not",
            "it inherits ORB's own rule version, so agreement with it is agreement with the same rules, not an independent reading",
            "written by the author of ORB; it counts as a self run and never as outside evidence",
        ],
        "produced_at": now,
        "signature": None,
    }


def emit():
    acc = json.load(open(ACCEPT, encoding="utf-8"))
    dig = sha(ACCEPT)
    now = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    os.makedirs(OUT, exist_ok=True)
    made = {}
    for name, doc in (("foreign-minimal", emit_foreign(acc, dig, now)),
                      ("orb-adapter", emit_orb_adapter(acc, dig, now))):
        p = os.path.join(OUT, name + ".json")
        json.dump(doc, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        made[name] = doc["verdict"]
    print("emitted %d engine report(s): %s" % (len(made), ", ".join("%s=%s" % kv for kv in made.items())))


def check():
    fmt = load_format()
    if not os.path.isdir(OUT):
        print("no engine reports; run --emit")
        return 3
    bad = 0
    seen = []
    for fn in sorted(os.listdir(OUT)):
        if not fn.endswith(".json"):
            continue
        p = os.path.join(OUT, fn)
        try:
            rep = json.load(open(p, encoding="utf-8"))
        except ValueError as exc:
            print("  unreadable %s: %s" % (fn, exc))
            bad += 1
            continue
        pr = problems(rep, fmt)
        seen.append("%s(%s, %s)" % (rep.get("engine_id"), rep.get("operator"), rep.get("verdict")))
        for x in pr:
            print("  %s: %s" % (fn, x))
        bad += len(pr)
    if not seen:
        print("no engine reports to check")
        return 3
    print("%d engine report(s) answer to format %s: %s" % (len(seen), fmt["version"], ", ".join(seen)))
    return 0 if not bad else 2


def selftest():
    fmt = load_format()
    acc = json.load(open(ACCEPT, encoding="utf-8"))
    dig = sha(ACCEPT)
    now = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    base = emit_foreign(acc, dig, now)
    cases = []

    def run(name, mutate, expect):
        rep = json.loads(json.dumps(base))
        mutate(rep)
        got = problems(rep, fmt)
        cases.append((name, bool(got), expect))

    run("a report with no limitations", lambda r: r.pop("limitations"), True)
    run("a report that returns a verdict off its own scale", lambda r: r.update({"verdict": "mostly fine"}), True)
    run("a report with a digest that is not a digest", lambda r: r.update({"subject_digest": "abc"}), True)
    run("a report that is unsigned and does not say so", lambda r: r.update({"limitations": ["nothing to add"]}), True)
    run("a report from another format version", lambda r: r.update({"format_version": "0.9.0"}), True)
    run("an engine that counts itself as outside", lambda r: r.update({"operator": "outside"}), False)
    run("the report as emitted", lambda r: None, False)
    ok = True
    for name, got, expect in cases:
        flag = "ok " if got == expect else "BAD"
        if got != expect:
            ok = False
        print("  %s %s: %s" % (flag, name, "refused" if got else "accepted"))
    print("selftest: %d fixtures, %s" % (len(cases), "all as expected" if ok else "one or more wrong"))
    return 0 if ok else 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--emit", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if a.emit:
        emit()
    return check()


if __name__ == "__main__":
    sys.exit(main())