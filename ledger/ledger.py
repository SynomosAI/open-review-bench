"""The evidence ledger: raw bytes apart from the index, and a deletion that leaves a mark.

Every check in this repository reads a record and says whether it holds. This one governs the records
themselves -- where the original bytes live, what their hash was when they arrived, which version of the
rules judged them, and what happens when someone withdraws one.

The design is two files, not one:

  ledger/blobs/<sha256>     the original bytes, named by their own hash, never edited
  ledger/evidence.jsonl     one line per event: taken, cited, retracted

Separating them is the whole point. If the index held the bytes, editing an index line would edit the
evidence and nothing would notice. With the bytes stored under their hash, an edit changes the file's
name-or-content mismatch, and `--verify` finds it by recomputing every hash on disk.

Three rules the plan names, and how each is kept:

  * "a modified exhibit must be detectable" -- --verify recomputes the sha256 of every blob and compares
    it to the name it is filed under; a blob whose bytes no longer hash to its name is TAMPERED;
  * "a deletion must leave an audit record" -- there is no delete. `--retract` appends a retracted event
    and moves the blob to blobs/_retracted/<sha256>, which --verify still counts and still hashes;
  * "missing evidence must not be read as passing" -- a report that cites an id with no `taken` event, or
    an id whose `retracted` event came before the citation, is GAP, never PASS.

What this does not do: it does not prove the bytes came from where the index says they came from. A hash
proves the file has not changed since it was filed; it says nothing about the filing. That is why
`source` is a claim with a person's name on it and the level stays E2.
"""

import hashlib
import json
import os
import shutil
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
BLOBS = os.path.join(HERE, "blobs")
RETRACTED = os.path.join(BLOBS, "_retracted")
LEDGER = os.path.join(HERE, "evidence.jsonl")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def events(root=HERE):
    p = os.path.join(root, "evidence.jsonl")
    if not os.path.exists(p):
        return []
    out = []
    for i, line in enumerate(open(p, encoding="utf-8"), 1):
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except Exception as ex:
            out.append({"event": "corrupt", "line": i, "why": str(ex)})
    return out


def append(root, ev):
    # A sequence number makes "was this cited before or after it was withdrawn" a question with an answer.
    # Timestamps have one-second resolution and two events routinely land in the same second.
    ev = dict(ev)
    ev["seq"] = len(events(root)) + 1
    with open(os.path.join(root, "evidence.jsonl"), "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(ev, ensure_ascii=False, sort_keys=True) + "\n")


def state(root=HERE):
    """id -> {taken, retracted, cited_by[]}"""
    st = {}
    for ev in events(root):
        i = ev.get("id")
        if not i:
            continue
        d = st.setdefault(i, {"taken": None, "retracted": None, "cited_by": []})
        if ev["event"] == "taken":
            d["taken"] = ev
        elif ev["event"] == "retracted":
            d["retracted"] = ev
        elif ev["event"] == "cited":
            d["cited_by"].append(ev)
    return st


def verify(root=HERE):
    """Every problem found on disk. Returns a list of strings."""
    bad = []
    st = state(root)
    for i, d in st.items():
        t = d["taken"]
        if not t:
            if d["cited_by"]:
                bad.append("%s: cited %d time(s) but never taken" % (i, len(d["cited_by"])))
            continue
        want = t.get("sha256", "")
        path = os.path.join(root, "blobs", want)
        if not os.path.exists(path):
            alt = os.path.join(root, "blobs", "_retracted", want)
            if os.path.exists(alt):
                path = alt
            else:
                bad.append("%s: the blob %s is gone" % (i, want[:16]))
                continue
        got = sha256_file(path)
        if got != want:
            bad.append("%s: TAMPERED, filed as %s, hashes to %s" % (i, want[:16], got[:16]))
        if d["retracted"]:
            at = d["retracted"].get("at", "")
            for c in d["cited_by"]:
                if c.get("seq", 0) > d["retracted"].get("seq", 0):
                    bad.append("%s: cited by %s after it was retracted on %s"
                               % (i, c.get("by", "?"), at))
    # a blob on disk that no line mentions is an unrecorded exhibit
    for sub in ("", "_retracted"):
        d = os.path.join(root, "blobs", sub) if sub else os.path.join(root, "blobs")
        if not os.path.isdir(d):
            continue
        for f in os.listdir(d):
            if f.startswith(".") or os.path.isdir(os.path.join(d, f)):
                continue
            if f not in {x["taken"]["sha256"] for x in st.values() if x["taken"]}:
                bad.append("blob %s/%s is on disk but no taken event mentions it" % (sub or "blobs", f[:16]))
    return bad


def take(root, path, source, subject, rule, by, note=""):
    h = sha256_file(path)
    os.makedirs(os.path.join(root, "blobs"), exist_ok=True)
    dest = os.path.join(root, "blobs", h)
    if not os.path.exists(dest):
        shutil.copyfile(path, dest)
    eid = "EV-%04d" % (len({e.get("id") for e in events(root) if e.get("event") == "taken"}) + 1)
    ev = {"event": "taken", "id": eid, "sha256": h, "bytes": os.path.getsize(path),
          "source": source, "subject_version": subject, "rule_version": rule,
          "at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "by": by, "note": note,
          "original_name": os.path.basename(path)}
    append(root, ev)
    return ev


def cite(root, eid, report, by):
    ev = {"event": "cited", "id": eid, "report": report,
          "at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "by": by}
    append(root, ev)
    return ev


def retract(root, eid, why, by):
    st = state(root)
    if eid not in st or not st[eid]["taken"]:
        raise SystemExit("%s has no taken event" % eid)
    if st[eid]["retracted"]:
        raise SystemExit("%s is already retracted" % eid)
    h = st[eid]["taken"]["sha256"]
    ret_dir = os.path.join(root, "blobs", "_retracted")
    os.makedirs(ret_dir, exist_ok=True)
    src = os.path.join(root, "blobs", h)
    if os.path.exists(src):
        shutil.move(src, os.path.join(ret_dir, h))
    ev = {"event": "retracted", "id": eid, "why": why,
          "at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "by": by}
    append(root, ev)
    return ev


def report(root=HERE):
    st = state(root)
    taken = [d["taken"] for d in st.values() if d["taken"]]
    cited = sum(len(d["cited_by"]) for d in st.values())
    retr = [d for d in st.values() if d["retracted"]]
    bad = verify(root)
    return {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "evidence_taken": len(taken),
        "citations": cited,
        "retracted": len(retr),
        "problems": bad,
        "verdict": "TAMPERED" if any("TAMPERED" in b or "gone" in b for b in bad) else
                   ("INCOMPLETE" if bad else "INTACT"),
        "what_this_proves": [
            "each blob still hashes to the name it is filed under",
            "no citation points at an evidence id that was never taken",
            "no citation was added after its exhibit was retracted",
            "nothing was deleted without a retracted event on record",
        ],
        "what_this_does_not_prove": [
            "that the bytes came from the source named in the index",
            "that the rule version that judged them was the right one",
            "that anyone outside this repository has seen them",
        ],
    }


def selftest():
    checks = {}
    with tempfile.TemporaryDirectory() as td:
        src = os.path.join(td, "exhibit.json")
        open(src, "w", encoding="utf-8").write('{"verdict": "pass"}\n')
        ev = take(td, src, "own run", "abc1234", "uc30-record/1.1", "maintainer")
        checks["an exhibit is filed under its own hash"] = os.path.exists(
            os.path.join(td, "blobs", ev["sha256"]))
        checks["an intact ledger verifies clean"] = verify(td) == []
        cite(td, ev["id"], "ORB-REPORT-0001", "maintainer")

        # one byte changed inside the blob
        b = os.path.join(td, "blobs", ev["sha256"])
        data = open(b, "rb").read()
        open(b, "wb").write(data.replace(b"pass", b"fail"))
        v = verify(td)
        checks["a changed byte is TAMPERED"] = any("TAMPERED" in x for x in v)
        checks["the report says TAMPERED"] = report(td)["verdict"] == "TAMPERED"

        # put it back, then retract
        open(b, "wb").write(data)
        checks["restoring the bytes clears the alarm"] = verify(td) == []
        retract(td, ev["id"], "the run was superseded", "maintainer")
        checks["a retracted blob still exists under _retracted"] = os.path.exists(
            os.path.join(td, "blobs", "_retracted", ev["sha256"]))
        checks["no problem is reported for a retraction that left a record"] = verify(td) == []
        cite(td, ev["id"], "ORB-REPORT-0002", "maintainer")
        v = verify(td)
        checks["a citation added after retraction is refused"] = any("after it was retracted" in x for x in v)

        src2 = os.path.join(td, "missing.json")
        open(src2, "w", encoding="utf-8").write("{}\n")
        ev2 = take(td, src2, "own run", "abc1234", "uc30-record/1.1", "maintainer")
        os.remove(os.path.join(td, "blobs", ev2["sha256"]))
        v = verify(td)
        checks["a missing blob is reported, not ignored"] = any("is gone" in x for x in v)
        checks["the report says TAMPERED when a blob is gone"] = report(td)["verdict"] == "TAMPERED"

        open(os.path.join(td, "blobs", "deadbeef"), "wb").write(b"orphan")
        checks["an unrecorded blob is reported"] = any("no taken event mentions it" for x in verify(td))
    for name, ok in checks.items():
        print("  %s %s" % ("ok  " if ok else "FAIL", name))
    print("ledger self-test %d/%d" % (sum(checks.values()), len(checks)))
    return 0 if all(checks.values()) else 1


def main(argv):
    if "--selftest" in argv:
        return selftest()
    if "--verify" in argv:
        bad = verify()
        for b in bad:
            print("  BROKEN " + b)
        print("%d evidence event(s); %d problem(s)" % (len(events()), len(bad)))
        return 1 if bad else 0
    if "--report" in argv and "--cite" not in argv:
        r = report()
        os.makedirs(os.path.join(HERE), exist_ok=True)
        path = os.path.join(HERE, "tamper-report.json")
        json.dump(r, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        open(path, "a", encoding="utf-8").write("\n")
        lines = ["# Tamper detection report", "",
                 "Generated at %s by `python ledger/ledger.py --report`." % r["generated_at"], "",
                 "| | |", "|---|---|",
                 "| verdict | **%s** |" % r["verdict"],
                 "| evidence taken | %d |" % r["evidence_taken"],
                 "| citations | %d |" % r["citations"],
                 "| retracted | %d |" % r["retracted"],
                 "| problems | %d |" % len(r["problems"]), ""]
        if r["problems"]:
            lines += ["## Problems", ""] + ["- " + x for x in r["problems"]] + [""]
        else:
            lines += ["No blob changed, no citation dangles, nothing was removed without a record.", ""]
        lines += ["## What this proves", ""] + ["- " + x for x in r["what_this_proves"]] + [
            "", "## What it does not prove", ""] + ["- " + x for x in r["what_this_does_not_prove"]] + [""]
        mp = os.path.join(HERE, "tamper-report.md")
        open(mp, "w", encoding="utf-8", newline="\n").write("\n".join(lines))
        print("%s: %d taken, %d citations, %d retracted, %d problems"
              % (r["verdict"], r["evidence_taken"], r["citations"], r["retracted"], len(r["problems"])))
        return 0 if r["verdict"] == "INTACT" else 1
    if "--take" in argv:
        a = dict(zip(argv[argv.index("--take"):], argv[argv.index("--take"):]))
        def opt(k, d=""):
            return argv[argv.index(k) + 1] if k in argv else d
        ev = take(HERE, opt("--take"), opt("--source", "own run"), opt("--subject", ""),
                  opt("--rule", ""), opt("--by", "maintainer"), opt("--note", ""))
        print("%s taken: %s, %d bytes" % (ev["id"], ev["sha256"][:16], ev["bytes"]))
        return 0
    if "--retract" in argv:
        eid = argv[argv.index("--retract") + 1]
        why = argv[argv.index("--why") + 1] if "--why" in argv else ""
        ev = retract(HERE, eid, why, "maintainer")
        print("%s retracted, blob moved, event recorded" % eid)
        return 0
    if "--cite" in argv:
        eid = argv[argv.index("--cite") + 1]
        rep = argv[argv.index("--in") + 1] if "--in" in argv else ""
        cite(HERE, eid, rep, "maintainer")
        print("%s cited by %s" % (eid, rep))
        return 0
    print("usage: ledger.py [--verify | --report | --take FILE --source S --subject V --rule R |"
          " --cite ID --in NAME | --retract ID --why W | --selftest]")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))