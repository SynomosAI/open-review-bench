"""Turn a plain-text note into a dispute line, so disagreeing does not require writing JSON.

The dispute register from round 11 is correct and almost unusable. To file one you had to produce a
JSON object with a digest you computed yourself, a rule digest you looked up in another file, and a
report digest that had to match bytes you may not have hashed before. That is the cost of a person who
already agrees with the design. It is not the cost of a person who thinks a row is wrong -- and the
second person is the one the register exists for.

So this reads a five-line note instead:

    row: st-c6e454
    raised by: A. Reviewer
    on: 2026-12-08
    rules: R21, R44
    claim: this row passes on a machine whose zone is not the zone the report names, and the report
      says nothing about it
    evidence: acceptance_report.json
    evidence: reports/ORB-REPORT-0001.json
    answer: open
    why: nobody has looked at it yet

and does the arithmetic: hashes every evidence file, looks up the rule digest in force for each rule,
pairs the report with its signature, assigns the next id, and then hands the result to the same
checker the register has always used. If the note is wrong it says which line, in the note's own
words -- not in JSON's.

Nothing about the strictness changes. A converted note that the register would refuse is refused here
too, before it is written.

  python dispute/from_note.py dispute/TEMPLATE.txt                 # print the line, write nothing
  python dispute/from_note.py dispute/TEMPLATE.txt --append        # append it to the register
  python dispute/from_note.py dispute/TEMPLATE.txt --selftest      # this file's own cases
"""

import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import dispute as core  # noqa: E402  the register's own rules, not a copy of them

KEYS = ("row", "raised by", "on", "rules", "claim", "evidence", "answer", "why")
MULTI = ("claim", "evidence")


def read_note(path):
    """A tiny reader: 'key: value' starts a field, an indented or unprefixed line continues it."""
    fields = {}
    order = []
    cur = None
    with open(path, encoding="utf-8") as f:
        for raw in f:
            line = raw.rstrip("\n")
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            low = line.lower()
            hit = None
            for k in KEYS:
                if low.startswith(k + ":"):
                    hit = k
                    break
            if hit:
                cur = hit
                if hit not in fields:
                    fields[hit] = []
                    order.append(hit)
                rest = line.split(":", 1)[1].strip()
                if rest:
                    fields[hit].append(rest)
            elif cur:
                fields[cur].append(line.strip())
    out = {}
    for k, parts in fields.items():
        if k in MULTI:
            out[k] = [p for p in parts if p]
        else:
            out[k] = " ".join(parts).strip()
    return out


def split_evidence(parts):
    """One path per line, or several separated by commas -- both are what people actually type."""
    out = []
    for p in parts:
        for piece in p.split(","):
            piece = piece.strip()
            if piece:
                out.append(piece)
    return out


def build(note, root=None, shas=None, next_id="disp.0001"):
    """The note as a register record, or the list of things wrong with the note."""
    root = root or ROOT
    shas = core.rule_shas() if shas is None else shas
    problems = []
    for k in KEYS:
        if k not in note:
            problems.append("the note has no '%s:' line" % k)
    if problems:
        return None, problems

    evidence = []
    for p in split_evidence(note["evidence"]):
        full = os.path.join(root, p)
        if not os.path.isfile(full):
            problems.append("evidence '%s' is not in the tree; the note and the file disagree about "
                            "what exists" % p)
            continue
        evidence.append({"path": p.replace("\\", "/"), "sha256": core.sha_of(full),
                         "what": "named in the note"})

    rules = []
    for rid in [r.strip() for r in note["rules"].replace(";", ",").split(",") if r.strip()]:
        if rid not in shas:
            problems.append("rule '%s' is not in the requirement register" % rid)
            continue
        rules.append({"id": rid, "sha256": shas[rid]})

    report = None
    for e in evidence:
        if e["path"].lower().endswith(".json") and os.path.isfile(
                os.path.join(root, e["path"] + ".sig")):
            report = e
            break
    if report is None:
        problems.append("no evidence line points at a report with a .sig beside it, so there is no "
                        "kept copy for the dispute to stand on")

    keeps = None
    if report is not None:
        keeps = {"report": report["path"], "sha256": report["sha256"],
                 "signature": report["path"] + ".sig"}

    answer = {"status": note["answer"].strip(), "text": note["why"].strip()}

    rec = {"id": next_id, "on": note["on"].strip(), "raised_by": note["raised by"].strip(),
           "row": note["row"].strip(), "claim": " ".join(note["claim"]).strip(),
           "evidence": evidence, "rules": rules, "keeps": keeps, "answer": answer}
    if problems:
        return None, problems
    checked = core.check_dispute(rec, shas, root)
    return (rec, []) if not checked else (None, checked)


def next_id(register=None):
    rows = core.read_rows(register or core.REGISTER)
    top = 0
    for _, r in rows:
        if isinstance(r, dict):
            s = str(r.get("id") or "")
            if s.startswith("disp.") and s[5:].isdigit():
                top = max(top, int(s[5:]))
    return "disp.%04d" % (top + 1)


def selftest():
    checks = []
    tmp = os.path.join(HERE, "_st")
    if not os.path.isdir(tmp):
        os.makedirs(tmp)
    rep = os.path.join(tmp, "report.json")
    with open(rep, "w", encoding="utf-8", newline="\n") as f:
        f.write('{"report_id": "ORB-REPORT-0001"}\n')
    with open(rep + ".sig", "w", encoding="utf-8", newline="\n") as f:
        f.write("sig\n")
    rep_rel = os.path.relpath(rep, ROOT).replace("\\", "/")
    shas = {"R21": "a" * 64, "R44": "b" * 64}

    def note(**over):
        base = {"row": "st-c6e454", "raised by": "a reviewer", "on": "2026-12-08",
                "rules": "R21, R44",
                "claim": ["this row passes on a machine whose zone is not the zone the report names"],
                "evidence": [rep_rel], "answer": "open", "why": "nobody has looked at it yet"}
        base.update(over)
        return base

    def run(label, n, expect):
        rec, problems = build(n, ROOT, shas)
        joined = " | ".join(problems)
        checks.append((label, (rec is not None and not problems) if expect == "ok"
                       else expect in joined))

    run("a five-line note becomes a record with its digests filled in", note(), "ok")
    run("a note with no row is refused", note(row=""), "names no row")
    run("a note naming a rule the register does not have is refused",
        note(rules="R99999"), "not in the requirement register")
    run("a note pointing at a file that is not in the tree is refused",
        note(evidence=["dispute/nowhere.json"]), "not in the tree")
    run("a note with no report beside a signature is refused",
        note(evidence=["dispute/from_note.py"]), "kept copy")
    run("a claim too short to answer is refused",
        note(claim=["wrong"]), "too short")
    run("an answer saying the evidence was deleted is refused",
        note(answer="answered", why="the evidence was deleted after the call"), "deleted")

    good, _ = build(note(), ROOT, shas)
    checks.append(("the converted record carries the digest of the bytes it names",
                   good["evidence"][0]["sha256"] == core.sha_of(rep)))
    checks.append(("the converted record carries the rule digest in force",
                   good["rules"][0]["sha256"] == shas["R21"]))
    checks.append(("the report and its signature are paired automatically",
                   good["keeps"]["signature"].endswith(".sig")))

    import shutil
    shutil.rmtree(tmp, ignore_errors=True)
    failed = [l for l, c in checks if not c]
    for l, c in checks:
        print("  %s %s" % ("ok  " if c else "FAIL", l))
    print("%d/%d checks" % (len(checks) - len(failed), len(checks)))
    return 1 if failed else 0


def main(argv):
    args = argv[1:]
    if not args:
        print(__doc__)
        return 0
    if "--selftest" in args:
        return selftest()
    path = [a for a in args if not a.startswith("--")]
    if not path:
        print("which note? give the path to a filled-in copy of dispute/TEMPLATE.txt")
        return 2
    note = read_note(path[0])
    rec, problems = build(note, ROOT, core.rule_shas(), next_id())
    if problems:
        print("this note would be refused, and the register would say why:")
        for p in problems:
            print("  " + p)
        print("nothing was written.")
        return 1
    line = json.dumps(rec, ensure_ascii=False, sort_keys=True)
    if "--append" in args:
        with open(core.REGISTER, "a", encoding="utf-8", newline="\n") as f:
            f.write(line + "\n")
        print("appended %s to dispute/disputes.jsonl" % rec["id"])
        print(line)
        return 0
    print(line)
    print("")
    print("not written. To file it: python dispute/from_note.py %s --append" % path[0])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))