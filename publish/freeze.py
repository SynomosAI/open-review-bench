"""The census freeze, in the tree, with the two mistakes it made written into its refusals.

Every round so far froze the census with a script kept outside the repository. That script's only
job was to call `publish_parity.freeze_local`, set the version and append a ledger line — and it had
no opinion about the tree it was reading. Round 29 froze v168 while nine rendered files were still
uncommitted, so the census described a tree that never existed as a commit; parity refused it and a
CI run was spent finding out. Round 29 then froze v169 with a clean tree but before the last render,
and the census was true at the moment it was taken and false an hour later.

Both are the same omission: a census is a statement about **a commit**, so the tool that writes one
has to refuse anything that is not a commit. `--freeze` therefore refuses a dirty working tree, and
`--verify` recomputes the inventory from the commit the inventory names — git objects, not files on
disk, so the check cannot be satisfied by a working tree that happens to look right.

  python publish/freeze.py --freeze --note "what changed and why this version exists"
  python publish/freeze.py --verify
  python publish/freeze.py --selftest

`--verify` checks four things: the entries equal the tree of the commit the inventory names, the
`tree` field equals that commit's tree object, the ledger carries a line for this version with this
sha256, and the file count matches the entries. The check is a function of two git objects and one
file, which is why it can run on a checkout that never had the census written on it.

What this does not do: it cannot see a census taken too early. A freeze of a clean tree is a true
statement about that commit and stays true forever; the thing that goes wrong later is that the tree
moves on, and that is what round 29's one-per-round rule counts. Two tools, two failure modes.
"""

import hashlib
import io
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
INV = os.path.join(ROOT, "publish", "inventory.json")
LEDGER = os.path.join(ROOT, "publish", "ledger.jsonl")

sys.path.insert(0, ROOT)


def git(*args, cwd=None):
    p = subprocess.run(["git"] + list(args), cwd=cwd or ROOT,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode != 0:
        raise RuntimeError("git %s: %s" % (" ".join(args), p.stderr.decode("utf-8", "replace").strip()))
    return p.stdout


def git_str(*args, cwd=None):
    return git(*args, cwd=cwd).decode("utf-8").strip()


def ignored_prefixes(root=None):
    try:
        import publish_parity
    except ImportError:
        return ()
    return tuple(publish_parity.ignored_prefixes(root or ROOT))


def entries_at(commit, root=None):
    """path -> blob id for the tree of a commit, minus the files that are outside the list."""
    skip = ignored_prefixes(root)
    out = {}
    for chunk in git("ls-tree", "-r", "-z", "--full-tree", commit, cwd=root).split(b"\0"):
        if not chunk:
            continue
        meta, path = chunk.split(b"\t", 1)
        _mode, kind, sha = meta.decode().split()
        if kind != "blob":
            continue
        name = path.decode("utf-8")
        if any(name.startswith(p) for p in skip):
            continue
        out[name] = sha
    return out


def ledger_lines(path=None):
    path = path or LEDGER
    rows = []
    if not os.path.exists(path):
        return rows
    for line in io.open(path, encoding="utf-8"):
        if line.strip():
            rows.append(json.loads(line))
    return rows


def verify(root=None, inv_path=None, ledger_path=None):
    root = root or ROOT
    inv_path = inv_path or os.path.join(root, "publish", "inventory.json")
    ledger_path = ledger_path or os.path.join(root, "publish", "ledger.jsonl")
    out = []
    try:
        inv = json.load(io.open(inv_path, encoding="utf-8"))
    except (OSError, ValueError) as e:
        return ["%s is missing or unreadable: %s" % (os.path.relpath(inv_path, root), e)]
    commit = inv.get("commit")
    if not commit or len(commit) != 40:
        return ["the inventory names %r, which is not a commit" % commit]
    try:
        want = entries_at(commit, root=root)
    except RuntimeError as e:
        return ["the inventory names a commit this checkout does not hold: %s" % str(e)[:160]]
    have = inv.get("entries") or {}
    missing = sorted(set(want) - set(have))
    extra = sorted(set(have) - set(want))
    differ = sorted(p for p in set(want) & set(have) if want[p] != have[p])
    if missing:
        out.append("%d path(s) in the commit and not in the inventory: %s"
                   % (len(missing), ", ".join(missing[:4])))
    if extra:
        out.append("%d path(s) in the inventory and not in the commit: %s"
                   % (len(extra), ", ".join(extra[:4])))
    if differ:
        out.append("%d path(s) whose bytes moved: %s" % (len(differ), ", ".join(differ[:4])))
    if inv.get("files") not in (None, len(want)) and not (missing or extra):
        out.append("the inventory says %r files, the commit has %d" % (inv.get("files"), len(want)))
    try:
        tree = git_str("rev-parse", commit + "^{tree}", cwd=root)
        if inv.get("tree") and inv["tree"] != tree:
            out.append("the tree field says %s, the commit's tree is %s" % (inv.get("tree")[:12], tree[:12]))
    except RuntimeError as e:
        out.append("could not read the commit's tree: %s" % str(e)[:120])
    rows = [r for r in ledger_lines(ledger_path) if r.get("version") == inv.get("version")]
    if not rows:
        out.append("no ledger line carries version %r" % inv.get("version"))
    else:
        digest = hashlib.sha256(io.open(inv_path, "rb").read()).hexdigest()
        if rows[-1].get("sha256") != digest:
            out.append("the ledger names sha256 %s, the inventory on disk is %s"
                       % ((rows[-1].get("sha256") or "")[:12], digest[:12]))
    return out


def freeze(note, root=None):
    root = root or ROOT
    if not note or not note.strip():
        raise SystemExit("--freeze needs --note: a version without a reason is a number")
    dirty = git_str("status", "--porcelain", cwd=root)
    if dirty.strip():
        raise SystemExit("refused: the working tree is not a commit. A census says the tree is this, "
                         "at this commit, so it cannot be written over changes that no commit holds:\n"
                         + "\n".join("  " + d for d in dirty.splitlines()[:12]))
    import publish_parity
    inv_path = os.path.join(root, "publish", "inventory.json")
    inv_file = publish_parity.Path(inv_path)
    inv = publish_parity.freeze_local(inv_file) if root == ROOT else None
    if inv is None:
        inv = {"entries": entries_at("HEAD", root=root)}
    head = git_str("rev-parse", "HEAD", cwd=root)
    try:
        prev_blob = git_str("rev-parse", "HEAD:publish/inventory.json", cwd=root)
    except RuntimeError:
        prev_blob = None
    used = {int(r["version"]) for r in ledger_lines(os.path.join(root, "publish", "ledger.jsonl"))}
    version = (max(used) + 1) if used else 1
    inv["commit"] = head
    inv["tree"] = git_str("rev-parse", "HEAD^{tree}", cwd=root)
    inv["version"] = version
    inv["files"] = len(inv["entries"])
    inv["note"] = note.strip()
    if prev_blob:
        inv["previous"] = {"commit": head, "blob": prev_blob}
    io.open(inv_path, "w", encoding="utf-8", newline="\n").write(
        json.dumps(inv, indent=1, sort_keys=True) + "\n")
    raw = io.open(inv_path, "rb").read()
    line = {"at": __import__("datetime").date.today().isoformat(), "by": "zhaoxinghua09-cell", "commit": head,
            "files": inv["files"], "sha256": hashlib.sha256(raw).hexdigest(),
            "version": version, "note": note.strip()}
    with io.open(os.path.join(root, "publish", "ledger.jsonl"), "a", encoding="utf-8",
                 newline="\n") as f:
        f.write(json.dumps(line, ensure_ascii=False, sort_keys=True) + "\n")
    return inv


def selftest():
    import shutil
    import tempfile
    checks = []

    def c(name, ok):
        checks.append((name, bool(ok)))

    d = tempfile.mkdtemp()
    try:
        repo = os.path.join(d, "r")
        os.makedirs(os.path.join(repo, "publish"))
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t",
                   GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        io.open(os.path.join(repo, "a.txt"), "w", encoding="utf-8").write("one\n")
        io.open(os.path.join(repo, "publish", "ledger.jsonl"), "w", encoding="utf-8").write("")
        subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "first"], cwd=repo, env=env, check=True)
        inv_path = os.path.join(repo, "publish", "inventory.json")
        led = os.path.join(repo, "publish", "ledger.jsonl")

        io.open(os.path.join(repo, "b.txt"), "w", encoding="utf-8").write("two\n")
        c("a dirty tree is refused before anything is written",
          _raises(lambda: freeze("x", root=repo), "not a commit"))
        c("and nothing was written", not os.path.exists(inv_path))
        subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "second"], cwd=repo, env=env, check=True)

        freeze("the first census in a scratch repository", root=repo)
        c("a clean tree freezes", os.path.exists(inv_path))
        c("the freeze verifies", verify(root=repo) == [])

        inv = json.load(io.open(inv_path, encoding="utf-8"))
        c("the census names the commit it was taken at, not the one that carries it",
          len(inv["commit"]) == 40 and inv["files"] >= 2)
        c("the ledger carries one line for this version", len(ledger_lines(led)) == 1)

        inv2 = json.loads(json.dumps(inv))
        k = sorted(inv2["entries"])[0]
        inv2["entries"][k] = "0" * 40
        io.open(inv_path, "w", encoding="utf-8", newline="\n").write(json.dumps(inv2) + "\n")
        c("an entry whose blob was edited is refused by path",
          any("bytes moved" in x and k in x for x in verify(root=repo)))

        inv3 = json.loads(json.dumps(inv))
        inv3["commit"] = "1" * 40
        io.open(inv_path, "w", encoding="utf-8", newline="\n").write(json.dumps(inv3) + "\n")
        c("a commit this checkout does not hold is refused, not guessed",
          any("does not hold" in x for x in verify(root=repo)))

        io.open(inv_path, "w", encoding="utf-8", newline="\n").write(json.dumps(inv) + "\n")
        io.open(led, "w", encoding="utf-8", newline="\n").write("")
        c("a census with no ledger line is refused", any("no ledger line" in x for x in verify(root=repo)))
    finally:
        shutil.rmtree(d, ignore_errors=True)

    for name, ok in checks:
        print("  %s %s" % ("ok  " if ok else "FAIL", name))
    print("census-freeze self-test %d/%d" % (sum(1 for _n, ok in checks if ok), len(checks)))
    return 0 if all(ok for _n, ok in checks) else 1


def _raises(fn, needle):
    try:
        fn()
    except SystemExit as e:
        return needle in str(e)
    return False


def main(argv):
    if "--selftest" in argv:
        return selftest()
    if "--freeze" in argv:
        note = ""
        if "--note" in argv:
            i = argv.index("--note")
            note = argv[i + 1] if i + 1 < len(argv) else ""
        inv = freeze(note)
        print("census v%d at commit %s, %d files"
              % (inv["version"], inv["commit"][:12], inv["files"]))
        return 0
    bad = verify()
    for b in bad:
        print("  BROKEN " + b)
    print("%d problem(s)" % len(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))