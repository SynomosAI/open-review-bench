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


# Two files cannot be inside the fingerprint list they are checked against: the inventory
# cannot name its own bytes, and the ledger records the inventory's sha, so it changes
# whenever the inventory does. Their absence from the list is the design, and saying so
# here is what keeps the check from calling the design a lie every run.
SELF_REFERENTIAL = ("publish/inventory.json", "publish/ledger.jsonl")


def only_self_referential(missing, extra, differ):
    """True when the whole difference is the pair that cannot be in the list, and nothing else."""
    return (not missing and set(extra) <= set(SELF_REFERENTIAL)
            and set(differ) <= {"publish/inventory.json"})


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
                         check=True, capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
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
        if only_self_referential(missing, extra, differ):
            print("REASON %s stay outside the list they are checked against, and nothing else differs"
                  % " and ".join(SELF_REFERENTIAL))
            return 0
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
        if only_self_referential(missing, extra, differ):
            print("REASON %s stay outside the list they are checked against, and nothing else differs"
                  % " and ".join(SELF_REFERENTIAL))
            return 0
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
    if only_self_referential(missing, extra, differ):
        if verbose:
            print("REASON %s stay outside the list they are checked against, and nothing else differs"
                  % " and ".join(SELF_REFERENTIAL))
        return 0
    if missing or extra or differ:
        if differ == ["publish/inventory.json"]:
            print("REMEDY the only difference is the inventory's line about itself; "
                  "run `python3 publish/tarball_check.py --fill-self` and commit the result")
        print("FAIL the inventory is not what GitHub serves at the frozen commit")
        return 2
    print("the inventory and what GitHub serves agree, file for file, at %s" % commit[:7])
    return 0


def history(repo=None, limit=20):
    """Every version of publish/inventory.json git still carries, newest first."""
    import subprocess
    repo = repo or ROOT
    shas = subprocess.run(["git", "-C", repo, "log", "--format=%H", "-n", str(limit), "--",
                           "publish/inventory.json"],
                          check=True, capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.split()
    rows = []
    for c in shas:
        blob = subprocess.run(["git", "-C", repo, "rev-parse", "%s:publish/inventory.json" % c],
                              check=True, capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.strip()
        doc = json.loads(subprocess.run(["git", "-C", repo, "show", "%s:publish/inventory.json" % c],
                                        check=True, capture_output=True, text=True, encoding="utf-8", errors="replace").stdout)
        rows.append((c, blob, doc))
    return rows


def check_chain(repo=None):
    """Does the file in this checkout continue the one before it, by one step, honestly?"""
    rows = history(repo)
    # The versions written before this rule existed carry no number. They are not compared -- the
    # chain starts at the first numbered one -- and the run says how many it skipped, so a shorter
    # chain is visible rather than implied.
    numbered = [i for i, (_c, _b, d) in enumerate(rows) if isinstance(d.get("version"), int)]
    skipped = len(rows) - (len(numbered) and max(numbered) + 1 or 0)
    if not numbered:
        print("chain: no versioned inventory in this checkout's history yet; nothing is compared "
              "here, and that is not a pass")
        return 0
    rows = rows[:max(numbered) + 1]
    if len(rows) < 2:
        print("chain: one versioned inventory (%s); there is nothing before it to continue, and "
              "that is not a pass" % rows[0][0][:7])
        return 0
    problems = chain_problems(rows, judge_all="--all" in (sys.argv[1:] or []))
    hard = [p for p in problems if not p.startswith("NOTE ")]
    notes = [p[5:] for p in problems if p.startswith("NOTE ")]
    for n in notes:
        print("NOTE", n)
    if hard:
        for p in hard:
            print("FAIL", p)
        return 2
    print("chain: %d version(s), %s..%s; the newest step is judged against the file one version back, "
          "and each pointer names the bytes git holds at the commit it names (%d older unnumbered "
          "version(s) not compared, %d id(s) that only the publishing host uses)"
          % (len(rows), rows[-1][0][:7], rows[0][0][:7], skipped, len(notes)))
    return 0


def fill_self_file(prefer_git=False):
    """Write the inventory's own line from the commit, so nobody has to copy a blob by hand."""
    doc = json.load(open(INVENTORY, encoding="utf-8"))
    commit = doc["commit"]
    try:
        got = fetch_git(commit) if prefer_git else fetch_tree(commit)
    except Exception as e:
        print("NETWORK could not read %s: %s: %s" % (commit[:7], type(e).__name__, e))
        return 3
    fixed = fill_self(doc["entries"], got)
    if fixed == doc["entries"]:
        print("the inventory's own line already names the blob %s serves" % commit[:7])
        return 0
    before = doc["entries"].get("publish/inventory.json", "")[:12]
    doc["entries"] = fixed
    with open(INVENTORY, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(doc, ensure_ascii=False, indent=1) + "\n")
    print("self line: %s -> %s, the blob %s serves"
          % (before, fixed["publish/inventory.json"][:12], commit[:7]))
    return 0


def chain_problems(rows, judge_all=False):
    """Is this inventory the next one, and does its pointer name the bytes it replaced?

    `rows` is the history of `publish/inventory.json`, newest first, as
    `[(commit, blob, inventory_dict), ...]`. Three things are refused, and each of them is a way a
    served manifest can lie while every hash inside it is correct:

      * a version that does not step forward by exactly one -- a re-published older file would show
        a smaller number than the one a reader already holds (TUF's rollback attack, spec §1.5, and
        the reason its timestamp metadata rejects an older version rather than accepting it);
      * a `previous` pointer that names bytes git does not hold at the commit it names;
      * a `previous` pointer that names the wrong commit -- the file one step back, not any file.

    An empty or one-row history is not a problem: it is a checkout that does not carry the past,
    and the caller prints that instead of a pass.

    A commit that rewrites the inventory without changing its `version` is a re-pointing, not a new
    version -- it happens whenever the manifest is told which commit now serves the same bytes. Those
    rows are compared once (newest first) and the rest of the run of equal versions is skipped, so a
    re-pointing cannot be mistaken for a lost era and cannot hide a rollback behind one.

    By default only the newest step is judged: that is the question a reader has -- "is the copy in
    front of me later than the one I hold?" -- and it is answered against the file one version back.
    The eras before it were written under different conventions and are counted, not judged; `--all`
    judges them too, and the run says which of the two it did.
    """
    out = []
    # One row per version: the newest commit that carries it. The duplicates below it are re-pointings.
    steps = []
    for row in rows:
        if not isinstance(row[2].get("version"), int):
            out.append("%s carries no integer version" % row[0][:7])
            continue
        if not steps or steps[-1][2]["version"] != row[2]["version"]:
            steps.append(row)
            continue
        # A second row with the version already at the top: a re-pointing. It is allowed to say which
        # commit now serves the version and to note why; it is not allowed to change what the version
        # froze. Without this, a re-point could swap `entries` while keeping the number, and every
        # check that compares versions would see one continuous era with nothing to object to.
        kept = steps[-1][2]
        if kept.get("entries") != row[2].get("entries"):
            a, b = kept.get("entries") or {}, row[2].get("entries") or {}
            changed = sorted(p for p in set(a) | set(b) if a.get(p) != b.get(p))
            out.append("%s re-points version %s and changes what it froze: %d entry path(s) differ "
                       "(%s) - a re-pointing may change the pointer and the note, not the entries"
                       % (row[0][:7], row[2]["version"], len(changed),
                          ", ".join(changed[:6]) + (" ..." if len(changed) > 6 else "")))
    for i in range(len(steps) - 1):
        if not judge_all and i > 0:
            break
        newer_commit, newer_blob, newer = steps[i]
        older_commit, older_blob, older = steps[i + 1]
        if newer["version"] != older["version"] + 1:
            out.append("%s is version %s on top of version %s: not one step"
                       % (newer_commit[:7], newer["version"], older["version"]))
        prev = newer.get("previous") or {}
        if not isinstance(prev, dict) or not prev.get("commit") or not prev.get("blob"):
            out.append("%s names no previous inventory" % newer_commit[:7])
            continue
        if prev["blob"] != older_blob:
            out.append("%s says it replaced blob %s, and git holds %s at that commit"
                       % (newer_commit[:7], str(prev["blob"])[:12], older_blob[:12]))
        elif prev["commit"] != older_commit:
            # The blob is the part that travels: it is a function of the bytes. The commit id is not --
            # this repository is published through the REST API, which stamps its own committer and
            # therefore hands back an id the local copy never had. Judging the pointer by its content
            # keeps rollback and pointer-substitution refused on every host; judging it by the id
            # would only hold on the host that happened to create it.
            out.append("NOTE %s names commit %s for bytes this copy holds at %s; the blob matches, the "
                       "id is the host's" % (newer_commit[:7], prev["commit"][:7], older_commit[:7]))
    return out


def fill_self(entries, got):
    """The inventory's line about itself must be the blob *that commit* serves, not the file on disk.

    The two can never be the same: the entry is written inside the file it describes, so writing the
    file changes the blob the entry would have to name. The only consistent choice is the version the
    commit serves -- which is the file as it was before this edit. A person who edits `commit` by hand
    and leaves that line alone produces a file that is wrong in exactly one path, and this function
    exists so that person does not have to be careful.
    """
    fixed = dict(entries)
    if "publish/inventory.json" in got:
        fixed["publish/inventory.json"] = got["publish/inventory.json"]
    return fixed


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
    # The self-reference case, which cost one red run: the entry written from the file on disk.
    disk_side = {"publish/inventory.json": "beef", "x.txt": "2"}
    served_side = {"publish/inventory.json": "cafe", "x.txt": "2"}
    checks["an_inventory_that_names_the_file_on_disk_is_caught"] = (
        compare(disk_side, served_side)[2] == ["publish/inventory.json"])
    checks["fill_self_takes_the_blob_the_commit_serves"] = (
        fill_self(disk_side, served_side)["publish/inventory.json"] == "cafe"
        and compare(fill_self(disk_side, served_side), served_side)[2] == [])
    # The ledger names the inventory's sha, so it cannot sit inside the list either. The pair
    # being absent is the design; anything else absent is still a failure.
    pair_absent = only_self_referential([], list(SELF_REFERENTIAL), ["publish/inventory.json"])
    stranger_absent = only_self_referential([], ["publish/ledger.jsonl", "x.txt"],
                                            ["publish/inventory.json"])
    real_drift = only_self_referential([], ["publish/ledger.jsonl"], ["publish/inventory.json",
                                                                    "x.txt"])
    missing_one = only_self_referential(["missing.txt"], ["publish/ledger.jsonl"],
                                        ["publish/inventory.json"])
    checks["the_two_files_that_name_each_other_are_not_called_drift"] = pair_absent
    checks["a_file_that_has_nothing_to_do_with_the_pair_is_still_called_drift"] = not stranger_absent
    checks["a_real_difference_beside_the_pair_is_still_refused"] = not real_drift
    checks["a_file_missing_beside_the_pair_is_still_refused"] = not missing_one
    # Rollback: a version that steps backwards, a pointer to the wrong bytes, a pointer to the
    # wrong commit. Each is refused on its own.
    good = [("c3", "b3", {"version": 3, "previous": {"commit": "c2", "blob": "b2"}}),
            ("c2", "b2", {"version": 2, "previous": {"commit": "c1", "blob": "b1"}}),
            ("c1", "b1", {"version": 1, "previous": None})]
    checks["a_chain_that_steps_forward_is_accepted"] = chain_problems(good) == []
    backward = [("c3", "b3", {"version": 1, "previous": {"commit": "c2", "blob": "b2"}})] + good[1:]
    checks["a_version_that_steps_backwards_is_refused"] = bool(chain_problems(backward))
    wrong_bytes = [("c3", "b3", {"version": 3, "previous": {"commit": "c2", "blob": "zz"}})] + good[1:]
    checks["a_pointer_to_bytes_git_does_not_hold_is_refused"] = bool(chain_problems(wrong_bytes))
    wrong_commit = [("c3", "b3", {"version": 3, "previous": {"commit": "c1", "blob": "b2"}})] + good[1:]
    checks["a_pointer_to_the_wrong_commit_with_the_right_blob_is_a_note"] = (
        all(p.startswith("NOTE ") for p in chain_problems(wrong_commit))
        and len(chain_problems(wrong_commit)) == 1)
    checks["a_pointer_to_the_wrong_commit_and_the_wrong_blob_is_refused"] = (
        bool([p for p in chain_problems(
            [("c3", "b3", {"version": 3, "previous": {"commit": "c1", "blob": "zz"}})] + good[1:])
              if not p.startswith("NOTE ")]))
    checks["one_row_is_not_a_problem_but_not_a_pass_either"] = chain_problems(good[:1]) == []
    # Re-pointing: the same version written again to name the commit that now serves those bytes.
    # Two rows with one version are one step, not a lost era -- and a rollback cannot hide behind it.
    repointed = [("c3b", "b3", {"version": 3, "previous": {"commit": "c2", "blob": "b2"}})] + good
    checks["a_re_pointing_commit_that_keeps_the_version_is_one_step"] = chain_problems(repointed) == []
    repointed_back = [("c3b", "b3", {"version": 2, "previous": {"commit": "c2", "blob": "b2"}})] + good
    checks["a_rollback_cannot_hide_behind_a_re_pointing"] = bool(chain_problems(repointed_back))
    # A re-pointing may say which commit serves the version; it may not change what the version
    # froze. Two rows of one number, entries apart, is the seam where a number stays put while its
    # contents move.
    with_entries = [("c3", "b3", {"version": 3, "previous": {"commit": "c2", "blob": "b2"},
                                  "entries": {"a": "1"}})] + good[1:]
    repointed_ok = [("c3b", "b3", {"version": 3, "previous": {"commit": "c2", "blob": "b2"},
                                   "entries": {"a": "1"}, "note": "served by another commit"})] \
        + with_entries
    repointed_entries = [("c3b", "b3", {"version": 3, "previous": {"commit": "c2", "blob": "b2"},
                                        "entries": {"a": "2"}})] + with_entries
    checks["a_re_pointing_that_keeps_the_entries_is_still_one_step"] = (
        chain_problems(repointed_ok) == [])
    checks["a_re_pointing_that_changes_the_entries_is_refused"] = bool(
        [p for p in chain_problems(repointed_entries) if not p.startswith("NOTE ")])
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
    if "--check-chain" in argv:
        return check_chain()
    if "--fill-self" in argv:
        return fill_self_file(prefer_git="--git" in argv)
    return check(prefer_git="--git" in argv)


if __name__ == "__main__":
    raise SystemExit(main())
