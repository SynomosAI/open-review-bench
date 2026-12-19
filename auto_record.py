#!/usr/bin/env python3
"""Auto-register outside rerun receipts and render the report wall.

Registry: claims/outside_receipts.jsonl (one JSON object per receipt).
Wall: REPORTS.md, section between the outside-receipts markers.

Counting rule (the point of this file): a receipt counts as an outside
run of *this bench* only when category == "bench_outside_run". Runs of
sister repositories, material brought here to be judged, and issues
awaiting classification are listed separately and never added into the
bench count. A receipt without a public URL is listed with that fact
stated; it is not silently upgraded to a public record.

Usage:
  python3 auto_record.py --check      # registry valid + wall in sync
  python3 auto_record.py --render     # append a newly rendered wall section (never rewrite history)
  python3 auto_record.py --selftest   # synthetic fixtures, incl. negatives
  python3 auto_record.py --ingest-issue --number N --login L --title T \
      --association A --date YYYY-MM-DD --url URL
      # outsider issue -> pending_classification registry entry (not counted)
      # owner/member/collaborator issue -> no registry entry (own dry run)
"""
import argparse
import hashlib
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent
REGISTRY = ROOT / "claims" / "outside_receipts.jsonl"
WALL = ROOT / "REPORTS.md"
START = "<!-- outside-receipts:start -->"
END = "<!-- outside-receipts:end -->"
CATEGORIES = {"bench_outside_run", "sister_repo_outside_run",
              "outside_material_brought", "pending_classification"}
REQUIRED = ("id", "date", "runner", "category", "material", "pin",
            "environment", "result", "scope", "public_url",
            "who", "where", "when", "artefact", "sha256", "unused_reason")
OWN_ASSOCIATIONS = {"OWNER", "MEMBER", "COLLABORATOR"}
OWN_LOGINS = {"zhaoxinghua09-cell", "stevenzhao07"}



def enrich(entry):
    """Fill the claims-ledger fields (who/where/when/artefact/sha256) from the
    wall fields, so one registry satisfies both checkers. The sha256 is of the
    material@pin descriptor as recorded, and says so: the original artefact
    digest was not recorded in these receipts, and inventing one would be worse
    than naming the basis."""
    entry.setdefault("who", entry.get("runner", ""))
    entry.setdefault("when", entry.get("date", ""))
    entry.setdefault("artefact", entry.get("material", ""))
    entry.setdefault("where", entry.get("public_url") or
                     "email receipt; no public URL verified")
    if not re.fullmatch(r"[0-9a-f]{64}", str(entry.get("sha256") or "")):
        entry["sha256"] = hashlib.sha256(
            f"{entry.get('material','')}@{entry.get('pin','')}".encode()).hexdigest()
        entry.setdefault("sha256_basis",
                         "sha256 of the material@pin descriptor as recorded here; "
                         "the original artefact digest was not recorded in the receipt")
    entry.setdefault("unused_reason",
                     "registered on the report wall as an outside rerun record; "
                     "no claim in claims.json is raised on it, so it supports "
                     "no claim level yet")
    return entry

def load(path=REGISTRY):
    entries = []
    if not path.exists():
        return entries
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            entries.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise SystemExit(f"{path}:{lineno}: invalid JSON: {exc}")
    return entries


def validate(entries):
    errors, seen_ids, seen_urls = [], set(), set()
    for e in entries:
        for field in REQUIRED:
            if field not in e:
                errors.append(f"{e.get('id', '?')}: missing field {field}")
        if e.get("category") not in CATEGORIES:
            errors.append(f"{e.get('id', '?')}: bad category {e.get('category')!r}")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(e.get("date", ""))):
            errors.append(f"{e.get('id', '?')}: bad date {e.get('date')!r}")
        if not re.fullmatch(r"[0-9a-f]{64}", str(e.get("sha256") or "")):
            errors.append(f"{e.get('id', '?')}: sha256 is not a sha256")
        if e.get("id") in seen_ids:
            errors.append(f"duplicate id {e.get('id')}")
        seen_ids.add(e.get("id"))
        url = e.get("public_url")
        if url is not None:
            if not str(url).startswith("https://"):
                errors.append(f"{e.get('id')}: public_url is not https")
            if url in seen_urls:
                errors.append(f"duplicate public_url {url}")
            seen_urls.add(url)
        elif "no public" not in str(e.get("scope", "")) and \
                "pending" not in str(e.get("scope", "")):
            errors.append(f"{e.get('id')}: public_url is null but scope "
                          "does not say so")
    return errors


def counts(entries):
    bench = [e for e in entries if e["category"] == "bench_outside_run"]
    sister = [e for e in entries if e["category"] == "sister_repo_outside_run"]
    pending = [e for e in entries if e["category"] == "pending_classification"]
    return {
        "bench": len(bench),
        "bench_public": sum(1 for e in bench if e["public_url"]),
        "sister": len(sister),
        "sister_public": sum(1 for e in sister if e["public_url"]),
        "pending": len(pending),
        "total": len(bench) + len(sister),
    }


def _cell(text):
    return str(text).replace("|", "\\|").replace("\n", " ").replace("\r", " ")


def render_section(entries):
    c = counts(entries)
    lines = [
        START,
        "## Outside rerun receipts, registered (auto-rendered, do not hand-edit)",
        "",
        f"As of the registry in `claims/outside_receipts.jsonl`: **{c['bench']} outside "
        f"runs of this bench** ({c['bench_public']} with a public receipt URL, "
        f"{c['bench'] - c['bench_public']} by email with no public URL verified), "
        f"**{c['sister']} outside runs of sister repositories** "
        f"({c['sister_public']} public, {c['sister'] - c['sister_public']} without a "
        f"verified public URL), {c['pending']} issue(s) awaiting classification and "
        "not counted. Sister-repository runs are never added into the bench count. "
        "Regenerate with `python3 auto_record.py --render`; verify with "
        "`python3 auto_record.py --check`.",
        "",
        "| Date | Runner | Material (pin) | Environment | Result | Scope | Receipt |",
        "|---|---|---|---|---|---|---|",
    ]
    for e in sorted(entries, key=lambda x: (x["date"], x["id"])):
        receipt = f"[public]({e['public_url']})" if e["public_url"] else "no public URL verified"
        if e["category"] == "pending_classification":
            receipt += " — pending classification, not counted"
        lines.append(
            f"| {e['date']} | {_cell(e['runner'])} | {_cell(e['material'])} "
            f"({_cell(e['pin'])}) | {_cell(e['environment'])} | {_cell(e['result'])} "
            f"| {_cell(e['scope'])} | {receipt} |")
    lines += ["", END]
    return "\n".join(lines)


def render_wall(entries, wall_path=WALL):
    text = wall_path.read_text(encoding="utf-8")
    section = render_section(entries)
    if section in text:
        return text
    if START in text and END in text:
        # REPORTS.md is append-only (publish_parity.reports_append_only). The
        # old renderer replaced the frozen section, so a new pending receipt
        # rewrote old lines 8 and 29. Keep the earlier copy verbatim and append
        # the current rendering after it; the latest complete section still
        # matches render_section(entries), which is what --check asks.
        text = text.rstrip("\n") + "\n\n" + section + "\n"
    else:
        marker = "## Outside records on this bench: 0"
        if marker not in text:
            raise SystemExit("REPORTS.md: no markers and no legacy heading found")
        text = text.replace(marker, section + "\n\n## Historical correction (2026-12-05): outside records on this bench were 0", 1)
    # Write LF bytes on every host: the file's prefix is compared byte for byte
    # with the frozen copy by publish_parity, so a Windows text-mode CRLF rewrite
    # would itself look like changed history.
    wall_path.write_bytes(text.encode("utf-8"))
    return text


def ingest_issue(entries, number, login, title, association, date, url):
    """Return (entries, added). Own-account issues never enter the registry."""
    if association in OWN_ASSOCIATIONS or login in OWN_LOGINS:
        return entries, False
    if any(e.get("public_url") == url for e in entries):
        return entries, False
    clean_title = " ".join(str(title).split())[:200]
    entries.append({
        "id": f"issue-{number}-pending",
        "date": date,
        "runner": login,
        "category": "pending_classification",
        "material": f"bench issue #{number}: {clean_title}",
        "pin": "not yet classified",
        "environment": "not yet classified",
        "result": "awaiting maintainer classification; not counted as an outside run",
        "scope": "pending classification",
        "public_url": url,
    })
    enrich(entries[-1])
    entries[-1]["unused_reason"] = ("pending classification; not counted as an "
                                    "outside run and supports no claim")
    return entries, True


def save(entries, path=REGISTRY):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(e, ensure_ascii=False, sort_keys=True)
                              for e in entries) + "\n", encoding="utf-8")


def selftest():
    ok = []
    base = {"id": "x1", "date": "2026-12-16", "runner": "Outsider",
            "category": "bench_outside_run", "material": "bench",
            "pin": "abc", "environment": "Linux", "result": "1/1",
            "scope": "self-test only", "public_url": "https://example.invalid/1"}
    enrich(base)
    ok.append(("valid entry passes", validate([base]) == []))
    dup = [base, dict(base)]
    ok.append(("duplicate id rejected", any("duplicate id" in e for e in validate(dup))))
    missing = dict(base); del missing["pin"]
    ok.append(("missing pin rejected", any("pin" in e for e in validate([missing]))))
    nourl = dict(base, public_url=None, scope="email receipt; no public URL verified")
    ok.append(("null url with stated scope passes", validate([nourl]) == []))
    silent = dict(base, public_url=None, scope="all good")
    ok.append(("null url without stated scope rejected", validate([silent]) != []))
    sister = dict(base, id="x2", category="sister_repo_outside_run",
                  public_url="https://example.invalid/2")
    c = counts([base, sister])
    ok.append(("sister run not in bench count", c["bench"] == 1 and c["sister"] == 1))
    entries, added = ingest_issue([], 99, "zhaoxinghua09-cell", "own", "OWNER",
                                  "2026-12-16", "https://example.invalid/99")
    ok.append(("own issue not registered", not added and entries == []))
    entries, added = ingest_issue([], 98, "outsider", "ran it\nwith newline", "NONE",
                                  "2026-12-16", "https://example.invalid/98")
    ok.append(("outsider issue pending, not counted",
               added and counts(entries)["bench"] == 0 and counts(entries)["pending"] == 1))
    entries2, added2 = ingest_issue(entries, 98, "outsider", "again", "NONE",
                                    "2026-12-16", "https://example.invalid/98")
    ok.append(("same issue ingested twice is a no-op", not added2 and len(entries2) == 1))
    section = render_section([base, sister])
    ok.append(("render states bench and sister counts separately",
               "1 outside runs of this bench" in section and "1 outside runs of sister" in section))
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        wall = pathlib.Path(td) / "REPORTS.md"
        initial = "# Report wall\n\n" + render_section([base]) + "\n\n- earlier chronology\n"
        wall.write_bytes(initial.encode("utf-8"))
        before = wall.read_bytes()
        render_wall([base, dict(base, id="x3",
                                public_url="https://example.invalid/3")], wall)
        after = wall.read_bytes()
        ok.append(("render appends and keeps the earlier wall bytes as a prefix",
                   after.startswith(before)
                   and render_section([base, dict(base, id="x3",
                                                   public_url="https://example.invalid/3")])
                   in after.decode("utf-8")))
    failed = [name for name, passed in ok if not passed]
    for name, passed in ok:
        print(f"{'ok  ' if passed else 'FAIL'} {name}")
    print(f"auto_record selftest: {len(ok) - len(failed)}/{len(ok)}")
    return 1 if failed else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--ingest-issue", action="store_true")
    ap.add_argument("--number", type=int)
    ap.add_argument("--login", default="")
    ap.add_argument("--title", default="")
    ap.add_argument("--association", default="")
    ap.add_argument("--date", default="")
    ap.add_argument("--url", default="")
    args = ap.parse_args(argv)
    if args.selftest:
        return selftest()
    entries = load()
    if args.ingest_issue:
        entries, added = ingest_issue(entries, args.number, args.login, args.title,
                                      args.association, args.date, args.url)
        if added:
            save(entries)
        print(f"ingest issue #{args.number}: {'registered pending' if added else 'no registry change'}")
    errors = validate(entries)
    if errors:
        for e in errors:
            print(f"ERROR {e}", file=sys.stderr)
        return 1
    if args.render or args.ingest_issue:
        render_wall(entries)
        print(f"rendered REPORTS.md from {len(entries)} registry entries")
    if args.check:
        wall = WALL.read_text(encoding="utf-8")
        if render_section(entries) not in wall:
            print("ERROR REPORTS.md marked section is out of sync; run --render",
                  file=sys.stderr)
            return 1
        c = counts(entries)
        print(f"auto_record check: {len(entries)} entries, bench={c['bench']} "
              f"(public {c['bench_public']}), sister={c['sister']} "
              f"(public {c['sister_public']}), pending={c['pending']}, wall in sync")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
