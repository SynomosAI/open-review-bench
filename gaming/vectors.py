"""The attacks that would make this bench look better than it is - and honestly, what catches them.

Most anti-gaming documents are written as if the answer is always "we detect it". This one is a
table with two columns that matter: the attack, and the thing that actually catches it. Where
nothing does, the row says `caught_by: null` and the `risk` field has to state the cost. The list
of nulls is the interesting part of this file, and it is published rather than discovered by a
reader later.

The only mechanical rule: **a row that claims coverage must point at something that exists.**
If `caught_by` names a path or a command, both must be real; a citation of a check that was deleted
fails the check. Nulls are allowed and must carry a risk note.

    python gaming/vectors.py            # the table
    python gaming/vectors.py --check    # coverage claims point at real files
    python gaming/vectors.py --json
    python gaming/vectors.py --selftest

Exit codes: 0 ok, 2 a coverage claim points at nothing, 3 the file cannot be read.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
VECTORS = os.path.join(HERE, "vectors.json")


def problems(data, root):
    out = []
    rows = data.get("vectors", [])
    ids = [r.get("id") for r in rows]
    if len(set(ids)) != len(ids):
        out.append("duplicate vector ids")
    for r in rows:
        who = r.get("id") or "unnamed vector"
        if str(r.get("attack") or "").strip() == "":
            out.append("%s: no attack stated" % who)
        cb = r.get("caught_by")
        if cb is None:
            if str(r.get("risk") or "").strip() == "":
                out.append("%s: uncovered, and no risk note" % who)
            continue
        path = cb.get("path")
        command = (cb.get("command") or "").strip()
        if not path:
            out.append("%s: caught_by without a path" % who)
            continue
        if not os.path.exists(os.path.join(root, path)):
            out.append("%s: points at %s, which does not exist" % (who, path))
        if not command:
            out.append("%s: caught_by without a command" % who)
    return out


def render(data):
    rows = data.get("vectors", [])
    open_rows = [r for r in rows if r.get("caught_by") is None]
    lines = ["| attack | caught by | why / risk |", "|---|---|---|"]
    for r in rows:
        cb = r.get("caught_by")
        where = ("`%s` - `%s`" % (cb["path"], cb["command"])) if cb else "**nothing today**"
        why = (r.get("why") if cb else r.get("risk")) or ""
        lines.append("| %s | %s | %s |" % (r.get("attack"), where, why.replace("|", "/")))
    lines += ["", "%d attacks named, %d with no detector today:" % (len(rows), len(open_rows))]
    for r in open_rows:
        lines.append("- `%s` - %s" % (r.get("id"), r.get("attack")))
    lines += ["", data.get("note", "")]
    return "\n".join(lines)


def as_json(data, root):
    rows = data.get("vectors", [])
    return json.dumps({
        "tool": "gaming/vectors.py",
        "vectors": len(rows),
        "covered": len([r for r in rows if r.get("caught_by")]),
        "uncovered": [r.get("id") for r in rows if r.get("caught_by") is None],
        "problems": problems(data, root),
    }, sort_keys=True, ensure_ascii=False, indent=2) + "\n"


def selftest():
    root = os.path.dirname(HERE)
    checks = {}
    ok_row = {"id": "a", "attack": "x",
              "caught_by": {"path": "acceptance.py", "command": "python acceptance.py"}, "why": "y"}
    checks["a_real_path_passes"] = problems({"vectors": [ok_row]}, root) == []
    ghost = json.loads(json.dumps(ok_row))
    ghost["caught_by"]["path"] = "no/such/check.py"
    checks["a_ghost_path_fails"] = bool(problems({"vectors": [ghost]}, root))
    no_cmd = json.loads(json.dumps(ok_row))
    no_cmd["caught_by"]["command"] = ""
    checks["a_command_is_required"] = bool(problems({"vectors": [no_cmd]}, root))
    checks["an_uncovered_row_with_a_risk_note_passes"] = problems(
        {"vectors": [{"id": "b", "attack": "y", "caught_by": None, "risk": "costs x"}]}, root) == []
    checks["an_uncovered_row_without_a_risk_note_fails"] = bool(problems(
        {"vectors": [{"id": "c", "attack": "y", "caught_by": None}]}, root))
    dup = json.loads(json.dumps({"vectors": [ok_row, ok_row]}))
    checks["a_duplicate_id_fails"] = bool(problems(dup, root))
    here = json.load(open(VECTORS, encoding="utf-8"))
    checks["the_shipped_file_is_clean"] = problems(here, root) == []
    open_ids = sorted(r["id"] for r in here["vectors"] if r.get("caught_by") is None)
    # 老名字是 four_known_gaps_are_named；g6 在 2026-12-03 补上真实检查后只剩三条，
    # 所以这里改成按 id 点名，而不是按条数——条数会随修复自己变小，点名不会。
    checks["the_open_gaps_are_the_one_named"] = open_ids == ["g9"]
    ok = all(checks.values())
    print(json.dumps({"ok": ok, "checks": checks}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    try:
        data = json.load(open(VECTORS, encoding="utf-8"))
    except (OSError, ValueError) as e:
        print("cannot read %s: %s" % (VECTORS, e))
        return 3
    root = os.path.dirname(HERE)
    if a.json:
        sys.stdout.write(as_json(data, root))
        return 0
    bad = problems(data, root)
    if a.check:
        for b in bad:
            print("FAIL " + b)
        if bad:
            return 2
        print("%d attacks, %d covered by a real check"
              % (len(data.get("vectors", [])),
                 len([r for r in data.get("vectors", []) if r.get("caught_by")])))
        return 0
    print(render(data))
    return 0


if __name__ == "__main__":
    sys.exit(main())
