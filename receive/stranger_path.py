#!/usr/bin/env python3
"""Can the invitation actually be executed by someone who is not us?

The letter (`outreach/review-request.md`) asks a stranger for two commands and one line. Until
2026-12-03 nobody had checked that the two commands, run in a clean copy of the repository by someone
with only `python3`, actually finish and actually produce what the letter says they produce. An
invitation that cannot be executed is a broken ask dressed as a small one.

This file plays the stranger, badly on purpose:

  1. read the letter, take the commands from the code block that contains them - not from a list kept
     here, so the letter cannot drift away from what is tested;
  2. copy the tree into a temporary directory with the local-only directories left out (this machine
     has `_local/`, `_acc/`, `_remote/`, `out/`, `out_nine/`; a clone has none of them);
  3. run each command there with the current interpreter and require exit 0;
  4. build the receipt from the letter's own JSON template, then pass it through
     `receive/ingest.py`'s refusals - accepted, but stamped `second-run-by-us`, because *we* ran it.

What this establishes: the ask is executable, offline of any account, and the receipt shape it asks
for passes our own door. What it does **not** establish: that a stranger did it. The receipt built
here is a dry run by the same operator who wrote the check, it is never appended to the ledger, and
`TRIAL.md` records it as exactly that.

    python receive/stranger_path.py            # run it, print the two results
    python receive/stranger_path.py --check    # exit 2 if the letter's commands fail in a clean copy
    python receive/stranger_path.py --selftest

Exit codes: 0 the ask is executable, 2 it is not, 3 unreadable.
"""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LETTER = os.path.join(ROOT, "outreach", "review-request.md")

LOCAL_ONLY = {"_acc", "_local", "_remote", "out", "out_nine", "out_demo", ".git", "__pycache__"}


def commands(letter_text=None):
    """The commands the letter asks for, read from its first fenced block that holds them."""
    text = letter_text if letter_text is not None else open(LETTER, encoding="utf-8").read()
    for block in re.findall(r"```[a-z]*\n(.*?)```", text, re.S):
        lines = [l.strip() for l in block.strip().splitlines() if l.strip()]
        if lines and all(l.startswith("python") for l in lines):
            return lines
    return []


def receipt_template(letter_text=None):
    text = letter_text if letter_text is not None else open(LETTER, encoding="utf-8").read()
    for block in re.findall(r"```json\n(.*?)```", text, re.S):
        try:
            return json.loads(block)
        except ValueError:
            continue
    return {}


def clean_copy():
    dst = tempfile.mkdtemp(prefix="orb_stranger_")
    skip = LOCAL_ONLY

    def ignore(dirpath, names):
        at_top = os.path.abspath(dirpath) == os.path.abspath(ROOT)
        return [n for n in names if (n in skip if at_top else n == "__pycache__")]

    shutil.copytree(ROOT, dst, dirs_exist_ok=True, ignore=ignore)
    return dst


def run_commands(cmds, cwd):
    """Run each command as written, in order. Returns [(command, returncode, last line)]."""
    out = []
    for c in cmds:
        argv = c.split()
        if argv and argv[0] == "python":
            argv[0] = sys.executable
        r = subprocess.run(argv, cwd=cwd, capture_output=True, text=True, timeout=600)
        tail = ""
        for line in (r.stdout or r.stderr).strip().splitlines()[::-1]:
            t = line.strip()
            # 机器可读输出末尾常是括号行，选最后一行有内容且不是纯括号/逗号的
            if t and t.strip("{}[], ") and not t.startswith(("{", "}")):
                tail = t
                break
        for line in (r.stdout or "").splitlines():
            if '"broken"' in line:
                tail = line.strip()
                break
        out.append((c, r.returncode, tail))
    return out


def make_receipt(template, results):
    """Fill the letter's template as a stranger would, but honestly stamped second-run-by-us."""
    r = dict(template)
    r["reviewer"] = "stranger-path-dry-run-by-us"
    r["affiliation"] = "unaffiliated"
    r["coi"] = "none declared: this run was performed by the maintainer"
    r["scope"] = "ran " + " and ".join(c for c, _rc, _t in results) + " on a clean copy of HEAD"
    r["evidence_source"] = "own run"
    r["review_status"] = "reviewed"
    r["independence"] = "second-run-by-us"
    r["identity"] = {"basis": "organization-domain", "pointer": "example.org"}
    return r


def ingest_refusals(receipt):
    spec = importlib.util.spec_from_file_location(
        "stranger_ingest", os.path.join(HERE, "ingest.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.refusals(receipt)


def check(verbose=True):
    cmds = commands()
    if not cmds:
        print("FAIL the letter asks for no commands; nothing to execute")
        return 2
    dst = clean_copy()
    results = run_commands(cmds, dst)
    ok = True
    for c, rc, tail in results:
        if rc != 0:
            ok = False
            print("FAIL %r exited %d in a clean copy: %s" % (c, rc, tail))
        elif verbose:
            print("ok   %-40s %s" % (c, tail))
    template = receipt_template()
    if not template:
        ok = False
        print("FAIL the letter carries no JSON receipt template")
    else:
        bad = ingest_refusals(make_receipt(template, results))
        if bad:
            ok = False
            for b in bad:
                print("FAIL the receipt the letter asks for would be refused: " + b)
    shutil.rmtree(dst, ignore_errors=True)
    if ok:
        print("the ask is executable in a clean copy with nothing but python3: %d command(s), "
              "receipt accepted as a second run by us (never filed)" % len(cmds))
        return 0
    return 2


def selftest():
    checks = {}
    letter = open(LETTER, encoding="utf-8").read()
    checks["the_letter_names_two_commands"] = len(commands(letter)) == 2
    checks["the_commands_are_the_two_the_receipt_scope_names"] = (
        commands(letter) == ["python linkcheck.py", "python outward_check.py --check"])
    checks["a_letter_with_no_commands_is_empty"] = commands("no block here") == []
    checks["a_letter_with_no_json_template_is_empty"] = receipt_template("no json") == {}
    t = receipt_template(letter)
    checks["the_template_asks_for_an_identity_block"] = "identity" in t
    r = make_receipt(t, [(c, 0, "x") for c in commands(letter)])
    checks["the_dry_run_is_stamped_as_a_second_run_by_us"] = r["independence"] == "second-run-by-us"
    checks["the_dry_run_is_not_independent"] = r["independence"] != "independent"
    checks["our_own_door_accepts_the_shape_it_asks_for"] = ingest_refusals(r) == []
    checks["a_receipt_offering_only_a_username_is_refused"] = bool(
        ingest_refusals(dict(r, identity={"basis": "username-only", "pointer": "alice"})))
    checks["the_scope_names_both_commands"] = (
        "linkcheck.py" in r["scope"] and "outward_check.py" in r["scope"])
    ok = all(checks.values())
    print(json.dumps({"ok": ok, "checks": checks}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


def main(argv=None):
    argv = argv or sys.argv[1:]
    if "--selftest" in argv:
        return selftest()
    if "--check" in argv:
        return check()
    return check()


if __name__ == "__main__":
    raise SystemExit(main())
