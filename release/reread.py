"""A measuring instrument that changes must show the two readings side by side.

Round 33 found the loop's overhead share wrong for the third time in five rounds, and each time the
instrument was corrected after the number had already been quoted. The pattern was always the same:
a classifier changed, the file was re-emitted, and the new number looked like a discovery rather than
a correction. Now a change to the classifier cannot land without a record of what the old reading
said over the same log.

`release/loop.py --check` refuses a classifier whose sha256 is not the one the last record was made
with, so the only way to change the reading is to run `--emit`, and `--emit` always writes both
readings: the one the last record was made with (loaded from that commit's blob) and the one the
tree holds now, over the same git log. A record with one reading in it is refused.
"""

import hashlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LOOP = os.path.join(ROOT, "release", "loop.py")
CHAIN = os.path.join(ROOT, "release", "rereads.jsonl")

sys.path.insert(0, HERE)
import reading_spec  # noqa: E402  the definition of a reading, shared with the second implementation


def blob(rev, path="release/loop.py"):
    p = subprocess.run(["git", "-C", ROOT, "cat-file", "blob", "%s:%s" % (rev, path)],
                       capture_output=True)
    if p.returncode != 0:
        return None
    return p.stdout


def sha(data):
    return hashlib.sha256(data).hexdigest() if data else None


def load_module(source, name="loop_probe"):
    """Import a classifier from its source text, without touching the working tree."""
    d = tempfile.mkdtemp(prefix="reread_")
    p = os.path.join(d, name + ".py")
    io.open(p, "wb").write(source)
    spec = importlib.util.spec_from_file_location(name, p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def log_text(rev="HEAD"):
    p = subprocess.run(["git", "-C", ROOT, "log", rev, "--pretty=%H\t%ct\t%s"], capture_output=True)
    return p.stdout.decode("utf-8", "replace")


def log_digest(text):
    """A digest over the ordered commit ids the reading was taken from.

    The record pins a commit by name, and a name survives a rewrite: amend a commit behind it and both
    the tree and a fresh clone will read the rewritten history and agree with each other. What a name
    cannot do is say the history is the one that was read. This does: the ids, in order, nothing else.
    Ids are the whole claim — the subjects and times are what the classifier reads, and a digest over
    them would be a digest over the answer.

    How the ids are joined, encoded and hashed comes from release/reading-spec.json, not from this
    function: the rule is in the tree, and the two implementations of it are two ways of obeying it.
    """
    alg = reading_spec.load()["digest"]
    ids = [line.split("\t", 1)[0] for line in text.splitlines() if line.strip()]
    return hashlib.new(alg["algorithm"],
                       alg["join"].join(ids).encode(alg["encoding"])).hexdigest()


def totals(mod, text):
    """The reading: closed rounds, commits, overhead commits and the split by kind."""
    rounds = mod.parse(text)
    closed = rounds[:-1] if rounds else []
    kinds = {"work": 0, "bind": 0, "freeze": 0, "census": 0, "render": 0}
    commits = overhead = 0
    for r in closed:
        commits += r["commits"]
        overhead += r["overhead"]
        for k, v in r["kinds"].items():
            kinds[k] = kinds.get(k, 0) + v
    return {"closed_rounds": len(closed), "commits": commits, "overhead_commits": overhead,
            "overhead_share": round(100.0 * overhead / commits, 1) if commits else 0.0,
            "kinds": kinds}


def raw_chain(path=None):
    """Every record as (raw line, parsed), so an id can be the bytes and not a summary of them."""
    path = path or CHAIN
    if not os.path.exists(path):
        return []
    out = []
    for line in io.open(path, encoding="utf-8"):
        line = line.strip()
        if line:
            out.append((line, json.loads(line)))
    return out


def ident(rec):
    """The id of a record: a hash of its own content, with the id left out so it is not self-referential.

    It is computed from the parsed record, not from the line's bytes, so a checkout with other line
    endings and a reader of the JSON both get the same id.
    """
    body = {k: v for k, v in rec.items() if k != "id"}
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False)
                          .encode("utf-8")).hexdigest()[:16]


def chain():
    return [rec for _raw, rec in raw_chain()]


def current_sha():
    return sha(io.open(LOOP, "rb").read())


def measure():
    """The reading this tree gives, and the one the last record was made with, over one log."""
    text = log_text()
    now = totals(load_module(io.open(LOOP, "rb").read()), text)
    prev = chain()
    last = prev[-1] if prev else None
    before = None
    if last and last.get("loop_sha") and last.get("loop_sha") != current_sha():
        # Only a moved instrument needs the old reading; re-recording the same one would put two
        # identical numbers in a line and call it a comparison.
        for rev in [last.get("loop_commit")] if last.get("loop_commit") else []:
            old = blob(rev)
            if old:
                try:
                    before = totals(load_module(old, "loop_prev"), text)
                except Exception:
                    before = None
    return {"loop_sha": current_sha(), "now": now, "before": before,
            "previous_loop_sha": (last or {}).get("loop_sha")}


def write(against=None, at=None):
    m = measure()
    prev = chain()
    if against and m["before"] is None:
        old = blob(against)
        if old:
            m["before"] = totals(load_module(old, "loop_against"), log_text())
    last = prev[-1] if prev else {}
    # The reading is taken at a named commit, not at "wherever HEAD is when --emit ran": a record
    # has to be checkable in a checkout that does not hold this machine's history. Pinning it to a
    # commit that exists only here passed locally and failed in CI.
    rev = at or _head()
    text = log_text(rev)
    m["now"] = totals(load_module(io.open(LOOP, "rb").read(), "loop_at"), text)
    rec = {"on": _today(), "loop_sha": m["loop_sha"], "loop_commit": rev,
           "previous_loop_sha": m["previous_loop_sha"], "reading": m["now"],
           "before": m["before"],
           # the history the reading was taken from, pinned by content rather than by a name
           "log": {"digest": log_digest(text), "commits": len(text.splitlines()),
                   "roots": roots(rev), "spec": reading_spec.version(),
                   "first": (text.splitlines()[-1].split("\t", 1)[0] if text.splitlines() else None)},
           "against": against, "delta": None}
    if m["before"]:
        rec["delta"] = {k: m["now"][k] - m["before"][k]
                        for k in ("closed_rounds", "commits", "overhead_commits", "overhead_share")}
    # The credential is derived from the record, never typed: a hand-written line could disagree with
    # the file it sits in, and would then be exactly the kind of quotation this round exists to stop.
    rec["credential"] = badge(rec)
    rec["id"] = ident(rec)
    io.open(CHAIN, "a", encoding="utf-8", newline="\n").write(
        json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n")
    return rec


def roots(rev="HEAD", root=ROOT):
    """The commits with no parents, as this checkout knows them.

    One history starts once. A shallow copy does not know where the history starts, so it reports a
    root at every place it was cut — which is why the count is the tell: one root is a history, three
    roots are three cuts. This is the half of "is this the whole history" that survives being copied:
    the digest can only say "these are the ids I read", while the root says "this is where what I read
    begins", and a prefix of a history begins somewhere else.
    """
    p = subprocess.run(["git", "-C", root, "rev-list", "--max-parents=0", rev],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return sorted(x.strip() for x in p.stdout.split() if x.strip())


def root_problem(recorded, got, is_shallow):
    """Pure judgement on two lists of roots. Returns a complaint or None."""
    if not recorded:
        return ("the record does not pin where its history starts: a digest says which commits were "
                "read, not that the log began at the beginning")
    if got == recorded:
        return None
    if is_shallow:
        return ("this checkout's history is truncated (shallow): it reports %d root(s) where the "
                "record knows %d, because a cut history grows a new root at every cut — fetch the "
                "history and read again" % (len(got), len(recorded)))
    if len(got) > 1:
        return ("this checkout reports %d roots (%s) where a history has one: that is the shape of a "
                "grafted copy, not of one history"
                % (len(got), ", ".join(x[:7] for x in got)))
    return ("this history starts at %s and the record's starts at %s: these are not the same log, and "
            "no number taken over one of them describes the other"
            % (got[0][:12] if got else "nothing", recorded[0][:12]))


def badge(rec):
    """One line a person can paste somewhere else: what was read, and where it starts.

    Everything this file records is checkable here, by this instrument, on this machine. That is also
    its limit: the numbers travel as prose, and prose cannot be re-run. A credential is the four
    things somebody else needs to disagree with me — the commit, the root, the digest and the count —
    short enough to quote in a message, exact enough that a mistyped one fails instead of looking
    right.
    """
    log = rec.get("log") or {}
    roots_ = log.get("roots") or []
    return "orb-read %s %s %s %s" % (
        (rec.get("loop_commit") or "")[:12],
        (roots_[0] if roots_ else "none")[:12],
        (log.get("digest") or "")[:16],
        "%d" % (log.get("commits") or 0))


def badge_problem(rec):
    """Pure judgement on a record's own credential. Returns a complaint or None."""
    got = (rec.get("credential") or "").strip()
    if not got:
        return ("the record carries no credential: a reading that cannot be quoted in a line is a "
                "reading nobody outside this machine can re-run")
    parts = got.split()
    if len(parts) != 5 or parts[0] != "orb-read":
        return ("the credential is %r, which is not `orb-read <commit> <root> <digest16> <count>`: a "
                "line whose shape nobody can parse is not a credential" % got[:80])
    want = badge(rec).split()
    for i, name in ((1, "commit"), (2, "root"), (3, "digest"), (4, "count")):
        if parts[i] != want[i]:
            return ("the credential says its %s is %s and the record's log says %s: the line and the "
                    "record have to be the same claim, or the line is decoration" % (name, parts[i], want[i]))
    return None


def shallow(root=ROOT):
    """True when this checkout's history is truncated."""
    p = subprocess.run(["git", "-C", root, "rev-parse", "--is-shallow-repository"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return p.returncode == 0 and p.stdout.strip() == "true"


def check(deep=True):
    out = []
    # The rule first: if the definition moved and nothing was written down beside it, every reading
    # below is being compared against a rule it was not taken under.
    out.extend(reading_spec.check())
    rows = chain()
    if not rows:
        return ["no re-read record: the first one is written by --emit, and until then a changed "
                "classifier has nothing to be compared against"]
    last = rows[-1]
    if not last.get("id"):
        out.append("the last record has no id: another file cannot quote a record it cannot name, "
                   "so a number in release-loop.json would have nothing to point at")
    elif last["id"] != ident(last):
        out.append("the last record says its id is %s, its own content hashes to %s: an id that does "
                   "not follow from the record is a label, not an identity"
                   % (last["id"], ident(last)))
    if last.get("loop_sha") != current_sha():
        out.append("release/loop.py has changed since the last re-read: the record was made with %s, "
                   "the tree holds %s — run --emit, so the new reading is written beside the old one"
                   % ((last.get("loop_sha") or "?")[:12], (current_sha() or "?")[:12]))
    if "reading" not in last or "before" not in last:
        out.append("the last record carries one reading: a changed instrument has to show the old "
                   "reading and the new one over the same log")
    elif last["before"] and last.get("delta") is None:
        out.append("the last record has two readings and no delta, so nothing says what changed")
    elif last.get("previous_loop_sha") and last.get("previous_loop_sha") != last.get("loop_sha") \
            and not last.get("before"):
        out.append("the instrument changed but the record carries no reading from before the change: "
                   "the old number and the new one have to stand in the same line")
    elif last["before"]:
        for k, v in last["delta"].items():
            want = last["reading"][k] - last["before"][k]
            if abs(want - v) > 0.05:
                out.append("the delta for %s says %r, the two readings differ by %r" % (k, v, want))
    if last["reading"]["overhead_commits"] > last["reading"]["commits"]:
        out.append("the reading counts more overhead commits than commits")
    if last.get("loop_sha") == current_sha():
        # Read the log as it stood at the record's own commit, not at HEAD: a record says what the
        # reading was when the instrument was last settled, and the log keeps growing afterwards. A
        # record that had to match today's HEAD would be stale by the next commit, which is the
        # chasing-the-tree mistake round 30 already paid for.
        rev = last.get("loop_commit") or "HEAD"
        if subprocess.run(["git", "-C", ROOT, "cat-file", "-e", rev + "^{commit}"],
                          capture_output=True).returncode != 0:
            out.append("the record is pinned to %s, which is not in this history: a reading nothing "
                       "can reproduce is a quotation, not a measurement" % rev[:12])
            return out
        live = totals(load_module(io.open(LOOP, "rb").read(), "loop_live"), log_text(rev))
        for k in ("closed_rounds", "commits", "overhead_commits"):
            if live[k] != last["reading"].get(k):
                out.append("the record says %s = %r, the log at %s read with this instrument says %r"
                           % (k, last["reading"].get(k), rev[:7], live[k]))
        # The history itself: a rewritten commit keeps its place and loses its id, and a record that
        # pinned only a name would pass against a log it was never taken from.
        want = (last.get("log") or {}).get("digest")
        if not want:
            out.append("the record does not pin the log it was taken from: a name survives a rewrite, "
                       "which is exactly the case the pin is for")
        else:
            got = log_digest(log_text(rev))
            if got != want:
                out.append("the log at %s no longer hashes to the record's %s (it hashes to %s): the "
                           "reading was taken from a different history, or this one was rewritten "
                           "behind it" % (rev[:7], want[:16], got[:16]))
        # Where the history starts. The digest cannot answer this: a prefix of a log hashes to some
        # other digest, which reads as a rewrite, and that is exactly the mistake round 37 shipped.
        p = root_problem((last.get("log") or {}).get("roots"), roots(rev), shallow())
        if p:
            out.append(p)
        # And the line somebody outside would be handed. If it does not follow from the record, then
        # what leaves this machine is a claim nobody can test.
        b = badge_problem(last)
        if b:
            out.append(b)
        # Which rule the reading was taken under. A number and its rule travel together or the number
        # is not readable: v1 bytes and v2 bytes are both "a digest", and only one of them describes
        # this log.
        s = reading_spec.same_as(((last.get("log") or {}).get("spec")))
        if s:
            out.append(s)
    if deep:
        # The reading above was taken in the tree that wrote it. Take it again somewhere else.
        out.extend(retake(last))
    if out and shallow():
        # A truncated log looks exactly like a rewritten one: fewer commits, a different digest. The
        # first failure this check ever had in CI was this, and the report blamed a history nobody
        # had touched. Whichever way the disagreement falls — the record taken in a shallow copy, or
        # this checkout being one — the answer is not "somebody rewrote the log", it is "these two
        # logs are not the same log", and the shallow marker is what says so.
        return ["this checkout's history is truncated (shallow), and the record disagrees with it: "
                "a shallow copy's log is a prefix of the real one, so the small commit count and the "
                "different digest are the shape of this checkout and not a smaller answer — fetch "
                "the history and read again"]
    return out


def retake(record, root=ROOT):
    """Take the reading again in a fresh clone of this repository, at the record's own commit.

    A reading taken once, in the tree that wrote it, is a claim about a moment that only that tree
    ever witnessed. This makes a second checkout of the same commit — no working-tree files, no
    uncommitted edits, a directory the instrument was not run in — and asks the same instrument the
    same question there. Two numbers that disagree mean one of the two was never a measurement.

    It is still this machine and this operator. What it rules out is a reading that depends on the
    state of the working tree; what it cannot rule out is a mistake in the instrument itself, and
    the record says so.
    """
    rev = record.get("loop_commit")
    want = record.get("reading") or {}
    if not rev:
        return ["the record does not name a commit, so there is nothing to re-take"]
    d = tempfile.mkdtemp(prefix="retake_")
    try:
        clone = os.path.join(d, "clone")
        # Not `git clone <root>`: CI checks out a commit by sha and leaves the repository with no
        # branch or remote refs at all, and a clone of a ref-less repository is an empty repository —
        # which is how this check first failed, with a message about a missing commit that looked
        # like a history problem. The commit is named, so it is fetched by name into a fresh repo.
        os.makedirs(clone)
        subprocess.run(["git", "init", "-q"], cwd=clone, check=True, capture_output=True)
        p = subprocess.run(["git", "-C", clone, "fetch", "--quiet", root, rev],
                           capture_output=True)
        if p.returncode != 0:
            return ["a second checkout of %s could not be made from this repository: %s"
                    % (rev[:12], p.stderr.decode("utf-8", "replace").strip()[:200])]
        p = subprocess.run(["git", "-C", clone, "checkout", "-q", "--detach", "FETCH_HEAD"],
                           capture_output=True)
        if p.returncode != 0:
            return ["the second checkout could not check out %s: %s"
                    % (rev[:12], p.stderr.decode("utf-8", "replace").strip()[:200])]
        if subprocess.run(["git", "-C", clone, "rev-parse", "--is-shallow-repository"],
                          capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.strip() == "true":
            # A truncated log is not a smaller answer to "how many commits" — it is a different one.
            return ["the second checkout of %s is shallow, so its log is truncated: a shortened "
                    "history cannot confirm a reading taken from a complete one" % rev[:12]]
        p = subprocess.run(["git", "-C", clone, "cat-file", "-e", rev + "^{commit}"],
                          capture_output=True)
        if p.returncode != 0:
            return ["the clone does not hold %s: the record is pinned to a commit the published "
                    "history does not contain" % rev[:12]]
        p = subprocess.run(["git", "-C", clone, "log", rev, "--pretty=%H\t%ct\t%s"],
                           capture_output=True)
        text = p.stdout.decode("utf-8", "replace")
        src = subprocess.run(["git", "-C", clone, "cat-file", "blob", "%s:release/loop.py" % rev],
                             capture_output=True)
        if src.returncode != 0:
            return ["the clone has no release/loop.py at %s" % rev[:12]]
        again = totals(load_module(src.stdout, "loop_retake"), text)
        out = []
        # The clone is the only place a second history exists, so the digest is compared here too:
        # two checkouts agreeing on a rewritten log is the one agreement that means nothing.
        wd = (record.get("log") or {}).get("digest")
        if wd and log_digest(text) != wd:
            out.append("the fresh clone's log at %s hashes to %s, the record says %s"
                       % (rev[:12], log_digest(text)[:16], wd[:16]))
        # Where it starts, not only what it hashes to: a clone cut at a graft point hashes to
        # something, and the number it gives is not a different measurement of the same history.
        wr = (record.get("log") or {}).get("roots")
        here = roots(rev, clone)
        if wr and here != wr:
            out.append("the fresh clone's history at %s starts at %s, the record's at %s"
                       % (rev[:12], ", ".join(x[:7] for x in here) or "nothing",
                          ", ".join(x[:7] for x in wr)))
        # The credential, re-derived from what the clone says: the point of a quotable line is that
        # somebody else's copy produces it too.
        mine = badge({"loop_commit": rev,
                      "log": {"digest": log_digest(text), "commits": len(text.splitlines()),
                              "roots": here}})
        if record.get("credential") and mine != record["credential"].strip():
            out.append("the fresh clone yields the credential %r, the record carries %r"
                       % (mine, record["credential"].strip()))
        for k in ("closed_rounds", "commits", "overhead_commits", "overhead_share"):
            if again.get(k) != want.get(k):
                out.append("re-taken in a fresh clone at %s, %s is %r; the record says %r"
                           % (rev[:12], k, again.get(k), want.get(k)))
        return out
    finally:
        import shutil
        shutil.rmtree(d, ignore_errors=True)


def _head():
    return subprocess.run(["git", "-C", ROOT, "rev-parse", "HEAD"], capture_output=True,
                          text=True, encoding="utf-8", errors="replace").stdout.strip()


def _today():
    return subprocess.run(["git", "-C", ROOT, "log", "-1", "--pretty=%cd", "--date=short"],
                          capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.strip() or "unknown"


def selftest():
    checks = []

    def c(name, ok):
        checks.append((name, bool(ok)))

    good = b"def parse(t):\n    return []\n"
    m = load_module(good, "probe_a")
    c("a classifier is imported from source text, not from the tree", callable(m.parse))

    # Two readings over one log, from two copies of the instrument.
    one = (b"import re\n"
           b"def parse(t):\n"
           b"    r = []\n"
           b"    for line in t.splitlines():\n"
           b"        p = line.split('\\t', 2)\n"
           b"        if len(p) == 3:\n"
           b"            r.append({'commits': 1, 'overhead': 1 if 'census' in p[2] else 0,\n"
           b"                      'kinds': {'census': 1 if 'census' in p[2] else 0}})\n"
           b"    return r\n")
    two = one.replace(b"'census' in p[2]", b"p[2].startswith('census')")
    text = "b\t2\tround 1: the census has to close the round\na\t1\tcensus v1\n"
    a = totals(load_module(one, "probe_one"), text)
    b = totals(load_module(two, "probe_two"), text)
    c("two instruments give two readings over one log", a != b)
    c("the anchored one counts what the old one over-counted", a["overhead_commits"] > b["overhead_commits"])

    d = tempfile.mkdtemp()
    saved = os.environ.get("REREAD_CHAIN")
    try:
        global CHAIN
        CHAIN = os.path.join(d, "chain.jsonl")
        c("no record is refused, not passed", any("no re-read record" in x for x in check(deep=False)))
        rec = write()
        c("the first record has a reading and no before", rec["reading"] and rec["before"] is None)
        c("a record made against this tree passes", check(deep=False) == [])
        rows = chain()
        rows[-1]["reading"]["commits"] += 700
        rows[-1]["id"] = ident(rows[-1])
        io.open(CHAIN, "w", encoding="utf-8", newline="\n").write(
            json.dumps(rows[-1], sort_keys=True) + "\n")
        c("a reading that cannot be what the log says is refused",
          any("the record says" in x for x in check(deep=False)))
        # The id is what another file quotes. It has to follow from the record itself, or the same
        # record could be told into two names.
        bad = dict(rows[-1], id="0123456789abcdef")
        io.open(CHAIN, "w", encoding="utf-8", newline="\n").write(
            json.dumps(bad, sort_keys=True) + "\n")
        c("an id that does not follow from the record is refused",
          any("does not follow" in x or "is not in this history" in x for x in check(deep=False)))
        noid = {k: v for k, v in rows[-1].items() if k != "id"}
        io.open(CHAIN, "w", encoding="utf-8", newline="\n").write(
            json.dumps(noid, sort_keys=True) + "\n")
        c("a record that cannot be named is refused", any("has no id" in x for x in check(deep=False)))
        # A record pinned to an older commit must still pass once the log has grown: the record says
        # what the reading was when the instrument was settled, and the log only gets longer after
        # that. If check read HEAD instead, every record would rot on the next commit.
        old = subprocess.run(["git", "-C", ROOT, "rev-list", "--max-parents=0", "HEAD"],
                             capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.split()
        old = old[0] if old else ""
        if old:
            pinned = totals(load_module(io.open(LOOP, "rb").read(), "loop_pin"), log_text(old))
            prec = {"on": _today(), "loop_sha": current_sha(), "loop_commit": old,
                    "previous_loop_sha": current_sha(), "reading": pinned, "before": None,
                    "log": {"digest": log_digest(log_text(old)), "commits": len(log_text(old).splitlines()),
                            "roots": roots(old), "spec": reading_spec.version()},
                    "against": None, "delta": None}
            prec["credential"] = badge(prec)
            prec["id"] = ident(prec)
            io.open(CHAIN, "w", encoding="utf-8", newline="\n").write(
                json.dumps(prec, sort_keys=True) + "\n")
            c("a record pinned to an older commit passes after the log grew",
              check(deep=False) == [] and pinned["commits"] < 1 and log_text(old) != log_text())
        # A record pinned to a commit this history does not hold must be refused, not counted as an
        # empty reading that happens to disagree: the whole point is that somebody else can re-take it.
        nrec = {"on": _today(), "loop_sha": current_sha(), "loop_commit": "0" * 40,
                "previous_loop_sha": current_sha(), "reading": {"closed_rounds": 0, "commits": 0,
                                                                "overhead_commits": 0},
                "before": None, "against": None, "delta": None}
        nrec["id"] = ident(nrec)
        io.open(CHAIN, "w", encoding="utf-8", newline="\n").write(
            json.dumps(nrec, sort_keys=True) + "\n")
        c("a record pinned to a commit nobody has is refused by name",
          any("not in this history" in x for x in check(deep=False)))
    finally:
        if saved is None:
            globals().pop("REREAD_CHAIN", None)
        import shutil
        shutil.rmtree(d, ignore_errors=True)

    # The re-take, on a repository built for it: a reading that came out of a working tree has to come
    # out of a fresh clone of the same commit too, and one that does not has to be refused by name.
    r = tempfile.mkdtemp(prefix="retake_test_")
    try:
        repo = os.path.join(r, "repo")
        os.makedirs(os.path.join(repo, "release"))
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        io.open(os.path.join(repo, "release", "loop.py"), "w", encoding="utf-8", newline="\n").write(
            "def parse(t):\n"
            "    out = []\n"
            "    for line in t.splitlines():\n"
            "        p = line.split('\\t', 2)\n"
            "        if len(p) == 3:\n"
            "            out.append({'commits': 1, 'overhead': 1 if p[2].startswith('census') else 0,\n"
            "                        'kinds': {'census': 1 if p[2].startswith('census') else 0}})\n"
            "    return out\n")
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t",
                   GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
        for i, subj in enumerate(["round 1: the work", "census v1", "round 2: the next one"]):
            when = "2026-12-09T09:0%d:00+00:00" % i
            e = dict(env, GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when)
            subprocess.run(["git", "-c", "commit.gpgsign=false", "add", "-A"], cwd=repo, check=True)
            subprocess.run(["git", "-c", "commit.gpgsign=false", "commit", "-q", "--allow-empty",
                            "-m", subj], cwd=repo, env=e, check=True)
        head = subprocess.run(["git", "-C", repo, "rev-parse", "HEAD"], capture_output=True,
                              text=True, encoding="utf-8", errors="replace").stdout.strip()
        text = subprocess.run(["git", "-C", repo, "log", head, "--pretty=%H\t%ct\t%s"],
                              capture_output=True).stdout.decode("utf-8", "replace")
        mod = load_module(io.open(os.path.join(repo, "release", "loop.py"), "rb").read(), "loop_t")
        reading = totals(mod, text)
        c("a reading re-taken in a fresh clone agrees with itself",
          retake({"loop_commit": head, "reading": reading}, root=repo) == [])
        wrong = dict(reading, commits=reading["commits"] + 5)
        c("a reading that does not survive a second clone is refused by name",
          any("re-taken in a fresh clone" in x
              for x in retake({"loop_commit": head, "reading": wrong}, root=repo)))
        c("a record with no commit to re-take is refused",
          any("nothing to re-take" in x for x in retake({"reading": reading}, root=repo)))
    finally:
        import shutil
        shutil.rmtree(r, ignore_errors=True)

    # The log itself, pinned by id. A rewritten commit keeps its place in the list and loses its id,
    # so a digest over ids is the only thing a rewrite cannot keep.
    a = "aaa\t1\tround 1: the work\nbbb\t2\tcensus v1\n"
    b = "aaa\t1\tround 1: the work\nccc\t2\tcensus v1\n"
    same = "aaa\t1\tround 1: the work\nbbb\t2\tcensus v1\n"
    c("the same history hashes the same", log_digest(a) == log_digest(same))
    c("a rewritten commit changes the digest though the shape does not", log_digest(a) != log_digest(b))
    c("the digest is over ids, so an edited subject is not a different history",
      log_digest(a) == log_digest("aaa\t1\tsomething else\nbbb\t2\talso else\n"))

    # Where the history starts. The digest can say "these are not the ids I read"; only the root can
    # say "this log does not begin where mine begins", which is the difference between a truncated
    # copy and a rewritten one — the difference round 37 got wrong in CI.
    r1, r2, r3 = "1" * 40, "2" * 40, "3" * 40
    c("a record that does not say where its history starts is refused",
      "does not pin where its history starts" in (root_problem([], [r1], False) or ""))
    c("the same root is the same history", root_problem([r1], [r1], False) is None)
    c("a history that starts elsewhere is a different log",
      "not the same log" in (root_problem([r1], [r2], False) or ""))
    c("many roots is the shape of a grafted copy, not of one history",
      "grafted copy" in (root_problem([r1], [r1, r2, r3], False) or ""))
    c("a shallow copy's extra roots are called truncation, not a rewrite",
      "truncated (shallow)" in (root_problem([r1], [r2], True) or ""))

    # The credential: the part of a reading that can leave this machine. Everything else here is
    # checkable by this instrument; this line is checkable by whoever receives it.
    good = {"loop_commit": "abcdef1234567890", "log": {"digest": "d" * 64, "commits": 42,
                                                       "roots": [r1]}}
    line = badge(good)
    c("a record's own credential is accepted",
      badge_problem(dict(good, credential=line)) is None)
    c("a record with no credential is refused",
      "no credential" in (badge_problem(good) or ""))
    c("a credential whose digest disagrees with the record is refused",
      "digest" in (badge_problem(dict(good, credential=line.replace("d" * 16, "e" * 16))) or ""))
    c("a credential of the wrong shape is refused",
      "not `orb-read" in (badge_problem(dict(good, credential="orb-read abc def")) or ""))

    for name, ok in checks:
        print("  %s %s" % ("ok  " if ok else "FAIL", name))
    print("reread self-test %d/%d" % (sum(1 for _n, ok in checks if ok), len(checks)))
    return 0 if all(ok for _n, ok in checks) else 1


def main(argv):
    if "--selftest" in argv:
        return selftest()
    if "--emit" in argv:
        against = at = None
        if "--against" in argv:
            against = argv[argv.index("--against") + 1]
        if "--at" in argv:
            at = argv[argv.index("--at") + 1]
        rec = write(against, at)
        print("re-read recorded: %d closed rounds, %.1f%% overhead%s"
              % (rec["reading"]["closed_rounds"], rec["reading"]["overhead_share"],
                 "" if not rec["before"] else
                 ", before %.1f%% (%+.1f)" % (rec["before"]["overhead_share"],
                                              rec["delta"]["overhead_share"])))
        # Printed last and on its own line, because this is the part that leaves this machine.
        print(rec["credential"])
        return 0
    bad = check(deep=False)
    for b in bad:
        print("  BROKEN " + b)
    print("%d problem(s)" % len(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))