#!/usr/bin/env python3
"""A checkpoint that lets someone else prove the ledger is complete, not trust that it is.

`records/ledger-lock.json` answers "does the ledger now differ from the last time we looked" for the
person holding this repository. It cannot answer the question a holder outside it has: was this the
whole ledger when the checkpoint was taken? A prefix of a hash chain is still a valid hash chain, so
deleting the last two rows leaves something that verifies.

A checkpoint commits to three numbers about the ledger as it stood, and to the checkpoint before it:

    rows            how many entries existed
    head            the `digest` field of the last entry
    prefix_sha256   the sha256 of the first `rows` lines, byte for byte, as they were

Anyone holding the checkpoint file and the ledger can recompute all three. A deleted entry changes
`prefix_sha256`; a rewritten entry changes both `prefix_sha256` and `head`; a removed checkpoint breaks
the chain, because each checkpoint carries the canonical sha256 of its predecessor; and an entry added
after the last checkpoint makes the ledger longer than the last checkpoint says, which is refused as
unsealed growth rather than quietly accepted.

It is not a signature. `"signed": false` says so in every record, and counts for nothing on its own:
whoever can rewrite the ledger can rewrite the checkpoint file too. What it buys is that a rewrite is
loud, and that a holder who kept a copy of one checkpoint line - in an email, an issue, a release note -
can tell whether the ledger they are looking at still contains it.

    python records/checkpoints.py --seal       # append a checkpoint if the ledger moved
    python records/checkpoints.py --verify     # 0 ok, 3 drifted
    python records/checkpoints.py --show
    python records/checkpoints.py --selftest
"""
import argparse
import hashlib
import json
import os
import sys
import time

import merkle

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LEDGER = os.path.join(HERE, "all.jsonl")
CHAIN = os.path.join(HERE, "checkpoints.jsonl")
# the copy of checkpoint 1 kept outside this repository: a comment on the public invitation issue
ANCHOR_URL = "https://api.github.com/repos/SynomosAI/open-review-bench/issues/comments/7445136296"


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def state(ledger_path=None, rows=None):
    """The numbers a checkpoint commits to, computed from the ledger bytes.

    `merkle_root` is over the same `rows` lines the prefix hash covers, so the two commitments are
    about one range: the prefix hash catches an edit for someone holding the lines, the root lets
    someone holding one line prove it was inside without receiving the rest (see records/merkle.py).
    """
    raw = open(ledger_path or LEDGER, "rb").read()
    lines = [l for l in raw.split(b"\n") if l.strip()]
    if rows is None:
        rows = len(lines)
    if rows < 0 or rows > len(lines):
        raise ValueError("the ledger holds %d entries, cannot take a prefix of %d" % (len(lines), rows))
    prefix = b"".join(l + b"\n" for l in lines[:rows])
    head = None
    if rows:
        try:
            head = json.loads(lines[rows - 1].decode("utf-8")).get("digest")
        except ValueError:
            head = None
    return {"rows": rows, "head": head, "prefix_sha256": sha256_bytes(prefix),
            "merkle_root": merkle.root_of(merkle.leaves_from_bytes(prefix))}


def load_chain(path=None):
    p = path or CHAIN
    if not os.path.exists(p):
        return []
    out = []
    for line in open(p, encoding="utf-8"):
        if line.strip():
            out.append(json.loads(line))
    return out


def make(prev, s, at=None):
    rec = {"seq": (prev["seq"] + 1) if prev else 1, "at": at or time.strftime("%Y-%m-%dT%H:%M:%S%z"),
           "rows": s["rows"], "head": s["head"], "prefix_sha256": s["prefix_sha256"],
           "prev": sha256_bytes(canonical(prev)) if prev else None, "signed": False}
    if s.get("merkle_root"):
        rec["merkle_root"] = s["merkle_root"]
    return rec


def seal(ledger_path=None, chain_path=None, at=None):
    chain = load_chain(chain_path)
    s = state(ledger_path)
    if chain:
        last = chain[-1]
        if (last["rows"], last["head"], last["prefix_sha256"]) == (s["rows"], s["head"], s["prefix_sha256"]):
            return None, "the ledger has not moved since checkpoint %d; nothing sealed" % last["seq"]
    rec = make(chain[-1] if chain else None, s, at)
    with open(chain_path or CHAIN, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, sort_keys=True, ensure_ascii=False) + "\n")
    return rec, None


def problems(chain, ledger_path=None):
    """Everything wrong with a checkpoint chain against a ledger. Empty list means it holds."""
    out = []
    try:
        s = state(ledger_path)
    except ValueError as e:
        return ["the ledger cannot be read as a prefix: %s" % e]
    if not chain:
        return ["no checkpoints: nothing commits to the ledger's shape"]
    prev = None
    for i, c in enumerate(chain, 1):
        who = "checkpoint %d" % c.get("seq", i)
        if c.get("seq") != i:
            out.append("%s: its seq is %r, expected %d; a checkpoint was removed or reordered"
                       % (who, c.get("seq"), i))
            continue
        if c.get("signed") is not False:
            out.append("%s: claims a signature it does not carry" % who)
        want_prev = sha256_bytes(canonical(prev)) if prev else None
        if c.get("prev") != want_prev:
            out.append("%s: its prev is %r but the checkpoint before it hashes to %r - the chain is "
                       "broken here" % (who, c.get("prev"), want_prev))
        if prev and c.get("rows", 0) < prev.get("rows", 0):
            out.append("%s: rows went backwards, from %d to %d" % (who, prev.get("rows", 0), c.get("rows", 0)))
        if c.get("rows", 0) > s["rows"]:
            out.append("%s: commits to %d entries and the ledger holds %d - entries were removed after "
                       "this checkpoint was taken" % (who, c.get("rows", 0), s["rows"]))
        else:
            try:
                got = state(ledger_path, c["rows"])
            except ValueError as e:
                out.append("%s: %s" % (who, e))
                prev = c
                continue
            if got["prefix_sha256"] != c.get("prefix_sha256"):
                out.append("%s: the first %d entries no longer hash to the recorded prefix - an entry "
                           "inside this range was edited, reordered or deleted"
                           % (who, c["rows"]))
            if got["head"] != c.get("head"):
                out.append("%s: the last of those %d entries has digest %r, recorded %r"
                           % (who, c["rows"], got["head"], c.get("head")))
            if c.get("merkle_root") and got.get("merkle_root") != c.get("merkle_root"):
                out.append("%s: its merkle root is %s and the first %d entries hash to a tree rooted "
                           "at %s - a proof against this checkpoint would verify nothing"
                           % (who, str(c.get("merkle_root"))[:16], c["rows"],
                              str(got.get("merkle_root"))[:16]))
        prev = c
    last = chain[-1]
    if last.get("rows") == s["rows"] and last.get("prefix_sha256") != s["prefix_sha256"]:
        out.append("the ledger holds %d entries but not the ones the last checkpoint commits to"
                   % s["rows"])
    if s["rows"] > last.get("rows", 0):
        out.append("the ledger grew by %d entries after checkpoint %d: unsealed growth, seal it or say "
                   "why it was not" % (s["rows"] - last.get("rows", 0), last.get("seq")))
    return out


def parse_anchor_text(text):
    """The checkpoint line out of an anchor page's text: the first fenced json block that parses.

    The anchor is a comment on a public issue. It is written in prose around a fenced JSON block, so
    the block is what has to be compared, not the page. A block that parses to something without a
    `seq` is skipped, for the same reason the letter checker skips one without a `claim`.
    """
    import re
    for m in re.finditer(r"```json\n(.*?)```", text, re.S):
        try:
            obj = json.loads(m.group(1))
        except ValueError:
            continue
        if isinstance(obj, dict) and "seq" in obj:
            return obj
    return None


def same_checkpoint(a, b):
    """Whether two checkpoint records commit to the same thing. The `at` string and `signed` flag are
    part of the record; nothing else is allowed to differ."""
    keys = ("seq", "rows", "head", "prefix_sha256", "prev", "at", "signed")
    return all(a.get(k) == b.get(k) for k in keys)


def anchor_check(url, chain_path=None):
    """Compare our first checkpoint with the copy kept outside the repository."""
    import urllib.request
    chan = load_chain(chain_path)
    if not chan:
        return 3, ["no checkpoints here, so there is nothing the anchor could match"]
    try:
        headers = {"User-Agent": "open-review-bench", "Accept": "application/vnd.github+json"}
        tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        if tok:
            headers["Authorization"] = "Bearer " + tok.strip()
        req = urllib.request.Request(url, headers=headers)
        raw = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "replace")
    except Exception as e:                                     # network, rate limit, 404
        return 4, ["the anchor could not be read (%s): this is a network event, not a mismatch" % e]
    body = raw
    try:
        body = json.loads(raw).get("body") or raw              # the API returns JSON around the text
    except ValueError:
        pass
    kept = parse_anchor_text(body)
    if kept is None:
        return 3, ["the anchor page carries no checkpoint block, so nothing is anchored"]
    if not same_checkpoint(kept, chan[0]):
        return 3, ["the anchored line and checkpoint 1 differ: ours is seq %r rows %r head %r, the "
                   "anchor says seq %r rows %r head %r" % (chan[0].get("seq"), chan[0].get("rows"),
                                                          str(chan[0].get("head"))[:20],
                                                          kept.get("seq"), kept.get("rows"),
                                                          str(kept.get("head"))[:20])]
    return 0, ["anchor matches checkpoint %d: rows %d, head %s" % (kept.get("seq"), kept.get("rows"),
                                                                   str(kept.get("head"))[:24])]


def prove(index, ledger_path=None, chain_path=None):
    """An inclusion proof for one ledger entry, against the root the last checkpoint carries.

    1-based `index`. Refuses when the checkpoint carries no root, or when the root it carries is not
    the root of the range it says it covered: a proof against a wrong root is a proof of nothing.
    """
    chain = load_chain(chain_path)
    if not chain:
        return 3, "no checkpoints, so no root to prove against", None
    last = chain[-1]
    if not last.get("merkle_root"):
        return 3, ("checkpoint %d carries no merkle root (it predates records/merkle.py): seal a new "
                   "one, and prove against that" % last.get("seq")), None
    s = state(ledger_path, last["rows"])
    if s["merkle_root"] != last["merkle_root"]:
        return 3, ("checkpoint %d says the tree rooted at %s, the first %d entries hash to %s"
                   % (last.get("seq"), last["merkle_root"][:16], last["rows"], s["merkle_root"][:16])), None
    lv = merkle.ledger(ledger_path)[:last["rows"]]
    if not (1 <= index <= len(lv)):
        return 3, ("entry %d is outside the range this checkpoint covers (1..%d)" % (index, len(lv))), None
    i = index - 1
    proof = {"checkpoint_seq": last.get("seq"), "rows": last["rows"],
             "index": i, "size": last["rows"],
             "leaf": "sha256:" + lv[i].hex(),
             "root": "sha256:" + last["merkle_root"],
             "path": merkle.audit_path(lv, i),
             "how": "python -c \"import sys;sys.path.insert(0,'records');import merkle,json;"
                    "d=json.load(open('PROOF'));print(merkle.verify_inclusion("
                    "d['leaf'].split(':')[-1],d['index'],d['size'],d['path'],d['root'].split(':')[-1]))\"",
             "does_not_prove": ["that this checkpoint is the one anyone else saw",
                                "that the entry says something true"]}
    return 0, "entry %d of %d is provable under checkpoint %d" % (index, last["rows"], last.get("seq")), proof


def selftest():
    import tempfile
    checks = {}

    def ledger_with(rows):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "all.jsonl")
        with open(p, "w", encoding="utf-8") as fh:
            for i, r in enumerate(rows):
                body = {"n": r, "digest": "sha256:" + sha256_bytes(("row%d" % r).encode())}
                fh.write(json.dumps(body, sort_keys=True) + "\n")
        return p

    base = [0, 1, 2, 3, 4]
    p = ledger_with(base)
    s = state(p)
    c1 = make(None, s, "2026-01-01T00:00:00+0000")
    chain = [c1]
    checks["a_fresh_chain_verifies"] = problems(chain, p) == []

    s5 = state(p)
    chain2 = chain + [make(c1, s5, "2026-01-02T00:00:00+0000")]
    checks["a_second_checkpoint_at_the_same_rows_verifies"] = problems(chain2, p) == []

    p2 = ledger_with(base[:4])          # a row deleted after the checkpoint was taken
    checks["a_deleted_entry_is_caught"] = any("no longer hash" in x or "entries were removed" in x
                                              for x in problems(chain2, p2))
    p3 = ledger_with([0, 1, 2, 3, 9])   # last row rewritten in place, same count
    checks["a_rewritten_entry_is_caught"] = any("no longer hash" in x for x in problems(chain2, p3))
    p4 = ledger_with([0, 1, 2, 4, 3])   # two rows swapped
    checks["a_reordered_pair_is_caught"] = any("no longer hash" in x for x in problems(chain2, p4))
    p5 = ledger_with(base + [5])        # an entry appended and not sealed
    checks["unsealed_growth_is_caught"] = any("unsealed growth" in x for x in problems(chain2, p5))
    # dropping the first checkpoint leaves a record whose seq says 2 and whose prev has nothing to
    # point at: the removal is visible in the numbering, not in any hash
    checks["a_removed_checkpoint_breaks_the_chain"] = any(
        "removed or reordered" in x or "chain is broken" in x for x in problems([chain2[1]], p))

    forged = json.loads(json.dumps(chain2))
    forged[1]["prev"] = "sha256:" + "0" * 64
    checks["a_forged_prev_is_caught"] = any("chain is broken" in x for x in problems(forged, p))
    signed = json.loads(json.dumps(chain2))
    signed[1]["signed"] = True
    checks["a_checkpoint_claiming_a_signature_is_caught"] = any(
        "signature it does not carry" in x for x in problems(signed, p))

    d = tempfile.mkdtemp()
    cp = os.path.join(d, "checkpoints.jsonl")
    rec, why = seal(p, cp, "2026-01-03T00:00:00+0000")
    checks["seal_writes_one_line"] = rec is not None and len(load_chain(cp)) == 1
    rec2, why2 = seal(p, cp, "2026-01-03T00:00:01+0000")
    checks["sealing_twice_without_movement_writes_nothing"] = rec2 is None and len(load_chain(cp)) == 1
    checks["a_sealed_chain_verifies"] = problems(load_chain(cp), p) == []

    # the anchor: a comment on a public issue carries the same line, in prose
    text = ('## Anchor\n\n```json\n%s\n```\n\nKeep this line.' % json.dumps(chain2[0], sort_keys=True))
    checks["the_anchor_text_is_read_back"] = parse_anchor_text(text) == chain2[0]
    checks["a_matching_anchor_is_accepted"] = same_checkpoint(parse_anchor_text(text), chain2[0])
    tampered = text.replace(chain2[0]["prefix_sha256"], "0" * 64)
    checks["a_rewritten_prefix_in_the_anchor_is_caught"] = not same_checkpoint(
        parse_anchor_text(tampered) or {}, chain2[0])
    checks["a_page_without_a_block_yields_nothing"] = parse_anchor_text("no code here") is None

    # the merkle root: a checkpoint that carries one is checked against the tree the ledger builds,
    # and a proof taken against it verifies only for the entry it was taken for
    d2 = tempfile.mkdtemp()
    cp2 = os.path.join(d2, "checkpoints.jsonl")
    rec_ok, _ = seal(p, cp2, "2026-01-04T00:00:00+0000")
    checks["a_new_checkpoint_carries_a_merkle_root"] = bool(rec_ok and rec_ok.get("merkle_root"))
    lv = merkle.ledger(p)
    pr = merkle.audit_path(lv, 2)
    root = merkle.root_of(lv)
    checks["a_proof_verifies_against_its_own_root"] = merkle.verify_inclusion(
        lv[2].hex(), 2, len(lv), pr, root)[0]
    checks["a_proof_does_not_verify_for_another_entry"] = not merkle.verify_inclusion(
        lv[2].hex(), 3, len(lv), pr, root)[0]
    bad_root_chain = json.loads(json.dumps([rec_ok]))
    bad_root_chain[0]["merkle_root"] = "0" * 64
    checks["a_checkpoint_with_a_wrong_root_is_refused"] = any(
        "merkle root" in x for x in problems(bad_root_chain, p))
    rc, why, proof = prove(3, p, cp2)
    checks["prove_returns_a_proof_for_an_entry_inside_the_range"] = rc == 0 and proof is not None
    rc2, why2, _ = prove(99, p, cp2)
    checks["prove_refuses_an_entry_past_the_range"] = rc2 == 3
    old = json.loads(json.dumps([rec_ok]))
    old[0].pop("merkle_root", None)
    with open(os.path.join(d2, "old.jsonl"), "w", encoding="utf-8") as fh:
        fh.write(json.dumps(old[0], sort_keys=True) + "\n")
    checks["prove_refuses_a_checkpoint_with_no_root"] = prove(1, p, os.path.join(d2, "old.jsonl"))[0] == 3
    checks["a_rootless_checkpoint_still_verifies"] = problems(old, p) == []

    ok = all(checks.values())
    print(json.dumps({"ok": ok, "checks": checks}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seal", action="store_true")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--show", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--prove", type=int, help="print an inclusion proof for one ledger entry (1-based)")
    ap.add_argument("--anchor", nargs="?", const=ANCHOR_URL, default=None,
                    help="compare checkpoint 1 with the copy kept outside this repository")
    ap.add_argument("--ledger")
    ap.add_argument("--chain")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if a.prove:
        rc, why, proof = prove(a.prove, a.ledger, a.chain)
        if proof is None:
            print("FAIL " + why)
            return rc
        print(json.dumps(proof, ensure_ascii=False, indent=1))
        return 0
    if a.anchor:
        rc, msgs = anchor_check(a.anchor, a.chain)
        for m in msgs:
            print(("FAIL " if rc else "") + m)
        return rc
    if a.seal:
        rec, why = seal(a.ledger, a.chain)
        if rec is None:
            print(why)
            return 0
        print(json.dumps(rec, ensure_ascii=False, indent=1))
        return 0
    chain = load_chain(a.chain)
    if a.show:
        print(json.dumps(chain[-1] if chain else None, ensure_ascii=False, indent=1))
        return 0
    bad = problems(chain, a.ledger)
    for b in bad:
        print("FAIL " + b)
    s = state(a.ledger)
    print("%d checkpoint(s); ledger holds %d entries; %d problem(s)"
          % (len(chain), s["rows"], len(bad)))
    return 0 if not bad else 3


if __name__ == "__main__":
    raise SystemExit(main())