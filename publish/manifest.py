# -*- coding: utf-8 -*-
"""The files a run stands on, in one list a stranger can recompute.

A report says what it concluded and, since the binding block, which commit, which plan, which rules
and which machine produced it. It does not say which files had to be present for that to be true.
So the claim "this run happened" is, in practice, a claim about a set of bytes nobody listed: the
checker that decided, the requirement table it was measured against, the rule-change log, the
report it read, the two engine files it merged, and every artefact the run then wrote. If one of
them moves, the report keeps its old sentence and the tree stops being the tree that sentence was
about — and nothing in the repository notices.

This tool lists them, by role, with the digest and the size of each, and hashes the list itself. The
digest is over `role<TAB>path<TAB>sha256<NL>` in sorted order, so reordering the list is not an
edit, and adding a file, dropping a file or changing a digest is.

What it deliberately cannot do
------------------------------
- It cannot prove a run happened. It proves the bytes the run cited are the bytes here now.
- It cannot tell a file that was edited from one that was regenerated correctly; both change a
  digest. Whether the regeneration is honest is what the stations and their selftests are for.
- It says nothing about files the run did not read. A manifest is a list of what was claimed, never
  of what was needed.

Usage: python publish/manifest.py --render | --check | --selftest
"""
import argparse
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MANIFEST = os.path.join(HERE, "evidence-manifest.json")
REPORT = os.path.join(ROOT, "acceptance_report.json")

ROLES = ("input", "output", "log")

# The files that decide what a run will say, as opposed to what it said.
INPUTS = (
    "acceptance.py",
    "binding/binding.py",
    "requirements/requirements.json",
    "governance/rule_changes.json",
    "reports/ORB-REPORT-0001.json",
    "interop/engines/foreign-minimal.json",
    "interop/engines/orb-adapter.json",
    "interop/divergence.json",
    "publish/ownership.json",
)

# The files a run writes, or says it wrote. A missing one is a manifest problem, not a note: the
# point of listing an output is that its absence has to be said out loud.
OUTPUTS = (
    "acceptance_report.json",
    "acceptance_report.md",
    "audit/test-results.json",
    "audit/test-results.md",
    "audit/environment.json",
    "audit/dependency-report.md",
    "audit/reproducibility-report.md",
    "audit/security-findings.md",
    "diagnose/self_diagnosis_report.json",
    "diagnose/self_diagnosis_report.md",
    "diagnose/capability_gap_registry.json",
    "interop/merged.json",
    "interop/merged.md",
    "trust/registry.json",
    "trust_transparency_report.md",
    "known_limitations.md",
    "validity/test-quality-report.md",
    "reports/ORB-REPORT-0001.json.sig",
    "reports/STAGES.md",
)

# The record of how the report got to be what it is. Appended to, never rewritten.
LOGS = ("reports/lifecycle.jsonl", "reports/stage_steps.jsonl")

SUBJECT_FIELDS = ("tested_commit_sha", "plan_hash", "rule_version", "environment_fingerprint")


def sha_file(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def digest_of(files):
    payload = "".join("%s\t%s\t%s\n" % (f["role"], f["path"], f["sha256"])
                      for f in sorted(files, key=lambda x: (x["role"], x["path"])))
    return "sha256:" + hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def subject():
    try:
        doc = json.load(open(REPORT, encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    b = doc.get("binding") or {}
    return {k: b.get(k) for k in SUBJECT_FIELDS}


def build(root=ROOT):
    files = []
    for role, paths in (("input", INPUTS), ("output", OUTPUTS), ("log", LOGS)):
        for rel in paths:
            full = os.path.join(root, rel)
            if not os.path.exists(full):
                raise SystemExit("%s %s is not here, so no manifest can be written: a list with a "
                                 "hole in it is the thing this file exists to prevent" % (role, rel))
            files.append({"role": role, "path": rel, "sha256": sha_file(full),
                          "bytes": os.path.getsize(full)})
    return {
        "note": "one row per file a run stands on: what it read (input), what it wrote (output), and "
                "the record of how the report came to say what it says (log). Recompute a row with "
                "sha256sum; recompute the list with publish/manifest.py --check, which hashes "
                "'role<TAB>path<TAB>sha256' in sorted order and compares it with manifest_digest.",
        "subject": subject(),
        "roles": {r: sum(1 for f in files if f["role"] == r) for r in ROLES},
        "files": files,
        "manifest_digest": digest_of(files),
    }


def problems(doc, root=ROOT, report=REPORT):
    out = []
    files = doc.get("files")
    if not isinstance(files, list) or not files:
        return ["the manifest lists no files, so it says nothing about the run"]
    seen = set()
    for f in files:
        role = f.get("role")
        path = f.get("path") or ""
        if role not in ROLES:
            out.append("%s is listed as %r, which is not one of %s"
                       % (path or "<no path>", role, ", ".join(ROLES)))
        if not path or os.path.isabs(path) or ".." in path.replace("\\", "/").split("/"):
            out.append("%r is not a path inside the repository" % path)
            continue
        if path in seen:
            out.append("%s is listed twice, so one row can hide behind the other" % path)
            continue
        seen.add(path)
        full = os.path.join(root, path)
        if not os.path.exists(full):
            out.append("%s is in the manifest and not here: the run's own record no longer "
                       "describes this tree" % path)
            continue
        here = sha_file(full)
        if here != f.get("sha256"):
            out.append("%s is %s here and %s in the manifest: it changed since the manifest was "
                       "written" % (path, here[:12], (f.get("sha256") or "")[:12]))
        elif f.get("bytes") is not None and os.path.getsize(full) != f.get("bytes"):
            out.append("%s is %d bytes here and %d in the manifest"
                       % (path, os.path.getsize(full), f["bytes"]))
    for role in ROLES:
        if not any(f.get("role") == role for f in files if isinstance(f, dict)):
            out.append("nothing is listed as %s, so the manifest describes only part of a run" % role)
    # A list that quietly loses a row still hashes itself. The declared set is what makes the
    # omission visible: every file the run stands on has to be in the list, not merely every file
    # in the list has to exist.
    for rel in INPUTS + OUTPUTS + LOGS:
        if rel not in seen:
            out.append("%s is one of the files this run stands on and is not in the manifest"
                       % rel)
    want = digest_of([{"role": f.get("role"), "path": f.get("path"), "sha256": f.get("sha256")}
                      for f in files if isinstance(f, dict)])
    if doc.get("manifest_digest") != want:
        out.append("manifest_digest is %r and the rows hash to %r, so the manifest does not hash "
                   "itself" % (doc.get("manifest_digest"), want))
    sub = doc.get("subject") or {}
    missing = [k for k in SUBJECT_FIELDS if not sub.get(k)]
    if missing:
        out.append("the subject block is missing %s, so the manifest is not about a run"
                   % ", ".join(missing))
    elif os.path.exists(report):
        now = subject()
        drift = [k for k in SUBJECT_FIELDS if now.get(k) and now.get(k) != sub.get(k)]
        if drift:
            out.append("the subject differs from the report on disk in %s, so the manifest belongs "
                       "to another run" % ", ".join(drift))
    return out


def render():
    doc = build()
    with open(MANIFEST, "w", encoding="utf-8", newline="\n") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("%d files (%s) -> %s" % (len(doc["files"]),
                                   ", ".join("%d %s" % (v, k) for k, v in doc["roles"].items()),
                                   os.path.relpath(MANIFEST, ROOT)))


def selftest():
    checks = {}
    good = build()
    checks["a_manifest_over_this_tree_is_accepted"] = not problems(good)

    def changed_row():
        d = json.loads(json.dumps(good))
        d["files"][0]["sha256"] = "0" * 64
        d["manifest_digest"] = digest_of(d["files"])
        return any("changed since the manifest was written" in p for p in problems(d))

    def gone_file():
        d = json.loads(json.dumps(good))
        rel = d["files"][1]["path"]
        src, dst = os.path.join(ROOT, rel), os.path.join(ROOT, rel + ".moved")
        os.rename(src, dst)
        try:
            return any("in the manifest and not here" in p for p in problems(d))
        finally:
            os.rename(dst, src)

    def edited_digest():
        d = json.loads(json.dumps(good))
        d["manifest_digest"] = "sha256:" + "1" * 16
        return any("does not hash itself" in p for p in problems(d))

    def outside():
        d = json.loads(json.dumps(good))
        d["files"][0]["path"] = "../../etc/passwd"
        return any("not a path inside the repository" in p for p in problems(d))

    def another_run():
        d = json.loads(json.dumps(good))
        d["subject"]["plan_hash"] = "sha256:" + "2" * 16
        return any("belongs to another run" in p for p in problems(d))

    def dropped_row():
        d = json.loads(json.dumps(good))
        d["files"].pop(3)
        return any("is not in the manifest" in p for p in problems(d))

    checks["a_row_that_quietly_disappears_is_refused"] = dropped_row()
    checks["a_row_whose_digest_moved_is_refused"] = changed_row()
    checks["a_file_that_is_gone_is_refused"] = gone_file()
    checks["a_digest_that_does_not_hash_its_rows_is_refused"] = edited_digest()
    checks["a_path_outside_the_repository_is_refused"] = outside()
    checks["a_manifest_about_another_run_is_refused"] = another_run()

    ok = all(checks.values())
    print(json.dumps({"ok": ok, "checks": checks}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--manifest", default=MANIFEST,
                    help="judge this file instead of publish/evidence-manifest.json")
    a = ap.parse_args(argv or sys.argv[1:])
    if a.selftest:
        return selftest()
    if a.render:
        render()
        return 0
    try:
        doc = json.load(open(a.manifest, encoding="utf-8"))
    except OSError:
        print("no manifest at %s; run --render first" % a.manifest, file=sys.stderr)
        return 2
    bad = problems(doc)
    for b in bad:
        print("  " + b)
    sub = doc.get("subject") or {}
    print("%d files (%s), subject on %s; %d problem(s)"
          % (len(doc.get("files") or []),
             ", ".join("%d %s" % (doc.get("roles", {}).get(k, 0), k) for k in ROLES),
             (sub.get("tested_commit_sha") or "no commit")[:12], len(bad)))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())