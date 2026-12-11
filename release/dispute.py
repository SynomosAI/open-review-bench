# -*- coding: utf-8 -*-
"""No dispute is a finding, and a finding has to be written down.

Every other number in this repository says what was measured. This one says what was not found, and
silence is not a record: "nobody has disputed the credential" has, until now, been true in the way that
untested code is correct. So the ledger exists and is empty, on purpose, and the state file says which
credential that emptiness is about. When somebody disputes a reading they append one line to
release/disputes.jsonl; the next render cannot clear it, only count it, and a state that claims zero
while the ledger holds an open line is refused by name.

The empty file is the point. A repository with no disputes and a repository where nobody looked are
indistinguishable from the outside; this file is what makes the first one say so.

    python release/dispute.py --check     # is the record still true of this reading?
    python release/dispute.py --render    # write it again, against the credential in the tree
    python release/dispute.py --selftest
"""
import hashlib
import io
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LEDGER = os.path.join(HERE, "disputes.jsonl")
STATE = os.path.join(HERE, "dispute-state.json")
CHAIN = os.path.join(HERE, "rereads.jsonl")

FIELDS = ("on", "by", "credential", "claim", "status")


def entries():
    if not os.path.exists(LEDGER):
        return None
    out = []
    for line in io.open(LEDGER, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        out.append(json.loads(line))
    return out


def open_ones(rows):
    """Pure: the disputes nobody has answered yet.

    A supplement is not one of them: it is evidence added to a dispute that is already on the list, and
    counting it separately would report two open disputes where a reader sees one argument.
    """
    return [r for r in rows if str(r.get("status", "")).lower() not in ("settled", "supplement")]


def malformed(rows):
    """Pure: a dispute has to be arguable — a claim, a name, and which credential it is about."""
    out = []
    for i, r in enumerate(rows, 1):
        missing = [f for f in FIELDS if not str(r.get(f, "")).strip()]
        if missing:
            out.append("dispute line %d has no %s: a complaint with no claim is not a dispute, it is "
                       "a mood" % (i, ", ".join(missing)))
    return out


ANSWER_FIELDS = ("answered_by", "answered_on", "answered_as_of", "why", "why_sha256", "claim_sha256",
                 "led_to")

# The fields an answer is signed over, in this order, pipe-separated. `why` is in here by its digest:
# until round 48 the explanation sat outside the signature, so a paragraph could be replaced wholesale
# after signing and every check would still pass. The record names this shape, and a record naming
# another shape is refused rather than verified against a rule it never claimed.
SIGNS = "claim_sha256|why_sha256|more|weighed|led_to|answered_on|quoted_row_sha256"

# Round 71: the seventh field. A refusal is not a row of the page in the way a placement is -- it is
# the page saying it has nothing to put there -- so an answer to one has to quote the refusal it is
# answering, and a signature over the answer has to cover those bytes. The field is always present
# and is empty for an answer that quotes nothing, so there is one shape and not two. Nothing is
# invalidated by the widening: no answer has ever been signed, because the ledger is empty.

SIGNED_FIELDS = ("claim_sha256", "why_sha256", "more", "weighed", "led_to", "answered_on",
                 "quoted_row_sha256")

# Two outcomes and no third. An answer that "considered" a document has told a reader nothing they can
# check: what a reader can check is whether the conclusion moved.
VERDICTS = ("held", "changed")


def weigh_of(row):
    """Pure: what the answer did with each piece of evidence, in one string a signature can cover.

    The sentences sit in the row where a reader can read them; the digest covers the verdicts, because a
    verdict is the part that could otherwise be flipped after the answer was signed without anything
    downstream noticing.
    """
    got = []
    for e in row.get("answered_weigh") or []:
        if isinstance(e, dict):
            sha = str(e.get("claim_sha256") or "").strip()
            v = str(e.get("verdict") or "").strip()
            if sha or v:
                got.append("%s=%s" % (sha, v))
    return ",".join(sorted(got)) if got else "-"


def more_of(row):
    """Pure: the digests of the evidence added to a dispute, in one string a signature can cover.

    `-` is not an empty string on purpose: an answer that said nothing about evidence added later and
    an answer that had none to speak of are different claims, and a field that renders both as blank
    makes them look the same.
    """
    got = [str(x).strip() for x in (row.get("answered_more") or []) if str(x).strip()]
    return ",".join(sorted(got)) if got else "-"


def supplements_of(rows, claim_sha):
    """Pure: the later lines that add evidence to the dispute carrying this complaint digest."""
    sha = str(claim_sha or "").strip()
    return [r for r in rows if str(r.get("status", "")).lower() == "supplement"
            and str(r.get("supplements") or "").strip() == sha]


def why_digest(text):
    """Pure: the digest of the sentence that says why. Whitespace at the edges is not part of it."""
    return hashlib.sha256(str(text or "").strip().encode("utf-8")).hexdigest()[:16]


def canonical_led(led):
    """Pure: what an answer says it led to, in one line a signature can cover."""
    if isinstance(led, dict):
        return "git:%s:%s:+%s/-%s@%s" % (str(led.get("commit", "")).strip(),
                                        str(led.get("file", "")).strip().replace("\\", "/"),
                                        led.get("added"), led.get("removed"),
                                        str(led.get("file_sha", "")).strip())
    if isinstance(led, str) and led.startswith("none:"):
        return "none:" + led.split("none:", 1)[1].strip()
    return "other:" + str(led or "").strip()


def answer_message(row):
    """Pure: the exact bytes an answer is signed over -- six fields, in this order, pipe-separated.

    Not the whole line: a signature over the line would have to be re-made every time anything else
    about it was touched, and the fields a reader checks are these. `why` enters as its digest, so the
    sentence can be read in place and still cannot be swapped after the fact. `more` is the digests of
    the evidence added to the dispute after it was filed: round 49, because an answer written before
    that evidence arrived and an answer written after it are not the same answer, and one signature
    should not cover both. `weighed` is what the answer says each of those pieces did to the
    conclusion: round 50, because naming a document and reading it are different claims.

    The signature says these six values were the ones the signer put there; it does not say the answer
    is right.
    """
    return "%s|%s|%s|%s|%s|%s|%s" % (str(row.get("claim_sha256", "")).strip(),
                                     str(row.get("why_sha256", "")).strip(), more_of(row), weigh_of(row),
                                     canonical_led(row.get("led_to")),
                                     str(row.get("answered_on", "")).strip(),
                                     str(row.get("quoted_row_sha256", "")).strip())


PAGE = os.path.join(ROOT, "publish", "explain.md")


def row_digest(line):
    """Pure: the digest an answer names for the row it quotes -- the line's bytes, trimmed."""
    return hashlib.sha256(str(line or "").strip().encode("utf-8")).hexdigest()[:16]


def _page_lines_across_history(root=None):
    """The lines publish/explain.md has carried, from every commit that touched it.

    Not the page as it is now: a refusal that has since been placed is exactly the case this door
    expects, because the page stopped refusing a commit the moment a census bracketed it, and an answer
    written before that is still an answer to the row it quoted. Reading only the current file would
    refuse the honest case and accept a row invented today.
    """
    root = root or ROOT
    out = set()
    p = subprocess.run(["git", "log", "--format=%H", "--", "publish/explain.md"], cwd=root,
                       capture_output=True, text=True, encoding="utf-8")
    for commit in (p.stdout or "").split():
        b = subprocess.run(["git", "show", "%s:publish/explain.md" % commit], cwd=root,
                           capture_output=True, text=True, encoding="utf-8")
        for line in (b.stdout or "").splitlines():
            out.add(line.strip())
    return out


def refusal_answer_problems(rows, history=None):
    """Pure given (rows, history): an answer to a refusal has to quote the row it is answering.

    Three ways this goes wrong, and each is a different kind of dishonesty. An answer with no quote is
    an answer to a page the reader cannot see. A quote whose digest does not match its own bytes is an
    answer that was edited after it was signed. And a quote that was never on the page, in any version
    of it, is a row somebody wrote this morning to answer with.
    """
    out = []
    for i, r in enumerate(rows, 1):
        if str(r.get("kind", "")).lower() != "refusal":
            continue
        if str(r.get("status", "")).lower() not in ("settled", "answered"):
            continue
        quoted = str(r.get("quoted_row") or "").strip()
        if not quoted:
            out.append("dispute line %d answers a refusal with no quoted_row: a refusal is the page "
                       "saying it has nothing to put there, so an answer to one that does not print the "
                       "row it answered leaves the reader holding nothing" % i)
            continue
        if not quoted.startswith("| `") or "not placed" not in quoted:
            out.append("dispute line %d quotes %r, which is not a refusal row of the page: rows look like "
                       "a table line that starts with the twelve hex characters and says the commit is not "
                       "placed" % (i, quoted[:60]))
            continue
        got = str(r.get("quoted_row_sha256") or "").strip()
        if got != row_digest(quoted):
            out.append("dispute line %d quotes a row that hashes to %s and says %r: the bytes beside the "
                       "digest are not the bytes the digest is over" % (i, row_digest(quoted), got[:16]))
            continue
        cred = str(r.get("credential", "")).replace("refusal", "").strip()
        cell = quoted.split("|")[1].strip().strip("`").strip() if quoted.count("|") >= 2 else ""
        if cred and not (cell.startswith(cred) or cred.startswith(cell)):
            out.append("dispute line %d answers %r and quotes a row about %r: an answer has to be about "
                       "the commit it answers" % (i, cred[:12], cell[:12]))
            continue
        if history is not None and quoted not in history:
            out.append("dispute line %d quotes a row no committed version of publish/explain.md has ever "
                       "carried: a row written to answer with is not a row that was refused" % i)
    return out


def settled_problems(rows):
    """Pure: settling is a claim about the dispute, so it needs an author and the complaint it answered."""
    out = []
    for i, r in enumerate(rows, 1):
        if str(r.get("status", "")).lower() != "settled":
            continue
        missing = [f for f in ANSWER_FIELDS if not str(r.get(f, "")).strip()]
        if missing:
            out.append("dispute line %d is settled with no %s: a settled line with no author is the "
                       "shape of one that was edited rather than answered" % (i, ", ".join(missing)))
            continue
        want = hashlib.sha256(str(r.get("claim", "")).encode("utf-8")).hexdigest()[:16]
        if r["claim_sha256"] != want:
            out.append("dispute line %d says it settled claim %r but the claim it carries hashes to %r: "
                       "answering a dispute is not the place to rewrite it" % (i, r["claim_sha256"], want))
            continue
        want_why = why_digest(r.get("why"))
        if str(r.get("why_sha256") or "").strip() != want_why:
            out.append("dispute line %d carries the why %r records but the sentence beside it hashes to %r: "
                       "a reason that can be replaced after it was given is a caption, not a reason"
                       % (i, str(r.get("why_sha256") or "")[:16], want_why))
            continue
        added = sorted(str(x.get("claim_sha256") or "").strip()
                       for x in supplements_of(rows, r.get("claim_sha256")))
        listed = sorted(str(x).strip() for x in (r.get("answered_more") or []) if str(x).strip())
        if added != listed:
            out.append("dispute line %d answers a dispute with %d piece(s) of evidence added to it and "
                       "names %d: an answer that leaves out what was added afterwards is an answer to an "
                       "earlier version of the complaint" % (i, len(added), len(listed)))
    return out


# Round 51: a dispute takes this many pieces of evidence added while it is open, and no more. Past it,
# the honest route is a new complaint or a rehearing: an argument that grows one document a day is not a
# bigger argument, it is an argument that never gets answered -- every addition voids the signature the
# last answer was given, so an unbounded supplement is a way to keep an answer permanently unsigned.
MAX_SUPPLEMENTS = 3


def supplement_problems(rows):
    """Pure: evidence added to a dispute that is still open is a new line, and it points at the dispute.

    Round 48 gave a settled answer a way to be revisited (`rehears`). It gave nothing to the ordinary
    case in between: a filer who finds more evidence while their complaint is still unanswered had one
    route, filing the same complaint again, which the ledger refuses. A supplement is that route, and it
    is deliberately not a rehearing: a settled dispute is revised by naming the answer, an open one is
    added to by naming the complaint.
    """
    import re as _re
    out = []
    seen = {}
    per_target = {}
    for i, r in enumerate(rows, 1):
        if str(r.get("status", "")).lower() != "supplement":
            continue
        key = str(r.get("supplements") or "").strip()
        if not _re.match(r"^[0-9a-f]{16}$", key):
            out.append("dispute line %d supplements %r, which is not the sixteen hex characters a claim "
                       "digest is" % (i, key[:24]))
            continue
        if key == str(r.get("claim_sha256") or "").strip():
            out.append("dispute line %d supplements its own complaint: a line cannot add to itself" % i)
            continue
        earlier = [n for n, q in enumerate(rows, 1) if n < i
                   and str(q.get("claim_sha256") or "").strip() == key
                   and str(q.get("status", "")).lower() != "supplement"]
        if not earlier:
            out.append("dispute line %d supplements %r, and no dispute above it carries that complaint"
                       % (i, key))
            continue
        if len(str(r.get("added") or "").strip()) < 15:
            out.append("dispute line %d adds evidence and does not say what it is: 'here is more' with no "
                       "line a reader can check is the same file sent twice" % i)
        # Round 51: why it was not in the first message is a field, not a discretion. A late reason that
        # can be rewritten after filing is a caption, so its digest is recorded and re-checked here,
        # without a key.
        late = str(r.get("late_because") or "").strip()
        if len(late) < 15:
            out.append("dispute line %d adds evidence and does not say why it was not in the first message: "
                       "'I only found it later' is the reason a reader is entitled to read" % i)
        elif str(r.get("late_sha256") or "").strip() != why_digest(late):
            out.append("dispute line %d carries the late reason %r records but the sentence beside it hashes "
                       "to %r: a reason that can be replaced after it was given is not a reason"
                       % (i, str(r.get("late_sha256") or "")[:16], why_digest(late)))
        per_target[key] = per_target.get(key, 0) + 1
        if per_target[key] > MAX_SUPPLEMENTS:
            out.append("dispute line %d is piece %d of evidence added to the same open complaint, and this "
                       "ledger takes %d: past that, an argument that grows one document a day is not a "
                       "bigger argument, it is one that never gets answered -- every addition voids the "
                       "last answer's signature. File a new complaint, or a rehearing if it was answered"
                       % (i, per_target[key], MAX_SUPPLEMENTS))
        pair = (key, str(r.get("claim_sha256") or "").strip())
        if pair in seen:
            out.append("dispute lines %d and %d add the same evidence to the same dispute: filing it twice "
                       "does not make it two pieces" % (seen[pair], i))
        else:
            seen[pair] = i
    return out


def one_open_problems(rows):
    """Pure: one reading, one open complaint — and a second complaint after an answer is a rehearing.

    Round 51 capped evidence added to a dispute at three pieces and, in the same breath, told the filer
    to "file a new complaint" past that. That is a door with a lock on one side: a complaint that has
    spent its three supplements can start a fresh complaint on the same reading, with a new digest and
    three more supplements, and the cap has priced nothing. Worse, two open complaints on one reading
    mean two answers, two signatures and one credential between them, and nothing in the ledger says
    which answer speaks for the reading.

    So: at most one unanswered complaint per reading, and a complaint filed on a reading that has
    already been answered must name that answer (`rehears`) and say what changed. Both are about which
    lines may exist, not about what an answer says, so the answer's signature is untouched.
    """
    out = []
    open_by = {}
    settled_by = {}
    for i, r in enumerate(rows, 1):
        st = str(r.get("status", "")).lower()
        if st == "supplement":
            continue
        cred = str(r.get("credential") or "").strip()
        if not cred:
            continue
        if st == "settled":
            settled_by.setdefault(cred, []).append((i, str(r.get("claim_sha256") or "").strip()))
            continue
        if cred in open_by:
            j, digest = open_by[cred]
            out.append("dispute lines %d and %d are two open complaints on the same reading %r: one reading "
                       "gets one open complaint, because two answers to one reading leave nobody able to "
                       "say which one speaks for it. Add evidence to the complaint already open "
                       "(supplements:), or wait for its answer — past the cap, a second complaint on this "
                       "reading is a rehearing, not a fresh start"
                       % (j, i, cred.split()[1] if len(cred.split()) > 1 else cred))
            continue
        open_by[cred] = (i, str(r.get("claim_sha256") or "").strip())
        if settled_by.get(cred) and not str(r.get("rehears") or "").strip():
            j, digest = settled_by[cred][-1]
            out.append("dispute line %d is a second complaint on a reading that was answered at line %d "
                       "(%r), and it does not name that answer: re-filing the same reading with a new "
                       "digest buys three more pieces of evidence and leaves the earlier answer standing "
                       "unrevised. File it as a rehearing — rehears: %s — so the first answer stays in the "
                       "record and the second has to argue with it" % (i, j, digest, digest))
    return out


def weigh_problems(rows):
    """Pure: naming evidence is not weighing it, and only one of those two is checkable.

    Round 49 made the answer name every piece of evidence filed against the dispute. That closed the
    omission and left a hole exactly the size of the fix: "I read it" and "I never opened it" produce the
    same ledger line, because both name the document and move on. This asks the answer what happened to
    the conclusion -- two outcomes, no third -- and refuses a sentence that names a document without
    saying what followed from it. A "changed" verdict with nothing to point at is refused too: an answer
    that moved has to record what moved.
    """
    out = []
    for i, r in enumerate(rows, 1):
        if str(r.get("status", "")).lower() != "settled":
            continue
        named = sorted(str(x).strip() for x in (r.get("answered_more") or []) if str(x).strip())
        entries = r.get("answered_weigh") or []
        if not named:
            if entries:
                out.append("dispute line %d weighs evidence that was never filed against it: a verdict on a "
                           "document nobody submitted is a sentence about nothing" % i)
            continue
        if not isinstance(entries, list) or not entries:
            out.append("dispute line %d names %d piece(s) of evidence and says nothing about what they did "
                       "to the answer: 'accounted for' and 'read' are different claims, and only the second "
                       "one can be caught being false" % (i, len(named)))
            continue
        seen = {}
        bad = None
        for e in entries:
            if not isinstance(e, dict):
                bad = "dispute line %d carries a weighing that is not a record" % i
                break
            sha = str(e.get("claim_sha256") or "").strip()
            v = str(e.get("verdict") or "").strip().lower()
            if v not in VERDICTS:
                bad = ("dispute line %d says evidence %r did %r: the only two outcomes are %s, because "
                       "'considered' is what a reader cannot check" % (i, sha[:16], v, " and ".join(VERDICTS)))
                break
            if len(str(e.get("why") or "").strip()) < 20:
                bad = ("dispute line %d says %r was %s and not what followed from it: 'looked at it' with no "
                       "sentence is the same record as 'did not look'" % (i, sha[:16], v))
                break
            if sha in seen:
                bad = "dispute line %d weighs the same evidence (%r) twice" % (i, sha[:16])
                break
            seen[sha] = v
        if bad:
            out.append(bad)
            continue
        if sorted(seen) != named:
            out.append("dispute line %d names %d piece(s) of evidence and weighs %d: %s"
                       % (i, len(named), len(seen),
                          "an answer cannot weigh a subset of what it named"
                          if len(seen) < len(named) else "and weighs evidence nobody filed against it"))
            continue
        changed = [k for k, v in seen.items() if v == "changed"]
        if changed and not isinstance(r.get("led_to"), dict):
            out.append("dispute line %d says evidence %r changed the answer and records no change: an answer "
                       "that moved has to point at what moved" % (i, changed[0][:16]))
    return out


def git_changes(commits):
    """Which files each commit touched, asked of git rather than of the ledger."""
    out = {}
    for c in commits:
        try:
            r = subprocess.run(["git", "show", "--name-only", "--pretty=format:", c],
                               cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        except OSError:
            out[c] = None
            continue
        if r.returncode != 0:
            out[c] = None
            continue
        out[c] = set(x.strip().replace("\\", "/") for x in r.stdout.splitlines() if x.strip())
    return out


def diff_fingerprint(commit, path):
    """What that commit did to that file: lines added, lines removed, and the blob it left behind."""
    num = subprocess.run(["git", "show", "--numstat", "--pretty=format:", commit, "--", path],
                         cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if num.returncode != 0 or not num.stdout.strip():
        return None
    added = removed = 0
    for line in num.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
            added += int(parts[0])
            removed += int(parts[1])
    blob = subprocess.run(["git", "rev-parse", "%s:%s" % (commit, path)],
                          cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    sha = blob.stdout.strip()[:12] if blob.returncode == 0 else ""
    return {"added": added, "removed": removed, "file_sha": sha}


def fingerprints(rows):
    """Ask git about every (commit, file) the ledger actually names."""
    out = {}
    for r in rows:
        led = r.get("led_to")
        if isinstance(led, dict) and led.get("commit") and led.get("file"):
            key = (str(led["commit"]).strip(), str(led["file"]).strip().replace("\\", "/"))
            out[key] = diff_fingerprint(*key)
    return out


def led_to_problems(rows, changes, facts=None):
    """Pure: an answer either points at the change it caused, or says in words that there was none."""
    out = []
    for i, r in enumerate(rows, 1):
        if str(r.get("status", "")).lower() != "settled":
            continue
        led = r.get("led_to")
        if isinstance(led, dict):
            c = str(led.get("commit", "")).strip()
            f = str(led.get("file", "")).strip().replace("\\", "/")
            if not c or not f:
                out.append("dispute line %d says it led to a change but names no %s"
                           % (i, "commit" if not c else "file"))
                continue
            touched = changes.get(c, "?")
            if touched is None:
                out.append("dispute line %d points at commit %r, which git cannot show" % (i, c))
            elif touched == "?":
                out.append("dispute line %d points at commit %r, which was never asked about" % (i, c))
            elif f not in touched:
                out.append("dispute line %d says it led to %s, and commit %r touched %r instead: an answer "
                           "that points at the wrong file is a correction nobody can find"
                           % (i, f, c, sorted(touched)[:4]))
                continue
            else:
                want = (facts or {}).get((c, f))
                if want is None:
                    out.append("dispute line %d names %s in %r and nothing was computed for it" % (i, f, c))
                    continue
                for k in ("added", "removed", "file_sha"):
                    if led.get(k) in (None, ""):
                        out.append("dispute line %d says it led to a change and has no %s: naming the file "
                                   "is not saying what changed in it" % (i, k))
                        break
                else:
                    if (led["added"], led["removed"], led["file_sha"]) != \
                            (want["added"], want["removed"], want["file_sha"]):
                        out.append("dispute line %d records %r/-%r at %r, and git says %r/-%r at %r: a "
                                   "fingerprint that does not recompute is a citation, not a change"
                                   % (i, led["added"], led["removed"], led["file_sha"],
                                      want["added"], want["removed"], want["file_sha"]))
        elif isinstance(led, str):
            if not led.startswith("none:"):
                out.append("dispute line %d has led_to %r: neither a {commit, file} nor 'none: <reason>'"
                           % (i, led[:50]))
            elif len(led.split("none:", 1)[1].strip()) < 10:
                out.append("dispute line %d says nothing changed and gives no reason: 'acknowledged, nothing "
                           "to fix' is a legitimate outcome, and it needs a sentence" % i)
        else:
            out.append("dispute line %d is settled with no led_to: whether an answer corrected anything is "
                       "the difference between an apology and a fix" % i)
    return out


def signer_module():
    """The repository's one implementation of key identity, loaded from reports/sign.py.

    Not copied: a second key_id() would let the two halves disagree about which key is published, and
    the disagreement would look like a forged signature.
    """
    import importlib.util
    path = os.path.join(ROOT, "reports", "sign.py")
    spec = importlib.util.spec_from_file_location("orb_report_sign", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def custody_module():
    """The custody chain beside this file, loaded the same way the signer is: one implementation.

    Round 56: a key is not in a role because a comment says so. The chain says which key holds which role,
    every line in it is signed by the key it names, and a handover carries the leaving key's signature as
    well. This is the module the signer and the state file both ask.
    """
    import importlib.util
    path = os.path.join(HERE, "standing.py")
    spec = importlib.util.spec_from_file_location("orb_standing", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def witness_module():
    """Round 59: the log of where the anchor's head was published, read the same way as the rest."""
    import importlib.util
    path = os.path.join(HERE, "witness.py")
    spec = importlib.util.spec_from_file_location("orb_witness", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def stamp_module():
    """Round 60: the RFC 3161 tokens that date the witness lines, read the same way as the rest."""
    import importlib.util
    path = os.path.join(HERE, "stamp.py")
    spec = importlib.util.spec_from_file_location("orb_stamp", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def wait_module():
    """Round 62: how long each witness line sat undated, and the credential a stranger can recompute."""
    import importlib.util
    path = os.path.join(HERE, "wait.py")
    spec = importlib.util.spec_from_file_location("orb_wait", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def verify_published(row, rec):
    """(ok, why): the answer's signature holds, over this answer, and names the key we publish.

    Needs the public key only. CI holds that and never the private half, so a run here can refuse an
    unsigned answer and cannot produce a signed one.
    """
    import base64
    from cryptography.exceptions import InvalidSignature
    sign = signer_module()
    pub, kid = sign.load_public()
    if rec.get("alg") != "ed25519":
        return False, "the signature says alg %r, and the only thing this file can check is ed25519" % rec.get("alg")
    if rec.get("key_id") != kid:
        return False, ("the signature names %r while the published key is %r: an answer signed by a key "
                       "we do not publish is a name, not a fact" % (rec.get("key_id"), kid))
    msg = answer_message(row).encode("utf-8")
    try:
        pub.verify(base64.b64decode(rec.get("sig") or ""), msg)
    except (InvalidSignature, ValueError):
        return False, ("the signature does not hold over %r: either the answer was changed after it was "
                       "signed or it was signed by a different key" % answer_message(row)[:70])
    ok, why = sign.revocation_verdict(rec.get("key_id"), row.get("answered_on"))
    return ok, why


def sig_problems(rows, verify=None):
    """A settled line says who answered it; this is the part that makes saying it cost something."""
    out = []
    v = verify or verify_published
    for i, r in enumerate(rows, 1):
        if str(r.get("status", "")).lower() != "settled":
            continue
        rec = r.get("answered_sig")
        if not isinstance(rec, dict) or not str(rec.get("sig") or "").strip():
            out.append("dispute line %d is settled with no answered_sig: a settled line anyone can type "
                       "is not a record of an answer, it is a record of the word 'settled'" % i)
            continue
        if str(rec.get("signs") or "") != SIGNS:
            out.append("dispute line %d says its signature covers %r, and this checker only verifies %r: a "
                       "signature over an older message is a claim about a different set of fields"
                       % (i, str(rec.get("signs") or "")[:60], SIGNS))
            continue
        ok, why = v(r, rec)
        if not ok:
            out.append("dispute line %d: %s" % (i, why))
    return out


def rehear_problems(rows):
    """Pure: a settled answer can be questioned again, and the way to do that is a new line.

    Until round 48 the only path was editing a settled line into `open`, which erases the fact that it
    was ever answered. A rehearing is filed as its own line, naming the answer it revises and saying
    what changed; the earlier line stays exactly as it was written. Changing one's mind is a record, not
    a deletion.
    """
    import re as _re
    out = []
    settled = {}
    for r in rows:
        cs = str(r.get("claim_sha256") or "").strip()
        if cs:
            settled.setdefault(cs, []).append(str(r.get("status", "")).lower() == "settled")
    for i, r in enumerate(rows, 1):
        key = str(r.get("rehears") or "").strip()
        if not key:
            continue
        if not _re.match(r"^[0-9a-f]{16}$", key):
            out.append("dispute line %d rehears %r, which is not the sixteen hex characters a claim digest "
                       "is" % (i, key[:24]))
            continue
        if key == str(r.get("claim_sha256") or "").strip():
            out.append("dispute line %d rehears its own complaint: a line cannot revise itself" % i)
            continue
        hits = settled.get(key)
        if not hits:
            out.append("dispute line %d says it rehears the answer to %r, and no line in this ledger carries "
                       "that complaint" % (i, key))
            continue
        if not any(hits):
            out.append("dispute line %d rehears the answer to %r, and that line is not settled: there is "
                       "nothing to revise yet, and an answer nobody gave cannot be judged wrong" % (i, key))
            continue
        if len(str(r.get("why_rehear") or "").strip()) < 15:
            out.append("dispute line %d rehears an answer and does not say what changed: 'I was wrong' "
                       "without the fact that made it wrong is the same edit with a nicer word" % i)
    return out


def current_credential():
    if not os.path.exists(CHAIN):
        return None
    rows = [json.loads(l) for l in io.open(CHAIN, encoding="utf-8") if l.strip()]
    return (rows[-1].get("credential") or "").strip() if rows else None


def state_of(rows, credential, today):
    op = open_ones(rows)
    return {"as_of": credential, "checked_on": today, "disputes": len(rows), "open": len(op),
            "open_ids": [r.get("credential") for r in op],
            "changed_lines": {"added": sum(int((r.get("led_to") or {}).get("added") or 0) for r in rows
                                           if isinstance(r.get("led_to"), dict)),
                              "removed": sum(int((r.get("led_to") or {}).get("removed") or 0) for r in rows
                                             if isinstance(r.get("led_to"), dict))},
            "signed_answers": sum(1 for r in rows if isinstance(r.get("answered_sig"), dict)
                                  and str(r.get("answered_sig", {}).get("sig") or "").strip()),
            "rehears": sum(1 for r in rows if str(r.get("rehears") or "").strip()),
            "supplements": sum(1 for r in rows if str(r.get("status", "")).lower() == "supplement"),
            "supplements_at_cap": sum(1 for n in {str(r.get("supplements") or "") for r in rows
                                                  if str(r.get("status", "")).lower() == "supplement"}
                                      if n and sum(1 for q in rows
                                                   if str(q.get("supplements") or "") == n) >= MAX_SUPPLEMENTS),
            # Round 52: one reading, one open complaint. The two counts must agree, and a file where they
            # do not is refused before this is written; reporting both is what makes that checkable from
            # outside rather than a promise in a comment.
            "readings": len({str(r.get("credential") or "").strip() for r in rows
                             if str(r.get("status", "")).lower() != "supplement"}),
            "readings_open": len({str(r.get("credential") or "").strip() for r in op}),
            # Round 53: how long the oldest unanswered complaint has been waiting, and how many of them
            # carry a sentence saying who is looking. Silence is a number here, not an absence.
            "oldest_open_days": max([d for d in (_days_between(r.get("on"), today) for r in op)
                                     if d is not None] or [0]),
            "pending": sum(1 for r in op if str(r.get("pending") or "").strip()),
            "evidence_weighed": sum(len(r.get("answered_weigh") or []) for r in rows),
            "evidence_changed": sum(1 for r in rows for e in (r.get("answered_weigh") or [])
                                    if isinstance(e, dict) and str(e.get("verdict", "")).lower() == "changed"),
            "says": "no open dispute" if not op else "%d open dispute(s)" % len(op)}


# Round 53: an open complaint is a promise, and a promise with no clock on it is a mood. Past this many
# days unanswered, the row has to carry a sentence saying who is looking and where it is stuck -- not
# because the sentence makes the delay acceptable, but because silence and "nobody has looked" are the
# same file otherwise, and only one of them is honest.
MAX_SILENT_DAYS = 30

# Round 54: a note saying who is looking is a claim about a person, and a typed name is not a person any
# more than a typed signature is a signature. The note is signed over its own four fields, with the same
# published key as an answer, so "somebody is on it" becomes "this key says somebody is on it".
PENDING_SIGNS = "claim_sha256|pending_sha256|pending_by|pending_on"
KEY = os.environ.get("ORB_ANSWER_KEY") or os.path.join(os.path.expanduser("~"), ".orb_report_key.pem")

# Round 55: answering a dispute and saying somebody is looking are two jobs, and round 54 let one key do
# both. A note signed by the answering key proves the answerer can type; it does not prove anybody is
# looking, and it lets the person who is behind on a dispute certify that they are not. So the note is
# signed by a second key, published beside the first, and a note bearing the answering key's id is
# refused by name.
STANDING_PUB = os.path.join(ROOT, "trust", "keys", "standing-2026.pub.pem")
STANDING_KEY = os.environ.get("ORB_STANDING_KEY") or os.path.join(os.path.expanduser("~"),
                                                                 ".orb_standing_key.pem")


def pending_message(row):
    """Pure: the exact bytes a pending note is signed over -- four fields, in this order.

    The claim it is about, the digest of the sentence, the key that typed it, and the day it was typed.
    Not the sentence itself: the sentence is hashed for the same reason `why` is, so it can be read in
    place and still cannot be swapped after the fact. The signature says these four values were the ones
    the signer put there; it does not say the person is working on it, and nothing can.
    """
    return "%s|%s|%s|%s" % (str(row.get("claim_sha256", "")).strip(),
                            str(row.get("pending_sha256", "")).strip(),
                            str(row.get("pending_by", "")).strip(),
                            str(row.get("pending_on", "")).strip())


def standing_public(path=None):
    """(public key, key id) for the key that signs notes about who is looking.

    A separate file from the answering key on purpose: the ids are what tell a reader which job was done,
    and one key doing both would make the distinction a comment.
    """
    from cryptography.hazmat.primitives import serialization
    p = path or STANDING_PUB
    if not os.path.exists(p):
        raise SystemExit("no standing key at %s: a note about who is looking is signed by that key, and a "
                         "checkout without its public half cannot tell a note from a squiggle" % p)
    with open(p, "rb") as f:
        pub = serialization.load_pem_public_key(f.read())
    der = pub.public_bytes(serialization.Encoding.DER,
                           serialization.PublicFormat.SubjectPublicKeyInfo)
    sign = signer_module()
    return pub, sign.key_id(der)


def pending_signer(key_path=None):
    """A function that signs one note, with the standing key -- not the key that answers disputes.

    Same two refusals as an answer, for the same reason: a key that is not the published one makes a
    note nobody can look up, and a revoked key makes a note signed by somebody who is not there. And one
    more: the answering key, because a note certifying that the answerer is not behind is worth nothing.
    """
    import base64
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.serialization import load_pem_private_key
    path = key_path or STANDING_KEY
    sign = signer_module()
    _spub, kid = standing_public()
    _apub, answer_kid = sign.load_public()
    if not os.path.exists(path):
        raise SystemExit("no standing key at %s: only the holder of the standing key can say who is "
                         "looking at a dispute, and this machine does not hold it." % path)
    with open(path, "rb") as f:
        priv = load_pem_private_key(f.read(), password=None)
    der = priv.public_key().public_bytes(serialization.Encoding.DER,
                                        serialization.PublicFormat.SubjectPublicKeyInfo)
    mine = sign.key_id(der)
    if mine == answer_kid:
        raise SystemExit("the key at %s is the answering key (%s). A note that says somebody is looking, "
                         "signed by the key that answers disputes, is the person behind the dispute "
                         "certifying that they are not behind it" % (path, mine))
    if mine != kid:
        raise SystemExit("the key at %s is %s; the repository publishes %s as the standing key. A note "
                         "signed by a key nobody can look up verifies nowhere" % (path, mine, kid))
    rev = sign.revocation_for(kid)
    if rev:
        raise SystemExit("refusing to sign with %s: it was revoked as %s on %s -- %s"
                         % (kid, rev.get("kind"), rev.get("revoked_on"), rev.get("reason")))
    # Round 56: the key also has to be the one the custody record leaves in the standing role. Round 55
    # said the two jobs need two keys; this asks the file rather than the comment. Round 57 adds a second
    # way to fail here that is not about the key at all: the line may simply have run out of days.
    cust = custody_module()
    try:
        cust.require_custodian("standing", kid, rows=cust.rows_from())
    except SystemExit as e:
        raise SystemExit("the note would be signed by %s, and the custody record does not leave the "
                         "standing role with that key today: %s" % (kid, e))

    def sign_note(row):
        return {"alg": "ed25519", "key_id": kid, "signs": PENDING_SIGNS,
                "sig": base64.b64encode(priv.sign(pending_message(row).encode("utf-8"))).decode("ascii")}

    return sign_note, kid


def verify_pending(row, rec):
    """(ok, why): the note's signature holds over this note, under the standing key, and names it."""
    import base64
    from cryptography.exceptions import InvalidSignature
    sign = signer_module()
    _apub, answer_kid = sign.load_public()
    pub, kid = standing_public()
    if rec.get("alg") != "ed25519":
        return False, "the note's signature says alg %r, and the only thing this file can check is ed25519" % rec.get("alg")
    if rec.get("key_id") == answer_kid:
        return False, ("the note is signed by the answering key (%s): saying somebody is looking is a "
                       "different job from answering, and round 54 let one key do both" % answer_kid)
    if rec.get("key_id") != kid:
        return False, ("the note is signed by %r while the published standing key is %r: a note signed by "
                       "a key we do not publish is a name, not a person" % (rec.get("key_id"), kid))
    try:
        pub.verify(base64.b64decode(rec.get("sig") or ""), pending_message(row).encode("utf-8"))
    except (InvalidSignature, ValueError):
        return False, ("the note's signature does not hold over %r: either the note was changed after it "
                       "was signed or it was signed by a different key" % pending_message(row)[:70])
    return sign.revocation_verdict(rec.get("key_id"), row.get("pending_on"))


def pending_problems(rows, verify=None):
    """Pure over the rows plus a verifier: a note that says who is looking has to be signed by them.

    Round 53 accepted the operator's word for it. That made a note and a name the same shape: anyone who
    can write to the file can make a dispute look attended to, and the reader of the state file -- who is
    exactly the person the note is for -- had no way to tell a maintainer from a stranger with an editor.
    """
    out = []
    v = verify or verify_pending
    for i, r in enumerate(rows, 1):
        note = str(r.get("pending") or "").strip()
        if not note:
            continue
        rec = r.get("pending_sig")
        if not isinstance(rec, dict) or not str(rec.get("sig") or "").strip():
            out.append("dispute line %d carries a pending note and no pending_sig: an unsigned sentence "
                       "saying somebody is looking is the sentence the stranger could have typed" % i)
            continue
        if str(rec.get("signs") or "") != PENDING_SIGNS:
            out.append("dispute line %d says its note signature covers %r, and this checker only verifies "
                       "%r: a signature over an older message is a claim about different fields"
                       % (i, str(rec.get("signs") or "")[:60], PENDING_SIGNS))
            continue
        missing = [f for f in ("pending_by", "pending_on") if not str(r.get(f, "")).strip()]
        if missing:
            out.append("dispute line %d has a signed note with no %s: the signature covers four fields and "
                       "an empty one is not a value" % (i, ", ".join(missing)))
            continue
        ok, why = v(r, rec)
        if not ok:
            out.append("dispute line %d: %s" % (i, why))
    return out


def _days_between(a, b):
    """Pure: whole days from ISO date a to ISO date b, or None if either is not a date."""
    import re as _re
    if not (_re.match(r"^\d{4}-\d{2}-\d{2}$", str(a or "")) and
            _re.match(r"^\d{4}-\d{2}-\d{2}$", str(b or ""))):
        return None
    import datetime
    try:
        return (datetime.date.fromisoformat(str(b)) - datetime.date.fromisoformat(str(a))).days
    except ValueError:
        return None


def silence_problems(rows, as_of):
    """Pure: an unanswered complaint older than the cap must say who is looking.

    Round 52 closed the door on a second complaint per reading, which means an unanswered one is now the
    only way a reading can stay contested. Nothing measured how long that lasts. The age is taken against
    the date the state was last read, which is recorded in the tree, so the number is the same in CI and on
    this machine -- a clock read at check time would make a red build depend on the day it ran.

    The sentence is hashed for the same reason a late reason is: a note that can be rewritten after the
    fact records that somebody typed something, not that anybody was looking.
    """
    out = []
    if not as_of:
        return out
    for i, r in enumerate(rows, 1):
        if str(r.get("status", "")).lower() in ("settled", "supplement"):
            continue
        age = _days_between(r.get("on"), as_of)
        if age is None:
            out.append("dispute line %d carries no readable date in on: the age of an unanswered complaint "
                       "is the whole point of the line, and %r cannot be counted from"
                       % (i, str(r.get("on") or "")[:24]))
            continue
        note = str(r.get("pending") or "").strip()
        if age <= MAX_SILENT_DAYS:
            if note and str(r.get("pending_sha256") or "").strip() != why_digest(note):
                out.append("dispute line %d records a pending note %r but the sentence beside it hashes to "
                           "%r: a note that can be replaced afterwards is not a note"
                           % (i, str(r.get("pending_sha256") or "")[:16], why_digest(note)))
            continue
        if len(note) < 15:
            out.append("dispute line %d has been unanswered for %d day(s), and says nothing about who is "
                       "looking: past %d days a dispute needs one sentence naming the reader and where it "
                       "is stuck, because 'no answer yet' and 'nobody looked' are the same file otherwise"
                       % (i, age, MAX_SILENT_DAYS))
        elif str(r.get("pending_sha256") or "").strip() != why_digest(note):
            out.append("dispute line %d is %d day(s) old and its pending note hashes to %r while the "
                       "sentence beside it hashes to %r: a note that can be rewritten is a caption"
                       % (i, age, str(r.get("pending_sha256") or "")[:16], why_digest(note)))
    return out


def render(today=None):
    rows = entries()
    if rows is None:
        raise SystemExit("release/disputes.jsonl is missing: an empty ledger is a record, a missing "
                         "one is an oversight")
    bad = malformed(rows) + settled_problems(rows) + sig_problems(rows) + rehear_problems(rows) \
        + supplement_problems(rows) + one_open_problems(rows) + weigh_problems(rows) \
        + silence_problems(rows, today or _today())
    if bad:
        raise SystemExit("; ".join(bad))
    cred = current_credential()
    if not cred:
        raise SystemExit("no reading to attach this to: run release/reread.py --emit first")
    st = state_of(rows, cred, today or _today())
    # Round 56: the state carries the custody it was rendered under, so a later change to who holds which
    # key makes the stale state visible instead of leaving a reader with a document that quietly describes
    # an arrangement that has ended.
    cust = custody_module()
    st["custody"] = cust.summary(cust.rows_from())
    # Round 58: and the anchor it was written under. The chain can be shortened without the state noticing,
    # because the state is about the chain it read; the anchor is what says how long that chain was.
    st["anchor"] = cust.anchor_summary(cust.load_anchor())
    # Round 59: and the witness line it was written under -- where the head had been published when this
    # state was made.
    wm = witness_module()
    st["witness"] = wm.summary(wm.rows_from())
    # Round 60: and the tokens, from a clock that is not ours. The state records how many stamps back the
    # witness lines it was rendered against, and who issued them.
    sm = stamp_module()
    st["stamps"] = sm.summary(sm.index_rows(), sm.attempt_rows())
    # Round 62: and how long each line sat undated, as four numbers and a digest a stranger can recompute.
    wm_ = wait_module()
    wrows_ = wm_.witness_rows()
    st["wait"] = wm_.summary(wm_.account(wrows_, wm_.index_rows(), wm_.attempt_rows()))
    st["wait"]["credential"] = wm_.credential(wm_.account(wrows_, wm_.index_rows(), wm_.attempt_rows()))
    io.open(STATE, "w", encoding="utf-8", newline="\n").write(
        json.dumps(st, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    parts = cred.split()
    print("dispute state: %s, as of %s"
          % (st["says"], (parts[1] if len(parts) > 1 else cred)[:12]))
    return st


def check():
    out = []
    rows = entries()
    if rows is None:
        return ["release/disputes.jsonl is missing: a repository where nobody looked and a repository "
                "where nobody disputed look the same from outside, and this file is the difference"]
    out.extend(malformed(rows))
    out.extend(settled_problems(rows))
    # Round 71: and an answer to a refusal has to quote the row it answered.
    out.extend(refusal_answer_problems(rows, _page_lines_across_history()))
    out.extend(sig_problems(rows))
    out.extend(rehear_problems(rows))
    out.extend(supplement_problems(rows))
    out.extend(one_open_problems(rows))
    out.extend(weigh_problems(rows))
    out.extend(pending_problems(rows))
    # Round 56: the chain is checked here too, because a note is only worth the role its key is in, and
    # the state has to have been written under the custody that holds now.
    cust = custody_module()
    crows = cust.rows_from()
    out.extend(cust.chain_problems(crows))
    anchor = cust.load_anchor()
    out.extend(cust.anchor_problems(crows, anchor))
    # Round 59: and the head has to have gone somewhere outside, in a way the log of where holds up.
    wm = witness_module()
    wrows = wm.rows_from()
    out.extend(wm.witness_problems(anchor, cust.ANCHOR, wrows))
    # Round 60: and every one of those lines has to carry a timestamp from a pinned authority, verified
    # from the token bytes rather than taken from the index. Round 61: and a line that has none has to be
    # young and asked-about, so "the clock was down" cannot be mistaken for "nobody bothered".
    sm = stamp_module()
    out.extend(sm.stamp_problems(wrows, sm.index_rows(), None, None, sm.attempt_rows()))
    # Round 62: and no line waited past its deadline for a date. The account is the same three files read
    # for a different question -- not "is the date real", but "how late was it".
    wm_ = wait_module()
    acct = wm_.account(wrows, sm.index_rows(), sm.attempt_rows())
    out.extend(wm_.problems(acct))
    now = cust.summary(crows)
    if now["answering"] == now["standing"]:
        out.append("one key holds both the answering and the standing role (%s): the two jobs the last two "
                   "rounds separated are back in one hand" % (now["standing"] or "(nobody)"))
    commits = sorted({r["led_to"]["commit"] for r in rows
                      if isinstance(r.get("led_to"), dict) and str(r["led_to"].get("commit", "")).strip()})
    if commits:
        out.extend(led_to_problems(rows, git_changes(commits), fingerprints(rows)))
    if not os.path.exists(STATE):
        return out + ["no dispute state: an empty ledger with no record of when it was read is an "
                      "empty file"]
    st = json.load(io.open(STATE, encoding="utf-8"))
    cred = current_credential()
    if cred is None:
        return out + ["no reading in release/rereads.jsonl, so the state cannot be about one"]
    if (st.get("as_of") or "").strip() != cred:
        out.append("the dispute state is about %r and the reading in the tree is %r: a finding has to "
                   "be re-affirmed against the reading it is about, or it is a finding about an older "
                   "reading wearing the new one's name"
                   % ((st.get("as_of") or "")[:40], cred[:40]))
    want = state_of(rows, cred, st.get("checked_on"))
    if st.get("open") != want["open"] or st.get("disputes") != want["disputes"]:
        out.append("the state says %r dispute(s), %r open; the ledger holds %r and %r"
                   % (st.get("disputes"), st.get("open"), want["disputes"], want["open"]))
    out.extend(silence_problems(rows, st.get("checked_on")))
    if st.get("custody") != now:
        out.append("the state was written under custody %r and the chain now says %r: who holds the keys "
                   "changed, and a state that still describes the old arrangement is a document about a "
                   "repository that no longer exists"
                   % (st.get("custody"), now))
    # Round 58: and under the same anchor. A state rendered against a nine-line chain and read beside a
    # seven-line one is a document about a shorter chain than the one it was written for.
    if st.get("anchor") != cust.anchor_summary(anchor):
        out.append("the state was written under anchor %r and the anchor in the tree is %r: the chain it "
                   "describes is not the chain that was signed for" % (st.get("anchor"),
                                                                       cust.anchor_summary(anchor)))
    if st.get("witness") != wm.summary(wrows):
        out.append("the state was written under witness %r and the witness log now says %r: the head it was "
                   "rendered against is not the head that was published"
                   % (st.get("witness"), wm.summary(wrows)))
    if st.get("stamps") != sm.summary(sm.index_rows(), sm.attempt_rows()):
        out.append("the state was written under %r stamp(s) and the tree holds %r: a token was added or "
                   "removed after the state was rendered, and the state is a claim about a tree that has "
                   "moved" % ((st.get("stamps") or {}).get("count"),
                              (sm.summary(sm.index_rows(), sm.attempt_rows()) or {}).get("count")))
    # Round 62: and the wait account in the state has to be the one the tree computes now.
    wm_ = wait_module()
    now_wait = wm_.summary(wm_.account(wrows, sm.index_rows(), sm.attempt_rows()))
    have_wait = dict(st.get("wait") or {})
    have_wait.pop("credential", None)
    if have_wait != now_wait:
        out.append("the state was written with a wait account of %r and the tree computes %r: a line was "
                   "dated, or stopped being dated, after the state was rendered"
                   % (have_wait, now_wait))
    return out


def _today():
    import datetime
    return datetime.date.today().isoformat()


def selftest():
    checks = []

    def c(name, ok):
        checks.append((name, ok))

    good = {"on": "2026-12-09", "by": "someone", "credential": "orb-read a b c 1",
            "claim": "the count is wrong", "status": "open"}
    settled = dict(good, status="settled")
    c("an empty ledger has no open disputes", open_ones([]) == [])
    c("an open dispute is counted", len(open_ones([good])) == 1)
    c("a settled dispute is not", open_ones([settled]) == [])
    c("a state of no disputes says so in words", state_of([], "orb-read a", "d")["says"] ==
      "no open dispute")
    c("a state with one open dispute counts it", state_of([good], "orb-read a", "d")["open"] == 1)
    c("a dispute with no claim is refused", malformed([dict(good, claim="")]) != [])
    c("a dispute with no author is refused", malformed([dict(good, by=" ")]) != [])
    answered = dict(settled, answered_by="Steven", answered_on="2026-12-09",
                    answered_as_of="orb-read a b c 1", why="recounted and the count is 2553",
                    why_sha256=why_digest("recounted and the count is 2553"),
                    claim_sha256=hashlib.sha256(good["claim"].encode("utf-8")).hexdigest()[:16],
                    led_to="none: the reading was right and the credential matches")
    c("a settled line that says who answered it is accepted", settled_problems([answered]) == [])
    c("a settled line whose reason was replaced afterwards is refused",
      settled_problems([dict(answered, why="nobody looked at this, we just closed it")]) != [])
    c("a settled line that carries no digest of its reason is refused",
      settled_problems([dict(answered, why_sha256="")]) != [])
    c("a settled line with no author is refused", settled_problems([settled]) != [])
    c("a settled line whose claim was rewritten is refused",
      settled_problems([dict(answered, claim=good["claim"] + " (and the count is fine)")]) != [])
    fixed = dict(answered, led_to={"commit": "abc1234def56", "file": "release/reread.py",
                                   "added": 12, "removed": 3, "file_sha": "0123456789ab"})
    fact = {("abc1234def56", "release/reread.py"): {"added": 12, "removed": 3, "file_sha": "0123456789ab"}}
    c("an answer that names the change it caused is accepted",
      led_to_problems([fixed], {"abc1234def56": {"release/reread.py", "docs/x.md"}}, fact) == [])
    c("an answer pointing at the wrong file is refused",
      led_to_problems([fixed], {"abc1234def56": {"docs/x.md"}}, fact) != [])
    c("a settled line with no led_to is refused",
      settled_problems([dict(answered, led_to="")]) != [])
    c("a named change with no line counts is refused",
      led_to_problems([dict(fixed, led_to={"commit": "abc1234def56", "file": "release/reread.py"})],
                      {"abc1234def56": {"release/reread.py"}}, fact) != [])
    c("a fingerprint that does not recompute is refused",
      led_to_problems([dict(fixed, led_to={"commit": "abc1234def56", "file": "release/reread.py",
                                           "added": 1, "removed": 3, "file_sha": "0123456789ab"})],
                      {"abc1234def56": {"release/reread.py"}}, fact) != [])
    c("an answer that says nothing changed needs a reason",
      led_to_problems([dict(answered, led_to="none: ")], {}) != [])

    # The signature cases run on a key generated here, in memory. The self-test therefore holds no
    # private key, and a machine with only the public half can still run every one of them.
    import base64
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    priv = Ed25519PrivateKey.generate()

    def as_signed(row, key=None):
        k = key or priv
        rec = {"alg": "ed25519", "key_id": "ed25519:selftest", "signs": SIGNS,
               "sig": base64.b64encode(k.sign(answer_message(row).encode("utf-8"))).decode("ascii")}
        return dict(row, answered_sig=rec)

    def vf(row, rec):
        if rec.get("key_id") != "ed25519:selftest":
            return False, "names %r, not the key this test publishes" % rec.get("key_id")
        try:
            priv.public_key().verify(base64.b64decode(rec["sig"]), answer_message(row).encode("utf-8"))
        except (InvalidSignature, ValueError):
            return False, "the signature does not hold over %r" % answer_message(row)[:70]
        return True, "ed25519 verified"

    c("the message a signature covers names the claim, the reason, the evidence, the verdicts, the change, "
      "the day and the row quoted",
      answer_message(answered) ==
      "%s|%s|-|-|none:the reading was right and the credential matches|2026-12-09|"
      % (answered["claim_sha256"], answered["why_sha256"]))
    c("a message that quotes no row ends in an empty field rather than in five fields",
      answer_message(answered).count("|") == 6 and answer_message(answered).endswith("|"))
    c("a settled line with no signature is refused", sig_problems([answered], vf) != [])
    c("a signature that holds is accepted", sig_problems([as_signed(answered)], vf) == [])
    signed_once = as_signed(answered)
    edited_led = dict(signed_once, led_to="none: something else entirely, typed later")
    edited_day = dict(signed_once, answered_on="2026-12-10")
    c("an answer whose change was edited after signing is refused", sig_problems([edited_led], vf) != [])
    c("an answer whose day was edited after signing is refused", sig_problems([edited_day], vf) != [])
    c("a signature from another key is refused",
      sig_problems([as_signed(answered, Ed25519PrivateKey.generate())], vf) != [])
    c("a signature naming an unpublished key is refused",
      sig_problems([dict(as_signed(answered), answered_sig={"alg": "ed25519", "key_id": "ed25519:other",
                                                           "sig": "AAAA"})], vf) != [])
    c("the state counts the answers that carry a signature",
      state_of([as_signed(answered)], "orb-read a", "d")["signed_answers"] == 1)
    # A signature made under the previous message shape names three fields, and is refused by name
    # rather than verified against a rule it never claimed to follow.
    old = dict(as_signed(answered))
    old["answered_sig"] = dict(old["answered_sig"], signs="claim_sha256|led_to|answered_on")
    c("a signature that says it covers the older three fields is refused",
      sig_problems([old], vf) != [])

    # Rehearing: a later line can question an earlier answer, and the earlier line is not touched.
    claim_digest = answered["claim_sha256"]
    rehear = {"on": "2026-12-09", "by": "someone else", "credential": "orb-read a b c 1",
              "claim": "the recount was right but the 2553 came from a shallow clone",
              "why_rehear": "the clone that produced 2553 was depth one, so the count was of a prefix",
              "rehears": claim_digest, "status": "open"}
    c("a rehearing that names a settled answer is accepted", rehear_problems([answered, rehear]) == [])
    c("a rehearing of a line that was never answered is refused",
      rehear_problems([dict(answered, status="open"), rehear]) != [])
    c("a rehearing that names no line is refused",
      rehear_problems([answered, dict(rehear, rehears="0" * 16)]) != [])
    c("a line cannot rehear itself",
      rehear_problems([dict(rehear, claim_sha256=claim_digest)]) != [])
    c("a rehearing with no reason is refused",
      rehear_problems([answered, dict(rehear, why_rehear="wrong")] ) != [])
    c("the state counts the lines that rehear an answer",
      state_of([answered, rehear], "orb-read a", "d")["rehears"] == 1)

    # Round 49: evidence added to a dispute that is still open is its own line, and the answer has to
    # name it. The distinction from a rehearing is which side is still standing: an open complaint is
    # added to, a settled answer is revised.
    more = {"on": "2026-12-09", "by": "someone", "credential": good["credential"],
            "claim": "also: the same clause in the 2025 edition says 2559",
            "status": "supplement", "supplements": claim_digest,
            "claim_sha256": hashlib.sha256(b"also: the same clause in the 2025 edition says 2559").hexdigest()[:16],
            "added": "the 2025 edition of the same clause, which they did not quote",
            "late_because": "I found the 2025 edition after I had already sent the first message",
            "late_sha256": why_digest("I found the 2025 edition after I had already sent the first message")}
    openrow = dict(good, claim_sha256=claim_digest)
    c("evidence added to an open dispute is accepted", supplement_problems([openrow, more]) == [])
    c("a supplement is not counted as a second open dispute",
      len(open_ones([openrow, more])) == 1 and state_of([openrow, more], "orb-read a", "d")["supplements"] == 1)
    c("a supplement pointing at no dispute above it is refused",
      supplement_problems([more]) != [])
    c("a supplement pointing at a complaint digest that is not the one above it is refused",
      supplement_problems([openrow, dict(more, supplements="0" * 16)]) != [])
    c("a supplement with no sentence saying what it adds is refused",
      supplement_problems([openrow, dict(more, added="here is more")]) != [])
    c("the same evidence filed twice against one dispute is refused",
      supplement_problems([openrow, more, dict(more, on="2026-12-10")]) != [])
    c("a line cannot supplement itself",
      supplement_problems([dict(more, supplements=more["claim_sha256"])]) != [])

    # Round 51: why it was not in the first message, and how many times a dispute can grow. An unbounded
    # supplement voids the answer's signature every time it is filed, which makes "keep the answer
    # unsigned" a strategy.
    c("evidence with a reason for arriving late is accepted",
      supplement_problems([openrow, more]) == [])
    c("evidence with no reason for arriving late is refused",
      supplement_problems([openrow, dict(more, late_because="")]) != [])
    c("a one-word reason for arriving late is refused",
      supplement_problems([openrow, dict(more, late_because="later")]) != [])
    c("a late reason replaced after it was filed is refused",
      supplement_problems([openrow, dict(more, late_because="the printer only produced it this morning")]) != [])

    def piece(n):
        claim = "also: piece %d of the same clause in the 2025 edition says 2559" % n
        return {"on": "2026-12-0%d" % min(n + 1, 9), "by": "someone", "credential": good["credential"],
                "claim": claim, "claim_sha256": hashlib.sha256(claim.encode("utf-8")).hexdigest()[:16],
                "status": "supplement", "supplements": claim_digest,
                "added": "piece %d of the 2025 edition, which they did not quote" % n,
                "late_because": "I found piece %d of the 2025 edition after sending the first message" % n,
                "late_sha256": why_digest("I found piece %d of the 2025 edition after sending the first "
                                          "message" % n)}

    three = [openrow] + [piece(n) for n in (1, 2, 3)]
    c("three pieces of evidence on one open dispute are accepted", supplement_problems(three) == [])
    c("a fourth piece on the same dispute is refused, and the other routes are named",
      supplement_problems(three + [piece(4)]) != [] and
      "rehearing" in supplement_problems(three + [piece(4)])[0])
    c("the state counts a dispute that has reached the cap",
      state_of(three, "orb-read a", "d")["supplements_at_cap"] == 1
      and state_of(three[:2], "orb-read a", "d")["supplements_at_cap"] == 0)
    c("the signed message says which evidence it answers",
      more_of(dict(answered, answered_more=[more["claim_sha256"]])) == more["claim_sha256"])
    c("an answer with no evidence added says so, and does not say nothing",
      more_of(answered) == "-" and more_of(dict(answered, answered_more=[])) == "-")
    c("an answer that leaves out evidence added to the dispute is refused",
      settled_problems([openrow, more, answered]) != [])
    c("an answer that names the evidence and the reason for it is accepted",
      settled_problems([openrow, more, dict(answered, answered_more=[more["claim_sha256"]])]) == [])
    c("an answer that names evidence nobody filed is refused",
      settled_problems([answered, dict(answered, answered_more=["f" * 16])]) != [])

    # Round 52: one reading, one open complaint. Round 51's cap said "file a new complaint" past three
    # pieces, which priced nothing: a fresh complaint means a fresh digest and three more pieces.
    second = dict(openrow, claim="the count is wrong in a slightly different way",
                  claim_sha256=hashlib.sha256(b"the count is wrong in a slightly different way")
                  .hexdigest()[:16])
    c("one open complaint on a reading is accepted", one_open_problems([openrow]) == [])
    c("a second open complaint on the same reading is refused, and the open routes are named",
      one_open_problems([openrow, second]) != [] and
      "supplements" in one_open_problems([openrow, second])[0])
    c("two complaints on different readings are not each other's business",
      one_open_problems([openrow, dict(second, credential="orb-read ffff e c 9")]) == [])
    c("a complaint filed after the reading was answered must be a rehearing",
      one_open_problems([dict(answered, credential=openrow["credential"]), second]) != [] and
      "rehears" in one_open_problems([dict(answered, credential=openrow["credential"]), second])[0])
    c("the same complaint filed as a rehearing is accepted",
      one_open_problems([dict(answered, credential=openrow["credential"]),
                         dict(second, rehears=answered["claim_sha256"],
                              why_rehear="the answer counted the 2024 edition and never the 2025 one")]) == [])
    c("evidence added to an open complaint is not a second complaint",
      one_open_problems([openrow, more]) == [])
    c("the state counts readings and open readings, and they are the same number by construction",
      state_of([openrow, more], "orb-read a", "d")["readings"] == 1
      and state_of([openrow, more], "orb-read a", "d")["readings_open"] == 1)

    # Round 53: an unanswered complaint has an age, and past the cap the age needs a sentence beside it.
    old = dict(openrow, on="2026-11-01")
    note = "I have it open on my desk and the second reader is on leave until Friday"
    c("a fresh complaint says nothing about who is looking, and is not asked to",
      silence_problems([openrow], "2026-12-09") == [])
    c("a complaint past the cap with no sentence is refused",
      silence_problems([old], "2026-12-09") != [] and
      "30" in silence_problems([old], "2026-12-09")[0])
    c("the same complaint with a sentence naming the reader is accepted",
      silence_problems([dict(old, pending=note, pending_sha256=why_digest(note))], "2026-12-09") == [])
    c("a sentence replaced after it was recorded is refused",
      silence_problems([dict(old, pending=note,
                             pending_sha256=why_digest("nobody has looked at this and nobody will"))],
                       "2026-12-09") != [])
    c("a one-word sentence is refused like no sentence at all",
      silence_problems([dict(old, pending="soon", pending_sha256=why_digest("soon"))], "2026-12-09") != [])
    c("the state reports the age of the oldest open complaint",
      state_of([dict(openrow, on="2026-12-01")], "orb-read a", "2026-12-09")["oldest_open_days"] == 8)
    c("a settled complaint has no age to report",
      state_of([dict(openrow, on="2026-01-01", status="settled")], "orb-read a",
               "2026-12-09")["oldest_open_days"] == 0)

    # Round 54: the note is signed, because a typed name is not a person and the reader of the state has
    # no way to tell a maintainer from a stranger with an editor.
    signed = dict(old, pending=note, pending_sha256=why_digest(note), pending_by="ed25519:abcd",
                  pending_on="2026-11-02",
                  pending_sig={"alg": "ed25519", "key_id": "ed25519:abcd", "signs": PENDING_SIGNS,
                               "sig": "AAAA"})
    yes = lambda row, rec: (True, "ok")  # noqa: E731  a stand-in for the key the checker really uses
    no = lambda row, rec: (False, "signed by a key we do not publish")  # noqa: E731
    c("a signed note over four fields passes", pending_problems([signed], verify=yes) == [])
    c("an unsigned note is refused by name",
      pending_problems([dict(signed, pending_sig=None)], verify=yes) != [] and
      "pending_sig" in pending_problems([dict(signed, pending_sig=None)], verify=yes)[0])
    c("a note whose signature covers an older message is refused",
      pending_problems([dict(signed, pending_sig=dict(signed["pending_sig"], signs="claim_sha256"))],
                       verify=yes) != [])
    c("a note that does not verify is refused",
      pending_problems([signed], verify=no) != [] and
      "do not publish" in pending_problems([signed], verify=no)[0])
    c("a signed note with no pending_on is refused: an empty field is not a value",
      pending_problems([dict(signed, pending_on="")], verify=yes) != [])
    c("the note's message is the four fields in order",
      pending_message(signed) == "%s|%s|ed25519:abcd|2026-11-02"
      % (signed["claim_sha256"], signed["pending_sha256"]))
    c("a complaint with no note is not asked for a signature", pending_problems([openrow], verify=no) == [])
    c("the standing key and the answering key are different keys",
      standing_public()[1] != signer_module().load_public()[1] and
      standing_public()[1].startswith("ed25519:"))
    c("a note bearing the answering key's id is refused by name, not by verification",
      "answering key" in verify_pending(dict(signed, pending_by="ed25519:x"),
                                        {"alg": "ed25519",
                                         "key_id": signer_module().load_public()[1],
                                         "signs": PENDING_SIGNS, "sig": "AAAA"})[1])

    # Round 56: the two keys are only two roles if the tree says who holds which. The chain is read here,
    # and the gate a signer passes is the chain's last line for its role rather than a comment.
    cust = custody_module()
    crows = cust.rows_from()
    c("the custody chain leaves the standing role with the published standing key",
      cust.current(crows, "standing")["kid"] == standing_public()[1])
    c("and the answering role with the answering key",
      cust.current(crows, "answering")["kid"] == signer_module().load_public()[1])
    c("the chain admits the two roles are held by one person, in as many words",
      cust.summary(crows)["keys_split"] and not cust.summary(crows)["holders_split"])
    try:
        cust.require_custodian("standing", signer_module().load_public()[1], rows=crows)
        c("the custody gate refuses the answering key for the standing role", False)
    except SystemExit:
        c("the custody gate refuses the answering key for the standing role", True)
    c("the state a render writes carries the custody it was written under",
      "custody" in json.load(io.open(STATE, encoding="utf-8")))

    # Round 57: the chain has an end, and a signer on the far side of it is not a signer.
    c("the custody chain in the tree is still speaking today",
      cust.chain_problems(crows) == [] and not any(cust.summary(crows)["expired"].values()))
    c("every role in the chain names the day its line stops",
      all(str(r.get("until") or "").strip() for r in crows))
    try:
        cust.require_custodian("standing", standing_public()[1], rows=crows, as_of="2027-12-10")
        c("past the end date the right key no longer signs as the standing role", False)
    except SystemExit as e:
        c("past the end date the right key no longer signs as the standing role",
          "stopped speaking" in str(e))

    # Round 58: how long the chain is, and what it hashes to, signed by both keys -- so a chain with its
    # last line deleted is a disagreement with something two parties signed rather than a smaller chain.
    anchor = cust.load_anchor()
    c("the anchor in the tree covers the chain that is in the tree",
      anchor is not None and cust.anchor_problems(crows, anchor) == [])
    c("the anchor carries a signature from each of the two roles, and they differ",
      sorted((anchor.get("sigs") or {}).keys()) == ["answering", "standing"]
      and anchor["sigs"]["answering"]["key_id"] != anchor["sigs"]["standing"]["key_id"])
    c("the state a render writes carries the anchor it was written under",
      "anchor" in json.load(io.open(STATE, encoding="utf-8")))

    # Round 59: the head has to have been published somewhere, and the log of where has to hold up.
    wm = witness_module()
    wrows = wm.rows_from()
    c("the anchor's head is recorded as published outside this repository",
      bool(wrows) and wm.witness_problems(anchor, cust.ANCHOR, wrows) == [])
    c("and the place it names is not a path in this checkout",
      bool(wrows) and (wrows[-1]["where"].startswith("git:") or "://" in wrows[-1]["where"]))
    c("the state a render writes carries the witness line it was written under",
      "witness" in json.load(io.open(STATE, encoding="utf-8")))

    # Round 60: and every witness line has to carry a timestamp from an authority outside this project.
    sm = stamp_module()
    srows = sm.index_rows()
    c("every witness line in the tree carries a timestamp that verifies",
      bool(wrows) and sm.stamp_problems(wrows, srows) == [])
    c("and the authority that issued them is one this tree pinned before asking",
      bool(srows) and (srows[-1].get("signed_by") or "") != ""
      and any(p.get("spki_sha256") == srows[-1].get("spki_sha256") for p in sm.pins()))
    c("the state a render writes carries the stamps it was written under",
      "stamps" in json.load(io.open(STATE, encoding="utf-8")))
    c("a stamp summary counts the tokens and names the authority",
      (sm.summary([{"gen_time": "2026-12-10T09:00:00+00:00", "signed_by": "X", "line_sha256": "a" * 64,
                    "token_sha256": "b" * 64}]) or {}).get("count") == 1)
    c("no tokens is no summary, not a zero",
      sm.summary([]) is None)
    # Round 61: and a line without a token is a clock, not a hole. The check has to know whether anybody
    # asked, and how long it has been waiting.
    arows = sm.attempt_rows()
    c("the tree records every attempt at a clock, including the ones that failed",
      bool(arows) and all(str(a.get("outcome") or "") in ("issued", "unavailable", "refused") for a in arows))
    c("and every token in the index has an attempt row behind it",
      bool(srows) and all(any(a.get("line_sha256") == r.get("line_sha256") for a in arows) for r in srows))
    c("a tree with no attempt log and no token log is refused",
      sm.stamp_problems(wrows, None) != [])
    c("an undated line with no attempt behind it is refused",
      any("no attempt behind it" in p for p in sm.stamp_problems(
          [{"at": "2026-12-10", "line": "orb-anchor v1 nobody asked"}], [], "2026-12-10", None, [])))
    c("the summary says how many asks there were and how long a line may wait",
      (sm.summary(srows, arows) or {}).get("asks") == len(arows) and
      (sm.summary(srows, arows) or {}).get("max_wait_days") == sm.MAX_WAIT_DAYS)

    # Round 62: and the wait account, which is the same three files read for "how late" instead of "is it
    # real" -- four numbers and a digest that a reader can recompute without running anything of ours.
    wa = wait_module()
    wrows2 = wa.witness_rows()
    acct = wa.account(wrows2, wa.index_rows(), wa.attempt_rows())
    c("nothing in the tree waited past the deadline for its date", wa.problems(acct) == [])
    c("and the account covers every witness line the tree publishes", len(acct) == len(wrows2))
    c("the credential the tree prints is one the tree reproduces",
      wa.compare(wa.credential(acct), acct) == [] and wa.credential(acct).startswith("orb-wait v1 lines="))
    c("the state a render writes carries the wait account and its credential",
      "wait" in json.load(io.open(STATE, encoding="utf-8"))
      and str((json.load(io.open(STATE, encoding="utf-8")).get("wait") or {}).get("credential") or "")
      .startswith("orb-wait v1"))
    c("a credential whose digest belongs to another tree is refused",
      wa.compare(wa.credential(acct)[:-12] + "0" * 12, acct) != [])

    # Round 50: naming a document and reading it are different claims, so the answer says what each
    # piece did to the conclusion. Two outcomes, and a "changed" that points at nothing is refused.
    held = {"claim_sha256": more["claim_sha256"], "verdict": "held",
            "why": "recounted with the 2025 edition included and the count is 2553 either way"}
    weighed = dict(answered, answered_more=[more["claim_sha256"]], answered_weigh=[held])
    c("an answer that says the evidence held is accepted",
      weigh_problems([openrow, more, weighed]) == [])
    c("the signed message carries the weighing beside the evidence",
      weigh_of(weighed) == "%s=held" % more["claim_sha256"] and
      "%s=held" % more["claim_sha256"] in answer_message(weighed))
    c("an answer that names the evidence and weighs nothing is refused",
      weigh_problems([openrow, more, dict(answered, answered_more=[more["claim_sha256"]])]) != [])
    c("a verdict outside the two outcomes is refused",
      weigh_problems([openrow, more, dict(weighed, answered_weigh=[dict(held, verdict="considered")])]) != [])
    c("a weighing with no sentence saying what followed is refused",
      weigh_problems([openrow, more, dict(weighed, answered_weigh=[dict(held, why="looked")])]) != [])
    c("a weighing that covers only part of what was named is refused",
      weigh_problems([openrow, more, dict(weighed, answered_more=[more["claim_sha256"], "a" * 16])]) != [])
    c("a weighing of evidence nobody filed is refused",
      weigh_problems([openrow, more, dict(answered, answered_weigh=[held])]) != [])
    c("the same evidence weighed twice is refused",
      weigh_problems([openrow, more, dict(weighed, answered_weigh=[held, dict(held)])]) != [])
    c("evidence that changed the answer and no change recorded is refused",
      weigh_problems([openrow, more, dict(weighed, answered_weigh=[dict(held, verdict="changed")])]) != [])
    c("evidence that changed the answer, with the change recorded, is accepted",
      weigh_problems([openrow, more, dict(weighed, answered_weigh=[dict(held, verdict="changed")],
                                          led_to={"commit": "abc1234def56", "file": "release/reread.py",
                                                  "added": 4, "removed": 1, "file_sha": "0123456789ab"})]) == [])
    c("the state counts what the weighing says, not how many answers exist",
      state_of([openrow, more, weighed], "orb-read a", "d")["evidence_weighed"] == 1
      and state_of([openrow, more, weighed], "orb-read a", "d")["evidence_changed"] == 0)

    # Round 71: an answer to a refusal quotes the row it answered, and the signature covers the bytes.
    qrow = ("| `690ef959ec4c` | gap | not placed | v136 (round 18) at `f337` | v172 (round 31) at "
            "`e73b` | the ledger is 13 rounds wide |")
    ref_dispute = {"on": "2026-12-10", "by": "Jane Doe", "credential": "refusal 690ef959ec4c",
                   "claim": "690ef959ec4c is refused on the page as not placed; recomputed round 19",
                   "status": "open", "kind": "refusal", "refused_round": 19}
    ref_dispute["claim_sha256"] = hashlib.sha256(ref_dispute["claim"].encode("utf-8")).hexdigest()[:16]
    ref_answer = dict(ref_dispute, status="settled", answered_by="Steven Zhao",
                      answered_on="2026-12-10", answered_as_of="7e946de712ec",
                      why="the commit was made in round 19 and the census that closed it exists",
                      led_to={"kind": "none", "note": "the reading was right, the page was behind"},
                      quoted_row=qrow, quoted_row_sha256=row_digest(qrow))
    ref_answer["why_sha256"] = why_digest(ref_answer["why"])
    c("an answer to a refusal that quotes the row is accepted", refusal_answer_problems([ref_answer], [qrow]) == [])
    c("an answer to a refusal with no quote is refused",
      any("no quoted_row" in x for x in refusal_answer_problems([dict(ref_answer, quoted_row="")], [qrow])))
    c("a quoted row whose bytes do not match its digest is refused",
      any("not the bytes the digest is over" in x
          for x in refusal_answer_problems([dict(ref_answer, quoted_row=qrow.replace("13 rounds",
                                                                                    "13 round"))], [qrow])))
    c("a quoted line that is not a refusal row is refused",
      any("not a refusal row" in x
          for x in refusal_answer_problems([dict(ref_answer, quoted_row="| `690ef959ec4c` | x | round 19 | "
                                                                  "v1 | v2 | why |",
                                               quoted_row_sha256=row_digest(
                                                   "| `690ef959ec4c` | x | round 19 | v1 | v2 | why |"))],
                                          [qrow])))
    c("a quoted row that was never on the page is refused",
      any("no committed version" in x
          for x in refusal_answer_problems([ref_answer], [qrow.replace("13 rounds wide", "12 rounds wide")])))
    other = qrow.replace("690ef959ec4c", "b59adaf83ac8")
    c("a quoted row about a different commit is refused",
      any("about the commit it answers" in x
          for x in refusal_answer_problems([dict(ref_answer, quoted_row=other,
                                                 quoted_row_sha256=row_digest(other))], [qrow, other])))
    placed = {k: v for k, v in ref_answer.items() if k != "kind"}
    placed = dict(placed, credential="orb-read 278e03b6 ec302a18714c 37010b02a87572d0 2553",
                  quoted_row="", quoted_row_sha256="")
    c("an answer to a reading dispute is not asked for a row",
      refusal_answer_problems([placed], [qrow]) == [])
    c("the row digest is over the trimmed bytes, so an indent around it changes nothing",
      row_digest("   " + qrow + "  ") == row_digest(qrow) == ref_answer["quoted_row_sha256"])
    c("the signed message carries the quoted row's digest when there is one",
      answer_message(ref_answer).endswith("|" + ref_answer["quoted_row_sha256"])
      and answer_message(ref_answer).count("|") == 6)
    c("the record's signed shape names seven fields, the last being the quoted row",
      SIGNS.split("|")[-1] == "quoted_row_sha256" and len(SIGNS.split("|")) == len(SIGNED_FIELDS) == 7)

    for name, ok in checks:
        print("  %s %s" % ("ok  " if ok else "FAIL", name))
    print("dispute self-test %d/%d" % (sum(1 for _n, ok in checks if ok), len(checks)))
    return 0 if all(ok for _n, ok in checks) else 1


def record_pending(digest, says, on=None, sign=None):
    """Write the sentence that says who is looking at an unanswered complaint, then re-render.

    Round 53 wrote the sentence and its digest. Round 54 signs it: the same published key that answers a
    dispute also says who is looking, because a note nobody signed is a note anyone could have written --
    and the reader of the state file is exactly the person who cannot tell the difference.
    """
    rows = entries()
    if rows is None:
        raise SystemExit("release/disputes.jsonl is missing: there is nothing to record a note about")
    says = (says or "").strip()
    if len(says) < 15:
        raise SystemExit("a pending note has to be a sentence naming the reader and where it is stuck: "
                         "%r is not one" % says[:40])
    hit = [r for r in rows if str(r.get("claim_sha256") or "").strip() == str(digest or "").strip()
           and str(r.get("status", "")).lower() not in ("settled", "supplement")]
    if not hit:
        raise SystemExit("%r is not an open complaint in this ledger: a note about a dispute nobody filed "
                         "is a note about nothing" % str(digest or "")[:24])
    row = hit[-1]
    row["pending"] = says
    row["pending_sha256"] = why_digest(says)
    row["pending_on"] = (on or _today()).strip()
    sign_note, kid = (sign or pending_signer())
    row["pending_by"] = kid
    row["pending_sig"] = sign_note(row)
    io.open(LEDGER, "w", encoding="utf-8", newline="\n").write(
        "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows))
    st = render()
    print("pending note signed by %s on %s: %s" % (kid, row["pending_on"], says))
    return st


def main(argv):
    if "--selftest" in argv:
        return selftest()
    if "--render" in argv:
        render()
        return 0
    if "--pending" in argv:
        i = argv.index("--pending")
        digest = argv[i + 1] if len(argv) > i + 1 else ""
        says = ""
        if "--says" in argv:
            j = argv.index("--says")
            says = argv[j + 1] if len(argv) > j + 1 else ""
        on = None
        if "--on" in argv:
            k = argv.index("--on")
            on = argv[k + 1] if len(argv) > k + 1 else None
        record_pending(digest, says, on)
        return 0
    bad = check()
    for b in bad:
        print("  BROKEN " + b)
    print("%d problem(s)" % len(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))