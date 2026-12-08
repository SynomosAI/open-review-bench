"""Keep every engine's answer, and refuse to average them into one.

v2.2 section one says ORB must not define its own score as the only correct answer, and section four
says a compatible format is not a compatible verdict. Those two sentences are cheap to write and easy
to violate in code, because the natural data structure is a table with one verdict per subject, and a
table with one verdict per subject silently decides which engine won.

So this file does the unnatural thing instead: it groups reports by subject and keeps every verdict in
the group. Where two engines used different words, the disagreement must be written down by hand in
interop/divergence.json - with the two rule ids and a command a reader can run - or the merge fails.

    python interop/merge.py --check     # merge, and refuse the shortcuts; writes nothing in the repo
    python interop/merge.py --selftest  # five shortcuts, each refused
    python interop/merge.py --emit      # write interop/merged.json, merged.md and one history line

A check that writes into the tree it is checking cannot be trusted to report on it, so --check
renders into a temporary directory and never touches the history file. Only --emit, run on purpose,
writes the two documents and appends the history line, and it appends only when the engine set has
actually changed since the last line - a repeated run of the same two engines is not a second merge.

What it refuses:
  * a report that does not answer to the format, if the merge then drops it - an incompatible report
    is listed with its missing fields and still counted;
  * two verdicts under one subject with no entry in divergence.json, or an entry with fewer than
    twelve words of reason, or without both rule ids;
  * a word that turns a group into a decision: "consensus", "authoritative", "the correct verdict";
  * an engine that was in the last merge and is missing from this one.

Exit codes: 0 ok, 2 a refusal, 3 unreadable.
"""
import argparse
import json
import os
import re
import sys
import tempfile
import time

import engine

HERE = os.path.dirname(os.path.abspath(__file__))
ENGINES = os.path.join(HERE, "engines")
DIVERGENCE = os.path.join(HERE, "divergence.json")
HISTORY = os.path.join(HERE, "merge_history.jsonl")
MERGED = os.path.join(HERE, "merged.json")
MERGED_MD = os.path.join(HERE, "merged.md")

DECIDING_WORDS = ("consensus", "authoritative", "the correct verdict", "single source of truth")


def reports():
    fmt = engine.load_format()
    out = []
    for fn in sorted(os.listdir(ENGINES)):
        if not fn.endswith(".json"):
            continue
        p = os.path.join(ENGINES, fn)
        rep = json.load(open(p, encoding="utf-8"))
        out.append({"file": "interop/engines/" + fn, "report": rep, "problems": engine.problems(rep, fmt)})
    return out


def divergences():
    if not os.path.exists(DIVERGENCE):
        return {}
    return json.load(open(DIVERGENCE, encoding="utf-8"))


def groups(rs):
    g = {}
    for r in rs:
        # Grouped by what the run decided, not by when it said it: subject_digest carries the clock,
        # so grouping by it made every re-render a new subject and every explanation a thing to be
        # moved. A report that predates the canonical digest is still grouped by its bytes and named
        # as such, rather than being dropped or silently folded in.
        key = r["report"].get("subject_canonical") or r["report"].get("subject_digest") or "unknown"
        g.setdefault(key, []).append(r)
    return g


def problems(rs, div):
    bad = []
    fmt = engine.load_format()
    for r in rs:
        rep = r["report"]
        if rep.get("format_version") != fmt["version"]:
            # incompatible is allowed; dropping it is not, and the group below proves it was kept
            pass
        for p in r["problems"]:
            if "evidence" in p or "limitations" in p:
                bad.append("%s is incompatible (%s) and still must be kept, not corrected" % (r["file"], p))
    for key, members in groups(rs).items():
        verdicts = [m["report"].get("verdict") for m in members]
        if len(set(verdicts)) < 2:
            continue
        entry = div.get(key)
        if not entry:
            bad.append("subject %s has %d verdicts %s and no entry in divergence.json; different words are a question, not an answer"
                       % (key[:18], len(set(verdicts)), sorted(set(verdicts))))
            continue
        if len([w for w in re.split(r"\s+", str(entry.get("why") or "").strip()) if w]) < 12:
            bad.append("subject %s: divergence.why needs at least twelve words" % key[:18])
        rules = entry.get("rules") or []
        ids = {m["report"].get("rules_id") for m in members}
        for r in rules:
            if r not in ids:
                bad.append("subject %s: divergence names rules %r, which no engine in the group used" % (key[:18], r))
        if len(rules) < 2:
            bad.append("subject %s: divergence must name the rule id of both sides" % key[:18])
        if not entry.get("command"):
            bad.append("subject %s: divergence must name a command a reader can run" % key[:18])
        if not (entry.get("provenance") or "").strip():
            bad.append("subject %s: divergence must say where the two rule sets come from" % key[:18])
    used = set(groups(rs))
    for key, entry in div.items():
        if key in used:
            continue
        bad.append("divergence entry %s is pinned to a subject no report here is about; a stale explanation is a correction that was never re-read"
                   % key[:18])
    bad.extend(digest_disagreements(rs))
    bad.extend(fingerprint_contradictions(rs))
    return bad


def digest_disagreements(rs):
    """The same named artifact, the same algorithm, two values: someone digested different bytes."""
    bad = []
    for key, members in groups(rs).items():
        seen = {}
        for m in members:
            for s in (m["report"].get("subjects") or []):
                if not isinstance(s, dict):
                    continue
                name = str(s.get("name") or "")
                h = s.get("hashes") if isinstance(s.get("hashes"), dict) else {}
                for algo, val in h.items():
                    if algo not in engine.ALGOS:
                        continue  # kept in the report, never counted as evidence here
                    seen.setdefault((name, algo), {}).setdefault(val, []).append(m["file"])
        for (name, algo), vals in seen.items():
            if len(vals) > 1:
                who = sorted({f for fs in vals.values() for f in fs})
                bad.append("subject %s: %s has more than one %s (%s); the values are not opinions and there is "
                           "nothing to weigh, so the reports are refused rather than merged"
                           % (key[:18], name or "an unnamed subject", algo, ", ".join(who)))
    return bad


def fingerprint_contradictions(rs):
    """verdict is inside the fingerprint's preimage, so equal fingerprints cannot carry different verdicts."""
    bad = []
    by_fp = {}
    for r in rs:
        fp = (r["report"].get("result_fingerprint") or {}).get(engine.FINGERPRINT_KEY)
        if fp:
            by_fp.setdefault(fp, []).append(r)
    for fp, members in by_fp.items():
        verdicts = {m["report"].get("verdict") for m in members}
        if len(verdicts) > 1:
            bad.append("fingerprint %s is claimed by %s, which carry verdicts %s; a fingerprint that covers the "
                       "verdict cannot be equal across different ones, so one of them is over facts it does not hold"
                       % (str(fp)[:12], ", ".join(m["file"] for m in members), sorted(verdicts)))
    return bad


def history_ids():
    if not os.path.exists(HISTORY):
        return None
    last = None
    for line in open(HISTORY, encoding="utf-8"):
        line = line.strip()
        if line:
            last = json.loads(line)
    return set(last.get("engines") or []) if last else None


def render(rs, div):
    by = groups(rs)
    lines = ["# Engine reports, kept side by side", "",
             "Every report below is kept. Nothing here computes a verdict of verdicts; where two engines",
             "used different words for one subject, the disagreement is a row, not a rounding.", "",
             "| subject | engine | operator | verdict | rules | status |", "|---|---|---|---|---|---|"]
    for key, members in sorted(by.items()):
        for m in members:
            rep = m["report"]
            status = "compatible" if not m["problems"] else "incompatible: " + "; ".join(m["problems"])[:60]
            lines.append("| %s | %s %s | %s | %s | %s | %s |" % (
                key[:12], rep.get("engine_id"), rep.get("engine_version"), rep.get("operator"),
                rep.get("verdict"), rep.get("rules_id"), status))
    outside = [m for m in rs if m["report"].get("operator") != "self"]
    lines += ["", "Outside engines: %d. A self run, however many engines it uses, is still one desk."
              % len(outside), ""]
    for key, members in sorted(by.items()):
        verdicts = {m["report"].get("verdict") for m in members}
        if len(verdicts) < 2:
            continue
        e = div.get(key) or {}
        lines += ["## Two words for one subject: %s" % key[:18], "",
                  "Verdicts in this group: %s." % ", ".join(sorted(verdicts)), "",
                  "Why they differ: %s" % (e.get("why") or "NOT WRITTEN"),
                  "", "Rules on each side: %s." % ", ".join(e.get("rules") or []),
                  "", "Check it: `%s`" % (e.get("command") or "NOT NAMED"), ""]
    lines += ["", "What this does not prove: that any of these verdicts is right. Two engines agreeing",
              "means two rule sets reached the same word; it does not mean the word is true.", ""]
    return "\n".join(lines)


def rekey(div, rs, save=True):
    """Move an explanation this tool wrote onto the bytes it was written about.

    `problems()` refuses an entry keyed to a subject no report is about, and it should: a correction
    attached to bytes nobody reads any more is a correction that was never re-read. But a subject's
    digest is taken over the acceptance run, and a run carries the minute it started, so every run
    moves the digest even when not one station changed. Refusing forever would make `--emit` fail on
    every regeneration and invite a human to delete the entry, which loses the explanation.

    So: `--emit` may move an entry it wrote itself -- one that already names what it replaced -- onto
    the current subject, recording the move. An entry a person wrote, with no `replaces`, is never
    moved; it stays stale and stays red until a person looks at it again. `--check` does not rekey at
    all, so the refusal keeps its teeth where it is read.
    """
    moved = []
    used = sorted(groups(rs))
    for key in [k for k in div if k not in used]:
        entry = div[key]
        if not (entry.get("replaces") or "").strip():
            continue
        candidates = [c for c in used if not div.get(c)]
        if not candidates:
            continue
        if len(candidates) > 1:
            print("an explanation at %s could be about %d subjects (%s); not moved to whichever "
                  "came first - say which subject it is about" % (
                      key[:18], len(candidates), ", ".join(c[:18] for c in candidates)))
            continue
        target = candidates[0]
        entry = json.loads(json.dumps(entry))
        entry["replaces"] = key
        entry["replaces_note"] = ("moved by --emit from %s onto the bytes this run produced; the "
                                  "stations are the ones the entry describes" % key[:18])
        div[target] = entry
        del div[key]
        moved.append((key[:18], target[:18]))
    if moved:
        if save:
            json.dump(div, open(DIVERGENCE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        for a, b in moved:
            print("rekeyed an explanation from %s to %s" % (a, b))
    return div


def run_check(emit=False):
    rs = reports()
    if not rs:
        print("no engine reports; run engine.py --emit")
        return 3
    div = divergences()
    if emit:
        div = rekey(div, rs)
    bad = problems(rs, div)
    seen = {r["report"].get("engine_id") for r in rs}
    prev = history_ids()
    if prev is not None:
        gone = prev - seen
        if gone:
            bad.append("these engines were in the last merge and are gone now: %s - removing a result is a way of deciding it"
                       % sorted(gone))
    text = render(rs, div)
    low = text.lower()
    for w in DECIDING_WORDS:
        if w in low:
            bad.append("the merge text uses %r, which turns a group of reports into a decision" % w)
    today = time.strftime("%Y-%m-%d")
    doc = {"merged_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "engines": sorted(x for x in seen if x),
           "outside_engines": sum(1 for r in rs if r["report"].get("operator") != "self"),
           "incompatible": [r["file"] for r in rs if r["problems"]],
           "groups": [{"subject_digest": k, "verdicts": [m["report"].get("verdict") for m in v]}
                      for k, v in sorted(groups(rs).items())],
           "problems": bad}
    json.dump(doc, open(MERGED, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(MERGED_MD, "w", encoding="utf-8").write(text)
    if emit and not bad:
        same = sorted(x for x in seen if x) == sorted(history_ids() or [])
        if same:
            print("history unchanged: the engine set is the one the last line already records")
        else:
            with open(HISTORY, "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"on": today, "engines": sorted(x for x in seen if x)}) + "\n")
    print(text.split("\n")[0])
    print("%d engine report(s), %d outside, %d group(s), %d problem(s)"
          % (len(rs), doc["outside_engines"], len(doc["groups"]), len(bad)))
    # which fact the groups were built on, printed rather than inferred: a report written before
    # 1.3.0 is grouped by its bytes, and a reader has to be able to see that the key changed meaning
    by_bytes = [r["file"] for r in rs if not r["report"].get("subject_canonical")]
    if by_bytes:
        print("  grouped by subject bytes for %d report(s) written before the canonical digest: %s"
              % (len(by_bytes), ", ".join(by_bytes)))
    else:
        print("  every group is keyed on subject_canonical/1")
    for b in bad:
        print("  -", b)
    return 0 if not bad else 2


def selftest():
    rs = reports()
    div = divergences()
    cases = []

    def run(name, mutate_rs, mutate_div, expect):
        import copy
        a = copy.deepcopy(rs)
        d = copy.deepcopy(div)
        mutate_rs(a)
        mutate_div(d)
        got = problems(a, d)
        cases.append((name, bool(got), expect))

    run("a group with two verdicts and no written reason", lambda a: None, lambda d: d.clear(), True)
    run("a reason of five words", lambda a: None, lambda d: [d[k].update({"why": "they read it differently"}) for k in d], True)
    run("a reason with one rule id", lambda a: None, lambda d: [d[k].update({"rules": d[k]["rules"][:1]}) for k in d], True)
    run("a reason with no command", lambda a: None, lambda d: [d[k].update({"command": ""}) for k in d], True)
    run("an explanation pinned to a subject no report is about",
        lambda a: None, lambda d: d.update({"sha256:" + "2" * 64: dict(list(d.values())[0])}), True)
    run("two reports giving different sha512 for the same named subject",
        lambda a: a[-1]["report"]["subjects"][0]["hashes"].update({"sha512": "a" * 128}), lambda d: None, True)
    run("two reports claiming one fingerprint while carrying different verdicts",
        lambda a: a[-1]["report"].update({
            "result_fingerprint": dict(a[0]["report"]["result_fingerprint"])}), lambda d: None, True)
    run("an algorithm nobody here can compute, disagreeing and still not counted",
        lambda a: [m["report"]["subjects"][0]["hashes"].update({"whirlpool": "b" * 128 * (i + 1)})
                   for i, m in enumerate(a)], lambda d: None, False)
    run("an inspection of the files as they stand", lambda a: None, lambda d: None, False)
    # The rekey rule: what --emit may move, and what stays where a person put it.
    old = "sha256:" + "3" * 64
    mine = {"why": "they read the same bytes and answered differently on this run, which is a "
                   "question to keep rather than a winner to pick, so the row stays as written",
            "rules": ["a/1", "b/2"], "command": "python interop/merge.py --check",
            "provenance": "written by this tool", "replaces": "sha256:" + "4" * 64}
    after = rekey({old: json.loads(json.dumps(mine))}, rs, save=False)
    cases.append(("a tool-written explanation still pinned to the old subject after --emit",
                  old in after or bool([b for b in problems(rs, after)
                                        if "pinned to a subject" in b]), False))
    theirs = json.loads(json.dumps(mine))
    del theirs["replaces"]
    kept = rekey({old: json.loads(json.dumps(theirs))}, rs, save=False)
    cases.append(("a person-written explanation left pinned to a subject nobody reads",
                  list(kept) == [old] and bool(problems(rs, kept)), True))
    # Two unexplained subjects and one explanation: the loop must not choose between them.
    def two():
        return [{"file": "%s.json" % n, "problems": [],
                 "report": {"subject_canonical": "sha256:" + d * 64, "verdict": v}}
                for n, d, v in (("one", "5", "pass"), ("two", "6", "FAIL"))]
    ambiguous = rekey({old: json.loads(json.dumps(mine))}, two(), save=False)
    cases.append(("an explanation and two possible subjects: not moved to whichever came first",
                  list(ambiguous) == [old], True))
    def one():
        return [{"file": "one.json", "problems": [],
                 "report": {"subject_canonical": "sha256:" + "7" * 64, "verdict": "pass"}}]
    moved = rekey({old: json.loads(json.dumps(mine))}, one(), save=False)
    cases.append(("an explanation and exactly one possible subject: moved onto it",
                  old not in moved and ("sha256:" + "7" * 64) in moved, True))
    ok = True
    for name, got, expect in cases:
        flag = "ok " if got == expect else "BAD"
        if got != expect:
            ok = False
        print("  %s %s: %s" % (flag, name, "refused" if got else "accepted"))
    print("selftest: %d fixtures, %s" % (len(cases), "all as expected" if ok else "one or more wrong"))
    return 0 if ok else 2


def main():
    global ENGINES, DIVERGENCE, HISTORY, MERGED, MERGED_MD
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--emit", action="store_true",
                    help="write interop/merged.json and merged.md and append one line to the history; "
                         "a plain --check renders into a temporary directory instead")
    ap.add_argument("--engines", help="read engine reports from this directory instead")
    ap.add_argument("--divergence", help="read the written reasons from this file instead")
    ap.add_argument("--history", help="read and append the merge history here instead")
    ap.add_argument("--out-dir", help="write merged.json and merged.md here instead")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if a.engines:
        ENGINES = a.engines
    if a.divergence:
        DIVERGENCE = a.divergence
    if a.history:
        HISTORY = a.history
    if a.out_dir:
        MERGED = os.path.join(a.out_dir, "merged.json")
        MERGED_MD = os.path.join(a.out_dir, "merged.md")
        os.makedirs(a.out_dir, exist_ok=True)
    elif not a.emit:
        tmp = tempfile.mkdtemp(prefix="orb-merge-")
        MERGED = os.path.join(tmp, "merged.json")
        MERGED_MD = os.path.join(tmp, "merged.md")
    return run_check(emit=a.emit)


if __name__ == "__main__":
    sys.exit(main())