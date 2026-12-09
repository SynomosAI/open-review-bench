# -*- coding: utf-8 -*-
"""The definition of a reading, in the tree, in one place.

Until round 41 the rule lived in two implementations: reread.py hashed the ids in that order with that
join, and recompute.py did the same, and they agreed. Agreement between two files that each carry their
own copy of the rule is agreement about the copies. This file is the rule; both implementations read it
and neither may carry a private version.

Changing it is a version bump with a reason written down beside it, for the same reason a requirement
has to be re-signed rather than quietly edited: a rule that can change while the number it produced
stays in the file makes the number unreadable.
"""
import hashlib
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = os.path.join(HERE, "reading-spec.json")
HISTORY = os.path.join(HERE, "reading-spec-history.jsonl")


def load():
    return json.load(io.open(SPEC, encoding="utf-8"))


def version():
    return load().get("version")


def sha():
    return hashlib.sha256(io.open(SPEC, "rb").read()).hexdigest()


def history():
    if not os.path.exists(HISTORY):
        return []
    return [json.loads(l) for l in io.open(HISTORY, encoding="utf-8") if l.strip()]


def check():
    """The spec may not change without a new history line that matches it."""
    spec = load()
    rows = history()
    if not rows:
        return ["the reading spec has no history: a rule nobody signed is a rule that can change "
                "under a number and leave the number looking the same"]
    last = rows[-1]
    out = []
    if last.get("version") != spec.get("version"):
        out.append("the spec is version %r and its last history line says %r: a bump nobody wrote "
                   "down" % (spec.get("version"), last.get("version")))
    if last.get("sha256") != sha():
        out.append("the spec's bytes hash to %s and its last history line records %s: the rule "
                   "changed without a new line, so every reading taken under the old one now claims "
                   "a rule it was not taken under" % (sha()[:16], str(last.get("sha256"))[:16]))
    if not last.get("why"):
        out.append("the last spec history line gives no reason")
    return out


def same_as(recorded_version):
    """Pure: None when a record was taken under the version in the tree, a complaint otherwise."""
    now = version()
    if recorded_version == now:
        return None
    if recorded_version is None:
        return ("the record does not say which version of the reading spec it was taken under: "
                "without it a reader cannot tell a changed number from a changed rule")
    return ("the record was taken under reading spec v%r and the tree defines v%r: two numbers taken "
            "under two rules are not two opinions about one thing — re-take it, do not compare it"
            % (recorded_version, now))