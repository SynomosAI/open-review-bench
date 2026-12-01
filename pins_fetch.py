#!/usr/bin/env python3
"""The five pinned theory texts: where they live, and how a stranger gets them back.

`_remote/` is in `.gitignore`, so a fresh clone does not contain the texts that
`acceptance.py` checks the fingerprints of. That used to mean the station printed
SKIP for anyone outside this machine. It no longer has to: `remote-pins.json`
records a public URL and a sha256 for each text, so anybody with network can
reconstruct `_remote/` and check the same fingerprints we check.

    python pins_fetch.py --check    # manifest shape and hash format, no network
    python pins_fetch.py --verify   # compare what is on disk with the manifest
    python pins_fetch.py --fetch    # download, then verify. Writes into _remote/
    python pins_fetch.py --selftest # 7 checks, including manifests that must fail

Exit codes: 0 ok, 2 a file differs or is missing, 3 the manifest itself is wrong.
`--fetch` never overwrites a file whose bytes already match.
"""

import hashlib
import json
import os
import sys
import time
import tempfile
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
MANIFEST = os.path.join(HERE, "remote-pins.json")
BASE = os.path.join(HERE, "_remote")
UA = {"User-Agent": "open-review-bench/1.0 (pins_fetch)"}


def load(path=MANIFEST):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def check_manifest(man):
    """Shape only. This is the part that runs in CI, where there is no _remote/."""
    problems = []
    raw = man.get("raw_base", "")
    if not raw.startswith("https://"):
        problems.append("`raw_base` must be https")
    if not raw.endswith("/"):
        problems.append("`raw_base` must end with a slash")
    if "repo" not in man or not str(man["repo"]).startswith("https://github.com/"):
        problems.append("`repo` must be a github https URL")
    locked = man.get("locked", {})
    if not locked:
        problems.append("`locked` is empty; a manifest with no texts pins nothing")
    sources = man.get("sources", {})
    for name in locked:
        if name not in sources:
            problems.append("`%s`: no path in `sources`, so nobody can fetch it back" % name)
        else:
            use = str(sources[name])
            if use.startswith("/") or ".." in use or "\\" in use:
                problems.append("`%s`: source path must be a plain forward-slash path" % name)
    for name, want in locked.items():
        if "/" in name or "\\" in name or ".." in name:
            problems.append("`%s`: a pinned name must be a plain filename" % name)
        if not isinstance(want, str) or not want.startswith("sha256:"):
            problems.append("`%s`: fingerprint must be a sha256: string" % name)
        elif len(want) != 7 + 64:
            problems.append("`%s`: fingerprint is not 64 hex characters" % name)
    if "read_on" not in man:
        problems.append("no `read_on`: a fingerprint with no date cannot be re-checked later")
    return problems


def digest(path):
    return "sha256:" + hashlib.sha256(open(path, "rb").read()).hexdigest()


def verify(man, base=BASE, quiet=False):
    problems = []
    checked = 0
    for name, want in man.get("locked", {}).items():
        path = os.path.join(base, name)
        if not os.path.exists(path):
            problems.append("%s: missing (run --fetch)" % name)
            continue
        checked += 1
        if digest(path) != want:
            problems.append("%s: differs from the recorded fingerprint" % name)
    if not quiet:
        print("%d of %d pinned texts present and matching" % (checked - len([p for p in problems if "differs" in p]),
                                                             len(man.get("locked", {}))))
        for msg in problems:
            print("FAIL " + msg)
    return (0 if not problems else 2), problems


def fetch(man, base=BASE):
    problems = check_manifest(man)
    if problems:
        for msg in problems:
            print("FAIL " + msg)
        return 3, problems
    os.makedirs(base, exist_ok=True)
    raw = man["raw_base"]
    got, kept, bad = 0, 0, []
    for name, want in man["locked"].items():
        path = os.path.join(base, name)
        if os.path.exists(path) and digest(path) == want:
            kept += 1
            print("keep   %s (bytes already match)" % name)
            continue
        url = raw + man.get("sources", {}).get(name, name)
        # 单次断连不等于文件不存在：raw.githubusercontent 在我们这台机器上时通时不通，
        # 所以给三次机会。指纹仍是唯一的接受条件，重试不会让错的字节过关。
        data, last = None, None
        for attempt in range(3):
            try:
                req = urllib.request.Request(url, headers=UA)
                data = urllib.request.urlopen(req, timeout=60).read()
                break
            except Exception as exc:
                last = exc
                time.sleep(2 + attempt * 2)
        if data is None:
            bad.append("%s: could not download after 3 attempts (%s)" % (name, last))
            continue
        got_sha = "sha256:" + hashlib.sha256(data).hexdigest()
        if got_sha != want:
            bad.append("%s: downloaded bytes do not match the recorded fingerprint" % name)
            continue
        open(path, "wb").write(data)
        got += 1
        print("fetch  %s  %d bytes" % (name, len(data)))
    print("%d downloaded, %d already present, %d refused" % (got, kept, len(bad)))
    for msg in bad:
        print("FAIL " + msg)
    return (0 if not bad else 2), bad


def selftest():
    bad = []
    good = {"repo": "https://github.com/x/y", "raw_base": "https://raw.githubusercontent.com/x/y/main/",
            "read_on": "2026-12-01",
            "locked": {"A.md": "sha256:" + "a" * 64}, "sources": {"A.md": "docs/A.md"}}

    if check_manifest(good):
        bad.append("a well-formed manifest was rejected")

    for label, mutate in [
        ("a non-https raw_base", lambda m: m.update(raw_base="http://x/")),
        ("a raw_base with no trailing slash", lambda m: m.update(raw_base="https://x/main")),
        ("a pinned name with a path", lambda m: m["locked"].update({"../etc/passwd": "sha256:" + "a" * 64})),
        ("a fingerprint that is not sha256", lambda m: m["locked"].update({"A.md": "md5:abc"})),
        ("a fingerprint of the wrong length", lambda m: m["locked"].update({"A.md": "sha256:abc"})),
        ("a manifest with no date", lambda m: m.pop("read_on")),
        ("a text with no source path", lambda m: m["sources"].pop("A.md")),
    ]:
        man = json.loads(json.dumps(good))
        mutate(man)
        if not check_manifest(man):
            bad.append("%s passed" % label)

    tmp = tempfile.mkdtemp()
    man = json.loads(json.dumps(good))
    rc, _ = verify(man, base=tmp, quiet=True)
    if rc != 2:
        bad.append("a missing text was not reported (a missing file must not read as ok)")

    open(os.path.join(tmp, "A.md"), "w", encoding="utf-8").write("x")
    man["locked"]["A.md"] = "sha256:" + hashlib.sha256(b"x").hexdigest()
    rc, _ = verify(man, base=tmp, quiet=True)
    if rc != 0:
        bad.append("a matching text was rejected")

    for msg in bad:
        print("FAIL " + msg)
    print("8 checks %s" % ("passed" if not bad else "failed"))
    return 0 if not bad else 1


def main(argv=None):
    argv = argv or sys.argv[1:]
    if "--selftest" in argv:
        return selftest()
    man = load()
    if "--check" in argv:
        problems = check_manifest(man)
        for msg in problems:
            print("FAIL " + msg)
        print("%d pinned text(s), manifest %s" % (len(man.get("locked", {})), "ok" if not problems else "broken"))
        return 0 if not problems else 3
    if "--verify" in argv:
        return verify(man)[0]
    if "--fetch" in argv:
        return fetch(man)[0]
    print(__doc__)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

