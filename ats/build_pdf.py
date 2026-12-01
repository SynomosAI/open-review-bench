#!/usr/bin/env python3
"""Build the two-page attachment as PDF, with no dependency and no font embedded.

Page 1: four test purposes and the verdict mapping. Page 2: the implementation statement.
Purposes are read from ats/purposes.json, so the PDF cannot describe a suite the repository
no longer has. The writer is deliberately minimal: Base-14 Helvetica, one content stream per
page, fixed metadata dates, so the same inputs always produce the same bytes.

    python ats/build_pdf.py            # writes ats/delegation-suite.pdf
    python ats/build_pdf.py --check     # fail if the committed PDF is not what this script builds
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "delegation-suite.pdf")

W, H, M = 595.0, 842.0, 46.0
BODY, SMALL, LEAD = 9.2, 7.8, 11.4
CHARW = 0.50      # Helvetica average advance, in em; good enough for wrapping fixed prose

FOOTER = ("This is a document a laboratory could pick up. It is not an abstract test suite in "
          "TTCN-3 (ITU-T X.292), no laboratory has reviewed it, and no part of it has been "
          "adopted by ITU-T or W3C.")

PICS = [
    ("capability", "Y/N", "note"),
    ("declare a delegator per hop", "Y", "TP-DEL-01"),
    ("narrow scope monotonically along the chain", "Y", "string subset only; see the TP-DEL-02 limitation"),
    ("resolve each hop's authority inside the record", "Y", "external reference required on the first hop"),
    ("declare hop order", "Y", "TP-DEL-04"),
    ("authenticate the parties named in the record", "N", "labels, not authenticated identities"),
    ("verify a signature over the record", "N", "the signing layer is a refusal test only"),
    ("judge whether a scope is semantically appropriate", "N", "no semantic subset rule exists here"),
    ("judge whether the delegation is lawful", "N", "out of scope by design"),
    ("resolve a DID or fetch a registry entry", "N", "no resolver, no network"),
    ("issue a conformance verdict", "N", "we name a missing field, not a pass"),
]

VERDICTS = [("exit", "verdict", "meaning"),
            ("0", "pass", "no finding on the selected purposes"),
            ("2", "fail", "at least one finding; the failing purpose is named"),
            ("3", "inconclusive", "the file cannot be read as a chain, so no verdict is given")]


def purposes():
    return json.load(open(os.path.join(HERE, "purposes.json"), encoding="utf-8"))["purposes"]


def page1_blocks():
    B = [("h1", "Delegation record: four test purposes"),
         ("p", "A suite structure a laboratory could adopt, written by a party that is not a laboratory."),
         ("sp", 6),
         ("h2", "1. Test purposes"),
         ("p", "Selection and verdict rules are in ats/purposes.json; the deciding command is offline and keyless.")]
    for p in purposes():
        B.append(("h3", "%s  %s" % (p["id"], p["title"])))
        B.append(("p", "precondition: " + p["precondition"]))
        B.append(("p", "selection: " + p["selection"]))
        B.append(("p", "fails when: " + p["fail_when"]))
        B.append(("p", "passes when: " + p["pass_when"]))
        B.append(("sp", 5))
    B += [("h2", "2. Verdicts, from the command's exit code"),
          ("table", VERDICTS),
          ("p", "A laboratory that maps exit 3 onto fail reports a missing record as a defective "
                "delegation. That is the one mapping this suite asks it not to make."),
          ("sp", 8),
          ("h2", "3. Test data"),
          ("p", "Seven recorded chains: two clean (two hops, and agent-to-agent-to-agent), five with one "
                "delegator missing, authority dangling). Each states what the record forces us to "
                "find, and --check recomputes it, so the expectations cannot drift. All subjects are "
                "invented; no deployment was observed.")]
    return B


def page2_blocks():
    return [("h1", "Implementation statement (X.296 shaped, about our record)"),
            ("p", "Not a statement about a product: we have no product. This table is about the published record."),
            ("sp", 6),
            ("h2", "4. Capabilities"),
            ("table", PICS),
            ("sp", 8),
            ("h2", "5. Limitations to carry into a laboratory's report"),
            ("b", "A pass means seven fields held on one record; it does not mean the chain is sound."),
            ("b", "TP-DEL-02 cannot see a widening expressed with a different string for the same permission "
                  "([\"rd\"] against [\"read\"] passes, wrongly)."),
            ("b", "The first hop's authority is accepted on a prefix test alone (urn:, did:, org:, ext:); "
                  "nothing is fetched to check it exists."),
            ("b", "All seven records are ours; reporting them as field evidence reports an artefact of this repository."),
            ("sp", 8),
            ("h2", "6. What a laboratory must still supply"),
            ("b", "Its own records: a suite validated only on invented data validates nothing about the field."),
            ("b", "Its accreditation and independence; this document does not make us a body and does not "
                  "substitute for ISO/IEC 17025 scope."),
            ("b", "The mapping to a Recommendation: our seven invariants are not testable clauses in X.1254, "
                  "VC 2.0 or DID Core, and the interoperability table records that as three absent rows."),
            ("b", "A decision about TP-DEL-02's string comparison: accept it as narrow, or define a semantic "
                  "subset rule, which no one has defined for these scopes."),
            ("sp", 8),
            ("h2", "7. What this is not"),
            ("b", "Not an abstract test suite in TTCN-3 (X.292), and not an X.296 PICS for a product."),
            ("b", "Not adopted, reviewed or endorsed by ITU-T, W3C or any laboratory."),
            ("b", "Not a conformance verdict about any delegation. A pass means seven fields held on one record.")]


def esc(s):
    return s.replace("\\", r"\\").replace("(", r"\(").replace(")", r"\)")


def wrap(text, size, width):
    n = max(8, int(width / (size * CHARW)))
    words, lines, cur = text.split(), [], ""
    for w in words:
        cand = (cur + " " + w).strip()
        if len(cand) <= n:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines or [""]


def render(blocks):
    out = []
    y = H - M
    for kind, payload in blocks:
        if kind == "sp":
            y -= payload
            continue
        if y < M + 52:
            raise ValueError("page overflow at %r - split the content" % (payload,))
        if kind == "table":
            widths = (0.26, 0.10, 0.64)
            for i, row in enumerate(payload):
                x = M
                rh = 0
                for j, cell in enumerate(row):
                    cw = (W - 2 * M) * widths[j] - 5
                    ls = wrap(cell, SMALL, cw)
                    rh = max(rh, LEAD * 0.92 * len(ls))
                    for k, ln in enumerate(ls):
                        out.append("BT /%s %.1f Tf %.2f %.2f Td (%s) Tj ET" % (
                            "F2" if i == 0 else "F1", SMALL, x, y - 9 - k * (LEAD * 0.92), esc(ln)))
                    x += (W - 2 * M) * widths[j]
                y -= rh + 4
                if i == 0:
                    out.append("0.7 0.7 0.7 RG 0.5 w %.2f %.2f m %.2f %.2f l S" % (M, y + 2, W - M, y + 2))
            y -= 6
            continue
        size = {"h1": 15, "h2": 10.5, "h3": 9.2}.get(kind, BODY)
        font = "F2" if kind in ("h1", "h2", "h3") else "F1"
        text = payload
        indent = 0
        if kind == "b":
            out.append("BT /F1 %.1f Tf %.2f %.2f Td (\\267) Tj ET" % (BODY, M, y - 9))
            indent = 11
        for i, ln in enumerate(wrap(text, size, W - 2 * M - indent)):
            out.append("BT /%s %.1f Tf %.2f %.2f Td (%s) Tj ET" % (font, size, M + indent, y - 9 - i * LEAD * 1.05, esc(ln)))
        nl = len(wrap(text, size, W - 2 * M - indent))
        y -= ({"h1": 26, "h2": 19, "h3": 15}.get(kind, 0) + nl * LEAD * 1.05 + 3)
    return out


def stream(blocks):
    body = render(blocks)
    for ln in wrap(FOOTER, 7, W - 2 * M):
        body.append("BT /F1 7 Tf %.2f %.2f Td (%s) Tj ET" % (M, M + 20, esc(ln)))
    body.append("BT /F1 7 Tf %.2f %.2f Td (%s) Tj ET" % (M, M + 6, esc("Open Review Bench  \u00b7  ats/  \u00b7  read 2026-12-01")))
    return "\n".join(body)


def build(path):
    s1, s2 = stream(page1_blocks()), stream(page2_blocks())
    objs = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R 5 0 R] /Count 2 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %d %d] /Resources << /Font << /F1 7 0 R /F2 8 0 R >> >> /Contents 4 0 R >>" % (W, H),
        "<< /Length %d >>\nstream\n%s\nendstream" % (len(s1), s1),
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %d %d] /Resources << /Font << /F1 7 0 R /F2 8 0 R >> >> /Contents 6 0 R >>" % (W, H),
        "<< /Length %d >>\nstream\n%s\nendstream" % (len(s2), s2),
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>",
        "<< /Title (Delegation record: four test purposes) /Author (Open Review Bench) "
        "/Creator (ats/build_pdf.py) /Producer (ats/build_pdf.py) "
        "/CreationDate (D:20261201120000+08'00') /ModDate (D:20261201120000+08'00') >>",
    ]
    buf = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, o in enumerate(objs, 1):
        offsets.append(len(buf))
        buf += ("%d 0 obj\n%s\nendobj\n" % (i, o)).encode("latin-1")
    xref = len(buf)
    buf += ("xref\n0 %d\n" % (len(objs) + 1)).encode()
    buf += b"0000000000 65535 f \n"
    for off in offsets:
        buf += ("%010d 00000 n \n" % off).encode()
    buf += ("trailer\n<< /Size %d /Root 1 0 R /Info 9 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)).encode()
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(bytes(buf))
    return bytes(buf)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    if not a.check:
        b = build(OUT)
        print("wrote %s, %d bytes, 2 pages" % (os.path.basename(OUT), len(b)))
        return 0
    if not os.path.exists(OUT):
        print("FAIL the committed pdf is missing; run python ats/build_pdf.py")
        return 1
    fresh = build(os.path.join(HERE, ".rebuilt-check.pdf"))
    committed = open(OUT, "rb").read()
    os.remove(os.path.join(HERE, ".rebuilt-check.pdf"))
    ok = fresh == committed
    print(json.dumps({"ok": ok, "bytes": len(committed), "pages": 2,
                      "identical_to_rebuild": ok}, indent=1))
    if not ok:
        print("FAIL the committed pdf is not what ats/build_pdf.py builds; rebuild it in a commit that says why")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
