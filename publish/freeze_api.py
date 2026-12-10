"""Freeze or verify publish/inventory.json without a git checkout.

`freeze.py` walks the local git objects, so it only works in a clone. That is a
poor fit for the one job the census exists to do: let somebody who is *not* the
maintainer pin the published bytes to a commit and check them, on a machine where
`git clone` may be blocked, rate limited, or simply not installed. GitHub's tree
API returns the same blob ids git would compute, so the census is the same object
ids either way — the difference is only where the bytes are read from.

    python publish/freeze_api.py --repo SynomosAI/open-review-bench --commit <sha>
    python publish/freeze_api.py --repo ... --commit <sha> --verify

`--verify` re-reads the local tree, recomputes each blob id, and compares it with
the published tree at `commit`; it exits non-zero on any difference and writes
nothing. Without `--verify` it writes the inventory (refusing to write over a
mismatch).

Two honest limits:

* the inventory excludes itself (`publish/inventory.json`), because a file cannot
  contain the hash of its own final content;
* a tree API response that is `truncated` is refused rather than frozen, since a
  partial census is exactly the failure this is meant to catch.

Needs a token with public read scope in GH_TOK (or GH_TOKEN).
"""
import argparse, hashlib, json, os, sys, urllib.request

SELF = "publish/inventory.json"


def api(path):
    tok = os.environ.get("GH_TOK") or os.environ.get("GH_TOKEN")
    if not tok:
        sys.exit("set GH_TOK to a token with public read scope")
    req = urllib.request.Request(
        "https://api.github.com" + path,
        headers={"Authorization": "Bearer " + tok,
                 "Accept": "application/vnd.github+json",
                 "User-Agent": "open-review-bench-freeze-api"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode("utf-8"))


def blob_id(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def published_tree(repo, commit):
    tree = api("/repos/%s/git/trees/%s?recursive=1" % (repo, commit))
    if tree.get("truncated"):
        sys.exit("tree truncated for %s; refusing to freeze a partial census" % commit[:12])
    return {n["path"]: n["sha"] for n in tree["tree"]
            if n["type"] == "blob" and n["path"] != SELF}


def local_tree(root):
    out = {}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d != ".git"]
        for fn in filenames:
            p = os.path.join(dirpath, fn)
            rel = os.path.relpath(p, root).replace(os.sep, "/")
            if rel == SELF:
                continue
            with open(p, "rb") as fh:
                out[rel] = blob_id(fh.read())
    return out


def compare(pub, loc):
    same = differ = missing = unpublished = 0
    for path, sha in pub.items():
        if path not in loc:
            missing += 1
            print("MISSING-LOCALLY", path)
        elif loc[path] == sha:
            same += 1
        else:
            differ += 1
            print("DIFFER", path)
    for path in loc:
        if path not in pub:
            unpublished += 1
            print("NOT-PUBLISHED", path)
    return same, differ, missing, unpublished


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--commit", required=True)
    ap.add_argument("--root", default=".")
    ap.add_argument("--verify", action="store_true")
    a = ap.parse_args()

    pub = published_tree(a.repo, a.commit)
    loc = local_tree(a.root)
    same, differ, missing, unpublished = compare(pub, loc)
    print("commit=%s published=%d local=%d same=%d differ=%d missing_locally=%d not_published=%d"
          % (a.commit[:12], len(pub), len(loc), same, differ, missing, unpublished))

    if differ or missing or unpublished:
        sys.exit("CENSUS MISMATCH")
    if a.verify:
        print("CENSUS OK")
        return

    inv = os.path.join(a.root, "publish", "inventory.json")
    old = json.load(open(inv, encoding="utf-8")) if os.path.exists(inv) else {}
    new = {"commit": a.commit, "entries": dict(sorted(pub.items()))}
    if old.get("commit") == a.commit and old.get("entries") == new["entries"]:
        print("inventory already frozen at this commit; unchanged")
        return
    with open(inv, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(new, indent=1) + "\n")
    print("wrote %s (%d entries, commit %s)" % (inv, len(pub), a.commit[:12]))


if __name__ == "__main__":
    main()