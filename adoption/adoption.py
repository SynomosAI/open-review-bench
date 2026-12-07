"""Who has actually used this bench, and what did they get out of it.

The repository can say a great deal about itself. It cannot, on its own, say that anyone
else used it. Every number in it so far was produced by running its own scripts over its
own files, and the honest count of outside users is zero. This module exists so that the
zero is a checked zero rather than an unmentioned one.

It separates two things that are routinely confused in public write-ups: attention and
adoption. A star, a view, a download, a mention, a "we should talk" reply -- none of them
is a person who completed a task with the bench. So attention is not accepted as evidence
here, and a record that offers it is refused rather than discounted.

    python adoption/adoption.py --check       every rule below, against adoption/ledger.jsonl
    python adoption/adoption.py --render      write adoption_ledger.md from what passed
    python adoption/adoption.py --selftest    prove each rule refuses something
    python adoption/adoption.py --check --ledger <path>   check some other ledger

The rules, checked rather than described:

  1. a record is one of five kinds: independent developer, open-source project, university
     group, enterprise team, third-party verifier -- and says which;
  2. a record carries an authorisation: who gave it, on what date, for what scope. A
     record with no date is not an authorisation, it is a memory;
  3. a record names a task that was completed. "Interested", "evaluating", "following"
     are not tasks;
  4. a record carries evidence that exists and still hashes to the digest recorded with
     it -- a path into this tree, or a url plus a digest of what was fetched;
  5. attention is not adoption: stars, followers, views, downloads, retweets and mentions
     may not appear as evidence or as the completed task;
  6. a benefit claim names the case it was measured on, and that case has evidence. A
     percentage with no case behind it is a marketing number;
  7. a record marked external is not written by a maintainer. Self-reported externality
     is refused rather than flagged;
  8. reuse counts agree with reuse dates, and one use is not a retained user.

The summary counts only records that passed. A ledger with nothing in it produces a
summary of zero -- not an error, the true answer.
"""

import argparse
import datetime
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEDGER = os.path.join(ROOT, "adoption", "ledger.jsonl")
PAGE = os.path.join(ROOT, "adoption_ledger.md")

KINDS = {"independent_dev", "oss_project", "university", "enterprise", "third_party_verifier"}
KIND_WORDS = {
    "independent_dev": "an individual developer",
    "oss_project": "an open-source project",
    "university": "a university group",
    "enterprise": "an enterprise team",
    "third_party_verifier": "a third-party verifier",
}
ATTENTION = re.compile(
    r"\b(stars?|followers?|views?|downloads?|retweets?|mentions?|upvotes?|impressions?|likes?|"
    r"watchers?|subscribers?|traffic|visits?)\b|关注|粉丝|阅读量|播放|点赞|转发|浏览", re.I)
NOT_A_TASK = re.compile(
    r"^(interest(ed)?|evaluating|considering|following|watching|aware|reached out|"
    r"said (it|this) looks|curious)\b", re.I)
MAINTAINERS = {"Xinghua Zhao", "Steven Zhao", "zhaoxinghua09", "SynomosAI"}
MIN_TASK_CHARS = 12
MIN_SCOPE_CHARS = 6


def sha_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def read_ledger(path):
    if not os.path.exists(path):
        return []
    rows = []
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            try:
                rec = json.loads(line)
            except Exception as e:
                rows.append({"__line__": n, "__broken__": "not json: %s" % e})
                continue
            rec["__line__"] = n
            rows.append(rec)
    return rows


def iso_date(s):
    try:
        return datetime.date.fromisoformat(s)
    except Exception:
        return None


def check_record(rec, today=None):
    """Return a list of (rule, code, message). Empty list means the record stands."""
    today = today or datetime.date.today()
    out = []
    if "__broken__" in rec:
        return [("parse", "NOT_JSON", rec["__broken__"])]

    kind = rec.get("kind")
    if kind not in KINDS:
        out.append(("1", "UNKNOWN_KIND",
                    "kind %r is not one of %s" % (kind, ", ".join(sorted(KINDS)))))

    auth = rec.get("authorisation") or {}
    if not isinstance(auth, dict):
        auth = {}
    by = (auth.get("by") or "").strip()
    dated = (auth.get("dated") or "").strip()
    scope = (auth.get("scope") or "").strip()
    if not by:
        out.append(("2", "NO_AUTHORISATION", "no one is named as having authorised this"))
    if not dated:
        out.append(("2", "UNDATED_AUTHORISATION",
                    "an authorisation without a date is a memory, not a permission"))
    else:
        d = iso_date(dated)
        if d is None:
            out.append(("2", "BAD_AUTHORISATION_DATE", "dated %r is not YYYY-MM-DD" % dated))
        elif d > today:
            out.append(("2", "AUTHORISATION_IN_THE_FUTURE",
                        "dated %s is after today" % dated))
    if len(scope) < MIN_SCOPE_CHARS:
        out.append(("2", "NO_SCOPE", "authorisation does not say what it covers"))

    task = (rec.get("task_completed") or "").strip()
    if len(task) < MIN_TASK_CHARS:
        out.append(("3", "NO_TASK", "nothing that was actually done is named"))
    elif NOT_A_TASK.match(task):
        out.append(("3", "INTEREST_IS_NOT_A_TASK", "task_completed is %r" % task[:40]))

    ev = rec.get("evidence") or []
    if not isinstance(ev, list) or not ev:
        out.append(("4", "NO_EVIDENCE", "no artefact is offered for this use"))
    else:
        for i, item in enumerate(ev):
            if not isinstance(item, dict):
                out.append(("4", "EVIDENCE_NOT_RECORD", "evidence[%d] is not an object" % i))
                continue
            p = item.get("path")
            u = item.get("url")
            digest = (item.get("sha256") or "").strip().lower()
            if not digest:
                out.append(("4", "EVIDENCE_WITHOUT_DIGEST",
                            "evidence[%d] has no sha256, so it cannot be shown unchanged" % i))
                continue
            if p:
                fp = os.path.join(ROOT, p)
                if not os.path.exists(fp):
                    out.append(("4", "EVIDENCE_MISSING", "evidence[%d] path %s is not here" % (i, p)))
                elif sha_file(fp) != digest:
                    out.append(("4", "EVIDENCE_CHANGED",
                                "evidence[%d] %s no longer hashes to its recorded digest" % (i, p)))
            elif not u:
                out.append(("4", "EVIDENCE_NOT_LOCATED", "evidence[%d] has neither path nor url" % i))

    blob = json.dumps({k: v for k, v in rec.items() if not k.startswith("__")}, ensure_ascii=False)
    if ATTENTION.search(json.dumps(ev, ensure_ascii=False)) or ATTENTION.search(task):
        out.append(("5", "ATTENTION_IS_NOT_ADOPTION",
                    "stars, views, downloads and the like are not a completed task"))

    for i, b in enumerate(rec.get("benefit") or []):
        if not isinstance(b, dict):
            out.append(("6", "BENEFIT_NOT_RECORD", "benefit[%d] is not an object" % i))
            continue
        basis = (b.get("basis") or "").strip()
        if not basis:
            out.append(("6", "BENEFIT_WITHOUT_CASE",
                        "benefit[%d] (%s) names no case it was measured on"
                        % (i, b.get("metric"))))
        elif basis != rec.get("id"):
            out.append(("6", "BENEFIT_POINTS_ELSEWHERE",
                        "benefit[%d] claims to rest on %s, not on this record" % (i, basis)))
        if b.get("metric") and ATTENTION.search(str(b.get("metric"))):
            out.append(("5", "ATTENTION_IS_NOT_A_BENEFIT",
                        "benefit[%d] measures attention, not a completed task" % i))

    if rec.get("external") is True and (rec.get("operator") or "") in MAINTAINERS:
        out.append(("7", "SELF_REPORTED_AS_EXTERNAL",
                    "operator %r is a maintainer, so this use is not external"
                    % rec.get("operator")))

    reuse = rec.get("reuse") or {}
    if reuse:
        count = reuse.get("count")
        dates = reuse.get("dates") or []
        if not isinstance(count, int) or count < 1:
            out.append(("8", "REUSE_COUNT_INVALID", "reuse.count must be an integer >= 1"))
        else:
            if len(dates) < count:
                out.append(("8", "REUSE_DATES_MISSING",
                            "reuse says %d uses but lists %d date(s)" % (count, len(dates))))
            if len(set(dates)) != len(dates):
                out.append(("8", "REUSE_DATES_REPEAT", "the same date is counted twice"))
            if count == 1 and rec.get("retained") is True:
                out.append(("8", "ONE_USE_IS_NOT_RETENTION",
                            "retained is true on a single use"))
            for d in dates:
                if iso_date(d) is None:
                    out.append(("8", "REUSE_DATE_INVALID", "reuse date %r is not YYYY-MM-DD" % d))
    if not reuse and rec.get("retained") is True:
        out.append(("8", "RETENTION_WITHOUT_REUSE", "retained is true with no reuse record"))

    return out


def summarise(records, today=None):
    good, bad = [], []
    for rec in records:
        problems = check_record(rec, today)
        if problems:
            bad.append((rec, problems))
        else:
            good.append(rec)
    ext = [r for r in good if r.get("external") is True]
    reuse = [r for r in good if (r.get("reuse") or {}).get("count", 1) > 1]
    kinds = {}
    for r in good:
        kinds[r.get("kind")] = kinds.get(r.get("kind"), 0) + 1
    return {
        "records": len(records),
        "accepted": len(good),
        "refused": len(bad),
        "external": len(ext),
        "reused": len(reuse),
        "kinds": kinds,
        "tasks": sum(1 for r in good if r.get("task_completed")),
        "benefits": sum(len(r.get("benefit") or []) for r in good),
    }


def selftest():
    """Every rule, with a record that must break it."""
    base = {
        "id": "AD-TEST",
        "kind": "oss_project",
        "who": "somebody else",
        "operator": "somebody else",
        "external": True,
        "authorisation": {"by": "somebody else", "dated": "2026-01-01",
                          "scope": "run the bench on their own repository"},
        "task_completed": "ran the acceptance run against their own project and filed the report",
        "result": "three stations failed on their tree",
        "evidence": [{"path": "README.md",
                      "sha256": sha_file(os.path.join(ROOT, "README.md"))}],
        "reuse": {"count": 2, "dates": ["2026-01-02", "2026-02-02"]},
        "benefit": [{"metric": "hours_saved", "value": 3, "basis": "AD-TEST"}],
    }
    cases = []

    def case(name, rule, mutate):
        d = json.loads(json.dumps(base))
        mutate(d)
        codes = [c for c in check_record(d, datetime.date(2026, 6, 1))]
        hit = [c for c in codes if c[0] == rule]
        cases.append({"case": name, "rule": rule, "refused": bool(hit),
                      "code": hit[0][1] if hit else ",".join(c[1] for c in codes) or "none"})

    cases.append({"case": "a clean record stands", "rule": "-",
                  "refused": not check_record(base, datetime.date(2026, 6, 1)),
                  "code": "accepted"})
    case("stars offered as the use", "5",
         lambda d: d.update({"task_completed": "got 42 stars on the announcement post"}))
    case("no date on the permission", "2",
         lambda d: d.update({"authorisation": {"by": "somebody", "scope": "try it"}}))
    case("a benefit with no case", "6",
         lambda d: d.update({"benefit": [{"metric": "cost_reduction_pct", "value": 60}]}))
    case("a maintainer writing as an outsider", "7",
         lambda d: d.update({"operator": "Xinghua Zhao"}))
    case("evidence that is gone", "4",
         lambda d: d.update({"evidence": [{"path": "no/such/file.json", "sha256": "0" * 64}]}))
    case("evidence with no digest", "4",
         lambda d: d.update({"evidence": [{"path": "README.md"}]}))
    case("interest recorded as a task", "3",
         lambda d: d.update({"task_completed": "interested, will evaluate later"}))
    case("two uses, one date", "8",
         lambda d: d.update({"reuse": {"count": 2, "dates": ["2026-01-02"]}}))
    case("one use called retained", "8",
         lambda d: d.update({"reuse": {"count": 1, "dates": ["2026-01-02"]}, "retained": True}))
    case("a kind nobody defined", "1",
         lambda d: d.update({"kind": "vibes"}))
    case("permission dated after today", "2",
         lambda d: d.update({"authorisation": {"by": "x", "dated": "2099-01-01", "scope": "anything"}}))

    ok = all(c["refused"] for c in cases)
    print(json.dumps({"ok": ok, "cases": cases}, ensure_ascii=False))
    return 0 if ok else 1


def render(records, path=PAGE):
    s = summarise(records)
    lines = []
    lines.append("# Adoption ledger\n")
    lines.append("Generated by `python adoption/adoption.py --render` from "
                 "`adoption/ledger.jsonl`.\n")
    lines.append("**%d record(s) on file; %d accepted; %d refused; %d external; "
                 "%d reused more than once.**\n"
                 % (s["records"], s["accepted"], s["refused"], s["external"], s["reused"]))
    if s["records"] == 0:
        lines.append("There are no records. That is the true state: the bench has not yet been "
                     "used by anyone outside the people who built it, and nothing here pretends "
                     "otherwise. A star, a view or a download would not change this page.\n")
    else:
        lines.append("| id | kind | who | external | task | reuse |")
        lines.append("|---|---|---|---|---|---|")
        for r in records:
            problems = check_record(r)
            if problems:
                continue
            lines.append("| %s | %s | %s | %s | %s | %d |"
                         % (r.get("id"), r.get("kind"), r.get("who"),
                            "yes" if r.get("external") else "no",
                            (r.get("task_completed") or "")[:60].replace("|", "/"),
                            (r.get("reuse") or {}).get("count", 0)))
    lines.append("\n## What this page cannot say\n")
    lines.append("- that a record is true because it has a digest: the digest proves the artefact "
                 "did not change, not that the person is who the record says;\n")
    lines.append("- that silence means no one uses this bench: it means no one has sent anything "
                 "that survived these rules;\n")
    lines.append("- anything about people who read the repository without leaving a trace.\n")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    return s


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--ledger", default=LEDGER)
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    records = read_ledger(a.ledger)
    s = summarise(records)
    if a.check:
        bad = 0
        for rec, problems in [(r, check_record(r)) for r in records]:
            if not problems:
                continue
            for rule, code, msg in problems:
                bad += 1
                print("REFUSED line %s rule %s %s: %s"
                      % (rec.get("__line__"), rule, code, msg))
        if bad:
            print("%d record(s), %d refused; a ledger that cannot be checked is not evidence"
                  % (len(records), s["refused"]))
            return 1
        attention = sum(1 for r in records for c in check_record(r)
                        if c[1] in ("ATTENTION_IS_NOT_ADOPTION", "ATTENTION_IS_NOT_A_BENEFIT"))
        print("%d record(s), %d accepted, %d external, %d reused; %d attention-only claim(s) "
              "refused" % (s["records"], s["accepted"], s["external"], s["reused"], attention))
        return 0
    if a.render:
        s2 = render(records)
        print("%d record(s) -> %s" % (s2["records"], os.path.relpath(PAGE, ROOT)))
        return 0
    print(json.dumps(s, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())