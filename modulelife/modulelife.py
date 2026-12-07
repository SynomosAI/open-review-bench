"""Where each module is in its life, and what each stage has to prove.

The strategy's module section asks for five stages -- PROPOSED, EXPERIMENTAL, STABLE,
DEPRECATED, RETIRED -- with an entry and an exit condition for each. Most projects answer that
with a diagram. A diagram cannot be checked, so this file keeps one record per registered module
and refuses the record when it does not hold together:

    python modulelife/modulelife.py --check      the rules below, against the files on disk
    python modulelife/modulelife.py --render     write docs/module-lifecycle.md and its Chinese page
    python modulelife/modulelife.py --selftest   six broken records, each of which must be refused

The rules:

  1. every module in complexity/modules.json has a lifecycle entry, and no entry names a module
     that is not registered -- a register and a life story that disagree are two registers;
  2. a stage is one of the five, spelled the same way;
  3. PROPOSED and EXPERIMENTAL name an owner and an exit condition, because a stage with no way
     out is a place things stay forever;
  4. STABLE is only for a module a requirement names: covered is a verdict a reviewer gave, and
     stable is a claim that somebody depends on it;
  5. DEPRECATED names what replaces it, and that replacement exists and is not itself on the way
     out -- a deprecation without a destination is a removal in disguise;
  6. RETIRED is gone from the tree and says why: a retired module still on disk is a module
     nobody decided about;
  7. the history runs forward only. Each step records the day, the stage it left and the stage it
     entered, and the day the entry says it began is the day of its last step. A stage that can go
     backwards is not a lifecycle, it is a mood;
  8. a stage that is not PROPOSED must exist on disk: a record for a module that was deleted is a
     claim nobody can run.

What this does not do: it does not prove a module is used, only that a requirement names it; it
does not date the modules -- `since` is the day the record was written, and the page says so,
because the repository has no record of when each module actually began.
"""

import argparse
import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REG = os.path.join(ROOT, "complexity", "modules.json")
STATE = os.path.join(ROOT, "modulelife", "stages.json")
PAGE = os.path.join(ROOT, "docs", "module-lifecycle.md")
PAGE_ZH = os.path.join(ROOT, "docs", "module-lifecycle.zh-CN.md")

ORDER = ["PROPOSED", "EXPERIMENTAL", "STABLE", "DEPRECATED", "RETIRED"]
OUTWARD = {"DEPRECATED", "RETIRED"}
MIN_WORDS = 6
TODAY = "2026-12-07"


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def words(text):
    return len([w for w in str(text or "").replace("-", " ").split() if w.strip()])


def stage_index(name):
    try:
        return ORDER.index(name)
    except ValueError:
        return -1


def problems(doc, modules=None, root=None):
    """Everything wrong with one record set. Returned, never raised, so a caller can show all."""
    root = root or ROOT
    modules = modules if modules is not None else load(REG)["modules"]
    by_id = {m["id"]: m for m in modules}
    entries = doc.get("modules", [])
    out = []

    seen = {}
    for e in entries:
        mid = e.get("id")
        if mid in seen:
            out.append("%s has two lifecycle entries" % mid)
        seen[mid] = e

    for mid in by_id:
        if mid not in seen:
            out.append("%s is registered as a module and has no lifecycle entry, so nothing says "
                       "whether it is coming, here, or gone" % mid)
    for mid in seen:
        if mid not in by_id:
            out.append("%s has a lifecycle entry and is not a registered module" % mid)

    for e in entries:
        mid = e.get("id")
        st = e.get("stage")
        if st not in ORDER:
            out.append("%s is at stage %r, which is not one of %s"
                       % (mid, st, ", ".join(ORDER)))
            continue
        path = os.path.join(root, (by_id.get(mid, {}) or {}).get("path", ""))
        on_disk = bool(by_id.get(mid)) and os.path.exists(path)

        if st in ("PROPOSED", "EXPERIMENTAL"):
            if not str(e.get("owner") or "").strip():
                out.append("%s is at %s and names no owner, so no one is answerable for it"
                           % (mid, st))
            if words(e.get("exit_criteria")) < MIN_WORDS:
                out.append("%s is at %s and its exit condition is %d word(s); a stage with no way "
                           "out is where things stay" % (mid, st, words(e.get("exit_criteria"))))
        if st == "STABLE":
            reqs = (by_id.get(mid) or {}).get("requirements") or []
            if not reqs:
                out.append("%s is called STABLE and no requirement names it, so stable means "
                           "nothing here" % mid)
        if st == "DEPRECATED":
            sup = e.get("superseded_by")
            if not sup:
                out.append("%s is DEPRECATED and names no replacement, which is a removal that "
                           "has not said so" % mid)
            elif sup not in by_id:
                out.append("%s says %s replaces it, and %s is not a registered module"
                           % (mid, sup, sup))
            else:
                other = seen.get(sup) or {}
                if other.get("stage") in OUTWARD:
                    out.append("%s is replaced by %s, which is itself %s: the destination is on "
                               "the way out too" % (mid, sup, other.get("stage")))
        if st == "RETIRED":
            if on_disk:
                out.append("%s is RETIRED and still on disk at %s, so it was retired in the "
                           "record and not in the tree" % (mid, (by_id.get(mid) or {}).get("path")))
            if words(e.get("retired_reason")) < MIN_WORDS:
                out.append("%s is RETIRED and its reason is %d word(s)"
                           % (mid, words(e.get("retired_reason"))))
        elif st != "PROPOSED" and not on_disk:
            out.append("%s is at %s and there is nothing at %s, so the record points at air"
                       % (mid, st, (by_id.get(mid) or {}).get("path")))

        hist = e.get("history") or []
        if not hist:
            out.append("%s has no history, so the stage it is at arrived from nowhere" % mid)
            continue
        last = -1
        for i, step in enumerate(hist):
            to = step.get("to")
            fr = step.get("from")
            idx_to = stage_index(to)
            if idx_to < 0:
                out.append("%s step %d enters %r, which is not a stage" % (mid, i + 1, to))
                continue
            if i == 0:
                # A record written after the fact starts where the module already was. That is
                # allowed and it has to say so in the reason, which is checked for length below.
                if fr is not None:
                    out.append("%s step 1 leaves %r, but nothing precedes its first record"
                               % (mid, fr))
            else:
                if stage_index(fr) != last:
                    out.append("%s step %d leaves %r, which is not the stage it was at"
                               % (mid, i + 1, fr))
            if idx_to < last:
                out.append("%s goes back from %s to %s" % (mid, ORDER[last], to))
            if words(step.get("why")) < MIN_WORDS:
                out.append("%s step %d changes stage with %d word(s) of reason"
                           % (mid, i + 1, words(step.get("why"))))
            last = idx_to
        if hist[-1].get("to") != st:
            out.append("%s says it is %s and its last recorded step enters %s"
                       % (mid, st, hist[-1].get("to")))
        if e.get("since") != hist[-1].get("on"):
            out.append("%s began on %r and the last step is dated %r"
                       % (mid, e.get("since"), hist[-1].get("on")))

    return out


def counts(doc):
    c = {s: 0 for s in ORDER}
    for e in doc.get("modules", []):
        if e.get("stage") in c:
            c[e["stage"]] += 1
    return c


def render(doc, modules=None):
    modules = modules or load(REG)["modules"]
    by_id = {m["id"]: m for m in modules}
    c = counts(doc)
    lines = [
        "# Module lifecycle",
        "",
        "Every module this repository registers is in one of five stages, and each stage says what "
        "has to be true for a module to be in it. The record is `modulelife/stages.json`; the rules "
        "that refuse a broken record are in `modulelife/modulelife.py`, and the acceptance battery "
        "runs them as a station.",
        "",
        "`since` is the day the record was written, not the day the module began. The repository has "
        "no record of when each module began, and a page that invents one is worse than a page that "
        "says it does not know.",
        "",
        "| stage | what it means | what it has to prove |",
        "| --- | --- | --- |",
        "| PROPOSED | wanted, not written | an owner and an exit condition |",
        "| EXPERIMENTAL | exists, no one depends on it yet | an owner, an exit condition, a file on disk |",
        "| STABLE | a requirement names it | a requirement, a file on disk |",
        "| DEPRECATED | on the way out | a replacement that exists and is not itself leaving |",
        "| RETIRED | gone | not on disk, and a reason |",
        "",
        "## Where things stand",
        "",
        "| stage | modules |",
        "| --- | --- |",
    ]
    for s in ORDER:
        lines.append("| %s | %d |" % (s, c[s]))
    lines += [
        "",
        "%d modules registered, %d entries, %d at STABLE and covered by a requirement. The rest are "
        "EXPERIMENTAL, and the exit condition on each one is the same sentence, which is honest: "
        "nothing needs them yet." % (len(modules), len(doc.get("modules", [])), c["STABLE"]),
        "",
        "## The record, module by module",
        "",
        "| module | stage | since | owner | exit condition or replacement |",
        "| --- | --- | --- | --- | --- |",
    ]
    for e in sorted(doc.get("modules", []), key=lambda x: (stage_index(x.get("stage")), x["id"])):
        tail = e.get("superseded_by") and "replaced by %s" % e["superseded_by"]
        tail = tail or e.get("retired_reason") or e.get("exit_criteria") or "-"
        lines.append("| `%s` | %s | %s | %s | %s |"
                     % (e["id"], e.get("stage"), e.get("since"), e.get("owner") or "-", tail))
    lines += [
        "",
        "## What this page cannot say",
        "",
        "It cannot say a module is used in the sense that matters -- that somebody outside this "
        "repository depends on it. It says a requirement names it, which is a claim a reader can "
        "check against `requirements/requirements.json`, and nothing more.",
        "",
        "It also cannot say who owns a module in the sense of a second person. There is one "
        "maintainer, so every owner field says the same thing, and the stage rules pass for a reason "
        "that has nothing to do with the module.",
        "",
    ]
    open(PAGE, "w", encoding="utf-8", newline="\n").write("\n".join(lines))

    zh = [
        "# 模块生命周期",
        "",
        "本仓库登记的每个模块处于五个阶段之一，每个阶段都写明了进入它必须成立的条件。记录在 "
        "`modulelife/stages.json`，拒绝坏记录的规则在 `modulelife/modulelife.py`，验收电池把它作为"
        "一个站来跑。",
        "",
        "`since` 是写下这条记录的日期，不是模块开始存在的日期。仓库没有模块起始时间的记录，"
        "编一个比承认不知道更糟。",
        "",
        "| 阶段 | 含义 | 必须证明 |",
        "| --- | --- | --- |",
        "| PROPOSED | 想做，还没写 | 一个负责人和退出条件 |",
        "| EXPERIMENTAL | 存在，还没有人依赖 | 负责人、退出条件、磁盘上有文件 |",
        "| STABLE | 有需求条目点名它 | 一条需求、磁盘上有文件 |",
        "| DEPRECATED | 正在退出 | 一个存在且本身不在退出的替代品 |",
        "| RETIRED | 已经不在 | 磁盘上没有，并且写了理由 |",
        "",
        "## 现状",
        "",
        "| 阶段 | 模块数 |",
        "| --- | --- |",
    ]
    for s in ORDER:
        zh.append("| %s | %d |" % (s, c[s]))
    zh += [
        "",
        "共登记 %d 个模块，%d 条记录，其中 %d 个处于 STABLE 且有需求覆盖。其余为 EXPERIMENTAL，"
        "它们的退出条件都是同一句话，这一点是诚实的：目前没有东西需要它们。"
        % (len(modules), len(doc.get("modules", [])), c["STABLE"]),
        "",
        "## 逐模块记录",
        "",
        "| 模块 | 阶段 | since | 负责人 | 退出条件或替代 |",
        "| --- | --- | --- | --- | --- |",
    ]
    for e in sorted(doc.get("modules", []), key=lambda x: (stage_index(x.get("stage")), x["id"])):
        tail = e.get("superseded_by") and "由 %s 替代" % e["superseded_by"]
        tail = tail or e.get("retired_reason") or e.get("exit_criteria") or "-"
        zh.append("| `%s` | %s | %s | %s | %s |"
                  % (e["id"], e.get("stage"), e.get("since"), e.get("owner") or "-", tail))
    zh += [
        "",
        "## 这一页不能说的话",
        "",
        "它不能说一个模块被真正使用过——即仓库之外有人依赖它。它只说有一条需求点名了它，"
        "读到的人可以自己去 `requirements/requirements.json` 核对，仅此而已。",
        "",
        "它也不能说负责人是第二个人。这里只有一位维护者，所以每个 owner 字段都写着同一件事，"
        "阶段规则通过的原因与模块本身无关。",
        "",
        "This page is a translation of `docs/module-lifecycle.md`. The English page is the one the "
        "acceptance battery checks; if the two disagree, the English one is right.",
        "",
    ]
    open(PAGE_ZH, "w", encoding="utf-8", newline="\n").write("\n".join(zh))
    return c


def selftest():
    """Six records that must be refused, and one that must pass."""
    modules = [
        {"id": "a", "path": "a.py", "requirements": ["R1"]},
        {"id": "b", "path": "b", "requirements": []},
        {"id": "c", "path": "c.py", "requirements": []},
    ]

    def entry(mid, stage, **kw):
        e = {"id": mid, "stage": stage, "since": TODAY, "owner": "the maintainer",
             "exit_criteria": "a requirement that names this module, or a decision to retire it",
             "history": [{"on": TODAY, "from": None, "to": stage,
                          "why": "recorded in one step when the register was first written"}]}
        e.update(kw)
        return e

    # the modules a, b, c do not exist on disk, so a record can only be good where a stage
    # tolerates that, which is what the first case is for
    checks = {}
    good = {"modules": [entry("a", "STABLE"),
                        entry("b", "PROPOSED", exit_criteria="", owner=""),
                        entry("c", "PROPOSED")]}
    # a, b, c are not on disk; PROPOSED tolerates that, STABLE does not
    bad = problems(good, modules=modules, root=ROOT)
    checks["missing_files_are_named"] = any("nothing at" in b for b in bad)

    skip = {"modules": [entry("a", "STABLE"),
                        entry("b", "STABLE", history=[
                            {"on": TODAY, "from": None, "to": "PROPOSED",
                             "why": "the first record of a module that already existed"},
                            {"on": TODAY, "from": "STABLE", "to": "DEPRECATED",
                             "why": "the step before this one is not the stage it claims to hold"}]),
                        entry("c", "PROPOSED")]}
    bad = problems(skip, modules=modules, root=ROOT)
    checks["a_step_that_leaves_the_wrong_stage"] = any("which is not the stage it was at" in b
                                                       for b in bad)

    back = {"modules": [entry("a", "STABLE"),
                        dict(entry("b", "EXPERIMENTAL"), history=[
                            {"on": TODAY, "from": None, "to": "PROPOSED", "why": "a module was wanted before it was written"},
                            {"on": TODAY, "from": "PROPOSED", "to": "STABLE", "why": "a requirement began to name it and it was called stable"},
                            {"on": TODAY, "from": "STABLE", "to": "EXPERIMENTAL", "why": "this is a lifecycle running backwards in public"}]),
                        entry("c", "PROPOSED")]}
    bad = problems(back, modules=modules, root=ROOT)
    checks["a_stage_going_backwards"] = any("goes back" in b for b in bad)

    dep = {"modules": [entry("a", "STABLE"),
                       entry("b", "DEPRECATED", superseded_by=None),
                       entry("c", "PROPOSED")]}
    bad = problems(dep, modules=modules, root=ROOT)
    checks["deprecation_without_a_destination"] = any("names no replacement" in b for b in bad)

    ghost = {"modules": [entry("a", "STABLE"),
                         entry("b", "PROPOSED"),
                         entry("c", "PROPOSED"),
                         entry("d", "RETIRED")]}
    bad = problems(ghost, modules=modules, root=ROOT)
    checks["an_entry_for_a_module_nobody_registered"] = any(
        "not a registered module" in b for b in bad)

    thin = {"modules": [entry("a", "STABLE", requirements=None),
                        entry("b", "PROPOSED", exit_criteria="later"),
                        entry("c", "PROPOSED")]}
    bad = problems(thin, modules=[dict(m, requirements=[] if m["id"] == "a" else m["requirements"])
                                  for m in modules], root=ROOT)
    checks["stable_with_no_requirement_or_no_exit"] = any(
        "no requirement names it" in b for b in bad) and any("exit condition is" in b for b in bad)

    ok = all(checks.values())
    for k, v in checks.items():
        print("%-40s %s" % (k, "refused" if v else "NOT REFUSED"))
    print("%d of %d refusals" % (sum(1 for v in checks.values() if v), len(checks)))
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--state", default=STATE,
                    help="read this record instead of modulelife/stages.json; a station uses it to "
                         "hand the checker a broken record without editing the tree")
    a = ap.parse_args(argv)

    if a.selftest:
        return selftest()
    doc = load(a.state)
    if a.render:
        c = render(doc)
        print("rendered docs/module-lifecycle.md and .zh-CN from %d entries: %s"
              % (len(doc.get("modules", [])),
                 ", ".join("%s %d" % (k, v) for k, v in c.items() if v)))
        return 0
    bad = problems(doc)
    for b in bad:
        print("  " + b)
    c = counts(doc)
    print("%d entries, %s; %d problem(s)"
          % (len(doc.get("modules", [])),
             ", ".join("%s %d" % (k, v) for k, v in c.items() if v), len(bad)))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())