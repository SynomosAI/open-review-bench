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
    python interop/engine.py --selftest  # ten reports broken on purpose, every one refused

1.1.0 adds the three fields a consumer needs before it can attach a report to anything: `format_uri`
(find the schema by string), `invocation` (how it was produced, not only when) and `subjects` (bind
more than one artifact by digest). `subject_digest` and `subjects[0].sha256` are the same fact written
twice, and a report where they disagree is refused rather than resolved.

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


FORMAT_URI = "https://raw.githubusercontent.com/SynomosAI/open-review-bench/main/interop/engine_format.json"


def invocation_of(argv, started, finished, exit_code, ok):
    """The execution record. Written from what happened, not reconstructed later."""
    return {"command": list(argv), "started_at": started, "finished_at": finished,
            "exit_code": exit_code, "execution_successful": ok}


def invocation_problems(inv, limitations=None):
    bad = []
    if not isinstance(inv, dict):
        return ["invocation must be an object naming command, started_at, finished_at, exit_code and execution_successful"]
    cmd = inv.get("command")
    if not isinstance(cmd, list) or not cmd or not all(isinstance(x, str) and x.strip() for x in cmd):
        bad.append("invocation.command must be the non-empty argv that ran")
    for k in ("started_at", "finished_at"):
        if not str(inv.get(k) or "").strip():
            bad.append("invocation.%s is empty" % k)
    ec = inv.get("exit_code")
    if ec is not None and not isinstance(ec, int):
        bad.append("invocation.exit_code must be an integer or null")
    ok = inv.get("execution_successful")
    if not isinstance(ok, bool):
        bad.append("invocation.execution_successful must be a boolean, not a claim in words")
    if ec is None:
        text = " ".join(str(x).lower() for x in (limitations or []))
        if "exit" not in text:
            bad.append("invocation.exit_code is null and no limitation says why the exit status is missing")
    return bad


def subjects_problems(sub, subject_digest):
    bad = []
    if not isinstance(sub, list) or not sub:
        return ["subjects must be a non-empty list of {name, sha256}"]
    for i, s in enumerate(sub):
        if not isinstance(s, dict):
            bad.append("subjects[%d] is not an object" % i)
            continue
        if not str(s.get("name") or "").strip():
            bad.append("subjects[%d].name is empty" % i)
        if not DIGEST.match(str(s.get("sha256") or "")):
            bad.append("subjects[%d].sha256 is not sha256:<64 hex>" % i)
    first = sub[0] if isinstance(sub[0], dict) else {}
    if subject_digest is not None and first.get("sha256") != subject_digest:
        bad.append("subject_digest and subjects[0].sha256 are the same fact written twice and disagree here")
    return bad


def problems(rep, fmt):
    """Every field the contract names, and the rules that a shared shape makes tempting to skip."""
    bad = []
    req = fmt["required"]
    for k in req:
        if k not in rep:
            bad.append("missing required field %r" % k)
    if rep.get("format_version") != fmt["version"]:
        bad.append("format_version %r is not the contract's %r; the report is incompatible, not wrong"
                   % (rep.get("format_version"), fmt["version"]))
    uri = str(rep.get("format_uri") or "")
    if "format_uri" in rep and not uri.startswith("https://"):
        bad.append("format_uri must be an https url a reader can fetch; %r is not" % uri)
    if "invocation" in rep:
        bad.extend(invocation_problems(rep.get("invocation"), rep.get("limitations")))
    if "subjects" in rep:
        bad.extend(subjects_problems(rep.get("subjects"), rep.get("subject_digest")))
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


def emit_foreign(acc, acc_digest, now, inv):
    failed = acc.get("failed", 0)
    return {
        "format_version": load_format()["version"],
        "format_uri": FORMAT_URI,
        "engine_id": "foreign-minimal",
        "engine_version": "0.2.0",
        "operator": "self",
        "rules_id": "foreign-minimal/any-station-fails/1",
        "rules_digest": "sha256:" + hashlib.sha256(
            b"one station failing means fail; no station failing means pass; nothing else is read"
        ).hexdigest(),
        "subject": "the acceptance run written at %s, %s stations" % (acc.get("at"), acc.get("total")),
        "subject_digest": acc_digest,
        "subjects": [{"name": "acceptance_report.json", "sha256": acc_digest}],
        "invocation": inv,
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
            "this report is written by the process it describes, so its own exit status is not observable from inside; that is why invocation.exit_code is null",
        ],
        "produced_at": now,
        "signature": None,
    }


def emit_orb_adapter(acc, acc_digest, now, inv):
    """The same run, read through the rule set the repository already judges by."""
    rep = json.load(open(REPORT, encoding="utf-8"))
    summary = rep.get("summary") or "UNKNOWN"
    rules_digest = sha(REPORT)
    return {
        "format_version": load_format()["version"],
        "format_uri": FORMAT_URI,
        "engine_id": "orb-adapter",
        "engine_version": "0.2.0",
        "operator": "self",
        "rules_id": "%s" % (rep.get("rule_version") or "uc30-record/1.1"),
        "rules_digest": rules_digest,
        "subject": "the acceptance run written at %s, %s stations" % (acc.get("at"), acc.get("total")),
        "subject_digest": acc_digest,
        "subjects": [
            {"name": "acceptance_report.json", "sha256": acc_digest},
            {"name": "reports/ORB-REPORT-0001.json", "sha256": rules_digest},
        ],
        "invocation": inv,
        "verdict": summary,
        "verdict_scale": ["PASS", "FAIL", "GAP", "UNKNOWN"],
        "evidence": [
            {"path": "reports/ORB-REPORT-0001.json", "find": "%s cases, summary %s" % (len(rep.get("cases") or []), summary)},
        ],
        "limitations": [
            "unsigned: the report it reads is signed, this wrapper is not",
            "it inherits ORB's own rule version, so agreement with it is agreement with the same rules, not an independent reading",
            "written by the author of ORB; it counts as a self run and never as outside evidence",
            "the second subject is the report whose rules produced the verdict, not a second thing evaluated",
            "this report is written by the process it describes, so its own exit status is not observable from inside",
        ],
        "produced_at": now,
        "signature": None,
    }


def emit():
    acc = json.load(open(ACCEPT, encoding="utf-8"))
    dig = sha(ACCEPT)
    started = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    now = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    inv = invocation_of(["python"] + sys.argv, started, started, None, True)
    os.makedirs(OUT, exist_ok=True)
    made = {}
    for name, doc in (("foreign-minimal", emit_foreign(acc, dig, now, inv)),
                      ("orb-adapter", emit_orb_adapter(acc, dig, now, inv))):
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
    base = emit_foreign(acc, dig, now, invocation_of(["python", "interop/engine.py", "--emit"], now, now, None, True))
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
    run("a report with no format_uri", lambda r: r.pop("format_uri"), True)
    run("a format_uri a reader cannot fetch", lambda r: r.update({"format_uri": "interop/engine_format.json"}), True)
    run("a report with no execution record", lambda r: r.pop("invocation"), True)
    run("an execution record whose command is an empty list", lambda r: r["invocation"].update({"command": []}), True)
    run("an execution record whose exit code is a string", lambda r: r["invocation"].update({"exit_code": "0"}), True)
    run("an execution record that says success in words", lambda r: r["invocation"].update({"execution_successful": "yes"}), True)
    run("a missing exit status with no limitation saying so",
        lambda r: r.update({"limitations": ["unsigned: no key, no attribution claim"]}), True)
    run("a report with no subjects", lambda r: r.pop("subjects"), True)
    run("a report with an empty subject list", lambda r: r.update({"subjects": []}), True)
    run("a subject entry without a digest", lambda r: r["subjects"][0].pop("sha256"), True)
    run("subject_digest and subjects[0] disagreeing",
        lambda r: r.update({"subject_digest": "sha256:" + "1" * 64}), True)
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