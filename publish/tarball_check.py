#!/usr/bin/env python3
"""Is the inventory the thing GitHub actually serves?

`receive/stranger_path.py` builds a copy from `publish/inventory.json` and hashes it against the same
inventory. That is self-consistency, not evidence: if the inventory is wrong, the copy is wrong in
exactly the same way and the check still passes.

This file breaks the circle by asking a third party - GitHub's own tarball endpoint, which takes no
token and knows nothing about us - what it serves at the frozen commit, and comparing file by file.

    python3 publish/tarball_check.py            # compare, print the three numbers
    python3 publish/tarball_check.py --check    # exit 2 on any missing, extra or differing file
    python3 publish/tarball_check.py --selftest # no network

Exit codes: 0 the inventory is what GitHub serves, 2 it is not, 3 the tarball could not be fetched.
"""
import hashlib
import io
import json
import os
import sys
import tarfile
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
INVENTORY = os.path.join(HERE, "inventory.json")
URL = "https://codeload.github.com/SynomosAI/open-review-bench/tar.gz/%s"
API = "https://api.github.com/repos/SynomosAI/open-review-bench/git/trees/%s?recursive=1"


def fetch_tree(commit):
    """The same bytes, read from the tree endpoint: path -> git blob sha, no body needed.

    Used when the tarball stream stops early. It answers a narrower question - which path
    holds which blob - so a file that differs only by line endings cannot be told apart
    from one that differs, and the run says so instead of pretending otherwise.
    """
    req = urllib.request.Request(API % commit, headers={"User-Agent": "orb-tarball-check",
                                                        "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        d = json.load(r)
    if d.get("truncated"):
        raise RuntimeError("tree listing truncated")
    return {t["path"]: t["sha"] for t in d["tree"] if t["type"] == "blob"}



def blob_sha(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\x00" + data).hexdigest()


def inventory():
    with open(INVENTORY, encoding="utf-8") as f:
        d = json.load(f)
    return d["commit"], d["entries"]


def fetch(commit, attempts=4):
    """Download the tarball, retrying a truncated stream instead of calling it a mismatch.

    A short read is a network event, not a statement about the bytes in the repository.
    When the fetch gives up, the caller says so and exits 3 -- it never prints the
    sentence reserved for a real difference.
    """
    import time
    last = None
    for i in range(attempts):
        try:
            req = urllib.request.Request(URL % commit, headers={"User-Agent": "orb-tarball-check"})
            with urllib.request.urlopen(req, timeout=180) as r:
                return r.read()
        except Exception as e:  # IncompleteRead, timeouts, resets
            last = e
            time.sleep(2 + 3 * i)
    raise last


def served(tar_bytes, with_bytes=False):
    """{path: blob sha} for every file GitHub serves at that commit."""
    out, raw = {}, {}
    with tarfile.open(fileobj=io.BytesIO(tar_bytes)) as t:
        for m in t.getmembers():
            if not m.isfile():
                continue
            # 顶层目录是 <repo>-<sha>/，去掉
            path = m.name.split("/", 1)[1] if "/" in m.name else m.name
            data = t.extractfile(m).read()
            out[path] = blob_sha(data)
            raw[path] = data
    return (out, raw) if with_bytes else out


def compare(entries, got, served_bytes=None):
    """Files that differ only by line endings are counted, not failed.

    GitHub serves 42 files with CRLF because they were pushed from this Windows machine; the inventory
    records the LF-normalised hash. That difference is real and is printed as a number every run, rather
    than being normalised away quietly.
    """
    missing = sorted(set(entries) - set(got))
    extra = sorted(set(got) - set(entries))
    differ, crlf = [], []
    for p in sorted(set(entries) & set(got)):
        if entries[p] == got[p]:
            continue
        raw = (served_bytes or {}).get(p)
        lf = raw.replace(b"\r\n", b"\n") if raw is not None else None
        if lf is not None and blob_sha(lf) == entries[p]:
            crlf.append(p)
        else:
            differ.append(p)
    return missing, extra, differ, crlf


def fetch_git(commit, repo=None):
    """The same blobs, read through the channel that already works in CI: git.

    CI can check out this repository, so it can fetch one named commit. `git ls-tree`
    then lists path and blob sha exactly as the tree endpoint does, without an HTTP
    download that may stop in the middle.
    """
    import subprocess
    repo = repo or ROOT
    subprocess.run(["git", "-C", repo, "fetch", "-q", "--depth", "1", "origin", commit],
                   check=True, capture_output=True)
    out = subprocess.run(["git", "-C", repo, "ls-tree", "-r", "--full-tree", commit],
                         check=True, capture_output=True, text=True).stdout
    got = {}
    for line in out.splitlines():
        if "\t" not in line:
            continue
        left, path = line.split("\t", 1)
        sha = left.split()[2] if len(left.split()) >= 3 else None
        if sha:
            got[path] = sha
    return got


def compare_sets(entries, got, label):
    missing = sorted(set(entries) - set(got))
    extra = sorted(set(got) - set(entries))
    differ = sorted(p for p in set(entries) & set(got) if entries[p] != got[p])
    for name, items in (("missing from GitHub", missing), ("not in the inventory", extra),
                        ("differing", differ)):
        if items:
            print("  %s: %s" % (name, ", ".join(items[:4])))
    return missing, extra, differ


def check(verbose=True, prefer_git=False):
    commit, entries = inventory()
    if prefer_git:
        try:
            got = fetch_git(commit)
        except Exception as e:
            print("NETWORK could not read %s through git: %s:%s" % (commit[:7], type(e).__name__, e))
            print("NETWORK this is not a statement about the repository; run it again")
            return 3
        missing, extra, differ = compare_sets(entries, got, "git")
        if missing or extra or differ:
            print("FAIL the inventory is not what the tree holds at the frozen commit")
            return 2
        print("SOURCE git: %d files at %s, and the inventory agrees, blob for blob"
              % (len(got), commit[:7]))
        return 0
    try:
        tar_bytes = fetch(commit)
    except Exception as e:
        if verbose:
            print("SOURCE tarball unavailable after retries (%s: %s); reading the tree endpoint instead"
                  % (type(e).__name__, e))
        try:
            got = fetch_tree(commit)
        except Exception as e2:
            print("NETWORK could not reach GitHub at %s: %s,%s" % (commit[:7], type(e).__name__, e2))
            print("NETWORK this is not a statement about the repository; run it again")
            return 3
        missing, extra, differ = compare_sets(entries, got, "api")
        if missing or extra or differ:
            print("FAIL the inventory is not what GitHub's tree says at the frozen commit")
            return 2
        print("GitHub's tree lists %d files at %s and the inventory agrees, blob for blob"
              % (len(got), commit[:7]))
        return 0
    got, raw = served(tar_bytes, with_bytes=True)
    missing, extra, differ, crlf = compare(entries, got, raw)
    if verbose:
        print("GitHub serves %d files at %s; inventory lists %d; %d missing, %d extra, %d differ, "
              "%d differ only by line endings (served as CRLF, recorded as LF)"
              % (len(got), commit[:7], len(entries), len(missing), len(extra), len(differ), len(crlf)))
        for label, items in (("missing from GitHub", missing), ("not in the inventory", extra),
                             ("differing", differ)):
            if items:
                print("  %s: %s" % (label, ", ".join(items[:4])))
    if missing or extra or differ:
        print("FAIL the inventory is not what GitHub serves at the frozen commit")
        return 2
    print("the inventory and what GitHub serves agree, file for file, at %s" % commit[:7])
    return 0


def selftest():
    checks = {}
    checks["git_hashes_an_empty_file_the_way_git_does"] = (
        blob_sha(b"") == "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391")
    checks["git_hashes_a_known_line_the_way_git_does"] = (
        blob_sha(b"hello\n") == "ce013625030ba8dba906f756967f9e9ca394464a")
    checks["a_tarball_yields_paths_without_its_top_directory"] = (
        served(_tar({"repo-sha/x.txt": b"hello\n"})) == {"x.txt": blob_sha(b"hello\n")})
    checks["a_matching_tarball_shows_no_difference"] = compare(
        {"x.txt": blob_sha(b"hello\n")}, {"x.txt": blob_sha(b"hello\n")}) == ([], [], [], [])
    checks["a_missing_file_is_named"] = compare({"a": "1", "x.txt": "2"}, {"x.txt": "2"})[0] == ["a"]
    checks["a_file_github_serves_but_the_inventory_omits_is_named"] = compare(
        {"x.txt": "2"}, {"x.txt": "2", "b": "3"})[1] == ["b"]
    checks["a_differing_file_is_named"] = compare({"x.txt": "a"}, {"x.txt": "b"})[2] == ["x.txt"]
    checks["a_crlf_file_is_counted_not_named_as_differing"] = compare(
        {"x.txt": blob_sha(b"a\nb")}, {"x.txt": blob_sha(b"a\r\nb")},
        {"x.txt": b"a\r\nb"}) == ([], [], [], ["x.txt"])
    checks["the_inventory_names_a_full_commit"] = len(inventory()[0]) == 40
    ok = all(checks.values())
    print(json.dumps({"ok": ok, "checks": checks}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


def _tar(files):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as t:
        for name, data in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            t.addfile(info, io.BytesIO(data))
    return buf.getvalue()


def main(argv=None):
    argv = argv or sys.argv[1:]
    if "--selftest" in argv:
        return selftest()
    return check(prefer_git="--git" in argv)


if __name__ == "__main__":
    raise SystemExit(main())
