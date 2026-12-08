# -*- coding: utf-8 -*-
"""Which of three marks a report has, and what each one had to pass to get it.

A report is written, and it is finished. Between those two moments there is a ladder, and the bench
has so far had no word for the steps on it. A report the machine wrote an hour ago and a report two
independent readers have gone through look the same in the tree: both are a JSON file with a
signature. The roadmap asks for three marks -- draft, verified, reviewed -- and the useful part of
that ask is not the labels. It is that each label names a different kind of work and a different
person, and a report may not skip one.

    draft      a run wrote it. Nothing has been recomputed by anyone else.
    verified   a checker recomputed the report from the tree: the four binding fields, the manifest
               over the files the run stood on, and the signature over the bytes. Same operator,
               different instrument -- which is why this is the ceiling for an agent.
    reviewed   a named person read it and said so, with what they read. No agent may certify this
               mark for its own work.

The marks live in reports/stage_steps.jsonl, one line per step, appended and never edited: the
report it is about, the commit and run, from, to, who, why, and for `verified` the evidence as it
stood at that moment.

What it deliberately cannot do
------------------------------
- It cannot tell whether a reviewer really read anything. A `reviewed` line is a signature-shaped
  claim; the mark makes it cost a name, not a conscience.
- It cannot tell an honest re-verification from a copied one, when the bytes happen to be the same.
- It says nothing about reports it has no line for. Silence is `draft`, and `draft` is not a defect.

Usage: python publish/stages.py --check | --selftest | --render | --mark verified --by NAME --why "..."
"""
import argparse
import hashlib
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPORT = os.path.join(ROOT, "acceptance_report.json")
MANIFEST = os.path.join(HERE, "evidence-manifest.json")
STEPS = os.path.join(ROOT, "reports", "stage_steps.jsonl")
PAGE = os.path.join(ROOT, "reports", "STAGES.md")

STAGES = ("draft", "verified", "reviewed")
RANK = {s: i for i, s in enumerate(STAGES)}
# Words that make a `reviewed` line worthless: the point of the third mark is that a person whose
# name can be looked up did the reading, and an agent cannot be that person for its own report.
NOT_A_PERSON = ("agent", "model", "workflow", "bot", "automation", "assistant", "claude", "gpt")


def sha_file(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def report_facts(path=REPORT):
    try:
        doc = json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    b = doc.get("binding") or {}
    return {"commit": b.get("tested_commit_sha"), "run": b.get("run_id"),
            "plan_hash": b.get("plan_hash"), "rule_version": b.get("rule_version"),
            "environment_fingerprint": b.get("environment_fingerprint"),
            "stations": len(doc.get("stations") or []), "passed": doc.get("passed"),
            "sha256": sha_file(path)}


def evidence(now=None):
    """Recomputed on demand, never read back from the log: a mark that quotes old evidence is a
    claim about a tree nobody has any more."""
    r = report_facts()
    out = {"report_sha256": r.get("sha256"), "commit": r.get("commit"), "run": r.get("run"),
           "plan_hash": r.get("plan_hash"), "rule_version": r.get("rule_version"),
           "environment_fingerprint": r.get("environment_fingerprint")}
    try:
        m = json.load(open(MANIFEST, encoding="utf-8"))
        out["manifest_digest"] = m.get("manifest_digest")
        sub = m.get("subject") or {}
        out["manifest_names_this_report"] = bool(
            sub.get("tested_commit_sha") and sub.get("tested_commit_sha") == r.get("commit"))
    except (OSError, ValueError):
        out["manifest_digest"] = None
        out["manifest_names_this_report"] = False
    sig = REPORT + ".sig"
    out["signature_present"] = os.path.exists(sig)
    out["signature_sha256"] = sha_file(sig) if out["signature_present"] else None
    return out


def load_steps(path=STEPS):
    rows = []
    if not os.path.exists(path):
        return rows
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except ValueError:
                rows.append({"_broken": "line %d is not json" % n})
    return rows


def stage_of(rows, commit=None):
    """The last mark a report reached. `commit` selects one report; None means the only one on file."""
    here = [r for r in rows if not r.get("_broken")
            and (commit is None or r.get("commit") == commit)]
    if not here:
        return "draft"
    return here[-1].get("to") or "draft"


def problems(rows=None, now_evidence=None, report_path=REPORT, lenient=False):
    rows = load_steps(STEPS) if rows is None else rows
    out = []
    now = now_evidence if now_evidence is not None else evidence()
    last = max([i for i, r in enumerate(rows, 1) if not r.get("_broken")] or [0])
    prev, prev_key = "draft", None
    for i, r in enumerate(rows, 1):
        if r.get("_broken"):
            out.append("step %d: %s" % (i, r["_broken"]))
            continue
        for k in ("at", "commit", "from", "to", "by", "why"):
            if not r.get(k):
                out.append("step %d has no %s, so the step cannot be read back" % (i, k))
        f, t = r.get("from"), r.get("to")
        if f not in RANK or t not in RANK:
            out.append("step %d goes from %r to %r, and the ladder has only %s"
                       % (i, f, t, ", ".join(STAGES)))
            continue
        key = r.get("commit")
        if key != prev_key and f == "draft":
            # A different report, starting its own chain. The log is one file for the whole bench,
            # and a second report is not a step on the first one's ladder.
            prev = "draft"
        was = prev
        if f != was:
            out.append("step %d says it starts at %s, but this report stood at %s"
                       % (i, f, was))
        if RANK[t] != RANK[f] + 1:
            if f == t == "verified":
                # Re-verification after the report bytes changed. It is not a rung, and it is not
                # a promotion either: the mark stays where it was, on new bytes.
                pass
            elif RANK[t] > RANK[f] + 1:
                out.append("step %d jumps from %s to %s: a report does not become reviewed by being "
                           "written" % (i, f, t))
            else:
                out.append("step %d goes backwards from %s to %s" % (i, f, t))
        if t == "verified":
            ev = r.get("evidence") or {}
            missing = [k for k in ("report_sha256", "manifest_digest", "commit", "plan_hash",
                                   "rule_version", "environment_fingerprint") if not ev.get(k)]
            if missing:
                out.append("step %d claims verified with no %s in its evidence"
                           % (i, ", ".join(missing)))
            elif i == last and not lenient:
                # Only the newest step is asked to match the tree. An older one describes bytes that
                # were here when it was taken; holding it to today's bytes would make the log
                # unmaintainable, which is how logs get quietly rewritten.
                drift = [k for k in ("commit", "plan_hash", "rule_version",
                                     "environment_fingerprint")
                         if now.get(k) and ev.get(k) != now.get(k)]
                if drift:
                    out.append("step %d verified bytes that are not here any more (%s changed): the "
                               "mark is about a report this tree no longer holds"
                               % (i, ", ".join(drift)))
                elif now.get("report_sha256") and ev.get("report_sha256") != now.get("report_sha256"):
                    out.append("step %d verified report %s, and the report here is %s"
                               % (i, (ev.get("report_sha256") or "")[:12],
                                  (now.get("report_sha256") or "")[:12]))
                elif not ev.get("manifest_names_this_report"):
                    out.append("step %d claims verified with a manifest that does not name this "
                               "report's commit" % i)
        if t == "reviewed":
            by = str(r.get("by") or "")
            low = by.lower()
            if any(w in low for w in NOT_A_PERSON):
                out.append("step %d is reviewed by %r: an agent may not certify its own report, and "
                           "`reviewed` names a person whose name can be looked up" % (i, by))
            if not str(r.get("read") or "").strip():
                out.append("step %d is reviewed without saying what was read" % i)
        prev = t if RANK.get(t, -1) >= RANK.get(was, 0) else was
        prev_key = key
    return out


def mark(to, by, why, read=None, path=STEPS):
    if to not in STAGES:
        sys.exit("no such mark: %s" % to)
    rows = load_steps(path)
    now = evidence()
    frm = stage_of(rows)
    last_ev = (rows[-1].get("evidence") or {}) if rows and not rows[-1].get("_broken") else {}
    if to == frm:
        # The same mark on new bytes, which is the only honest way to stay at `verified` when the
        # report was regenerated. It is refused when the bytes did not change: a second stamp on
        # the same report would read like a second opinion and would be the same one.
        if to != "verified":
            sys.exit("this report already stands at %s; %s is not a rung to climb twice" % (frm, to))
        if last_ev.get("report_sha256") and last_ev.get("report_sha256") == now.get("report_sha256") \
                and last_ev.get("manifest_digest") == now.get("manifest_digest"):
            sys.exit("this report is the one already verified (%s): nothing was recomputed, so there "
                     "is nothing to record" % (now.get("report_sha256") or "")[:12])
        # The report's own bytes can be unchanged while the thing that was supposed to name it was
        # not written yet. The manifest is the case that happened: the step was taken before the
        # manifest existed, so it could not name the report's commit, and re-stamping the same bytes
        # with a manifest now in place is not a second opinion but the first one made good.
    elif RANK[to] != RANK[frm] + 1:
        sys.exit("this report stands at %s; the next mark is %s, and %s is not it"
                 % (frm, STAGES[min(RANK[frm] + 1, 2)], to))
    row = {"at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "commit": now.get("commit"),
           "run": now.get("run"), "from": frm, "to": to, "by": by, "why": why,
           "evidence": now}
    if read:
        row["read"] = read
    with open(path, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
    print("%s -> %s by %s on %s" % (frm, to, by, (now.get("commit") or "?")[:12]))


def render(path=PAGE):
    rows = load_steps()
    now = evidence()
    lines = ["# Where the report stands", "",
             "Three marks, in order: `draft`, `verified`, `reviewed`. Each names different work and a "
             "different person, and a report may not skip one. The log behind this page is "
             "`reports/stage_steps.jsonl`, appended and never edited.", ""]
    if not rows:
        lines += ["No step has been taken. The report is `draft`: a run wrote it and nobody has "
                  "recomputed it.", ""]
    else:
        lines += ["| at | commit | from | to | by | why |", "|---|---|---|---|---|---|"]
        for r in rows:
            if r.get("_broken"):
                continue
            lines.append("| %s | `%s` | %s | %s | %s | %s |"
                         % (r.get("at"), (r.get("commit") or "")[:12], r.get("from"),
                            r.get("to"), r.get("by"), (r.get("why") or "")[:120]))
        lines.append("")
    lines += ["Now: **%s** on `%s`." % (stage_of(rows), (now.get("commit") or "no report")[:12]), ""]
    lines += ["## What the next mark would cost", ""]
    cur = stage_of(rows)
    if cur == "draft":
        lines += ["`verified` needs a checker to recompute the four binding fields, the manifest over "
                  "the files the run stood on, and the signature — and to write down what it saw. "
                  "Same operator is enough for this one, and that is exactly why it is not the last "
                  "mark."]
    elif cur == "verified":
        lines += ["`reviewed` needs a person with a name: someone who read the report and the "
                  "evidence beside it and said which parts they read. An agent cannot write this "
                  "line for its own report, and the checker refuses the line if it tries."]
    else:
        lines += ["Nothing. A reviewed report stays reviewed until the bytes change, and then the "
                  "marks no longer apply to the new bytes — the step log will say so."]
    lines += ["", "## The honest limit", "",
              "A `reviewed` line is a claim with a name on it, not proof of reading. What the mark "
              "does is make the claim cost something traceable: a person, a date, and the list of "
              "what they said they read.", ""]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))
    print("rendered %s: %s on %s" % (os.path.relpath(path, ROOT), cur,
                                     (now.get("commit") or "no report")[:12]))


def selftest():
    import tempfile
    checks = {}
    now = evidence()
    base = {"at": "2026-12-08T00:00:00+0800", "commit": "a" * 40, "run": 1, "by": "someone"}
    # A self-consistent copy of the evidence, so the cases below fail for the reason named and not
    # because this tree has moved on.
    ev = dict(now, commit="a" * 40, report_sha256="b" * 64)
    ev["manifest_names_this_report"] = True
    ev["plan_hash"] = "sha256:" + "1" * 16
    ev["rule_version"] = "rules-12345678"
    ev["environment_fingerprint"] = "env-12345678"

    def chain(*steps):
        return [dict(base, **s) for s in steps]

    good = chain({"from": "draft", "to": "verified", "why": "recomputed", "evidence": ev},
                 {"from": "verified", "to": "reviewed", "why": "read it",
                  "read": "the report and the manifest", "by": "Li Wei"})
    checks["a_report_that_climbed_one_step_at_a_time_is_accepted"] = problems(good, dict(ev)) == []
    checks["a_jump_from_draft_to_reviewed_is_refused"] = any(
        "does not become reviewed by being written" in p
        for p in problems(chain({"from": "draft", "to": "reviewed", "why": "x", "read": "y",
                                 "by": "Li Wei"}), dict(ev)))
    checks["a_verified_mark_with_no_evidence_is_refused"] = any(
        "with no" in p for p in problems(chain({"from": "draft", "to": "verified", "why": "x"}),
                                         dict(ev)))
    checks["a_verified_mark_about_other_bytes_is_refused"] = any(
        "not here any more" in p or "the report here is" in p
        for p in problems(chain({"from": "draft", "to": "verified", "why": "x",
                                 "evidence": dict(ev, plan_hash="sha256:" + "9" * 16)}), dict(ev)))
    checks["a_review_signed_by_an_agent_is_refused"] = any(
        "may not certify its own report" in p
        for p in problems(good[:-1] + [dict(good[-1], by="agents/run_all")], dict(ev)))
    checks["a_review_that_names_nothing_read_is_refused"] = any(
        "without saying what was read" in p
        for p in problems(good[:-1] + [dict(good[-1], read="")], dict(ev)))
    back = good + [dict(base, **{"from": "reviewed", "to": "verified", "why": "x"})]
    checks["a_step_backwards_is_refused"] = any("goes backwards" in p for p in problems(back, dict(ev)))
    broken = good[:1] + [dict(base, **{"from": "draft", "to": "reviewed", "why": "x"})]
    checks["a_chain_that_forgets_where_it_stood_is_refused"] = any(
        "says it starts at" in p for p in problems(broken, dict(ev)))
    # The report was regenerated: new bytes, same rung. The step is accepted, and the old step is
    # no longer held to today's bytes -- it describes bytes that were here when it was taken.
    again = good[:1] + [dict(base, commit="c" * 40, **{
        "from": "verified", "to": "verified", "why": "the report was rebuilt",
        "evidence": dict(ev, commit="c" * 40, report_sha256="d" * 64)})]
    now2 = dict(ev, commit="c" * 40, report_sha256="d" * 64)
    checks["a_reverification_after_the_bytes_changed_is_accepted"] = problems(again, now2) == []
    # ...but an older step drifting from today's tree is not a problem, and the newest one still is.
    checks["only_the_newest_step_is_held_to_todays_bytes"] = (
        not any("1" == p.split()[1] for p in problems(again, now2))
        and any("step 2" in p and "not here any more" in p
                for p in problems(again, dict(now2, plan_hash="sha256:" + "7" * 16))))
    # The manifest can arrive after the mark. Same report bytes, a manifest that now names them:
    # that is a new step with new evidence, not a second opinion on the same one.
    after = good[:1] + [dict(base, **{
        "from": "verified", "to": "verified", "why": "the manifest was written after the mark",
        "evidence": dict(ev, manifest_digest="sha256:" + "1" * 16,
                         manifest_names_this_report=True)})]
    checks["a_step_taken_again_once_the_manifest_arrived_is_accepted"] = problems(
        after, dict(ev, manifest_digest="sha256:" + "1" * 16,
                    manifest_names_this_report=True)) == []
    ok = all(checks.values())
    print(json.dumps({"ok": ok, "checks": checks}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--mark", choices=STAGES)
    ap.add_argument("--by")
    ap.add_argument("--why")
    ap.add_argument("--read")
    ap.add_argument("--lenient", action="store_true",
                    help="judge the shape of the chain only: the newest step is not held to the "
                         "bytes of the report here. Used by the station that runs the battery, "
                         "because running the battery rewrites the report and a checker inside that "
                         "run cannot certify the bytes it is about to replace")
    ap.add_argument("--steps", default=STEPS,
                    help="judge this step log instead of reports/stage_steps.jsonl")
    a = ap.parse_args(argv or sys.argv[1:])
    if a.selftest:
        return selftest()
    if a.mark:
        if not a.by or not a.why:
            sys.exit("a mark needs --by and --why: a step nobody signed and nobody explained is not "
                     "a step")
        mark(a.mark, a.by, a.why, a.read)
        return 0
    if a.render:
        render()
        return 0
    rows = load_steps(a.steps)
    bad = problems(rows, lenient=a.lenient)
    for b in bad:
        print("  " + b)
    now = evidence()
    print("%d step(s); the report stands at %s on %s; %d problem(s)"
          % (len(rows), stage_of(rows), (now.get("commit") or "?")[:12], len(bad)))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())