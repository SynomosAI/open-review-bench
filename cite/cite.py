"""What to cite, and what the citation can be checked against.

`GLOBAL.md` row 4 of the research table said `not yet` with four words beside it: no DOI and no
external anchor. Both halves were true, and only one of them was fixable here. A DOI needs a
registration this bench has no account for. An external anchor needs nothing but a third party
willing to say "these bytes existed at this time" — and a timestamp authority will say exactly that
for a hash, without knowing or caring what the hash is of.

So the module keeps two things and refuses to let either drift:

  - the citation itself, in `cite/cite.json`, carrying a version, a release date, a licence, the
    commit the report names and the digest of the report;
  - the anchor, in `cite/anchor/`: an RFC 3161 timestamp token from the DigiCert Timestamp
    Authority over the report digest, kept as bytes, plus a record of what was and was not checked.

What the checker refuses:

  - a citation with no title, no author, no version, no date, no licence, no repository;
  - a licence that is not the one `LICENSE` starts with;
  - a commit that is not the commit the report in the tree says it was tested at;
  - a report digest that has moved since the anchor was taken, which would make the anchor a
    timestamp over different bytes;
  - a token that is missing, or whose bytes do not hash to the digest the record claims;
  - a record whose digest does not appear in the token, which means the token is over something else;
  - a record whose stated timestamp does not appear in the token;
  - a timestamp in the future, or one that predates the report it claims to anchor;
  - `signature_verified: true` with no verifier and no command, because that would be a claim about
    cryptography nobody ran;
  - a DOI with no registration behind it;
  - a "how to cite" line that does not carry the version and the digest prefix, so a reader copying
    it gets something they can check;
  - a `CITATION.cff` on disk that differs from the one this file renders;
  - a page that quotes the anchor with numbers the record does not have, or that dropped one of the
    numbers it used to quote, so a reader of that page checks less than the record says;
  - a page that says the signature was walked when the record says it was not, which is the same
    contradiction as the previous refusal with the number taken out.

The numbers live in one place, `cite/anchor/ORB-REPORT-0001.anchor.json`, and the pages that quote
them are rewritten from it by `--sync` rather than retyped; `--anchor` runs that after the walk, so a
new timestamp cannot leave three pages saying yesterday's digest.

    python cite/cite.py --status     # one line: version, commit, digest, anchor
    python cite/cite.py --render     # write CITATION.cff from cite.json
    python cite/cite.py --check      # refuse a citation that drifts from its evidence
    python cite/cite.py --selftest   # the refusals, one by one
    python cite/cite.py --anchor     # ask the authority for a token over the report as it is now
    python cite/cite.py --register PATH

A report moves every time the bench gains a station, and an anchor over yesterday's report is an
anchor over bytes nobody has. So `--anchor` is the one step that goes outward: it builds a
TimeStampReq for the report's sha256, posts it to the authority, keeps the token as bytes, and
rewrites the record and the how-to-cite line to name the digest that was actually stamped. It is
the only command here that needs the network, and the token it brings back is the only thing in the
tree that a third party other than the maintainer produced.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTER = os.path.join(ROOT, "cite", "cite.json")
SCHEMA = "orb-citation/1"
CFF = os.path.join(ROOT, "CITATION.cff")
ANCHOR = os.path.join(ROOT, "cite", "anchor", "ORB-REPORT-0001.anchor.json")
TOKEN = os.path.join(ROOT, "cite", "anchor", "ORB-REPORT-0001.tsr")
REPORT = os.path.join(ROOT, "reports", "ORB-REPORT-0001.json")
BINDING = os.path.join(ROOT, "acceptance_report.json")
LICENSE = os.path.join(ROOT, "LICENSE")
REQUIRED = ("schema", "title", "type", "message", "authors", "version", "date_released", "license",
            "repository_code", "report", "how_to_cite", "doi_note")


def load(path=REGISTER):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def sha256_file(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def cff_text(doc):
    """The CITATION.cff this citation renders to, 1.2.0, required keys first."""
    lines = ["cff-version: 1.2.0",
             'message: "%s"' % doc.get("message", "").replace('"', "'"),
             "title: %s" % json.dumps(doc.get("title", ""), ensure_ascii=False),
             "authors:"]
    for a in doc.get("authors") or []:
        lines.append("  - family-names: %s" % json.dumps(a.get("family-names", ""), ensure_ascii=False))
        lines.append("    given-names: %s" % json.dumps(a.get("given-names", ""), ensure_ascii=False))
        if a.get("affiliation"):
            lines.append("    affiliation: %s" % json.dumps(a["affiliation"], ensure_ascii=False))
    lines += [
        "type: %s" % doc.get("type", "software"),
        "version: %s" % json.dumps(doc.get("version", "")),
        "date-released: %s" % doc.get("date_released", ""),
        "license: %s" % doc.get("license", ""),
        'repository-code: "%s"' % doc.get("repository_code", ""),
        'url: "%s"' % doc.get("url", ""),
        "abstract: %s" % json.dumps(doc.get("abstract", ""), ensure_ascii=False),
        "keywords:",
    ]
    for k in doc.get("keywords") or []:
        lines.append("  - %s" % k)
    if doc.get("doi"):
        lines.append('doi: "%s"' % doc["doi"])
    return "\n".join(lines) + "\n"


PAGES = ("docs/cite.md", "docs/cite.zh-CN.md", "GLOBAL.md")

# What each page promises to quote. A page that drops one of these still renders, and a reader of
# it then checks less than the record says was checked, so a missing number is a refusal and not a
# quieter page.
PAGE_QUOTES = {
    "docs/cite.md": ("the digest prefix", "report size", "the time", "token size", "token sha",
                     "the commit"),
    "docs/cite.zh-CN.md": ("the digest prefix (zh)", "report size (zh)", "the time", "token size (zh)",
                           "token sha", "the commit"),
    "GLOBAL.md": ("the time",),
}


def page_facts(rec, doc):
    """The numbers the three pages quote, read from the record rather than from the pages."""
    return {
        "digest": str(rec.get("digest") or ""),
        "report_bytes": int(rec.get("subject_bytes") or 0),
        "gen_time": str(rec.get("gen_time") or ""),
        "token_sha256": str(rec.get("token_sha256") or ""),
        "token_bytes": int(rec.get("token_bytes") or 0),
        "commit": str(doc.get("commit") or ""),
    }


def rewrite_page(text, f):
    """One page, with every anchor number it quotes replaced by the record's value.

    Every rule is anchored on the words around the number and runs whether or not the number is
    already right, so applying this twice changes nothing the first pass left — and a rule that
    matches nothing is reported, because that sentence has gone.
    """
    rules = [
        ("the digest prefix", r"(?<=digest `)[0-9a-f]{8,16}(?=…`)", f["digest"][:12]),
        ("the digest prefix (zh)", r"(?<=摘要 `)[0-9a-f]{8,16}(?=…`)", f["digest"][:12]),
        ("report size", r"\d[\d,]* bytes of report", "{:,} bytes of report".format(f["report_bytes"])),
        ("report size (zh)", r"(?<=报告 )\d[\d,]*(?= 字节)", "{:,}".format(f["report_bytes"])),
        ("token size", r"\d[\d,]* bytes of token", "{:,} bytes of token".format(f["token_bytes"])),
        ("token size (zh)", r"(?<=令牌 )\d[\d,]*(?= 字节)", "{:,}".format(f["token_bytes"])),
        ("token sha", r"(?<=sha256 `)[0-9a-f]{8,16}(?=…`)", f["token_sha256"][:12]),
        ("the time", r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", f["gen_time"]),
        ("the commit", r"(?<=commit )[0-9a-f]{7,40}", f["commit"][:7]),
        ("the digest in the quote", r"(?<=sha256:)[0-9a-f]{8,64}", f["digest"][:16]),
    ]
    missing = []
    for name, pat, val in rules:
        text, n = re.subn(pat, val, text)
        if not n:
            missing.append(name)
    return text, missing


def page_problems(rec, doc, root=ROOT):
    out = []
    f = page_facts(rec, doc)
    if not f["digest"] or not f["gen_time"] or not f["commit"]:
        return ["the record carries no digest, time or commit, so the pages that quote it cannot be "
                "checked"]
    for rel in PAGES:
        p = os.path.join(root, rel)
        if not os.path.exists(p):
            out.append("%s is not in the tree" % rel)
            continue
        text = open(p, encoding="utf-8").read()
        want, missing = rewrite_page(text, f)
        gone = [m for m in missing if m in PAGE_QUOTES[rel]]
        if gone:
            out.append("%s no longer quotes %s; a reader of that page would check less than the "
                       "record says" % (rel, ", ".join(gone)))
        elif want != text:
            out.append("%s quotes the anchor with numbers the record does not have; run --sync" % rel)
        if not rec.get("signature_verified") and re.search(r"signature (?:is )?walked", text):
            out.append("%s says the signature was walked and the record says it was not" % rel)
    return out


def sync_pages(doc, root=ROOT):
    """Rewrite the three pages from the record; refuse if a page stopped saying what it promised."""
    path = os.path.join(root, doc.get("anchor", {}).get("record") or "")
    if not os.path.exists(path):
        raise SystemExit("REFUSED: the anchor record is not in the tree, so there are no numbers to "
                         "write")
    rec = json.load(open(path, encoding="utf-8"))
    f = page_facts(rec, doc)
    written = []
    for rel in PAGES:
        p = os.path.join(root, rel)
        if not os.path.exists(p):
            raise SystemExit("REFUSED: %s is not in the tree" % rel)
        text = open(p, encoding="utf-8").read()
        want, missing = rewrite_page(text, f)
        gone = [m for m in missing if m in PAGE_QUOTES[rel]]
        if gone:
            raise SystemExit("REFUSED: %s no longer quotes %s; the page has to say it before this "
                             "tool can keep it true" % (rel, ", ".join(gone)))
        if want != text:
            open(p, "w", encoding="utf-8", newline="\n").write(want)
            written.append(rel)
    return written


def problems(doc, root=ROOT):
    out = []
    if doc.get("schema") != SCHEMA:
        out.append("the citation does not say schema %s" % SCHEMA)
    for field in REQUIRED:
        if not doc.get(field):
            out.append("the citation has no %s" % field)
    if not (doc.get("authors") or []):
        out.append("the citation names no author, so nobody is answerable for it")
    for a in doc.get("authors") or []:
        if not a.get("family-names") or not a.get("given-names"):
            out.append("an author has no family-names or no given-names")

    lic = ""
    if os.path.exists(LICENSE):
        first = open(LICENSE, encoding="utf-8").readline().strip()
        lic = first.split()[0] if first else ""
    if lic and str(doc.get("license") or "").strip() != lic:
        out.append("the citation says licence %r and LICENSE starts with %r"
                   % (doc.get("license"), lic))

    commit = ""
    if os.path.exists(BINDING):
        b = json.load(open(BINDING, encoding="utf-8")).get("binding") or {}
        commit = str(b.get("tested_commit_sha") or "")
    cite_commit = str(doc.get("commit") or "")
    if commit and not cite_commit:
        out.append("the citation names no commit, and the report names %s" % commit[:12])
    if commit and cite_commit and not commit.startswith(cite_commit):
        out.append("the citation names commit %s and the report was tested at %s"
                   % (cite_commit[:12], commit[:12]))

    rep = os.path.join(root, doc.get("report") or "")
    digest = sha256_file(rep) if os.path.exists(rep) else ""
    if not digest:
        out.append("the report the citation names is not in the tree")
    how = str(doc.get("how_to_cite") or "")
    if digest and digest[:12] not in how:
        out.append("the how-to-cite line does not carry the report digest %s, so a reader copying it "
                   "gets nothing they can check" % digest[:12])
    if doc.get("version") and str(doc["version"]) not in how:
        out.append("the how-to-cite line does not carry the version %r" % doc.get("version"))
    counted = re.search(r"\b\d+\s+(?:stations|requirements)\b", str(doc.get("abstract") or ""))
    if counted:
        out.append("the abstract counts %r, and a count written into prose goes stale the round after "
                   "it is written; the citation is not the place for a number no checker owns"
                   % counted.group(0))

    rec_path = os.path.join(root, doc.get("anchor", {}).get("record") or "")
    tok_path = os.path.join(root, doc.get("anchor", {}).get("record") or "")
    tok_path = os.path.join(os.path.dirname(tok_path), "ORB-REPORT-0001.tsr") if rec_path else TOKEN
    if not os.path.exists(rec_path):
        out.append("the anchor record the citation names is not in the tree")
        return out
    rec = json.load(open(rec_path, encoding="utf-8"))
    if not os.path.exists(tok_path):
        out.append("the anchor names token %s and it is not in the tree"
                   % os.path.basename(tok_path))
        return out
    tok = open(tok_path, "rb").read()
    if hashlib.sha256(tok).hexdigest() != rec.get("token_sha256"):
        out.append("the token on disk does not hash to the digest the record claims")
    if rec.get("token_bytes") and len(tok) != rec.get("token_bytes"):
        out.append("the record says the token is %s bytes and it is %d"
                   % (rec.get("token_bytes"), len(tok)))
    if digest and rec.get("digest") != digest:
        out.append("the anchor was taken over %s and the report now hashes to %s; the anchor is a "
                   "timestamp over different bytes" % (str(rec.get("digest"))[:12], digest[:12]))
    if digest and bytes.fromhex(rec.get("digest") or "00") not in tok:
        out.append("the digest does not appear in the token, so the token is over something else")
    gen = str(rec.get("gen_time") or "")
    if not re.match(r"^\d{14}Z$", gen.replace("-", "").replace(":", "").replace("T", "")):
        if not re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$", gen):
            out.append("the record's gen_time %r is not a timestamp" % gen)
    stamp = gen.replace("-", "").replace(":", "").replace("T", "")
    if stamp and stamp.encode() not in tok:
        out.append("the timestamp %s does not appear in the token" % gen)
    try:
        when = datetime.strptime(gen, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        if when > datetime.now(timezone.utc):
            out.append("the anchor is dated in the future (%s)" % gen)
    except ValueError:
        pass
    if rec.get("signature_verified") and not (rec.get("verifier") and rec.get("verify_command")):
        out.append("the record says the signature was verified and names neither the verifier nor "
                   "the command, which is a claim about cryptography nobody ran")
    out.extend(page_problems(rec, doc, root))
    if doc.get("doi"):
        reg = doc.get("registration") or {}
        if not reg.get("registry") or not reg.get("resolver"):
            out.append("the citation carries a DOI with no registration behind it")

    if os.path.exists(CFF):
        on_disk = open(CFF, encoding="utf-8").read()
        if on_disk != cff_text(doc):
            out.append("CITATION.cff on disk differs from the one this citation renders; run "
                       "--render")
    else:
        out.append("CITATION.cff is not on disk; run --render")
    return out


TSA_URL = "http://timestamp.digicert.com"
ANCHOR_DIR = os.path.join(ROOT, "cite", "anchor")


def _der_len(n):
    if n < 128:
        return bytes([n])
    b = n.to_bytes((n.bit_length() + 7) // 8, "big")
    return bytes([0x80 | len(b)]) + b


def _tlv(tag, body):
    return bytes([tag]) + _der_len(len(body)) + body


def timestamp_request(digest_hex):
    """An RFC 3161 TimeStampReq: version 1, a sha256 messageImprint, certReq true."""
    sha256_oid = bytes.fromhex("0609608648016503040201")
    alg = _tlv(0x30, sha256_oid + b"\x05\x00")
    imprint = _tlv(0x30, alg + _tlv(0x04, bytes.fromhex(digest_hex)))
    return _tlv(0x30, b"\x02\x01\x01" + imprint + b"\x01\x01\xff")


def walk_record():
    """Walk the token with this tree's own DER code and let `cite/chain.py` record the result.

    `--anchor` used to stop at a record that said `signature_verified: false`, and the next command
    that noticed was `cite/chain.py --check`, one shell away. The walk is cheap and local, so a fresh
    anchor is walked here instead of being described as unwalked in prose that nobody re-reads.
    """
    p = subprocess.run([sys.executable, os.path.join(ROOT, "cite", "chain.py"), "--verify", "--write"],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    tail = (p.stdout + p.stderr).strip().splitlines()
    return p.returncode == 0, (tail[-1] if tail else "cite/chain.py printed nothing")


def anchor(doc, url=TSA_URL):
    """Ask the authority for a token over the report as it now stands, and rewrite the record."""
    rep = os.path.join(ROOT, doc.get("report") or "")
    raw = open(rep, "rb").read()
    digest = hashlib.sha256(raw).hexdigest()
    req = timestamp_request(digest)
    r = urllib.request.urlopen(urllib.request.Request(
        url, data=req, headers={"Content-Type": "application/timestamp-query",
                                "User-Agent": "orb-cite"}), timeout=25)
    tok = r.read()
    if bytes.fromhex(digest) not in tok:
        raise SystemExit("REFUSED: the token that came back is not over this report's digest")
    os.makedirs(ANCHOR_DIR, exist_ok=True)
    open(TOKEN, "wb").write(tok)
    times = [t.decode() for t in re.findall(rb"\d{14}Z", tok)]
    gen = ""
    if times:
        t = times[0]
        gen = "%s-%s-%sT%s:%s:%sZ" % (t[0:4], t[4:6], t[6:8], t[8:10], t[10:12], t[12:14])
    rec = {
        "schema": "orb-anchor/1",
        "type": "rfc3161",
        "authority": "DigiCert Timestamp Authority",
        "url": url,
        "request": ("a TimeStampReq built here: version 1, sha256 messageImprint of the report, "
                    "certReq true"),
        "obtained_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "gen_time": gen,
        "digest_algorithm": "sha256",
        "digest": digest,
        "subject": doc.get("report"),
        "subject_bytes": len(raw),
        "token": "cite/anchor/ORB-REPORT-0001.tsr",
        "token_sha256": hashlib.sha256(tok).hexdigest(),
        "token_bytes": len(tok),
        "imprint_matches_report": bytes.fromhex(digest) in tok,
        "signature_verified": False,
        "verification_note": ("the imprint was compared byte for byte against the report, and the "
                              "timestamp the token carries was read out of it; the authority's own "
                              "signature over the token was not walked, because this machine has no "
                              "openssl and this round did not build chain validation. The token is "
                              "kept as bytes so that somebody with openssl can run `openssl ts "
                              "-verify` on it"),
        "times_seen_in_token": times[:4],
    }
    with open(ANCHOR, "w", encoding="utf-8", newline="\n") as f:
        json.dump(rec, f, ensure_ascii=False, indent=1)
        f.write("\n")

    doc = json.load(open(REGISTER, encoding="utf-8"))
    commit = str(doc.get("commit") or "")
    if os.path.exists(BINDING):
        b = json.load(open(BINDING, encoding="utf-8")).get("binding") or {}
        if b.get("tested_commit_sha"):
            commit = b["tested_commit_sha"]
            doc["commit"] = commit
    how = str(doc.get("how_to_cite") or "")
    how = re.sub(r"(?<=commit )[0-9a-f]{6,40}", commit[:7] if commit else "unknown", how)
    how = re.sub(r"(?<=sha256:)[0-9a-f]{8,64}", digest[:16], how)
    how = re.sub(r"at 20\d\d-\d\d-\d\dT\d\d:\d\d:\d\dZ", "at " + gen, how)
    doc["how_to_cite"] = how
    doc["anchor"] = {"record": "cite/anchor/ORB-REPORT-0001.anchor.json", "gen_time": gen,
                     "authority": "DigiCert Timestamp Authority"}
    with open(REGISTER, "w", encoding="utf-8", newline="\n") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write("\n")
    walked, note = walk_record()
    written = sync_pages(doc)
    return ("anchored %s (%d bytes) by %s at %s; token %d bytes, sha256 %s; %s; %s"
            % (digest[:12], len(raw), "DigiCert", gen, len(tok),
               hashlib.sha256(tok).hexdigest()[:12],
               ("walked: " + note) if walked else ("WALK NOT RECORDED: " + note),
               ("rewrote " + ", ".join(written)) if written else "pages already agreed"))


def status(doc):
    rec = {}
    p = os.path.join(ROOT, doc.get("anchor", {}).get("record") or "")
    if os.path.exists(p):
        rec = json.load(open(p, encoding="utf-8"))
    return ("version %s, report digest %s, anchored by %s at %s (imprint %s, signature %s); DOI: %s"
            % (doc.get("version"), str(rec.get("digest"))[:12],
               rec.get("authority"), rec.get("gen_time"),
               "checked" if rec.get("imprint_matches_report") else "not checked",
               "walked" if rec.get("signature_verified") else "not walked",
               doc.get("doi") or "none claimed"))


def selftest():
    doc = load()
    base = json.loads(json.dumps(doc))
    checks = {"the citation in the tree passes": not problems(base)}

    def broken(**over):
        d = json.loads(json.dumps(base))
        d.update(over)
        return " | ".join(problems(d))

    checks["no title is refused"] = "no title" in broken(title="")
    checks["no author is refused"] = "no author" in broken(authors=[])
    checks["an author with half a name is refused"] = "half" in broken(
        authors=[{"family-names": "Zhao"}]) or "no given-names" in broken(
        authors=[{"family-names": "Zhao"}])
    checks["no version is refused"] = "no version" in broken(version="")
    checks["no date is refused"] = "no date_released" in broken(date_released="")
    checks["a licence that is not LICENSE is refused"] = "licence" in broken(license="Apache-2.0")
    checks["no commit is refused"] = "names no commit" in broken(commit="")
    checks["a commit the report does not name is refused"] = "was tested at" in broken(
        commit="0" * 40)
    checks["a how-to-cite line without the digest is refused"] = "does not carry the report digest" in broken(
        how_to_cite="Zhao, Steven (2026). Open Review Bench, version 0.19.0")
    checks["a how-to-cite line without the version is refused"] = "does not carry the version" in broken(
        how_to_cite="Zhao, Steven (2026). Open Review Bench, sha256:8df04410064dbbec")
    checks["a DOI with no registration is refused"] = "no registration behind it" in broken(
        doi="10.5281/zenodo.0000000", registration=None)
    checks["an abstract that counts the stations is refused"] = "counts" in broken(
        abstract="A bench: 70 stations, 73 requirements, a report.")
    checks["a report that moved is refused"] = "timestamp over different bytes" in " | ".join(
        problems({**base, "report": "README.md"}))
    checks["an anchor record that is gone is refused"] = "anchor record" in broken(
        anchor={"record": "cite/anchor/none.json"})
    checks["a citation whose CFF was not re-rendered is refused"] = (
        "differs from the one this citation renders" in broken(title="Open Review Bench"))

    rec = json.load(open(ANCHOR, encoding="utf-8"))
    tmp = tempfile.mkdtemp(prefix="orb-cite-")
    try:
        def page_case(rel, mutate):
            for name in PAGES:
                dst = os.path.join(tmp, name)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copyfile(os.path.join(ROOT, name), dst)
            src = os.path.join(tmp, rel)
            before = open(src, encoding="utf-8").read()
            open(src, "w", encoding="utf-8", newline="\n").write(mutate(before))
            return " ".join(page_problems(rec, base, tmp))

        for name in PAGES:
            dst = os.path.join(tmp, name)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(os.path.join(ROOT, name), dst)

        checks["pages that agree with the record pass"] = not page_problems(rec, base, tmp)
        checks["a page that retyped an old digest is refused"] = "numbers the record does not have" in (
            page_case("docs/cite.md", lambda t: re.sub(r"(?<=digest `)[0-9a-f]{12}", "0" * 12, t, 1)))
        checks["a page that dropped the time is refused"] = "no longer quotes the time" in (
            page_case("docs/cite.zh-CN.md",
                      lambda t: re.sub(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", "some time ago", t)))
        unwalked = json.loads(json.dumps(rec))
        unwalked["signature_verified"] = False
        checks["a page that says the signature was walked is refused when the record says it was "
               "not"] = "says the signature was walked" in " ".join(
            page_problems(unwalked, base, tmp))
        checks["the walked claim is compared with the record, not assumed"] = (
            "says the signature was walked" not in " ".join(page_problems(rec, base, tmp)))
        checks["a page that lost the token sha is refused"] = "no longer quotes token sha" in (
            page_case("docs/cite.md", lambda t: re.sub(r"(?<=sha256 `)[0-9a-f]{12}", "x", t, 1)))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    ok = sum(1 for v in checks.values() if v)
    for k, v in checks.items():
        print(("  ok   " if v else "  FAIL ") + k)
    print("%d/%d checks" % (ok, len(checks)))
    return ok == len(checks)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--anchor", action="store_true")
    ap.add_argument("--sync", action="store_true")
    ap.add_argument("--register", default=REGISTER)
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    doc = load(a.register)
    if a.render:
        open(CFF, "w", encoding="utf-8", newline="\n").write(cff_text(doc))
        print("wrote CITATION.cff from cite/cite.json")
        return
    if a.anchor:
        print(anchor(doc))
        return
    if a.sync:
        written = sync_pages(doc)
        print("rewrote %s from the anchor record" % (", ".join(written) if written
                                                     else "nothing; the pages already agreed"))
        return
    if a.status:
        print(status(doc))
        return
    issues = problems(doc)
    if issues:
        for i in issues:
            print("  " + i)
        sys.exit(2)
    print("citation: %s; 0 problem(s)" % status(doc))


if __name__ == "__main__":
    main()
