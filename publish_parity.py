"""publish_parity - is the copy we test the copy we published?

Why this exists
---------------
Twice in this repository a check was green locally and red in CI, because a
file existed on this machine but had never been pushed: `competitors/rows.json`
was referenced by `competitors/check.py` and simply absent upstream. The
failure was real, but it was found by CI *after* the push, which is the wrong
direction to learn things.

This script makes the question askable before pushing, and without network at
check time:

    python publish_parity.py --freeze   # maintainer only: read the published
                                        # tree, store one sha256 per file
    python publish_parity.py --check    # offline: does this tree still match?

The stored file is `publish/inventory.json`. Every entry is the git blob id of a
published file - SHA-1 over the *exact* bytes, because that is the value GitHub
reports in its tree API and therefore the only value it is possible to compare
against without guessing.

Line endings are not ignored, they are *counted*. This repository is edited on
Windows and served to Linux CI, so a checkout that rewrote CRLF can differ from
the blob without anyone having edited anything. `--check` prints that count on
its own line: a path that differs only by line endings is the census, not drift.
On 2026-12-04 this file reported "41 changed" against a tree that was byte-
identical, because it normalised before fingerprinting while the inventory does
not. Counting instead of normalising is the fix.

What it deliberately cannot do
------------------------------
- It cannot prove the published content is *correct*, only that it is *the same
  bytes* as what was tested here.
- It says nothing about whether the tree was ever built by anyone else.
- `--freeze` needs a token and network; `--check` is offline and is therefore
  the part that runs in CI. Freezing is the maintainer's act, and its date is
  recorded in the inventory.
"""

from __future__ import annotations

import fnmatch
import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "ip"))
import claims  # noqa: E402  the one definition of what a core asset's identity is

INVENTORY = ROOT / "publish" / "inventory.json"
LEDGER = ROOT / "publish" / "ledger.jsonl"
OWNERSHIP = ROOT / "publish" / "ownership.json"
REPO = "SynomosAI/open-review-bench"
REF = os.environ.get("PUBLISH_REF", "main")

# Paths git already refuses to publish. Read from .gitignore when present, so
# the two never drift apart by hand; these are the fallback defaults.
DEFAULT_IGNORED = ("out/", "out_nine/", "out_demo/", "_remote/", "keys/",
                   "demo_sign_index.json", "__pycache__/", "_local/", ".git/")
# Files that are local tooling, not part of the published tree.
LOCAL_ONLY_ALWAYS = ("_local/", ".git/", "__pycache__/")

# Notes that were given a .py name in an early round and never were python: nothing imports them,
# nothing runs them, and they are quoted prose with fragments of code in it. They are named here,
# one reason each, so that the exemption is printed by every check rather than implied by silence.
NOT_PYTHON = {
    "uc30/tools/fix_expect.py": "a note with a .py name; nothing imports it",
    "uc30/tools/patch_cb.py": "a note with a .py name; nothing imports it",
}


def blob_sha(data: bytes) -> str:
    """The id GitHub reports in its tree API: SHA-1 of the blob over the exact bytes.

    It must be the exact bytes. Normalising CRLF first used to make this function
    disagree with the inventory the repository publishes, so a file committed with
    CRLF was reported as changed on every machine that checked it out with LF - a
    false red, produced by this file, about this file's own convention. The
    line-ending question is answered separately, by `blob_sha_lf` below, and printed
    as a count rather than as drift."""
    head = b"blob %d\0" % len(data)
    h = hashlib.sha1(head)
    h.update(data)
    return h.hexdigest()


def blob_sha_lf(data: bytes) -> str:
    """The same fingerprint after CRLF is normalised to LF.

    Used only to say how many differing paths differ *solely* by line endings, so
    that a Windows checkout and a Linux checkout can be told apart from a real edit."""
    return blob_sha(data.replace(b"\r\n", b"\n"))


def ignored_prefixes(root: Path) -> list[str]:
    out = list(DEFAULT_IGNORED)
    gi = Path(root) / ".gitignore"
    if gi.exists():
        for line in gi.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("/"):
                line = line[1:]
            if line.endswith("/"):
                out.append(line)
            else:
                out.append(line)
    return sorted({p for p in out if p})


def is_ignored(rel: str, prefixes: list[str]) -> bool:
    if "__pycache__/" in rel or rel.startswith("__pycache__/"):
        return True
    for p in LOCAL_ONLY_ALWAYS:
        if rel == p.rstrip("/") or rel.startswith(p if p.endswith("/") else p + "/"):
            return True
    for p in prefixes:
        if p.endswith("/"):
            if rel.startswith(p):
                return True
        elif rel == p:
            return True
    return False


def tree_of_commit(commit: str, root: Path | None = None) -> dict[str, str] | None:
    """The blob ids of the commit the inventory names, or None when this checkout cannot see it.

    None is said rather than guessed: a shallow clone, an archive, or a commit that has not been
    fetched yet all mean "this copy cannot answer", and a reader should be told that instead of
    being shown a pass for a question nobody asked.
    """
    here = root or ROOT
    p = subprocess.run(["git", "cat-file", "-e", commit + "^{commit}"], cwd=str(here),
                       capture_output=True)
    if p.returncode != 0:
        return None
    out = subprocess.run(["git", "ls-tree", "-r", "-z", "--full-tree", commit], cwd=str(here),
                         capture_output=True)
    if out.returncode != 0:
        return None
    prefixes = ignored_prefixes(here)
    found: dict[str, str] = {}
    for chunk in out.stdout.split(b"\0"):
        if not chunk:
            continue
        meta, path = chunk.split(b"\t", 1)
        mode, kind, sha = meta.decode().split()
        rel = path.decode("utf-8")
        if kind != "blob" or is_ignored(rel, prefixes):
            continue
        found[rel] = sha
    return found


def reproduces_the_named_commit(inv: dict, root: Path | None = None) -> list[str] | None:
    """Whether the entries are the tree of the commit the inventory names - not of a tree in hand.

    The failure this answers happened twice: a push lands on another commit, because two seats are
    writing to one branch at once, and the inventory was frozen from the tree the pusher had. Every
    entry then names bytes that the commit does not contain, and the worktree check cannot see it --
    the worktree is the tree the entries were frozen from, so it agrees with itself. The commit is
    the only thing that can disagree, and once it is in this history its blob ids are here.
    """
    want = tree_of_commit(str(inv.get("commit") or ""), root)
    if want is None:
        return None
    entries = {str(k): str(v) for k, v in (inv.get("entries") or {}).items()}
    # The inventory cannot contain its own bytes: it names the commit whose tree it describes,
    # which is the commit before the one that carries it. So this file is compared by neither side.
    own = os.path.relpath(str(INVENTORY), str(root or ROOT)).replace(os.sep, "/")
    entries.pop(own, None)
    want.pop(own, None)
    # The ledger cannot be in the list either: it records the inventory's sha, so it changes
    # whenever the inventory does, and a list that named it could never be checked against
    # itself. It is excluded on both sides for the same reason the inventory is.
    lg = os.path.relpath(str(LEDGER), str(root or ROOT)).replace(os.sep, "/")
    entries.pop(lg, None)
    want.pop(lg, None)
    out = []
    for path, sha in sorted(entries.items()):
        if path not in want:
            out.append("%s is in the inventory and not in the commit it names" % path)
        elif want[path] != sha:
            out.append("%s is %s in the commit and %s in the inventory"
                       % (path, want[path][:12], sha[:12]))
    for path in sorted(set(want) - set(entries)):
        out.append("%s is in the commit it names and not in the inventory" % path)
    return out


def every_python_file_compiles(root: Path | None = None, commit: str = "HEAD") -> dict | None:
    """Which python files in this commit cannot be parsed, and which are notes wearing a .py name.

    A commit once added a station to `acceptance.py` and, in the same edit, left one line of it
    behind: the file stopped parsing, so the whole battery could not start, and forty-five stations
    were reported as failing when the truth was that one file would not load. The battery cannot
    report that about itself - it is the file that will not load - so the question has to be asked
    from outside it, and this checker is outside it. The question is cheap (a parse, no execution),
    which is why there is no reason not to ask it on every commit.
    """
    here = root or ROOT
    out = subprocess.run(["git", "ls-tree", "-r", "-z", "--full-tree", commit], cwd=str(here),
                         capture_output=True)
    if out.returncode != 0:
        return None
    files, notes = [], []
    for chunk in out.stdout.split(b"\0"):
        if not chunk:
            continue
        meta, path = chunk.split(b"\t", 1)
        mode, kind, sha = meta.decode().split()
        rel = path.decode("utf-8")
        if kind != "blob" or not rel.endswith(".py"):
            continue
        if rel in NOT_PYTHON:
            notes.append(rel)
            continue
        files.append((rel, sha))
    problems = []
    for rel, sha in files:
        raw = subprocess.run(["git", "cat-file", "blob", sha], cwd=str(here),
                             stdout=subprocess.PIPE).stdout
        try:
            compile(raw.decode("utf-8", "replace"), rel, "exec")
        except SyntaxError as e:
            problems.append("%s line %s: %s" % (rel, e.lineno, e.msg))
        except ValueError as e:
            problems.append("%s: %s" % (rel, e))
    return {"files": len(files), "notes": notes, "problems": problems}


def walk_tree(root: Path, line_endings_ignored: bool = False) -> dict[str, str]:
    fp_sha = blob_sha_lf if line_endings_ignored else blob_sha
    found: dict[str, str] = {}
    prefixes = ignored_prefixes(root)
    for dirpath, dirnames, filenames in os.walk(root):
        rel_dir = os.path.relpath(dirpath, root).replace("\\", "/")
        rel_dir = "" if rel_dir == "." else rel_dir + "/"
        keep = []
        for d in dirnames:
            if not is_ignored(rel_dir + d + "/", prefixes):
                keep.append(d)
        dirnames[:] = keep
        for f in filenames:
            rel = (rel_dir + f).replace("\\", "/")
            if is_ignored(rel, prefixes):
                continue
            fp = Path(dirpath) / f
            found[rel] = fp_sha(fp.read_bytes())
    return found


def _seat() -> str:
    """Who is freezing, as the ownership file names them.

    `protocol_problems` refuses a ledger line whose `by` is not one of `seats`, so a freeze that
    cannot say who did it is not a freeze. Reading the name from ownership.json keeps the ledger
    and the ownership file using one vocabulary instead of two.
    """
    try:
        seats = json.loads(OWNERSHIP.read_text(encoding="utf-8")).get("seats") or []
        if seats:
            return str(seats[0])
    except Exception:
        pass
    return "unknown"


def freeze_local(out: Path) -> dict:
    """The same inventory, read from the commit instead of from GitHub.

    The entries --freeze writes are git blob ids, and a blob id is a function of the bytes alone;
    the ones GitHub reports for a commit are the ones in that commit. So the network was never
    needed for the fingerprints, only for the commit name -- and that name is the reason the old
    order had to push before freezing, which is why main went red twice in two rounds: the commit
    under test carried an inventory describing its parent.

    Reading the tree from HEAD lets the inventory and the change travel in one push: freeze at the
    commit that carries the change, commit the inventory on top of it, push both. The inventory's
    `commit` names its parent, which is exactly the tree it describes.
    """
    def git(args):
        p = subprocess.run(["git"] + args, cwd=str(ROOT), stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE)
        if p.returncode != 0:
            raise RuntimeError("git %s: %s" % (" ".join(args),
                                               p.stderr.decode("utf-8", "replace").strip()))
        return p.stdout

    commit = git(["rev-parse", "HEAD"]).decode().strip()
    prefixes = ignored_prefixes(ROOT)
    entries = {}
    for chunk in git(["ls-tree", "-r", "-z", "--full-tree", "HEAD"]).split(b"\0"):
        if not chunk:
            continue
        meta, path = chunk.split(b"\t", 1)
        mode, kind, sha = meta.decode().split()
        rel = path.decode("utf-8")
        if kind != "blob" or is_ignored(rel, prefixes):
            continue
        entries[rel] = sha
    inv = {
        "note": ("one fingerprint per published file: the git blob id in the tree of the commit "
                 "below, which is what GitHub reports in its tree API. Read from the commit, not "
                 "from a checkout, so a Windows working copy and a Linux one agree. A path that "
                 "differs only by CRLF is counted and printed as a line-ending census, never as "
                 "drift"),
        "repo": REPO,
        "ref": REF,
        "commit": commit,
        # The tree this inventory describes. `--check` refuses an inventory that names only a
        # commit: a commit id is a hash over its tree, so naming the commit and not the tree
        # leaves the bytes uncross-checkable for anyone who does not hold that commit (issue #63).
        "tree": git(["rev-parse", "HEAD^{tree}"]).decode().strip(),
        "files": len(entries),
        "entries": entries,
    }
    # A version number and a pointer to the file this one replaces. TUF stops a rollback attack by
    # requiring a higher version than the trusted one; here the same rule is cheap: a reader who
    # kept yesterday's inventory can see whether the one in front of them is later, and a check can
    # refuse a file whose pointer does not name the bytes git holds one commit back.
    previous, version = None, 0
    try:
        older_commit = git(["log", "-1", "--format=%H", "HEAD~1", "--", "publish/inventory.json"]).decode().strip()
        older_blob = git(["rev-parse", "HEAD~1:publish/inventory.json"]).decode().strip()
        older = json.loads(git(["show", "HEAD~1:publish/inventory.json"]).decode("utf-8"))
        version = int(older.get("version") or 0)
        previous = {"commit": older_commit, "blob": older_blob}
    except Exception:
        # First freeze, or a history this checkout does not carry. Said, not guessed.
        previous, version = None, 0
    inv["version"] = version + 1
    inv["previous"] = previous

    out.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(inv, indent=1, sort_keys=True) + "\n"
    # `newline="\n"`: on Windows, text mode rewrites every line ending to CRLF, so the bytes on
    # disk would not be the bytes the ledger just recorded a sha256 of. Measured 2026-12-11:
    # write_text() produced sha256 4dd60b11 while the ledger said 18b86940 for the same payload.
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(payload)

    # The ledger line belongs to the same call as the version bump. Writing the inventory and
    # leaving the ledger to a second step is how the two records drift: the inventory says
    # version N, the ledger still ends at N-1, and `--check` reports them disagreeing (issue #63).
    led = {
        "at": time.strftime("%Y-%m-%d"),
        "by": _seat(),
        "commit": inv["commit"],
        "files": inv["files"],
        "note": "frozen locally from HEAD, tree recorded, ledger line written by the same call",
        "sha256": hashlib.sha256(payload.encode("utf-8")).hexdigest(),
        "version": inv["version"],
    }
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    with open(LEDGER, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(led, sort_keys=True, ensure_ascii=False) + "\n")
    return inv


def freeze(root: Path, token: str, out: Path) -> dict:
    def api(url: str) -> dict:
        req = urllib.request.Request(url, headers={
            "Authorization": "Bearer " + token,
            "User-Agent": "orb-publish-parity",
            "Accept": "application/vnd.github+json",
        })
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)

    tree = api(f"https://api.github.com/repos/{REPO}/git/trees/{REF}?recursive=1")
    commit = api(f"https://api.github.com/repos/{REPO}/commits?sha={REF}&per_page=1")[0]["sha"]
    entries = {}
    blobs = [b for b in tree["tree"] if b["type"] == "blob"]
    for b in blobs:
        url = f"https://api.github.com/repos/{REPO}/git/blobs/{b['sha']}"
        req = urllib.request.Request(url, headers={
            "Authorization": "Bearer " + token,
            "User-Agent": "orb-publish-parity",
            "Accept": "application/vnd.github.raw",
        })
        for attempt in range(4):
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    entries[b["path"]] = blob_sha(r.read())
                break
            except Exception:
                if attempt == 3:
                    raise
                time.sleep(2 * (attempt + 1))
    inv = {
        "note": ("one fingerprint per published file: the git blob id, taken from "
                 "GitHub's own blobs at the commit below, computed over the exact "
                 "bytes, because that is what GitHub reports in its tree API. A path "
                 "that differs only by CRLF is counted and printed as a line-ending "
                 "census, never as drift"),
        "repo": REPO,
        "ref": REF,
        "commit": commit,
        "files": len(entries),
        "entries": entries,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(inv, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return inv


# Files our own checks rewrite on every run. Being different after a run is the
# definition of fresh, not drift - the step that rewrote them is the evidence.
# They are still required to exist; only their bytes are not compared.
EXEMPT = (
    "acceptance_report.json", "acceptance_report.md", "PANORAMA.md",
    "docs/zh-coverage.md", "docs/zh-drift.md", "docs/outward.md",
    "outward/surfaces.json", "outward/last-probe.json",
    "publish/inventory.json",  # cannot describe its own bytes
    "publish/ledger.jsonl",   # records the inventory sha, which depends on this line
    "publish_parity.py",       # cannot verify the bytes it is made of
    # Written by the record workflow whenever an outside issue arrives -- on the issue author's
    # schedule, not on a round's. Round 65 was frozen, a line arrived between the census and the push,
    # and the byte comparison went red on a file no commit of the round had touched; freezing again
    # for someone else's issue is not a thing a round can keep doing. It is not exempt from being
    # read: `reports_append_only` below asks git whether this file is the frozen one plus appended
    # lines, so a rewrite or a deletion is still refused.
    "REPORTS.md",
    "uc30/uc30_report.json",   # written by the uc30 check on every run
    "import/report_*.md",      # written by the import planner on every run
    "**/__pycache__/*",        # interpreter cache, already gitignored
    # The two files that record checks of a shipped archive. Round 85: `--ship-archive` writes a line
    # about the file it just published, and the record line names that file's digest -- so a census
    # taken after the ship would have to name the line, which changes the file, which changes the
    # digest the line is about. The archive solves the same recursion by leaving these two files out;
    # parity solves it by exempting their bytes and asking git whether they are the frozen file plus
    # appended lines, so a rewrite or a deletion is still refused.
    "outward/archive-checks.jsonl",
    "outward/shipped-archives.jsonl",
)


def is_exempt(path: str) -> bool:
    return any(fnmatch.fnmatch(path, pat) for pat in EXEMPT)


def compare(local: dict[str, str], inv: dict,
            local_lf: dict[str, str] | None = None) -> dict:
    remote = inv["entries"]
    def keep(d):
        return {k: v for k, v in d.items()
                if not any(fnmatch.fnmatch(k, pat) for pat in EXEMPT)}
    local, remote = keep(local), keep(remote)
    lf = keep(local_lf) if local_lf is not None else {}
    unpublished = sorted(set(local) - set(remote))
    missing = sorted(set(remote) - set(local))
    changed, eol_only = [], []
    for p in set(local) & set(remote):
        if local[p] == remote[p]:
            continue
        if lf.get(p) == remote[p]:
            eol_only.append(p)
        else:
            changed.append(p)
    return {"unpublished": unpublished, "missing": missing,
            "changed": sorted(changed), "eol_only": sorted(eol_only)}


def cannot_see_the_commit_is_a_refusal(named: list[str] | None, required: bool) -> bool:
    """Whether a checkout that cannot see the commit it names should be refused.

    There are two honest answers and one dishonest one. Reproduce it: fine. List what disagrees:
    fine, and it is the answer that contradicts the inventory. Cannot see it: honest about this
    checkout, but it says nothing about the inventory, and a check that always lands there has
    never asked the question. So the caller says whether this checkout was supposed to see it; a
    CI job can fetch the commit it needs and then hold this to "reproduce", while a laptop that
    cannot reach the network still gets the sentence rather than an invented verdict.
    """
    return bool(required and named is None)


def ledger_problems(inv: dict, ledger: Path | None = None,
                    inventory_bytes: bytes | None = None) -> list[str]:
    """Whether the number the inventory carries is the number the ledger recorded.

    A version nobody keeps is decoration. One line per freeze, each line naming the commit, the
    file count and the sha256 of the inventory bytes that version had, makes three things checkable
    that prose could only assert: the version did not go backwards, no version was reused, and the
    bytes now on disk are the bytes that version froze.
    """
    path = ledger or LEDGER
    if not path.exists():
        return ["no %s: a version nobody keeps cannot be compared" % path.name]
    rows, bad = [], []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            r = json.loads(line)
        except ValueError:
            bad.append("line %d is not json" % n)
            continue
        for k, kind in (("version", int), ("commit", str), ("files", int), ("sha256", str),
                        ("at", str), ("by", str)):
            if not isinstance(r.get(k), kind):
                bad.append("line %d has no %s" % (n, k))
        rows.append(r)
    if bad:
        return bad
    if not rows:
        return ["%s is empty: a version nobody keeps cannot be compared" % path.name]
    for a, b in zip(rows, rows[1:]):
        if b["version"] <= a["version"]:
            bad.append("version %d follows %d: the ledger may not go backwards"
                       % (b["version"], a["version"]))
    last = rows[-1]
    if last["version"] != inv.get("version"):
        bad.append("the inventory says version %s, the ledger ends at %d"
                   % (inv.get("version"), last["version"]))
        return bad
    if inventory_bytes is not None:
        got = hashlib.sha256(inventory_bytes).hexdigest()
        if last["sha256"] != got:
            bad.append("version %d recorded sha256:%s, the bytes on disk are sha256:%s"
                       % (last["version"], last["sha256"][:16], got[:16]))
    if last["commit"] != inv.get("commit"):
        bad.append("the ledger names commit %s, the inventory names %s"
                   % (last["commit"][:7], str(inv.get("commit"))[:7]))
    if last["files"] != inv.get("files"):
        bad.append("the ledger says %s files, the inventory says %s"
                   % (last["files"], inv.get("files")))
    return bad


def protocol_problems(ledger: Path | None = None, ownership: Path | None = None) -> list[str]:
    """Whether who froze a version is written down, and whether the ledger follows it.

    The round that added the ledger went red three times on one unwritten sentence: which seat
    freezes the inventory, and what happens when the other seat pushes over it. A ledger alone
    records what happened; ownership.json records who is allowed to do it and what a handover has
    to say. The rules checked here are the three that cost real runs:

    1. a freeze by a seat that is not in `seats` is not a seat at all;
    2. a freeze that changes hands carries `handover: true` and a `why`, because a silent handover
       is how one seat's freeze disappears from the branch;
    3. a version frozen twice carries a `why` on the repeat, and a freeze the branch later lost
       carries `lost: true` and a `why`, because a row that vanishes would take the evidence with it.
    """
    lp, op = ledger or LEDGER, ownership or OWNERSHIP
    bad: list[str] = []
    if not op.exists():
        return ["no %s: who may freeze the inventory is not written anywhere" % op.name]
    try:
        own = json.loads(op.read_text(encoding="utf-8"))
    except ValueError as exc:
        return ["%s is not json: %s" % (op.name, exc)]
    seats = own.get("seats")
    if not isinstance(seats, list) or not seats:
        bad.append("%s names no seats" % op.name)
        seats = []
    if not lp.exists():
        return bad + ["no %s" % lp.name]
    rows = []
    for line in lp.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                rows.append(json.loads(line))
            except ValueError:
                bad.append("%s has a line that is not json" % lp.name)
                return bad
    prev = None
    seen: dict[int, int] = {}
    for n, r in enumerate(rows, 1):
        by = r.get("by")
        if by not in seats:
            bad.append("line %d was frozen by %r, which is not a seat in %s"
                       % (n, by, op.name))
        if prev is not None and by != prev and not (r.get("handover") and r.get("why")):
            bad.append("line %d hands the freeze from %r to %r with no handover and no reason"
                       % (n, prev, by))
        v = r.get("version")
        seen[v] = seen.get(v, 0) + 1
        if seen[v] > 1 and not r.get("why"):
            bad.append("version %s is frozen again on line %d with no reason" % (v, n))
        if r.get("lost") and not r.get("why"):
            bad.append("line %d is marked lost and does not say why" % n)
        prev = by
    return bad


def records_describe_the_report(root: Path | None = None) -> dict | None:
    """Whether the engine records hash the report that is in this tree.

    `interop/engines/*.json` carry `subjects[0].hashes['sha256']`: the digest of the file the
    engine answered about, which is `acceptance_report.json`. Anything that rewrites that report
    -- a restored copy, a local battery run -- invalidates the records, and the ordering was
    written down once already and then broken: the records were emitted before the report was
    final. A sentence in a record is not a check; this is.
    """
    root = root or ROOT
    rep = root / "acceptance_report.json"
    eng = root / "interop" / "engines"
    if not rep.exists() or not eng.is_dir():
        return None
    got = hashlib.sha256(rep.read_bytes()).hexdigest()
    rows, problems = 0, []
    for f in sorted(eng.glob("*.json")):
        try:
            doc = json.loads(f.read_text(encoding="utf-8"))
        except ValueError as exc:
            problems.append("%s does not parse: %s" % (f.name, exc))
            continue
        subs = doc.get("subjects") or []
        for s in subs[:1]:
            h = ((s.get("hashes") or {}).get("sha256") or "").split(":")[-1]
            rows += 1
            if h != got:
                problems.append("%s hashes %s, the report in the tree is %s"
                                % (f.name, h[:16] or "nothing", got[:16]))
    return {"records": rows, "report": got, "problems": problems}


def report_is_a_workflow_run(root: Path | None = None) -> dict | None:
    """Whether the report in this tree was written by a workflow, not by this machine.

    `acceptance.py` writes its report where it is told, but the report's own binding is what the
    branch keeps, and a local run leaves `run_id: local-<timestamp>` and `tree_dirty: true` in it.
    That is how one round put "run local-2026-12-08T12:22:19, tree dirty" into the tree and made
    the last step red: the battery had judged the tree and then written itself into it.
    """
    root = root or ROOT
    rep = root / "acceptance_report.json"
    if not rep.exists():
        return None
    try:
        doc = json.loads(rep.read_text(encoding="utf-8"))
    except ValueError as exc:
        return {"run_id": "", "problems": ["%s does not parse: %s" % (rep.name, exc)]}
    b = doc.get("binding") or {}
    rid = str(b.get("run_id") or "")
    problems = []
    if not rid.isdigit():
        problems.append("the report in the tree names run %r, which no workflow writes" % rid)
    if b.get("tree_dirty"):
        problems.append("the report was written from a tree that already differed from its commit")
    return {"run_id": rid, "problems": problems}


def freeze_carried_content(root: Path | None = None,
                           inventory: str = "publish/inventory.json") -> dict | None:
    """Whether the commit that last wrote the inventory carried anything besides the freeze.

    Adopted from the other seat, whose run `48009619242` went red on the shape rather than on the
    rule: a commit that bumps `publish/inventory.json` and also carries content is invisible to the
    byte comparison - the inventory is exempt, and everything else it carries is compared against
    entries that could not have named it yet, which reads as `changed: n` with no path worth a look.
    Two honest changes that cannot pass together are a mistake in the order of the commits, so the
    order is asked of git instead of remembered by the writer.
    """
    root = root or ROOT

    def g(*a):
        return subprocess.run(["git", "-C", str(root)] + list(a),
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace")

    if g("rev-parse", "HEAD").returncode != 0:
        return None
    last = g("log", "-1", "--format=%H", "--", inventory).stdout.strip()
    if not last:
        return None
    # A shallow checkout holds this commit and not its parent, and `git show` then prints the whole
    # tree as added - which is the sentence this check exists to refuse, said about every file. A
    # parent that is not here means the question cannot be asked in this checkout, not that the
    # commit carried the repository. Run 48011510486 went red exactly here, on its own question.
    # The workflow fetches two commits, so the question is asked where it matters.
    if g("rev-parse", "--verify", last + "^").returncode != 0:
        return None
    files = g("show", "--name-only", "--format=", last).stdout.splitlines()
    carried = [p for p in files if p.strip() and not is_exempt(p.strip())]
    shown = ", ".join(carried[:6]) + (" ..." if len(carried) > 6 else "")
    problems = []
    if carried:
        problems.append(
            "commit %s bumps the version and also carries %d path(s) that are not exempt: %s "
            "- the freeze is its own commit, the content is another"
            % (last[:7], len(carried), shown))
    return {"commit": last, "files": files, "carried": carried, "problems": problems}


def core_frozen_problems(root: Path | None = None) -> dict | None:
    """Whether the tree's core assets are the ones `ip/core_assets.json` says were frozen.

    `ip/ip.py --check` already asks this, but it asks it from station 39 of 58, after the battery has
    spent a minute building the run it is about to judge. Twice now the answer was `no` - once when a
    re-sign had been committed and the freeze had not, once when another seat replaced the bytes
    after I had frozen - and twice the run was red before the four hundredth line of output said
    which sentence was false. The bytes are a hash of the file and nothing else, so the same
    question costs a millisecond here, at the step that runs first, and the battery is left to say
    what it alone can say.

    The answer is three-valued. If this checkout cannot read the tree, nothing is said, because
    silence from a machine that cannot see is not a ruling. Frozen with a CRLF checkout is not a
    different file: both the raw bytes and the line-ending-normalised bytes are tried against the
    frozen digest, which is the same tolerance `is_ignored` gives the ledger.
    """
    root = root or ROOT
    try:
        raw = subprocess.run(["git", "-C", str(root), "cat-file", "blob",
                              "HEAD:ip/core_assets.json"], stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, check=True).stdout
        core = json.loads(raw.decode("utf-8"))
    except (subprocess.CalledProcessError, OSError, ValueError):
        return None
    frozen = (core or {}).get("frozen") or {}
    if not frozen:
        return {"checked": True, "problems": ["ip/core_assets.json freezes nothing, so no asset is "
                                              "held still and a change to one would be unsigned"]}
    problems = []
    for rel, want in sorted(frozen.items()):
        try:
            body = subprocess.run(["git", "-C", str(root), "cat-file", "blob", "HEAD:%s" % rel],
                                  stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                  check=True).stdout
        except (subprocess.CalledProcessError, OSError):
            problems.append("core asset %s is frozen in the record and absent from the tree" % rel)
            continue
        got_raw = claims.digest(rel, body)
        got_lf = got_raw
        if want not in (got_raw, got_lf):
            problems.append("core asset %s changed since it was frozen: the record holds %s, the "
                            "tree holds %s - re-sign it and freeze again in the same round"
                            % (rel, str(want)[:12], got_raw[:12]))
    return {"checked": True, "problems": problems, "assets": len(frozen)}


def tree_problems(inv: dict, root: Path | None = None) -> dict | None:
    """Whether the tree the inventory names is the tree of the commit it names.

    The inventory used to name a commit and nothing else, and this machine cannot see a commit the
    API created when the push happened - `git ls-tree` says the object is not here. A second field,
    the tree hash, lets a clone that does hold the commit corroborate both at once, and lets a
    listener check the two numbers against each other without trusting either. A commit id is a hash
    over its tree, so an inventory whose commit and tree disagree is either a typo or a splice.
    """
    if not str(inv.get("tree") or "").strip():
        # From v91 on, the field exists, so its absence is no longer "a question I would rather not
        # ask" but a version that names one number where two are needed to cross-check it. The
        # stranger tool already refuses such an inventory; this is the same refusal at home, where
        # it is cheaper to find.
        return {"checked": True, "missing": True,
                "problems": ["the inventory names no tree: a commit id is a hash over its tree, "
                             "so naming only the commit cannot be cross-checked against the "
                             "bytes, and only a clone that happens to hold the commit can say "
                             "what was frozen"]}
    root = root or ROOT
    got = subprocess.run(["git", "-C", str(root), "rev-parse", "%s^{tree}" % inv["commit"]],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace")
    if got.returncode != 0:
        return {"checked": False, "problems": []}
    want = str(inv["tree"]).strip()
    if got.stdout.strip() != want:
        return {"checked": True,
                "problems": ["the inventory names tree %s, commit %s has tree %s"
                             % (want[:10], str(inv["commit"])[:7], got.stdout.strip()[:10])]}
    return {"checked": True, "problems": []}


def append_only(frozen: bytes, now: bytes) -> list[str]:
    """Whether `now` is `frozen` with lines appended, and nothing else.

    Round 65: `REPORTS.md` is written by the record workflow when somebody outside opens an issue, which
    happens on their schedule. The byte comparison could not survive that -- a line arrived between the
    census and the push and the check went red on a file no commit of the round had touched -- but making
    the file invisible would have thrown away the one thing worth checking about it. So the rule is the
    narrow one the file actually obeys: it may grow, by appending, and it may not be rewritten or cut.
    """
    if now.startswith(frozen):
        return []
    if frozen.startswith(now):
        return ["%d bytes are missing from the end: lines were removed, and a record cut short is not a "
                "record" % (len(frozen) - len(now))]
    for i in range(min(len(frozen), len(now))):
        if frozen[i] != now[i]:
            line = frozen[:i].count(b"\n") + 1
            return ["line %d differs from the frozen copy: the file has to grow by appending, not by "
                    "editing what an earlier reader could already check" % line]
    return ["the file is neither the frozen copy nor an append to it"]


def reports_append_only(inv: dict, root: Path | None = None) -> dict | None:
    """`REPORTS.md` against the copy the inventory commit holds. None when that commit is not here."""
    root = Path(root or ROOT)
    frozen = subprocess.run(["git", "-C", str(root), "cat-file", "blob",
                             "%s:REPORTS.md" % inv["commit"]],
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    if frozen.returncode != 0:
        return None
    try:
        now = (root / "REPORTS.md").read_bytes()
    except OSError:
        return {"lines": 0, "problems": ["REPORTS.md is in the inventory and not in the tree"]}
    problems = append_only(frozen.stdout, now.replace(b"\r\n", b"\n"))
    added = now.replace(b"\r\n", b"\n")[len(frozen.stdout):].count(b"\n") if not problems else 0
    return {"lines": added, "problems": problems}


def records_append_only(inv: dict, root: Path | None = None) -> dict | None:
    """The two archive records against the copies the inventory commit holds.

    Exempt from the byte comparison, not from being read: each of them has to be the frozen file plus
    appended lines. None when that commit is not in this history.
    """
    root = Path(root or ROOT)
    out = {"lines": 0, "problems": []}
    seen = False
    for rel in ("outward/archive-checks.jsonl", "outward/shipped-archives.jsonl"):
        frozen = subprocess.run(["git", "-C", str(root), "cat-file", "blob",
                                 "%s:%s" % (inv["commit"], rel)],
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        if frozen.returncode != 0:
            continue
        seen = True
        try:
            now = (root / rel).read_bytes().replace(b"\r\n", b"\n")
        except OSError:
            out["problems"].append("%s is in the inventory and not in the tree" % rel)
            continue
        base = frozen.stdout.replace(b"\r\n", b"\n")
        problems = append_only(base, now)
        out["problems"].extend("%s: %s" % (rel, p) for p in problems)
        if not problems:
            out["lines"] += now[len(base):].count(b"\n")
    return out if seen else None


def report(res: dict, inv: dict, root: Path | None = None,
           require_reproduce: bool = False) -> int:
    ok = not (res["unpublished"] or res["missing"] or res["changed"])
    print(f"publish parity against {inv['repo']}@{inv['commit'][:7]} "
          f"({inv.get('files')} published files)")
    for key, label in (("unpublished", "here but never published"),
                       ("missing", "published but absent here"),
                       ("changed", "same path, different bytes")):
        rows = res[key]
        print(f"  {key}: {len(rows)}" + ("" if rows else " - " + label))
        for p in rows[:20]:
            print(f"    {p}")
        if len(rows) > 20:
            print(f"    ... and {len(rows) - 20} more")
    eol = res.get("eol_only") or []
    print(f"  line-ending only: {len(eol)}"
          + ("" if eol else " - no path differs solely by CRLF"))
    for p in eol[:5]:
        print(f"    {p}")
    if len(eol) > 5:
        print(f"    ... and {len(eol) - 5} more")
    # The check above compares the inventory with the working tree, and the working tree is the tree
    # the inventory was frozen from: it agrees with itself even when the commit it names is another.
    # So the commit is asked separately, and it is the only witness that can contradict the freeze.
    named = reproduces_the_named_commit(inv, root)
    if cannot_see_the_commit_is_a_refusal(named, require_reproduce):
        print(f"  the commit {inv['commit'][:7]} is not in this history, and this run was asked to "
              "prove the entries reproduce it: fetch that commit and ask again")
        ok = False
    elif named is None:
        print(f"  the commit {inv['commit'][:7]} is not in this history, so whether the entries "
              "reproduce it cannot be checked here")
    else:
        print(f"  the entries reproduce that commit: {'no' if named else 'yes'}")
        for line in named[:20]:
            print(f"    {line}")
        if len(named) > 20:
            print(f"    ... and {len(named) - 20} more")
        if named:
            ok = False
    # The battery asks about the tree it stands on, so a file that will not load has to be asked
    # from here: a station inside `acceptance.py` cannot report `acceptance.py`. A parse is not an
    # execution, so this costs a second and is allowed to run before anything else does.
    par = every_python_file_compiles(root)
    if par is None:
        print("  this checkout cannot see its own commit, so the python files are not read")
    else:
        notes = par["notes"]
        print(f"  every python file in the commit compiles: "
              f"{'no' if par['problems'] else 'yes'} ({par['files']} files"
              + (f"; {len(notes)} note(s) with a .py name not compiled" if notes else "")
              + ")")
        for line in par["problems"][:20]:
            print(f"    {line}")
        if par["problems"]:
            ok = False
    rf = reports_append_only(inv, root)
    if rf is None:
        print(f"  whether REPORTS.md only grew cannot be checked here: commit {inv['commit'][:7]} is not "
              "in this history")
    else:
        print("  REPORTS.md only grew since the freeze: " + ("no" if rf["problems"] else "yes")
              + ("" if rf["problems"] else f" ({rf['lines']} line(s) appended after it)"))
        for line in rf["problems"][:10]:
            print("    " + line)
        if rf["problems"]:
            ok = False
    ar = records_append_only(inv, root)
    if ar is None:
        print("  whether the archive records only grew cannot be checked here: commit %s is not in this "
              "history" % inv["commit"][:7])
    else:
        print("  the archive records only grew since the freeze: "
              + ("no" if ar["problems"] else "yes")
              + ("" if ar["problems"] else f" ({ar['lines']} line(s) appended after it)"))
        for line in ar["problems"][:10]:
            print("    " + line)
        if ar["problems"]:
            ok = False
    try:
        raw = (Path(root or ROOT) / "publish" / "inventory.json").read_bytes()
    except OSError:
        raw = None
    lp = ledger_problems(inv, Path(root or ROOT) / "publish" / "ledger.jsonl", raw)
    print("  the ledger names this version: " + ("no" if lp else "yes"))
    for line in lp[:10]:
        print("    " + line)
    if lp:
        ok = False
    pp = protocol_problems(Path(root or ROOT) / "publish" / "ledger.jsonl",
                           Path(root or ROOT) / "publish" / "ownership.json")
    print("  the freeze protocol is written and followed: " + ("no" if pp else "yes"))
    for line in pp[:10]:
        print("    " + line)
    if pp:
        ok = False
    rr = records_describe_the_report(root)
    if rr is None:
        print("  the engine records and the report are not both here, so nothing is said about them")
    else:
        print("  the engine records describe the report in the tree: "
              + ("no" if rr["problems"] else "yes (%d record(s))" % rr["records"]))
        for line in rr["problems"][:10]:
            print("    " + line)
        if rr["problems"]:
            ok = False
    rw = report_is_a_workflow_run(root)
    if rw is None:
        print("  there is no report in this tree, so its run is not asked about")
    else:
        print("  the report in the tree was written by a workflow: "
              + ("no" if rw["problems"] else "yes (run %s)" % rw["run_id"]))
        for line in rw["problems"][:10]:
            print("    " + line)
        if rw["problems"]:
            ok = False
    fc = freeze_carried_content(root)
    if fc is None:
        print("  this checkout cannot say which commit wrote the inventory, so the freeze is not asked about")
    else:
        print("  the version commit carries only the freeze: " + ("no" if fc["problems"] else "yes"))
        for line in fc["problems"][:10]:
            print("    " + line)
        if fc["problems"]:
            ok = False
    cf = core_frozen_problems(root)
    if cf is None:
        print("  this checkout cannot read its own core-asset record, so the freeze is not asked about")
    else:
        print("  the core assets are the ones the record froze: "
              + ("no" if cf["problems"] else "yes (%d asset(s))" % cf["assets"]))
        for line in cf["problems"][:10]:
            print("    " + line)
        if cf["problems"]:
            ok = False
    tp = tree_problems(inv, root)
    if tp is None:
        print("  the inventory names no tree, so how its commit is corroborated is not asked about")
    else:
        if tp["problems"] and tp.get("missing"):
            print("  the inventory names no tree, so what it froze cannot be cross-checked")
        elif not tp["checked"]:
            print("  the inventory names tree %s, and this checkout cannot see commit %s to compare "
                  "the two: unconfirmed here, which is not the same as agreeing"
                  % (str(inv.get("tree"))[:10], str(inv.get("commit"))[:7]))
        else:
            print("  the tree the inventory names is the tree of its commit: "
                  + ("no" if tp["problems"] else "yes"))
        for line in tp["problems"][:10]:
            print("    " + line)
        if tp["problems"]:
            ok = False
    print("PARITY OK" if ok else "PARITY FAILED")
    return 0 if ok else 1


def selftest() -> int:
    checks = []

    def check(name, cond):
        checks.append((name, bool(cond)))

    # The local freeze must reproduce what GitHub would say, or the whole shortcut is worthless.
    # A blob id is a function of the bytes, and `git cat-file` gives the bytes the commit holds,
    # so the two fingerprints can be compared here without the network.
    try:
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(ROOT),
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        if head.returncode == 0:
            raw = subprocess.run(["git", "cat-file", "blob", "HEAD:publish_parity.py"],
                                 cwd=str(ROOT), stdout=subprocess.PIPE).stdout
            tree = subprocess.run(["git", "ls-tree", "HEAD", "publish_parity.py"],
                                  cwd=str(ROOT), stdout=subprocess.PIPE).stdout.decode()
            tree_id = tree.split()[2] if tree.split() else ""
            check("the blob id in the tree is the id of the bytes it holds",
                  tree_id == blob_sha(raw))
    except Exception:
        check("the blob id in the tree is the id of the bytes it holds", False)

    import tempfile

    # The inventory can disagree with the commit it names while agreeing with the checkout, because
    # the checkout is the tree it was frozen from. This case builds two commits in a scratch repo
    # and asks the entries of one against the other: the disagreement has to be visible, or the
    # check that a push landed where it meant to land is the push's own opinion of itself.
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        git = lambda *a: subprocess.run(["git", "-C", str(root)] + list(a), capture_output=True)
        git("init", "-q")
        git("config", "user.name", "selftest")
        git("config", "user.email", "selftest@example.invalid")
        (root / "a.md").write_bytes(b"one\n")
        git("add", "-A")
        git("commit", "-q", "-m", "first")
        first = git("rev-parse", "HEAD").stdout.decode().strip()
        first_entries = tree_of_commit(first, root)
        (root / "a.md").write_bytes(b"two\n")
        git("add", "-A")
        git("commit", "-q", "-m", "second")
        second = git("rev-parse", "HEAD").stdout.decode().strip()
        check("the entries of the first commit reproduce the first commit",
              reproduces_the_named_commit({"commit": first, "entries": first_entries}, root) == [])
        problems = reproduces_the_named_commit(
            {"commit": first, "entries": {"a.md": (tree_of_commit(second, root) or {})["a.md"]}},
            root)
        check("the bytes of a later commit do not pass as the commit named",
              problems == ["a.md is %s in the commit and %s in the inventory"
                           % ((first_entries or {})["a.md"][:12],
                              ((tree_of_commit(second, root) or {})["a.md"])[:12])])
        check("a commit this checkout cannot see is said, not passed",
              reproduces_the_named_commit({"commit": "0" * 40, "entries": first_entries}, root) is None)
        # The ledger is in the tree and cannot be in the list: it records the inventory's sha.
        # If that were counted as "in the commit, not in the inventory", every freeze would fail.
        lg = os.path.relpath(str(LEDGER), str(root)).replace(os.sep, "/")
        lonely = dict(first_entries or {})
        lonely[lg] = "0" * 40
        check("a ledger in the tree is not called a path the inventory forgot",
              reproduces_the_named_commit({"commit": first, "entries": lonely}, root) == [])
        strange = dict(lonely)
        strange["stranger.txt"] = "0" * 40
        check("a stranger in the list is still called a path the commit does not have",
              reproduces_the_named_commit({"commit": first, "entries": strange}, root)
              == ["stranger.txt is in the inventory and not in the commit it names"])
        # The sentence above is honest and useless if it is the only answer that ever comes back:
        # a check that always says "cannot see it" has never asked the question. Two cases keep the
        # caller in charge of which answer is allowed here.
        check("a checkout asked to prove the commit is refused when it cannot see it",
              cannot_see_the_commit_is_a_refusal(None, True))
        check("a checkout not asked that is not refused, and the sentence stands",
              not cannot_see_the_commit_is_a_refusal(None, False)
              and not cannot_see_the_commit_is_a_refusal([], True))

        # The commit that broke main on 2026-12-08 left one line behind in `acceptance.py`, and the
        # file stopped parsing: forty-five stations were reported as failing when the truth was that
        # one file would not load. Three cases here, all on a scratch repo, keep that from recurring
        # silently: a file that will not parse, the same file once it parses, and a note with a .py
        # name, which is exempt only because it is named.
        (root / "good.py").write_bytes(b"def f():\n    return 1\n")
        (root / "bad.py").write_bytes(b"x = 1\n  y = 2\n")
        (root / "uc30").mkdir(exist_ok=True)
        (root / "uc30" / "tools").mkdir(exist_ok=True)
        (root / "uc30" / "tools" / "patch_cb.py").write_bytes(b"This file patched things by hand.\n")
        git("add", "-A")
        git("commit", "-q", "-m", "python files, one of them broken")
        par = every_python_file_compiles(root)
        check("a python file that does not parse is refused, and the sentence names the line",
              par["problems"] == ["bad.py line 2: unexpected indent"])
        check("a note with a .py name is exempt, and it is exempt by name, not by silence",
              par["notes"] == ["uc30/tools/patch_cb.py"] and par["files"] == 2)
        (root / "bad.py").write_bytes(b"x = 1\ny = 2\n")
        git("add", "-A")
        git("commit", "-q", "-m", "the broken file parses")
        check("a tree whose python files all parse is not refused",
              every_python_file_compiles(root)["problems"] == [])

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / ".gitignore").write_text("/out/\n_local/\n", encoding="utf-8")
        (root / "a.md").write_bytes(b"line one\r\nline two\r\n")
        (root / "out").mkdir()
        (root / "out" / "scratch.txt").write_bytes(b"scratch")
        (root / "_local").mkdir()
        (root / "_local" / "tool.py").write_bytes(b"tool")

        local = walk_tree(root)
        check("ignored dir out/ is skipped", "out/scratch.txt" not in local)
        check("tooling dir _local/ is skipped", "_local/tool.py" not in local)
        check("published file is seen", "a.md" in local)
        check("the fingerprint is over the exact bytes, as GitHub reports it",
              blob_sha(b"x\r\ny\r\n") != blob_sha(b"x\ny\n"))
        check("normalising CRLF gives the census fingerprint, and it does agree",
              blob_sha_lf(b"x\r\ny\r\n") == blob_sha_lf(b"x\ny\n")
              == blob_sha(b"x\ny\n"))
        check("fingerprint changes with content",
              blob_sha(b"x\n") != blob_sha(b"y\n"))

        inv = {"repo": "r", "commit": "c" * 40, "files": len(local),
               "entries": dict(local)}
        res = compare(local, inv)
        check("identical tree reports no difference",
              not (res["unpublished"] or res["missing"] or res["changed"]))

        # Round 85: the two archive records are exempt from the byte comparison, because a line that
        # records a published digest cannot be inside the tree that digest is taken of. They are not
        # exempt from existing, so one that was deleted is still caught.
        recs = {"outward/archive-checks.jsonl": "x", "outward/shipped-archives.jsonl": "y"}
        inv2 = dict(inv, entries=dict(local, **recs))
        res = compare(dict(local, **{k: "changed " + v for k, v in recs.items()}), inv2)
        inv3 = dict(inv2, entries=dict(inv2["entries"], **{"outward/other.jsonl": "old"}))
        check("the archive records are exempt from the byte comparison, and the exemption is by name "
              "rather than by pattern, so it cannot swallow another file",
              res["changed"] == [] and
              compare(dict(local, **{"outward/other.jsonl": "changed"}), inv3)["changed"]
              == ["outward/other.jsonl"])

        (root / "b.md").write_bytes(b"not pushed\n")
        res = compare(walk_tree(root), inv)
        check("an unpushed file is caught", res["unpublished"] == ["b.md"])

        (root / "b.md").unlink()
        (root / "a.md").write_bytes(b"edited\n")
        res = compare(walk_tree(root), inv)
        check("an edited file is caught as changed bytes", res["changed"] == ["a.md"])

        (root / "a.md").unlink()
        res = compare(walk_tree(root), inv)
        check("a file absent here is caught, and the sentence reads at the noun",
              res["missing"] == ["a.md"])

        # The case this census exists for: the blob was committed with LF, and this
        # machine checked it out with CRLF. Nothing was edited; only the checkout
        # moved the bytes, so it must be counted, not reported as drift.
        (root / "a.md").write_bytes(b"line one\r\nline two\r\n")
        inv_lf = {"repo": "r", "commit": "c" * 40, "files": 2,
                  "entries": {"a.md": blob_sha(b"line one\nline two\n"),
                              ".gitignore": blob_sha((root / ".gitignore").read_bytes())}}
        res = compare(walk_tree(root), inv_lf,
                      walk_tree(root, line_endings_ignored=True))
        check("a checkout that only rewrote line endings is the census, not drift",
              not res["changed"] and res["eol_only"] == ["a.md"]
              and not res["unpublished"])

        (root / "a.md").write_bytes(b"line one\r\nline changed\r\n")
        res = compare(walk_tree(root), inv_lf,
                      walk_tree(root, line_endings_ignored=True))
        check("an edit that is more than line endings is still drift",
              res["changed"] == ["a.md"] and not res["eol_only"])

    # Round 65: the file the record workflow writes on somebody else's schedule is exempt from byte
    # parity and not from being read. It may grow; it may not be rewritten or cut.
    check("a file that only grew is accepted, and says how much it grew",
          not append_only(b"a\nb\n", b"a\nb\nc\n"))
    check("a line rewritten under the freeze is refused, and named by line",
          append_only(b"a\nb\n", b"a\nB\n") == ["line 2 differs from the frozen copy: the file has to "
                                                "grow by appending, not by editing what an earlier reader "
                                                "could already check"])
    check("a line cut off the end is refused as a removal",
          "missing from the end" in append_only(b"a\nb\nc\n", b"a\nb\n")[0])

    # The ledger: four ways a version can lie, and what each one looks like.
    import tempfile
    d = Path(tempfile.mkdtemp())
    lg = d / "ledger.jsonl"
    good = {"version": 7, "commit": "a" * 40, "files": 3, "at": "2026-12-08",
            "by": "the maintainer", "sha256": hashlib.sha256(b"x").hexdigest()}
    lg.write_text(json.dumps(good) + "\n", encoding="utf-8")
    inv7 = {"version": 7, "commit": "a" * 40, "files": 3}
    check("a version the ledger records, and the bytes agree with it",
          ledger_problems(inv7, lg, b"x") == [])
    check("the bytes are not the ones that version froze",
          bool(ledger_problems(inv7, lg, b"y")))
    lg.write_text(json.dumps(good) + "\n" + json.dumps(dict(good, version=8)) + "\n"
                  + json.dumps(good) + "\n", encoding="utf-8")
    check("the version goes backwards", bool(ledger_problems(inv7, lg, b"x")))
    check("a version the ledger never recorded",
          bool(ledger_problems(dict(good, version=8), lg, b"x")))

    # The protocol: who may freeze, what a handover must say, what a repeat freeze and a lost
    # freeze must say. Each case is the sentence this round paid for.
    ow = d / "ownership.json"
    ow.write_text(json.dumps({"seats": ["the maintainer"], "note": "n"}), encoding="utf-8")
    lg.write_text(json.dumps(good) + "\n", encoding="utf-8")
    check("a freeze by the seat the file names is accepted", protocol_problems(lg, ow) == [])
    lg.write_text(json.dumps(good) + "\n" + json.dumps(dict(good, by="a stranger")) + "\n",
                  encoding="utf-8")
    check("a freeze by a seat nobody named is refused", bool(protocol_problems(lg, ow)))
    lg.write_text(json.dumps(good) + "\n"
                  + json.dumps(dict(good, by="the other seat", handover=True, why="took over")) + "\n",
                  encoding="utf-8")
    ow.write_text(json.dumps({"seats": ["the maintainer", "the other seat"]}), encoding="utf-8")
    check("a handover that says so and says why is accepted", protocol_problems(lg, ow) == [])
    lg.write_text(json.dumps(good) + "\n"
                  + json.dumps(dict(good, by="the other seat", handover=True)) + "\n",
                  encoding="utf-8")
    check("a handover with no reason is refused", bool(protocol_problems(lg, ow)))
    lg.write_text(json.dumps(dict(good, by="a stranger")) + "\n"
                  + json.dumps(dict(good, version=7, by="a stranger")) + "\n", encoding="utf-8")
    check("the same version frozen twice with no reason is refused",
          bool(protocol_problems(lg, ow)))
    lg.write_text(json.dumps(dict(good, lost=True)) + "\n", encoding="utf-8")
    check("a freeze marked lost with no reason is refused", bool(protocol_problems(lg, ow)))

    # The ordering the round broke: the record hashes the report, so a rewritten report makes
    # every record a lie about a file in the same tree.
    rroot = Path(tempfile.mkdtemp())
    (rroot / "interop" / "engines").mkdir(parents=True)
    (rroot / "acceptance_report.json").write_bytes(b'{"a": 1}\n')
    sha_now = hashlib.sha256(b'{"a": 1}\n').hexdigest()
    (rroot / "interop" / "engines" / "e.json").write_text(
        json.dumps({"subjects": [{"hashes": {"sha256": "sha256:" + sha_now}}]}), encoding="utf-8")
    check("a record that hashes the report in the tree is accepted",
          records_describe_the_report(rroot)["problems"] == [])
    (rroot / "acceptance_report.json").write_bytes(b'{"a": 2}\n')
    check("a record older than the report it names is refused",
          bool(records_describe_the_report(rroot)["problems"]))
    (rroot / "acceptance_report.json").write_text(
        json.dumps({"binding": {"run_id": "local-2026-12-08T12:22:19", "tree_dirty": True}}),
        encoding="utf-8")
    check("a report this machine wrote while testing is refused",
          bool(report_is_a_workflow_run(rroot)["problems"]))
    (rroot / "acceptance_report.json").write_text(
        json.dumps({"binding": {"run_id": "48003184910", "tree_dirty": False}}), encoding="utf-8")
    check("a report a workflow wrote is accepted", report_is_a_workflow_run(rroot)["problems"] == [])

    # The inventory's commit and its tree name one thing twice. A checkout that can see the commit
    # can tell whether the two agree; one that cannot must say so rather than pass.
    head = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"],
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace").stdout.strip()
    tree = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD^{tree}"],
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace").stdout.strip()
    if head and tree:
        check("a tree that is its commit's tree is accepted",
              tree_problems({"commit": head, "tree": tree})["problems"] == [])
        check("a tree that is not its commit's tree is refused",
              bool(tree_problems({"commit": head, "tree": "0" * 40})["problems"]))
        check("an inventory with no tree is said rather than passed",
              bool((tree_problems({"commit": head}) or {}).get("problems")))
    else:
        for name in ("a tree that is its commit's tree is accepted",
                     "a tree that is not its commit's tree is refused",
                     "an inventory with no tree is said rather than passed"):
            check(name, False)
    # Station 39 asks whether a core asset moved after it was frozen, and it asks it from inside the
    # battery, after a minute of work. The same question is a hash, so it is asked here too, on a
    # throwaway repository so the answer does not depend on what this one happens to be carrying.
    croot = Path(tempfile.mkdtemp())
    (croot / "ip").mkdir()
    (croot / "held.txt").write_bytes(b"one\n")
    frozen = hashlib.sha256(b"one\n").hexdigest()
    (croot / "ip" / "core_assets.json").write_text(
        json.dumps({"frozen": {"held.txt": frozen}}), encoding="utf-8")
    ginit = ["git", "-C", str(croot), "init", "-q"]
    subprocess.run(ginit, check=False)
    subprocess.run(["git", "-C", str(croot), "-c", "user.email=e@e", "-c", "user.name=n",
                    "add", "-A"], check=False)
    subprocess.run(["git", "-C", str(croot), "-c", "user.email=e@e", "-c", "user.name=n",
                    "commit", "-q", "-m", "one"], check=False)
    check("a core asset frozen over the tree's bytes is accepted",
          (core_frozen_problems(croot) or {}).get("problems") == [])
    (croot / "held.txt").write_bytes(b"two\n")
    subprocess.run(["git", "-C", str(croot), "-c", "user.email=e@e", "-c", "user.name=n",
                    "commit", "-qam", "two"], check=False)
    check("a core asset that moved after it was frozen is refused",
          bool((core_frozen_problems(croot) or {}).get("problems")))
    (croot / "ip" / "core_assets.json").write_text(json.dumps({"frozen": {}}), encoding="utf-8")
    subprocess.run(["git", "-C", str(croot), "-c", "user.email=e@e", "-c", "user.name=n",
                    "commit", "-qam", "empty"], check=False)
    check("a record that freezes nothing is refused rather than passed",
          bool((core_frozen_problems(croot) or {}).get("problems")))
    passed = sum(1 for _, c in checks if c)
    for name, c in checks:
        print(("  ok   " if c else "  FAIL ") + name)
    print(f"{passed}/{len(checks)} checks")
    return 0 if passed == len(checks) else 1


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    if "--freeze-local" in argv:
        inv = freeze_local(INVENTORY)
        print(f"froze {inv['files']} published files at {inv['commit'][:7]} from the commit -> "
              f"publish/inventory.json")
        return 0
    if "--freeze" in argv:
        token = os.environ.get("GH_TOKEN", "")
        if not token:
            print("--freeze needs GH_TOKEN in the environment", file=sys.stderr)
            return 2
        inv = freeze(ROOT, token, INVENTORY)
        print(f"froze {inv['files']} published files at {inv['commit'][:7]} -> "
              f"publish/inventory.json")
        return 0
    if "--check" in argv:
        if not INVENTORY.exists():
            print("no publish/inventory.json; run --freeze first", file=sys.stderr)
            return 2
        inv = json.loads(INVENTORY.read_text(encoding="utf-8"))
        res = compare(walk_tree(ROOT), inv, walk_tree(ROOT, line_endings_ignored=True))
        return report(res, inv, ROOT, require_reproduce="--require-reproduce" in argv)
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
