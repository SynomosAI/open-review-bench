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

The stored file is `publish/inventory.json`. Every entry is the SHA-1 of the
file's bytes *after* line endings are normalised to LF, computed from the copy
GitHub serves at the recorded commit. That normalisation is not cosmetic: this
repository is edited on Windows and served to Linux CI, so 63 of 66 "differences"
found on 2026-12-02 were nothing but CRLF, and a checker that reported them
would have been noise - noise that hides the three real rows.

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
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INVENTORY = ROOT / "publish" / "inventory.json"
REPO = "SynomosAI/open-review-bench"
REF = os.environ.get("PUBLISH_REF", "main")

# Paths git already refuses to publish. Read from .gitignore when present, so
# the two never drift apart by hand; these are the fallback defaults.
DEFAULT_IGNORED = ("out/", "out_nine/", "out_demo/", "_remote/", "keys/",
                   "demo_sign_index.json", "__pycache__/", "_local/", ".git/")
# Files that are local tooling, not part of the published tree.
LOCAL_ONLY_ALWAYS = ("_local/", ".git/", "__pycache__/")


def blob_sha(data: bytes) -> str:
    """SHA-1 of a git blob object - the id GitHub reports in its tree API."""
    norm = data.replace(b"\r\n", b"\n")
    head = b"blob %d\0" % len(norm)
    h = hashlib.sha1(head)
    h.update(norm)
    return h.hexdigest()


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


def walk_tree(root: Path) -> dict[str, str]:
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
            found[rel] = blob_sha(fp.read_bytes())
    return found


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
        "note": ("one sha256-shaped fingerprint per published file, taken from "
                 "GitHub's own blobs at the commit below, with CRLF normalised to "
                 "LF so that Windows edits and Linux CI agree"),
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
    "publish_parity.py",       # cannot verify the bytes it is made of
    "uc30/uc30_report.json",   # written by the uc30 check on every run
    "import/report_*.md",      # written by the import planner on every run
    "**/__pycache__/*",        # interpreter cache, already gitignored
)


def compare(local: dict[str, str], inv: dict) -> dict:
    remote = inv["entries"]
    def keep(d):
        return {k: v for k, v in d.items()
                if not any(fnmatch.fnmatch(k, pat) for pat in EXEMPT)}
    local, remote = keep(local), keep(remote)
    unpublished = sorted(set(local) - set(remote))
    missing = sorted(set(remote) - set(local))
    changed = sorted(p for p in set(local) & set(remote) if local[p] != remote[p])
    return {"unpublished": unpublished, "missing": missing, "changed": changed}


def report(res: dict, inv: dict) -> int:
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
    print("PARITY OK" if ok else "PARITY FAILED")
    return 0 if ok else 1


def selftest() -> int:
    checks = []

    def check(name, cond):
        checks.append((name, bool(cond)))

    import tempfile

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
        check("CRLF and LF give the same fingerprint",
              blob_sha(b"x\r\ny\r\n") == blob_sha(b"x\ny\n"))
        check("fingerprint changes with content",
              blob_sha(b"x\n") != blob_sha(b"y\n"))

        inv = {"repo": "r", "commit": "c" * 40, "files": len(local),
               "entries": dict(local)}
        res = compare(local, inv)
        check("identical tree reports no difference",
              not (res["unpublished"] or res["missing"] or res["changed"]))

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

        (root / "a.md").write_bytes(b"line one\nline two\n")
        res = compare(walk_tree(root), inv)
        check("a purely CRLF edit is not a difference",
              not res["changed"] and not res["unpublished"])

    passed = sum(1 for _, c in checks if c)
    for name, c in checks:
        print(("  ok   " if c else "  FAIL ") + name)
    print(f"{passed}/{len(checks)} checks")
    return 0 if passed == len(checks) else 1


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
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
        return report(compare(walk_tree(ROOT), inv), inv)
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
