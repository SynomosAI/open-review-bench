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

# algorithm name -> hex length. The names in-toto's DigestSet uses, and what this build can compute.
ALGOS = {"sha1": 40, "md5": 32, "sha256": 64, "sha384": 96, "sha512": 128,
         "sha3_256": 64, "sha3_512": 128, "blake2s": 64, "blake2b": 128}
FINGERPRINT_PREFIX = b"orb/result-fingerprint/v1\n"
FINGERPRINT_KEY = "orb/verdict/v1"
FINGERPRINT_FIELDS = ("subject_digest", "rules_digest", "verdict", "verdict_scale")


def sha(path):
    return "sha256:" + hashlib.sha256(open(path, "rb").read()).hexdigest()


def digest_of(path, algo):
    return hashlib.new(algo, open(path, "rb").read()).hexdigest()


def hashes_of(path, algos=("sha256", "sha512")):
    """Every algorithm over one read of the bytes, so the values cannot describe two different files."""
    b = open(path, "rb").read()
    return {a: hashlib.new(a, b).hexdigest() for a in algos}


def fingerprint_of(subject_digest, rules_digest, verdict, scale):
    """The preimage this format fixes, in one place, so a reader does not need our code to recompute it."""
    facts = {"subject_digest": subject_digest, "rules_digest": rules_digest,
             "verdict": verdict, "verdict_scale": ",".join(str(x) for x in (scale or []))}
    body = "\n".join("%s=%s" % (k, facts[k]) for k in sorted(FINGERPRINT_FIELDS))
    return hashlib.sha256(FINGERPRINT_PREFIX + body.encode("utf-8")).hexdigest()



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


def subjects_problems(sub, subject_digest, root=None, limitations=None):
    root = root or ROOT
    bad = []
    if not isinstance(sub, list) or not sub:
        return ["subjects must be a non-empty list of {name, sha256, hashes}"]
    for i, s in enumerate(sub):
        if not isinstance(s, dict):
            bad.append("subjects[%d] is not an object" % i)
            continue
        if not str(s.get("name") or "").strip():
            bad.append("subjects[%d].name is empty" % i)
        if not DIGEST.match(str(s.get("sha256") or "")):
            bad.append("subjects[%d].sha256 is not sha256:<64 hex>" % i)
        bad.extend(hashes_problems(s, i, root, limitations))
    first = sub[0] if isinstance(sub[0], dict) else {}
    if subject_digest is not None and first.get("sha256") != subject_digest:
        bad.append("subject_digest and subjects[0].sha256 are the same fact written twice and disagree here")
    if subject_digest is not None:
        h = (first.get("hashes") or {}) if isinstance(first.get("hashes"), dict) else {}
        if h.get("sha256") and ("sha256:" + str(h["sha256"])) != subject_digest:
            bad.append("subject_digest and subjects[0].hashes.sha256 are the same fact written twice and disagree here")
    return bad


def hashes_problems(entry, i, root, limitations=None):
    """Several algorithms over one set of bytes: checked for agreement, not weighed for strength."""
    bad = []
    h = entry.get("hashes")
    if not isinstance(h, dict) or not h:
        return ["subjects[%d].hashes must be a non-empty object mapping algorithm to lowercase hex" % i]
    known = 0
    for algo, val in h.items():
        if algo != algo.lower():
            bad.append("subjects[%d].hashes names %r; algorithm names are lowercase" % (i, algo))
        if not isinstance(val, str) or not re.match(r"^[0-9a-f]+$", val):
            bad.append("subjects[%d].hashes[%r] is not lowercase hex" % (i, algo))
            continue
        if algo in ALGOS:
            known += 1
            if len(val) != ALGOS[algo]:
                bad.append("subjects[%d].hashes[%r] is %d hex chars, %s produces %d"
                           % (i, algo, len(val), algo, ALGOS[algo]))
    if "sha256" not in h:
        bad.append("subjects[%d].hashes must contain sha256; a set without it is not comparable here" % i)
    if known < 2:
        text = " ".join(str(x).lower() for x in (limitations or []))
        if "algorithm" not in text:
            bad.append("subjects[%d] carries %d computable algorithm(s); a report with one must say in "
                       "limitations that a collision in it would go undetected" % (i, known))
    name = str(entry.get("name") or "")
    path = name if os.path.isabs(name) else os.path.join(root, name)
    if name and os.path.isfile(path):
        for algo, val in h.items():
            if algo in ALGOS:
                try:
                    if digest_of(path, algo) != val:
                        bad.append("subjects[%d].hashes[%r] does not describe %s; the bytes disagree with "
                                   "the claim, and the set is not resolved toward the stronger algorithm"
                                   % (i, algo, name))
                except (ValueError, TypeError) as exc:
                    bad.append("subjects[%d].hashes[%r] cannot be computed here: %s" % (i, algo, exc))
    return bad


def fingerprint_problems(rep):
    """Recomputed, not trusted. A value that does not reproduce is refused."""
    fp = rep.get("result_fingerprint")
    if not isinstance(fp, dict) or not fp:
        return ["result_fingerprint must be a non-empty object keyed orb/verdict/vN"]
    bad = []
    for k, v in fp.items():
        if not re.match(r"^[a-z0-9_.-]+(/[a-z0-9_.-]+)*/v[0-9]+$", str(k)):
            bad.append("result_fingerprint key %r is not a versioned name of the form name/vN" % k)
        if not isinstance(v, str) or not re.match(r"^[0-9a-f]{64}$", v):
            bad.append("result_fingerprint[%r] is not lowercase sha256 hex" % k)
    if FINGERPRINT_KEY not in fp:
        bad.append("result_fingerprint must carry %s, the version this format defines; newer names may be "
                   "added beside it but do not replace it" % FINGERPRINT_KEY)
        return bad
    want = fingerprint_of(rep.get("subject_digest"), rep.get("rules_digest"), rep.get("verdict"),
                          rep.get("verdict_scale"))
    if fp.get(FINGERPRINT_KEY) != want:
        bad.append("result_fingerprint[%s] does not reproduce from the four facts it covers; a fingerprint "
                   "is recomputed, not believed" % FINGERPRINT_KEY)
    return bad



def canonical_subject_digest(acc):
    """The digest of what a run decided, with the clock and the machine left out.

    `subject_digest` is the digest of the report's bytes, and those bytes carry the moment the run
    happened. So every re-render of a report produces a new subject, and an explanation pinned to it
    has to be moved every time - which makes the explanation permanent without being re-read, the one
    thing a record of a disagreement must not do. Two runs of one tree that reach the same verdicts
    are the same subject for the purpose of a disagreement; the hour they ran is not part of it.

    Left out, and why: `at`, `binding.run_id`, `binding.started_at`, `binding.python`, `binding.platform`
    are facts about when and where a reader looked. `binding.tree_dirty` is left out because it
    describes the working copy the run was taken in, not what the run found - a local run over a dirty
    tree and a CI run over the same commit at the same verdicts are one subject, and that is exactly
    the comparison "two machines agree" is trying to make. Station `detail` is left out too: the
    canonical covers verdicts, not prose.
    """
    body = {
        "schema": acc.get("schema"),
        "tested_commit_sha": (acc.get("binding") or {}).get("tested_commit_sha"),
        "stations": [[s.get("id"), s.get("status")] for s in (acc.get("stations") or [])
                     if isinstance(s, dict)],
        "status_counts": acc.get("status_counts"),
    }
    text = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def canonical_problems(rep, root=None):
    """The canonical digest is recomputed from the subject on disk, never believed."""
    root = root or ROOT
    bad = []
    want = rep.get("subject_canonical")
    if want is None:
        return bad
    if not DIGEST.match(str(want)):
        return ["subject_canonical is not sha256:<64 hex>"]
    subjects = rep.get("subjects") or []
    first = subjects[0] if subjects and isinstance(subjects[0], dict) else {}
    name = str(first.get("name") or "")
    if not name:
        return bad
    path = os.path.join(root, name.replace("/", os.sep))
    if not os.path.exists(path):
        return ["subject_canonical cannot be recomputed: %r is not in this tree" % name]
    try:
        doc = json.load(open(path, encoding="utf-8"))
    except ValueError:
        return ["subject_canonical cannot be recomputed: %r does not parse" % name]
    if "stations" not in doc:
        return ["subject_canonical cannot be recomputed: %r is not a run with stations" % name]
    got = canonical_subject_digest(doc)
    if got != want:
        bad.append("subject_canonical does not reproduce from the subject's decisions; a reader "
                   "recomputes this one instead of taking our word for which run it is")
    return bad


def problems(rep, fmt, root=None):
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
        bad.extend(subjects_problems(rep.get("subjects"), rep.get("subject_digest"), limitations=rep.get("limitations")))
    if "result_fingerprint" in rep:
        bad.extend(fingerprint_problems(rep))
    if "subject_canonical" in rep:
        bad.extend(canonical_problems(rep, root))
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


def emit_foreign(acc, acc_digest, now, inv, acc_hashes=None):
    failed = acc.get("failed", 0)
    acc_hashes = acc_hashes or {"sha256": acc_digest.split(":", 1)[1]}
    rep = {
        "format_version": load_format()["version"],
        "format_uri": FORMAT_URI,
        "engine_id": "foreign-minimal",
        "engine_version": "0.3.0",
        "operator": "self",
        "rules_id": "foreign-minimal/any-station-fails/1",
        "rules_digest": "sha256:" + hashlib.sha256(
            b"one station failing means fail; no station failing means pass; nothing else is read"
        ).hexdigest(),
        "subject": "the acceptance run written at %s, %s stations" % (acc.get("at"), acc.get("total")),
        "subject_digest": acc_digest,
        "subject_canonical": canonical_subject_digest(acc),
        "subjects": [{"name": "acceptance_report.json", "sha256": acc_digest, "hashes": acc_hashes}],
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
    rep["result_fingerprint"] = {FINGERPRINT_KEY: fingerprint_of(
        rep["subject_digest"], rep["rules_digest"], rep["verdict"], rep["verdict_scale"])}
    return rep


def emit_orb_adapter(acc, acc_digest, now, inv, acc_hashes=None):
    """The same run, read through the rule set the repository already judges by."""
    rep = json.load(open(REPORT, encoding="utf-8"))
    summary = rep.get("summary") or "UNKNOWN"
    rules_digest = sha(REPORT)
    acc_hashes = acc_hashes or {"sha256": acc_digest.split(":", 1)[1]}
    out = {
        "format_version": load_format()["version"],
        "format_uri": FORMAT_URI,
        "engine_id": "orb-adapter",
        "engine_version": "0.3.0",
        "operator": "self",
        "rules_id": "%s" % (rep.get("rule_version") or "uc30-record/1.1"),
        "rules_digest": rules_digest,
        "subject": "the acceptance run written at %s, %s stations" % (acc.get("at"), acc.get("total")),
        "subject_digest": acc_digest,
        "subject_canonical": canonical_subject_digest(acc),
        "subjects": [
            {"name": "acceptance_report.json", "sha256": acc_digest, "hashes": acc_hashes},
            {"name": "reports/ORB-REPORT-0001.json", "sha256": rules_digest, "hashes": hashes_of(REPORT)},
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
    out["result_fingerprint"] = {FINGERPRINT_KEY: fingerprint_of(
        out["subject_digest"], out["rules_digest"], out["verdict"], out["verdict_scale"])}
    return out


def emit():
    acc = json.load(open(ACCEPT, encoding="utf-8"))
    dig = sha(ACCEPT)
    acc_hashes = hashes_of(ACCEPT)
    started = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    now = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    inv = invocation_of(["python"] + sys.argv, started, started, None, True)
    os.makedirs(OUT, exist_ok=True)
    made = {}
    for name, doc in (("foreign-minimal", emit_foreign(acc, dig, now, inv, acc_hashes)),
                      ("orb-adapter", emit_orb_adapter(acc, dig, now, inv, acc_hashes))):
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
    base = emit_foreign(acc, dig, now, invocation_of(["python", "interop/engine.py", "--emit"], now, now, None, True),
                        hashes_of(ACCEPT))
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
    run("a subject with no digest set", lambda r: r["subjects"][0].pop("hashes"), True)
    run("a digest set without sha256",
        lambda r: r["subjects"][0]["hashes"].pop("sha256"), True)
    run("a digest set whose sha256 is not hex",
        lambda r: r["subjects"][0]["hashes"].update({"sha256": "z" * 64}), True)
    run("a digest set whose sha256 disagrees with the entry's sha256",
        lambda r: r["subjects"][0]["hashes"].update({"sha256": "0" * 64}), True)
    run("a digest set of the wrong length for its algorithm",
        lambda r: r["subjects"][0]["hashes"].update({"sha512": "a" * 64}), True)
    run("a second algorithm that describes different bytes",
        lambda r: r["subjects"][0]["hashes"].update({"sha512": "a" * 128}), True)
    run("one algorithm and no limitation saying what that costs",
        lambda r: r["subjects"][0].update({"hashes": {"sha256": r["subjects"][0]["sha256"].split(":", 1)[1]}}), True)
    run("a fingerprint that does not reproduce",
        lambda r: r["result_fingerprint"].update({FINGERPRINT_KEY: "b" * 64}), True)
    run("a fingerprint naming only a version this file does not define",
        lambda r: r.update({"result_fingerprint": {"orb/verdict/v9": "c" * 64}}), True)
    run("a fingerprint left over from another verdict",
        lambda r: r.update({"verdict": "inconclusive"}), True)
    run("an unknown algorithm kept beside the known ones",
        lambda r: r["subjects"][0]["hashes"].update({"whirlpool": "d" * 128}), False)
    run("the same report written a second later",
        lambda r: (r.update({"produced_at": "2026-12-07T00:00:01+0000"}),
                   r["invocation"].update({"started_at": "2026-12-07T00:00:01+0000",
                                           "finished_at": "2026-12-07T00:00:02+0000"})), False)
    run("the report as emitted", lambda r: None, False)
    # The canonical digest is the one an explanation is pinned to, so its fixtures decide whether an
    # explanation survives a re-render for the right reason and not by being moved.
    acc_two = json.loads(json.dumps(acc))
    acc_two["at"] = "2026-12-09T09:00:00+0800"
    acc_two["binding"]["run_id"] = "local-2026-12-09T09:00:00+0800"
    acc_two["binding"]["started_at"] = "2026-12-09T09:00:00+0800"
    acc_two["binding"]["tree_dirty"] = not acc_two["binding"].get("tree_dirty")
    acc_two["binding"]["platform"] = "somewhere else"
    acc_two["binding"]["python"] = "9.9.9"
    cases.append(("a second run of the same tree an hour later, on another machine, keeps the same canonical digest",
                  not canonical_subject_digest(acc_two) == canonical_subject_digest(acc), False))
    acc_three = json.loads(json.dumps(acc))
    acc_three["stations"][0]["status"] = ("FAIL", "PASS")[acc_three["stations"][0]["status"] == "FAIL"]
    cases.append(("a run that decides one station differently gets a different canonical digest",
                  not canonical_subject_digest(acc_three) != canonical_subject_digest(acc), False))
    run("a canonical digest that does not reproduce from the subject",
        lambda r: r.update({"subject_canonical": "sha256:" + "e" * 64}), True)
    run("a canonical digest that is not a digest",
        lambda r: r.update({"subject_canonical": "canonical"}), True)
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