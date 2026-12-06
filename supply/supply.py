"""What this bench runs on, named, pinned, and checked.

A repository is a claim plus a supply chain. The claim is checked by the stations; the supply chain
was checked by nobody. `requirements.txt` said `cryptography>=42.0` -- any future version, installed
without a digest; one workflow used `actions/checkout@v4`, a tag its owner can move at any time; one
installed a package straight off a git branch. None of that is wrong until the day the thing behind
the ref changes, and then every green run is green about bytes nobody chose.

This reads `supply/dependencies.json` and refuses five shapes:

1. an action or git URL whose ref is not a 40-hex commit -- a tag is a promise someone else can
   rewrite;
2. a Python requirement that is not `name==version` -- a floor is a range, not a pin;
3. an artifact whose digest is not recorded, or recorded and not checked where it is downloaded;
4. a dependency used by a workflow that the inventory does not name;
5. an inventory row that no workflow uses, or that claims a ref the workflow does not use.

    python supply/supply.py --check
    python supply/supply.py --selftest
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
INV = os.path.join(HERE, "dependencies.json")
WF = os.path.join(ROOT, ".github", "workflows")

HEX40 = re.compile(r"^[0-9a-f]{40}$")
USES = re.compile(r"^\s*-?\s*uses:\s*(\S+)(?:\s+#.*)?$")
GITPLUS = re.compile(r"git\+https://[^/\s]+/([^@\s]+)(?:@(\S+))?")
PIP = re.compile(r"\bpip\s+install\b(.*)$")
CURL_OUT = re.compile(r"curl\b[^\n]*?-o\s+(\S+)")
CLONE = re.compile(r"git\s+clone\b[^\n]*?(https://\S+)")
URL = re.compile(r"https://[^\s\"'()]+")
SHA_CHECK = re.compile(r"sha256sum\s+-c")


def workflows():
    if not os.path.isdir(WF):
        return {}
    out = {}
    for name in sorted(os.listdir(WF)):
        if name.endswith((".yml", ".yaml")):
            out[".github/workflows/" + name] = open(os.path.join(WF, name), encoding="utf-8").read()
    return out


def reqs():
    p = os.path.join(ROOT, "requirements.txt")
    rows = []
    if not os.path.exists(p):
        return rows
    for i, line in enumerate(open(p, encoding="utf-8"), 1):
        s = line.split("#")[0].strip()
        if s:
            rows.append((i, s))
    return rows


def problems(inv, wfs=None, req_rows=None):
    wfs = workflows() if wfs is None else wfs
    req_rows = reqs() if req_rows is None else req_rows
    bad = []
    items = inv.get("items") or []
    if not items:
        return ["the inventory names no dependency, which is a claim that this runs on nothing"]

    by_workflow = {}
    for path, text in wfs.items():
        for i, line in enumerate(text.split("\n"), 1):
            m = USES.match(line)
            if m:
                target = m.group(1)
                if target.startswith("./"):
                    continue
                name, _, ref = target.partition("@")
                by_workflow.setdefault(name, []).append((path, i, ref))
                if not HEX40.match(ref or ""):
                    bad.append("%s:%d uses %s@%s -- a ref that is not a 40-hex commit can be moved "
                               "under this file" % (path, i, name, ref or "(none)"))
            for g in GITPLUS.finditer(line):
                name, ref = g.group(1), g.group(2)
                by_workflow.setdefault(name, []).append((path, i, ref))
                if not HEX40.match(ref or ""):
                    bad.append("%s:%d installs %s from a ref that is not a 40-hex commit (%s)"
                               % (path, i, name, ref or "no @"))

    named = {}
    for it in items:
        name = it.get("name") or ""
        for field in ("kind", "used_in", "ref", "ref_kind", "why"):
            if not it.get(field):
                bad.append("%r: no %s" % (name or "?", field))
        why = str(it.get("why") or "")
        if why and len(why.split()) < 8:
            bad.append("%r: the reason is under eight words" % name)
        if it.get("ref_kind") in ("commit",) and not HEX40.match(it.get("ref") or ""):
            bad.append("%r: ref_kind is commit but ref %r is not a 40-hex commit" % (name, it.get("ref")))
        if it.get("kind") == "python":
            want = it.get("ref") or ""
            if not re.match(r"^\d+\.\d+\.\d+", want):
                bad.append("%r: a Python pin must be an exact version, got %r" % (name, want))
            hit = [r for _, r in req_rows if r.split("==")[0].strip() == name]
            if not hit:
                bad.append("%r: named in the inventory but absent from requirements.txt" % name)
            for h in hit:
                if h != "%s==%s" % (name, want):
                    bad.append("requirements.txt says %r; the inventory says %s==%s"
                               % (h, name, want))
        if it.get("kind") == "artifact":
            d = str(it.get("ref") or "")
            if not re.match(r"^sha256:[0-9a-f]{64}$", d):
                bad.append("%r: an artifact pin must be sha256:<64 hex>, got %r" % (name, d))
            else:
                body = wfs.get(it.get("used_in") or "", "")
                if d[7:23] not in body:
                    bad.append("%r: the inventory records a digest the workflow never checks" % name)
                if not SHA_CHECK.search(body):
                    bad.append("%r: %s downloads it and never verifies the download"
                               % (name, it.get("used_in")))
        named[name] = it
        if it.get("kind") == "python":
            if it.get("used_in") != "requirements.txt":
                bad.append("%r: a Python dependency is installed from requirements.txt, not %r"
                           % (name, it.get("used_in")))
        elif it.get("used_in") and it["used_in"] not in wfs:
            bad.append("%r: used_in names %s, which is not a workflow" % (name, it["used_in"]))

    for name, uses in sorted(by_workflow.items()):
        it = named.get(name)
        if not it:
            bad.append("%s is used at %s:%d and appears in no inventory row"
                       % (name, uses[0][0], uses[0][1]))
            continue
        for path, line, ref in uses:
            if ref and ref != it.get("ref"):
                bad.append("%s:%d uses ref %s, the inventory records %s"
                           % (path, line, ref, it.get("ref")))

    # a download or a clone with no row and no stated reason is a byte nobody chose
    artifacts = [it for it in items if it.get("kind") == "artifact"]
    art_urls = [str(it.get("url") or "") for it in artifacts]
    unpinned_urls = [str(r.get("url") or "") for r in (inv.get("known_unpinned") or [])]
    for path, text in wfs.items():
        for i, line in enumerate(text.split("\n"), 1):
            urls = [u for u in URL.findall(line) if "${{" not in u]
            fetched = [u for u in urls if CURL_OUT.search(line) or CLONE.search(line)]
            for u in fetched:
                u = u.rstrip(",)" + "\\" + "'\"")
                if any(u == a or u.startswith(a) for a in art_urls):
                    continue
                if any(u == k or u.startswith(k.rsplit("/", 1)[0] + "/") for k in unpinned_urls):
                    continue
                bad.append("%s:%d fetches %s, which is neither pinned in the inventory nor named "
                           "as known-unpinned with a reason" % (path, i, u))

    for name, it in sorted(named.items()):
        if it.get("kind") in ("action", "git") and name not in by_workflow:
            bad.append("%r is in the inventory and no workflow uses it" % name)

    for row in inv.get("known_unpinned") or []:
        if len(str(row.get("why") or "").split()) < 8:
            bad.append("known-unpinned %r: the reason is under eight words" % row.get("what"))
        if not row.get("closes_when"):
            bad.append("known-unpinned %r: no condition under which this stops being true"
                       % row.get("what"))
    return bad


def selftest():
    base = json.load(open(INV, encoding="utf-8"))
    wfs = workflows()
    checks = []
    checks.append(("the inventory as committed passes", problems(base, wfs) == []))

    import copy

    def mut(fn):
        m = copy.deepcopy(base)
        fn(m)
        return problems(m, wfs) != []

    def tag_ref(m):
        for it in m["items"]:
            if it["kind"] == "action":
                it["ref"] = "v4"

    checks.append(("an action pinned to a tag is refused", mut(tag_ref)))

    def loose_python(m):
        for it in m["items"]:
            if it["kind"] == "python":
                it["ref"] = ">=42.0"

    checks.append(("a Python floor instead of a version is refused", mut(loose_python)))

    def drop_row(m):
        m["items"] = [it for it in m["items"] if it["kind"] != "git"]

    checks.append(("a workflow dependency with no row is refused", mut(drop_row)))

    def phantom(m):
        m["items"].append({"name": "some/action", "kind": "action", "ref": "a" * 40,
                           "ref_kind": "commit", "used_in": ".github/workflows/selftest.yml",
                           "why": "a row that no workflow uses is a ledger of intentions"})

    checks.append(("an inventory row no workflow uses is refused", mut(phantom)))

    def short_why(m):
        m["items"][0]["why"] = "needed"

    checks.append(("a reason under eight words is refused", mut(short_why)))

    def bad_artifact(m):
        m["items"].append({"name": "a downloaded corpus", "kind": "artifact",
                           "used_in": ".github/workflows/integrated-run.yml",
                           "url": "https://example.invalid/corpus.zip",
                           "ref": "sha256:" + "0" * 64, "ref_kind": "digest",
                           "why": "a digest recorded here and never checked where the file is "
                                  "downloaded is a note to ourselves, not a pin"})

    checks.append(("an artifact digest the workflow never checks is refused", mut(bad_artifact)))

    ok = all(v for _, v in checks)
    for n, v in checks:
        print("%s %s" % ("ok  " if v else "FAIL", n))
    return ok


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--inventory", default=INV,
                    help="a different inventory; a station uses this on a copy it has broken, "
                         "because a check that can only pass is not a check")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv or sys.argv[1:])
    if a.selftest:
        return 0 if selftest() else 1
    inv = json.load(open(a.inventory, encoding="utf-8"))
    bad = problems(inv)
    if bad:
        print("FAIL the supply chain (%d problem(s))" % len(bad))
        for m in bad:
            print("  " + m)
        return 1
    items = inv.get("items") or []
    kinds = {}
    for it in items:
        kinds[it["kind"]] = kinds.get(it["kind"], 0) + 1
    print("supply: %d dependenc(ies) %s; %d known-unpinned; every ref is a commit or an exact version"
          % (len(items), dict(sorted(kinds.items())), len(inv.get("known_unpinned") or [])))
    return 0


if __name__ == "__main__":
    sys.exit(main())