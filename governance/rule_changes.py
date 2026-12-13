"""A rule may not change without a version, a reason, and a statement of what it moved.

Every benchmark has a rule: what counts as a pass, which cases are in scope, what a verdict means.
The rule is code, and code changes. The dangerous change is not a bad rule -- it is a rule that
changed quietly, so that a report signed last month is compared against a bar nobody wrote down.

This keeps one register: `governance/rule_changes.json`. Each entry names the rule, the version it
moved to, the digest of the rule file as it stands after the change, the reason in at least eight
words, and what it did to reports already published. `--check` refuses four shapes:

1. the rule file's bytes do not match the last entry -- the rule changed and nobody wrote it down;
2. the versions do not climb -- a rule that goes backwards is a rule being edited to fit a result;
3. an entry with no reason, or a reason shorter than eight words;
4. an entry that says it changed verdicts but does not say which cases, or says "none" while
   listing cases;
5. since round 107, a `reading` that names nothing a reader can open in this tree;
6. since round 109, a sentence whose numbers do not come from the reading it cites -- openable is
   not the same as agreeing;
7. since round 110, a reading that is a record and carries no claim, or a claim the record refuses;
8. since round 111, a claim that queries a field of the writer's choosing -- the field is fixed by the
   kind of record, so that "pick the field that is trivially true" is not a way through.

    python governance/rule_changes.py --check
    python governance/rule_changes.py --selftest
"""
import argparse
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REG = os.path.join(HERE, "rule_changes.json")
# Round 106: the register is a rule too, and a file cannot carry the digest of itself -- adding the entry
# changes the bytes the entry would name. So the register governs itself by *prefix*: an entry about the
# register records the digest of the entries that stood before it, canonically serialised. That is
# checkable from the same file, with no git and no second copy, and it catches the fault that matters:
# an entry edited, inserted or dropped after the fact changes the prefix every later entry was written on.
SELF = "governance/rule_changes.json"


def canonical(entries):
    """One byte string for a list of entries, so a prefix digest does not depend on formatting."""
    return "\n".join(json.dumps(e, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
                     for e in entries).encode("utf-8")


def prefix_digest(entries, index):
    """The digest of every entry before `index`, which is what an entry about the register records."""
    return hashlib.sha256(canonical(entries[:index])).hexdigest()


def load(path=None):
    with open(path or REG, encoding="utf-8") as f:
        return json.load(f)


def digest(rel):
    with open(os.path.join(ROOT, rel), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def semver(s):
    try:
        return tuple(int(x) for x in str(s).split("."))
    except Exception:
        return None


def _grab(rel, root=None):
    try:
        with open(os.path.join(root or ROOT, rel), "rb") as f:
            return f.read().decode("utf-8", "replace")
    except OSError:
        return ""


def _records(kind, ident, root=None):
    """The record(s) a reading names, parsed, so a claim can be run against one field.

    Round 110. Two kinds are records: a lifecycle line (a JSON object holding the report's sha256) and the
    acceptance report (a JSON object). A file reading is not: its identity is already a digest of its own
    bytes, so there is nothing to query.
    """
    out = []
    if kind == "report":
        for line in _grab("reports/lifecycle.jsonl", root).splitlines():
            if ident and ident in line:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    pass
    elif kind == "run":
        raw = _grab("acceptance_report.json", root)
        if raw.strip().startswith("{"):
            try:
                out.append(json.loads(raw))
            except ValueError:
                pass
    return out


def reading_problems(entry, root=None):
    """Round 107: an entry must point at a reading that exists in this tree.

    "Somebody wrote a reason down" was the whole claim until now, and eight words are cheap. A person
    can write them having read nothing. So each entry names the reading it rests on -- a report whose
    bytes are in the lifecycle log, a census the ledger recorded, a run id a log holds, or a file's
    digest as it stands -- and `--check` looks for that thing in the tree instead of taking the
    sentence's word for it. The claim this earns is narrow and worth having: the writer had that
    artefact in front of them, or invented a name that is nowhere here.
    """
    e = entry
    rid = e.get("id")
    rd = e.get("reading")
    if not isinstance(rd, dict):
        return ["%s: no reading named, so the reason rests on nothing a reader can open" % rid]
    kind, ident = rd.get("kind"), str(rd.get("id") or "")
    says = str(rd.get("says") or "")
    out = []
    where = ""
    if not ident:
        out.append("%s: the reading names no id" % rid)
    if len(says.split()) < 6:
        out.append("%s: the reading must say in six words what it showed; got %r" % (rid, says))
    if kind == "report":
        where = "".join(l for l in _grab("reports/lifecycle.jsonl", root).splitlines(True) if ident in l)
        if ident[:12] not in _grab("reports/lifecycle.jsonl", root):
            out.append("%s: names report %s, and no lifecycle line in this tree holds those bytes"
                       % (rid, ident))
    elif kind == "census":
        # Round 108: round 107 admitted this kind and this round takes it back. A census is a picture of
        # one tree; publish/inventory.json holds only the newest one, so a reader who opens this checkout
        # cannot resolve a citation of an older census at all. The entry would look sourced and be
        # unopenable -- worse than an entry that admits it rests on a sentence.
        out.append("%s: names census %s, and a census is a picture of one tree -- this checkout keeps only "
                   "the newest, so the citation cannot be opened by the reader who receives it. Cite the "
                   "report bytes, the run, or a file whose digest this tree can still check"
                   % (rid, ident))
    elif kind == "run":
        blob = "".join(_grab(p, root) for p in ("acceptance_report.json", "outward/outside-runs.jsonl",
                                                "outward/shipped-archives.jsonl",
                                                "outward/archive-checks.jsonl"))
        where = blob
        if ident not in blob:
            out.append("%s: names run %s, and no log in this tree mentions that run" % (rid, ident))
    elif kind == "file":
        path, _, sha = ident.partition("@")
        try:
            with open(os.path.join(root or ROOT, path), "rb") as f:
                body = f.read()
                where = body.decode("utf-8", "replace")
                got = hashlib.sha256(body).hexdigest()
        except OSError:
            out.append("%s: names %s, which is not in this tree" % (rid, path))
            return out
        if not sha or not got.startswith(sha.lower()):
            out.append("%s: names %s@%s, and that file hashes to %s" % (rid, path, sha, got[:12]))
    else:
        out.append("%s: reading kind %r is not one of report, run, file" % (rid, kind))
    if kind in ("report", "run", "file") and where:
        # Round 109: openable is not the same as agreeing. A sentence can name a reading that exists and
        # then say something about it the reading does not hold -- "the report answering 73 stations" over
        # a report that answers 71. Nothing above catches that: it checks that the door opens, not what is
        # behind it. So every sentence must carry at least one number of two digits or more, and every such
        # number must appear in the bytes it cited. The sentence does not have to quote the reading, but it
        # cannot invent a figure the reading does not contain.
        nums = [n for n in re.findall(r"\d+", says) if len(n) >= 2]
        if not nums:
            out.append("%s: the sentence over reading %s carries no number, so it cannot disagree with what "
                       "it cites; name a figure the reading holds" % (rid, ident))
        else:
            absent = [n for n in nums if n not in where]
            if absent:
                out.append("%s: the sentence says %s, and %s does not hold %s anywhere in the bytes it "
                           "names -- a number beside a citation has to come from that citation"
                           % (rid, "'" + says + "'", ident, ", ".join(absent)))
    if kind in ("report", "run"):
        # Round 110 let a record be queried; round 111 takes the choice of field away. If the writer picks
        # the field, the writer picks the easiest true one -- `seq == 313` is true of the line and proves
        # only that the line exists. So the field is now fixed by what kind of record it is: a report claim
        # can only ask whether the line's `sha256` begins with the digest the entry already names, and a run
        # claim can only ask whether the report's `run_id` equals the run the entry names. The value has to
        # be consistent with the id for the same reason: otherwise a writer could claim a true thing about
        # a different record.
        cl = rd.get("claim")
        if not isinstance(cl, dict):
            out.append("%s: the reading is a record, and the entry makes no claim on it -- prose can be "
                       "true of any record, so name one field and the value it holds" % rid)
        elif kind == "report":
            field, op, want = str(cl.get("field") or ""), str(cl.get("op") or ""), str(cl.get("value") or "")
            if field != "sha256" or op != "startswith":
                out.append("%s: a report reading can only claim sha256 startswith <digest>; the field is not "
                           "the entry's to choose, because the free choice is how a writer picks a field that "
                           "is trivially true. Got %s %s %r" % (rid, field or "?", op or "?", want))
            elif not want or not ident.startswith(want):
                out.append("%s: the claim's value %r is not a prefix of the digest the entry names (%s), so "
                           "it asserts something about a record other than the one cited" % (rid, want, ident))
            else:
                recs = _records(kind, ident, root)
                if not recs:
                    out.append("%s: the claim asks about field 'sha256', and no lifecycle line for %s can be "
                               "parsed out of this tree" % (rid, ident))
                else:
                    got = str(recs[-1].get("sha256", ""))
                    # the line writes "sha256:<hex>"; the digest the entry names is the hex, so compare hex
                    bare = got.split(":", 1)[1] if got.startswith("sha256:") else got
                    if not bare.startswith(want):
                        out.append("%s: the claim says sha256 startswith %r, and the line it cites holds %r"
                                   % (rid, want, got))
        else:
            field, op, want = str(cl.get("field") or ""), str(cl.get("op") or ""), str(cl.get("value") or "")
            if field != "run_id" or op != "==" or want != ident:
                out.append("%s: a run reading can only claim run_id == %s, the run it names; got %s %s %r"
                           % (rid, ident, field or "?", op or "?", want))
            else:
                recs = _records(kind, ident, root)
                if not recs:
                    out.append("%s: the claim asks about field 'run_id', and acceptance_report.json cannot be "
                               "parsed out of this tree" % rid)
                else:
                    got = str(recs[-1].get("run_id", ""))
                    if got != want:
                        out.append("%s: the claim says run_id == %r, and the report in this tree carries %r"
                                   % (rid, want, got))
    return out


def newest_line_problems(root=None):
    """Round 112: the newest lifecycle line is checked against the file it describes.

    Up to round 111 every citation checked itself against the lifecycle log, and the log is a record the
    same hand writes. A line can say `sha256:<x>` for a report whose bytes are `<y>` and every citation in
    the register still passes, because they all read the line. This is the first comparison between what
    the log says and what the tree holds: if a record is the newest line for its report, the digest it
    declares must be the digest of `reports/<report_id>.json` as it stands. Older lines are left alone --
    they describe bytes that have since been replaced, on purpose, and the log is a history.
    """
    rows = []
    for line in _grab("reports/lifecycle.jsonl", root).splitlines():
        if line.strip():
            try:
                rows.append(json.loads(line))
            except ValueError:
                pass
    if not rows:
        return []
    newest = max(rows, key=lambda r: r.get("seq", 0))
    rid = str(newest.get("report_id") or "")
    declared = str(newest.get("sha256") or "")
    bare = declared.split(":", 1)[1] if declared.startswith("sha256:") else declared
    try:
        with open(os.path.join(root or ROOT, "reports", rid + ".json"), "rb") as f:
            got = hashlib.sha256(f.read()).hexdigest()
    except OSError:
        return ["the newest lifecycle line (seq %s) describes %s, and there is no such file in this tree"
                % (newest.get("seq"), rid or "?")]
    if bare != got:
        return ["the newest lifecycle line (seq %s) says %s hashes to %s, and reports/%s.json hashes to %s -- "
                "the log and the file disagree, and every citation in this register reads the log"
                % (newest.get("seq"), rid, bare[:12], rid, got[:12])]
    return []


def report_count_problems(root=None):
    """Round 113: the number the report prints is checked against the run that produced it.

    Round 112 compared the log with the file. The file itself was still testimony about itself: it says
    `summary: PASS` and carries 73 cases, and nothing in the tree compared either of those with the run it
    names. A report that calls one case FAIL and still says PASS is a report whose summary is a mood. So:
    the report's case count must equal the total the run computed, its PASS count must equal the run's
    `passed`, and its summary word must agree with that count -- all three read from
    `acceptance_report.json`, which is the run's own arithmetic, not the report's.

    When the two name different runs there is nothing to compare, and saying so is the answer: a count from
    another run is the count of another run.
    """
    rows = []
    for line in _grab("reports/lifecycle.jsonl", root).splitlines():
        if line.strip():
            try:
                rows.append(json.loads(line))
            except ValueError:
                pass
    if not rows:
        return []
    newest = max(rows, key=lambda r: r.get("seq", 0))
    rid = str(newest.get("report_id") or "")
    try:
        rep = json.loads(_grab("reports/" + rid + ".json", root))
    except ValueError:
        return []
    if not isinstance(rep, dict):
        return []
    try:
        run = json.loads(_grab("acceptance_report.json", root))
    except ValueError:
        return ["%s names run %s and there is no acceptance report in this tree to hold that run's count"
                % (rid or "the newest report", str(rep.get("run_id") or "?"))]
    if not isinstance(run, dict):
        return []
    mine = str(rep.get("run_id") or "")
    theirs = str((run.get("binding") or {}).get("run_id") or "")
    if not theirs:
        return ["the acceptance report in this tree names no run, so %s's count cannot be held against one"
                % (rid or "the report")]
    if mine != theirs:
        return ["%s names run %s and the acceptance report in this tree is run %s -- a count taken from "
                "another run is the count of another run" % (rid or "the report", mine or "?", theirs)]

    cases = [c for c in (rep.get("cases") or []) if isinstance(c, dict)]
    out = []
    total = run.get("total")
    passed = run.get("passed")
    if isinstance(total, int) and len(cases) != total:
        out.append("%s carries %d case(s) and run %s ran %d station(s) -- the report's count is not the "
                   "run's count" % (rid, len(cases), theirs, total))
    got_pass = sum(1 for c in cases if str(c.get("result")).upper() == "PASS")
    if isinstance(passed, int) and got_pass != passed:
        out.append("%s calls %d of its %d case(s) PASS and run %s says %d passed -- one of the two counts "
                   "was written by hand" % (rid, got_pass, len(cases), theirs, passed))
    summary = str(rep.get("summary") or "").upper()
    if isinstance(passed, int) and isinstance(total, int):
        if summary == "PASS" and got_pass != total:
            out.append("%s says PASS in summary and calls %d of %d case(s) PASS: the word is ahead of the "
                       "count it stands for" % (rid, got_pass, total))
        if summary and summary != "PASS" and got_pass == total:
            out.append("%s says %s in summary and every one of its %d case(s) passed: the word is behind "
                       "the count it stands for" % (rid, summary, total))
    return out


def problems(doc):
    """Every way this register can be wrong, in the order a reader would hit them."""
    bad = []
    rules = doc.get("rules") or {}
    entries = doc.get("entries") or []
    if not entries:
        return ["no entries: a register with no rows records nothing"]

    last = entries[-1]
    for name, r in rules.items():
        tail = [e for e in entries if e.get("rule") == name]
        if not tail:
            bad.append("rule %r is declared but has no entry" % name)
            continue
        e = tail[-1]
        if e.get("to") != r.get("version"):
            bad.append("rule %r: the register's last entry is %s, the declaration says %s"
                       % (name, e.get("to"), r.get("version")))
        want = e.get("rules_sha256")
        if r.get("path") == SELF:
            # Round 106: a file cannot name its own digest, so the register names the entries behind it.
            index = entries.index(tail[-1])
            got = prefix_digest(entries, index)
            if want != got:
                bad.append("the register's own entry %s records %s for the entries before it, and they hash "
                           "to %s: an entry was edited, inserted or dropped after it was written"
                           % (e.get("id"), str(want)[:12], got[:12]))
            continue
        try:
            got = digest(r["path"])
        except Exception as ex:
            bad.append("rule %r: cannot read %s (%s)" % (name, r.get("path"), ex))
            continue
        if want != got:
            bad.append("rule %r changed and nobody wrote it down: %s hashes to %s, the last entry "
                       "recorded %s" % (name, r.get("path"), str(got)[:12], str(want)[:12]))

    seen = {}
    for i, e in enumerate(entries, 1):
        name = e.get("rule")
        a, b = semver(e.get("from")), semver(e.get("to"))
        if b is None:
            bad.append("entry %d: to=%r is not a version" % (i, e.get("to")))
            continue
        if a is not None and not (b > a):
            bad.append("entry %d: %s -> %s does not climb; a rule that goes backwards is a rule "
                       "edited to fit a result" % (i, e.get("from"), e.get("to")))
        if e.get("from") is None and seen.get(name) is not None:
            # Round 105: the register may hold more than one rule, and a rule added later legitimately
            # starts from nothing in the middle of the file. What must not happen is a rule starting from
            # nothing a second time -- that is a rule edited to forget where it was.
            bad.append("entry %d: %r starts from nothing a second time" % (i, name))
        if seen.get(name) and a is not None and seen[name] != e.get("from"):
            bad.append("entry %d: %r jumps from %s, but the last entry left it at %s"
                       % (i, name, e.get("from"), seen[name]))
        seen[name] = e.get("to")
        why = str(e.get("why") or "")
        if len(why.split()) < 8:
            bad.append("entry %d: the reason must be at least eight words, got %r" % (i, why))
        bad.extend(reading_problems(e))
        aff = e.get("affects")
        if not isinstance(aff, list) or not aff:
            bad.append("entry %d: affects must name the reports this moved, or say ['none'] with a "
                       "reason in the entry" % i)
            continue
        if aff == ["none"]:
            if e.get("verdict_changes") not in (None, [], "none"):
                bad.append("entry %d: says no report moved but lists verdict changes" % i)
            continue
        changed = e.get("verdict_changes")
        if not isinstance(changed, list):
            bad.append("entry %d: verdict_changes must be a list of case ids, or [] for none" % i)
        elif changed and not all(isinstance(c, str) and c for c in changed):
            bad.append("entry %d: verdict_changes holds something that is not a case id" % i)
        if changed and len(changed) != len(set(changed)):
            bad.append("entry %d: verdict_changes repeats a case" % i)
    bad.extend(newest_line_problems())
    bad.extend(report_count_problems())
    return bad


def selftest():
    base = load()
    checks = []

    def mutated(change):
        import copy
        m = copy.deepcopy(base)
        change(m)
        return problems(m)

    checks.append(("the register as committed passes", problems(base) == []))

    # Round 112: the newest lifecycle line must describe the bytes the tree holds, not just itself.
    checks.append(("the newest lifecycle line's digest is the digest of the report file in this tree",
                   newest_line_problems() == []))

    # The negative half: a log that names bytes the tree does not hold must be refused. Built in a scratch
    # directory so the tree under test is copied, doctored and judged, never edited.
    try:
        import shutil
        import tempfile

        tmp = tempfile.mkdtemp(prefix="orb-newest-")
        try:
            os.makedirs(os.path.join(tmp, "reports"))
            rows = []
            for line in _grab("reports/lifecycle.jsonl").splitlines():
                if line.strip():
                    rows.append(json.loads(line))
            newest = max(rows, key=lambda r: r.get("seq", 0))
            shutil.copyfile(os.path.join(ROOT, "reports", str(newest["report_id"]) + ".json"),
                            os.path.join(tmp, "reports", str(newest["report_id"]) + ".json"))
            newest = dict(newest, sha256="sha256:" + "0" * 64)
            with open(os.path.join(tmp, "reports", "lifecycle.jsonl"), "w", encoding="utf-8",
                      newline="\n") as f:
                for r in rows[:-1]:
                    f.write(json.dumps(r) + "\n")
                f.write(json.dumps(newest) + "\n")
            checks.append(("a newest line that names bytes the tree does not hold is refused",
                           any("the log and the file disagree" in p for p in newest_line_problems(tmp))))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    except (OSError, ValueError, KeyError):
        checks.append(("a newest line that names bytes the tree does not hold is refused", False))

    # Round 113: the report's own numbers, held against the run's own arithmetic.
    checks.append(("the report's case count, PASS count and summary word are the run's numbers",
                   report_count_problems() == []))

    # The negative half: one case flipped to FAIL in a copy of the tree must be caught -- by the count.
    try:
        import shutil
        import tempfile

        tmp = tempfile.mkdtemp(prefix="orb-counts-")
        try:
            os.makedirs(os.path.join(tmp, "reports"))
            rows = []
            for line in _grab("reports/lifecycle.jsonl").splitlines():
                if line.strip():
                    rows.append(json.loads(line))
            newest = max(rows, key=lambda r: r.get("seq", 0))
            rid = str(newest["report_id"])
            rep = json.loads(_grab("reports/" + rid + ".json"))
            flipped = False
            for c in rep.get("cases", []):
                if str(c.get("result")).upper() == "PASS":
                    c["result"] = "FAIL"
                    flipped = True
                    break
            with open(os.path.join(tmp, "reports", rid + ".json"), "w", encoding="utf-8",
                      newline="\n") as f:
                f.write(json.dumps(rep, ensure_ascii=False, indent=2) + "\n")
            shutil.copyfile(os.path.join(ROOT, "reports", "lifecycle.jsonl"),
                            os.path.join(tmp, "reports", "lifecycle.jsonl"))
            shutil.copyfile(os.path.join(ROOT, "acceptance_report.json"),
                            os.path.join(tmp, "acceptance_report.json"))
            checks.append(("a report that calls one case FAIL and still counts the run's passes is refused",
                           flipped and any("one of the two counts was written by hand" in p
                                           for p in report_count_problems(tmp))))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    except (OSError, ValueError, KeyError):
        checks.append(("a report that calls one case FAIL and still counts the run's passes is refused",
                       False))

    # And the case the round is careful about: a report of another run cannot be held against this one.
    try:
        import shutil
        import tempfile

        tmp = tempfile.mkdtemp(prefix="orb-other-run-")
        try:
            os.makedirs(os.path.join(tmp, "reports"))
            rows = []
            for line in _grab("reports/lifecycle.jsonl").splitlines():
                if line.strip():
                    rows.append(json.loads(line))
            newest = max(rows, key=lambda r: r.get("seq", 0))
            rid = str(newest["report_id"])
            rep = json.loads(_grab("reports/" + rid + ".json"))
            rep["run_id"] = "0"
            with open(os.path.join(tmp, "reports", rid + ".json"), "w", encoding="utf-8",
                      newline="\n") as f:
                f.write(json.dumps(rep, ensure_ascii=False, indent=2) + "\n")
            shutil.copyfile(os.path.join(ROOT, "reports", "lifecycle.jsonl"),
                            os.path.join(tmp, "reports", "lifecycle.jsonl"))
            shutil.copyfile(os.path.join(ROOT, "acceptance_report.json"),
                            os.path.join(tmp, "acceptance_report.json"))
            checks.append(("a report naming a run this tree does not hold the count of is refused by name",
                           any("is the count of another run" in p
                               for p in report_count_problems(tmp))))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    except (OSError, ValueError, KeyError):
        checks.append(("a report naming a run this tree does not hold the count of is refused by name",
                       False))

    def omit_last(m):
        m["entries"] = m["entries"][:-1]

    checks.append(("a declared rule with no entry behind it is refused", mutated(omit_last) != []))

    def backwards(m):
        m["entries"][-1]["to"] = "0.9.0"

    checks.append(("a version that goes backwards is refused", mutated(backwards) != []))

    def no_why(m):
        m["entries"][-1]["why"] = "fixed"

    checks.append(("a reason under eight words is refused", mutated(no_why) != []))

    def no_affects(m):
        m["entries"][-1]["affects"] = []

    checks.append(("an entry that does not say what it moved is refused", mutated(no_affects) != []))

    def silent_verdicts(m):
        m["entries"][-1]["affects"] = ["none"]
        m["entries"][-1]["verdict_changes"] = ["C01", "C02"]

    checks.append(("'no report moved' while listing moved cases is refused", mutated(silent_verdicts) != []))

    def bad_sha(m):
        m["entries"][-1]["rules_sha256"] = "0" * 64

    checks.append(("a digest that does not match the rule file is refused", mutated(bad_sha) != []))

    # Round 105: a second rule may start from nothing once, and only once.
    def second_rule(m):
        m["rules"]["second"] = {"path": "requirements/requirements.json", "semantics": "orb-req/1",
                                "version": "1.0.0", "decides": "which outcomes the tree promises"}
        m["entries"].append({"id": "RC-9002", "on": "2026-12-13", "rule": "second", "from": None,
                             "to": "1.0.0", "semantics": "orb-req/1",
                             "rules_sha256": digest("requirements/requirements.json"),
                             "why": "a rule declared later has no earlier version to climb from, and "
                                    "inventing one would be a history nobody kept",
                             "affects": ["none"], "verdict_changes": [], "approved_by": "maintainer",
                             "reading": {"kind": "file",
                                         "id": "requirements/requirements.json@" + digest("requirements/requirements.json")[:12],
                                         "says": "the requirements file stands at 162 rows in the tree"},
                             "basis": "the gate this round adds: the requirements file is a rule too"})

    checks.append(("a rule declared later may start from nothing, once", mutated(second_rule) == []))

    def second_start(m):
        second_rule(m)
        m["entries"].append({"id": "RC-9003", "on": "2026-12-13", "rule": "second", "from": None,
                             "to": "1.0.1", "semantics": "orb-req/1",
                             "rules_sha256": digest("requirements/requirements.json"),
                             "why": "starting from nothing a second time is a rule that forgot where it was",
                             "affects": ["none"], "verdict_changes": [], "approved_by": "maintainer",
                             "reading": {"kind": "file",
                                         "id": "requirements/requirements.json@" + digest("requirements/requirements.json")[:12],
                                         "says": "the requirements file stands at 162 rows in the tree"},
                             "basis": "selftest fixture"})

    checks.append(("the same rule starting from nothing twice is refused",
                   mutated(second_start) != []))

    # Round 106: the register governs itself, by prefix rather than by its own bytes.
    def self_index(entries):
        rows = [i for i, e in enumerate(entries) if e.get("rule") == "register"]
        return rows[-1] if rows else None

    self_i = self_index(base["entries"]) if isinstance(base, dict) else None
    checks.append(("a register that names the entries behind its own entry passes",
                   self_i is not None and problems(base) == []
                   and base["entries"][self_i].get("rules_sha256")
                   == prefix_digest(base["entries"], self_i)))

    def self_tampered(m):
        i = self_index(m["entries"])
        j = [k for k, e in enumerate(m["entries"][:i]) if e.get("rule") != "register"][0]
        m["entries"][j]["why"] = m["entries"][j]["why"] + " and this sentence was added later"

    checks.append(("an entry edited after the register's own entry was written is refused",
                   self_i is not None and mutated(self_tampered) != []))

    def self_inserted(m):
        i = self_index(m["entries"])
        m["entries"].insert(1, dict(m["entries"][0], id="RC-9101"))

    checks.append(("an entry inserted in front of the register's own entry is refused",
                   self_i is not None and mutated(self_inserted) != []))

    # Round 107: the reason must rest on something a reader can open.
    checks.append(("every entry in the committed register names a reading that is in this tree",
                   self_i is not None and problems(base) == []))
    if isinstance(base, dict) and base.get("entries"):
        one = dict(base["entries"][-1])

        def bare(m):
            m["entries"][-1].pop("reading", None)

        check = mutated(bare)
        checks.append(("an entry with no reading at all is refused",
                       any("rests on nothing" in p for p in check)))

        def invented(m):
            e = m["entries"][-1]
            e["reading"] = {"kind": "run", "id": "99999999999", "says": "a run id that does not exist anywhere"}

        check = mutated(invented)
        checks.append(("an entry naming a run this tree never mentions is refused",
                       any("names run 99999999999" in p for p in check)))

        def wrong_bytes(m):
            e = m["entries"][-1]
            e["reading"] = {"kind": "file", "id": "preflight.py@deadbeefdead",
                            "says": "a digest of a file that is here but does not hash to this"}

        check = mutated(wrong_bytes)
        checks.append(("an entry naming a file digest that is not the file's is refused",
                       any("hashes to" in p for p in check)))

        def older_census(m):
            e = m["entries"][-1]
            e["reading"] = {"kind": "census", "id": "v296@ad17aa3d",
                            "says": "a frozen tree this checkout no longer carries a copy of"}

        check = mutated(older_census)
        checks.append(("a citation of a census is refused, because this tree keeps only the newest one",
                       any("cannot be opened by the reader" in p for p in check)))

        def typo_kind(m):
            e = m["entries"][-1]
            e["reading"] = {"kind": "censusz", "id": "x", "says": "a kind that is not one of the three"}

        check = mutated(typo_kind)
        checks.append(("a kind that is not one of the three is refused by name",
                       any("is not one of" in p for p in check)))

        # Round 109: the sentence beside the citation must take its numbers from that citation.
        def wrong_number(m):
            e = m["entries"][-1]
            e["reading"] = {"kind": "report", "id": "0dcb83e3ca2f",
                            "says": "the report answers 424242 stations, a figure no lifecycle line holds"}

        check = mutated(wrong_number)
        checks.append(("a figure the cited report does not hold is refused",
                       any("has to come from that citation" in p for p in check)))

        def no_number(m):
            e = m["entries"][-1]
            e["reading"] = {"kind": "report", "id": "0dcb83e3ca2f",
                            "says": "the report the tree carried while this sentence was written"}

        check = mutated(no_number)
        checks.append(("a sentence with no figure in it is refused, because it can disagree with nothing",
                       any("carries no number" in p for p in check)))

        # Round 110: a record must be queried, not described. Round 111 fixes the field.
        def wrong_run(m):
            e = m["entries"][-1]
            e["reading"] = {"kind": "run", "id": "49072347984",
                            "says": "the acceptance report of run 49072347984, 73 stations answered",
                            "claim": {"field": "run_id", "op": "==", "value": "99999999999"}}

        check = mutated(wrong_run)
        checks.append(("a run claim that points at a different run than the one it names is refused",
                       any("a run reading can only claim run_id" in p for p in check)))

        def chosen_field(m):
            e = m["entries"][-1]
            e["reading"] = {"kind": "report", "id": "0dcb83e3ca2f",
                            "says": "lifecycle seq 313 holds these bytes, as the record shows",
                            "claim": {"field": "seq", "op": "==", "value": 313}}

        check = mutated(chosen_field)
        checks.append(("a claim on a field of the writer's choosing is refused, because the field is the rule's",
                       any("not the entry's to choose" in p for p in check)))

        def loose_value(m):
            e = m["entries"][-1]
            e["reading"] = {"kind": "report", "id": "0dcb83e3ca2f",
                            "says": "lifecycle seq 313 holds these bytes, as the record shows",
                            "claim": {"field": "sha256", "op": "startswith", "value": "a1b2c3d4e5f6"}}

        check = mutated(loose_value)
        checks.append(("a claim whose value is not a prefix of the digest it cites is refused",
                       any("not a prefix of the digest" in p for p in check)))

        def prose_only(m):
            e = m["entries"][-1]
            e["reading"] = {"kind": "report", "id": "0dcb83e3ca2f",
                            "says": "lifecycle seq 313 holds these bytes, as the record shows"}

        check = mutated(prose_only)
        checks.append(("a record reading with no claim at all is refused, because prose fits any record",
                       any("makes no claim on it" in p for p in check)))

    ok = all(v for _, v in checks)
    for n, v in checks:
        print("%s %s" % ("ok  " if v else "FAIL", n))
    return ok


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--register", default=REG,
                    help="a different register to check; a station uses this on a copy it has broken, "
                         "because a check that can only pass is not a check")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv or sys.argv[1:])
    if a.selftest:
        return 0 if selftest() else 1
    bad = problems(load(a.register))
    if bad:
        print("FAIL the rule register (%d problem(s))" % len(bad))
        for m in bad:
            print("  " + m)
        return 1
    d = load(a.register)
    last = d["entries"][-1]
    print("rule register: %d entr(ies); %s at %s, digest %s; %d report(s) named"
          % (len(d["entries"]), last.get("rule"), last.get("to"),
             str(last.get("rules_sha256"))[:12], len(d.get("rules") or {})))
    return 0


if __name__ == "__main__":
    sys.exit(main())