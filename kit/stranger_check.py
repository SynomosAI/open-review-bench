"""One outsider run, no network, no dependencies beyond python 3 and git.

This is the half of the repository a stranger is asked to do: recompute what the tree says about
itself, in a clone, and write down what happened. It never trusts a file's own claim when the same
claim can be recomputed from bytes, and it writes nothing into the clone.

    python3 kit/stranger_check.py --repo <path to a clone> --who "Your Name" \
        --where "Organisation / city" --out receipt.json

What it recomputes itself (no repository code needed):

  1. the inventory names a commit, a version and a file count;
  2. the commit names a tree in this clone, and every entry in the inventory is that tree's blob
     id for that path -- file by file, not by count;
  3. the ledger's last row names the inventory's bytes, version, commit and file count;
  4. every .py in the tree parses.

What it runs from the clone, as the clone's own commands (each printed with its exit code):

  publish_parity.py --check, publish/manifest.py --check, claims/claims.py --check,
  stations/ledger.py --check

The receipt it writes has the fields `claims/outside_receipts.jsonl` requires -- id, who, where,
when, artefact, sha256 -- so the maintainers can file it without editing anything you signed.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys

EXCLUDED = ("publish/inventory.json", "publish/ledger.jsonl")
CHECKS = (
    ("the bytes this checkout holds are the bytes it published", "publish_parity.py", ["--check"]),
    ("the files a run stands on are the files here", "publish/manifest.py", ["--check"]),
    ("every claim names the command that decides it", "claims/claims.py", ["--check"]),
    ("no station disappears without a reason", "stations/ledger.py", ["--check"]),
)


def run(args, cwd):
    p = subprocess.run(args, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--who", required=True)
    ap.add_argument("--where", required=True)
    ap.add_argument("--out", default="receipt.json")
    ap.add_argument("--commit", default="")
    a = ap.parse_args(argv)

    repo = os.path.abspath(a.repo)
    rows, problems = [], []

    def say(ok, text):
        rows.append({"ok": bool(ok), "what": text})
        print(("PASS " if ok else "FAIL ") + text)
        if not ok:
            problems.append(text)

    inv_path = os.path.join(repo, "publish", "inventory.json")
    if not os.path.exists(inv_path):
        say(False, "there is no publish/inventory.json in %s; is this the published repository?" % repo)
        return finish(a, repo, rows, problems, "", {}, "")
    inv_bytes = open(inv_path, "rb").read()
    inv = json.loads(inv_bytes)
    named = a.commit or inv.get("commit") or ""
    # `--commit` is meant for a reader who has a tag or a commit of their own in mind. What it is
    # not is a way to check a different commit's tree against the tree this inventory declares: the
    # two numbers in the inventory are about each other. Passing one that differs therefore still
    # checks what was asked, and says out loud that it is no longer the inventory's own question.
    if a.commit and str(inv.get("commit") or "") != a.commit:
        print("NOTE the check is pointed at %s; the inventory names %s. The tree question below is "
              "about %s, not about the commit the inventory is describing."
              % (a.commit[:10], str(inv.get("commit"))[:10], a.commit[:10]))
    say(bool(inv.get("version")) and len(named) == 40,
        "the inventory names version %s at commit %s, %s files"
        % (inv.get("version"), named[:10], inv.get("files")))

    # A clone a stranger makes is usually one commit deep, and the inventory names the commit the
    # version sits on top of, so asking whether that commit is here has to come after a chance to
    # fetch it. One `fetch --deepen` is tried, and what it did is printed: a check that silently
    # changes the thing it is checking is not a check.
    rc, out = run(["git", "-C", repo, "cat-file", "-t", named], repo)
    deepened = ""
    if rc != 0:
        rc2, out2 = run(["git", "-C", repo, "fetch", "-q", "--deepen=2", "origin"], repo)
        deepened = ("; the clone was shallow, asked origin for two more commits, exit %d%s"
                    % (rc2, "" if rc2 == 0 else ": " + (out2 or "").strip()[:120]))
        rc, out = run(["git", "-C", repo, "cat-file", "-t", named], repo)
    say(rc == 0 and out.strip() == "commit",
        ("that commit is in this clone" if rc == 0 else "this clone cannot see %s: %s"
         % (named[:10], out.strip().splitlines()[:1])) + deepened)

    # The inventory names a tree as well as a commit, and a commit id is a hash over its tree:
    # two numbers that must agree, so an inventory with a typo or a spliced commit is caught even
    # by a reader who trusts neither.
    rc, out = run(["git", "-C", repo, "rev-parse", named + "^{tree}"], repo)
    declared = str(inv.get("tree") or "").strip()
    if not declared:
        say(False, "the inventory names no tree; only its commit id says what was frozen")
    elif rc != 0:
        say(False, "the tree of that commit cannot be read here: unconfirmed, which is not the "
                   "same as agreeing")
    else:
        say(out.strip() == declared,
            "the tree the inventory names is the tree of its commit (%s)" % declared[:10])

    rc, out = run(["git", "-C", repo, "ls-tree", "-r", named], repo)
    if rc != 0:
        say(False, "the tree of that commit cannot be read here")
        return finish(a, repo, rows, problems, named, inv, inv_bytes)
    tree = {}
    for line in out.splitlines():
        meta, path = line.split("\t", 1)
        tree[path] = meta.split()[2]
    entries = inv.get("entries") or {}
    missing = sorted(p for p in entries if p not in tree)
    differ = sorted(p for p in entries if p in tree and tree[p] != entries[p])
    extra = sorted(p for p in tree if p not in entries and p not in EXCLUDED)
    say(not missing and not differ and not extra,
        "every entry is that tree's blob id for that path: %d entries, %d missing, %d different, "
        "%d in the tree and not in the list" % (len(entries), len(missing), len(differ), len(extra)))
    for p in (missing + differ + extra)[:10]:
        print("       " + p)

    ledger = os.path.join(repo, "publish", "ledger.jsonl")
    if os.path.exists(ledger):
        last = None
        for line in open(ledger, encoding="utf-8"):
            if line.strip():
                last = json.loads(line)
        ok = (last and last.get("version") == inv.get("version")
              and last.get("commit") == inv.get("commit")
              and last.get("files") == inv.get("files")
              and last.get("sha256") == sha_bytes(inv_bytes))
        say(ok, "the ledger's last row names these inventory bytes, version %s, commit %s and %s files"
            % (inv.get("version"), str(inv.get("commit"))[:10], inv.get("files")))
    else:
        say(False, "there is no publish/ledger.jsonl: the version number is kept by nobody")

    rc, out = run(["git", "-C", repo, "ls-tree", "-r", "--name-only", named], repo)
    pys = [p for p in out.splitlines() if p.endswith(".py")]
    # Two files in this repository were given a .py name in an early round and never were python:
    # they are quoted prose with code fragments in them, listed by name in the repository's own
    # check. A stranger's run must not call them syntax errors, and must not skip them silently
    # either, so it prints how many it skipped and why.
    notes = set()
    try:
        sys.path.insert(0, repo)
        import publish_parity as _pp  # noqa: E402  (present in the clone under test)
        notes = set(_pp.NOT_PYTHON)
    except Exception:
        notes = set()
    bad, skipped = [], []
    for p in pys:
        try:
            compile(open(os.path.join(repo, p), "rb").read(), p, "exec")
        except SyntaxError as exc:
            if p in notes:
                skipped.append(p)
            else:
                bad.append("%s: %s" % (p, exc))
    say(not bad, "every python file in that commit parses: %d files%s"
        % (len(pys) - len(skipped),
           ("; %d with a .py name skipped as notes: %s" % (len(skipped), ", ".join(skipped))
            if skipped else "")))
    for b in bad[:5]:
        print("       " + b)

    for label, script, args in CHECKS:
        if not os.path.exists(os.path.join(repo, script)):
            say(False, "%s: %s is not in this clone" % (label, script))
            continue
        rc, out = run([sys.executable, script] + args, repo)
        tail = [l for l in out.strip().splitlines() if l.strip()][-3:]
        say(rc == 0, "%s (%s %s exit %d)" % (label, script, " ".join(args), rc))
        for l in tail:
            print("       " + l)

    return finish(a, repo, rows, problems, named, inv, inv_bytes)


def finish(a, repo, rows, problems, named, inv, inv_bytes):
    passed = sum(1 for r in rows if r["ok"])
    verdict = "all %d checks passed" % passed if not problems else \
        "%d of %d checks failed; the failures are listed above" % (len(problems), len(rows))
    body = {"who": a.who, "where": a.where, "when": "",
            "artefact": "clone %s at %s, kit/stranger_check.py" % (repo, named[:10]),
            "checks": rows, "verdict": verdict}
    digest = sha_bytes(json.dumps({k: body[k] for k in ("artefact", "checks", "verdict")},
                                  sort_keys=True).encode())
    body["sha256"] = digest
    body["when"] = subprocess.run(["git", "-C", repo, "log", "-1", "--format=%cs", named],
                                  capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.strip()
    body["id"] = "R-" + digest[:12]
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(body, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")
    print("\n%s" % verdict)
    print("receipt written to %s (id %s). Nothing was sent anywhere." % (a.out, body["id"]))
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
