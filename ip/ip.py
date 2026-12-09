"""What this repository owns, who wrote each part, and what may not be moved without a decision.

A repository like this one accumulates assets quietly: prose, fixtures, generated pages,
one external dependency, a name that starts to stand for something. None of that is
interesting until someone needs to know who may copy it, who is owed credit, or whether
the generated pages are original work or output. At that point the answer has to exist in
a file, not in the maintainer's head.

The register is computed, not typed. Every tracked file is classified by a rule in
`ip/classify.json`; a file that matches no rule is refused rather than defaulted, because
a default is how a third-party copy enters a repository without anyone noticing. Authors
come from git history. Licences come from the rules and from `ip/dependencies.json`.

    python ip/ip.py --check        rules below, against the tree
    python ip/ip.py --render       write the register page and the ownership matrix
    python ip/ip.py --freeze-core  re-sign the hashes of the assets that may not move
    python ip/ip.py --selftest     prove each rule refuses something

The rules, checked rather than described:

  1. every tracked file matches a classification rule, and no file is guessed at;
  2. the matrix on disk equals the matrix recomputed now, so a stale page fails;
  3. every class carries a licence, and a third-party class carries a source URL --
     "somebody else's code" without a source is exactly the state this register exists
     to prevent;
  4. every author named in the matrix is a recorded contributor, with the terms they
     agreed to;
  5. the declared dependencies cover what requirements.txt asks for, each with a licence
     and an exit;
  6. the core assets -- licence, checks, registry, state machine, acceptance run -- carry
     the sha256 recorded in ip/core_assets.json, so moving one is a decision with a
     signature rather than an edit;
  7. the trademark page forbids the same words the capability registry forbids, so the
     two cannot drift into two different lists.
"""

import argparse
import fnmatch
import hashlib
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLS = os.path.join(ROOT, "ip", "classify.json")
CON = os.path.join(ROOT, "ip", "contributors.json")
DEPS = os.path.join(ROOT, "ip", "dependencies.json")
CORE = os.path.join(ROOT, "ip", "core_assets.json")
MATRIX = os.path.join(ROOT, "ip", "asset_ownership_matrix.json")
REQ = os.path.join(ROOT, "requirements", "requirements.json")
REGISTER = os.path.join(ROOT, "intellectual_property_register.md")
TRADEMARK = os.path.join(ROOT, "trademark_usage_policy.md")
TRUSTREG = os.path.join(ROOT, "trust", "registry.json")

CORE_ASSETS = ["LICENSE", "acceptance.py", "requirements/requirements.json",
               "trust/registry.json", "trust/keys/report-signing-2026.pub.pem",
               "uncertainty/state_machine.json",
               "ip/classify.json", "trademark_usage_policy.md"]
TRADEMARK_FORBIDDEN = ["certified", "accredited", "officially endorsed",
                       "government-approved", "partnership"]


def load(p, default=None):
    if not os.path.exists(p):
        return default
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def save(p, obj):
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(obj, ensure_ascii=False, indent=1) + "\n")


def _portable(data):
    """The bytes as the repository means them: a text file is its LF form, on every host.

    The working tree, the committed blob and a clean-room copy with no `.git` are three copies of one
    file, and they differ by line endings depending on who wrote them. Hashing any one of them
    byte-for-byte freezes a value that only that copy reproduces -- which is how a correct freeze read
    as "the asset moved" on Linux. Text is normalised to LF; anything that is not UTF-8 is left alone.
    """
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return data
    return data.replace(b"\r\n", b"\n")


def _requirements_digest(doc):
    """The register's claims, not its signatures.

    Round 32 found why a round renders twice: re-signing a requirement rewrites its `sha256`, its
    `history` and its dates, and because `requirements/requirements.json` was frozen byte-for-byte,
    every re-sign moved a core asset, so the IP matrix went stale and had to be rendered again. The
    binding is a second, later act on the same file; freezing whole bytes makes the file's signature
    part of the file's identity.

    What the freeze is for is the other thing: a claim in the register may not be edited without a
    decision. So the digest is taken over the fields a reader judges the register by -- the outcome,
    the task, the requirement text, what it delivers, the command, the scope it was reviewed on, its
    verdict and its status -- and over nothing that a re-sign legitimately rewrites.
    """
    claims = []
    for r in doc.get("requirements", []):
        claims.append({k: r.get(k) for k in ("id", "outcome", "task", "requirement", "deliverable",
                                             "command", "review_scope", "verdict", "status")})
    claims.sort(key=lambda c: c["id"] or "")
    return json.dumps(claims, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


# Assets whose identity is not their bytes. Everything not named here is still frozen as bytes, because
# for a licence or a check the bytes are the thing.
PROJECTIONS = {
    "requirements/requirements.json": _requirements_digest,
}


def core_digest(rel, blob=None):
    """sha256 of what the asset means, from the committed blob when there is one."""
    blob = sha_blob(rel) if blob is None else blob
    if blob is None:
        return None
    proj = PROJECTIONS.get(rel)
    if proj is None:
        return hashlib.sha256(_portable(blob)).hexdigest()
    try:
        doc = json.loads(blob.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return hashlib.sha256(_portable(blob)).hexdigest()
    return hashlib.sha256(proj(doc)).hexdigest()


def sha_blob(rel):
    """The bytes of the asset as the repository publishes them: the committed blob, else the file."""
    try:
        return subprocess.run(["git", "-C", ROOT, "cat-file", "blob", "HEAD:%s" % rel],
                              capture_output=True, check=True).stdout
    except Exception:
        pass
    p = os.path.join(ROOT, rel)
    if not os.path.exists(p):
        return None
    return open(p, "rb").read()


def sha_file(rel):
    """The digest of the bytes the repository publishes, not of the bytes this checkout holds."""
    blob = sha_blob(rel)
    return None if blob is None else hashlib.sha256(_portable(blob)).hexdigest()


def git(*args):
    out = subprocess.run(["git"] + list(args), cwd=ROOT, capture_output=True, text=True)
    return out.stdout


SKIP_DIRS = ('.git', '__pycache__', 'dist', 'build', 'node_modules', '.venv', 'venv', '_acc', '_probe')


def files_on_disk():
    """Every file in the tree when there is no git history to ask, as a downloaded archive has none.

    This branch exists because a zip of the repository passed the battery everywhere except here:
    `git ls-files` in a directory with no .git returns nothing, so the matrix said every one of the
    460 files had "gone". A register that only works on a machine with the history is not a register
    a third party can run, and being runnable by a third party is the whole claim.
    """
    out = []
    for root, dirs, names in os.walk('.'):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for n in names:
            p = os.path.relpath(os.path.join(root, n), '.').replace(os.sep, '/')
            out.append(p)
    return sorted(out)


def tracked():
    got = [l for l in git("ls-files").splitlines() if l.strip()]
    return got if got else files_on_disk()


def first_authors():
    """The first person to commit each path. Oldest commit first, so the first sighting wins."""
    who = {}
    for line in git("log", "--reverse", "--format=C|%an|%ae", "--name-only").splitlines():
        if line.startswith("C|"):
            _, name, email = line.split("|", 2)
            cur = (name, email)
            continue
        p = line.strip()
        if p and p not in who:
            who[p] = cur
    return who


def rule_for(path, rules):
    for r in rules:
        if fnmatch.fnmatchcase(path, r["glob"]):
            return r
    return None


def classify_all():
    rules = load(CLS)["rules"]
    who = first_authors()
    rows = []
    unmatched = []
    for p in tracked():
        r = rule_for(p, rules)
        if r is None:
            unmatched.append(p)
            continue
        name, email = who.get(p, ("uncommitted", ""))
        row = {"path": p, "kind": r["kind"], "licence": r.get("license")}
        if r.get("source"):
            row["source"] = r["source"]
        if r.get("generated_by"):
            row["generated_by"] = r["generated_by"]
        row["author"] = name
        row["author_email"] = email
        rows.append(row)
    return rows, unmatched


def matrix(rows=None):
    rows = rows if rows is not None else classify_all()[0]
    counts = {}
    for r in rows:
        counts[r["kind"]] = counts.get(r["kind"], 0) + 1
    return {"note": "One row per tracked file: what class it is in, what licence it carries, "
                    "who first committed it, and for generated files the command that wrote it. "
                    "Rendered by `python ip/ip.py --render`; --check refuses a stale copy.",
            "files": len(rows),
            "by_kind": dict(sorted(counts.items())),
            "rows": rows}


def problems(rows=None, unmatched=None, mat=None, core=None, deps=None, con=None,
             trademark=None, trust_words=None, assume_history=None):
    rows = rows if rows is not None else classify_all()[0]
    if unmatched is None:
        unmatched = classify_all()[1]
    mat = mat if mat is not None else load(MATRIX, {"rows": []})
    core = core if core is not None else (load(CORE, {"frozen": {}}) or {"frozen": {}})
    deps = deps if deps is not None else (load(DEPS, {"dependencies": []}) or {"dependencies": []})
    con = con if con is not None else (load(CON, {"contributors": []}) or {"contributors": []})
    trademark = trademark if trademark is not None else (
        open(TRADEMARK, encoding="utf-8").read() if os.path.exists(TRADEMARK) else "")
    if trust_words is None:
        t = load(TRUSTREG, {"forbidden_wording": []})
        trust_words = [w.lower() for w in t.get("forbidden_wording", [])]
    out = []
    for p in unmatched:
        out.append("%s is tracked and matches no classification rule; a file nobody "
                   "classified cannot be owned" % p)
    known = {(r["path"], r["kind"], r.get("licence")) for r in mat.get("rows", [])}
    now = {(r["path"], r["kind"], r.get("licence")) for r in rows}
    if known != now:
        added = sorted(x[0] for x in now - known)[:3]
        gone = sorted(x[0] for x in known - now)[:3]
        out.append("the matrix on disk is stale: %d file(s) new (%s), %d gone (%s); "
                   "run --render" % (len(now - known), ", ".join(added) or "-",
                                     len(known - now), ", ".join(gone) or "-"))
    for r in rows:
        if not r.get("licence"):
            out.append("%s is %s with no licence" % (r["path"], r["kind"]))
        if r["kind"] == "third_party" and not r.get("source"):
            out.append("%s is somebody else's code with no source recorded" % r["path"])
    people = {}
    for c in con["contributors"]:
        people[c["name"]] = c
        for e in c.get("emails", []):
            people[e] = c
    # Authorship comes from the git history. A downloaded archive has none, so the column cannot be
    # filled there -- and demanding it would fail every file of a tree that is otherwise in order.
    # The check therefore applies only where the question can be answered; the register page says so.
    have_history = bool(first_authors()) if assume_history is None else assume_history
    for r in (rows if have_history else []):
        if r.get("author") in (None, "", "uncommitted"):
            out.append("%s has no author in git history" % r["path"])
        elif r["author"] not in people and r.get("author_email") not in people:
            out.append("%s is authored by %r, who has no contributor record"
                       % (r["path"], r["author"]))
        elif not (people.get(r["author"]) or people.get(r.get("author_email") or "")).get("terms"):
            out.append("the contributor record for %r names no terms" % r["author"])
    for rel in CORE_ASSETS:
        want = core.get("frozen", {}).get(rel)
        got = core_digest(rel)
        if got is None:
            out.append("core asset %s is missing" % rel)
        elif want is None:
            out.append("core asset %s is not frozen; run --freeze-core" % rel)
        elif want != got:
            out.append("core asset %s changed since it was frozen; re-sign or restore it" % rel)
    declared = {}
    p = os.path.join(ROOT, "requirements.txt")
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            s = line.split("#")[0].strip()
            if s and not s.startswith("-"):
                declared[s.split("=")[0].split(">")[0].split("<")[0].strip().lower()] = s
    named = {d["name"].lower(): d for d in deps["dependencies"]}
    for name in declared:
        if name not in named:
            out.append("requirements.txt asks for %s and no dependency record names it" % name)
    for d in deps["dependencies"]:
        for k in ("licence", "exit", "used_by"):
            if not d.get(k):
                out.append("dependency %s has no %s recorded" % (d["name"], k))
    low = trademark.lower()
    missing = [w for w in TRADEMARK_FORBIDDEN if w not in low]
    if missing:
        out.append("the trademark page does not forbid: %s" % ", ".join(missing))
    if trust_words and not any(w in low for w in trust_words):
        out.append("the trademark page shares no forbidden wording with the capability "
                   "registry, so the two lists have already drifted")
    return out


def freeze_core():
    frozen = {}
    for rel in CORE_ASSETS:
        h = core_digest(rel)
        if h:
            frozen[rel] = h
    save(CORE, {"note": "sha256 of the assets that carry the project's identity and its "
                        "checked promises. Moving one is a decision: --freeze-core with a "
                        "reason, so the change is signed rather than merely saved. One asset is "
                        "hashed over its claims rather than its bytes -- the requirements register, "
                        "whose signature fields are rewritten by every re-sign and are not what the "
                        "freeze is for",
                "frozen": frozen,
                "hashed_by": {rel: ("claims" if rel in PROJECTIONS else "bytes") for rel in frozen}})
    print("froze %d core asset(s)" % len(frozen))
    for rel, h in frozen.items():
        print("  %-40s %s" % (rel, h[:12]))
    return 0


def render(rows=None, write_files=False):
    """Return the page text. Writing is a separate decision, taken only by --render.

    An earlier version wrote the matrix inside this function, so the self-test -- which
    renders twice to compare the bytes -- rewrote the matrix as a side effect. In CI the
    git history is shallow, so the rewritten matrix carried authors of "uncommitted" and
    the workflow's own dirty-tree check failed: a check that rewrites what it checks.
    """
    rows = rows if rows is not None else classify_all()[0]
    m = matrix(rows)
    if write_files:
        save(MATRIX, m)
    deps = load(DEPS, {"dependencies": []})["dependencies"]
    con = load(CON, {"contributors": []})["contributors"]
    core = load(CORE, {"frozen": {}}).get("frozen", {})
    L = []
    L.append("# Intellectual property register")
    L.append("")
    L.append("Rendered by `python ip/ip.py --render` from git history, `ip/classify.json` and "
             "`ip/dependencies.json`. The machine-readable form is "
             "`asset_ownership_matrix.json`; this page is the same facts for a reader.")
    L.append("")
    L.append("| | |")
    L.append("|---|---|")
    L.append("| tracked files | %d |" % m["files"])
    for k, v in m["by_kind"].items():
        L.append("| class: %s | %d |" % (k, v))
    L.append("| licence | MIT, one licence for the whole tree |")
    L.append("| copyright holder | Steven Zhao |")
    L.append("")
    L.append("## What is original, what is generated, what is someone else's")
    L.append("")
    L.append("Every file is in one class, and the class decides what a reader may assume:")
    L.append("")
    L.append("- **original** -- written for this repository, MIT, no third-party claim on it;")
    L.append("- **generated** -- written by a command in this repository; the matrix names the "
             "command, so a reader can regenerate rather than trust the copy;")
    L.append("- **licence** and **manifest** -- the licence text and the dependency manifest;")
    L.append("- **third_party** -- none today. The class exists so that the first one cannot "
             "arrive without a source and a licence recorded.")
    L.append("")
    L.append("## Contributors")
    L.append("")
    L.append("| name | role | terms |")
    L.append("|---|---|---|")
    for c in con:
        L.append("| %s | %s | %s |" % (c["name"], c["role"], c["terms"]))
    L.append("")
    L.append("Two of the three git identities on this repository belong to one person; the "
             "register says so rather than implying a team.")
    L.append("")
    L.append("## External dependencies")
    L.append("")
    L.append("| package | constraint | licence | used by | exit |")
    L.append("|---|---|---|---|---|")
    for d in deps:
        L.append("| %s | %s | %s | %s | %s |"
                 % (d["name"], d.get("constraint", "-"), d["licence"], d["used_by"], d["exit"]))
    L.append("")
    L.append("## Core assets, frozen")
    L.append("")
    L.append("These are the files whose change is a decision rather than an edit. Each carries "
             "a sha256 in `ip/core_assets.json`; `--check` fails when one moves.")
    L.append("")
    L.append("One of them is hashed over what it claims rather than over its bytes: "
             "`requirements/requirements.json`. Re-signing a verdict rewrites that file's `sha256`, "
             "its dates and its history, and those are a second act on the file, not a change to "
             "the promises it records. Hashing the bytes made every re-sign move a core asset, which "
             "made this matrix stale, which cost a render — a whole extra pass every round for a "
             "signature.")
    L.append("")
    L.append("| asset | sha256 | hashed by |")
    L.append("|---|---|---|")
    for rel, h in core.items():
        L.append("| %s | `%s` | %s |" % (rel, h[:16],
                                          "claims" if rel in PROJECTIONS else "bytes"))
    L.append("")
    L.append("## What this register does not do")
    L.append("")
    L.append("The matrix is computed from `git ls-files`, so it describes the published tree. "
             "Render it after the files are added and before the commit that publishes them; a "
             "matrix rendered on an unadded tree passes locally and fails in CI, which is how "
             "this page learned to say it.")
    L.append("")
    L.append("It does not establish copyright; copyright exists because someone wrote the "
             "files, and a register that claimed to create it would be lying. It does not "
             "review whether a dependency's licence is compatible with MIT beyond naming it. "
             "It does not detect a copy of this work elsewhere. It records, per file, what a "
             "reader would otherwise have to guess.")
    L.append("")
    return "\n".join(L)


def write():
    rows, unmatched = classify_all()
    open(REGISTER, "w", encoding="utf-8", newline="\n").write(render(rows, write_files=True))
    print("rendered %s and %s from %d tracked files%s"
          % (os.path.basename(REGISTER), os.path.basename(MATRIX), len(rows),
             "" if not unmatched else " (%d unclassified)" % len(unmatched)))
    return 0


def selftest():
    import copy
    rows, unmatched = classify_all()
    mat = load(MATRIX, {"rows": []})
    core = load(CORE, {"frozen": {}})
    deps = load(DEPS, {"dependencies": []})
    con = load(CON, {"contributors": []})
    tm = open(TRADEMARK, encoding="utf-8").read() if os.path.exists(TRADEMARK) else ""
    tw = [w.lower() for w in (load(TRUSTREG, {}) or {}).get("forbidden_wording", [])]
    checks = {}

    checks["the register as committed passes"] = problems(rows, unmatched, mat, core, deps, con, tm, tw) == []

    checks["a tracked file with no rule is refused"] = any(
        "matches no classification rule" in p
        for p in problems(rows, unmatched + ["mystery/vendor.min.js"], mat, core, deps, con, tm, tw))

    stale = copy.deepcopy(mat)
    stale["rows"] = stale["rows"][:-1]
    checks["a stale matrix is refused"] = any(
        "stale" in p for p in problems(rows, unmatched, stale, core, deps, con, tm, tw))

    leak = copy.deepcopy(rows)
    for r in leak:
        if r["kind"] == "original":
            r["kind"] = "third_party"
            r.pop("source", None)
            break
    checks["third-party code with no source is refused"] = any(
        "no source recorded" in p for p in problems(leak, unmatched, mat, core, deps, con, tm, tw))

    ghost = copy.deepcopy(rows)
    ghost[0]["author"] = "somebody absent"
    ghost[0]["author_email"] = "absent@example.com"
    checks["an author with no contributor record is refused"] = any(
        "no contributor record" in p
        for p in problems(ghost, unmatched, mat, core, deps, con, tm, tw, assume_history=True))

    moved = copy.deepcopy(core)
    moved["frozen"]["acceptance.py"] = "0" * 64
    checks["a core asset that moved is refused"] = any(
        "changed since it was frozen" in p
        for p in problems(rows, unmatched, mat, moved, deps, con, tm, tw))

    # The register is hashed over its claims: a re-sign must not move it, an edited claim must.
    reg = copy.deepcopy(load(REQ, {"requirements": []}))
    c0 = _requirements_digest(reg)
    resigned = copy.deepcopy(reg)
    for r in resigned["requirements"]:
        r["sha256"] = "f" * 64
        r["reviewed_on"] = "2030-01-01"
        r["history"].append({"on": "2030-01-01", "why": "a re-sign, which is a second act"})
    checks["a register hashed over its claims does not move when a verdict is re-signed"] = (
        _requirements_digest(resigned) == c0)
    edited = copy.deepcopy(reg)
    edited["requirements"][0]["requirement"] += " and then some claim nobody reviewed"
    checks["the same register does move when a claim is rewritten"] = (
        _requirements_digest(edited) != c0)

    fewer = copy.deepcopy(deps)
    fewer["dependencies"] = []
    checks["a dependency in requirements.txt and in no record is refused"] = any(
        "no dependency record" in p
        for p in problems(rows, unmatched, mat, core, fewer, con, tm, tw))

    thin = tm.replace("certified", "trusted")
    checks["a trademark page missing a forbidden word is refused"] = any(
        "does not forbid" in p
        for p in problems(rows, unmatched, mat, core, deps, con, thin, tw))

    before = os.path.getmtime(MATRIX) if os.path.exists(MATRIX) else 0
    same = render(rows) == render(copy.deepcopy(rows))
    after = os.path.getmtime(MATRIX) if os.path.exists(MATRIX) else 0
    checks["rendering twice gives the same bytes"] = same
    checks["rendering in a self-test does not touch the matrix"] = before == after

    disk = files_on_disk()
    checks["the fallback walk finds files and skips the build directories"] = bool(disk) and not any(
        p.startswith('.git/') or '/__pycache__/' in p or p.startswith('__pycache__/') for p in disk)

    for name, ok in checks.items():
        print("  %s %s" % ("ok  " if ok else "FAIL", name))
    print("ip self-test %d/%d" % (sum(checks.values()), len(checks)))
    return 0 if all(checks.values()) else 1


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--freeze-core", dest="freeze", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.freeze:
        return freeze_core()
    if a.render:
        return write()
    if a.selftest:
        return selftest()
    if a.check:
        bad = problems()
        for b in bad:
            print("  BROKEN " + b)
        m = load(MATRIX, {"files": 0, "by_kind": {}})
        print("%d files, %d class(es), %d core asset(s); %d problem(s)"
              % (m.get("files", 0), len(m.get("by_kind", {})), len(load(CORE, {}) and
                 (load(CORE, {}) or {}).get("frozen", {})), len(bad)))
        return 0 if not bad else 1
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))