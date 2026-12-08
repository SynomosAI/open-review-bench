"""Every place in this tree that can send bytes off the machine, and where they go.

`GLOBAL.md` row 10 of the privacy table said "not yet — nothing leaves the machine, so there is no
flow to configure". The first half was a belief and the second half was false: this repository
pushes its own bytes to a host in another country on every round, installs a package from a CDN,
fetches a sibling archive, reads its own publication back, asks public pages what they say, and
posts a comment when an issue arrives. None of that was written down anywhere a reader could count.

A register that lists nothing is indistinguishable from a register nobody kept. So this module keeps
one row per flow, and it refuses the ways such a register lies:

  - a file that can reach the network and is in no flow is an undeclared flow, whatever the file
    does with the answer;
  - a flow with no site is a sentence about nothing;
  - a site named twice is two owners for one pipe;
  - a flow that cannot say where it goes, or says "unknown" without saying why, is a shrug;
  - a destination in the same jurisdiction as the source that is declared "cross" (or the reverse)
    is a row that was not computed, only typed;
  - a basis that says comply, conform, certify, satisfy or meet is a conclusion, not a basis, and
    the bench does not put those five words in a register of facts;
  - a flow declared read whose site can push, post or otherwise write is the register contradicting
    the code next to it.

    python crossborder/crossborder.py --status     # the count and the one line that matters
    python crossborder/crossborder.py --scan       # what in this tree can reach the network
    python crossborder/crossborder.py --check      # refuse a register that lies
    python crossborder/crossborder.py --selftest   # the refusals, one by one
    python crossborder/crossborder.py --register PATH
"""
import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTER = os.path.join(ROOT, "crossborder", "flows.json")
SCHEMA = "orb-flows/1"
SKIP_DIRS = {".git", "_acc", "_local", "__pycache__", "dist"}
NET_IMPORT = re.compile(
    r"^\s*(?:import|from)\s+(urllib|http\.client|http\.server|socket|requests|httpx|ftplib|"
    r"smtplib|telnetlib|xmlrpc)\b", re.M)
WORKFLOW_EGRESS = ("git push", "git clone", "curl ", "pip install", "urllib", "wget ")
WRITE_VERBS = ("git push", "curl -x post", "-x post", "method=\"post\"", "urlopen(req, data=",
               "urlopen(request, data=", "data=json.dumps")
REQUIRED = ("id", "what", "direction", "sites", "destinations", "data", "purpose", "basis",
            "frequency", "log", "retention_at_recipient")
BANNED = re.compile(r"\b(compl(?:y|ies|ied|ying)|conform\w*|certif\w*|satisf\w*|meet|meets|met)\b",
                    re.I)


def load(path=REGISTER):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def egress_sites(root=ROOT):
    """Every file in the tree that can send or receive bytes over a network, by path."""
    found = {}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            p = os.path.join(dirpath, fn)
            rel = os.path.relpath(p, root).replace("\\", "/")
            if fn.endswith(".py"):
                try:
                    text = open(p, encoding="utf-8", errors="replace").read()
                except OSError:
                    continue
                if NET_IMPORT.search(text):
                    found[rel] = "python"
            elif rel.startswith(".github/workflows/") and fn.endswith((".yml", ".yaml")):
                text = open(p, encoding="utf-8", errors="replace").read().lower()
                if any(v in text for v in WORKFLOW_EGRESS):
                    found[rel] = "workflow"
    return found


def can_write(path, root=ROOT):
    """Whether a site can push bytes out rather than only read them back."""
    try:
        text = open(os.path.join(root, path), encoding="utf-8", errors="replace").read().lower()
    except OSError:
        return False
    return any(v in text for v in WRITE_VERBS)


def border_of(country, from_country):
    c = str(country or "").strip().lower()
    if not c:
        return ""
    if c in ("loopback", "127.0.0.1"):
        return "loopback"
    if c == "unknown":
        return "unknown"
    return "domestic" if c == str(from_country or "").strip().lower() else "cross"


def problems(doc, root=ROOT):
    out = []
    if doc.get("schema") != SCHEMA:
        out.append("the register does not say schema %s" % SCHEMA)
    if not str(doc.get("from_country") or "").strip():
        out.append("the register does not say which jurisdiction the bytes start in, so no row can "
                   "be told apart from a domestic one")
    flows = doc.get("flows")
    if not isinstance(flows, list):
        return out + ["the register has no list of flows"]

    seen_ids, owner, claimed = set(), {}, set()
    for f in flows:
        fid = f.get("id") or "(no id)"
        for field in REQUIRED:
            if not f.get(field):
                out.append("flow %s has no %s" % (fid, field))
        if fid in seen_ids:
            out.append("flow %s appears twice" % fid)
        seen_ids.add(fid)
        direction = str(f.get("direction") or "").lower()
        if direction and direction not in ("read", "write"):
            out.append("flow %s says direction %r, which is neither read nor write"
                       % (fid, f.get("direction")))
        for s in f.get("sites") or []:
            if s in owner:
                out.append("site %s is claimed by %s and by %s; one pipe has one owner"
                           % (s, owner[s], fid))
            owner[s] = fid
            claimed.add(s)
            if not os.path.exists(os.path.join(root, s)):
                out.append("flow %s names site %s, which is not in the tree" % (fid, s))
                continue
            if direction == "read" and can_write(s, root):
                out.append("flow %s is declared read and its site %s can push or post"
                           % (fid, s))
        dests = f.get("destinations") or []
        if not dests:
            out.append("flow %s names no destination" % fid)
        declared_border = str(f.get("border") or "")
        computed = set()
        for d in dests:
            host = str(d.get("host") or "").strip()
            country = str(d.get("country") or "").strip()
            if not host:
                out.append("flow %s has a destination with no host" % fid)
            if not country:
                out.append("flow %s has a destination with no country" % fid)
            if country.lower() == "unknown" and not str(d.get("note") or "").strip():
                out.append("flow %s says the destination country is unknown and gives no reason, "
                           "which is a shrug rather than a record" % fid)
            b = border_of(country, doc.get("from_country"))
            if b:
                computed.add(b)
        if declared_border and computed and declared_border not in computed:
            out.append("flow %s is declared %s and its destinations compute to %s"
                       % (fid, declared_border, "/".join(sorted(computed))))
        basis = str(f.get("basis") or "")
        for m in BANNED.finditer(basis):
            out.append("flow %s states %r as its basis, which is a conclusion; say what the "
                       "basis is" % (fid, m.group(0)))
        if direction == "write" and not str(f.get("log") or "").strip():
            out.append("flow %s writes and does not say where the write is logged" % fid)

    detected = set(egress_sites(root))
    for rel in sorted(detected - claimed):
        out.append("%s can reach the network and is in no flow" % rel)
    return out


def status(doc):
    flows = doc.get("flows") or []
    sites = sum(len(f.get("sites") or []) for f in flows)
    counts = {}
    for f in flows:
        counts[str(f.get("border") or "?")] = counts.get(str(f.get("border") or "?"), 0) + 1
    writes = sum(1 for f in flows if str(f.get("direction")).lower() == "write")
    parts = ["%d flow(s) over %d site(s)" % (len(flows), sites)]
    parts.append("%d cross a border, %d go to a country nobody here can name, %d stay domestic, "
                 "%d never leave the machine"
                 % (counts.get("cross", 0), counts.get("unknown", 0), counts.get("domestic", 0),
                    counts.get("loopback", 0)))
    parts.append("%d of them write, and each says where the write is logged" % writes)
    return "; ".join(parts)


def selftest():
    doc = load()
    base = json.loads(json.dumps(doc))
    checks = {"the register in the tree passes": not problems(base)}
    checks["every detected egress site is claimed"] = not any(
        "in no flow" in p for p in problems(base))

    def one(**over):
        f = {"id": "FLOW-99", "what": "a copy of the first row", "direction": "read",
             "sites": [base["flows"][1]["sites"][0]],
             "destinations": [{"host": "api.github.com", "country": "US"}],
             "data": ["bytes already public"], "purpose": "to be broken on purpose",
             "basis": "a copy of a row that is true", "frequency": "never",
             "log": "nothing to log", "retention_at_recipient": "none",
             "border": border_of("US", base["from_country"])}
        f.update(over)
        return f

    def broken(flow, **doc_over):
        d = json.loads(json.dumps(base))
        d["flows"] = base["flows"] + [flow]
        d.update(doc_over)
        return " | ".join(problems(d))

    checks["a file that reaches the network with no row is refused"] = "in no flow" in " | ".join(
        problems({**base, "flows": [dict(f) for f in base["flows"]
                                    if "publish_parity.py" not in (f.get("sites") or [])]}))
    checks["a row with no site is refused"] = "no sites" in broken(one(sites=[]))
    checks["a site claimed twice is refused"] = "one pipe has one owner" in broken(
        one(sites=[base["flows"][1]["sites"][0]]))
    checks["a site that is not in the tree is refused"] = "not in the tree" in broken(
        one(sites=["crossborder/not_here.py"]))
    checks["a destination with no country is refused"] = "no country" in broken(
        one(destinations=[{"host": "example.net"}]))
    checks["unknown country with no reason is refused"] = "shrug" in broken(
        one(destinations=[{"host": "example.net", "country": "unknown"}], border="unknown"))
    checks["unknown country with a reason passes"] = not problems(
        {**base, "flows": base["flows"] + [one(
            sites=["crossborder/flows.json"],
            destinations=[{"host": "example.net", "country": "unknown",
                           "note": "the host is chosen at run time"}], border="unknown")]})
    checks["a border typed wrong is refused"] = "compute to" in broken(one(border="domestic"))
    checks["a conclusion in the basis is refused"] = "conclusion" in broken(
        one(basis="the transfer complies with the framework"))
    checks["a read row whose site can write is refused"] = "can push or post" in broken(
        one(sites=[".github/workflows/record-issue.yml"], direction="read", border="cross",
            destinations=[{"host": "github.com", "country": "US"}]))
    checks["a write row needs a log"] = "where the write is logged" in broken(
        one(direction="write", sites=[".github/workflows/record-issue.yml"], log="",
            border="cross", destinations=[{"host": "github.com", "country": "US"}]))
    checks["no source jurisdiction is refused"] = "which jurisdiction the bytes start in" in (
        " | ".join(problems({**base, "from_country": "", "flows": []})))
    checks["a flow with no direction is refused"] = "no direction" in broken(one(direction=""))

    ok = sum(1 for v in checks.values() if v)
    for k, v in checks.items():
        print(("  ok   " if v else "  FAIL ") + k)
    print("%d/%d checks" % (ok, len(checks)))
    return ok == len(checks)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--scan", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--register", default=REGISTER)
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if a.scan:
        sites = egress_sites()
        for rel in sorted(sites):
            print("%-45s %-9s %s" % (rel, sites[rel], "can write" if can_write(rel) else "reads only"))
        print("%d site(s)" % len(sites))
        return
    doc = load(a.register)
    if a.status:
        print(status(doc))
        return
    issues = problems(doc)
    if issues:
        for i in issues:
            print("  " + i)
        sys.exit(2)
    print("flows: %s; 0 problem(s)" % status(doc))


if __name__ == "__main__":
    main()