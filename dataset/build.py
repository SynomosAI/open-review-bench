"""The bench's own records as a dataset somebody else can load.

A dataset is not a claim that the numbers are good. It is a file with a schema, a hash
and a card that says what the numbers cannot be used for. This module exports three
tables that already exist in the tree - the stations of one run, the requirements with
the hash of the file each one binds, and the limits the bench admits to - and refuses to
publish a table that does not trace back to the record it came from.

    python dataset/build.py --render    # write the tables, the manifest and the card check
    python dataset/build.py --check     # do the files on disk still say what the record says
    python dataset/build.py --selftest  # the refusals, one by one

The card is hand-written prose; this file only checks that it is still true: it must keep
the section that says what the dataset cannot support, and it may not claim a use that no
receipt backs.
"""

import argparse
import csv
import hashlib
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DS = os.path.join(ROOT, "dataset")

STATION_COLUMNS = ["id", "station", "status", "detail"]
REQUIREMENT_COLUMNS = ["id", "deliverable", "sha256", "verdict", "command"]
LIMIT_COLUMNS = ["id", "owner", "statement"]

STATUSES = {"PASS", "FAIL", "NOT_APPLICABLE", "UNKNOWN", "BLOCKED"}
CARD_HEADING = "## What this dataset cannot support"
NO_REUSE = "No outside party has used this dataset"


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def sha256_bytes(raw):
    return hashlib.sha256(raw).hexdigest()


def source_report(root):
    return read_json(os.path.join(root, "acceptance_report.json"))


def source_requirements(root):
    return read_json(os.path.join(root, "requirements", "requirements.json"))["requirements"]


def source_limits(root):
    return read_json(os.path.join(root, "trust", "registry.json"))["limits"]


def receipts(root):
    path = os.path.join(root, "claims", "outside_receipts.jsonl")
    if not os.path.exists(path):
        return 0
    with open(path, encoding="utf-8") as f:
        return sum(1 for line in f if line.strip())


def station_rows(root):
    rep = source_report(root)
    return [{"id": s["id"], "station": s["station"], "status": s["status"],
             "detail": (s.get("detail") or "").replace("\n", " ")} for s in rep["stations"]], rep


def requirement_rows(root):
    out = []
    for r in source_requirements(root):
        out.append({"id": r["id"], "deliverable": r["deliverable"].replace("\\", "/"),
                    "sha256": r.get("sha256") or "", "verdict": r.get("verdict") or "",
                    "command": r.get("command") or ""})
    return out


def limit_rows(root):
    return [{"id": l["id"], "owner": l.get("owner") or "", "statement": l["statement"]}
            for l in source_limits(root)]


def to_csv(columns, rows):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=columns, lineterminator="\n")
    w.writeheader()
    for row in rows:
        w.writerow({k: row.get(k, "") for k in columns})
    return buf.getvalue().encode("utf-8")


def problems(manifest, tables, card, root=None, disk=None):
    """Everything wrong with a dataset, said one sentence at a time.

    manifest: the DATASET.json document. tables: {name: bytes}. card: the card text.
    root: where to read the files a requirement binds, or None to skip that check.
    """
    out = []
    if manifest.get("schema") != "orb-dataset/1":
        out.append("the manifest does not say schema orb-dataset/1")
    if not (manifest.get("source") or {}).get("commit"):
        out.append("the manifest names no commit, so a reader cannot say which tree this is")
    counts = manifest.get("counts") or {}
    for name, cols in (("stations", STATION_COLUMNS), ("requirements", REQUIREMENT_COLUMNS),
                       ("limits", LIMIT_COLUMNS)):
        if name not in tables:
            out.append("%s.csv is not in the dataset" % name)
            continue
        body = tables[name].decode("utf-8")
        header = body.splitlines()[0].split(",") if body.splitlines() else []
        if header != cols:
            out.append("%s.csv columns are %s, not %s" % (name, header, cols))
        rows = list(csv.DictReader(io.StringIO(body)))
        if counts.get(name) != len(rows):
            out.append("%s.csv holds %d rows and the manifest says %s"
                       % (name, len(rows), counts.get(name)))
        if name == "stations":
            for r in rows:
                if r["status"] not in STATUSES:
                    out.append("station %s has status %s, which is not one of the five words"
                               % (r["id"], r["status"]))
                    break
            ids = [r["id"] for r in rows]
            if len(set(ids)) != len(ids):
                out.append("two station rows carry the same id")
        if name == "requirements":
            for r in rows:
                if not r["verdict"]:
                    out.append("requirement %s has no verdict" % r["id"])
                    break
                if not r["sha256"]:
                    out.append("requirement %s binds no hash" % r["id"])
                    break
                if root:
                    path = os.path.join(root, r["deliverable"])
                    if not os.path.exists(path):
                        out.append("requirement %s binds %s, which is not in the tree"
                                   % (r["id"], r["deliverable"]))
                        break
                    with open(path, "rb") as f:
                        # requirements/ hashes the bytes with line endings normalised, so a
                        # file that came back from a Windows checkout still matches its row.
                        if sha256_bytes(f.read().replace(b"\r\n", b"\n")) != r["sha256"]:
                            out.append("requirement %s binds %s, and the file no longer hashes "
                                       "to the value the row publishes" % (r["id"], r["deliverable"]))
                            break
    if CARD_HEADING not in card:
        out.append("the card has no '%s' section" % CARD_HEADING)
    else:
        tail = card.split(CARD_HEADING, 1)[1]
        bullets = [l for l in tail.splitlines() if l.strip().startswith("- ")]
        if len(bullets) < 3:
            out.append("the 'cannot support' section lists %d thing(s); three is the floor "
                       "for a dataset that only one operator has touched" % len(bullets))
    reuse = manifest.get("reuse") or {}
    if not reuse.get("outside_receipts") and NO_REUSE not in card:
        out.append("nothing records an outside use, so the card must say '%s'" % NO_REUSE)
    if (reuse.get("outside_receipts") or 0) > 0 and "used_by" not in manifest:
        out.append("the manifest claims receipts but names no used_by entry to check")
    if disk is not None:
        for name, raw in tables.items():
            if name in disk and disk[name] != raw:
                out.append("%s.csv on disk is not the bytes this check was handed" % name)
    return out


def build(root=ROOT):
    rows_s, rep = station_rows(root)
    rows_r = requirement_rows(root)
    rows_l = limit_rows(root)
    tables = {
        "stations": to_csv(STATION_COLUMNS, rows_s),
        "requirements": to_csv(REQUIREMENT_COLUMNS, rows_r),
        "limits": to_csv(LIMIT_COLUMNS, rows_l),
    }
    commit = ""
    head = os.path.join(root, ".git", "HEAD")
    if os.path.exists(head):
        import subprocess
        commit = subprocess.run(["git", "-C", root, "rev-parse", "HEAD"],
                                capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.strip()
    manifest = {
        "schema": "orb-dataset/1",
        "built_at": rep.get("at") or "",
        "source": {"commit": commit, "run": (rep.get("binding") or {}).get("run"),
                   "stations": rep.get("total")},
        "counts": {"stations": len(rows_s), "requirements": len(rows_r), "limits": len(rows_l)},
        "files": [{"path": "dataset/%s.csv" % n, "rows": len(tables[n].decode("utf-8").splitlines()) - 1,
                   "sha256": sha256_bytes(tables[n])} for n in ("stations", "requirements", "limits")],
        "reuse": {"outside_receipts": receipts(root)},
        "used_by": [],
        "used_by_note": "no outside use of this dataset is recorded; the receipts counted under reuse are outside reruns of the bench and sister repositories, registered in claims/outside_receipts.jsonl, not uses of these tables",
        "license": "the tables repeat the repository's records; the licence is the repository's",
    }
    return tables, manifest


def write(root, tables, manifest):
    os.makedirs(os.path.join(root, "dataset"), exist_ok=True)
    for name, raw in tables.items():
        with open(os.path.join(root, "dataset", name + ".csv"), "wb") as f:
            f.write(raw)
    with open(os.path.join(root, "dataset", "DATASET.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")


def load_disk(root):
    tables, disk = {}, {}
    for name in ("stations", "requirements", "limits"):
        p = os.path.join(root, "dataset", name + ".csv")
        if os.path.exists(p):
            with open(p, "rb") as f:
                tables[name] = disk[name] = f.read()
    p = os.path.join(root, "dataset", "DATASET.json")
    manifest = read_json(p) if os.path.exists(p) else {}
    cp = os.path.join(root, "dataset", "CARD.md")
    card = open(cp, encoding="utf-8").read() if os.path.exists(cp) else ""
    return manifest, tables, card


def check(root=ROOT, quiet=False):
    manifest, tables, card = load_disk(root)
    issues = problems(manifest, tables, card, root=root, disk=tables)
    if not quiet:
        if issues:
            for i in issues:
                print("  " + i)
        else:
            print("dataset: %d stations, %d requirements, %d limits, 0 problem(s)"
                  % (manifest["counts"]["stations"], manifest["counts"]["requirements"],
                     manifest["counts"]["limits"]))
    return issues


def selftest():
    tables, manifest = build()
    card = open(os.path.join(ROOT, "dataset", "CARD.md"), encoding="utf-8").read()
    checks = {}

    checks["the dataset in the tree passes"] = not problems(manifest, tables, card, root=ROOT)

    def broken(mutate_manifest=None, mutate_tables=None, mutate_card=None):
        m = json.loads(json.dumps(manifest))
        t = dict(tables)
        c = card
        if mutate_manifest:
            mutate_manifest(m)
        if mutate_tables:
            mutate_tables(t)
        if mutate_card:
            c = mutate_card(c)
        return problems(m, t, c, root=ROOT)

    checks["a station with a sixth status word is refused"] = bool(broken(mutate_tables=lambda t: t.update(
        stations=t["stations"].replace(b",PASS,", b",GREAT,"))))

    def drop_row(t):
        lines = t["requirements"].decode("utf-8").splitlines()
        t["requirements"] = ("\n".join(lines[:-1]) + "\n").encode("utf-8")
    checks["a dropped row is refused because the count moves"] = bool(broken(mutate_tables=drop_row))

    def swap_hash(t):
        t["requirements"] = t["requirements"].replace(b"R1,", b"R1,", 1)
        body = t["requirements"].decode("utf-8").splitlines()
        cells = body[1].split(",")
        cells[2] = "0" * 64
        body[1] = ",".join(cells)
        t["requirements"] = ("\n".join(body) + "\n").encode("utf-8")
    checks["a requirement whose hash no longer matches its file is refused"] = bool(
        broken(mutate_tables=swap_hash))

    def blank_verdict(t):
        body = t["requirements"].decode("utf-8").splitlines()
        cells = body[1].split(",")
        cells[3] = ""
        body[1] = ",".join(cells)
        t["requirements"] = ("\n".join(body) + "\n").encode("utf-8")
    checks["a requirement with no verdict is refused"] = bool(broken(mutate_tables=blank_verdict))

    def rename_column(t):
        t["limits"] = t["limits"].replace(b"id,owner,statement", b"id,who,statement", 1)
    checks["a renamed column is refused"] = bool(broken(mutate_tables=rename_column))

    checks["a manifest with no commit is refused"] = bool(
        broken(mutate_manifest=lambda m: m["source"].update({"commit": ""})))
    checks["a manifest with another schema name is refused"] = bool(
        broken(mutate_manifest=lambda m: m.update({"schema": "orb-dataset/2"})))
    checks["a count that disagrees with the rows is refused"] = bool(
        broken(mutate_manifest=lambda m: m["counts"].update({"stations": m["counts"]["stations"] + 1})))
    checks["a card that drops the limits section is refused"] = bool(
        broken(mutate_card=lambda c: c.replace(CARD_HEADING, "## Limits")))
    checks["a card with fewer than three limits is refused"] = bool(
        broken(mutate_card=lambda c: c.split(CARD_HEADING)[0] + CARD_HEADING + "\n\n- one thing\n"))
    checks["a card silent about outside use is refused"] = bool(
        broken(mutate_manifest=lambda m: m["reuse"].update({"outside_receipts": 0}),
               mutate_card=lambda c: c.replace(NO_REUSE, "Readers have found it useful")))

    def claim_receipt(m):
        m["reuse"]["outside_receipts"] = 1
        m.pop("used_by", None)
    checks["a claimed receipt with no used_by entry is refused"] = bool(
        broken(mutate_manifest=claim_receipt))
    ok = sum(1 for v in checks.values() if v)
    for k, v in checks.items():
        print(("  ok   " if v else "  FAIL ") + k)
    print("%d/%d checks" % (ok, len(checks)))
    return ok == len(checks)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--root", default=ROOT)
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if a.render:
        tables, manifest = build(a.root)
        write(a.root, tables, manifest)
        print("dataset: %d stations, %d requirements, %d limits -> dataset/"
              % (manifest["counts"]["stations"], manifest["counts"]["requirements"],
                 manifest["counts"]["limits"]))
        return
    issues = check(a.root)
    sys.exit(1 if issues else 0)


if __name__ == "__main__":
    main()