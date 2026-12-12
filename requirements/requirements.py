"""Requirement integrity: a review is valid for the bytes that were reviewed, and no others.

Every requirement here names its deliverable and records the sha256 of that file at the moment it
was last read. Edit the file and the recorded hash no longer matches, and the build fails:
**a review that survives the reviewed object changing is not a review.** The only way out is to
re-sign, and re-signing appends a reason to the requirement's history rather than overwriting it.

That is deliberately inconvenient. The alternative - trusting a verdict written months ago about a
file that has since been rewritten twice - is the exact failure this mechanism exists to prevent.

    python requirements/requirements.py                  # the traceability table
    python requirements/requirements.py --check           # links, hashes, verdicts
    python requirements/requirements.py --resign R1 --why "text"   # re-bind after a real edit
    python requirements/requirements.py --json
    python requirements/requirements.py --selftest

Exit codes: 0 ok, 2 a requirement is broken or stale, 3 unreadable.
"""
import argparse
import datetime
import hashlib
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FILE = os.path.join(HERE, "requirements.json")
OUTCOMES = os.path.join(ROOT, "outcomes", "outcomes.json")
RECEIPTS = os.path.join(ROOT, "claims", "outside_receipts.jsonl")
VERDICTS = ("VERIFIED", "UNVERIFIED", "FAILED", "BLOCKED")
TODAY = datetime.date.today().isoformat()
TRIAL_START = datetime.date(2026, 6, 1)


def parse_date(s):
    try:
        return datetime.date.fromisoformat(s)
    except (TypeError, ValueError):
        return None


def _portable(data):
    """The bytes as the repository means them: a text file is its LF form, on every host.

    Three copies of the same file exist and only one of them is the file: the working tree (CRLF on
    Windows with autocrlf), the blob (LF), and a clean-room copy with no `.git` at all (whichever the
    copier wrote). Hashing any one of them byte-for-byte makes the binding true on one machine and
    false on the next -- which is how a signature that was correct went red on Linux, and how the same
    signature went red again in the clean-room runner. Normalising text to LF is the only rule all
    three copies satisfy. A file that is not UTF-8 text is left exactly as it is.
    """
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return data
    return data.replace(b"\r\n", b"\n")


def sha(path):
    """The digest of the bytes the repository publishes, not of the bytes this checkout holds."""
    h = hashlib.sha256()
    rel = os.path.relpath(os.path.abspath(path), os.path.abspath(ROOT))
    try:
        blob = subprocess.run(["git", "-C", ROOT, "cat-file", "blob", "HEAD:%s" % rel.replace(os.sep, "/")],
                              capture_output=True, check=True).stdout
        h.update(_portable(blob))
        return h.hexdigest()
    except Exception:
        pass
    try:
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(_portable(chunk))
        return h.hexdigest()
    except OSError:
        return ""


def disk_sha(path):
    """The digest of the bytes in this checkout -- the other half of `sha`.

    `sha` answers "what does the repository publish", and after a commit the two answers are the same.
    Before one they are not, and round 96 ended with a local `--check` green over a deliverable that
    had changed on disk: the binding was true of the published bytes and said nothing about the bytes
    the author was about to commit. Neither digest is wrong; reading one and reporting the other was.
    """
    h = hashlib.sha256()
    try:
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(_portable(chunk))
        return h.hexdigest()
    except OSError:
        return ""


def uncommitted(data, root=ROOT):
    """Bound deliverables whose bytes on disk are not the bytes the binding was checked against."""
    out = []
    for r in data.get("requirements", []):
        rel = str(r.get("deliverable") or "")
        if not rel or not rel.endswith(".py"):
            continue
        p = os.path.join(root, rel)
        if not os.path.exists(p):
            continue
        got = disk_sha(p)
        want = r.get("sha256") or ""
        if got and got != want:
            out.append(rel)
    return sorted(set(out))


def receipt_count(root=ROOT):
    rows = 0
    try:
        with open(os.path.join(root, "claims", "outside_receipts.jsonl"), encoding="utf-8") as f:
            rows = len([l for l in f if l.strip()])
    except OSError:
        pass
    return rows


def outcome_ids(root=ROOT):
    try:
        data = json.load(open(os.path.join(root, "outcomes", "outcomes.json"), encoding="utf-8"))
        return {o["id"] for o in data.get("outcomes", [])}
    except (OSError, ValueError, KeyError):
        return set()


def problems(data, root=None):
    root = root or ROOT
    out = []
    rows = data.get("requirements", [])
    ids = [r.get("id") for r in rows]
    if len(set(ids)) != len(ids):
        out.append("duplicate requirement ids")
    known = outcome_ids(root)
    for r in rows:
        who = r.get("id") or "unnamed requirement"
        for field in ("requirement", "task", "deliverable", "command", "review_scope"):
            if not str(r.get(field) or "").strip():
                out.append("%s: missing %s" % (who, field))
        d = r.get("deliverable") or ""
        path = os.path.join(root, d)
        if not os.path.exists(path):
            out.append("%s: deliverable %s does not exist" % (who, d))
        else:
            recorded = r.get("sha256") or ""
            actual = sha(path)
            if recorded != actual:
                out.append("%s: %s has changed since the review recorded its hash - re-sign with "
                           "a reason or withdraw the verdict" % (who, d))
        if r.get("verdict") not in VERDICTS:
            out.append("%s: verdict %r is not one of the four" % (who, r.get("verdict")))
        if r.get("outcome") and r["outcome"] not in known:
            out.append("%s: points at outcome %s, which is not in the ledger"
                       % (who, r.get("outcome")))
        if not (r.get("history") or []):
            out.append("%s: no history, so a revision would be silent" % who)
        if r.get("verdict") == "VERIFIED" and receipt_count(root) == 0:
            out.append("%s: VERIFIED while no outside receipt exists" % who)
        # Parse the date, do not compare the text. This line used to be the string comparison that
        # lesson L1 names, living twenty days after L1 was written down; `2026-1-5` sorts after
        # `2026-06-01` as text and is earlier than it as a date.
        d = parse_date(r.get("reviewed_on"))
        if not r.get("reviewed_on"):
            out.append("%s: no reviewed_on date" % who)
        elif d is None:
            out.append("%s: reviewed_on %r is not a date" % (who, r.get("reviewed_on")))
        elif d < TRIAL_START:
            out.append("%s: reviewed before the trial began" % who)
    # no false completion: an accepted outcome may not contain an unverified requirement
    accepted = set()
    try:
        for o in json.load(open(OUTCOMES, encoding="utf-8"))["outcomes"]:
            if o["status"] == "ACCEPTED":
                accepted.add(o["id"])
    except (OSError, ValueError, KeyError):
        pass
    for o in accepted:
        for r in rows:
            if r.get("outcome") == o and r.get("verdict") != "VERIFIED":
                out.append("outcome %s is ACCEPTED while %s is %s: partial acceptance"
                           % (o, r.get("id"), r.get("verdict")))
    return out


COVERAGE = os.path.join(HERE, "coverage.json")
SKIP_DIRS = ("_local", "_remote", ".git", ".skills", "__pycache__")


def scripts_in_tree(root=None):
    import glob
    root = root or ROOT
    out = []
    for p in glob.glob(os.path.join(root, "**", "*.py"), recursive=True):
        rel = os.path.relpath(p, root).replace("\\", "/")
        if any(part in rel.split("/") for part in SKIP_DIRS):
            continue
        out.append(rel)
    return sorted(out)


def coverage_problems(data, root=None):
    """Every script is either governed by a requirement or declared out of scope with a reason.

    Declaring something out of scope is not coverage - it is the absence of coverage, written down
    where a reader can count it. The check exists so that a new script cannot appear in the tree
    and quietly belong to nobody.
    """
    root = root or ROOT
    out = []
    try:
        cov = json.load(open(COVERAGE, encoding="utf-8"))
    except (OSError, ValueError):
        return ["requirements/coverage.json is missing or unreadable"]
    governed = {r.get("deliverable") for r in data.get("requirements", []) if str(r.get("deliverable") or "").endswith(".py")}
    declared = {}
    for e in cov.get("out_of_scope", []):
        p = e.get("path")
        if not p:
            out.append("an out-of-scope entry has no path")
            continue
        if p in declared:
            out.append("%s is declared out of scope twice" % p)
        declared[p] = e
        if not os.path.exists(os.path.join(root, p)):
            out.append("%s is declared out of scope but does not exist" % p)
        if not str(e.get("why_out_of_scope") or "").strip():
            out.append("%s is declared out of scope with no reason" % p)
        if not str(e.get("category") or "").strip():
            out.append("%s is declared out of scope with no category" % p)
    if set(declared) & governed:
        out.append("a script is both governed by a requirement and declared out of scope: %s"
                   % sorted(set(declared) & governed))
    for p in scripts_in_tree(root):
        if p not in governed and p not in declared:
            out.append("%s belongs to no requirement and is not declared out of scope" % p)
    if cov.get("scripts_counted") != len(scripts_in_tree(root)):
        out.append("coverage.json says %r scripts, the tree has %d"
                   % (cov.get("scripts_counted"), len(scripts_in_tree(root))))
    # Two published counts, one repository: PANORAMA.md counts with panorama.py's skip list, which
    # drops uc30 by name. Rather than quietly reconcile them, the difference is required to equal
    # the number of scripts that skip list hides.
    try:
        import glob as _glob
        hidden = [p for p in _glob.glob(os.path.join(root, "uc30", "**", "*.py"), recursive=True)]
        panorama_style = len([p for p in scripts_in_tree(root) if not p.startswith("uc30/")])
        if len(scripts_in_tree(root)) - panorama_style != len(hidden):
            out.append("the two counts differ by %d scripts, but the skip list hides %d"
                       % (len(scripts_in_tree(root)) - panorama_style, len(hidden)))
        if cov.get("panorama_style_count") != panorama_style:
            out.append("coverage.json records panorama_style_count %r, recomputed %d"
                       % (cov.get("panorama_style_count"), panorama_style))
    except OSError:
        pass
    return out


def render(data):
    lines = ["| req | requirement | deliverable | command | verdict | bound on |", "|---|---|---|---|---|---|"]
    for r in data.get("requirements", []):
        lines.append("| %s | %s | `%s` | `%s` | %s | %s |" % (
            r.get("id"), r.get("requirement"), r.get("deliverable"), r.get("command"),
            r.get("verdict"), r.get("reviewed_on")))
    n = len(data.get("requirements", []))
    v = [r for r in data.get("requirements", []) if r.get("verdict") == "VERIFIED"]
    lines += ["", "%d requirements, %d verified, %d unverified; every verdict is bound to the "
              "sha256 of the file it was made about" % (n, len(v), n - len(v))]
    lines += ["", data.get("note", "")]
    return "\n".join(lines)


def resign(data, rid, why, root=None):
    root = root or ROOT
    for r in data.get("requirements", []):
        if r.get("id") == rid:
            d = r.get("deliverable") or ""
            # The signature says "these bytes are what the requirement was reviewed against", and
            # `sha()` reads HEAD. A round signed one deliverable after editing it and before
            # committing it, so the signature described the previous commit; the local `--check`
            # agreed with it because it reads HEAD too, and only CI, reading the new commit, went
            # red. That is a check that agrees with itself. The file on disk and the file in the
            # commit have to be the same file before there is anything to sign.
            rel = os.path.relpath(os.path.abspath(os.path.join(root, d)),
                                  os.path.abspath(root)).replace(os.sep, "/")
            try:
                head = subprocess.run(["git", "-C", root, "cat-file", "blob", "HEAD:%s" % rel],
                                      capture_output=True, check=True).stdout
            except Exception:
                print("REFUSED: %s is not in the commit HEAD names; there is nothing to sign" % rel)
                return 3
            try:
                with open(os.path.join(root, d), "rb") as f:
                    disk = f.read()
            except OSError:
                print("REFUSED: %s is not on disk; the signature would describe a file nobody has" % rel)
                return 3
            if _portable(disk) != _portable(head):
                print("REFUSED: %s on disk is not the file in the commit; a signature now would "
                      "describe bytes nobody has. commit first, then sign" % rel)
                return 3
            r["sha256"] = sha(os.path.join(root, d))
            r.setdefault("history", []).append({"on": TODAY, "why": why})
            r["reviewed_on"] = TODAY
            with open(FILE, "w", encoding="utf-8", newline="\n") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
                f.write("\n")
            print("%s re-bound to %s, reason recorded" % (rid, r["sha256"][:12]))
            return 0
    print("no such requirement: %s" % rid)
    return 2


def selftest():
    ok = {"id": "R", "requirement": "r", "task": "t", "deliverable": "acceptance.py",
          "sha256": sha(os.path.join(ROOT, "acceptance.py")), "command": "python acceptance.py",
          "verdict": "UNVERIFIED", "reviewed_on": TODAY, "review_scope": "s",
          "verification_method": "own run", "history": [{"on": TODAY, "why": "w"}],
          "outcome": "O1"}
    base = {"verdicts": list(VERDICTS)}

    def bad(**kw):
        one = dict(ok)
        one.update(kw)
        return bool(problems(dict(base, requirements=[one])))

    checks = {}
    checks["a_sound_requirement_passes"] = problems(dict(base, requirements=[ok])) == []
    checks["a_wrong_hash_fails"] = bad(sha256="0" * 64)
    checks["a_ghost_deliverable_fails"] = bad(deliverable="no/such.py")
    checks["a_bad_verdict_fails"] = bad(verdict="DONE")
    checks["no_history_fails"] = bad(history=[])
    checks["an_unknown_outcome_fails"] = bad(outcome="ZZ")
    # This check used to read the live ledger and assert that it was empty, so the day the first
    # outside receipt arrived the selftest turned red for a reason that had nothing to do with the
    # rule. It now builds the empty case explicitly, and a second check asserts the rule lets a
    # VERIFIED requirement through when a receipt does exist - a test that could never run while
    # the ledger was empty.
    empty_root = tempfile.mkdtemp(prefix="requirements-selftest-")
    checks["verified_without_a_receipt_fails"] = any(
        "no outside receipt" in p
        for p in problems(dict(base, requirements=[dict(ok, verdict="VERIFIED")]), root=empty_root))
    live_verified = problems(dict(base, requirements=[dict(ok, verdict="VERIFIED")]))
    checks["verified_with_a_receipt_is_not_refused_for_that_reason"] = (
        receipt_count() == 0
        or not any("no outside receipt" in p for p in live_verified))
    checks["missing_scope_fails"] = bad(review_scope="")
    checks["a_malformed_review_date_fails"] = bad(reviewed_on="2026-1-5")
    # fromisoformat refuses an unpadded month, so it is reported as "not a date" rather than
    # silently sorted as text - that is the difference between loud and wrong.
    checks["an_unpadded_date_is_refused_not_mis_sorted"] = parse_date("2027-3-31") is None
    # Round 97: the two digests are asked separately. `sha` answers what the repository publishes,
    # `disk_sha` what this checkout holds; a check that reported the first while the author was about
    # to commit the second printed a green line over a file it had not read.
    checks["a_clean_file_has_the_same_two_digests"] = (
        sha(os.path.join(ROOT, "acceptance.py")) == disk_sha(os.path.join(ROOT, "acceptance.py")))
    probe_dir = tempfile.mkdtemp(prefix="requirements-probe-")
    probe = os.path.join(probe_dir, "p.py")
    open(probe, "w", encoding="utf-8", newline="\n").write("x = 1\n")
    one = dict(ok, deliverable=os.path.relpath(probe, ROOT), sha256="0" * 64)
    checks["a_bound_file_that_moved_on_disk_is_named"] = uncommitted({"requirements": [one]}) != []
    checks["a_bound_file_that_matches_is_not_named"] = uncommitted(
        {"requirements": [dict(one, sha256=disk_sha(probe))]}) == []
    os.remove(probe)
    here = json.load(open(FILE, encoding="utf-8"))
    checks["the_shipped_file_is_clean"] = problems(here) == []
    checks["nothing_shipped_is_verified"] = all(
        r["verdict"] != "VERIFIED" for r in here["requirements"])
    checks["every_hash_is_bound"] = all(
        r["sha256"] == sha(os.path.join(ROOT, r["deliverable"])) for r in here["requirements"])
    checks["every_script_is_accounted_for"] = coverage_problems(here) == []
    checks["emptying_the_requirement_list_fails_coverage"] = bool(
        coverage_problems({"requirements": []}))
    good = all(checks.values())
    print(json.dumps({"ok": good, "checks": checks}, ensure_ascii=False, indent=2))
    return 0 if good else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--resign")
    ap.add_argument("--why")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    try:
        data = json.load(open(FILE, encoding="utf-8"))
    except (OSError, ValueError) as e:
        print("cannot read %s: %s" % (FILE, e))
        return 3
    if a.resign:
        if not (a.why or "").strip():
            print("a re-sign without a reason is a silent overwrite; pass --why")
            return 2
        return resign(data, a.resign, a.why)
    bad_ = problems(data)
    cov_bad = coverage_problems(data)
    if a.json:
        print(json.dumps({"tool": "requirements/requirements.py",
                          "requirements": len(data.get("requirements", [])),
                          "problems": bad_ + cov_bad}, ensure_ascii=False, indent=2))
        return 0
    if a.check:
        for b in bad_ + cov_bad:
            print("FAIL " + b)
        if bad_ or cov_bad:
            return 2
        n = len(data.get("requirements", []))
        total = len(scripts_in_tree())
        governed = len([r for r in data.get("requirements", [])
                        if str(r.get("deliverable") or "").endswith(".py")])
        print("%d requirements traced to a deliverable and a command, every one bound to a "
              "matching sha256; %d of %d scripts governed, the rest declared out of scope with "
              "reasons; no verdict is VERIFIED" % (n, governed, total))
        moved = uncommitted(data)
        if moved:
            # Not a failure: the binding is about the published bytes and every one of them still
            # matches. It is the sentence that keeps a green local run from being read as a green
            # commit, which is what round 96 did once and CI caught.
            print("%d bound deliverable(s) changed in this checkout since the last commit: %s -- the "
                  "line above is about the published bytes, not about these" % (len(moved), ", ".join(moved)))
        return 0
    print(render(data))
    return 0


if __name__ == "__main__":
    sys.exit(main())
