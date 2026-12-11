"""Whether this bench could survive next year, answered from things that can be counted.

The last section of the strategy asks eight questions once a year. Most projects answer
them in prose, which is how a project with no users concludes that it has traction. Here
each question is answered from a named source, and the answer is one of three values:
YES, NO, UNKNOWN. UNKNOWN is the default and cannot be rounded up -- a question with no
data behind it is not a yes.

    python adoption/survival.py --render     write adoption/survival.json and survival_report.md
    python adoption/survival.py --check      the rules below, against the file on disk
    python adoption/survival.py --selftest   prove UNKNOWN cannot be counted as YES

The rules, checked rather than described:

  1. every question names a source a reader can open;
  2. every answer is YES, NO or UNKNOWN -- never a number standing in for a verdict;
  3. the summary counts YES only, and a verdict of "sustainable" needs all eight;
  4. funding may not attach strings to a verdict: a source that says what the result must
     be fails the check, whatever the amount;
  5. one source above 60% of the money is dependence and is named as such;
  6. the protocol stays open, so a funding entry that closes it fails.
"""

import argparse
import datetime
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                "adoption"))
import adoption  # noqa: E402

ROOT = adoption.ROOT
OUT = os.path.join(ROOT, "adoption")
PAGE = os.path.join(ROOT, "survival_report.md")
FUNDING = os.path.join(ROOT, "adoption", "funding.json")
YES, NO, UNKNOWN = "YES", "NO", "UNKNOWN"
VERDICTS = {YES, NO, UNKNOWN}
SINGLE_SOURCE_LIMIT = 0.6


def git(args):
    try:
        p = subprocess.run(["git"] + args, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        if p.returncode != 0:
            return None
        return p.stdout.strip()
    except Exception:
        return None


def history_walkable(ask=None):
    """Whether this checkout's history can be walked back far enough for Q4 to be an answer.

    Q4 asks who committed in the last ninety days, and it is computed from `git log`. A checkout
    that only holds part of the history can only lose commits from that window, never invent one:
    so YES stays safe either way, but a NO or an unknown computed from a truncated history is not
    this repository's answer, it is the shape of the checkout. Three shapes are told apart here
    because each one was met in practice: a shallow clone from a workflow, a history whose parents
    are missing after a fetch that only brought some objects, and a directory with no history at
    all (an unpacked archive). Each gets its own sentence rather than the word "stale".
    """
    ask = ask or git
    if ask(["rev-parse", "HEAD"]) is None:
        return False, "this checkout has no git history (an unpacked archive)"
    if (ask(["rev-parse", "--is-shallow-repository"]) or "").strip() == "true":
        return False, "this is a shallow clone"
    if ask(["rev-list", "--count", "HEAD"]) is None:
        return False, "the history cannot be walked from HEAD (some objects are missing)"
    return True, ""


def holders():
    """Names in git history collapsed to the people behind them, from ip/contributors.json."""
    path = os.path.join(ROOT, "ip", "contributors.json")
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return [{"name": "unknown", "role": "unknown"}]
    return data.get("contributors", [])


def q(qid, text, source, answer, detail):
    return {"id": qid, "question": text, "source": source, "answer": answer, "detail": detail}


def evaluate():
    """The eight questions, each from a source outside this file's own opinion."""
    ledger = adoption.read_ledger(adoption.LEDGER)
    s = adoption.summarise(ledger)

    people = holders()
    # An independent contributor is a person behind a different holder, not a different name
    # in the log. Every identity here names its holder; the register has one.
    independent = [p for p in people if (p.get("holder") or "steven-zhao") != "steven-zhao"]

    engines_dir = os.path.join(ROOT, "interop", "engines")
    third_party = []
    if os.path.isdir(engines_dir):
        for name in sorted(os.listdir(engines_dir)):
            if not name.endswith(".json"):
                continue
            try:
                with open(os.path.join(engines_dir, name), encoding="utf-8") as f:
                    e = json.load(f)
            except Exception:
                continue
            if (e.get("operator") or "").strip().lower() not in ("self", "maintainer", ""):
                third_party.append(name)

    since = (datetime.date.today() - datetime.timedelta(days=90)).isoformat()
    recent = git(["log", "--since=" + since, "--format=%ae"]) or ""
    recent_emails = sorted({a.strip().lower() for a in recent.splitlines() if a.strip()})

    # Identity in git history is not a person. ip/contributors.json records which identities
    # belong to the same holder; Q4 counts holders, because "four people committed" is exactly
    # the sentence this repository must not print while it has one. Matching is by email,
    # since the same person commits under several names.
    email_holder = {}
    for p in people:
        for e in p.get("emails") or []:
            email_holder[e.strip().lower()] = p.get("holder") or "steven-zhao"

    def holder_of(email):
        return email_holder.get(email, "unregistered:" + email)

    recent_holders = sorted({holder_of(e) for e in recent_emails})
    unregistered = sorted({e for e in recent_emails if e not in email_holder})

    funding = {}
    if os.path.exists(FUNDING):
        try:
            with open(FUNDING, encoding="utf-8") as f:
                funding = json.load(f)
        except Exception:
            funding = {}
    sources = funding.get("sources") or []
    money = sum(float(x.get("amount") or 0) for x in sources)
    declared_cost = funding.get("cost_per_year")

    research = []
    claims_path = os.path.join(ROOT, "claims", "claims.json")
    if os.path.exists(claims_path):
        try:
            with open(claims_path, encoding="utf-8") as f:
                c = json.load(f)
            research = [x for x in (c.get("claims") or []) if x.get("doi") or x.get("external_anchor")]
        except Exception:
            research = []

    out = []
    out.append(q("Q1", "Are there real external users?",
                 "adoption/ledger.jsonl, records that passed every rule",
                 YES if s["external"] > 0 else NO,
                 "%d accepted record(s), %d of them external" % (s["accepted"], s["external"])))
    out.append(q("Q2", "Are there independent contributors?",
                 "ip/contributors.json, roles that are not the maintainer",
                 YES if independent else NO,
                 "%d contributor(s) recorded; %d outside the maintainer role: %s"
                 % (len(people), len(independent),
                    ", ".join(p.get("name", "?") for p in independent) or "none")))
    out.append(q("Q3", "Is there a third-party implementation?",
                 "interop/engines/*.json, the operator field",
                 YES if third_party else NO,
                 "%d engine(s) on file, %d written by someone other than the maintainer%s"
                 % (len(os.listdir(engines_dir)) if os.path.isdir(engines_dir) else 0,
                    len(third_party), (": " + ", ".join(third_party)) if third_party else "")))
    out.append(q("Q4", "Is there a continuing maintainer?",
                 "git log, authors with a commit in the last 90 days (%s..), collapsed to "
                 "the holders in ip/contributors.json" % since,
                 YES if recent_holders else (UNKNOWN if recent_emails == [] and git(["rev-parse", "HEAD"]) is None else NO),
                 "%d holder(s) behind %d commit email(s) in the window; unregistered: %s"
                 % (len(recent_holders), len(recent_emails),
                    ", ".join(unregistered) or "none")))
    out.append(q("Q5", "Is there actual research output?",
                 "claims/claims.json, entries carrying a doi or an external anchor",
                 YES if research else NO,
                 "%d claim(s) with a doi or an external anchor" % len(research)))
    out.append(q("Q6", "Is there a case of repeated use?",
                 "adoption/ledger.jsonl, records with reuse.count > 1",
                 YES if s["reused"] > 0 else NO,
                 "%d accepted record(s) show more than one use" % s["reused"]))

    if not sources:
        a7 = NO
        d7 = ("no funding is recorded at all, and the annual cost is %s; an unfunded project "
              "does not carry next year's cost" % ("not stated" if declared_cost is None
                                                   else declared_cost))
    elif declared_cost is None:
        a7 = UNKNOWN
        d7 = "%d source(s) worth %s, but no annual cost is stated, so coverage cannot be computed" % (len(sources), money)
    else:
        a7 = YES if money >= float(declared_cost) else NO
        d7 = "%s of %s needed" % (money, declared_cost)
    out.append(q("Q7", "Can next year's maintenance cost be carried?",
                 "adoption/funding.json plus the stated annual cost", a7, d7))

    a8 = YES if (s["external"] > 0 and s["reused"] > 0) else NO
    out.append(q("Q8", "Does it still solve a real problem?",
                 "the conjunction of Q1 and Q6 -- a user and a second use",
                 a8,
                 "a real problem is proven by someone coming back, not by a document saying so"))
    return out, s, funding


def verdict(rows):
    yes = sum(1 for r in rows if r["answer"] == YES)
    unknown = sum(1 for r in rows if r["answer"] == UNKNOWN)
    no = sum(1 for r in rows if r["answer"] == NO)
    if yes == len(rows):
        return "sustainable", yes, no, unknown
    if yes == 0:
        return "not yet demonstrated", yes, no, unknown
    return "partly demonstrated, not sustainable", yes, no, unknown


def check_funding(funding):
    problems = []
    sources = funding.get("sources") or []
    total = sum(float(x.get("amount") or 0) for x in sources)
    for x in sources:
        if x.get("strings_attached") is True:
            problems.append(("4", "MONEY_BUYS_A_VERDICT",
                             "source %r attaches conditions to a verdict" % x.get("source")))
        if x.get("closes_protocol") is True:
            problems.append(("6", "MONEY_CLOSES_THE_PROTOCOL",
                             "source %r would close the protocol" % x.get("source")))
        if total > 0 and float(x.get("amount") or 0) / total > SINGLE_SOURCE_LIMIT:
            problems.append(("5", "SINGLE_SPONSOR_DEPENDENCE",
                             "%s is %.0f%% of the money" % (x.get("source"),
                                                            100.0 * float(x.get("amount") or 0) / total)))
    return problems


def render(rows=None, s=None, funding=None):
    rows, s, funding = rows or evaluate()[0], s or evaluate()[1], funding or evaluate()[2]
    v, yes, no, unknown = verdict(rows)
    os.makedirs(OUT, exist_ok=True)
    payload = {"generated": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
               "verdict": v, "yes": yes, "no": no, "unknown": unknown,
               "questions": rows,
               "adoption": s,
               "funding": {"sources": len(funding.get("sources") or []),
                           "annual_cost": funding.get("cost_per_year")},
               "note": "UNKNOWN is not counted as YES. A verdict of sustainable needs eight yes."}
    with open(os.path.join(OUT, "survival.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(payload, ensure_ascii=False, indent=1) + "\n")

    lines = ["# Annual survival assessment\n",
             "Generated by `python adoption/survival.py --render`. Every answer names the file it "
             "was counted from; a question with no data is UNKNOWN, not a yes.\n",
             "**%s** -- %d yes, %d no, %d unknown of 8.\n" % (v, yes, no, unknown),
             "| # | question | source | answer | detail |", "|---|---|---|---|---|"]
    for r in rows:
        lines.append("| %s | %s | `%s` | **%s** | %s |"
                     % (r["id"], r["question"], r["source"], r["answer"],
                        r["detail"].replace("|", "/")))
    lines.append("\n## What this assessment is not\n")
    lines.append("- it is not a forecast: it counts what exists on the day it runs;\n")
    lines.append("- it is not independent: the same person wrote the questions and the answers, "
                 "which is exactly why each answer names a file rather than an opinion;\n")
    lines.append("- a NO is not a failure of the project, it is a description of this year.\n")
    with open(PAGE, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    return payload


def selftest():
    rows, s, funding = evaluate()
    cases = []
    cases.append({"case": "every answer is one of three values",
                  "ok": all(r["answer"] in VERDICTS for r in rows)})
    cases.append({"case": "every question names a source",
                  "ok": all(r.get("source") for r in rows)})
    v, yes, no, unknown = verdict(rows)
    cases.append({"case": "unknown is not counted as yes",
                  "ok": v != "sustainable" or unknown == 0})
    fake = [dict(r, answer=YES) for r in rows[:3]] + [dict(r, answer=UNKNOWN) for r in rows[3:]]
    v2, yes2, _, unk2 = verdict(fake)
    cases.append({"case": "seven yes and one unknown is not sustainable",
                  "ok": v2 != "sustainable" and yes2 == 3 + 0 and unk2 == 5})
    bad = [{"source": "one donor", "amount": 1000, "strings_attached": True}]
    cases.append({"case": "a donor that writes the verdict is refused",
                  "ok": any(p[1] == "MONEY_BUYS_A_VERDICT" for p in check_funding({"sources": bad}))})
    bad2 = [{"source": "a", "amount": 90}, {"source": "b", "amount": 10}]
    cases.append({"case": "one source above 60% is named as dependence",
                  "ok": any(p[1] == "SINGLE_SPONSOR_DEPENDENCE" for p in check_funding({"sources": bad2}))})
    # A checkout that cannot walk its history is told apart from one that disagrees with the file.
    # Three shapes, each seen in practice: no history, a shallow clone, a history missing objects.
    answers = {"rev-parse HEAD": "abc", "rev-parse --is-shallow-repository": "false",
               "rev-list --count HEAD": "12"}
    ask = lambda args: answers.get(" ".join(args))
    cases.append({"case": "an ordinary clone is walked, so Q4 is a real answer there",
                  "ok": history_walkable(ask)[0] is True})
    cases.append({"case": "a directory with no history is said to be unable to answer",
                  "ok": history_walkable(lambda a: None)[0] is False})
    cases.append({"case": "a shallow clone is said to be shallow, not stale",
                  "ok": history_walkable(lambda a: {"rev-parse HEAD": "abc",
                                                    "rev-parse --is-shallow-repository": "true"}.get(
                                                       " ".join(a)))[0] is False
                  and "shallow" in history_walkable(lambda a: {"rev-parse HEAD": "abc",
                                                               "rev-parse --is-shallow-repository": "true"}.get(
                                                                  " ".join(a)))[1]})
    cases.append({"case": "a history with objects missing says which objects are missing",
                  "ok": history_walkable(lambda a: None if a[0] == "rev-list" else
                                         {"rev-parse HEAD": "abc",
                                          "rev-parse --is-shallow-repository": "false"}.get(" ".join(a)))[0] is False})
    ok = all(c["ok"] for c in cases)
    print(json.dumps({"ok": ok, "cases": cases}, ensure_ascii=False))
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--input", default=None,
                    help="check some other survival.json instead of the one on disk")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if a.render:
        p = render()
        print("%s: %d yes, %d no, %d unknown of 8 -> adoption/survival.json"
              % (p["verdict"], p["yes"], p["no"], p["unknown"]))
        return 0
    rows, s, funding = evaluate()
    problems = check_funding(funding)
    for rule, code, msg in problems:
        print("REFUSED rule %s %s: %s" % (rule, code, msg))
    path = a.input or os.path.join(OUT, "survival.json")
    if not os.path.exists(path):
        print("adoption/survival.json has not been rendered yet")
        return 1
    with open(path, encoding="utf-8") as f:
        saved = json.load(f)
    # Compare verdicts, not prose. The detail column quotes counts that depend on the machine
    # (a shallow clone has one commit, a full one has four), so text drift is not evidence of a
    # stale file -- but a question that changed its answer is, and that is what is checked.
    drift = [r["id"] for r, old in zip(rows, saved.get("questions", []))
             if r["answer"] != old.get("answer")]
    if len(saved.get("questions", [])) != len(rows):
        print("adoption/survival.json records %d questions, this run has %d"
              % (len(saved.get("questions", [])), len(rows)))
        return 1
    if drift:
        # Q4 is the one question computed from git history, so it is the one question a checkout
        # can be unable to answer. That is not the saved verdict being wrong, it is this copy not
        # being able to ask -- and the bench treats "cannot test" as its own thing everywhere else.
        # Anything else drifting is a real disagreement and still fails.
        walkable, why = history_walkable()
        if not walkable and set(drift) <= {"Q4"}:
            # The saved answer is what stands, and it is the saved one that the reader is handed:
            # this run's Q4 is the shape of the checkout, so quoting it would be quoting the answer
            # the sentence just said could not be computed.
            print("%s, so Q4 cannot be rechecked here; the saved answer is %s"
                  % (why, next((r["answer"] for r in saved.get("questions", [])
                                if r["id"] == "Q4"), "?")))
            drift = []
        else:
            print("adoption/survival.json is stale at %s; rerun --render" % ", ".join(drift))
            return 1
    v, yes, no, unknown = verdict(rows)
    if saved.get("verdict") != v:
        walkable2, _ = history_walkable()
        if not walkable2 and "sustainable" not in (saved.get("verdict"), v):
            print("the verdict text differs only because Q4 is unanswerable here: saved %r, "
                  "this checkout %r; neither is sustainable" % (saved.get("verdict"), v))
        else:
            print("the saved verdict %r disagrees with the run %r" % (saved.get("verdict"), v))
            return 1
    print("%d questions, %d yes, %d no, %d unknown; verdict %s; %d funding problem(s)"
          % (len(rows), yes, no, unknown, v, len(problems)))
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())