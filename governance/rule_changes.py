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
   listing cases.

    python governance/rule_changes.py --check
    python governance/rule_changes.py --selftest
"""
import argparse
import hashlib
import json
import os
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
                             "basis": "the gate this round adds: the requirements file is a rule too"})

    checks.append(("a rule declared later may start from nothing, once", mutated(second_rule) == []))

    def second_start(m):
        second_rule(m)
        m["entries"].append({"id": "RC-9003", "on": "2026-12-13", "rule": "second", "from": None,
                             "to": "1.0.1", "semantics": "orb-req/1",
                             "rules_sha256": digest("requirements/requirements.json"),
                             "why": "starting from nothing a second time is a rule that forgot where it was",
                             "affects": ["none"], "verdict_changes": [], "approved_by": "maintainer",
                             "basis": "selftest fixture"})

    checks.append(("the same rule starting from nothing twice is refused",
                   mutated(second_start) != []))

    # Round 106: the register governs itself, by prefix rather than by its own bytes.
    def self_rule(m):
        import copy
        m["rules"]["register"] = {"path": SELF, "semantics": "orb-register/1", "version": "1.0.0",
                                  "decides": "which rules this project judges by, and why each of them moved"}
        m["entries"].append({"id": "RC-9100", "on": "2026-12-13", "rule": "register", "from": None,
                             "to": "1.0.0", "semantics": "orb-register/1",
                             "rules_sha256": prefix_digest(m["entries"], len(m["entries"])),
                             "why": "the register is a rule too, and it names the entries it was written on",
                             "affects": ["none"], "verdict_changes": [], "approved_by": "maintainer",
                             "basis": "selftest fixture: the prefix digest is the honest self-reference"})

    checks.append(("a register that names the entries behind its own entry passes",
                   mutated(self_rule) == []))

    def self_tampered(m):
        self_rule(m)
        m["entries"][1]["why"] = m["entries"][1]["why"] + " and this sentence was added later"

    checks.append(("an entry edited after the register's own entry was written is refused",
                   mutated(self_tampered) != []))

    def self_inserted(m):
        self_rule(m)
        m["entries"].insert(1, dict(m["entries"][0], id="RC-9101"))

    checks.append(("an entry inserted in front of the register's own entry is refused",
                   mutated(self_inserted) != []))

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