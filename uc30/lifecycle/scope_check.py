# -*- coding: utf-8 -*-
"""Hold the scope statement and the receipts together, in both directions.

`uc30/SCOPE.md` lists what this checker does not cover, each line with a marker and a claim. The
diagnostics emit claims: `--nested` prints `declared=by=34@E6`, `by_design=supplier=6`. Until now
nothing compared the two lists, so either side could drift: a marker could be cited by a receipt and
be missing from the statement, or be declared and cited by nothing -- which reads exactly like an
exclusion nobody enforces.

`--check` reads both and refuses four things: a marker in code that the statement does not carry, a
`claim=` naming a key no diagnostic emits, a marker carrying a claim that no diagnostic ever prints,
and a marker appearing twice. `claim=-` is allowed to be unmeasured -- that is what it says -- but it
has to carry a reason sentence, because "we do not measure this" and "we forgot" look the same from
outside.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCOPE = os.path.join(HERE, "..", "SCOPE.md")

MARKER = re.compile(r"\[([ED]\d+)\]\s*claim=([A-Za-z_-]+)")


def read_scope(path=SCOPE):
    """Return {marker: claim} plus the raw text, and the markers seen more than once."""
    text = open(path, encoding="utf-8").read()
    found = {}
    twice = []
    for m in MARKER.finditer(text):
        marker, claim = m.group(1), m.group(2)
        if marker in found:
            twice.append(marker)
        found[marker] = claim
    return found, twice, text


def claims_in_code():
    """The claim keys the diagnostics can print, and the marker each is declared against."""
    import run_lifecycle as rl
    declared = dict(rl.NESTED_DECLARED)          # sub-field -> marker
    by_design = set(rl.NESTED_BY_DESIGN)         # sub-fields counted as design, printed as such
    return declared, by_design


def check(path=SCOPE, emit=True):
    found, twice, text = read_scope(path)
    declared, by_design = claims_in_code()
    problems = []
    for marker in twice:
        problems.append("marker %s appears more than once in the scope statement" % marker)
    # code -> statement
    for key, marker in sorted(declared.items()):
        if marker not in found:
            problems.append("the diagnostic declares %r against %s, which the statement does not carry"
                            % (key, marker))
        elif found[marker] != key:
            problems.append("marker %s is claimed as %r in code and %r in the statement"
                            % (marker, key, found[marker]))
    # statement -> code
    emitted = set(declared) | set(by_design)
    for marker, claim in sorted(found.items()):
        if claim == "-":
            # a reason sentence must follow the marker on the same line
            line = next((l for l in text.splitlines() if marker in l), "")
            rest = line.split("claim=-", 1)[1] if "claim=-" in line else ""
            if len(rest.strip()) < 20:
                problems.append("marker %s is unmeasured and gives no reason" % marker)
            continue
        if claim not in emitted:
            problems.append("marker %s claims %r, which no diagnostic emits" % (marker, claim))
    # every claim key in code must be reachable from some marker
    for key in sorted(emitted):
        if key not in found.values() and not any(k == key for k in declared):
            problems.append("the diagnostic emits %r but no marker claims it" % key)
    counted = len(found)
    if emit:
        print("scope v1 markers=%d claims=%d declared=%s by_design=%s problems=%d result=%s"
              % (counted, len(emitted),
                 ",".join("%s=%s" % (k, declared[k]) for k in sorted(declared)) or "none",
                 ",".join(sorted(by_design)) or "none",
                 len(problems), "PASS" if not problems else "FAIL"))
        for p in problems:
            print("# %s" % p, file=sys.stderr)
    return 0 if not problems else 1


def main(argv):
    if "--check" in argv:
        path = SCOPE
        if "--scope" in argv:
            path = argv[argv.index("--scope") + 1]
        return check(path)
    print("# scope_check.py --check [--scope <path>]", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
