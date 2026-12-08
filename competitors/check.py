#!/usr/bin/env python3
"""The comparison table, its rows, and the one column that matters: what we are worse at.

`COMPETITORS.md` used to be six rows saying how other works relate to this repository. That answers
"do we cover the same ground", which is the flattering question. It never said what those works have
that we do not, so it could not be used to decide anything.

This file is the same table with four layers and a mandatory column:

  upstream   the specifications this repository reviews - where the rules come from
  peer       other assurance instruments - the things that would grade us
  downstream implementations that would consume a finding - the things that would use us
  adjacent   research lineage - where the ideas came from

Every row must state `what_we_lack`: a concrete artifact or capability the other work has and we do
not. "Nothing" is refused, an empty string is refused. Every row must also carry `reachable`, measured
by `--probe`, so a row cannot point at a page nobody can open. The page is rendered from the rows, so
prose cannot drift from data.

    python competitors/check.py            # one line per row, with what we lack
    python competitors/check.py --check    # exit 2 on any problem
    python competitors/check.py --probe    # re-measure reachability, rewrite rows.json
    python competitors/check.py --render   # rewrite COMPETITORS.md from rows.json
    python competitors/check.py --selftest
"""
import argparse
import base64
import hashlib
import json
import os
import html
import re
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ROWS = os.path.join(HERE, "rows.json")
HISTORY = os.path.join(HERE, "history.jsonl")
PAGE = os.path.join(ROOT, "COMPETITORS.md")
ZH_PAGE = os.path.join(ROOT, "COMPETITORS.zh-CN.md")
ZH_BEGIN = "<!-- quotes:begin - written by competitors/check.py --render-zh, do not edit -->"
ZH_END = "<!-- quotes:end -->"
CHAIN = os.path.join(ROOT, "delegation", "chain_check.py")
LAYERS = ("upstream", "peer", "downstream", "adjacent")
BANNED = ("首创", "全面超越", "superior", "better than", "conformance", "outperforms", "最好")
REFUSED_LACKS = ("", "nothing", "none", "n/a", "无")
VAGUE = ("everything", "all of the row", "the whole row", "supports all", "entire claim",
         "proves the row", "支持全部")

# Why a row could not be measured today. A closed list, because "the network" and "the page moved"
# are different facts and only one of them is about the other work.
UNMEASURED = ("network", "http")
NOT_TODAY = "not measured today"
WRAP_NOTICE = "found only after collapsing line breaks"
WRAP_PARTS = (("quote_spans_wrap", "quote"),
              ("quote_alternative_spans_wrap", "passed-over sentence"),
              ("anchor_spans_wrap", "anchor"))


def wrap_parts(r):
    """Which of the three things a row quotes from a page needed its line breaks collapsed."""
    return [name for key, name in WRAP_PARTS if r.get(key) is True]


def _host(url):
    return re.sub(r"^https?://", "", str(url or "")).split("/")[0]

# What can be wrong with a sentence you did not choose, in a way a machine can check.
# Every code below is verified against the page and the row - a reason that merely sounds
# convincing is refused.
DEFECT_CODES = (
    "other_system",        # names a different work; the chosen quote does not
    "different_subject",   # carries a topic token the chosen quote does not
    "missing_anchor",      # never uses the row's anchor term at all
    "page_chrome",         # page furniture: a pointer, a table of contents
    "no_consequence",      # stops before the consequence word the chosen quote carries
    "comparative",         # makes a comparison the chosen quote does not
    "direction_adds",      # speaks of adding rather than of narrowing
)
CHROME = ("skip to toc","copy page", "learn more", "read more", "get started", "download",
          "below are explanations", "press ", "search ctrl", "menu")
COMPARE = ("rivals", "unlike", "better than", "faster", "superior", "outperforms", "more than")
ADDS = ("in addition", "enrich", "adds ", "expand", "widen")

# What a quote cannot be used to support, in words the row itself already has to own.
# Choosing one is a claim: the row's own what_we_lack must contain at least one of its words.
ASPECTS = {
    "no_execution": ("execution", "trace", "flow"),
    "no_parser": ("parser",),
    "no_verifier": ("verification", "verifier"),
    "no_mapping": ("mapping", "field"),
    "no_weights": ("weight",),
    "no_provenance": ("provenance",),
    "no_implementation": ("implementation",),
    "no_runtime": ("runtime",),
    "no_deployment": ("deployment", "server"),
    "no_analysis": ("analysis",),
    "no_binding": ("binding",),
    "no_transparency_log": ("ledger",),
    "no_threshold": ("threshold",),
}


def inside_words(text, phrase):
    """True if `phrase` occurs in `text` at word edges on both sides."""
    at = text.find(phrase)
    if at < 0:
        return False
    before_ok = at == 0 or not text[at - 1].isalnum()
    after = at + len(phrase)
    after_ok = after >= len(text) or not text[after].isalnum()
    return before_ok and after_ok


def quote_mentions_gap(row):
    """Measured, not claimed: does the chosen quote use any of its aspect's words, outside brackets?"""
    words = ASPECTS.get(str(row.get("unsupported_aspect") or ""), ())
    q = str(row.get("quote") or "")
    return any(outside_brackets(q, w) for w in words)


def outside_brackets(text, token):
    """True if `token` appears at least once outside parentheses, square brackets and quotes."""
    low = text.lower()
    tok = token.lower()
    depth = 0
    in_quote = False
    found = False
    i = 0
    while i < len(low):
        ch = low[i]
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth = max(0, depth - 1)
        elif ch in "\"“”":
            in_quote = not in_quote
        elif depth == 0 and not in_quote and low.startswith(tok, i):
            found = True
            i += len(tok)
            continue
        i += 1
    return found


def defect_holds(row, alt, defect):
    """None if the claimed defect is true of the sentence they passed over, else a reason."""
    code = defect.get("code")
    token = str(defect.get("token") or "")
    q = str(row.get("quote") or "")
    low_alt, low_q = alt.lower(), q.lower()
    if code == "other_system":
        if not token:
            return "it gives no name, so naming another work cannot be checked"
        if token.lower() not in low_alt:
            return "the passed-over sentence does not name %r" % token
        if token.lower() in low_q:
            return "the chosen quote also names %r" % token
    elif code == "different_subject":
        if not token:
            return "it gives no topic, so a different subject cannot be checked"
        if token.lower() not in low_alt:
            return "the passed-over sentence is not about %r" % token
        if token.lower() in low_q:
            return "the chosen quote is also about %r" % token
    elif code == "missing_anchor":
        anchor = str(row.get("anchor") or "").lower()
        if not anchor:
            return "the row has no anchor term to be missing"
        if anchor in low_alt:
            return "the passed-over sentence does use %r" % anchor
        if anchor not in low_q:
            return "the chosen quote does not use %r either, so nothing was gained" % anchor
    elif code == "page_chrome":
        if not any(c in low_alt for c in CHROME):
            return "the passed-over sentence is not page furniture"
        if any(c in low_q for c in CHROME):
            return "the chosen quote is page furniture too"
    elif code == "no_consequence":
        if not token:
            return "it does not say which consequence the sentence stops short of"
        if token.lower() in low_alt:
            return "the passed-over sentence does reach %r" % token
        if token.lower() not in low_q:
            return "the chosen quote does not carry %r either" % token
        if not outside_brackets(q, token):
            return ("the chosen quote carries %r only inside brackets or quotes, so the sentence does not "
                    "assert it" % token)
    elif code == "comparative":
        if not any(c in low_alt for c in COMPARE):
            return "the passed-over sentence makes no comparison"
        if any(c in low_q for c in COMPARE):
            return "the chosen quote also makes one"
    elif code == "direction_adds":
        if not any(c in low_alt for c in ADDS):
            return "the passed-over sentence does not speak of adding or widening"
        if any(c in low_q for c in ADDS):
            return "the chosen quote speaks of adding too, so the contrast is invented"
    return None


def page_text(body):
    """The page as a reader sees it: tags gone, entities decoded, whitespace collapsed."""
    body = re.sub(r"(?is)<(script|style).*?</\1>", " ", body)
    body = re.sub(r"(?s)<[^>]+>", " ", body)
    return re.sub(r"\s+", " ", html.unescape(body)).strip()


BLOCK_CLOSE = re.compile(r"(?i)</(p|div|li|ul|ol|h[1-6]|tr|td|th|section|article|aside|header|footer|"
                         r"blockquote|pre|dd|dt|figure|figcaption|table|main|nav)\s*>|<br\s*/?>")


MARK = "\u0002"


def block_read(raw):
    """The block reading, with the name of the tag that closed each block kept alongside it.

    Blocks are cut at the page's own block-level tags and nowhere else. The first version of this
    function also cut at every newline of the HTML source, which is a break the page's editor made,
    not the page: it turned one paragraph into a dozen blocks and made every seam look severed. A
    block here now ends only where a block-level tag closes.
    """
    body = re.sub(r"(?is)<(script|style).*?</\1>", " ", raw)
    marks = []

    def close(m):
        marks.append((m.group(1) or "br").lower())
        return " %s%d%s " % (MARK, len(marks) - 1, MARK)

    body = BLOCK_CLOSE.sub(close, body)
    body = re.sub(r"(?s)<[^>]+>", " ", body)
    body = html.unescape(body)
    blocks, closers, cur = [], [], ""
    for piece in re.split("(" + MARK + r"\d+" + MARK + ")", body):
        if piece.startswith(MARK) and piece.endswith(MARK) and piece.strip(MARK).isdigit():
            text = re.sub(r"\s+", " ", cur).strip()
            if text:
                blocks.append(text)
                closers.append(marks[int(piece.strip(MARK))])
            cur = ""
        else:
            cur += piece
    text = re.sub(r"\s+", " ", cur).strip()
    if text:
        blocks.append(text)
        closers.append(None)
    # the separator after block k is named by the tag that closed block k
    kinds = [None] + closers[:-1]
    return "\n\n".join(blocks), kinds, blocks


def block_text(raw):
    """The same page, read again with its block boundaries kept.

    The text quotations are matched against has had every run of whitespace collapsed, which is what
    makes a wrapped quotation findable; it also means that text has no paragraph in it at all, so
    counting paragraphs there can only ever return zero. This second reading of the same bytes keeps
    one blank line where the page closed a block, and it is the only reading on which "how many
    blocks does this window span" can have a non-zero answer.
    """
    return block_read(raw)[0]


ROWS_OVERRIDE = None


def load_rows():
    path = ROWS_OVERRIDE or ROWS
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def page_lines():
    with open(PAGE, encoding="utf-8") as f:
        return f.read().splitlines()


def findings():
    ns = {}
    with open(CHAIN, encoding="utf-8") as f:
        src = f.read()
    i = src.index("FINDINGS = (")
    j = src.index(")", i)
    exec("FINDINGS = " + src[src.index("(", i):j + 1], ns)
    return list(ns["FINDINGS"])


def _effective(r):
    """The readings a row is checked against.

    Normally its own. When today's fetch failed, the only readings that exist are yesterday's, and
    they live under `last_good` with the date they were taken. The row is then checked against those
    - and its page line is required to say it was not measured today, so the carried reading cannot
    pass as a fresh one.
    """
    reason = r.get("unmeasured_reason")
    if not reason:
        return r
    merged = dict(r)
    for k, v in (r.get("last_good") or {}).items():
        if k == "date":
            continue
        merged[k] = v
    merged["reachable"] = True  # it was reachable on the carried date; the page line says which
    return merged


def chain_problem(hist):
    """The first place the history stops being a chain of lines that name their predecessor."""
    for i, entry in enumerate(hist):
        want = line_hash(hist[i - 1]) if i else None
        if entry.get("prev") != want:
            return ("history line %d names a predecessor that is not the line before it, so the file "
                    "was edited or an entry was removed" % (i + 1))
    return None


def digest_rule(prev_line, last):
    """The refusal this file makes when a digest moves and no row is named.

    Held apart so the selftest can drive it with two synthetic lines: the rule reads the two last
    lines of a file, and a test that has to write a history file to test a sentence is a test that
    will not be run.
    """
    out = []
    if (last.get("reading_keys") == READING_KEYS_VERSION
            and prev_line.get("reading_keys") == READING_KEYS_VERSION
            and last.get("digest") != prev_line.get("digest")
            and not (last.get("moved_since_previous") or ())
            and not (last.get("rows_added") or last.get("rows_removed"))
            and not last.get("readings_schema")):
        out.append("the last history line records a different digest from the line before it and "
                   "names no row that moved, so the two counts disagree")
    return out


CLOSES = {
    "no_verifier": ("a verifier that runs on that work's own artefacts, run by someone other than its author, "
                    "with the output published", "a third party"),
    "no_transparency_log": ("an append-only log with witnesses outside the project, not a description of one",
                            "the work's authors"),
    "no_execution": ("an implementation that runs, whose output someone else can replay from the same inputs",
                     "the work's authors"),
    "no_threshold": ("a number on a page that survives two reads, with its unit and its direction stated",
                     "the work's authors"),
    "no_parser": ("a grammar or a reference parser that accepts and rejects the same documents",
                  "the work's authors"),
    "no_implementation": ("code outside the specification text that produces the artefacts it defines",
                          "the work's authors"),
    "no_deployment": ("a running service, and a statement of where it runs and who answers for it",
                      "a third party"),
    "no_binding": ("a verdict tied to the immutable edition of the policy it judged",
                   "the work's authors"),
    "no_mapping": ("a crosswalk between their terms and ours, term by term, published",
                   "us"),
    "no_weights": ("the numbers behind the weighting, not a summary of them",
                   "the work's authors"),
    "no_provenance": ("each output naming its inputs and the code version that produced it",
                      "the work's authors"),
    "no_runtime": ("a statement of what runs the check - process, timeout, sandbox - not only that it runs",
                   "the work's authors"),
    "no_analysis": ("a written analysis of the failures, not only the pass rate",
                    "anyone who has run it"),
}
CLOSER_ORDER = ("a third party", "the work's authors", "anyone who has run it", "us")


def closure_status(doc):
    """How many closures have actually been observed, and what would count as one.

    The paragraph above used to end with prose - "none of them exists yet as far as this table has read" -
    which is exactly the kind of sentence that goes stale in silence. A row may now carry
    `closes_observed: {date, artefact, where}`, and the sentence is computed from those rows instead of
    written by hand. A claim needs an artefact that exists: a path in this repository or an https url.
    """
    rows = doc["rows"]
    seen = []
    for r in rows:
        o = r.get("closes_observed")
        if isinstance(o, dict):
            seen.append((str(r.get("id")), o))
    dates = sorted(str(r.get("read_date") or "") for r in rows if r.get("read_date"))
    latest = dates[-1] if dates else "unknown"
    if not seen:
        return ("0 of %d rows record an observed closure, and the pages were last read %s. Nothing in "
                "this table says any of them has closed."
                % (len(rows), latest))
    return ("%d of %d rows record an observed closure (%s); the other %d still wait. Pages were last read %s."
            % (len(seen), len(rows),
               "; ".join("%s on %s, at %s" % (i, o.get("date"), o.get("artefact")) for i, o in seen),
               len(rows) - len(seen), latest))


def closes_note(doc):
    """What would close each gap, and who would have to bring it. Derived, never stored per row.

    The table had sixty-eight fields per row and none of them said when a gap closes, which is the one
    thing a reader comparing this repository with another wants to know. A closure is stated here as an
    artefact somebody could point at, and a party who could produce it, so that "closing" is checkable
    and a roadmap cannot pass for it.
    """
    rows = doc["rows"]
    kinds = {}
    for r in rows:
        k = str(r.get("unsupported_aspect") or "")
        kinds.setdefault(k, []).append(str(r.get("id")))
    missing = sorted(k for k in kinds if k not in CLOSES)
    groups = {}
    for who in CLOSER_ORDER:
        groups[who] = sorted(i for k, ids in kinds.items() for i in ids
                             if CLOSES.get(k, ("", ""))[1] == who)
    parts = []
    for who in CLOSER_ORDER:
        if not groups[who]:
            continue
        n_ = len(groups[who])
        if who == "us":
            parts.append("%d %s we could close ourselves" % (n_, "row" if n_ == 1 else "rows"))
        else:
            parts.append("%d %s %s on %s" % (n_, "row" if n_ == 1 else "rows",
                                             "waits" if n_ == 1 else "wait", who))
    detail = "; ".join("%s would close when %s - %s" % (k, CLOSES[k][0], ", ".join(sorted(v)))
                       for k, v in sorted(kinds.items()) if k in CLOSES)
    out = ("What would close each gap: the table had no such column, and now every row names an event a "
           "reader could check for rather than a promise. Of %d rows and %d kinds of gap, %s. The kinds, in "
           "full: %s. No gap here closes because a roadmap says so; each closes when that artefact "
           "exists. %s"
           % (len(rows), len(kinds), "; ".join(parts) or "none", detail, closure_status(doc)))
    if missing:
        out += " Kinds with no stated closure, which the checker refuses: %s." % ", ".join(missing)
    return out


def closes_note_zh(doc):
    """The same count in Chinese, without translating the conditions: a translation nobody checked is
    a second claim."""
    rows = doc["rows"]
    kinds = {}
    for r in rows:
        kinds.setdefault(str(r.get("unsupported_aspect") or ""), []).append(str(r.get("id")))
    tally = {}
    for k, ids in kinds.items():
        tally.setdefault(CLOSES.get(k, ("", ""))[1], []).extend(ids)
    names = {"a third party": "第三方", "the work's authors": "该工作的作者",
             "anyone who has run it": "任何跑过它的人", "us": "我们自己"}
    bits = []
    for who in CLOSER_ORDER:
        if not tally.get(who):
            continue
        n_ = len(tally[who])
        if who == "us":
            bits.append("%d 行我们自己就能补" % n_)
        else:
            bits.append("%d 行要等%s" % (n_, names.get(who, who)))
    detail = "；".join("%s（%s）" % (k, "、".join(sorted(v)))
                        for k, v in sorted(kinds.items()) if k in CLOSES)
    return ("缺口什么时候会关上：这张表原来没有一栏能写这件事，现在每一行都写下一个读者可以去看的实物，而不是一句承诺。共 %d 行、%d 类缺口：%s。逐类与它们的行：%s。每一类的具体条件以英文页为准，这一页不译它们——译了就得有人对着原文核对，而我们没有这个人。没有一类会因为“路线图说要做”而关上。"
            % (len(rows), len(kinds), "；".join(bits), detail)
            + "页面最后一次读是 %s：%d 行记下了已观察到的关上，其余 %d 行还在等；这张表没有说任何一个已经关上了。"
            % (max([str(r.get("read_date") or "") for r in rows] or ["未知"]),
               len([r for r in rows if isinstance(r.get("closes_observed"), dict)]), len(rows)))


# A row may point at a published crosswalk instead of only naming a gap. The page is then part of
# what the table claims, so its existence and its coverage are checked, not trusted.
CROSSWALKS = {
    "aivs": {
        "en": "docs/aivs-crosswalk.md",
        "zh": "docs/aivs-crosswalk.zh-CN.md",
        "source": "draft-stone-aivs",
        "terms": ["session_id", "row_hash", "prev_hash", "chain_hash", "manifest.json",
                  "session_sig.txt", "verify.py", "AIVS-Micro", "previous_bundle_hash"],
    },
}


def crosswalk_problems(doc, files=None, here=None):
    """Pages a row cites must exist; a crosswalk must map every term of the work it claims."""
    out = []
    files = CROSSWALKS if files is None else files
    here = os.path.dirname(HERE) if here is None else here
    rows = doc.get("rows") or []
    for work, spec in sorted(files.items()):
        row = next((r for r in rows if r.get("id") == work), None)
        if row is None:
            out.append("a crosswalk is listed for %r, which is not a row of this table" % work)
            continue
        en = spec["en"]
        if en not in str(row.get("what_we_lack") or ""):
            out.append("%s: a crosswalk is published at %s, and the row does not point at it, so a "
                       "reader of the table never learns the mapping exists" % (work, en))
        for key in ("en", "zh"):
            path = spec[key]
            full = os.path.join(here, path.replace("/", os.sep))
            if not os.path.exists(full):
                out.append("%s: points at %s, which is not in the repository" % (work, path))
                continue
            with open(full, encoding="utf-8", errors="replace") as f:
                text = f.read()
            if spec["source"] not in text:
                out.append("%s: %s never names the work it maps (%s), so it cannot be checked "
                           "against that work's terms" % (work, path, spec["source"]))
            missing = [t for t in spec["terms"] if t not in text]
            if missing:
                out.append("%s: %s maps %d of the %d terms, and never mentions %s"
                           % (work, path, len(spec["terms"]) - len(missing), len(spec["terms"]),
                              ", ".join(missing[:3])))
    for r in rows:
        for m in re.findall(r"docs/[A-Za-z0-9._-]+\.md", str(r.get("what_we_lack") or "")):
            if not os.path.exists(os.path.join(here, m.replace("/", os.sep))):
                out.append("%s: its what_we_lack cites %s, which is not in the repository"
                           % (r.get("id") or "unnamed", m))
    return out


# `records/actions_one_run.jsonl` is the one place we say what an action is by showing one: a command,
# its exit code, and the digests of what it read and wrote. Everything in it is recomputed here, so the
# definition cannot drift from the tree it describes.
ACTION_LOG = "records/actions_one_run.jsonl"


def _action_bytes(path):
    """Digests in the action log are taken with CRLF folded to LF.

    A checkout on Windows and a checkout in CI hold different bytes for the same text file, and a
    digest that disagrees with itself across two checkouts of one commit is not evidence. The fold is
    declared on the page, and it costs exactly one thing: a change that only flips line endings is
    invisible to this log."""
    with open(path, "rb") as f:
        return f.read().replace(b"\r\n", b"\n")


def action_log_problems(here=None):
    out = []
    here = os.path.dirname(HERE) if here is None else here
    path = os.path.join(here, ACTION_LOG.replace("/", os.sep))
    if not os.path.exists(path):
        return ["the action log %s is missing, so what an action is has no instance" % ACTION_LOG]
    rows = []
    with open(path, encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except Exception as e:
                out.append("%s line %d does not parse: %s" % (ACTION_LOG, i, e))
    if out:
        return out
    # A log that had to keep every digest matching today's bytes could not outlive one legitimate edit
    # of what it names: the probe rewrites `rows.json` on every reading, and the render rewrites the
    # two pages, so rows 4 and 5 would go stale on the next round and the only ways out would be
    # editing a row (breaking the chain) or freezing the table. So a digest may be outlived, on one
    # condition: a LATER row has to record the bytes the file has now. The last row naming a path is
    # the one that anchors it, so an edit with no row after it is still caught, and a later row cannot
    # launder an edit it does not name - it can record the new bytes, not vouch for the old ones.
    # This is the same rule on both sides. It was read-only for one round, which was a mistake: a
    # write digest has exactly the same life as a read digest, and a rule that only half covers the
    # log convicts the next honest render.
    last = {"reads": {}, "writes": {}}
    for r in rows:
        for side in ("reads", "writes"):
            for item in r.get(side) or []:
                last[side][str(item.get("path"))] = item.get("sha256")
    prev = None
    for i, r in enumerate(rows, 1):
        who = "%s row %s" % (ACTION_LOG, r.get("n"))
        if r.get("n") != i:
            out.append("%s is out of order; an action log counts from one without gaps" % who)
        body = {k: v for k, v in r.items() if k != "digest"}
        want = "sha256:" + hashlib.sha256(
            json.dumps(body, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=False).encode("utf-8")).hexdigest()
        if r.get("digest") != want:
            out.append("%s carries a digest that its own fields do not produce" % who)
        if r.get("prev") != prev:
            out.append("%s does not name the digest of the row before it" % who)
        prev = r.get("digest")
        for side in ("reads", "writes"):
            verb = "read" if side == "reads" else "wrote"
            for item in r.get(side) or []:
                full = os.path.join(here, str(item.get("path") or "").replace("/", os.sep))
                if not os.path.exists(full):
                    out.append("%s %s %s, which is not in the repository"
                               % (who, verb, item.get("path")))
                    continue
                now = "sha256:" + hashlib.sha256(_action_bytes(full)).hexdigest()
                if now == item.get("sha256"):
                    continue
                if last[side].get(str(item.get("path"))) == now:
                    # a later row names the bytes the file has now, so this one was superseded,
                    # not silently invalidated
                    continue
                if side == "reads":
                    out.append("%s says it read %s with a digest the file no longer has, and no later "
                               "row records the bytes it has now"
                               % (who, item.get("path")))
                else:
                    out.append("%s says it wrote %s with a digest the file no longer has, and no later "
                               "row records the bytes it has now"
                               % (who, item.get("path")))
    # A repeated command is a determinism claim: run twice, write the same bytes. But that claim only
    # holds for a run that consumed nothing an earlier run of the same command produced. `--probe`
    # reads the table and rewrites it, so a second probe cannot write the same bytes as the first
    # without having read something else - the two are not the same experiment, and comparing them
    # convicts the command for doing its job. So a pair whose later run read a file an earlier run of
    # the same command wrote is not compared, and the page says which pairs were skipped rather than
    # letting a silent skip look like a pass.
    same_command = {}
    for r in rows:
        same_command.setdefault(r.get("command"), []).append(r)
    skipped = []
    for cmd, group in same_command.items():
        if len(group) < 2:
            continue
        written_before = set()
        for r in group:
            reads = {str(i.get("path")) for i in r.get("reads") or []}
            if reads & written_before:
                skipped.append((r["n"], cmd))
            for w in r.get("writes") or []:
                written_before.add(str(w.get("path")))
    for a in range(len(rows)):
        for b in range(a + 1, len(rows)):
            if rows[a].get("command") != rows[b].get("command"):
                continue
            if (rows[b]["n"], rows[b].get("command")) in skipped:
                continue
            wa = {w["path"]: w["sha256"] for w in rows[a].get("writes") or []}
            wb = {w["path"]: w["sha256"] for w in rows[b].get("writes") or []}
            same_suffix = [(x, y) for x in wa for y in wb
                           if os.path.basename(x).split(".")[-1] == os.path.basename(y).split(".")[-1]]
            if same_suffix and all(wa[x] != wb[y] for x, y in same_suffix):
                out.append("%s rows %d and %d ran the same command and wrote different bytes, so "
                           "the run is not deterministic" % (ACTION_LOG, rows[a]["n"], rows[b]["n"]))
    action_log_skipped.clear()
    action_log_skipped.extend(skipped)
    return out


# Pairs the determinism rule set aside, and why: read by the page so a skip is printed rather than
# inferred. Keyed by (row n, command).
action_log_skipped = []


# The finest unit we publish: `records/actions_one_evaluation.jsonl` is one field decision per row for
# one case, plus the verdict row. It is checked against the instrument itself, not against a copy of
# its output, so a change to the instrument fails this until the log is regenerated.
EVAL_LOG = "records/actions_one_evaluation.jsonl"


def _instrument(root):
    sys.path.insert(0, os.path.join(root, "uc30"))
    try:
        import importlib
        if "check_uc30" in sys.modules:
            return importlib.reload(sys.modules["check_uc30"])
        return importlib.import_module("check_uc30")
    except Exception:
        return None


def evaluation_log_problems(there=None):
    # `there` moves only the log; the fixture and the instrument always come from the repository,
    # so a copy of the log in a scratch tree is still judged against the real decisions.
    out = []
    here = os.path.dirname(HERE)
    path = os.path.join(there or here, EVAL_LOG.replace("/", os.sep))
    if not os.path.exists(path):
        return ["%s is missing, so the finest unit we publish has no instance" % EVAL_LOG]
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    mod = _instrument(here)
    if mod is None:
        return ["the instrument uc30/check_uc30.py cannot be imported, so the evaluation log cannot "
                "be recomputed"]
    last = rows[-1] if rows else {}
    fixture = str(last.get("fixture") or "")
    if not fixture:
        return ["%s does not end with a row naming the fixture it evaluated" % EVAL_LOG]
    full = os.path.join(here, fixture.replace("/", os.sep))
    if not os.path.exists(full):
        return ["%s names %s, which is not in the repository" % (EVAL_LOG, fixture)]
    if "sha256:" + hashlib.sha256(_action_bytes(full)).hexdigest() != last.get("fixture_sha256"):
        out.append("%s says it evaluated %s with a digest the file no longer has"
                   % (EVAL_LOG, fixture))
    doc = json.load(open(full, encoding="utf-8"))
    f = mod.fields(doc)
    verdict, reason, why = mod.check(doc)
    seq = list(mod.SEQ)
    if len(rows) != len(seq) + 1:
        out.append("%s holds %d rows for %d fields plus a verdict, so it has lost or gained a decision"
                   % (EVAL_LOG, len(rows), len(seq)))
    prev = None
    for i, r in enumerate(rows, 1):
        body = {k: v for k, v in r.items() if k != "digest"}
        want = "sha256:" + hashlib.sha256(
            json.dumps(body, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=False).encode("utf-8")).hexdigest()
        if r.get("digest") != want:
            out.append("%s row %d carries a digest its own fields do not produce" % (EVAL_LOG, i))
        if r.get("prev") != prev:
            out.append("%s row %d does not name the digest of the row before it" % (EVAL_LOG, i))
        prev = r.get("digest")
    for i, k in enumerate(seq):
        if i >= len(rows):
            break
        r = rows[i]
        status, code, _why = f[k]
        if r.get("field") != k:
            out.append("%s row %d decides %r where the instrument decides %r in that position"
                       % (EVAL_LOG, i + 1, r.get("field"), k))
        elif (r.get("status"), r.get("code")) != (status, code):
            out.append("%s row %d says %s/%s where the instrument now says %s/%s"
                       % (EVAL_LOG, i + 1, r.get("status"), r.get("code"), status, code))
    if len(rows) > len(seq):
        r = rows[len(seq)]
        if (r.get("status"), r.get("code")) != (verdict, reason):
            out.append("%s ends with verdict %s/%s where the instrument now returns %s/%s"
                       % (EVAL_LOG, r.get("status"), r.get("code"), verdict, reason))
    return out


ACCEPTANCE = os.path.join(ROOT, "acceptance.py")
REPORT = os.path.join(ROOT, "acceptance_report.json")
REPORT_OVERRIDE = None
ADD_MIN_WORDS = 8


def bench_stations():
    """The station names this bench actually runs, read from the file that runs them."""
    try:
        with open(ACCEPTANCE, encoding="utf-8") as f:
            src = f.read()
    except OSError:
        return {}
    return {m.group(1): m.group(2)
            for m in re.finditer(r'station\("([^"]+)",\s*(s_\w+)\)', src)}


def station_results(path=None):
    """What each station returned in the run this table is checked against.

    The default is the report on disk. A battery that is still running can hand in its own results
    so that a row does not have to wait a whole run to find out that the station it names just
    passed -- and, more importantly, so that a station failing later in the same run cannot be
    hidden behind a green report from yesterday.
    """
    try:
        with open(path or REPORT, encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return {}
    return {s.get("station"): s.get("ok") for s in d.get("stations", [])}


def add_problems(doc):
    """What a peer has that we do not is one column; what we run that it does not is the other.

    Without the second column the table can only be a list of our shortcomings, or worse, a
    page where "we do that too" is prose. So the claim is a station: a check this bench really
    runs, passing in the last recorded run, reachable by a command in this tree. If the station
    does not exist, or is not passing, the row may not keep the claim -- because a claim of
    being better that cannot be run is the one thing this page exists to avoid.
    """
    out = []
    have = bench_stations()
    seen = station_results(REPORT_OVERRIDE)
    for r in doc.get("rows", []):
        if r.get("layer") != "peer":
            continue
        who = r.get("id") or "unnamed"
        add = r.get("what_we_add")
        if add is None:
            out.append("%s: is a peer, says what it has that we lack, and does not say what this "
                       "bench runs that it does not" % who)
            continue
        if not isinstance(add, dict):
            out.append("%s: what_we_add is not an object with a station, a command and a sentence" % who)
            continue
        station = str(add.get("station") or "").strip()
        command = str(add.get("command") or "").strip()
        what = str(add.get("what") or "").strip()
        if not station:
            out.append("%s: names no station for what we add" % who)
        elif station not in have:
            out.append("%s: names the station %r, which this bench does not run" % (who, station))
        elif seen.get(station) is not True:
            out.append("%s: rests on the station %r, which is not passing in the last run (%r)"
                       % (who, station, seen.get(station)))
        if not command:
            out.append("%s: gives no command a reader could run" % who)
        else:
            parts = command.split()
            target = next((p for p in parts if p.endswith(".py")), "")
            if not target or not os.path.exists(os.path.join(ROOT, target)):
                out.append("%s: its command points at no script in this tree (%r)" % (who, command))
        if len(what.split()) < ADD_MIN_WORDS:
            out.append("%s: what_we_add is too short to say what the station proves" % who)
        blob = json.dumps(add, ensure_ascii=False).lower()
        for b in BANNED:
            if b.lower() in blob:
                out.append("%s: what_we_add uses the word %r, which this page refuses"
                           % (who, b))
    return out


def problems(doc=None):
    doc = load_rows() if doc is None else doc
    vocab = doc["vocabulary"]
    known = findings()
    lines = page_lines()
    out = []
    out.extend(crosswalk_problems(doc))
    out.extend(add_problems(doc))
    out.extend(action_log_problems())
    out.extend(evaluation_log_problems())
    rows = doc["rows"]
    ids = [r["id"] for r in rows]
    if len(set(ids)) != len(ids):
        out.append("two rows share an id")
    for layer in LAYERS:
        if not any(r.get("layer") == layer for r in rows):
            out.append("no row is in the %s layer, so the table is silent about it" % layer)
    for _k in sorted(CLOSES):
        if not any(str(r.get("unsupported_aspect") or "") == _k for r in rows):
            out.append("states a closure for the gap %r, which no row names, so the list of "
                       "closures has drifted from the table" % _k)
    for r in rows:
        o = r.get("closes_observed")
        if o is None:
            continue
        who = r.get("id") or "unnamed"
        if not isinstance(o, dict):
            out.append("%s: records a closure that is not an object with a date, an artefact and "
                       "where it is" % who)
            continue
        d_ = str(o.get("date") or "")
        a_ = str(o.get("artefact") or "")
        w_ = str(o.get("where") or "")
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", d_):
            out.append("%s: says a gap closed without a date, so nobody can tell when it was seen" % who)
        if not a_:
            out.append("%s: says a gap closed without naming the artefact that closed it" % who)
        elif not (a_.startswith("https://") or os.path.exists(os.path.join(ROOT, a_))):
            out.append("%s: names %r as the artefact that closed its gap, and that is neither a "
                       "file in this repository nor an https address" % (who, a_))
        if not w_.strip():
            out.append("%s: says a gap closed without saying where to look" % who)
        if str(r.get("unsupported_aspect") or "") in CLOSES and not o.get("replaces"):
            out.append("%s: records a closure of the very gap it still names, so the row says both "
                       "that the gap is open and that it has closed" % who)
    for _k, (_when, _who) in CLOSES.items():
        if _who not in CLOSER_ORDER:
            out.append("the closure for %r names %r as the party, outside the closed list"
                       % (_k, _who))
    for r in rows:
        who = r.get("id") or "unnamed"
        _gap = str(r.get("unsupported_aspect") or "")
        if _gap and _gap not in CLOSES:
            out.append("%s: names the gap %r and no event that would close it, so the row cannot "
                       "say what it is waiting for" % (who, _gap))
        _v = quote_edges({"rows": [r]}).get(who)
        _got, _why = kind_should_be(r, _v)
        if _got is not None and r.get("quote_kind") != _got:
            out.append("%s: is marked %r while the text is %r - %s"
                       % (who, r.get("quote_kind"), _got, _why))
        reason = r.get("unmeasured_reason")
        if reason:
            if reason not in UNMEASURED:
                out.append("%s: says it was not measured today for reason %r, outside the closed "
                           "list" % (who, reason))
            elif not str((r.get("last_good") or {}).get("date") or "").strip():
                out.append("%s: could not be measured today and carries no earlier reading, so every "
                           "'found' flag on it is a claim nobody took" % who)
            elif not str(r.get("read_date") or "").strip():
                out.append("%s: carries no date for the reading it falls back on" % who)
        r = _effective(r)
        for k in ("work", "url", "label", "read_date", "verified_by", "what_they_specify",
                  "what_we_lack", "layer"):
            if not str(r.get(k) or "").strip():
                out.append("%s: missing %s" % (who, k))
        if r.get("layer") not in LAYERS:
            out.append("%s: layer %r is not one of %s" % (who, r.get("layer"), ", ".join(LAYERS)))
        lack = str(r.get("what_we_lack") or "").strip().lower()
        if lack in REFUSED_LACKS:
            out.append("%s: says it lacks nothing, which is the one thing a row may not say" % who)
        elif lack and len(lack) < 12:
            out.append("%s: what_we_lack is too short to name an artifact" % who)
        if r.get("reachable") is not True:
            out.append("%s: not measured reachable (run --probe)" % who)
        if not str(r.get("anchor") or "").strip():
            out.append("%s: names no anchor phrase, so nothing on the cited page is checked" % who)
        elif r.get("anchor_found") is not True:
            out.append("%s: its anchor %r does not appear on the page it cites"
                       % (who, r.get("anchor")))
        q = str(r.get("quote") or "")
        if len(q) < 80:
            out.append("%s: carries no 80-character run of the page's own text" % who)
        elif r.get("quote_found") is not True:
            out.append("%s: its quoted run cannot be found verbatim on the page it cites" % who)
        elif r.get("quote_word_bounded") is not True:
            out.append("%s: its quoted run is cut mid-word, so it is not a quotation anyone could check"
                       % who)
        if q and r.get("quote_found") is True:
            if r.get("quote_verbatim") is True:
                pass
            elif r.get("quote_spans_wrap") is True:
                pass  # the page-line rule below is where the notice is required
            else:
                out.append("%s: its quote is neither verbatim on the page nor recorded as spanning a "
                           "wrap (re-run --probe)" % who)
        kind = r.get("quote_kind")
        if kind not in ("sentence", "run"):
            out.append("%s: does not say whether its quote is a whole sentence or a run of one"
                       % who)
        elif kind == "sentence":
            if q and (q[-1] not in ".?!" or q[0].islower()):
                out.append("%s: calls its quote a sentence, but it does not end at a stop after a "
                           "capital" % who)
            if q and r.get("quote_sentence_start") is not True:
                out.append("%s: calls its quote a sentence, but the page opens it after something other "
                           "than a stop - see quote_opens_after" % who)
        if r.get("quote") and not str(r.get("quote_opens_after") or "").strip():
            out.append("%s: does not record what the page prints immediately before its quote, so "
                       "whether the quote opens a sentence cannot be checked" % who)
        alt = str(r.get("quote_alternative") or "").strip()
        if r.get("quote"):
            if len(alt) < 40:
                out.append("%s: names no second sentence from the same page, so nobody can see what it "
                           "passed over" % who)
            elif r.get("quote_alternative_found") is not True:
                out.append("%s: its passed-over sentence is not on the page it cites" % who)
            elif r.get("quote_alternative_word_bounded") is not True:
                out.append("%s: its passed-over sentence is cut mid-word" % who)
            elif alt in str(r.get("quote") or ""):
                out.append("%s: its passed-over sentence sits inside the quote it chose" % who)
            defect = r.get("quote_alternative_defect") or {}
            if not isinstance(defect, dict) or defect.get("code") not in DEFECT_CODES:
                out.append("%s: does not name, from the closed list, what is wrong with the sentence it "
                           "passed over" % who)
            else:
                why = defect_holds(r, alt, defect)
                if why:
                    out.append("%s: says the passed-over sentence is %s, but %s"
                               % (who, defect["code"], why))
            choice = str(r.get("quote_choice") or "").strip()
            if len(choice) < 60:
                out.append("%s: does not say why this sentence and not the other one, in 60 characters "
                           "or more" % who)
            aspect = str(r.get("unsupported_aspect") or "")
            lack = str(r["what_we_lack"]).lower()
            if aspect not in ASPECTS:
                out.append("%s: does not name, from the closed list, what its quote cannot be used to "
                           "support" % who)
            elif not any(w in lack for w in ASPECTS[aspect]):
                out.append("%s: calls its gap %r, but the row's what_we_lack never says %s"
                           % (who, aspect, " or ".join(repr(w) for w in ASPECTS[aspect])))
            else:
                link = str(r.get("gap_link") or "").strip()
                q = str(r.get("quote") or "")
                if len(link) < 12:
                    out.append("%s: names no phrase from its own quote that speaks to that gap" % who)
                elif link not in q:
                    out.append("%s: its gap phrase is not inside the quote it chose" % who)
                elif link == q:
                    out.append("%s: its gap phrase is the whole quote, so nothing is pointed at" % who)
                elif not inside_words(q, link):
                    out.append("%s: its gap phrase starts or ends mid-word inside the quote" % who)
                if quote_mentions_gap(r) and not any(
                        outside_brackets(link, w) for w in ASPECTS[aspect]):
                    out.append("%s: its gap phrase sits inside the quote yet never says the gap word "
                               "itself - that points at a neighbourhood, not at the gap" % who)
                if not quote_mentions_gap(r):
                    if r.get("gap_word_count") is None or r.get("gap_quotable_count") is None:
                        out.append("%s: its quote does not name its gap, and the page was never counted, "
                                   "so the abstention is unmeasured (run --probe)" % who)
                    elif r["gap_word_count"] > 0 and r["gap_quotable_count"] > 0:
                        reason = str(r.get("abstention_reason") or "")
                        samples = r.get("gap_quotable_samples") or []
                        if reason not in ABSTENTION_CODES:
                            out.append("%s: its quote does not name its gap, and the page offers %d "
                                       "whole sentence(s) that use the word, yet the row never says, "
                                       "from the closed list, why none of them is about the gap"
                                       % (who, r["gap_quotable_count"]))
                        elif len(samples) < min(3, r["gap_quotable_count"]):
                            out.append("%s: says why it abstains, but the page's own sentences were "
                                       "never captured beside it (run --probe)" % who)
                        else:
                            words = ASPECTS[aspect]
                            miss = [s for s in samples
                                    if not any(outside_brackets(s, w) for w in words)]
                            if miss:
                                out.append("%s: a verbatim sample beside its abstention does not use "
                                           "its gap word, so it is not the sentence being declined"
                                           % who)
        sup = str(r.get("quote_supports") or "").strip()
        if not sup:
            out.append("%s: does not say which half of the row its quote supports, so the quote is "
                       "doing a claim's work" % who)
        elif len(sup) < 40:
            out.append("%s: quote_supports is too short to say what the quote does not cover" % who)
        elif "not" not in sup.lower():
            out.append("%s: quote_supports never says what the quote does not cover" % who)
        elif any(v in sup.lower() for v in VAGUE):
            out.append("%s: quote_supports claims the quote carries the whole row" % who)
        if r.get("label") not in vocab:
            out.append("%s: label %r is not in the vocabulary" % (who, r.get("label")))
        if r.get("verified_by") != "us":
            out.append("%s: verified_by is %r, and nobody but us has read these works"
                       % (who, r.get("verified_by")))
        hit = [l for l in lines if r.get("url") and r["url"] in l]
        if not hit:
            out.append("%s: its URL does not appear on the page" % who)
        elif len(hit) > 1:
            out.append("%s: its URL appears on %d page lines" % (who, len(hit)))
        elif r.get("read_date") and r["read_date"] not in hit[0]:
            out.append("%s: the page line does not carry the read date %s" % (who, r.get("read_date")))
        if r.get("unmeasured_reason") and hit and NOT_TODAY not in hit[0]:
            out.append("%s: its page line does not say it was not measured today, so an old reading "
                       "would read as a fresh one" % who)
        if wrap_parts(r) and hit:
            missing = [p for p in wrap_parts(r) if p not in hit[0]]
            if WRAP_NOTICE not in hit[0] or missing:
                out.append("%s: %s only present on the page after its line breaks are collapsed, and the "
                           "page line does not say which (%s)"
                           % (who, ", ".join(wrap_parts(r)) if wrap_parts(r) else "a quotation",
                              "missing: " + ", ".join(missing) if missing else "no notice"))
        if r.get("body_moved"):
            dc = r.get("dynamic_check") or {}
            if dc.get("same_seconds_apart") is None:
                out.append("%s: says its page changed without a second read to show the change "
                           "persists, so a build counter and an edit look alike" % who)
            elif r.get("page_is_dynamic") is True and dc.get("same_seconds_apart") is not False:
                out.append("%s: calls its page generated while its own two reads found the same "
                           "bytes" % who)
            if r.get("quote_flaps") and hit and FLAP_NOTICE not in hit[0]:
                out.append("%s: its quotation came and went between two reads and the page line does "
                           "not say so" % who)
            if dc.get("wait_seconds") != DYNAMIC_WAIT:
                out.append("%s: does not record how long the second read waited, so nobody can tell "
                           "a stable page from a slow one" % who)
            if hit and r.get("page_is_dynamic") is True and DYN_NOTICE not in hit[0]:
                out.append("%s: its page differs from itself between two reads and the page line does "
                           "not say so" % who)
            if hit and r.get("page_is_dynamic") is False and STABLE_NOTICE not in hit[0]:
                out.append("%s: claims a lasting change to its page without the page line saying a "
                           "second read found the same bytes" % who)
        if r.get("context_moved") and hit:
            if CTX_NOTICE not in hit[0]:
                out.append("%s: the words around its quotation were rewritten and the page line does "
                           "not say so, so the sentence reads as standing where we left it" % who)
        cc = r.get("context_change") or {}
        if r.get("context_moved") and not (
                isinstance(cc.get("removed"), str) and isinstance(cc.get("added"), str)
                and isinstance(cc.get("chars_removed"), int)
                and isinstance(cc.get("chars_added"), int)
                and (cc["chars_removed"] or cc["chars_added"])):
            out.append("%s: says the words around its quotation were rewritten without saying what "
                       "was removed or what replaced it" % who)
        if (r.get("context_moved") and isinstance(cc.get("chars_removed"), int)
                and cc["chars_removed"] > 0 and not cc.get("sentences_removed")):
            out.append("%s: says words were removed from around its quotation without naming a "
                       "sentence that went, so a deleted qualification reads as a shorter "
                       "paragraph" % who)
        if r.get("context_moved") and not re.match(
                r"^[0-9a-f]{16}$", str(r.get("quote_context_sha256") or "")):
            out.append("%s: says its surroundings moved without a fingerprint of those surroundings"
                       % who)
        ct = r.get("context_truncated")
        if (r.get("quote_context_text") and isinstance(ct, dict) and not ct.get("left")
                and not ct.get("right")
                and len(r["quote_context_text"]) < 2 * CONTEXT_CHARS - 1):
            out.append("%s: its recorded window is shorter than the width the table states and the "
                       "row says no page edge cut it, so a missing edge reads as a full window" % who)
        if r.get("body_moved") and hit:
            if BODY_NOTICE not in hit[0]:
                out.append("%s: its page changed since the last reading and the page line does not "
                           "say so, so a rewritten page reads as an unchanged one" % who)
        if r.get("body_sha256") and not re.match(r"^[0-9a-f]{16}$", str(r.get("body_sha256"))):
            out.append("%s: its body fingerprint is not 16 hex digits, so two readings cannot be "
                       "compared" % who)
        if q and r.get("quote_found") is True and not r.get("quote_verbatim") and not r.get(
                "quote_spans_wrap"):
            out.append("%s: its quote is neither verbatim on the page nor recorded as needing a wrap "
                       "collapsed (re-run --probe)" % who)
        via = r.get("measured_via")
        if via and r.get("url") and via != r["url"]:
            host = _host(via)
            if r.get("url_mirror") != via:
                out.append("%s: says it was measured at %r, which is neither the cited url nor the "
                           "mirror it declares" % (who, via))
            elif hit and ("via " + host) not in hit[0]:
                out.append("%s: was measured through %s rather than the url it cites, and the page "
                           "line does not say so" % (who, host))
        if r.get("url_mirror") and r.get("measured_via") == r.get("url"):
            # a declared alternate route that the primary made unnecessary is not an error, but the
            # row must still account for it: it is a url this repository would read instead
            if not str(r.get("url_mirror")).startswith("https://"):
                out.append("%s: its declared mirror is not an https url" % who)
        if r.get("what_we_lack") and hit and "lack" not in hit[0].lower():
            out.append("%s: the page line does not show what we lack" % who)
        for f, lab in (r.get("maps") or {}).items():
            if f not in known:
                out.append("%s: maps names %r, which is not a finding of chain_check.py" % (who, f))
            if lab not in vocab:
                out.append("%s: maps %s to %r, outside the vocabulary" % (who, f, lab))
    try:
        hist = [json.loads(l) for l in open(HISTORY, encoding="utf-8") if l.strip()]
    except OSError:
        hist = []
        out.append("no probe history, so nobody can say when these readings were taken or whether "
                   "any of them moved")
    if hist:
        last = hist[-1]
        bad = chain_problem(hist)
        if bad:
            out.append(bad)
        if last.get("rows") != len(rows):
            out.append("the last probe in the history covered %s rows, and this table has %d"
                       % (last.get("rows"), len(rows)))
        elif last.get("digest") != reading_digest(rows):
            out.append("this table's readings disagree with the last recorded probe (%s), so a row "
                       "moved without a probe or a probe was never recorded"
                       % last.get("digest"))
        elif last.get("readings_schema") and (last.get("moved_since_previous") or ()):
            out.append("the last history line says its readings cannot be compared with the one before "
                       "and still names rows that moved")
        elif digest_rule(hist[-2], last):
            out.extend(digest_rule(hist[-2], last))
        elif (last.get("ctx_sha") or {}) and contexts_rewritten(last, rows) != sorted(
                r["id"] for r in rows if r.get("context_moved")):
            moved_ctx = contexts_rewritten(last, rows)
            marked_ctx = sorted(r["id"] for r in rows if r.get("context_moved"))
            if not moved_ctx:
                out.append("the words around %s differ from the recorded ones, though no row marks its "
                           "surroundings as moved" % ", ".join(marked_ctx) or "(no row)")
            else:
                out.append("the words around the quotation moved in %s, but the rows do not say so"
                           % ", ".join(moved_ctx))
        elif (last.get("ctx_sentences") or {}) and sentences_gone_unmarked(last, rows):
            out.append("a sentence the last line recorded around %s is not on the page now, though no "
                       "row marks its surroundings as moved"
                       % ", ".join(sentences_gone_unmarked(last, rows)))
        elif (last.get("alt_sha") or {}) and last["alt_sha"] != alt_shas(rows):
            out.append("the last history line carries a different passed-over sentence for %s, so the "
                       "page cites words the probe never recorded"
                       % ", ".join(sorted(k for k, v in alt_shas(rows).items()
                                          if (last.get("alt_sha") or {}).get(k, "absent") != v)))
        elif (last.get("quote_sha") or {}) and last["quote_sha"] != quote_shas(rows):
            drifted = sorted(k for k, v in quote_shas(rows).items()
                             if (last.get("quote_sha") or {}).get(k, "absent") != v)
            out.append("the last history line carries a different sentence for %s, so the quote on "
                       "the page is not the one the probe recorded" % ", ".join(drifted))
        elif any(r.get("read_date") != last.get("date")
                 for r in rows if r["id"] in (last.get("quotes_reworded") or ())):
            out.append("the last history line says a quotation was reworded, but that row was not read "
                       "on the day the line was written")
        elif sorted(last.get("rows_added") or ()) != sorted(
                set(r["id"] for r in rows)
                - set(d[0] for d in (hist[-2].get("readings") or []))):
            out.append("the last history line names rows as added that do not match the rows this "
                       "table has")
        elif sorted(last.get("bodies_moved") or ()) != sorted(
                r["id"] for r in rows if r.get("body_moved")):
            out.append("the last probe recorded %d changed pages and this table marks %d"
                       % (len(last.get("bodies_moved") or ()),
                          sum(1 for r in rows if r.get("body_moved"))))
    note = history_note()
    if note:
        page = ""
        try:
            page = open(PAGE, encoding="utf-8").read()
        except OSError:
            page = ""
        if page and note not in page:
            out.append("the page does not say how many history lines predate the present field list, "
                       "so a reader cannot tell how far back the digest rule reaches")
    page_text = ""
    try:
        page_text = open(PAGE, encoding="utf-8").read()
    except OSError:
        page_text = ""
    if page_text:
        for line in not_mentioning_block(doc):
            if line not in page_text:
                out.append("the English page names a row whose quotation misses its gap but does not "
                           "show what that sentence says: %s" % line[:80])
        if revision_note() not in page_text:
            out.append("the English page does not say which rows had their quoted sentence changed, so "
                       "a reworded quotation on the page is invisible to a reader")
        line = not_mentioning_line(doc)
        if line not in page_text:
            out.append("the English page does not name the rows whose quotation misses its gap, so "
                       "the count above is not inspectable: %s" % line[:80])
        missing = [ln for ln in glossary_lines(doc) if ln not in page_text]
        if missing:
            out.append("the abbreviation table on the page disagrees with the quotations it "
                       "(first missing: %s), so a name inside our quotation is not the one we "
                       "listed" % missing[0][:80])
        if join_note(doc) not in page_text:
            out.append("the page does not judge the seams where a cut quotation was rejoined")
        if halves_note(doc) not in page_text:
            out.append("the page does not print the halves of a quotation a heading cuts")
        if heading_note(doc) not in page_text:
            out.append("the page does not print what stood between the halves of a cut quotation")
        if kind_note(doc) not in page_text:
            out.append("the page does not say which tag closed the block a quotation crosses")
        if stitch_note(doc) not in page_text:
            out.append("the page does not say whether the quoted sentence crosses a block boundary")
        if closes_note(doc) not in page_text:
            out.append("the page does not say what would close each gap, or who would have to "
                       "bring it")
        if quote_length_note(doc) not in page_text:
            out.append("the page does not say how long its quotations are")
        if edge_note(doc) not in page_text:
            out.append("the page does not say where its quotations begin and end")
        if pin_note(doc) not in page_text:
            out.append("the page does not say whether its citations name a version")
        if place_note(doc) not in page_text:
            out.append("the page does not say whether a citation points at a place")
        if schema_note(doc) not in page_text:
            out.append("the page does not say what a row can and cannot record")
        for _r in doc["rows"]:
            _k = str(_r.get("unsupported_aspect") or "")
            if _k in CLOSES and ("what would close this gap: %s" % CLOSES[_k][0]) not in page_text:
                out.append("%s: the page prints no closure line for its gap, so the row names a "
                           "gap without saying what would end it" % _r.get("id"))
        if label_evidence_note(doc) not in page_text:
            out.append("the page does not compare its labels with any measured number")
        if label_note(doc) not in page_text:
            out.append("the page does not count its own labels")
        if map_coverage_note(doc) not in page_text:
            out.append("the page does not say how many rows carry a mapping")
        if backing_note(doc) not in page_text:
            out.append("the page does not say who stands behind each row")
        if row_sites_note(doc) not in page_text:
            out.append("the page does not say how many sites the rows come from")
        if limits_agree_note(doc) not in page_text:
            out.append("the page does not say whether the two languages print the same numbers")
        if limits_block(doc) not in page_text:
            out.append("the page does not collect what it cannot say in one place")
        if aspect_note(doc) not in page_text:
            out.append("the page does not say how many rows each gap kind rests on")
        if depth_note(doc) not in page_text:
            out.append("the page does not say how many times each row has been read")
        if thin_note(doc) not in page_text:
            out.append("the page does not say which rows come from a page with almost no markup blocks")
        if partial_note(doc) not in page_text:
            out.append("the page does not say whether its windows begin inside a block")
        if block_note(doc) not in page_text:
            out.append("the page does not say how many paragraph breaks its windows span")
        if window_note(doc) not in page_text:
            out.append("the page does not say how many windows were cut short by a page edge")
        if glossary_note(doc) not in page_text:
            out.append("the page does not say how many of the quoted abbreviations it can spell out")
        missing = [ln for ln in summary_lines(doc) if ln not in page_text]
        if missing:
            out.append("the summary block on the page disagrees with rows.json (%d line(s) missing, "
                       "first: %s), so a figure there is not the one the data gives"
                       % (len(missing), missing[0][:80]))
    bad = append_only_problem()
    if bad:
        out.append(bad)
    text = json.dumps(our_claims_only(doc), ensure_ascii=False).lower()
    for b in BANNED:
        if b.lower() in text:
            out.append("contains %r, which this repository refuses to claim" % b)
    try:
        zh = open(ZH_PAGE, encoding="utf-8").read()
    except OSError:
        zh = ""
    if ZH_BEGIN not in zh or ZH_END not in zh:
        out.append("the Chinese page carries no machine-checked quote table, so its quotes are "
                   "unaccounted for")
    else:
        for line in not_mentioning_block_zh(doc):
            if line not in zh:
                out.append("the Chinese page names a row whose quotation misses its gap but does not "
                           "show what that sentence says")
        if revision_note_zh() not in zh:
            out.append("the Chinese page does not say which rows had their quoted sentence changed")
        missing = [ln for ln in glossary_lines_zh(doc) if ln not in zh]
        if missing:
            out.append("the Chinese abbreviation table disagrees with the quotations it lists (first "
                       "missing: %s)" % missing[0][:80])
        if join_note_zh(doc) not in zh:
            out.append("the Chinese page does not judge the seams")
        if halves_note_zh(doc) not in zh:
            out.append("the Chinese page does not print the halves")
        if heading_note_zh(doc) not in zh:
            out.append("the Chinese page does not print what stood between the halves")
        if kind_note_zh(doc) not in zh:
            out.append("the Chinese page does not say which tag closed the block a quotation crosses")
        if stitch_note_zh(doc) not in zh:
            out.append("the Chinese page does not say whether a quoted sentence crosses a block")
        if quote_length_note_zh(doc) not in zh:
            out.append("the Chinese page does not say how long its quotations are")
        if edge_note_zh(doc) not in zh:
            out.append("the Chinese page does not say where its quotations begin and end")
        if closes_note_zh(doc) not in zh:
            out.append("the Chinese page does not say what would close each gap")
        if pin_note_zh(doc) not in zh:
            out.append("the Chinese page does not say whether its citations name a version")
        if place_note_zh(doc) not in zh:
            out.append("the Chinese page does not say whether a citation points at a place")
        if schema_note_zh(doc) not in zh:
            out.append("the Chinese page does not say what a row can and cannot record")
        if label_evidence_note_zh(doc) not in zh:
            out.append("the Chinese page does not compare its labels with any measured number")
        if label_note_zh(doc) not in zh:
            out.append("the Chinese page does not count its own labels")
        if map_coverage_note_zh(doc) not in zh:
            out.append("the Chinese page does not say how many rows carry a mapping")
        if backing_note_zh(doc) not in zh:
            out.append("the Chinese page does not say who stands behind each row")
        if row_sites_note_zh(doc) not in zh:
            out.append("the Chinese page does not say how many sites the rows come from")
        if limits_agree_note_zh(doc) not in zh:
            out.append("the Chinese page does not compare its numbers with the English one")
        if limits_block_zh(doc) not in zh:
            out.append("the Chinese page does not collect what it cannot say")
        if aspect_note_zh(doc) not in zh:
            out.append("the Chinese page does not say how many rows each gap kind rests on")
        if depth_note_zh(doc) not in zh:
            out.append("the Chinese page does not say how many times each row has been read")
        if thin_note_zh(doc) not in zh:
            out.append("the Chinese page does not say which rows rest on almost no markup blocks")
        if partial_note_zh(doc) not in zh:
            out.append("the Chinese page does not say whether its windows begin inside a block")
        if block_note_zh(doc) not in zh:
            out.append("the Chinese page does not say how many paragraph breaks its windows span")
        if window_note_zh(doc) not in zh:
            out.append("the Chinese page does not say how many windows were cut short by a page edge")
        if glossary_note_zh(doc) not in zh:
            out.append("the Chinese page does not say how many of the quoted abbreviations it can "
                       "spell out")
        if sentences_note_zh() not in zh:
            out.append("the Chinese page does not say whether a sentence left the words around a "
                       "quotation")
        diff = pages_name_the_same_sentences(page_text, zh)
        if diff:
            out.append("the two pages do not name the same departed sentences (%d differ, first: %s), "
                       "so a sentence named on one page is not the sentence a reader of the other "
                       "reads" % (len(diff), diff[0][:80]))
        if not_mentioning_line_zh(doc) not in zh:
            out.append("the Chinese page does not name the rows whose quotation misses its gap, so "
                       "its count above is not inspectable")
        have = zh[zh.index(ZH_BEGIN):zh.index(ZH_END) + len(ZH_END)]
        if have != zh_block(doc):
            out.append("the Chinese page's quote table no longer matches rows.json, so the two "
                       "pages quote different things (run --render-zh)")
    return out


def _bounded(body, at, n):
    """A quotation starts and ends where words do: whitespace either side, or the page edge."""
    before_ok = at == 0 or body[at - 1].isspace()
    after = at + n
    after_ok = after >= len(body) or body[after].isspace() or body[after] in ".?!,;:)]"
    return before_ok and after_ok


def _sentence_start(body, at):
    """A sentence begins at the page edge, or after a stop and its whitespace."""
    i = at - 1
    while i >= 0 and body[i].isspace():
        i -= 1
    return i < 0 or body[i] in ".?!\u00b6"


CODE_NOISE = ("`", "{", "}", "=>", "_jsx", "document.", "window.", "const ", "function(")
SITE_CHROME = ("navigation", "docs", "playground", "install", "settings", "blog", "pricing",
               "sign up", "log in", "adopters", "reporting")


ABSTENTION_CODES = ("word_incidental", "different_subject", "no_consequence")


def quotable_samples(body, words, limit=3):
    """The whole sentences on this page that name the capability, in page order, capped at `limit`.

    A sentence with code syntax in it is not a sentence a reader can quote, and neither is a run of
    the site's own menu: page markup, viewer scripts and navigation are not offers."""
    out = []
    for m in re.finditer(r"[.?!]\s", body):
        start = m.end()
        nxt = re.search(r"[.?!]($|\s)", body[start:])
        if not nxt:
            continue
        end = start + nxt.start() + 1
        seg = body[start:end].strip()
        at = body.find(seg, start)
        if len(seg) < 80 or at < 0:
            continue
        if not _sentence_start(body, at) or not _bounded(body, at, len(seg)):
            continue
        if any(c in seg for c in CODE_NOISE):
            continue
        hits = sum(1 for c in SITE_CHROME if c in seg.lower())
        if hits >= 3:
            continue
        # A sentence we would not be allowed to quote is not offered here either: these
        # samples are copied into rows.json, and the word scan reads the whole file.
        if any(b in seg.lower() for b in BANNED):
            continue
        if any(outside_brackets(seg, w) for w in words):
            out.append(seg)
            if len(out) >= limit:
                break
    return out


def count_quotable(body, words):
    """How many whole sentences on this page name the capability and open after a stop."""
    return len(quotable_samples(body, words, limit=10 ** 6))


def api_payload(raw):
    """A github contents-api reply is a JSON envelope whose text sits in a base64 field.

    Read as a page, that envelope is not the page: the words are there in base64, no sentence can
    be found in it, and every row measured that way reads as if its quotation had been deleted.
    Decoding it is what makes the mirror and the raw route the same reading of the same page.
    """
    head = raw.lstrip()[:1]
    if head != "{":
        return None
    try:
        obj = json.loads(raw)
    except ValueError:
        return None
    if not isinstance(obj, dict) or obj.get("encoding") != "base64":
        return None
    if not isinstance(obj.get("content"), str):
        return None
    try:
        return base64.b64decode(obj["content"]).decode("utf-8", "replace")
    except (ValueError, TypeError):
        return None


def fetch_once(url, timeout=60):
    """One GET, decoded to text. A slow CDN is not evidence that a page is gone, so the
    caller retries once before recording a failure.

    Returns the status, the page as a reader sees it, and the bytes as the server sent them. The
    second is what quotations are matched against; the third is what decides whether a quotation
    needed its line breaks ironed out first.
    """
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 orb-probe"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", "replace")
        text = api_payload(raw)
        if text is not None:
            return resp.status, page_text(text), text, "api-json"
        return resp.status, page_text(raw), raw, "raw"


def squash(text):
    """A page wraps its lines where its editor did. A quotation assembled across a wrap is still the
    page's own words, but it is not found verbatim, and the two cases must not look alike."""
    return re.sub(r"\s+", " ", text)


def find_run(body, phrase):
    """Where a phrase sits in the body: verbatim, or only after collapsing line wraps.

    Returns (start, end, verbatim). (-1, -1, False) when it is not there at all. The offsets are
    into the unsquashed body, so the surrounding-text and word-boundary helpers still see the real
    page. A wrapped match is a real quotation of the page's words, but it is not the same reading
    as a verbatim one, and the row has to say which it got.
    """
    if not phrase:
        return -1, -1, False
    at = body.find(phrase)
    if at >= 0:
        return at, at + len(phrase), True
    flat = squash(body)
    hit = flat.find(squash(phrase))
    if hit < 0:
        return -1, -1, False
    want = len(squash(phrase))
    # map the squashed span back onto real offsets
    def real(pos):
        seen = 0
        i = 0
        while i < len(body) and seen < pos:
            if body[i].isspace():
                while i < len(body) and body[i].isspace():
                    i += 1
                seen += 1
            else:
                i += 1
                seen += 1
        return min(i, len(body))
    start = real(hit)
    end = real(hit + want)
    while end > start and body[end - 1].isspace():
        end -= 1
    return start, end, False


def read_page(r, body, raw, route="raw"):
    """Everything one fetched body says about one row, written into the row.

    Kept apart from the fetching so that a second fetch is read by the same code as the first: a
    re-read that used a different reading would not be a re-read.
    """
    a_at, _, _ = find_run(body.lower(), (r.get("anchor") or "").lower())
    r["anchor_found"] = a_at >= 0
    r["anchor_verbatim"] = bool(r.get("anchor")) and str(r.get("anchor")) in raw
    r["anchor_spans_wrap"] = (a_at >= 0 and r.get("anchor") and not r["anchor_verbatim"])
    q = str(r.get("quote") or "")
    at, qend, verbatim = find_run(body, q)
    r["quote_found"] = at >= 0
    # the page's own bytes, tags and all: a quote that is only there after the reader's whitespace
    # is collapsed has had its line breaks ironed out for it
    r["quote_verbatim"] = bool(q) and q in raw
    r["quote_spans_wrap"] = bool(r["quote_verbatim"]) is False and bool(q) and at >= 0
    r["quote_word_bounded"] = bool(q) and at >= 0 and _bounded(body, at, qend - at)
    r["quote_sentence_start"] = bool(q) and at >= 0 and _sentence_start(body, at)
    r["quote_opens_after"] = ("(page start)" if at == 0 else
                              body[max(0, at - 16):at].strip()) if at >= 0 else ""
    alt = str(r.get("quote_alternative") or "")
    aat, aend, _ = find_run(body, alt)
    r["quote_alternative_found"] = aat >= 0
    r["quote_alternative_verbatim"] = bool(alt) and alt in raw
    r["quote_alternative_spans_wrap"] = (aat >= 0 and bool(alt) and
                                         not r["quote_alternative_verbatim"])
    r["quote_alternative_word_bounded"] = (bool(alt) and aat >= 0 and
                                           _bounded(body, aat, aend - aat))
    # What we quote is one sentence, and a page can be rewritten around it. Without a fingerprint
    # of the body, a page that changed but kept our sentence reads as "unchanged" -- the table would
    # be measuring itself and calling it the other work.
    r["body_sha256"] = hashlib.sha256(body.encode("utf-8", "replace")).hexdigest()[:16]
    r["body_chars"] = len(body)
    # A fingerprint means nothing across routes: the raw file and the api envelope are the same page
    # read two ways, and comparing them reports a change that happened in our reader, not on their
    # page. Only a reading taken the same way as the last one is allowed to say "moved".
    r["body_route"] = route
    # A whole-page fingerprint can only say "something moved". The sentence we quote is the claim we
    # make, so what matters is whether the page rewrote the words immediately around it: the same
    # claim standing in a rewritten paragraph is a different claim about the same words.
    if at >= 0 and q:
        near = squash(body[max(0, at - CONTEXT_CHARS):qend + CONTEXT_CHARS])
        r["quote_context_sha256"] = hashlib.sha256(
            near.encode("utf-8", "replace")).hexdigest()[:16]
        r["quote_context_chars"] = len(near)
        r["quote_context_text"] = near
        # "300 characters either side" is only true when the page has 300 characters there. At the
        # top of a page it does not, and a row that silently records 240 is a row whose window is not
        # the one the rest of the table states.
        bt, kinds, blocks = block_read(raw)
        r["page_blocks"] = len(blocks)
        bat, bend, _ = find_run(bt, q)
        r["block_quote_found"] = bat >= 0
        r["context_paragraph_breaks"] = (
            paragraph_breaks(bt[max(0, bat - CONTEXT_CHARS):bend + CONTEXT_CHARS])
            if bat >= 0 else None)
        # A sentence is quoted as one sentence. If the page's own block boundary falls inside it, the
        # words are still theirs, but the sentence as one sentence is our join, and the row has to say
        # so rather than let the table imply the page wrote it whole.
        r["quote_block_breaks"] = paragraph_breaks(bt[bat:bend]) if bat >= 0 else None
        r["quote_block_kinds"] = sorted(block_kinds(bt, kinds, bat, bend)) if bat >= 0 else None
        r["quote_heading_between"] = (
            heading_between(bt, kinds, blocks, bat, bend) if bat >= 0 else None)
        parts = [p for p in bt[bat:bend].split("\n\n") if p] if bat >= 0 else []
        r["quote_parts"] = parts if len(parts) > 1 else None
        r["context_partial_blocks"] = (
            window_edges(bt, max(0, bat - CONTEXT_CHARS),
                         min(len(bt), bend + CONTEXT_CHARS)) if bat >= 0 else None)
        r["context_truncated"] = {
            "left": at - CONTEXT_CHARS < 0,
            "right": qend + CONTEXT_CHARS > len(body),
            "short_left": max(0, CONTEXT_CHARS - at),
            "short_right": max(0, qend + CONTEXT_CHARS - len(body))}
    else:
        r["quote_context_sha256"] = None
        r["quote_context_chars"] = 0
        r["quote_context_text"] = None
        r["context_truncated"] = None
        r["context_paragraph_breaks"] = None
        r["block_quote_found"] = False
        r["page_blocks"] = 0
        r["context_partial_blocks"] = None
        r["quote_block_breaks"] = None
        r["quote_block_kinds"] = None
        r["quote_heading_between"] = None
        r["quote_parts"] = None
    words = ASPECTS.get(str(r.get("unsupported_aspect") or ""), ())
    r["gap_word_count"] = sum(len(re.findall(w, body, re.I)) for w in words)
    r["gap_quotable_count"] = count_quotable(body, words)
    r["gap_quotable_samples"] = quotable_samples(body, words)


# Fields that hold someone else's words: the sentences we quote from a page, the text around them,
# and what a page prints before the quote. Quoting a page that calls itself conformant is not this
# repository claiming conformance, and a scan that cannot tell the two apart punishes honest quotation.
QUOTED_FIELDS = ("quote", "quote_alternative", "quote_opens_after", "anchor", "quote_heading_between",
                 "quote_parts",
                 "gap_quotable_samples", "quote_context_text", "removed", "added")


def our_claims_only(doc):
    """The document with every field that is a quotation of another work removed."""
    copy = json.loads(json.dumps(doc))

    def strip(node):
        if isinstance(node, dict):
            return {k: strip(v) for k, v in node.items() if k not in QUOTED_FIELDS}
        if isinstance(node, list):
            return [strip(v) for v in node]
        return node

    return strip(copy)


def history_lines(text):
    return [ln for ln in (text or "").split("\n") if ln.strip()]


def append_only_problem(head_text=None, work_text=None):
    """Whether this probe file only ever grew.

    Each line names the hash of the line before it, which catches an edit in the middle. It says
    nothing about the end: deleting the last three lines leaves a chain that still links, and a
    reader cannot tell the table's history was shortened. Git already holds the previous version, so
    the check compares against it and refuses a working copy that is not an extension of it.
    """
    if work_text is None:
        try:
            work_text = open(HISTORY, encoding="utf-8").read()
        except OSError:
            return None
    if head_text is None:
        if not os.path.isdir(os.path.join(ROOT, ".git")):
            # An archive unpacked from a zip has no previous version in it. The chain still shows an
            # edit in the middle, and the self-test below still refuses a shortened tail when it is
            # handed the old text by hand; only the comparison with the last commit is unavailable,
            # and a reader without .git should not be shown a failure for a check they cannot run.
            # The self-test below covers the shortened tail, and the limits page says a comparison
            # with the last commit needs a checkout.
            return None
        try:
            head_text = subprocess.run(
                ["git", "-C", ROOT, "show", "HEAD:" + os.path.relpath(HISTORY, ROOT).replace(os.sep, "/")],
                capture_output=True, check=True).stdout.decode("utf-8", "replace")
        except (OSError, subprocess.CalledProcessError):
            return ("the history cannot be compared with the previous commit, so lines removed from "
                    "its end would go unnoticed")
    old_lines = history_lines(head_text)
    now_lines = history_lines(work_text)
    if len(now_lines) < len(old_lines):
        return ("the history has %d lines where the last commit had %d: lines were removed from the "
                "end, which the chain cannot show" % (len(now_lines), len(old_lines)))
    for i, line in enumerate(old_lines):
        if now_lines[i].strip() != line.strip():
            return ("line %d of the history differs from the last commit, so the file was rewritten "
                    "rather than appended to" % (i + 1))
    return None


SENTENCE_CUT = 120
HISTORY_HEAD = 80
SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")


EN_DEPARTURE = "The last line records sentences leaving the words around a quotation"
ZH_DEPARTURE = "\u672b\u884c\u8bb0\u4e0b\u4e86\u4ece\u5f15\u6587\u5468\u56f4\u6d88\u5931\u7684\u53e5\u5b50"
EN_NO_DEPARTURE = "The last line records no sentence leaving"
ZH_NO_DEPARTURE = "\u672b\u884c\u672a\u8bb0\u5f55\u4efb\u4f55\u53e5\u5b50"
QUOTED = re.compile(r"\u201c([^\u201d]{5,})\u201d")


def departed_quotes(text, prefix):
    """The sentences a page names as having left, as the page prints them."""
    for line in (text or "").splitlines():
        if line.startswith(prefix):
            return set(QUOTED.findall(line))
    return None


def departed_quotes_or_empty(text, said, none_said):
    """"No sentence left" is an answer, not a silence: it compares as the empty set."""
    got = departed_quotes(text, said)
    if got is not None:
        return got
    if any(line.startswith(none_said) for line in (text or "").splitlines()):
        return set()
    return None


def pages_name_the_same_sentences(en_text, zh_text):
    """Whether the two pages name the same departed sentences, word for word.

    Counts agreeing proves nothing: two pages can print "1 sentence" and name two different ones.
    This compares the quoted words themselves, so a Chinese page that quietly retranslated or
    trimmed a sentence is caught rather than counted.
    """
    en = departed_quotes_or_empty(en_text, EN_DEPARTURE, EN_NO_DEPARTURE)
    zh = departed_quotes_or_empty(zh_text, ZH_DEPARTURE, ZH_NO_DEPARTURE)
    if en is None and zh is None:
        return ["neither page says whether a sentence left the words around a quotation"]
    if en is None or zh is None:
        return ["one page says whether a sentence left the words around a quotation and the other "
                "does not"]
    return sorted(en ^ zh)


# How many characters on either side of a quotation are kept. Stated as a constant because the
# glossary's "not expanded" is only true of this window: the number belongs to the claim.
CONTEXT_CHARS = 300

# Words that look like abbreviations but are grammar, protocol boilerplate, or numbers, not names.
ABBR_STOP = {"MUST", "SHALL", "SHOULD", "MAY", "NOT", "AND", "OR", "THE", "ALL", "ANY", "NO", "IF",
             "IS", "TO", "OF", "IN", "ON", "FOR", "RFC", "IETF", "HTTP", "HTTPS", "JSON", "API", "AI",
             "TS"}
TOKEN = re.compile(r"\b[A-Z][A-Z0-9]{1,6}\b")
EXPANDS_AFTER = re.compile(r"\b%s\s*\(([^)]{2,80})\)")
EXPANDS_BEFORE = re.compile(r"\(([^)]{2,80})\)\s*%s|([A-Z][a-z][^.(]{2,60}),?\s*(?:or|short for)?\s*%s")


def abbr_tokens(text):
    """The all-caps tokens in a sentence that name a thing rather than say MUST."""
    return sorted({t for t in TOKEN.findall(text or "") if t not in ABBR_STOP})


def abbreviations(rows):
    """Every abbreviation we quote, the rows that quote it, and what the page says it stands for.

    A quotation can carry a name we never spell out. That is the smallest way to be wrong about
    someone else's words: "AIP" means what we decided it means, and no reader can check. So each
    token is listed with the rows that use it and with the expansion the page itself gives - or an
    explicit note that the page we read does not give one.
    """
    out = {}
    for r in rows:
        text = r.get("quote") or ""
        for t in abbr_tokens(text):
            rec = out.setdefault(t, {"rows": [], "expansion": None, "where": None})
            if r["id"] not in rec["rows"]:
                rec["rows"].append(r["id"])
            if rec["expansion"] is None:
                page = r.get("quote_context_text") or ""
                # Three ways a page spells a name out: "AIP (Agent Identity Protocol)",
                # "Agent Identity Protocol (AIP)", and "(Agent Identity Protocol) AIP".
                for pat in (r"\bTOK\s*\(([^)]{2,80})\)",
                            r"([A-Z][^(.\n]{2,80})\s*\(TOK\)",
                            r"\(([^)]{2,80})\)\s*TOK"):
                    m = re.search(pat.replace("TOK", re.escape(t)), page)
                    if m:
                        val = m.group(1).strip()
                        # "The Agent Identity Protocol (AIP)" names the same thing as
                        # "Agent Identity Protocol (AIP)"; the article is the sentence's, not the name's.
                        for art in ("The ", "A ", "An "):
                            if val.startswith(art):
                                val = val[len(art):]
                                break
                        rec["expansion"] = val
                        rec["where"] = r["id"]
                        break
    return out


def glossary_lines(doc):
    """One line per quoted abbreviation, for the table itself."""
    out = []
    for t, rec in sorted(abbreviations(doc["rows"]).items()):
        where = "the page says: %s" % rec["expansion"] if rec["expansion"] else \
            "not expanded anywhere in the words we read around it"
        out.append("| %s | %s | %s |" % (t, ", ".join(rec["rows"]), where))
    return out


def glossary_lines_zh(doc):
    out = []
    for t, rec in sorted(abbreviations(doc["rows"]).items()):
        where = ("页面自己写作：%s" % rec["expansion"]) if rec["expansion"] else \
            "我们读到的上下文里没有给出展开"
        out.append("| %s | %s | %s |" % (t, ", ".join(rec["rows"]), where))
    return out


BLANK_LINE = re.compile(r"\n[ \t]*\n")


def paragraph_breaks(win):
    """How many paragraph breaks sit inside a window.

    A break is where the page's own text puts a blank line. It is not a section heading, and this
    record does not claim it is: it says how many blocks were read together, because a window that
    spans three blocks is not quoting one paragraph even when every character is right.
    """
    return len(BLANK_LINE.findall(win or ""))


def window_edges(bt, wstart, wend):
    """How much of the block at each end of the window the window does not show.

    A window is a width, so its first block is usually entered halfway: the reader is shown a block
    with its beginning cut off and nothing says so. Same at the other end. Counting boundaries says
    how many blocks were touched; this says whether the first and last of them were shown whole.
    """
    left = bt.rfind("\n\n", 0, wstart)
    into_left = wstart - (left + 2 if left >= 0 else 0)
    right = bt.find("\n\n", wend)
    into_right = (right - wend) if right >= 0 else 0
    return {"left_chars": max(0, into_left), "right_chars": max(0, into_right),
            "left_whole": into_left <= 0, "right_whole": right < 0}


def heading_between(bt, kinds, blocks, start, end):
    """For every heading boundary inside the span, the words the heading carried.

    A quotation cut across a heading joins two passages the page kept apart, and the reader cannot
    judge the join without seeing what stood between them. This is that text, not our paraphrase.
    """
    out, at = [], bt.find("\n\n", start)
    while 0 <= at < end:
        ordinal = bt.count("\n\n", 0, at)
        if re.fullmatch(r"h[1-6]", kinds[ordinal + 1] or ""):
            out.append(blocks[ordinal])
        at = bt.find("\n\n", at + 1)
    return out


def block_kinds(bt, kinds, start, end):
    """The tags whose boundary falls between start and end, read off the block reading."""
    out, at = [], bt.find("\n\n", start)
    while 0 <= at < end:
        if at + 2 <= len(bt):
            out.append(kinds[bt.count("\n\n", 0, at) + 1] or "unknown")
        at = bt.find("\n\n", at + 1)
    return out


JOIN_FINAL = ".!?:;,)\u201d\u2019\u3002\uff01\uff1f\uff1a\uff0c\uff09\u300d\u300f"


def join_looks_broken(parts):
    """Whether a cut quotation's two sides do not meet like a sentence meeting a sentence.

    Words can be the page's and the join still be ours in the worst way: "…: what a" followed by
    "privileged MCP tool call…" is a seam no writer left. This says which seams look like that,
    without claiming the page never wrote those words.
    """
    bad = []
    for before, after in zip(parts, parts[1:]):
        b, a = before.rstrip(), after.lstrip()
        if not b or not a:
            continue
        if b[-1] in JOIN_FINAL:
            continue
        if a[0].isupper() or a[0].isdigit():
            continue
        bad.append(b[-24:] + " \u2016 " + a[:24])
    return bad


def join_note(doc):
    rows = [r for r in doc["rows"] if r.get("quote_parts")]
    plain = [r for r in rows if not r.get("quote_heading_between")]
    headed = [r for r in rows if r.get("quote_heading_between")]
    hit = [(r.get("id"), join_looks_broken(r["quote_parts"])) for r in plain]
    hit = [(i, b) for i, b in hit if b]
    if not rows:
        return "No quotation in this table is cut, so there is no seam to judge."
    detail = "; ".join("%s: %s" % (i, " ; ".join(b)) for i, b in hit)
    if not plain:
        note = ("No quotation here is cut other than by a heading, so the clause rule had nothing to "
                "judge.")
    elif not hit:
        note = ("None of the %d cut quotations that are not cut by a heading has a seam where one side "
                "fails to end a clause and the other fails to start one." % len(plain))
    else:
        note = ("%d of %d cut quotations not cut by a heading have a seam where one side does not end a "
                "clause and the other does not start one: %s. Those seams are ours; the words on both "
                "sides are the page's." % (len(hit), len(plain), detail))
    if headed:
        note += (" %d cut by a heading are not judged this way: a heading does not end a clause, so its "
                 "seam always looks severed and the heading text printed above is what to judge it by."
                 % len(headed))
    return note


def join_note_zh(doc):
    rows = [r for r in doc["rows"] if r.get("quote_parts")]
    plain = [r for r in rows if not r.get("quote_heading_between")]
    headed = [r for r in rows if r.get("quote_heading_between")]
    hit = [(r.get("id"), join_looks_broken(r["quote_parts"])) for r in plain]
    hit = [(i, b) for i, b in hit if b]
    if not rows:
        return "这张表里没有切开的引文，所以没有接缝要判。"
    detail = "；".join("%s：%s" % (i, " ； ".join(b)) for i, b in hit)
    if not plain:
        note = "这里没有一行是除标题之外被切开的，所以这条判据没有对象。"
    elif not hit:
        note = "没被标题切开的 %d 行里，没有一行出现那种接缝（一边不在句末、另一边也不起句）。" % len(plain)
    else:
        note = ("没被标题切开的 %d 行里，有 %d 行出现一处接缝：一边不在句末、另一边也不起句：%s。这些接缝是我们留的；两边的字是页面的。"
                % (len(plain), len(hit), detail))
    if headed:
        note += ("被标题切开的 %d 行不按这条判：标题本就不以句号收尾，它的接缝看上去永远是断的，"
                 "该看的是上面印出来的标题原文。" % len(headed))
    return note


def halves_note(doc):
    rows = [r for r in doc["rows"] if r.get("quote_heading_between") and r.get("quote_parts")]
    if not rows:
        return ("No quotation is cut this way, so there are no halves to print.")
    bits = []
    for r in rows:
        bits.append("%s reads: %s" % (r.get("id"), " | ".join(r["quote_parts"])))
    return ("Where a heading cuts a quotation, the halves are printed as they were read, in order, so "
            "the join can be judged: %s. The stored quotation is unchanged; this is the same text cut "
            "at the page's own boundary." % "; ".join(bits))


def halves_note_zh(doc):
    rows = [r for r in doc["rows"] if r.get("quote_heading_between") and r.get("quote_parts")]
    if not rows:
        return "没有这样被切开的引文，所以没有两半要印。"
    bits = []
    for r in rows:
        bits.append("%s 读作：%s" % (r.get("id"), " | ".join(r["quote_parts"])))
    return ("引文被标题切开的地方，两半按读到的顺序照印，好让这个拼接经得起看：%s。存的引文没有改；"
            "这是同一段文字，在页面自己给的边界上切开。" % "；".join(bits))


def heading_note(doc):
    rows = [r for r in doc["rows"] if r.get("quote_heading_between")]
    if not rows:
        return ("No quotation in this table is cut by a heading, so there is no heading text to print "
                "between two halves.")
    bits = ["%s: \u201c%s\u201d" % (r.get("id"), " / ".join(r["quote_heading_between"])) for r in rows]
    return ("%d rows are cut by a heading, and what the heading said is printed, not summarised: %s. "
            "The page put those words between the two halves; the join across them is ours."
            % (len(rows), "; ".join(bits)))


def heading_note_zh(doc):
    rows = [r for r in doc["rows"] if r.get("quote_heading_between")]
    if not rows:
        return "这张表里没有一句引文被标题切断，所以没有标题原文要印在两句之间。"
    bits = ["%s：“%s”" % (r.get("id"), " / ".join(r["quote_heading_between"])) for r in rows]
    return ("%d 行被标题切断，标题原文照印、不作改写：%s。这些字是页面放在两段之间的；跨过它把两句连起来，是我们做的。"
            % (len(rows), "；".join(bits)))


def kind_note(doc):
    rows = doc["rows"]
    cut = [r for r in rows if isinstance(r.get("quote_block_kinds"), list) and r["quote_block_kinds"]]
    tally, heading = {}, []
    for r in cut:
        ks = set(r["quote_block_kinds"])
        for k in ks:
            tally[k] = tally.get(k, 0) + 1
        if any(k in ("h1", "h2", "h3", "h4", "h5", "h6") for k in ks):
            heading.append(r)
    def rank(k):
        return (0 if re.fullmatch(r"h[1-6]", k) else 1, -tally[k], k)
    parts = ", ".join("%s in %d" % (k, tally[k]) for k in sorted(tally, key=rank))
    return ("Of the %d rows whose quotation crosses a block boundary, what closed the block is on "
            "record: %s (a row counts once per kind it crosses). A closed p is a paragraph, a closed li "
            "a list item, a br only a line, and unknown means the page's text carried the break with no "
            "closing tag in front of it. Neither of these names a paragraph end on its own. %d of those rows cross a boundary where the page closed a "
            "heading, and there the words on either side are not one passage of prose at all%s."
            % (len(cut), parts or "nothing", len(heading),
               (": " + ", ".join(sorted(str(r.get("id")) for r in heading))) if heading else ""))


def kind_note_zh(doc):
    rows = doc["rows"]
    cut = [r for r in rows if isinstance(r.get("quote_block_kinds"), list) and r["quote_block_kinds"]]
    tally, heading = {}, []
    for r in cut:
        ks = set(r["quote_block_kinds"])
        for k in ks:
            tally[k] = tally.get(k, 0) + 1
        if any(k in ("h1", "h2", "h3", "h4", "h5", "h6") for k in ks):
            heading.append(r)
    names = {"p": "段落 p", "li": "列表项 li", "br": "换行 br", "div": "区块 div", "td": "单元格 td",
             "tr": "表格行 tr", "dd": "定义 dd", "dt": "术语 dt", "unknown": "未标标签"}
    def rank(k):
        return (0 if re.fullmatch(r"h[1-6]", k) else 1, -tally[k], k)
    parts = "，".join("%s 在 %d 行" % (names.get(k, k), tally[k]) for k in sorted(tally, key=rank))
    return ("引文跨了块边界的 %d 行里，收掉那一块的是哪个标签也记下了：%s（一行跨几种就各计一次）。"
            "收掉的 p 是一个段落标签，li 是列表项标签，br 只是换行，未标标签是指页面正文自己带着这个断点、前面没有闭合标签；"
            "这两个名字本身都不等于段落结束。"
            "其中 %d 行跨过的边界是页面收掉一个标题的地方，那样的两边根本不是同一段行文%s。"
            % (len(cut), parts or "无", len(heading),
               ("（" + "、".join(sorted(str(r.get("id")) for r in heading)) + "）") if heading else ""))


def stitch_note(doc):
    rows = doc["rows"]
    known = [r for r in rows if isinstance(r.get("quote_block_breaks"), int)]
    stitched = [r for r in known if r["quote_block_breaks"] > 0]
    worst = max([r["quote_block_breaks"] for r in known] or [0])
    return ("A quotation is one sentence only if the page wrote it as one: %d of %d rows record how "
            "many block boundaries fall inside the quoted sentence, %d of those have at least one, and "
            "the most is %d. Where a boundary falls inside it the words are still the page's, but the "
            "sentence as a single sentence is our join."
            % (len(known), len(rows), len(stitched), worst))


def stitch_note_zh(doc):
    rows = doc["rows"]
    known = [r for r in rows if isinstance(r.get("quote_block_breaks"), int)]
    stitched = [r for r in known if r["quote_block_breaks"] > 0]
    worst = max([r["quote_block_breaks"] for r in known] or [0])
    return ("引文能算一句话，得是页面自己写成一句：%d / %d 行记下了引用的那句里跨了几个块边界，"
            "其中 %d 行至少跨一个，最多跨 %d 个。跨了的地方，词还是页面自己的，但把它连成一句是我们接的。"
            % (len(known), len(rows), len(stitched), worst))


def reading_depth(text):
    """How many separate readings of a row are on record, by row id.

    A row read once and never again is a claim from a single look at someone else's page. The table
    already keeps every reading; what it never said is which rows have only ever been looked at once.
    """
    depth = {}
    for ln in history_lines(text):
        try:
            line = json.loads(ln)
        except ValueError:
            continue
        for rid in (line.get("ctx_sha") or line.get("quote_sha") or {}):
            depth[rid] = depth.get(rid, 0) + 1
    return depth


def depth_rows(doc, text):
    depth = reading_depth(text)
    rows = [r for r in doc["rows"] if r.get("id") in depth]
    once = [r for r in rows if depth[r["id"]] == 1]
    return depth, rows, once


def limits_index(doc):
    """One place that says what this table cannot say, built from the same numbers as the paragraphs.

    Every caveat below already appears further down, next to the count it belongs to. A reader who
    wants to know what the table cannot support should not have to read six paragraphs to find out,
    and an index built by hand would drift from them, so this is assembled from the same functions.
    """
    rows = doc["rows"]
    thin = [r for r in rows if isinstance(r.get("page_blocks"), int) and 0 < r["page_blocks"] < 3]
    tally = aspect_rows(doc)
    single = sorted(a for a, ids in tally.items() if len(ids) == 1)
    headed = [r for r in rows if r.get("quote_heading_between")]
    cut = [r for r in rows if r.get("quote_parts")]
    bits = [
        "%d rows sit on a page with fewer than three markup blocks, so block counts say nothing about "
        "them: %s" % (len(thin), ", ".join(sorted(str(r.get("id")) for r in thin)) or "none"),
        "%d of %d gap kinds rest on a single row: %s"
        % (len(single), len(tally), ", ".join(single) or "none"),
        "%d quotations are cut by a page boundary at all, %d of them by a heading: %s"
        % (len(cut), len(headed), ", ".join(sorted(str(r.get("id")) for r in headed)) or "none"),
    ]
    bits.extend(limits_further(doc))
    return bits


def limits_further(doc):
    """The three caveats that were only ever printed inside their own paragraph.

    Round 100 collected three of them here and stopped. A reader who is told the list is "in one
    place" and then finds three more caveats further down has been told something untrue by
    omission, so the rest come in on the same terms: computed here, not retyped.
    """
    rows = doc["rows"]
    part = [r for r in rows if isinstance(r.get("context_partial_blocks"), dict)]
    left = [r for r in part if r["context_partial_blocks"]["left_chars"] > 0]
    right = [r for r in part if r["context_partial_blocks"]["right_chars"] > 0]
    worst = max([max(r["context_partial_blocks"]["left_chars"],
                     r["context_partial_blocks"]["right_chars"]) for r in part] or [0])
    trunc = [r for r in rows if isinstance(r.get("context_truncated"), dict)
             and (r["context_truncated"].get("short_left") or r["context_truncated"].get("short_right"))]
    bits = ["%d of %d rows begin part-way through a block and %d end part-way through one, the largest "
            "cut being %d characters, so the words before the cut are outside the record"
            % (len(left), len(part), len(right), worst),
            "%d row%s had less context than the window asks for, and sa%s so on %s own line"
            % (len(trunc), "" if len(trunc) == 1 else "s",
               "ys" if len(trunc) == 1 else "y", "its" if len(trunc) == 1 else "their")]
    try:
        depth, drows, once = depth_rows(doc, open(HISTORY, encoding="utf-8").read())
    except Exception:
        depth, drows, once = {}, [], []
    if drows:
        vals = [depth[r["id"]] for r in drows]
        if min(vals) == max(vals):
            bits.append("every row carries the same %d readings, so this number separates none of them"
                        % vals[0])
        else:
            bits.append("readings per row run from %d to %d, with %d row(s) read once"
                        % (min(vals), max(vals), len(once)))
    return bits


def limits_block(doc):
    bits = limits_index(doc)
    return ("What this table cannot say, in one place: " + "; ".join(bits) + ".")


def limits_block_zh(doc):
    rows = doc["rows"]
    thin = [r for r in rows if isinstance(r.get("page_blocks"), int) and 0 < r["page_blocks"] < 3]
    tally = aspect_rows(doc)
    single = sorted(a for a, ids in tally.items() if len(ids) == 1)
    headed = [r for r in rows if r.get("quote_heading_between")]
    cut = [r for r in rows if r.get("quote_parts")]
    part = [r for r in rows if isinstance(r.get("context_partial_blocks"), dict)]
    _p = len(part)
    _l = len([r for r in part if r["context_partial_blocks"]["left_chars"] > 0])
    _r = len([r for r in part if r["context_partial_blocks"]["right_chars"] > 0])
    _w = max([max(r["context_partial_blocks"]["left_chars"],
                  r["context_partial_blocks"]["right_chars"]) for r in part] or [0])
    _t = len([r for r in rows if isinstance(r.get("context_truncated"), dict)
              and (r["context_truncated"].get("short_left") or r["context_truncated"].get("short_right"))])
    try:
        _dep, _drows, _once = depth_rows(doc, open(HISTORY, encoding="utf-8").read())
        _vals = [_dep[r["id"]] for r in _drows]
        if _drows and min(_vals) == max(_vals):
            _dzh = "每行都是 %d 次读数，这个数分不开任何两行" % _vals[0]
        elif _drows:
            _dzh = "每行读数从 %d 到 %d 次，%d 行只读过一次" % (min(_vals), max(_vals), len(_once))
        else:
            _dzh = "没有读数记录"
    except Exception:
        _dzh = "没有读数记录"
    return ("这张表说不出什么，集中写在一处：%d 行的页面整篇不到三个标记块，块数在那些行上没有意义（%s）；"
            "%d / %d 种缺口只靠一行（%s）；一共只有 %d 句引文被页面边界切开，其中 %d 句被标题切开（%s）。"
            "另有三条：%d / %d 行从半段读起、%d 行结束在半段，切得最多的一处 %d 字；%d 行拿到的上下文"
            "不足一个窗口，已在各自那行写明；%s。"
            % (len(thin), "、".join(sorted(str(r.get("id")) for r in thin)) or "无",
               len(single), len(tally), "、".join(single) or "无",
               len(cut), len(headed), "、".join(sorted(str(r.get("id")) for r in headed)) or "无",
               _l, _p, _r, _w, _t, _dzh))


def limits_numbers(text):
    """Every number a limits paragraph prints, in the order it prints them."""
    return re.findall(r"\d+", text)


def limits_agree(doc):
    """The English and Chinese limits blocks must print the same numbers.

    Both blocks are built from the same variables, but they are two hand-written sentences, and the
    failure this project keeps finding is not a wrong number - it is one language edited and the
    other left behind. Comparing the digits catches that without translating anything.
    """
    en = limits_numbers(limits_block(doc))
    zh = limits_numbers(limits_block_zh(doc))
    if en == zh:
        return en, zh, []
    return en, zh, sorted(set(en) ^ set(zh)) or ["same values, different order"]


def limits_agree_note(doc):
    en, zh, diff = limits_agree(doc)
    if not diff:
        return ("The two languages print the same %d numbers in that paragraph, in the same order; they "
                "are compared digit for digit, not read as translations of each other." % len(en))
    return ("The two languages disagree in that paragraph: %s. English prints %s, Chinese prints %s."
            % (", ".join(diff), " ".join(en), " ".join(zh)))


def limits_agree_note_zh(doc):
    en, zh, diff = limits_agree(doc)
    if not diff:
        return ("那一段中英两边印的是同样 %d 个数，顺序也一样；比的是数字本身，不是把两句话当彼此的译文来读。"
                % len(en))
    return ("那一段中英两边对不上：%s。英文印的是 %s，中文印的是 %s。"
            % ("、".join(diff), " ".join(en), " ".join(zh)))


def row_sites(doc):
    """Which site, and which page, each row's quotation was read from.

    A table of 26 rows looks like 26 independent readings. It is not: rows that share a site share a
    publisher, often an author, and always the same editorial decision about what to publish. That
    number belongs on the page next to the row count, because a reader weighing the table is really
    weighing how many separate documents agreed.
    """
    sites, pages = {}, {}
    for r in doc["rows"]:
        u = str(r.get("url") or "")
        host = u.split("//")[-1].split("/")[0].lower()
        path = u.split("//")[-1].split("/", 1)[1] if "/" in u.split("//")[-1] else ""
        sites.setdefault(host, []).append(r.get("id"))
        pages.setdefault(host + "/" + path, []).append(r.get("id"))
    return sites, pages


def row_sites_note(doc):
    sites, pages = row_sites(doc)
    n = len(doc["rows"])
    if not sites:
        return "No row records where it was read from, so nothing is said about how many sites are behind the table."
    top = max(sites.items(), key=lambda kv: (len(kv[1]), kv[0]))
    share = ("no two rows share a document" if n == len(pages)
             else "%d rows share a document with another row" % (n - len(pages)))
    return ("The %d rows were read from %d distinct sites and %d distinct documents, %s; the largest single site "
            "carries %d rows (%s: %s). A shared host is not always a shared publisher - for a code host "
            "it usually is not - so this number says how concentrated the reading was, not who decided "
            "what those pages would say."
            % (n, len(sites), len(pages), share, len(top[1]), top[0],
               ", ".join(sorted(top[1]))))


def row_sites_note_zh(doc):
    sites, pages = row_sites(doc)
    n = len(doc["rows"])
    if not sites:
        return "没有一行记下它是从哪儿读的，所以这里不谈表后面站着几个站。"
    top = max(sites.items(), key=lambda kv: (len(kv[1]), kv[0]))
    share = ("没有两行同用一份文档" if n == len(pages)
             else "有 %d 行与别的行同用一份文档" % (n - len(pages)))
    return ("这 %d 行是从 %d 个不同的站、%d 份不同的文档读来的，%s，没有一行被数了两遍；"
            "最大的一个站独自撑着 %d 行（%s：%s）。同一个站不等于同一个发布者"
            "——代码托管站尤其不是——所以这个数说的是读得有多集中，不是那些页面上的话由谁定。"
            % (n, len(sites), len(pages), share, len(top[1]), top[0],
               "、".join(sorted(top[1]))))


def backing_rows(doc):
    """Who stands behind each row's claim that we lack something.

    Every row carries `verified_by`. The field exists so that a reader can see whether a claim was
    checked by anyone but us, and the number that matters is not how many rows there are but how many
    distinct answers the field has ever held. A row with no value is a claim about someone else's work
    with nobody named behind it.
    """
    tally, unnamed = {}, []
    for r in doc["rows"]:
        v = str(r.get("verified_by") or "").strip()
        if not v:
            unnamed.append(r.get("id"))
            continue
        tally.setdefault(v, []).append(r.get("id"))
    return tally, unnamed


def backing_note(doc):
    tally, unnamed = backing_rows(doc)
    n = len(doc["rows"])
    if unnamed:
        return ("%d of %d rows do not say who stands behind the claim: %s. A row that names nobody is a "
                "statement about someone else's work with no one behind it."
                % (len(unnamed), n, ", ".join(sorted(unnamed))))
    parts = ["%s (%d: %s)" % (k, len(v), ", ".join(sorted(v))) for k, v in sorted(tally.items())]
    if len(tally) == 1:
        only = list(tally)[0]
        return ("Every one of the %d rows is backed by the same single answer, %r, and the field has only "
                "ever held that one value. So the table has no row whose claim was checked by anyone other "
                "than us, and that is the whole of what this column says."
                % (n, only))
    return ("Who stands behind each row: %s. The field holds %d distinct answers, so %d of the %d rows rest "
            "on someone other than the only answer we give ourselves."
            % ("; ".join(parts), len(tally), n - len(tally.get("us", [])), n))


def backing_note_zh(doc):
    tally, unnamed = backing_rows(doc)
    n = len(doc["rows"])
    if unnamed:
        return ("%d / %d 行没说这条主张是谁背的书：%s。点名不到人的一行，是在替别人的工作下判断而无人署名。"
                % (len(unnamed), n, "、".join(sorted(unnamed))))
    if len(tally) == 1:
        only = list(tally)[0]
        return ("%d 行背后都是同一个答案“%s”，这个字段从建表至今只装过这一个值。所以这张表里没有一行是"
                "由我们以外的人核过的——这一栏能说的到此为止。"
                % (n, only))
    parts = ["%s（%d：%s）" % (k, len(v), "、".join(sorted(v))) for k, v in sorted(tally.items())]
    return ("每行背后是谁：%s。这个字段一共有 %d 个不同答案，所以 %d / %d 行不是只靠我们自己那个答案。"
            % ("；".join(parts), len(tally), n - len(tally.get("us", [])), n))


def map_coverage(doc):
    """How many rows carry a mapping onto criteria, and what those cells say.

    A row can carry a `maps` dict - one verdict per criterion of the other side's scheme. Twenty-six
    rows beside a list of thirteen gap kinds reads as a matrix; it is not one, and the difference is
    the number below. Rows without a map say what is missing and do not say which criterion it fails.
    """
    mapped, cells, tally = [], 0, {}
    for r in doc["rows"]:
        m = r.get("maps") or {}
        if m:
            mapped.append(r.get("id"))
            for v in m.values():
                cells += 1
                tally[str(v)] = tally.get(str(v), 0) + 1
    return mapped, cells, tally


def map_coverage_note(doc):
    mapped, cells, tally = map_coverage(doc)
    n = len(doc["rows"])
    if not mapped:
        return ("No row carries a mapping onto a criterion of the other side's scheme, so no row says "
                "which criterion it fails.")
    parts = ", ".join("%s %d" % (k, v) for k, v in sorted(tally.items()))
    return ("%d of the %d rows carry a mapping onto the other side's criteria and the other %d carry none: "
            "%s. Across the %d mapped cells the verdicts are %s, and no cell says we meet a criterion in "
            "full. A row without a mapping names what is missing without saying which criterion it fails, "
            "so the table is a list of gaps of uneven depth, not a matrix."
            % (len(mapped), n, n - len(mapped), ", ".join(sorted(mapped)), cells, parts))


def map_coverage_note_zh(doc):
    mapped, cells, tally = map_coverage(doc)
    n = len(doc["rows"])
    if not mapped:
        return "没有一行带映射，所以没有一行说它没过哪条判据。"
    parts = "、".join("%s %d" % (k, v) for k, v in sorted(tally.items()))
    return ("%d / %d 行带了到对方判据的映射，另外 %d 行没有：%s。%d 个映射格里，判读是 %s，"
            "没有任何一格说我们完整满足某条判据。没有映射的行只说缺什么，不说它没过哪条判据——"
            "所以这张表是深浅不一的缺口清单，不是一张矩阵。"
            % (len(mapped), n, n - len(mapped), "、".join(sorted(mapped)), cells, parts))


def label_tally(doc):
    """Every row carries one word as its label. The tally is the whole of what those words say."""
    tally = {}
    for r in doc["rows"]:
        v = str(r.get("label") or "").strip()
        tally[v] = tally.get(v, 0) + 1
    return tally


def label_note(doc):
    tally = label_tally(doc)
    n = len(doc["rows"])
    named = {k: v for k, v in tally.items() if k}
    parts = ", ".join("%s %d" % (k, v) for k, v in sorted(named.items(), key=lambda kv: (-kv[1], kv[0])))
    unnamed = tally.get("", 0)
    head = ("Each of the %d rows is labelled with one word, and the labels divide them as: %s."
            % (n, parts))
    if unnamed:
        head += (" %d row%s carr%s no label at all, so %s position in that division is not on the "
                 "page." % (unnamed, "" if unnamed == 1 else "s", "ies" if unnamed == 1 else "y",
                            "its" if unnamed == 1 else "their"))
    return (head + " This page defines none of these words and publishes no order between them: a reader "
            "who wants to know whether one label is stronger than another has only the rows themselves to "
            "go by. The definitions are not written here because they are a decision about what this table "
            "claims, not a count, and that decision is not ours to make on the page's behalf.")


def label_note_zh(doc):
    tally = label_tally(doc)
    n = len(doc["rows"])
    named = {k: v for k, v in tally.items() if k}
    parts = "、".join("%s %d" % (k, v) for k, v in sorted(named.items(), key=lambda kv: (-kv[1], kv[0])))
    head = "%d 行每行只挂一个词，这些词把行分成：%s。" % (n, parts)
    if tally.get("", 0):
        head += "另有 %d 行一个词都没挂，它们在这次划分里的位置页面上没有。" % tally.get("", 0)
    return (head + " 这几个词本页一个都没定义，也没有公布它们的强弱次序：读者想知道哪个词比哪个词重，"
            "只能去看行本身。定义不写在这里，是因为它是对\u201c这张表主张什么\u201d的决定，不是一个计数，"
            "不该由页面替人下。")


def label_evidence(doc):
    """Per label: how many rows, how many carry a mapping, and the span of one measured distance.

    The distance is `gap_word_count` - how many words of the page sit between the quotation and the
    sentence that names the gap. If the labels were a function of evidence, that number would move
    with them. Measuring the span is how a reader can tell whether it does.
    """
    out = {}
    for r in doc["rows"]:
        lab = str(r.get("label") or "").strip() or "(none)"
        g = r.get("gap_word_count")
        e = out.setdefault(lab, {"rows": 0, "maps": 0, "gap": []})
        e["rows"] += 1
        if r.get("maps"):
            e["maps"] += 1
        if isinstance(g, int):
            e["gap"].append(g)
    return out


def _span(v):
    return "%d-%d" % (min(v), max(v)) if v else "none"


def label_evidence_note(doc):
    ev = label_evidence(doc)
    if not ev:
        return "No row carries a label, so nothing is compared here."
    parts = ["%s %d rows (map %d, words between the quotation and the gap sentence %s)"
             % (k, v["rows"], v["maps"], _span(v["gap"])) for k, v in sorted(ev.items())]
    spans = [v["gap"] for v in ev.values() if v["gap"]]
    overlap = bool(spans) and max(min(x) for x in spans) < min(max(x) for x in spans) and len(spans) > 1
    out = "; ".join(parts) + "."
    if overlap:
        out += (" The spans overlap, so the label is not a function of that distance: a row a few words "
                "from its gap sentence and a row hundreds of words from one can carry the same word, and "
                "no reader can infer one from the other.")
    return out


def label_evidence_note_zh(doc):
    ev = label_evidence(doc)
    if not ev:
        return "没有一行带标签，这里不比。"
    parts = ["%s %d 行（带映射 %d，引文与缺口句之间隔 %s 字）"
             % (k, v["rows"], v["maps"], _span(v["gap"])) for k, v in sorted(ev.items())]
    spans = [v["gap"] for v in ev.values() if v["gap"]]
    overlap = bool(spans) and max(min(x) for x in spans) < min(max(x) for x in spans) and len(spans) > 1
    out = "；".join(parts) + "。"
    if overlap:
        out += ("各标签的区间互相重叠，说明标签不是这个距离的函数：离缺口句只有几个字的行，和隔了几百字的行，"
                "可以挂同一个词；读者无法从一个推出另一个。")
    return out


def row_schema(doc):
    """Every field name a row carries, and the set of dates the rows were read on.

    A row is a record with a fixed set of columns. Printing the count is how a reader can tell that
    the schema has no place to write a condition: it records what is missing, who read it, when, and
    how it was measured, and nothing else.
    """
    fields = set()
    dates = {}
    for r in doc["rows"]:
        fields |= set(r.keys())
        d = str(r.get("read_date") or "")
        dates[d] = dates.get(d, 0) + 1
    return sorted(fields), dates


def schema_note(doc):
    fields, dates = row_schema(doc)
    n = len(doc["rows"])
    if not fields:
        return "No row carries a field, so nothing is said about the shape of a row."
    on = ", ".join("%s (%d rows)" % (k or "no date", v)
                   for k, v in sorted(dates.items(), key=lambda kv: -kv[1]))
    one = len([k for k in dates if k]) == 1
    out = ("A row is a record of %d fields. None of them states the condition under which the gap would "
           "close: the record has places to write what is missing, who read the page, when, and how it was "
           "measured, and no place to write what would end the lack. A reader can see that we lack something "
           "and cannot see, from this table, what would stop us lacking it." % len(fields))
    out += (" The rows were read on %s." % on)
    if one:
        out += (" Every row carries the same date, so the table has one timestamp and not %d: it cannot show "
                "that any row was read again after the day the whole table was." % n)
    return out


def schema_note_zh(doc):
    fields, dates = row_schema(doc)
    n = len(doc["rows"])
    if not fields:
        return "没有一行带字段，这里不谈一行的形状。"
    on = "、".join("%s（%d 行）" % (k or "无日期", v)
                   for k, v in sorted(dates.items(), key=lambda kv: -kv[1]))
    out = ("一行是 %d 个字段的记录。其中没有任何一个字段写\u201c缺口在什么条件下会关上\u201d：这记录有地方写缺什么、"
           "谁读的、什么时候读的、怎么量的，没有地方写\u201c缺到什么程度就不缺了\u201d。读者能看见我们缺什么，"
           "从这张表看不见什么能让我们不缺。" % len(fields))
    out += "各行读取日期：%s。" % on
    if len([k for k in dates if k]) == 1:
        out += ("所有行都是同一天，所以这张表只有一个时间戳，而不是 %d 个：它无法显示任何一行在整表读过之后又被读过。"
                % n)
    return out


def quote_lengths(doc):
    """How much text each row's quotation actually is, in characters."""
    return {r.get("id"): len(str(r.get("quote") or "")) for r in doc["rows"]}


def quote_length_note(doc):
    lens = quote_lengths(doc)
    vals = sorted(v for v in lens.values() if v)
    if not vals:
        return "No row carries a quotation, so nothing is said about how long one is."
    mid = vals[len(vals) // 2] if len(vals) % 2 else (vals[len(vals) // 2 - 1] + vals[len(vals) // 2]) // 2
    short = sorted(i for i, v in lens.items() if v and v < SENTENCE_CUT)
    out = ("The quotation behind each row runs from %d to %d characters, the middle one being %d."
           % (vals[0], vals[-1], mid))
    out += (" %d of %d rows quote fewer than %d characters - shorter than the length at which this checker "
            "will call a sentence cut short - so for those rows the claim rests on a phrase, and the table "
            "does not say what size of claim each quotation was chosen to carry (%s)."
            % (len(short), len(doc["rows"]), SENTENCE_CUT, ", ".join(short)))
    return out


def quote_length_note_zh(doc):
    lens = quote_lengths(doc)
    vals = sorted(v for v in lens.values() if v)
    if not vals:
        return "没有一行带引文，这里不谈一句有多长。"
    mid = vals[len(vals) // 2] if len(vals) % 2 else (vals[len(vals) // 2 - 1] + vals[len(vals) // 2]) // 2
    short = sorted(i for i, v in lens.items() if v and v < SENTENCE_CUT)
    out = "每行背后的引文从 %d 字到 %d 字，中间那行 %d 字。" % (vals[0], vals[-1], mid)
    out += ("其中 %d / %d 行的引文短于 %d 字——也就是短于本检查器判定\u201c一句被截短\u201d的那条线——"
            "这几行的主张就落在半句上，而这张表没有说每句引文是按多大的主张挑的（%s）。"
            % (len(short), len(doc["rows"]), SENTENCE_CUT, "、".join(short)))
    return out


EDGE_STRIP = "*`\u201c\u201d\"'([ "
EDGE_STOP = ".!?\u3002\uff01\uff1f"


def quote_edges(doc):
    """Where each quotation begins and ends, read off the string and nothing else.

    The table already says which quotation is a sentence; this asks whether the string
    agrees, in both directions, so that the mark can be reported as what it is.
    """
    out = {}
    for r in doc["rows"]:
        body = str(r.get("quote") or "").strip().strip(EDGE_STRIP).strip()
        if not body:
            continue
        out[r.get("id")] = {
            "kind": r.get("quote_kind"),
            "capital": body[:1].isupper(),
            "stops": body.rstrip()[-1:] in EDGE_STOP,
            "internals": len(re.findall(r"[.!?](?=\s+[A-Z\u201c\"(])", body)),
        }
    return out


def _edge_clean(v):
    return v["capital"] and v["stops"] and v["internals"] == 0


def kind_should_be(r, v=None):
    """What the mark has to be, derived from the string and the blocks around it.

    The mark used to be a judgement: four rows disagreed with the mechanical test of a sentence, so a
    reader could not use the mark to predict anything about the text. It is now that test plus one
    fact about the page's own layout - a quotation is a sentence only if the page wrote it as one
    paragraph. A quotation the page cut with a heading opens at the heading's capital, and that
    capital is not the sentence's.
    """
    v = v if v is not None else quote_edges({"rows": [r]}).get(r.get("id"))
    if v is None:
        return None, "no quotation to judge"
    if not _edge_clean(v):
        return "run", "it fails the mechanical test of one sentence"
    if r.get("quote_sentence_start") is False:
        return "run", ("the page opens it after something other than a stop (%r), so the sentence as "
                       "quoted is not the page's own sentence" % (r.get("quote_opens_after") or ""))
    if isinstance(r.get("quote_block_breaks"), int) and r["quote_block_breaks"] > 0:
        return "run", ("the page cut it at %d block boundar%s, so the capital at its head may belong to a "
                       "heading" % (r["quote_block_breaks"],
                                    "y" if r["quote_block_breaks"] == 1 else "ies"))
    return "sentence", ("one paragraph, a capital at its head, a stop at its end, no second sentence "
                        "inside")


def edge_note(doc):
    e = quote_edges(doc)
    if not e:
        return "No row carries a quotation, so nothing is said about where one begins or ends."
    n = len(e)
    rows = {str(r.get("id")): r for r in doc["rows"]}
    open_mid = sorted(i for i, v in e.items() if not v["stops"])
    sent = sorted(i for i, v in e.items() if v["kind"] == "sentence")
    run = sorted(i for i, v in e.items() if v["kind"] == "run")
    fails = [i for i in run if not _edge_clean(e[i])]
    opened = [i for i in run if i not in fails
              and (rows.get(str(i)) or {}).get("quote_sentence_start") is False]
    cut = [i for i in run if i not in fails and i not in opened
           and isinstance((rows.get(str(i)) or {}).get("quote_block_breaks"), int)
           and rows[str(i)]["quote_block_breaks"] > 0]
    out = ("Where a quotation ends is a cut of ours and not the document's: %d of %d stop at a full stop, "
           "and %d run past one and simply stop mid-sentence (%s)."
           % (n - len(open_mid), n, len(open_mid), ", ".join(open_mid) or "none"))
    out += (" The table also marks each quotation a sentence or a run, and the mark is now derived rather "
            "than judged: a quotation counts as a sentence here only if it is one paragraph that opens at "
            "a capital, ends at a stop and holds no second sentence. %d of %d are marked sentence and every "
            "one of them is that. The %d marked run are the rest, and each says why: %s fail one of those "
            "tests, %s are opened by the page after something other than a stop, and %s are cut by the page "
            "at a block boundary, where the capital at the head belongs to a heading. A reader "
            "can now predict the text from the mark in both directions: every row marked sentence is "
            "one paragraph that passes the test, and every row marked run fails that test, was opened by "
            "the page after something other than a stop, or was cut where a heading stands."
            % (len(sent), n, len(run), ", ".join(fails) or "none", ", ".join(opened) or "none",
               ", ".join(cut) or "none"))
    return out


def edge_note_zh(doc):
    e = quote_edges(doc)
    if not e:
        return "没有一行带引文，这里不谈一句从哪里起、到哪里止。"
    n = len(e)
    rows = {str(r.get("id")): r for r in doc["rows"]}
    open_mid = sorted(i for i, v in e.items() if not v["stops"])
    sent = sorted(i for i, v in e.items() if v["kind"] == "sentence")
    run = sorted(i for i, v in e.items() if v["kind"] == "run")
    fails = [i for i in run if not _edge_clean(e[i])]
    opened = [i for i in run if i not in fails
              and (rows.get(str(i)) or {}).get("quote_sentence_start") is False]
    cut = [i for i in run if i not in fails and i not in opened
           and isinstance((rows.get(str(i)) or {}).get("quote_block_breaks"), int)
           and rows[str(i)]["quote_block_breaks"] > 0]
    out = ("引文在哪里结束，是我们剪的，不是文档给的：%d / %d 行停在句号上，%d 行越过句号、在半句上就停了（%s）。"
           % (n - len(open_mid), n, len(open_mid), "、".join(open_mid) or "无"))
    out += (" 表还给每句引文标了“一句”或“一段”：这个标记现在是从文字里算出来的，不是判出来的——"
            "只有页面自己写成一段、开头是大写、结尾是句号、里面不含第二句，才算“一句”。"
            "%d / %d 行标为一句，它们每一行都是这样。标为“一段”的 %d 行是其余那些，各行都注明了理由："
            "%s 没通过这三项里的至少一项，%s 是页面在句号之外的地方起的头，"
            "%s 是被页面在两个块之间切开的，开头那个大写属于标题、不属于这句话。"
            "现在读者可以用这个标记反过来预测文字：标为“一句”的每一行都是能通过测试的单段；"
            "标为“一段”的行，要么不是这样的单段，要么是页面在句号之外起的头，要么是被页面在标题那里切开的。"
            % (len(sent), n, len(run), "、".join(fails) or "无", "、".join(opened) or "无",
               "、".join(cut) or "无"))
    return out


PIN_PATTERNS = [r"/rfc/rfc\d+", r"-[0-9]{2}(\.txt|\.html|/|$)", r"v\d+\.\d+(\.\d+)?",
                r"(?<!\d)\d+\.\d+(\.\d+)?(?!\d)", r"/records/\d+", r"/TR/\d{4}/"]


def url_pins(doc):
    """Whether the address of a citation names a version, read off the string only.

    A version in the URL is a string, not a promise: nothing here asks the server what it
    serves today. Saying so is the point -- a reader can check what we read, not what is there.
    """
    out = {}
    for r in doc["rows"]:
        u = str(r.get("url") or "")
        out[r.get("id")] = bool(u) and any(re.search(p, u) for p in PIN_PATTERNS)
    return out


def pin_note(doc):
    p = url_pins(doc)
    if not p:
        return "No row carries an address, so nothing is said about whether one is pinned."
    n = len(p)
    pinned = sorted(i for i, v in p.items() if v)
    floating = sorted(i for i, v in p.items() if not v)
    out = ("Whether a citation can change under a reader depends on its address: %d of %d URLs name a version "
           "- an RFC number, a draft revision, a release tag, a version number or a record number (%s). The other "
           "%d name none (%s), so the page a reader opens tomorrow may be different text from the page we hashed, "
           "and on that day the table can tell them only what we read."
           % (len(pinned), n, ", ".join(pinned) or "none", len(floating), ", ".join(floating) or "none"))
    out += (" A version in a URL is still only a string: nothing here asks the server whether it serves today what "
            "it served when we read it.")
    return out


def pin_note_zh(doc):
    p = url_pins(doc)
    if not p:
        return "没有一行带地址，这里不谈地址有没有钉住。"
    n = len(p)
    pinned = sorted(i for i, v in p.items() if v)
    floating = sorted(i for i, v in p.items() if not v)
    out = ("一条引用会不会在读者手里变，看它的地址：%d / %d 个网址带着版本号——RFC 编号、草案修订号、发布标签、"
           "版本号或记录号（%s）；另外 %d 个网址什么版本都没带（%s），读者明天打开看到的可能是另一段文本，"
           "而这张表在那天只能告诉他我们读到的是什么。"
           % (len(pinned), n, "、".join(pinned) or "无", len(floating), "、".join(floating) or "无"))
    out += "而网址里带版本号也只是一个字符串：这里没有任何一步去问服务器，它今天给的还是不是那天给的那一份。"
    return out


def link_place(doc):
    """Whether a citation points at a place, or only at a document.

    A fragment in the URL is the only thing a reader can click that lands on the sentence.
    Where there is none, what stands in for a location is the anchor word, which a reader can
    use only by searching the page for it -- and only while the page still contains it.
    """
    out = {}
    for r in doc["rows"]:
        u = str(r.get("url") or "")
        a = str(r.get("anchor") or "")
        q = str(r.get("quote") or "")
        out[r.get("id")] = {
            "fragment": "#" in u,
            "anchor": bool(a),
            "in_quote": bool(a) and a.lower() in q.lower(),
            "chars": int(r.get("body_chars") or 0),
        }
    return out


def place_note(doc):
    p = link_place(doc)
    if not p:
        return "No row carries a citation, so nothing is said about whether it points anywhere."
    n = len(p)
    frag = sorted(i for i, v in p.items() if v["fragment"])
    sizes = sorted(v["chars"] for v in p.values() if v["chars"])
    inq = sorted(i for i, v in p.items() if v["in_quote"])
    noa = sorted(i for i, v in p.items() if not v["anchor"])
    out = ("A citation here names a document and not a place: %d of %d addresses carry a fragment, so a reader "
           "who wants to see the sentence has to find it in the page himself."
           % (len(frag), n))
    if sizes:
        mid = sizes[len(sizes) // 2] if len(sizes) % 2 else (sizes[len(sizes) // 2 - 1] + sizes[len(sizes) // 2]) // 2
        out += (" The largest of those pages is %s characters and the middle one %s, which is a search and not a "
                "link." % (format(sizes[-1], ","), format(mid, ",")))
    out += (" What stands in for a location is a word to search for, and for %d of %d rows that word already "
            "appears inside the quotation (%s), so it locates nothing the quotation had not already located."
            % (len(inq), n, ", ".join(inq) or "none"))
    if noa:
        out += " %d row%s carr%s no such word at all (%s)." % (
            len(noa), "" if len(noa) == 1 else "s", "ies" if len(noa) == 1 else "y", ", ".join(noa))
    return out


def place_note_zh(doc):
    p = link_place(doc)
    if not p:
        return "没有一行带引用，这里不谈它指不指得到一个位置。"
    n = len(p)
    frag = sorted(i for i, v in p.items() if v["fragment"])
    sizes = sorted(v["chars"] for v in p.values() if v["chars"])
    inq = sorted(i for i, v in p.items() if v["in_quote"])
    noa = sorted(i for i, v in p.items() if not v["anchor"])
    out = ("这里的引用指的是一份文档，不是一个位置：%d / %d 个地址的网址里带 # 指到页内某处，想要看到那句话，读者得自己在页面里找。"
           % (len(frag), n))
    if sizes:
        mid = sizes[len(sizes) // 2] if len(sizes) % 2 else (sizes[len(sizes) // 2 - 1] + sizes[len(sizes) // 2]) // 2
        out += "这些页面里最大的一份 %s 字、中间那份 %s 字，那是搜索，不是链接。" % (
            format(sizes[-1], ","), format(mid, ","))
    out += ("顶替位置的，是一个拿来搜的词；而 %d / %d 行的这个词本来就出现在引文里（%s），"
            "所以它没能定位到引文之外任何东西。"
            % (len(inq), n, "、".join(inq) or "无"))
    if noa:
        out += "另有 %d 行连这个词都没有（%s）。" % (len(noa), "、".join(noa))
    return out


def aspect_rows(doc):
    tally = {}
    for r in doc["rows"]:
        a = r.get("unsupported_aspect")
        if a:
            tally.setdefault(a, []).append(str(r.get("id")))
    return tally


def aspect_note(doc):
    tally = aspect_rows(doc)
    if not tally:
        return "No row names a gap kind, so nothing is said about how thin each kind is."
    thin = sorted([a for a, ids in tally.items() if len(ids) == 1])
    parts = "; ".join("%s rests on %d row%s (%s)" % (
        k, len(v), "" if len(v) == 1 else "s", ", ".join(sorted(v)))
        for k, v in sorted(tally.items(), key=lambda kv: (-len(kv[1]), kv[0])))
    return ("How many rows each gap kind rests on is on record: %s. %d of %d kinds rest on a single "
            "row (%s), and for those a statement about the kind is a statement about one page."
            % (parts, len(thin), len(tally), ", ".join(thin) or "none"))


def aspect_note_zh(doc):
    tally = aspect_rows(doc)
    if not tally:
        return "没有一行指明缺口种类，所以这里不谈每种缺口有多薄。"
    thin = sorted([a for a, ids in tally.items() if len(ids) == 1])
    parts = "；".join("%s 靠 %d 行（%s）" % (k, len(v), "、".join(sorted(v)))
                     for k, v in sorted(tally.items(), key=lambda kv: (-len(kv[1]), kv[0])))
    return ("每种缺口靠几行撑着，记在册上：%s。%d / %d 种只靠一行（%s）；对这些种类说一句关于\u201c这类\u201d的话，"
            "其实就是说一个页面。" % (parts, len(thin), len(tally), "、".join(thin) or "无"))


def depth_note(doc, text=None):
    depth, rows, once = depth_rows(doc, text if text is not None else
                                   open(HISTORY, encoding="utf-8").read())
    if not rows:
        return "No reading of any row is on record, so nothing is said about depth."
    vals = [depth[r["id"]] for r in rows]
    if min(vals) == max(vals):
        return ("How many times each row has been read is on record: every one of the %d rows has %d "
                "readings, all equal, because each reading covers every row. This measure therefore "
                "tells nothing apart between rows, and is printed so that the fact it tells nothing "
                "apart is on the page and not assumed." % (len(rows), vals[0]))
    return ("How many times each row has been read is on record: of %d rows, %d have been read once "
            "only (%s); the shallowest row has %d readings and the deepest %d. A row read once is one "
            "look at someone else's page, and the table says which rows those are."
            % (len(rows), len(once), ", ".join(sorted(r["id"] for r in once)) or "none",
               min(vals), max(vals)))


def depth_note_zh(doc, text=None):
    depth, rows, once = depth_rows(doc, text if text is not None else
                                   open(HISTORY, encoding="utf-8").read())
    if not rows:
        return "没有任何一行的读数在记录里，所以这里不谈读了几次。"
    vals = [depth[r["id"]] for r in rows]
    if min(vals) == max(vals):
        return ("每行被读过几次也记在册上：%d 行全部是 %d 次，次数一样多，因为每次读数都覆盖所有行。"
                "所以这个数分不开任何两行；印出来是为了让\"它分不开\"这件事在页面上，而不是靠人假定。"
                % (len(rows), vals[0]))
    return ("每行被读过几次也记在册上：%d 行里 %d 行只读过一次（%s）；读得最少的一行 %d 次，最多的一行 %d 次。"
            "只读一次，就是对别人页面的单次一瞥，这张表把是哪几行说出来。"
            % (len(rows), len(once), "、".join(sorted(r["id"] for r in once)) or "无",
               min(vals), max(vals)))


def thin_note(doc):
    rows = doc["rows"]
    known = [r for r in rows if isinstance(r.get("page_blocks"), int) and r["page_blocks"] > 0]
    thin = [r for r in known if r["page_blocks"] < 3]
    if not known:
        return "No row records how many blocks its page had, so nothing is claimed here."
    if not thin:
        return ("Every page in this table carries at least three markup blocks, so the block counts "
                "above stand on structure the page actually has.")
    return ("%d of %d rows come from a page with fewer than three markup blocks in its whole body: %s. "
            "On those rows the block counts above describe how coarse the markup is, not paragraphs, "
            "and nothing on this page should be read as a statement about their paragraphs."
            % (len(thin), len(known), ", ".join("%s (%d)" % (r.get("id"), r["page_blocks"])
                                                for r in thin)))


def thin_note_zh(doc):
    rows = doc["rows"]
    known = [r for r in rows if isinstance(r.get("page_blocks"), int) and r["page_blocks"] > 0]
    thin = [r for r in known if r["page_blocks"] < 3]
    if not known:
        return "没有一行记下它的页面有几个块，所以这里不下结论。"
    if not thin:
        return "这张表里每个页面整篇至少有三个标记块，上面的块数落在页面真有的结构上。"
    return ("%d / %d 行的整个页面正文不到三个标记块：%s。这些行上的块数说的是标记有多粗，不是段落，"
            "本页任何一句都不该被读成对它们段落的判断。"
            % (len(thin), len(known), "、".join("%s（%d）" % (r.get("id"), r["page_blocks"]) for r in thin)))


def partial_note(doc):
    rows = doc["rows"]
    known = [r for r in rows if isinstance(r.get("context_partial_blocks"), dict)]
    left = [r for r in known if r["context_partial_blocks"]["left_chars"] > 0]
    right = [r for r in known if r["context_partial_blocks"]["right_chars"] > 0]
    worst = max([max(r["context_partial_blocks"]["left_chars"],
                     r["context_partial_blocks"]["right_chars"]) for r in known] or [0])
    return ("A window that cuts a block says so: %d of %d rows record how much of the block at each "
            "end the window leaves out, %d begin part-way through a block, %d end part-way through "
            "one, and the largest such cut is %d characters. A block entered halfway is still the "
            "page's own words, but what came before it in that block is not in the record."
            % (len(known), len(rows), len(left), len(right), worst))


def partial_note_zh(doc):
    rows = doc["rows"]
    known = [r for r in rows if isinstance(r.get("context_partial_blocks"), dict)]
    left = [r for r in known if r["context_partial_blocks"]["left_chars"] > 0]
    right = [r for r in known if r["context_partial_blocks"]["right_chars"] > 0]
    worst = max([max(r["context_partial_blocks"]["left_chars"],
                     r["context_partial_blocks"]["right_chars"]) for r in known] or [0])
    return ("窗口切断了哪一段，就记下来：%d / %d 行记下了窗口两端各把所在的那一段切掉了多少字，"
            "%d 行是从半段开始的，%d 行结束在半段，切得最多的一处 %d 字。半段进来的也算页面自己的话，"
            "但它在那一块里前面写了什么，记录里没有。"
            % (len(known), len(rows), len(left), len(right), worst))


def block_note(doc):
    rows = doc["rows"]
    known = [r for r in rows if isinstance(r.get("context_paragraph_breaks"), int)]
    spanning = [r for r in known if r["context_paragraph_breaks"] > 0]
    most = max([r["context_paragraph_breaks"] for r in known] or [0])
    missing = len(rows) - len(known)
    return ("A window is a width, not a paragraph: the text we quote from arrives with every line "
            "break already collapsed, so counting paragraphs on it can only ever give zero, and an "
            "earlier version of this page did exactly that. This count is taken from a second reading "
            "of the same bytes that keeps block boundaries: %d of %d rows carry it, %d of those span "
            "at least one boundary, and the widest window spans %d. A boundary here is a markup "
            "position -- where the page closed some block-level tag, and nowhere else -- so this says "
            "how many markup blocks were read together, nothing about paragraphs and nothing about "
            "sections."
            % (len(known), len(rows), len(spanning), most)
            + ((" %d row%s could not be read this way and are not counted."
                % (missing, "" if missing == 1 else "s")) if missing else ""))


def window_note(doc):
    """How many windows are shorter than the width the table states, and by how much."""
    rows = doc["rows"]
    cut = [r for r in rows if isinstance(r.get("context_truncated"), dict)
           and (r["context_truncated"].get("left") or r["context_truncated"].get("right"))]
    unknown = [r for r in rows if r.get("quote_context_text") and "context_truncated" not in r]
    short = [r for r in rows if r.get("quote_context_text")
             and len(r["quote_context_text"]) < 2 * CONTEXT_CHARS
             and r not in cut and r not in unknown]
    parts = ["%d of %d rows record a window cut short by the page's own edge" % (len(cut), len(rows))]
    if short:
        parts.append("%d record a shorter window without saying which edge cut it" % len(short))
    if unknown:
        parts.append("%d were read before the window's edge was recorded" % len(unknown))
    return ("The width above is what the reader takes, not what every page has: " + "; ".join(parts) +
            ". Where the page ends sooner, the row says so instead of counting the missing characters "
            "as read.")


def window_note_zh(doc):
    rows = doc["rows"]
    cut = [r for r in rows if isinstance(r.get("context_truncated"), dict)
           and (r["context_truncated"].get("left") or r["context_truncated"].get("right"))]
    unknown = [r for r in rows if r.get("quote_context_text") and "context_truncated" not in r]
    short = [r for r in rows if r.get("quote_context_text")
             and len(r["quote_context_text"]) < 2 * CONTEXT_CHARS
             and r not in cut and r not in unknown]
    parts = ["%d / %d 行记下了窗口被页面自身边缘截短" % (len(cut), len(rows))]
    if short:
        parts.append("%d 行窗口偏短但没说被哪一边截的" % len(short))
    if unknown:
        parts.append("%d 行读的时候还没有记窗口边缘" % len(unknown))
    return ("上面的宽度是读取端取的宽度，不是每张页面都有的宽度：" + "；".join(parts) +
            "。页面到边了就照实记，不把没读到的字算成读到了。")


def block_note_zh(doc):
    rows = doc["rows"]
    known = [r for r in rows if isinstance(r.get("context_paragraph_breaks"), int)]
    spanning = [r for r in known if r["context_paragraph_breaks"] > 0]
    most = max([r["context_paragraph_breaks"] for r in known] or [0])
    missing = len(rows) - len(known)
    return ("窗口是一个宽度，不是一段话：我们比对引文用的那份正文，换行早就被压平了，在上面数段落只能永远数出零，"
            "本页早先的版本就是这么数的。现在的数取自同一批字节的第二次读法，保留块边界：%d / %d 行有数，"
            "其中 %d 行至少跨一个边界，最宽的窗口跨 %d 个。这里的边界是标记位置——只在页面收掉某个块级标签的地方切——"
            "所以这说的是读的时候合看了几个标记块，不说段落，也不说章节。"
            % (len(known), len(rows), len(spanning), most)
            + ("有 %d 行没能这样读，未计入。" % missing if missing else ""))


def glossary_note(doc):
    """What the abbreviations add up to, said as a count rather than left to the eye."""
    ab = abbreviations(doc["rows"])
    spelled = [t for t, r in ab.items() if r["expansion"]]
    with_window = [r for r in doc["rows"] if r.get("context_window") == CONTEXT_CHARS]
    rows = doc["rows"]
    window = ("%d of %d rows were read with that window; the rest were read before the window was "
              "recorded, so their surroundings are not the same record"
              % (len(with_window), len(rows))) if len(with_window) != len(rows) else \
             ("every one of the %d rows was read with that window" % len(rows))
    return ("%d all-caps %s appear inside the quotations above; %d %s spelled out somewhere in the "
            "%d characters we record around the quotation, and %d %s not. The count is about that "
            "window and not about the page, and %s. An expansion we cannot show is one a reader has "
            "to take from us, which is why it is printed as missing rather than filled in."
            % (len(ab), "name" if len(ab) == 1 else "names", len(spelled),
               "is" if len(spelled) == 1 else "are", CONTEXT_CHARS, len(ab) - len(spelled),
               "is" if len(ab) - len(spelled) == 1 else "are", window))


def glossary_note_zh(doc):
    ab = abbreviations(doc["rows"])
    spelled = [t for t, r in ab.items() if r["expansion"]]
    with_window = [r for r in doc["rows"] if r.get("context_window") == CONTEXT_CHARS]
    rows = doc["rows"]
    window = ("其中 %d 行是按这个窗口读的，其余行读的时候窗口还没入档，周边记录不是同一份"
              % len(with_window)) if len(with_window) != len(rows) else \
             ("全部 %d 行都按这个窗口读过" % len(rows))
    return ("上面引文里出现 %d 个全大写名称，其中 %d 个能在这句话前后 %d 字里找到展开，%d 个找不到。"
            "这个数说的是那个窗口，不是整页，%s。找不到的，读的人只能相信我们知道它指什么——"
            "所以这里印“没有展开”，而不是替它补一个。"
            % (len(ab), len(spelled), CONTEXT_CHARS, len(ab) - len(spelled), window))


def sentences_note():
    """What the last history line recorded about sentences leaving, printed as recorded."""
    try:
        lines = [json.loads(l) for l in open(HISTORY, encoding="utf-8") if l.strip()]
    except (OSError, ValueError):
        lines = []
    if not lines:
        return "No history line exists yet, so no sentence around a quotation has been recorded."
    gone = lines[-1].get("sentences_gone") or {}
    if not gone:
        return "The last line records no sentence leaving the words around a quotation."
    parts = ["%s: %s" % (rid, "; ".join("\u201c%s\u201d" % x for x in heads))
             for rid, heads in sorted(gone.items())]
    return "The last line records sentences leaving the words around a quotation - " + " | ".join(parts)


def sentences_note_zh():
    """The Chinese page says the same thing the English one says about departed sentences."""
    try:
        lines = [json.loads(l) for l in open(HISTORY, encoding="utf-8") if l.strip()]
    except (OSError, ValueError):
        lines = []
    if not lines:
        return "\u5c1a\u65e0\u5386\u53f2\u884c\uff0c\u5f15\u6587\u5468\u56f4\u6ca1\u6709\u88ab\u8bb0\u4e0b\u7684\u53e5\u5b50\u3002"
    gone = lines[-1].get("sentences_gone") or {}
    if not gone:
        return ("\u672b\u884c\u672a\u8bb0\u5f55\u4efb\u4f55\u53e5\u5b50\u4ece\u5f15\u6587\u5468\u56f4"
                "\u6d88\u5931\u3002")
    parts = ["%s\uff1a%s" % (rid, "\uff1b".join("\u201c%s\u201d" % x for x in heads))
             for rid, heads in sorted(gone.items())]
    return ("\u672b\u884c\u8bb0\u4e0b\u4e86\u4ece\u5f15\u6587\u5468\u56f4\u6d88\u5931\u7684"
            "\u53e5\u5b50\u2014\u2014" + " | ".join(parts))


def sentences(text):
    """The sentences in a stretch of prose, whitespace collapsed.

    A 300-character window is a fingerprint of a paragraph, not of a claim: if the sentence that
    qualified the quotation is deleted and another one is added, the fingerprint says "moved" and
    nothing more. Splitting first is what lets a report say which sentence went.
    """
    out = []
    for part in SENTENCE_SPLIT.split(squash(text or "")):
        part = part.strip()
        if part:
            out.append(part)
    return out


def sentence_moves(before, after):
    """The sentences present before and absent now, and the reverse.

    Compared as whole sentences, not as a diff of characters: a sentence that was reworded is a
    removal plus an addition, which is exactly the claim a reader has to be able to check.
    """
    was, now = sentences(before), sentences(after)
    gone = [x for x in was if x not in now]
    came = [x for x in now if x not in was]
    return ([x[:SENTENCE_CUT] for x in gone], [x[:SENTENCE_CUT] for x in came])


def context_change(before, after):
    """What the rewritten span was, and what it is now.

    A fingerprint can only say "this moved". Keeping the words too turns that into a sentence a
    reader can check against the page: the text that disappeared and the text that replaced it. The
    common prefix and suffix are dropped, so what is reported is the part that actually differs.
    """
    before = before or ""
    after = after or ""
    head = 0
    while head < len(before) and head < len(after) and before[head] == after[head]:
        head += 1
    tail = 0
    while (tail < len(before) - head and tail < len(after) - head
           and before[len(before) - 1 - tail] == after[len(after) - 1 - tail]):
        tail += 1
    gone = before[head:len(before) - tail]
    came = after[head:len(after) - tail]
    lost, gained = sentence_moves(before, after)
    return {"removed": gone[:200], "added": came[:200],
            "chars_removed": len(gone), "chars_added": len(came),
            "sentences_removed": lost, "sentences_added": gained}


def body_verdict(was_body, was_route, r):
    """Whether the page's bytes moved, and whether the two readings can be compared at all.

    Same page, two routes: the raw file and the api envelope that wraps it. A fingerprint taken one
    way and compared against the other reports a change that happened in the reader. So a move only
    counts between readings taken the same way; the first reading, and a reading whose route changed,
    say so instead of claiming movement.
    """
    if not was_body:
        return False, False
    if was_route is None:
        return False, False  # a reading from before routes were recorded is a first reading
    if was_route != r.get("body_route"):
        return False, True
    return r.get("body_sha256") != was_body, False


def lost_since(before, r):
    """Did something the last reading found disappear in this one?"""
    return any(before.get(k) is True and r.get(k) is not True
               for k in ("anchor_found", "quote_found", "quote_alternative_found"))



def probe():
    """Measure each row's URL and rewrite rows.json with the result."""
    doc = load_rows()
    for r in doc["rows"]:
        result = None
        used = None
        err = None
        routes = [r["url"]]
        if r.get("url_mirror"):
            routes.append(r["url_mirror"])
        for route in routes:
            result = None
            for attempt in (1, 2):
                try:
                    result = fetch_once(route)
                    used = route
                    break
                except Exception as e:
                    err = e
                    if attempt == 1:
                        time.sleep(5)
            if result is not None:
                break
        try:
            status, body, raw, raw_route = result
        except Exception:
            r["reachable"] = False
            r["status"] = getattr(err, "code", type(err).__name__)
            # A failed fetch says nothing about the page. Carrying the old "found" flags over as if
            # today had looked at the page is the table telling a reader something it did not see.
            r["unmeasured_reason"] = "http" if getattr(err, "code", None) else "network"
            r["last_good"] = {"date": r.get("read_date"),
                              "anchor_found": r.get("anchor_found"),
                              "quote_found": r.get("quote_found"),
                              "quote_verbatim": r.get("quote_verbatim"),
                              "quote_spans_wrap": r.get("quote_spans_wrap"),
                              "quote_word_bounded": r.get("quote_word_bounded"),
                              "quote_sentence_start": r.get("quote_sentence_start"),
                              "quote_alternative_found": r.get("quote_alternative_found"),
                              "quote_alternative_word_bounded": r.get("quote_alternative_word_bounded"),
                              "gap_word_count": r.get("gap_word_count"),
                              "gap_quotable_count": r.get("gap_quotable_count")}
            for k in ("anchor_found", "quote_found", "quote_word_bounded", "quote_sentence_start",
                      "quote_alternative_found", "quote_alternative_word_bounded"):
                r[k] = None
            r["measured_via"] = None
        else:
            r["reachable"] = 200 <= status < 400
            r["status"] = status
            r["measured_via"] = used
            before = {k: r.get(k) for k in ("anchor_found", "quote_found",
                                            "quote_alternative_found")}
            was_body = r.get("body_sha256")
            was_route = r.get("body_route")
            read_page(r, body, raw, raw_route)
            # A phrase that was on the page yesterday and is not there now is a claim that the page
            # changed. It is also what a half-delivered body looks like: on 2026-12-05 one api fetch
            # came back without in-toto's THRESHOLD and a re-fetch minutes later found it, so the
            # table published "their page no longer says it" about a page that had never moved.
            # Absence is a claim, so absence is what gets a second look before it is written down.
            if lost_since(before, r):
                time.sleep(3)
                again = None
                try:
                    again = fetch_once(used)
                except Exception:
                    again = None
                if again and 200 <= again[0] < 400:
                    second = dict(r)
                    read_page(second, again[1], again[2], again[3])
                    if not lost_since(before, second):
                        for k in ("anchor_found", "anchor_verbatim", "anchor_spans_wrap",
                                  "quote_found", "quote_verbatim", "quote_spans_wrap",
                                  "quote_word_bounded", "quote_sentence_start",
                                  "quote_opens_after", "quote_alternative_found",
                                  "quote_alternative_verbatim",
                                  "quote_alternative_spans_wrap",
                                  "quote_alternative_word_bounded", "gap_word_count",
                                  "gap_quotable_count", "gap_quotable_samples"):
                            r[k] = second[k]
                        r["refetch"] = "a second fetch found what the first said was gone"
                    else:
                        r["refetch"] = "two fetches agreed the phrase is gone"
                else:
                    r["refetch"] = "the phrase is gone and the confirming fetch failed"
            else:
                r["refetch"] = None
            # the reading date is the date this measurement happened, not the date the row was written
            r["read_date"] = time.strftime("%Y-%m-%d", time.localtime())
            r["measured_at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime())
            was_ctx = r.get("quote_context_sha256")
            was_ctx_text = r.get("quote_context_text")
            moved, basis = body_verdict(was_body, was_route, r)
            r["body_moved"] = moved
            r["body_basis_changed"] = basis
            same_route = basis is False and was_route is not None and was_route == r.get("body_route")
            r["context_moved"] = bool(was_ctx) and same_route and bool(
                r.get("quote_context_sha256")) and r["quote_context_sha256"] != was_ctx
            r["context_window"] = CONTEXT_CHARS if r.get("quote_context_text") else None
            r["context_change"] = (context_change(was_ctx_text, r.get("quote_context_text"))
                                   if r["context_moved"] else None)
            # A page that differs from itself two seconds later did not get edited; it is generated.
            # docs.rs served a crate page whose bytes moved 19 characters between two reads and moved
            # back, which is a build counter, not a rewrite. A byte difference on such a page is not
            # evidence that the other work changed anything, and the row has to say which it is.
            r["dynamic_check"] = None
            r["quote_flaps"] = False
            if r["body_moved"]:
                time.sleep(DYNAMIC_WAIT)
                try:
                    again = fetch_once(used)
                except Exception:
                    again = None
                if again and 200 <= again[0] < 400:
                    stable = dict(r)
                    read_page(stable, again[1], again[2], again[3])
                    r["dynamic_check"] = {
                        "first": r.get("body_sha256"),
                        "second": stable.get("body_sha256"),
                        "same_seconds_apart": stable.get("body_sha256") == r.get("body_sha256"),
                        "wait_seconds": DYNAMIC_WAIT,
                        "quote_found_second": stable.get("quote_found"),
                    }
                    r["page_is_dynamic"] = not r["dynamic_check"]["same_seconds_apart"]
                    # If the sentence we quote is present in one read and gone in the next, neither
                    # reading may be published as the state of the page.
                    r["quote_flaps"] = bool(
                        stable.get("quote_found") != r.get("quote_found"))
                else:
                    r["dynamic_check"] = {"first": r.get("body_sha256"), "second": None,
                                          "same_seconds_apart": None,
                                          "wait_seconds": DYNAMIC_WAIT,
                                          "quote_found_second": None}
                    r["page_is_dynamic"] = None
            else:
                r["page_is_dynamic"] = False
            if r["body_basis_changed"]:
                r["refetch"] = r.get("refetch") or (
                    "read by a different route than the last time, so the two fingerprints are not "
                    "compared")
            r["unmeasured_reason"] = None
            r["last_good"] = None
        print("%-12s %-5s anchor=%-5s %s" % (r["id"], r["status"], r.get("anchor_found"), r["url"]))
    doc["read_on"] = max(r["read_date"] for r in doc["rows"])
    doc["bodies_moved"] = sorted(r["id"] for r in doc["rows"] if r.get("body_moved"))
    doc["contexts_moved"] = sorted(r["id"] for r in doc["rows"] if r.get("context_moved"))
    doc["dynamic_pages"] = sorted(r["id"] for r in doc["rows"] if r.get("page_is_dynamic"))
    with open(ROWS, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1, ensure_ascii=False)
        f.write("\n")
    record(doc)
    return doc


# The fields a "reading" is. The digest is computed over exactly these, and the list of rows that
# moved is computed over exactly these: if the digest changes, at least one row moved, and a row that
# moved cannot hide behind an unchanged digest. Before this, the digest covered refetch text that the
# moved-list did not, so a probe could change the digest while reporting "0 readings moved".
# Lines written before this version compared a shorter list than they digested, so a digest could
# move with no row named. Those lines are already published and are not rewritten; the rule is
# enforced between lines that both declare this version, and the page says from where it holds.
READING_KEYS_VERSION = 2
READING_KEYS = ("id", "reachable", "quote_found", "quote_verbatim", "quote_alternative_found",
                "quote_alternative_verbatim", "anchor_found", "unmeasured_reason", "refetch")


def revision_note(lines=None):
    """Say, on the page, which rows have had their quoted sentence changed since it was first read."""
    if lines is None:
        with open(HISTORY, encoding="utf-8") as f:
            lines = [json.loads(x) for x in f.read().splitlines() if x.strip()]
    counts = (lines[-1].get("quote_revisions") or {}) if lines else {}
    if not counts:
        return "No row's quoted sentence has changed since it was first recorded."
    return ("Rows whose quoted sentence has changed since it was first recorded: %s."
            % ", ".join("%s (%d)" % (k, int(v)) for k, v in sorted(counts.items())))


def revision_note_zh(lines=None):
    if lines is None:
        with open(HISTORY, encoding="utf-8") as f:
            lines = [json.loads(x) for x in f.read().splitlines() if x.strip()]
    counts = (lines[-1].get("quote_revisions") or {}) if lines else {}
    if not counts:
        return "\u81ea\u9996\u6b21\u8bb0\u5f55\u4ee5\u6765\uff0c\u6ca1\u6709\u4efb\u4f55\u4e00\u884c\u7684\u5f15\u6587\u88ab\u6539\u8fc7\u3002"
    return ("\u81ea\u9996\u6b21\u8bb0\u5f55\u4ee5\u6765\u5f15\u6587\u88ab\u6539\u8fc7\u7684\u884c\uff1a%s\u3002"
            % "\u3001".join("%s\uff08%d\u6b21\uff09" % (k, int(v)) for k, v in sorted(counts.items())))


def summary_lines(doc):
    """What the table adds up to, computed from the rows rather than written by hand.

    Twenty-four prose blocks tell a reader nothing about shape: which layers are crowded, which gap
    kinds recur, how many quotations actually mention the gap they are used for. This block is
    recomputed from rows.json on every render, and the checker requires the page to carry it exactly,
    so a hand-edited figure cannot drift away from the data it summarises.
    """
    rows = doc["rows"]
    out = ["| count | what is counted |", "|---|---|"]
    out.append("| %d | works in the table |" % len(rows))
    for layer in LAYERS:
        out.append("| %d | in the %s layer |" % (sum(1 for r in rows if r["layer"] == layer), layer))
    out.append("| %d | whose quotation mentions the gap it is used for |"
               % sum(1 for r in rows if quote_mentions_gap(r)))
    out.append("| %d | whose quotation does not |"
               % sum(1 for r in rows if not quote_mentions_gap(r)))
    out.append("| %d | measured only after collapsing line breaks (quote or passed-over sentence) |"
               % sum(1 for r in rows if r.get("quote_spans_wrap")
                     or r.get("quote_alternative_spans_wrap")))
    out.append("| %d | read through a route other than the url cited |"
               % sum(1 for r in rows if r.get("measured_via")
                     and r.get("measured_via") != r.get("url")))
    for aspect in sorted(ASPECTS):
        n = sum(1 for r in rows if r.get("unsupported_aspect") == aspect)
        if n:
            out.append("| %d | cannot be supported for %s |" % (n, aspect))
    return out


def not_mentioning_line(doc):
    """Which rows quote a sentence that never names the gap the sentence is used for.

    A count alone lets a reader assume the seven are the obscure ones. Naming them costs one line and
    makes the claim inspectable: each row can be opened and checked against its own quotation.
    """
    misses = sorted((r["id"], r.get("unsupported_aspect") or "?") for r in doc["rows"]
                    if not quote_mentions_gap(r))
    if not misses:
        return "No row quotes a sentence that fails to mention the gap it is used for."
    return ("The %d rows whose quotation does not mention the gap it is used for: %s."
            % (len(misses), ", ".join("%s (%s)" % m for m in misses)))


NOT_MENTIONING_CUT = 120


def _misses(doc):
    return sorted((r for r in doc["rows"] if not quote_mentions_gap(r)), key=lambda r: r["id"])


def _short_quote(row):
    text = squash(row.get("quote") or "")
    if not text:
        return "(no sentence recorded for this row)"
    text = text.replace(chr(124), chr(92)+chr(124))
    if len(text) <= NOT_MENTIONING_CUT:
        return text
    return text[:NOT_MENTIONING_CUT].rstrip() + "\u2026"


def not_mentioning_block(doc):
    """Print those sentences whole, so nothing about them has to be taken on trust or fetched."""
    rows = _misses(doc)
    if not rows:
        return []
    out = []
    for r in rows:
        text = squash(r.get("quote") or "")
        if not text:
            out.append("- **%s** (%s) \u2014 no sentence was recorded for this row"
                       % (r["id"], r.get("unsupported_aspect") or "?"))
            continue
        out.append("- **%s** (%s), %d characters \u2014 \u201c%s\u201d"
                   % (r["id"], r.get("unsupported_aspect") or "?", len(text), text))
    return out


def not_mentioning_block_zh(doc):
    rows = _misses(doc)
    if not rows:
        return []
    out = []
    for r in rows:
        text = squash(r.get("quote") or "")
        if not text:
            out.append("- **%s**\uff08%s\uff09\u2014 \u8be5\u884c\u6ca1\u6709\u8bb0\u5f55\u5f15\u6587"
                       % (r["id"], r.get("unsupported_aspect") or "?"))
            continue
        out.append("- **%s**\uff08%s\uff09\uff0c%d \u5b57\u2014\u2014\u201c%s\u201d"
                   % (r["id"], r.get("unsupported_aspect") or "?", len(text), text))
    return out


def not_mentioning_line_zh(doc):
    misses = sorted((r["id"], r.get("unsupported_aspect") or "?") for r in doc["rows"]
                    if not quote_mentions_gap(r))
    if not misses:
        return "\u6ca1\u6709\u4efb\u4f55\u4e00\u884c\u7684\u5f15\u6587\u63d0\u4e0d\u5230\u5b83\u88ab\u7528\u6765\u652f\u6491\u7684\u7f3a\u53e3\u3002"
    return ("\u5f15\u6587\u63d0\u4e0d\u5230\u5b83\u6240\u652f\u6491\u7f3a\u53e3\u7684 %d \u884c\uff1a%s\u3002"
            % (len(misses), "\u3001".join("%s\uff08%s\uff09" % m for m in misses)))


def summary_lines_zh(doc):
    """The same counts in the Chinese page's words.

    The two pages are read by different people, and a summary that exists in only one of them is a
    summary half the readers do not have. The numbers come from the same rows, so the two blocks can
    be compared line by line.
    """
    rows = doc["rows"]
    out = ["| \u6570\u91cf | \u7edf\u8ba1\u7684\u662f\u4ec0\u4e48 |", "|---|---|"]
    out.append("| %d | \u8868\u5185\u4f5c\u54c1 |" % len(rows))
    zh_layer = {"upstream": "\u4e0a\u6e38", "peer": "\u540c\u4f34",
                "downstream": "\u4e0b\u6e38", "adjacent": "\u5468\u8fb9"}
    for layer in LAYERS:
        out.append("| %d | %s\u5c42 |" % (
            sum(1 for r in rows if r["layer"] == layer), zh_layer[layer]))
    out.append("| %d | \u5f15\u6587\u672c\u8eab\u63d0\u5230\u4e86\u5b83\u88ab\u7528\u6765\u652f\u6491\u7684\u7f3a\u53e3 |"
               % sum(1 for r in rows if quote_mentions_gap(r)))
    out.append("| %d | \u5f15\u6587\u6ca1\u6709\u63d0\u5230 |"
               % sum(1 for r in rows if not quote_mentions_gap(r)))
    out.append("| %d | \u53ea\u80fd\u5728\u6298\u53e0\u6362\u884c\u540e\u624d\u5bf9\u5f97\u4e0a\u539f\u6587 |"
               % sum(1 for r in rows if r.get("quote_spans_wrap")
                     or r.get("quote_alternative_spans_wrap")))
    out.append("| %d | \u8d70\u4e86\u4e0e\u6240\u5f15 url \u4e0d\u540c\u7684\u8def\u7ebf |"
               % sum(1 for r in rows if r.get("measured_via")
                     and r.get("measured_via") != r.get("url")))
    for aspect in sorted(ASPECTS):
        n = sum(1 for r in rows if r.get("unsupported_aspect") == aspect)
        if n:
            out.append("| %d | \u4e0d\u80fd\u7528\u6765\u652f\u6301\uff1a%s |" % (n, aspect))
    return out


def history_note(lines=None):
    """How much of the history was written under the present rule.

    The page says the digest rule holds "between lines that declare it", which leaves the reader to
    work out how many such lines there are. Counting them here means the sentence on the page can be
    checked against the file instead of trusted.
    """
    if lines is None:
        try:
            lines = [ln for ln in (open(HISTORY, encoding="utf-8").read() or "").split("\n")
                     if ln.strip()]
        except OSError:
            return None
    parsed = []
    for ln in lines:
        try:
            parsed.append(json.loads(ln))
        except ValueError:
            return None
    total = len(parsed)
    new = sum(1 for p in parsed if p.get("reading_keys") == READING_KEYS_VERSION)
    return ("Of the %d lines recorded so far, %d %s that field list and %d %s written before it."
            % (total, new, "declares" if new == 1 else "declare",
               total - new, "was" if total - new == 1 else "were"))


def history_note_zh(lines=None):
    """The same count, in the Chinese page's words.

    The two pages are separate documents, and a reader of one should not have to open the other to
    learn how far back the digest rule reaches.
    """
    note = history_note(lines)
    if not note:
        return None
    import re as _re
    nums = [int(x) for x in _re.findall(r"\d+", note)]
    total, new, old = nums[0], nums[1], nums[2]
    return ("\u5df2\u8bb0\u5f55 %d \u884c\uff0c\u5176\u4e2d %d \u884c\u6309\u73b0\u884c\u5b57\u6bb5\u8868\u6bd4\u8f83\uff0c"
            "%d \u884c\u5199\u5728\u8be5\u89c4\u5219\u4e4b\u524d\u3002" % (total, new, old))


def schema_gap(widths, width):
    """Whether an older readings list can be compared with today's, field by field.

    A list that gained a column compares unequal to every row, so comparing anyway reports the whole
    table as having moved. That is the table inventing a change out of its own bookkeeping, and it has
    to say "not comparable" instead.
    """
    return bool(widths) and widths != {width}


def reading_tuple(r):
    return tuple(str(r.get(k)) for k in READING_KEYS)


QUOTE_SHA_CHARS = 10


def quote_shas(rows):
    """A short fingerprint of the sentence each row claims to quote.

    The readings tuple records whether a sentence was found, not which sentence. A row whose quote
    was reworded therefore leaves the tuple untouched and the history says nothing moved while the
    claim on the page changed. Fingerprinting the words is the difference between "still found" and
    "still the same sentence".
    """
    out = {}
    for r in rows:
        text = squash(r.get("quote") or "")
        out[r["id"]] = hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()[:QUOTE_SHA_CHARS] if text else None
    return out


def alt_shas(rows):
    """Same treatment for the sentence the row passed over: it is cited in the page too."""
    out = {}
    for r in rows:
        text = squash(r.get("quote_alternative") or "")
        out[r["id"]] = hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()[:QUOTE_SHA_CHARS] if text else None
    return out


def alts_reworded(before, rows):
    was = (before or {}).get("alt_sha") or {}
    if not was:
        return []
    now = alt_shas(rows)
    return sorted(k for k in now if k in was and was[k] != now[k])


def ctx_shas(rows):
    """The words around the quotation, fingerprinted: a rewritten paragraph is a different claim."""
    out = {}
    for r in rows:
        text = squash(r.get("quote_context_text") or "")
        out[r["id"]] = hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()[:QUOTE_SHA_CHARS] if text else None
    return out


def ctx_sentence_index(rows):
    """Every row's surroundings, kept as sentences with a short fingerprint and a short head.

    A fingerprint of a paragraph can only say "moved", and a fingerprint of a sentence can only say
    "this one is gone" to someone who can also show which sentence it was. Keeping both means a
    history line can name the sentence a later reader can no longer fetch.
    """
    out = {}
    for r in rows:
        pairs = []
        for x in sentences(r.get("quote_context_text") or ""):
            pairs.append([hashlib.sha256(x.encode("utf-8", "replace")).hexdigest()[:QUOTE_SHA_CHARS],
                          x[:HISTORY_HEAD]])
        out[r["id"]] = pairs
    return out


def sentences_gone(before, rows):
    """The sentences the last line recorded that the present surroundings no longer contain."""
    was = (before or {}).get("ctx_sentences") or {}
    if not was:
        return {}
    now = ctx_sentence_index(rows)
    out = {}
    for rid, pairs in was.items():
        if rid not in now:
            continue
        have = {p[0] for p in now[rid]}
        gone = [p[1] for p in pairs if p[0] not in have]
        if gone:
            out[rid] = gone
    return out


def sentences_gone_unmarked(last, rows):
    """Rows that lost a sentence while their line did not record the surroundings as moved."""
    gone = sentences_gone(last, rows)
    marked = set((last or {}).get("contexts_rewritten") or ())
    return sorted(k for k in gone if k not in marked)


def contexts_rewritten(before, rows):
    was = (before or {}).get("ctx_sha") or {}
    if not was:
        return []
    now = ctx_shas(rows)
    return sorted(k for k in now if k in was and was[k] != now[k])


def revision_counts(before, rows):
    """How often each row's quoted sentence has changed since it was first recorded."""
    counts = dict((before or {}).get("quote_revisions") or {})
    was = (before or {}).get("quote_sha") or {}
    now = quote_shas(rows)
    for k in now:
        if k in was and was[k] != now[k]:
            counts[k] = int(counts.get(k, 0)) + 1
    return counts


def quotes_reworded(before, rows):
    """Rows whose quoted sentence differs from the one the previous line carried."""
    was = (before or {}).get("quote_sha") or {}
    if not was:
        return []
    now = quote_shas(rows)
    return sorted(k for k in now if k in was and was[k] != now[k])


def reading_digest(rows):
    """A fingerprint of what each row was found to be, not of how it was written.

    The prose can be edited freely; this digest moves only when a measurement moves, which is what
    makes it usable as the thing a history line has to agree with.
    """
    flat = [[r.get(k) for k in READING_KEYS] for r in rows]
    flat.sort(key=lambda x: str(x[0]))
    return hashlib.sha256(json.dumps(flat, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def line_hash(obj):
    """The hash a history line's successor has to name.

    Canonical over the parsed object, so it survives the file being read back, and computed over
    every field including `prev` - which is what makes a deletion or an edit in the middle of the
    file visible instead of silent.
    """
    return hashlib.sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def record(doc):
    """Append one line to competitors/history.jsonl: what today's probe found, and what moved.

    A table that only ever shows its present state cannot be asked "did this change", and a row can
    quietly revert to an older reading without anything going red. Each probe therefore writes a
    line, and the checker refuses a rows.json whose digest disagrees with the last line. Each line
    also names the hash of the line before it, so the file is a chain: an entry removed or edited in
    the middle breaks every link after it.
    """
    rows = doc["rows"]
    prev = None
    prev_raw = None
    try:
        with open(HISTORY, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    prev_raw = line.strip()
                    prev = json.loads(prev_raw)
    except OSError:
        prev = None
    moved = []
    schema = None
    if prev:
        before = {d[0]: tuple(str(x) for x in d) for d in prev.get("readings", [])}
        width = len(reading_tuple(rows[0])) - 1 if rows else 0
        widths = {len(v) - 1 for v in before.values()}
        if schema_gap(widths, width):
            # A readings list that gained a column cannot be compared field by field with the older
            # one. Comparing anyway reports every row as moved, which is the table inventing a change
            # out of its own bookkeeping.
            schema = ("the readings list changed shape (%s columns before, %d now), so this line "
                      "cannot be compared field by field with the one before"
                      % (", ".join(str(w) for w in sorted(widths)), width))
        else:
            for r in rows:
                was = before.get(r["id"])
                now = reading_tuple(r)[1:]
                if was and was[1:] != now:
                    moved.append(r["id"])
    prev_ids = set(d[0] for d in (prev or {}).get("readings", []))
    now_ids = set(r["id"] for r in rows)
    line = {
        "at": time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime()),
        "date": time.strftime("%Y-%m-%d", time.localtime()),
        "rows": len(rows),
        "digest": reading_digest(rows),
        "verbatim": {
            "quote": sum(1 for r in rows if r.get("quote_verbatim")),
            "passed_over": sum(1 for r in rows if r.get("quote_alternative_verbatim")),
            "anchor": sum(1 for r in rows if r.get("anchor_verbatim")),
        },
        "wrapped": {name: sum(1 for r in rows if r.get(k)) for k, name in WRAP_PARTS},
        "unmeasured": [r["id"] for r in rows if r.get("unmeasured_reason")],
        "moved_since_previous": moved,
        "quote_sha": quote_shas(rows),
        "alt_sha": alt_shas(rows),
        "quotes_reworded": quotes_reworded(prev, rows) if prev else [],
        "alts_reworded": alts_reworded(prev, rows) if prev else [],
        "quote_revisions": revision_counts(prev, rows) if prev else {},
        "ctx_sha": ctx_shas(rows),
        "ctx_sentences": ctx_sentence_index(rows),
        "sentences_gone": sentences_gone(prev, rows) if prev else {},
        "contexts_rewritten": contexts_rewritten(prev, rows) if prev else [],
        "rows_added": sorted(now_ids - prev_ids) if prev else [],
        "rows_removed": sorted(prev_ids - now_ids) if prev else [],
        "readings_schema": schema,
        "reading_keys": READING_KEYS_VERSION,
        "bodies_moved": sorted(r["id"] for r in rows if r.get("body_moved")),
        "contexts_moved": sorted(r["id"] for r in rows if r.get("context_moved")),
        "prev": line_hash(prev) if prev else None,
        "readings": [[r["id"], r.get("reachable"), r.get("quote_found"), r.get("quote_verbatim"),
                      r.get("quote_alternative_found"), r.get("quote_alternative_verbatim"),
                      r.get("anchor_found")] for r in rows],
    }
    with open(HISTORY, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(line, ensure_ascii=False, sort_keys=True) + "\n")
    if schema:
        print("history: %d rows, digest %s, readings not compared (%s)"
              % (line["rows"], line["digest"], schema))
        return None
    print("history: %d rows, digest %s, %d readings moved, %d pages changed their bytes, "
          "%d quotations now sit in rewritten surroundings, %d pages change on their own"
          % (line["rows"], line["digest"], len(moved), len(line["bodies_moved"]),
             len(line["contexts_moved"]),
             sum(1 for r in rows if r.get("page_is_dynamic"))))


HEADS = {
    "upstream": "## Upstream: the specifications this repository reviews",
    "peer": "## Peers: other assurance instruments, the things that would grade us",
    "downstream": "## Downstream: implementations that would consume a finding",
    "adjacent": "## Adjacent: research lineage, where the ideas came from",
}


KIND_ZH = {"sentence": "\u6574\u53e5", "run": "\u7247\u6bb5"}

BODY_NOTICE = "their page changed since the last reading, and the quotation still stands"
CTX_NOTICE = "the words around our quotation were rewritten since the last reading"
DYN_NOTICE = "two reads seconds apart already differ, so its bytes change on their own and a byte difference is not evidence of an edit"
FLAP_NOTICE = "the quotation itself was there in one read and absent in the next, so its presence cannot be trusted either way"
# How long the second read waits. It is written into the row and into the page, because "we looked
# twice" means nothing without the interval: two seconds rules out a build counter, not a page that
# redraws every minute.
DYNAMIC_WAIT = 2
STABLE_NOTICE = "a second read seconds later found the same bytes, so the change persists"


def zh_block(doc=None):
    """The quote table the Chinese page carries, written from the same rows as the English page."""
    doc = load_rows() if doc is None else doc
    out = [
        ZH_BEGIN,
        "",
        "## \u4ed6\u4eec\u7684\u539f\u8bdd\uff08\u673a\u5668\u751f\u6210\uff0c\u4e0d\u624b\u6539\uff09",
        "",
        "\u4e0b\u8868\u7531 `competitors/check.py --render-zh` \u4ece `competitors/rows.json` \u76f4\u63a5\u5199\u51fa\uff0c"
        "\u6bcf\u4e00\u884c\u7684\u5f15\u6587\u90fd\u662f\u82f1\u6587\u9875\u540c\u4e00\u884c\u7684\u540c\u4e00\u6bb5\u539f\u8bdd\uff0c"
        "\u5b57\u6570\u4e0e\u300c\u6574\u53e5/\u7247\u6bb5\u300d\u4e5f\u4e00\u5b57\u4e0d\u6539\u3002\u8bd1\u6587\u4e0d\u5728\u8fd9\u91cc\uff1a"
        "\u4e00\u65e6\u8bd1\u4e00\u53e5\uff0c\u5c31\u5f97\u6709\u4eba\u5bf9\u7740\u539f\u6587\u6838\u5bf9\uff0c\u800c\u6211\u4eec\u6ca1\u6709\u8fd9\u4e2a\u4eba\u3002",
        "",
        "| 工作 | 层 | 引文类型 | 字数 | 引文前面印着什么 | 原话（英文） | 同时放弃的另一句 | 放弃它的理由（机器可查的缺陷码） | 为什么选这句不选那句 | 不能用它来支持什么（缺口码） | 引文是否真的提到该能力 | 引文里指向该缺口的短语 | 这句话支持哪半句、不支持哪半句 |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    note = history_note_zh()
    if note:
        out.append(note)
        out.append("")
    out.append("\u4e0b\u9762\u7684\u6570\u91cf\u4ece `competitors/rows.json` \u91cd\u7b97\uff0c"
               "\u9875\u9762\u9010\u884c\u4e0e\u6570\u636e\u5bf9\u8d26\uff1a")
    out.append("")
    out.extend(summary_lines_zh(doc))
    out.append("")
    out.append(revision_note_zh())
    out.append("")
    out.append(sentences_note_zh())
    out.append("")
    out.append("引文里出现的全大写名称，以及页面自己说它指什么：")
    out.append("")
    out.append("| 名称 | 引用它的行 | 页面怎么说 |")
    out.append("|---|---|---|")
    out.extend(glossary_lines_zh(doc))
    out.append("")
    out.append(glossary_note_zh(doc))
    out.append("")
    out.append(window_note_zh(doc))
    out.append("")
    out.append(block_note_zh(doc))
    out.append("")
    out.append(limits_block_zh(doc))
    out.append(limits_agree_note_zh(doc))
    out.append(row_sites_note_zh(doc))
    out.append(backing_note_zh(doc))
    out.append(map_coverage_note_zh(doc))
    out.append(label_note_zh(doc))
    out.append(label_evidence_note_zh(doc))
    out.append(schema_note_zh(doc))
    out.append(quote_length_note_zh(doc))
    out.append(edge_note_zh(doc))
    out.append(pin_note_zh(doc))
    out.append(place_note_zh(doc))
    out.append("")
    out.append(aspect_note_zh(doc))
    out.append("")
    out.append(depth_note_zh(doc))
    out.append("")
    out.append(thin_note_zh(doc))
    out.append("")
    out.append(partial_note_zh(doc))
    out.append("")
    out.append(stitch_note_zh(doc))
    out.append("")
    out.append(kind_note_zh(doc))
    out.append("")
    out.append(heading_note_zh(doc))
    out.append("")
    out.append(halves_note_zh(doc))
    out.append("")
    out.append(join_note_zh(doc))
    out.append("")
    out.append(not_mentioning_line_zh(doc))
    out.append("")
    out.extend(not_mentioning_block_zh(doc))
    out.append("")
    for r in doc["rows"]:
        d = r.get("quote_alternative_defect") or {}
        out.append("| %s | %s | %s | %d | …%s | “%s” | “%s” | %s%s | %s | %s | %s | “%s” | %s |" % (
            r["work"], r["layer"], KIND_ZH.get(r.get("quote_kind"), "?"),
            len(str(r.get("quote") or "")), str(r.get("quote_opens_after") or ""),
            str(r.get("quote") or ""), str(r.get("quote_alternative") or ""),
            d.get("code") or "?", ("（%s）" % d["token"]) if d.get("token") else "",
            str(r.get("quote_choice") or ""),
            str(r.get("unsupported_aspect") or ""),
            "提到" if quote_mentions_gap(r) else "没有提到",
            str(r.get("gap_link") or ""),
            str(r.get("quote_supports") or "")))
    out.append(closes_note_zh(doc))
    out.append("")
    out.append(ZH_END)
    return "\n".join(out)


def render_zh(doc=None):
    doc = load_rows() if doc is None else doc
    block = zh_block(doc)
    text = open(ZH_PAGE, encoding="utf-8").read()
    if ZH_BEGIN in text and ZH_END in text:
        pre = text[:text.index(ZH_BEGIN)]
        post = text[text.index(ZH_END) + len(ZH_END):]
        text = pre + block + post
    else:
        text = text.rstrip("\n") + "\n\n" + block + "\n"
    with open(ZH_PAGE, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print("wrote %d quotes into %s" % (len(doc["rows"]), os.path.relpath(ZH_PAGE, ROOT)))


def render(doc=None):
    doc = load_rows() if doc is None else doc
    out = [
        "# Works this repository compares itself to",
        "",
        "Generated by `competitors/check.py --render` from `competitors/rows.json`. Do not edit by hand.",
        "",
        "Every row carries a link, a read date measured by `--probe`, a label from a six-word "
        "vocabulary, and the column this page exists for: **what we lack**. A row that cannot name "
        "something the other work has and we do not is refused by the checker.",
        "",
        "`verified_by` is `us` on every row. No author of these works has read this table, so nothing "
        "here is a statement from them about us.",
        "",
        "A page can be rewritten around the sentence we quote from it: the words we cite still sit "
        "there, and nothing in a readings-based comparison moves. So each fetch also records a "
        "fingerprint of the body, and a row whose bytes changed is marked **%s** even when the "
        "quotation still stands. A fingerprint counts only between readings taken the same way: the "
        "raw file and the api envelope wrapped around it are one page read twice, and comparing them "
        "would report a change in our reader rather than on their page, so a row whose route changed "
        "is not compared and says so. A whole-page fingerprint cannot say which part moved, so the "
        "words immediately around each quotation are fingerprinted too: a quotation that still stands "
        "in a rewritten paragraph is a different claim about the same words, and is marked **%s**. "
        "A fingerprint of a paragraph is still not a statement about which words went, so when those "
        "surroundings change the row names the sentences that are gone, and a row that reports removed "
        "characters without naming one is refused: deleting the sentence that qualified a quotation "
        "cannot read as a shorter paragraph. "
        "A generated page differs from itself between two reads, so a change to one is not evidence "
        "that the other work edited anything: every row whose bytes moved is fetched again %d seconds "
        "later, and is marked either **%s** or that the change persists. That interval is stated "
        "because two reads prove little without it: %d seconds rules out a build counter, not a page "
        "that redraws every minute. This reading found %d of %d "
        "pages changed since the previous one, of which %d still contain our quotation, %d quotations "
        "whose surroundings were rewritten, and %d pages that change on their own."
        % (BODY_NOTICE, CTX_NOTICE, DYNAMIC_WAIT, DYN_NOTICE, DYNAMIC_WAIT,
           len(doc.get("bodies_moved") or ()), len(doc["rows"]),
           sum(1 for r in doc["rows"] if r.get("body_moved") and r.get("quote_found")),
           len(doc.get("contexts_moved") or ()), len(doc.get("dynamic_pages") or ())),
        "",
        "Each probe appends one line to `competitors/history.jsonl`: the date, how many rows were "
        "read, which of them moved since the line before, and a digest of the readings. Each line "
        "also names the hash of the line before it, so a line edited or removed in the middle breaks "
        "every link after it. The checker refuses this page if its readings disagree with the last "
        "line, so a row cannot move back to an older reading without a probe recording it. A chain "
        "alone says nothing about its end, so the checker also compares the file with the previous "
        "commit: a working copy that is not an extension of it is refused, and lines cut off the end "
        "cannot pass as a shorter history. The digest and the list of rows that moved are computed "
        "over the same fields, so a digest that changes must name at least one row that moved; the "
        "checker refuses a line where the two disagree. Lines written before that rule digested a "
        "wider field list than they compared; they are left exactly as published, and the rule holds "
        "between lines that declare it. When the readings list itself gains a column, the line says "
        "the two are not comparable and names no row: comparing a narrower list with a wider one "
        "would report the whole table as moved, which is the table inventing a change out of its own "
        "bookkeeping. Each line also records the sentences on either side of every quotation, with a "
        "short fingerprint and its first words, so a sentence that leaves is named in the line where "
        "it left and not only in a live comparison: a later reader cannot fetch the sentence the page "
        "has already dropped. The two pages are compared on those words, not on how many there are: "
        "a Chinese page that retranslated or shortened a departed sentence is refused, because the "
        "same sentence has to read the same on both.",
        "",
    ]
    note = history_note()
    if note:
        out.append(note)
        out.append("")
    out.append("What the twenty-four rows add up to, recomputed from `competitors/rows.json`:")
    out.append("")
    out.extend(summary_lines(doc))
    out.append("")
    out.append(revision_note())
    out.append("")
    out.append(sentences_note())
    out.append("")
    out.append("Abbreviations that appear inside our quotations, and what the page itself says they "
               "stand for:")
    out.append("")
    out.append("| name | rows that quote it | what the page says it stands for |")
    out.append("|---|---|---|")
    out.extend(glossary_lines(doc))
    out.append("")
    out.append(glossary_note(doc))
    out.append("")
    out.append(window_note(doc))
    out.append("")
    out.append(block_note(doc))
    out.append("")
    out.append(limits_block(doc))
    out.append(limits_agree_note(doc))
    out.append(row_sites_note(doc))
    out.append(backing_note(doc))
    out.append(map_coverage_note(doc))
    out.append(label_note(doc))
    out.append(label_evidence_note(doc))
    out.append(schema_note(doc))
    out.append(quote_length_note(doc))
    out.append(edge_note(doc))
    out.append(pin_note(doc))
    out.append(place_note(doc))
    out.append("")
    out.append(aspect_note(doc))
    out.append("")
    out.append(depth_note(doc))
    out.append("")
    out.append(thin_note(doc))
    out.append("")
    out.append(partial_note(doc))
    out.append("")
    out.append(stitch_note(doc))
    out.append("")
    out.append(closes_note(doc))
    out.append("")
    out.append(kind_note(doc))
    out.append("")
    out.append(heading_note(doc))
    out.append("")
    out.append(halves_note(doc))
    out.append("")
    out.append(join_note(doc))
    out.append("")
    out.append(not_mentioning_line(doc))
    out.append("")
    out.extend(not_mentioning_block(doc))
    out.append("")
    for layer in LAYERS:
        rows = [r for r in doc["rows"] if r["layer"] == layer]
        out.append(HEADS[layer])
        out.append("")
        for r in rows:
            note = ""
            if r.get("unmeasured_reason"):
                note = (" — %s (%s on %s); every reading below is from that date, not from today"
                        % (NOT_TODAY, r["unmeasured_reason"], r.get("read_date")))
            via = r.get("measured_via")
            if via and via != r.get("url"):
                note += " — measured via %s" % _host(via)
            if r.get("body_moved"):
                note += " — %s" % BODY_NOTICE
                dc = r.get("dynamic_check") or {}
                if r.get("page_is_dynamic"):
                    note += "; %s" % DYN_NOTICE
                elif dc.get("same_seconds_apart"):
                    note += "; %s" % STABLE_NOTICE
                if r.get("quote_flaps"):
                    note += "; %s" % FLAP_NOTICE
            if r.get("context_moved"):
                note += " — %s" % CTX_NOTICE
                cc = r.get("context_change") or {}
                if cc.get("chars_added") or cc.get("chars_removed"):
                    note += ("; it now reads \u201c%s\u201d where it read \u201c%s\u201d"
                             % (cc.get("added") or "(nothing)", cc.get("removed") or "(nothing)"))
                lost = cc.get("sentences_removed") or []
                if lost:
                    note += ("; the %d sentence%s that went: %s"
                             % (len(lost), "" if len(lost) == 1 else "s",
                                "; ".join("\u201c%s\u201d" % x for x in lost)))
            if r.get("quote_spans_wrap") or r.get("quote_alternative_spans_wrap") or r.get("anchor_spans_wrap"):
                note += " — %s: %s" % (WRAP_NOTICE, ", ".join(wrap_parts(r)))
            out.append("- **%s** — %s, read %s — <%s> — we lack: %s%s"
                       % (r["work"], r["label"], r["read_date"], r["url"], r["what_we_lack"], note))
            out.append("  - what they specify: %s" % r["what_they_specify"])
            _add = r.get("what_we_add")
            if isinstance(_add, dict) and _add.get("station"):
                out.append("  - what this bench runs that they do not: **%s** (`%s`) — %s"
                           % (_add["station"], _add.get("command", ""), _add.get("what", "")))
            _kw = str(r.get("unsupported_aspect") or "")
            if _kw in CLOSES:
                out.append("  - what would close this gap: %s (who could bring it: %s)"
                           % (CLOSES[_kw][0], CLOSES[_kw][1]))
            if r.get("quote"):
                out.append("  - in their words (%s): \"%s\"" % (r.get("quote_kind"), r["quote"]))
                out.append("  - the page prints, immediately before it: \"%s\"" % r.get("quote_opens_after"))
                out.append("  - also on that page, and passed over: \"%s\"" % r.get("quote_alternative"))
                d = r.get("quote_alternative_defect") or {}
                out.append("  - what is wrong with it, from the closed list: %s%s"
                           % (d.get("code"), (" (%s)" % d["token"]) if d.get("token") else ""))
                out.append("  - why this one and not that one: %s" % r.get("quote_choice"))
                out.append("  - what that quote does and does not support: %s" % r.get("quote_supports"))
                out.append("  - what it cannot be used to support, from the closed list: %s"
                           % r.get("unsupported_aspect"))
                out.append("  - the phrase in that quote which speaks to the gap: \"%s\" - and the quote "
                           "itself %s that capability" % (r.get("gap_link"),
                                                          "does mention" if quote_mentions_gap(r)
                                                          else "does not mention"))
                if not quote_mentions_gap(r):
                    out.append("    the page names it %s time(s), in %s whole sentence(s) that open after a "
                               "stop - measured, not argued (probe)"
                               % (r.get("gap_word_count"), r.get("gap_quotable_count")))
                    if r.get("gap_quotable_count"):
                        out.append("    why none of those is about the gap, from the closed list: %s"
                                   % r.get("abstention_reason"))
                        for s in (r.get("gap_quotable_samples") or ()):
                            out.append("    one of them, verbatim: \"%s\"" % s)
        out.append("")
    with open(PAGE, "w", encoding="utf-8") as f:
        f.write("\n".join(out).rstrip("\n") + "\n")
    print("rendered %d rows into %s" % (len(doc["rows"]), os.path.relpath(PAGE, ROOT)))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--probe", action="store_true")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--render-zh", action="store_true")
    ap.add_argument("--rows", default=None,
                    help="check another rows.json, so a station can hand this script a broken table")
    ap.add_argument("--report", default=None,
                    help="read station results from this file instead of acceptance_report.json; a "
                         "battery that is still running passes its own results, so a row cannot "
                         "rest on a green report from an earlier run")
    a = ap.parse_args(argv)
    if a.report:
        global REPORT_OVERRIDE
        REPORT_OVERRIDE = a.report
    if a.rows:
        global ROWS_OVERRIDE
        ROWS_OVERRIDE = a.rows
    if a.selftest:
        return selftest()
    if a.probe:
        probe()
    if a.render:
        render()
    if a.render_zh:
        render_zh()
        return 0
    bad = problems()
    if action_log_skipped:
        # A pair the determinism rule set aside is printed, not silently treated as a pass: a reader
        # has to be able to see that the comparison did not happen and why.
        for n, cmd in action_log_skipped:
            print("skip row %s of %r: the run read a file an earlier run of the same command wrote, "
                  "so the two are not the same experiment" % (n, cmd))
    if a.check and bad:
        for b in bad:
            print("FAIL " + b)
        return 2
    for r in load_rows()["rows"]:
        print("%-12s %-11s %-12s %s" % (r["id"], r["layer"], r["label"], r["what_we_lack"][:64]))
    for b in bad:
        print("note " + b)
    return 0


def selftest():
    c = {}
    doc = load_rows()
    # The self-test asks whether the table is well formed, not whether the bench is green today.
    # A peer row's claim rests on a station passing, and a run that is red for an unrelated reason
    # would otherwise make the table look malformed. So the fixtures below read a stub in which
    # every station the bench defines passed; the real run is judged by the station, not here.
    stub = os.path.join(ROOT, "_acc", "selftest_all_pass.json")
    os.makedirs(os.path.dirname(stub), exist_ok=True)
    json.dump({"stations": [{"station": n, "ok": True} for n in bench_stations()]},
              open(stub, "w", encoding="utf-8"), ensure_ascii=False)
    global REPORT_OVERRIDE
    REPORT_OVERRIDE = stub
    c["the_file_passes"] = problems() == []
    c["all_four_layers_have_a_row"] = all(
        any(r["layer"] == l for r in doc["rows"]) for l in LAYERS)
    dropped = json.loads(json.dumps(doc))
    dropped["rows"] = [r for r in dropped["rows"] if r["layer"] != "peer"]
    c["a_layer_with_no_rows_is_caught"] = bool(problems(dropped))
    bad_layer = json.loads(json.dumps(doc))
    bad_layer["rows"][0]["layer"] = "somewhere"
    c["an_invented_layer_is_caught"] = bool(problems(bad_layer))
    empty = json.loads(json.dumps(doc))
    empty["rows"][0]["what_we_lack"] = "nothing"
    c["a_row_that_lacks_nothing_is_caught"] = bool(problems(empty))
    short = json.loads(json.dumps(doc))
    short["rows"][0]["what_we_lack"] = "less"
    c["a_lack_too_short_to_name_an_artifact_is_caught"] = bool(problems(short))
    dead = json.loads(json.dumps(doc))
    dead["rows"][0]["reachable"] = False
    c["a_row_nobody_measured_is_caught"] = bool(problems(dead))
    no_anchor = json.loads(json.dumps(doc))
    no_anchor["rows"][0]["anchor"] = ""
    c["a_row_with_no_anchor_is_caught"] = bool(problems(no_anchor))
    bad_anchor = json.loads(json.dumps(doc))
    bad_anchor["rows"][0]["anchor_found"] = False
    c["an_anchor_absent_from_the_page_is_caught"] = bool(problems(bad_anchor))
    short_q = json.loads(json.dumps(doc))
    short_q["rows"][0]["quote"] = "too short"
    c["a_quote_shorter_than_eighty_characters_is_caught"] = bool(problems(short_q))
    lost_q = json.loads(json.dumps(doc))
    lost_q["rows"][0]["quote_found"] = False
    c["a_quote_not_on_the_page_is_caught"] = bool(problems(lost_q))
    cut = json.loads(json.dumps(doc))
    cut["rows"][0]["quote_word_bounded"] = False
    c["a_quote_cut_mid_word_is_caught"] = bool(problems(cut))
    open_end = json.loads(json.dumps(doc))
    open_end["rows"][0]["quote"] = "A run of the page that never comes to a stop before"
    c["a_quote_that_does_not_end_at_a_stop_is_caught"] = bool(problems(open_end))
    unmarked = json.loads(json.dumps(doc))
    unmarked["rows"][0]["quote_kind"] = ""
    c["a_quote_of_unstated_kind_is_caught"] = bool(problems(unmarked))
    vague = json.loads(json.dumps(doc))
    vague["rows"][0]["quote_supports"] = "It supports everything the row says and proves the row."
    c["a_row_whose_quote_supports_everything_is_caught"] = bool(problems(vague))
    one_sided = json.loads(json.dumps(doc))
    one_sided["rows"][0]["quote_supports"] = ("It supports the claim that the draft defines an "
                                              "attenuation invariant and a verification algorithm.")
    c["a_row_that_never_says_what_the_quote_does_not_cover_is_caught"] = bool(problems(one_sided))
    empty_sup = json.loads(json.dumps(doc))
    empty_sup["rows"][0]["quote_supports"] = ""
    c["a_row_with_no_quote_supports_is_caught"] = bool(problems(empty_sup))
    bad_label = json.loads(json.dumps(doc))
    bad_label["rows"][0]["label"] = "Mostly"
    c["an_invented_label_is_caught"] = bool(problems(bad_label))
    not_us = json.loads(json.dumps(doc))
    not_us["rows"][0]["verified_by"] = "author"
    c["a_claim_of_author_verification_is_caught"] = bool(problems(not_us))
    no_url = json.loads(json.dumps(doc))
    no_url["rows"][0]["url"] = "https://example.invalid/none"
    c["a_link_missing_from_the_page_is_caught"] = bool(problems(no_url))
    stale = json.loads(json.dumps(doc))
    stale["rows"][0]["read_date"] = "2027-01-01"
    c["a_read_date_the_page_does_not_carry_is_caught"] = bool(problems(stale))
    bad_map = json.loads(json.dumps(doc))
    bad_map["rows"][0]["maps"] = {"scope_widens": "Excellent"}
    c["an_invented_mapping_label_is_caught"] = bool(problems(bad_map))
    hidden_open = json.loads(json.dumps(doc))
    hidden_open["rows"][0]["quote_opens_after"] = ""
    c["a_row_that_hides_what_precedes_its_quote_is_caught"] = bool(problems(hidden_open))
    mid_para = json.loads(json.dumps(doc))
    mid_para["rows"][0]["quote_sentence_start"] = False
    c["a_sentence_quote_that_opens_mid_paragraph_is_caught"] = bool(problems(mid_para))
    no_alt = json.loads(json.dumps(doc))
    no_alt["rows"][0]["quote_alternative"] = ""
    c["a_row_that_names_no_passed_over_sentence_is_caught"] = bool(problems(no_alt))
    bad_alt = json.loads(json.dumps(doc))
    bad_alt["rows"][0]["quote_alternative"] = "a sentence that this page never prints at all, forty char"
    c["a_passed_over_sentence_absent_from_the_page_is_caught"] = bool(problems(bad_alt))
    bad_code = json.loads(json.dumps(doc))
    bad_code["rows"][0]["quote_alternative_defect"] = {"code": "it_was_boring"}
    c["a_defect_outside_the_closed_list_is_caught"] = bool(problems(bad_code))
    false_claim = json.loads(json.dumps(doc))
    false_claim["rows"][0]["quote_alternative_defect"] = {"code": "other_system", "token": "OAuth"}
    c["a_defect_the_page_does_not_show_is_caught"] = bool(problems(false_claim))
    in_brackets = json.loads(json.dumps(doc))
    in_brackets["rows"][0]["quote"] = ("AIP specifies that check (attenuation is the point), and says "
                                       "the invariant holds at every hop.")
    in_brackets["rows"][0]["quote_alternative_defect"] = {"code": "no_consequence", "token": "attenuation"}
    c["a_consequence_word_that_lives_only_in_brackets_is_caught"] = bool(problems(in_brackets))
    bad_aspect = json.loads(json.dumps(doc))
    bad_aspect["rows"][0]["unsupported_aspect"] = "no_vibes"
    c["an_unsupported_aspect_outside_the_closed_list_is_caught"] = bool(problems(bad_aspect))
    aspect_without_gap = json.loads(json.dumps(doc))
    aspect_without_gap["rows"][0]["unsupported_aspect"] = "no_weights"
    c["an_aspect_the_row_never_calls_a_gap_is_caught"] = bool(problems(aspect_without_gap))
    link_outside = json.loads(json.dumps(doc))
    link_outside["rows"][0]["gap_link"] = "a phrase the chosen quote does not contain"
    c["a_gap_phrase_outside_the_quote_is_caught"] = bool(problems(link_outside))
    link_whole = json.loads(json.dumps(doc))
    link_whole["rows"][0]["gap_link"] = link_whole["rows"][0]["quote"]
    c["a_gap_phrase_that_is_the_whole_quote_is_caught"] = bool(problems(link_whole))
    link_label = json.loads(json.dumps(doc))
    tgt = next(r for r in link_label["rows"] if quote_mentions_gap(r))
    word = ASPECTS[tgt["unsupported_aspect"]][0]
    tgt["quote"] = ("The page keeps %s in view for every hop of the walk that it describes at "
                    "length, and the rest of this sentence is filler prose." % word)
    tgt["gap_link"] = "the rest of this sentence is filler prose"
    c["a_gap_phrase_that_names_a_neighbourhood_instead_of_the_gap_is_caught"] = any(
        "never says the gap word" in p for p in problems(link_label))
    taken = json.loads(json.dumps(doc))
    sampling = next(r for r in taken["rows"] if not quote_mentions_gap(r))
    sampling["gap_word_count"] = 1
    sampling["gap_quotable_count"] = 1
    sampling["gap_quotable_samples"] = ["A sentence of this page that never uses the gap word at all, "
                                        "though it runs long enough to be quoted."]
    sampling["abstention_reason"] = "word_incidental"
    c["a_sample_beside_an_abstention_that_does_not_use_the_gap_word_is_caught"] = any(
        "not the sentence being declined" in p for p in problems(taken))
    unmeasured = json.loads(json.dumps(doc))
    unmeasured["rows"][0]["gap_word_count"] = None
    unmeasured["rows"][0]["quote"] = "A sentence that says nothing about the capability the row admits lacking."
    c["an_unmeasured_abstention_is_caught"] = bool(problems(unmeasured))
    offered = json.loads(json.dumps(doc))
    quotable_row = next(r for r in offered["rows"] if not quote_mentions_gap(r))
    quotable_row["gap_word_count"] = 7
    quotable_row["gap_quotable_count"] = 3
    quotable_row["gap_quotable_samples"] = []
    quotable_row["abstention_reason"] = ""
    c["an_abstention_that_never_says_why_the_offered_sentences_will_not_do_is_caught"] = any(
        "why none of them is about the gap" in p for p in problems(offered))
    c["code_syntax_is_not_counted_as_a_quotable_sentence"] = count_quotable(
        "A viewer script sets runtime here. if(!script){script=document.createElement(`script`)} and "
        "runtime.selectLanguages picks a language.", ["runtime"]) == 0
    c["a_menu_dump_is_not_counted_as_a_quotable_sentence"] = count_quotable(
        "Navigation Docs Concepts Configuration Options Install SDK Client Playground Reporting "
        "Adopters Blog Pricing Settings Sign up Log in Documentation Setup Configure Deployment "
        "runtime runtime runtime and more runtime text that keeps running past eighty characters.",
        ["runtime"]) == 0
    alien = json.loads(json.dumps(doc))
    alien["rows"][0]["maps"] = {"authority_shifts": "Partial"}
    c["a_finding_that_does_not_exist_is_caught"] = bool(problems(alien))
    boast = json.loads(json.dumps(doc))
    boast["note"] = boast["note"] + " 首创"
    c["a_boast_is_caught"] = bool(problems(boast))
    stale_fetch = json.loads(json.dumps(doc))
    failed = stale_fetch["rows"][0]
    failed["last_good"] = {k: failed.get(k) for k in
                           ("anchor_found", "quote_found", "quote_word_bounded", "quote_sentence_start",
                            "quote_alternative_found", "quote_alternative_word_bounded",
                            "gap_word_count", "gap_quotable_count")}
    failed["last_good"]["date"] = failed["read_date"]
    failed["unmeasured_reason"] = "network"
    failed["reachable"] = False
    for k in ("anchor_found", "quote_found", "quote_word_bounded", "quote_sentence_start",
              "quote_alternative_found", "quote_alternative_word_bounded"):
        failed[k] = None
    c["a_failed_fetch_is_checked_against_the_reading_it_falls_back_on"] = (
        _effective(failed).get("quote_found") is True and failed.get("quote_found") is None)
    c["a_carried_reading_the_page_does_not_declare_is_caught"] = any(
        NOT_TODAY in p for p in problems(stale_fetch))
    no_good = json.loads(json.dumps(stale_fetch))
    no_good["rows"][0]["last_good"] = None
    c["a_failed_fetch_with_nothing_to_fall_back_on_is_caught"] = any(
        "claim nobody took" in p for p in problems(no_good))
    odd_reason = json.loads(json.dumps(stale_fetch))
    odd_reason["rows"][0]["unmeasured_reason"] = "too busy"
    c["a_reason_outside_the_closed_list_is_caught"] = any(
        "outside the closed list" in p for p in problems(odd_reason))
    wrapped = json.loads(json.dumps(doc))
    plain = next(r for r in wrapped["rows"] if r.get("quote_verbatim") is True)
    plain["quote_spans_wrap"] = True
    plain["quote_verbatim"] = False
    c["a_quote_on_the_page_only_after_collapsing_line_breaks_is_refused_unless_the_page_says_so"] = any(
        "line breaks are collapsed" in p for p in problems(wrapped))
    mirrored = json.loads(json.dumps(doc))
    mirrored["rows"][0]["url_mirror"] = "https://api.example.org/contents/x.md?ref=main"
    mirrored["rows"][0]["measured_via"] = "https://api.example.org/contents/x.md?ref=main"
    c["a_reading_taken_through_another_host_is_refused_unless_the_page_names_it"] = any(
        "measured through" in p for p in problems(mirrored))
    invented_via = json.loads(json.dumps(doc))
    invented_via["rows"][0]["measured_via"] = "https://somewhere.example/that/row.json"
    c["a_measurement_site_that_is_neither_the_url_nor_the_mirror_is_refused"] = any(
        "neither the cited url nor the mirror" in p for p in problems(invented_via))
    alt_wrap = json.loads(json.dumps(doc))
    clean_row = next(r for r in alt_wrap["rows"]
                     if r.get("quote_verbatim") and r.get("quote_alternative_verbatim"))
    clean_row["quote_alternative_spans_wrap"] = True
    clean_row["quote_alternative_verbatim"] = False
    c["a_passed_over_sentence_that_needed_a_wrap_collapsed_is_refused_unless_the_page_says_so"] = any(
        "passed-over sentence" in p for p in problems(alt_wrap))
    anc_wrap = json.loads(json.dumps(doc))
    anc_row = next(r for r in anc_wrap["rows"]
                   if r.get("quote_verbatim") and r.get("quote_alternative_verbatim"))
    anc_row["anchor_spans_wrap"] = True
    anc_row["anchor_verbatim"] = False
    c["an_anchor_that_needed_a_wrap_collapsed_is_refused_unless_the_page_says_so"] = any(
        "anchor" in p and "broken" not in p for p in problems(anc_wrap))
    # A page can be rewritten around the sentence we quote, and a readings-only comparison would
    # call that unchanged. The row carries a body fingerprint; a page that changed must say so on
    # its own line, and the history line has to agree with the rows about which pages moved.
    envelope = {"encoding": "base64", "content": base64.b64encode(
        b"a sentence the page really says").decode("ascii")}
    c["a_contents_api_envelope_is_read_as_the_page_it_wraps"] = (
        api_payload(json.dumps(envelope)) == "a sentence the page really says")
    c["a_plain_page_is_not_mistaken_for_an_envelope"] = api_payload("just a page") is None
    c["a_fingerprint_from_another_route_is_not_a_change"] = body_verdict(
        "aaaa", "raw", {"body_sha256": "bbbb", "body_route": "api-json"}) == (False, True)
    c["the_same_route_with_other_bytes_is_a_change"] = body_verdict(
        "aaaa", "raw", {"body_sha256": "bbbb", "body_route": "raw"}) == (True, False)
    c["the_first_fingerprint_is_not_a_change"] = body_verdict(
        None, None, {"body_sha256": "bbbb", "body_route": "raw"}) == (False, False)
    c["a_reading_from_before_routes_were_recorded_is_a_first_reading"] = body_verdict(
        "aaaa", None, {"body_sha256": "bbbb", "body_route": "raw"}) == (False, False)
    zh_sum = summary_lines_zh(doc)
    en_sum = summary_lines(doc)
    named = json.loads(json.dumps(doc))
    named["rows"][0]["quote"] = "a sentence about nothing in particular that names no capability at all"
    c["a_row_whose_quote_misses_its_gap_is_named"] = named["rows"][0]["id"] in (
        not_mentioning_line(named) or "")
    c["the_named_rows_match_the_count"] = (
        str(sum(1 for r in doc["rows"] if not quote_mentions_gap(r))) in not_mentioning_line(doc))
    shown = [r for r in _misses(doc)]
    printed = "\n".join(not_mentioning_block(doc))
    c["every_displayed_sentence_is_the_rows_own"] = bool(shown) and all(
        squash(r.get("quote") or "") in printed for r in shown)
    c["no_sentence_is_cut_short"] = bool(shown) and all(
        ("%d characters" % len(squash(r.get("quote") or ""))) in printed for r in shown)
    edited = json.loads(json.dumps(doc))
    target = [r for r in edited["rows"] if not quote_mentions_gap(r)][0]
    target["quote"] = "a sentence that has been replaced entirely"
    c["a_changed_quote_changes_what_the_block_shows"] = (
        any("a sentence that has been replaced entirely" in ln for ln in not_mentioning_block(edited)))
    reworded = json.loads(json.dumps(doc))
    reworded["rows"][0]["quote"] = reworded["rows"][0]["quote"] + " And one clause that was never there."
    c["a_reworded_sentence_is_seen_as_reworded"] = quotes_reworded(
        {"quote_sha": quote_shas(doc["rows"])}, reworded["rows"]) == [doc["rows"][0]["id"]]
    c["a_quote_edited_without_a_probe_is_refused"] = bool(problems(reworded))
    alt_edit = json.loads(json.dumps(doc))
    alt_edit["rows"][0]["quote_alternative"] = "A sentence that was never passed over."
    c["a_passed_over_sentence_edited_without_a_probe_is_refused"] = bool(problems(alt_edit))
    ctx_edit = json.loads(json.dumps(doc))
    ctx_edit["rows"][0]["quote_context_text"] = (ctx_edit["rows"][0].get("quote_context_text") or "") + " rewritten paragraph"
    c["rewritten_surroundings_are_seen"] = contexts_rewritten(
        {"ctx_sha": ctx_shas(doc["rows"])}, ctx_edit["rows"]) == [doc["rows"][0]["id"]]
    c["rewritten_surroundings_without_the_mark_are_refused"] = bool(problems(ctx_edit))
    c["unchanged_surroundings_are_not_called_rewritten"] = contexts_rewritten(
        {"ctx_sha": ctx_shas(doc["rows"])}, doc["rows"]) == []
    c["a_passed_over_sentence_reworded_is_named"] = alts_reworded(
        {"alt_sha": alt_shas(doc["rows"])}, alt_edit["rows"]) == [doc["rows"][0]["id"]]
    grown = json.loads(json.dumps(doc))
    grown["rows"][0]["quote"] = doc["rows"][0]["quote"] + " One more clause."
    counts = revision_counts({"quote_sha": quote_shas(doc["rows"]),
                              "quote_revisions": {doc["rows"][0]["id"]: 2}}, grown["rows"])
    c["a_second_rewording_raises_the_count"] = counts.get(doc["rows"][0]["id"]) == 3
    c["the_page_says_nothing_changed_when_nothing_has"] = "No row's quoted sentence has changed" in (
        revision_note([{"quote_revisions": {}}]))
    c["the_page_names_the_row_that_changed"] = (
        doc["rows"][0]["id"] in revision_note([{"quote_revisions": {doc["rows"][0]["id"]: 1}}]))
    c["a_row_that_never_changed_keeps_no_count"] = (
        revision_counts({"quote_sha": quote_shas(doc["rows"]), "quote_revisions": {}},
                        doc["rows"]) == {})
    c["an_unchanged_sentence_is_not_called_reworded"] = quotes_reworded(
        {"quote_sha": quote_shas(doc["rows"])}, doc["rows"]) == []
    c["a_new_row_is_not_called_reworded"] = quotes_reworded(
        {"quote_sha": quote_shas(doc["rows"][:3])}, doc["rows"]) == []
    lines = [json.loads(x) for x in open(HISTORY, encoding="utf-8").read().splitlines() if x.strip()]
    last, before = lines[-1], lines[-2]
    c["the_last_line_names_the_growth_it_saw"] = (
        "rows_added" in last and sorted(last.get("rows_added") or ()) == sorted(
            set(r["id"] for r in doc["rows"])
            - set(d[0] for d in (before.get("readings") or []))))
    c["the_two_summaries_count_the_same_numbers"] = (
        [ln.split("|")[1].strip() for ln in zh_sum[2:]] ==
        [ln.split("|")[1].strip() for ln in en_sum[2:]])
    c["the_zh_summary_names_every_number"] = all(ln.count("|") == 3 for ln in zh_sum)
    c["the_summary_counts_rows_not_prose"] = (
        "| %d | works in the table |" % len(doc["rows"]) in summary_lines(doc))
    moved_aspect = json.loads(json.dumps(doc))
    moved_aspect["rows"][0]["unsupported_aspect"] = "no_weights"
    c["a_changed_aspect_changes_the_summary"] = summary_lines(moved_aspect) != summary_lines(doc)
    c["the_line_count_says_how_many_predate_the_rule"] = history_note(
        ['{"reading_keys": 2}', '{"reading_keys": 2}', "{}"]
    ) == ("Of the 3 lines recorded so far, 2 declare that field list and 1 was written "
          "before it.")
    c["a_narrower_readings_list_is_not_compared"] = schema_gap({6}, 8) is True
    c["a_readings_list_of_the_same_width_is_compared"] = schema_gap({8}, 8) is False
    c["an_empty_history_is_not_a_schema_gap"] = schema_gap(set(), 8) is False
    moved_no_second = json.loads(json.dumps(doc))
    moved_no_second["rows"][0].update({"body_moved": True,
                                       "dynamic_check": {"same_seconds_apart": None},
                                       "page_is_dynamic": None})
    c["a_byte_change_without_a_second_read_is_refused"] = any(
        "without a second read" in p for p in problems(moved_no_second))
    flap = json.loads(json.dumps(doc))
    flap["rows"][0].update({"body_moved": True, "quote_flaps": True, "page_is_dynamic": True,
                            "dynamic_check": {"first": "aaaa", "second": "bbbb",
                                              "same_seconds_apart": False,
                                              "wait_seconds": DYNAMIC_WAIT,
                                              "quote_found_second": False}})
    c["a_quotation_that_comes_and_goes_is_refused_unless_the_page_says_so"] = any(
        "came and went" in p for p in problems(flap))
    ctx_row = json.loads(json.dumps(doc))
    ctx_row["rows"][0]["context_moved"] = True
    ctx_row["rows"][0]["quote_context_sha256"] = "0123456789abcdef"
    c["a_quotation_left_standing_in_a_rewritten_paragraph_is_refused_unless_the_page_says_so"] = any(
        "words around its quotation were rewritten" in p for p in problems(ctx_row))
    quoted_ban = json.loads(json.dumps(doc))
    quoted_ban["rows"][0]["quote"] = "we are conformance tested"
    c["quoting_a_page_that_says_conformance_is_not_our_claim"] = not any(
        "refuses to claim" in p for p in problems(quoted_ban))
    claimed_ban = json.loads(json.dumps(doc))
    claimed_ban["rows"][0]["what_we_lack"] = "conformance with their spec"
    c["claiming_conformance_in_our_own_words_is_still_refused"] = any(
        "refuses to claim" in p for p in problems(claimed_ban))
    a_row = dict(doc["rows"][0])
    b_row = dict(a_row)
    c["the_digest_ignores_wording_outside_a_reading"] = reading_digest(
        [dict(a_row)]) == reading_digest([dict(a_row, quote_choice="other words")])
    c["the_digest_moves_when_a_reading_moves"] = reading_digest(
        [dict(a_row, refetch=None)]) != reading_digest([dict(a_row, refetch="two fetches agreed")])
    c["the_moved_list_uses_the_same_fields_as_the_digest"] = (
        reading_tuple(dict(a_row, refetch=None))[1:] !=
        reading_tuple(dict(a_row, refetch="two fetches agreed"))[1:])
    c["an_appended_history_is_accepted"] = append_only_problem(
        "a\nb\n", "a\nb\nc\n") is None
    c["lines_cut_from_the_end_are_caught"] = "removed from the" in (
        append_only_problem("a\nb\nc\n", "a\nb\n") or "")
    c["a_rewritten_history_line_is_caught"] = "differs from the last commit" in (
        append_only_problem("a\nb\n", "a\nX\n") or "")
    c["what_changed_is_the_span_between_the_common_ends"] = {
        k: v for k, v in context_change("abcdef XYZ 123", "abcdef QQQ 123").items()
        if k in ("removed", "added", "chars_removed", "chars_added")} == {
        "removed": "XYZ", "added": "QQQ", "chars_removed": 3, "chars_added": 3}
    c["a_grown_paragraph_reports_only_the_new_words"] = context_change(
        "the record is signed", "the record is signed and anchored")["added"] == " and anchored"
    c["a_deleted_sentence_is_named_not_measured_in_characters"] = sentence_moves(
        "The record is signed. It is anchored every hour. The anchor is public.",
        "The record is signed. The anchor is public.")[0] == ["It is anchored every hour."]
    c["a_reworded_sentence_counts_as_one_out_and_one_in"] = sentence_moves(
        "The record is signed.", "The record gets signed.") == (
        ["The record is signed."], ["The record gets signed."])
    idx_before = {"ctx_sentences": ctx_sentence_index([{
        "id": "a", "quote_context_text": "The record is signed. It is anchored every hour."}])}
    c["a_sentence_recorded_and_now_absent_is_named"] = sentences_gone(
        idx_before, [{"id": "a", "quote_context_text": "The record is signed. The anchor is public."}]
    ) == {"a": ["It is anchored every hour."]}
    c["a_sentence_still_present_is_not_reported_gone"] = sentences_gone(
        idx_before, [{"id": "a", "quote_context_text": "The record is signed. It is anchored every hour."}]
    ) == {}
    c["a_sentence_going_while_the_line_says_nothing_is_caught"] = sentences_gone_unmarked(
        dict(idx_before, contexts_rewritten=[]),
        [{"id": "a", "quote_context_text": "The record is signed. The anchor is public."}]) == ["a"]
    c["a_sentence_going_where_the_line_says_so_is_not_refused"] = sentences_gone_unmarked(
        dict(idx_before, contexts_rewritten=["a"]),
        [{"id": "a", "quote_context_text": "The record is signed. The anchor is public."}]) == []
    c["a_line_that_says_its_readings_are_incomparable_is_not_refused_for_its_digest"] = (
        digest_rule({"reading_keys": READING_KEYS_VERSION, "digest": "a", "readings_schema": "x"},
                    {"reading_keys": READING_KEYS_VERSION, "digest": "b", "readings_schema": "x"})
        == [])
    c["a_digest_moving_with_no_row_named_is_still_refused"] = bool(
        digest_rule({"reading_keys": READING_KEYS_VERSION, "digest": "a"},
                    {"reading_keys": READING_KEYS_VERSION, "digest": "b"}))
    en_line = EN_DEPARTURE + " - a: \u201cIt is anchored every hour.\u201d"
    zh_line = ZH_DEPARTURE + "\u2014a\uff1a\u201cIt is anchored every hour.\u201d"
    c["two_pages_naming_the_same_sentence_agree"] = pages_name_the_same_sentences(
        en_line, zh_line) == []
    c["two_pages_saying_no_sentence_left_agree"] = pages_name_the_same_sentences(
        EN_NO_DEPARTURE + ".", ZH_NO_DEPARTURE + "\u3002") == []
    c["one_page_saying_none_while_the_other_names_one_is_caught"] = bool(
        pages_name_the_same_sentences(EN_NO_DEPARTURE + ".",
                                      ZH_DEPARTURE + "\u2014a\uff1a\u201cIt is anchored every hour.\u201d"))
    c["a_page_naming_a_different_sentence_is_caught"] = bool(pages_name_the_same_sentences(
        en_line, ZH_DEPARTURE + "\u2014a\uff1a\u201cIt is anchored once a day.\u201d"))
    c["a_seam_that_cuts_a_clause_is_caught"] = bool(
        join_looks_broken(["records that already exist: what a", "privileged MCP tool call decided"]))
    c["a_seam_at_a_full_stop_is_not"] = join_looks_broken(["a full stop.", "Next one"]) == []
    c["a_broken_seam_is_named_with_its_own_words"] = (
        "records: what a \u2016 privileged call" in join_note({"rows": [
            {"id": "x", "quote_parts": ["records: what a", "privileged call"]}]}))
    c["a_clean_seam_is_reported_as_none"] = (
        "None of the 1 cut quotations" in join_note({"rows": [
            {"id": "x", "quote_parts": ["a full stop.", "Next one"]}]}))
    c["a_heading_seam_is_not_judged_by_the_clause_rule"] = (
        "1 cut by a heading are not judged this way" in join_note({"rows": [
            {"id": "x", "quote_parts": ["Feature flags", "body"],
             "quote_heading_between": ["Feature flags"]}]}))
    _d = {"rows": [{"id": "a", "unsupported_aspect": "k1", "page_blocks": 1},
                   {"id": "b", "unsupported_aspect": "k2", "page_blocks": 9,
                    "quote_parts": ["x", "y"], "quote_heading_between": ["h"]}]}
    c["the_index_counts_the_same_rows_as_the_paragraphs"] = (
        limits_index(_d)[0].startswith("1 rows sit on a page with fewer than three markup blocks")
        and "2 of 2 gap kinds rest on a single row: k1, k2" in limits_index(_d)[1]
        and "1 of them by a heading: b" in limits_index(_d)[2])
    _s = {"rows": [{"id": "a", "url": "https://x.org/p?q=1"}, {"id": "b", "url": "https://x.org/p?q=2"},
                   {"id": "c", "url": "https://y.net/z"}]}
    _b1 = {"rows": [{"id": "a", "verified_by": "us"}, {"id": "b", "verified_by": "us"}]}
    _b2 = {"rows": [{"id": "a", "verified_by": "us"}, {"id": "b", "verified_by": "a reviewer"}]}
    _b3 = {"rows": [{"id": "a", "verified_by": "us"}, {"id": "b"}]}
    _m = {"rows": [{"id": "a", "maps": {"x": "Partial", "y": "Conceptual"}}, {"id": "b"}]}
    _l = {"rows": [{"id": "a", "label": "Partial"}, {"id": "b", "label": "Partial"},
                   {"id": "c", "label": "Unsupported"}, {"id": "d"}]}
    _le = {"rows": [{"id": "a", "label": "Partial", "gap_word_count": 5},
                    {"id": "a2", "label": "Partial", "gap_word_count": 50},
                    {"id": "b", "label": "Unsupported", "gap_word_count": 300, "maps": {"x": "Partial"}},
                    {"id": "c", "label": "Unsupported", "gap_word_count": 10}]}
    _sc = {"rows": [{"id": "a", "read_date": "2026-01-01", "x": 1},
                    {"id": "b", "read_date": "2026-01-02", "y": 2}]}
    _q = {"rows": [{"id": "a", "quote": "x" * 50}, {"id": "b", "quote": "y" * 200},
                   {"id": "c", "quote": "z" * 100}]}
    c["a_short_quotation_is_counted_as_short"] = (
        "from 50 to 200 characters, the middle one being 100" in quote_length_note(_q)
        and "2 of 3 rows quote fewer than 120 characters" in quote_length_note(_q)
        and "a, c" in quote_length_note(_q))
    _e = {"rows": [{"id": "s", "quote": "A whole sentence.", "quote_kind": "sentence",
                     "quote_sentence_start": True, "quote_block_breaks": 0},
                   {"id": "r1", "quote": "**A run that still reads as one sentence.**", "quote_kind": "run",
                    "quote_sentence_start": False, "quote_opens_after": "## Description",
                    "quote_block_breaks": 0},
                   {"id": "r2", "quote": "wid, and it stops mid-sentence", "quote_kind": "run"}]}
    c["the_three_reasons_a_mark_says_run_are_all_counted"] = (
        "2 of 3 stop at a full stop" in edge_note(_e)
        and "1 run past one" in edge_note(_e)
        and "r2 fail one of those tests" in edge_note(_e)
        and "r1 are opened by the page after something other than a stop" in edge_note(_e)
        and "2 / 3 行停在句号上" in edge_note_zh(_e))
    c["a_mark_that_calls_a_heading_a_sentence_is_caught_by_the_same_rule"] = (
        kind_should_be(_e["rows"][1])[0] == "run"
        and "## Description" not in str(kind_should_be(_e["rows"][0])[1]))
    _p = {"rows": [{"id": "a", "url": "https://www.rfc-editor.org/rfc/rfc9396"},
                   {"id": "b", "url": "https://slsa.dev/"},
                   {"id": "c", "url": "https://docs.rs/crate/touchstone-cli/0.3.0"}]}
    c["a_version_in_a_url_is_counted_and_named_as_a_string"] = (
        "2 of 3 URLs name a version" in pin_note(_p)
        and "a, c" in pin_note(_p)
        and "The other 1 name none (b)" in pin_note(_p)
        and "2 / 3 个网址带着版本号" in pin_note_zh(_p)
        and "still only a string" in pin_note(_p))
    _pl = {"rows": [{"id": "a", "url": "https://x.org/p", "anchor": "attenuation", "quote": "attenuation is",
                     "body_chars": 1200},
                    {"id": "b", "url": "https://x.org/p#s2", "anchor": "narrowing", "body_chars": 50},
                    {"id": "c", "url": "https://x.org/q", "quote": "nothing"}]}
    c["a_citation_that_points_at_a_place_is_told_apart"] = (
        "1 of 3 addresses carry a fragment" in place_note(_pl)
        and "1,200 characters" in place_note(_pl)
        and "for 1 of 3 rows that word already" in place_note(_pl)
        and "1 row carries no such word at all (c)" in place_note(_pl)
        and "1 / 3 个地址的网址里带 # 指到页内某处" in place_note_zh(_pl))
    c["two_dates_are_not_called_one_timestamp"] = (
        len(row_schema(_sc)[0]) == 4
        and "2026-01-01 (1 rows), 2026-01-02 (1 rows)" in schema_note(_sc)
        and "one timestamp" not in schema_note(_sc))
    c["overlapping_spans_are_called_overlapping"] = (
        "Partial 2 rows (map 0, words between the quotation and the gap sentence 5-50)" in label_evidence_note(_le)
        and "Unsupported 2 rows (map 1, words between the quotation and the gap sentence 10-300)"
        in label_evidence_note(_le)
        and "The spans overlap" in label_evidence_note(_le))
    c["a_row_with_no_label_is_named_as_unlabelled"] = (
        "Partial 2, Unsupported 1" in label_note(_l)
        and "1 row carries no label" in label_note(_l)
        and label_tally(_l).get("") == 1)
    c["an_unmapped_row_is_counted_as_unmapped"] = (
        "1 of the 2 rows carry a mapping" in map_coverage_note(_m)
        and "2 mapped cells" in map_coverage_note(_m)
        and "Conceptual 1, Partial 1" in map_coverage_note(_m)
        and map_coverage(_m)[1] == 2 and map_coverage(_m)[0] == ["a"])
    c["one_answer_is_named_as_one_answer"] = (
        "has only ever held that one value" in backing_note(_b1)
        and "2 distinct answers" in backing_note(_b2)
        and "do not say who stands behind" in backing_note(_b3))
    c["two_rows_from_one_site_are_counted_as_one_site"] = (
        len(row_sites(_s)[0]) == 2 and len(row_sites(_s)[1]) == 3
        and "read from 2 distinct sites and 3 distinct documents" in row_sites_note(_s)
        and "largest single site carries 2 rows (x.org: a, b)" in row_sites_note(_s)
        and "no two rows share a document" in row_sites_note(_s))
    c["a_number_dropped_from_one_language_is_caught"] = (
        limits_agree(_d)[2] == []
        and limits_numbers("4 rows and 5 kinds") == ["4", "5"]
        and limits_numbers("4 rows") != limits_numbers("4 rows and 5 kinds"))
    c["the_index_does_not_stop_at_the_first_three"] = (
        len(limits_index(_d)) >= 5 and "the largest cut being" in limits_index(_d)[3])
    c["a_kind_on_one_row_is_named_as_thin"] = (
        "1 of 2 kinds rest on a single row" in aspect_note({"rows": [
            {"id": "a", "unsupported_aspect": "k1"}, {"id": "b", "unsupported_aspect": "k2"},
            {"id": "c", "unsupported_aspect": "k2"}]}))
    c["a_kind_on_several_rows_is_counted_with_them"] = (
        "k2 rests on 2 rows (b, c)" in aspect_note({"rows": [
            {"id": "a", "unsupported_aspect": "k1"}, {"id": "b", "unsupported_aspect": "k2"},
            {"id": "c", "unsupported_aspect": "k2"}]}))
    _h = chr(10).join([json.dumps({"ctx_sha": {"a": "x", "b": "y"}}),
                       json.dumps({"ctx_sha": {"a": "z"}})])
    c["reading_depth_counts_the_lines_that_name_a_row"] = reading_depth(_h) == {"a": 2, "b": 1}
    c["a_row_read_once_is_listed_by_name"] = (
        "1 have been read once only (b)" in depth_note({"rows": [{"id": "a"}, {"id": "b"}]}, _h))
    c["an_uniform_depth_says_it_tells_nothing_apart"] = (
        "tells nothing apart" in depth_note({"rows": [{"id": "a"}, {"id": "b"}]},
                                            chr(10).join([json.dumps({"ctx_sha": {"a": "x", "b": "y"}}),
                                                          json.dumps({"ctx_sha": {"a": "x", "b": "y"}})])))
    c["a_page_with_one_block_is_named"] = (
        "1 of 2 rows come from a page with fewer than three" in thin_note({"rows": [
            {"id": "x", "page_blocks": 1}, {"id": "y", "page_blocks": 9}]}))
    c["a_page_with_structure_is_not_excused"] = (
        "at least three markup blocks" in thin_note({"rows": [{"id": "y", "page_blocks": 9}]}))
    _bt3 = "before\n\nHeading words\n\nafter"
    c["the_halves_are_the_same_text_cut_at_the_boundary"] = (
        "\n\n".join(p for p in _bt3.split("\n\n")) == _bt3)
    c["the_heading_words_between_are_read_off_the_text"] = heading_between(
        _bt3, [None, "p", "h2"], ["before", "Heading words", "after"], 0, len(_bt3)) == ["Heading words"]
    c["a_plain_paragraph_boundary_puts_no_heading_between"] = heading_between(
        _bt3, [None, "p", "p"], ["before", "Heading words", "after"], 0, len(_bt3)) == []
    _t, _k, _b = block_read("<ul><li>one</li><li>two</li></ul>")
    c["a_heading_boundary_is_counted_as_one"] = (
        "1 of those rows cross a boundary where the page closed a heading"
        in kind_note({"rows": [{"quote_block_kinds": ["h2"]}]}))
    c["the_block_reading_names_the_tag_that_closed_the_block"] = _t == "one\n\ntwo" and _k[1] == "li"
    c["a_newline_in_the_source_is_not_a_block"] = block_text("<p>one\ntwo\nthree</p>") == "one two three"
    c["a_br_is_named_as_a_br"] = block_read("<p>one<br>two</p>")[1][1] == "br"
    c["the_tags_inside_a_quote_are_read_off_the_text"] = block_kinds(
        "a\n\nb\n\nc", [None, "p", "li"], 0, len("a\n\nb\n\nc")) == ["p", "li"]
    c["a_quote_inside_one_block_crosses_nothing"] = paragraph_breaks("alpha beta gamma") == 0
    c["a_quote_cut_by_a_block_boundary_is_counted"] = paragraph_breaks("alpha\n\nbeta") == 1
    _bt = "alpha beta\n\ngamma delta\n\nepsilon zeta"
    c["a_window_in_the_middle_of_a_block_reports_what_it_cut"] = window_edges(_bt, 6, 17)["left_chars"] == 6
    c["a_window_that_starts_a_block_cut_nothing"] = window_edges(_bt, 12, 20)["left_chars"] == 0
    c["a_window_that_ends_the_text_cuts_nothing_after"] = window_edges(_bt, 12, len(_bt))["right_whole"] is True
    c["the_quoted_text_has_no_paragraph_in_it_at_all"] = paragraph_breaks(
        page_text("<p>one</p><p>two</p>")) == 0
    c["the_block_reading_keeps_the_blocks"] = block_text("<p>one</p><p>two</p>") == "one\n\ntwo"
    c["an_inline_tag_does_not_make_a_block"] = block_text("<p>one <b>bold</b> line</p>") == "one bold line"
    c["paragraph_breaks_are_counted_where_the_page_put_them"] = paragraph_breaks(
        "one line\n\ntwo line\n \t\nthree") == 2
    c["the_page_says_the_old_count_could_only_be_zero"] = (
        "can only ever give zero" in block_note({"rows": [{"context_paragraph_breaks": 0}]}))
    c["a_row_the_block_read_missed_is_counted_as_missing"] = (
        "1 row could not be read" in block_note({"rows": [
            {"context_paragraph_breaks": None}]}))
    c["a_window_without_a_break_counts_zero"] = paragraph_breaks("one line\nwrapped") == 0
    c["a_window_cut_by_the_page_edge_is_counted"] = "1 of 2 rows record a window cut short" in window_note(
        {"rows": [{"id": "a", "quote_context_text": "x" * 400,
                   "context_truncated": {"left": True, "right": False}},
                  {"id": "b", "quote_context_text": "y" * 600,
                   "context_truncated": {"left": False, "right": False}}]})
    c["a_short_window_with_no_edge_named_is_refused"] = any(
        "no page edge cut it" in p for p in problems(
            dict(json.loads(json.dumps(doc)), rows=[dict(doc["rows"][0], quote_context_text="z" * 200,
                                                          context_truncated={"left": False,
                                                                             "right": False})])))
    c["the_glossary_states_the_window_it_is_true_of"] = (
        str(CONTEXT_CHARS) in glossary_note({"rows": [{"id": "a", "quote": "",
                                                       "context_window": CONTEXT_CHARS}]})
        and str(CONTEXT_CHARS) in glossary_note_zh(
            {"rows": [{"id": "a", "quote": "", "context_window": CONTEXT_CHARS}]}))
    c["rows_read_before_the_window_was_recorded_are_admitted"] = (
        "before the window was recorded" in glossary_note(
            {"rows": [{"id": "a", "quote": "", "context_window": CONTEXT_CHARS},
                      {"id": "b", "quote": "", "context_window": None}]}))
    c["grammar_is_not_read_as_an_abbreviation"] = abbr_tokens(
        "the receipt MUST be signed and the payload MAY be wrapped") == []
    c["an_abbreviation_inside_a_quotation_is_listed"] = abbr_tokens(
        "the AIP binding requires an issuer") == ["AIP"]
    c["an_expansion_the_page_gives_is_picked_up"] = abbreviations(
        [{"id": "x", "quote": "the AIP binding", "quote_context_text":
          "The Agent Identity Protocol (AIP) defines a binding. the AIP binding"}])["AIP"]["expansion"] == \
        "Agent Identity Protocol"
    c["an_expansion_the_page_does_not_give_says_so"] = abbreviations(
        [{"id": "x", "quote": "the AIP binding", "quote_context_text": "the AIP binding"}]
    )["AIP"]["expansion"] is None
    c["a_surroundings_change_naming_chars_but_no_sentence_is_refused"] = any(
        "without naming a sentence that went" in p for p in problems(
            dict(json.loads(json.dumps(ctx_row)), rows=[dict(ctx_row["rows"][0],
                 context_change={"removed": "a qualification", "added": "",
                                 "chars_removed": 18, "chars_added": 0})])))
    ctx_bare = json.loads(json.dumps(ctx_row))
    ctx_bare["rows"][0].pop("context_change", None)
    c["a_surroundings_change_that_names_no_words_is_caught"] = any(
        "without saying what was removed" in p for p in problems(ctx_bare))
    ctx_hash = json.loads(json.dumps(ctx_row))
    ctx_hash["rows"][0]["quote_context_sha256"] = None
    c["a_surroundings_change_without_a_fingerprint_is_caught"] = any(
        "without a fingerprint of those surroundings" in p for p in problems(ctx_hash))
    # The fixture used to flip the first row, which only proves something while that row happens to
    # read body_moved False. On 2026-12-09 the first row's page moved and the flag was already true,
    # so flipping it changed nothing and the check went quietly false. Pick a row that is currently
    # false, and say so out loud when there is none.
    still = next((i for i, r in enumerate(doc["rows"]) if not r.get("body_moved")), None)
    changed_body = json.loads(json.dumps(doc))
    if still is None:
        c["a_page_that_changed_while_its_quote_stood_is_refused_unless_the_page_says_so"] = False
    else:
        changed_body["rows"][still]["body_moved"] = True
        c["a_page_that_changed_while_its_quote_stood_is_refused_unless_the_page_says_so"] = any(
            "rewritten page reads as an unchanged one" in p for p in problems(changed_body))
    bad_hash = json.loads(json.dumps(doc))
    bad_hash["rows"][0]["body_sha256"] = "not-a-hash"
    c["a_body_fingerprint_that_is_not_16_hex_digits_is_caught"] = any(
        "cannot be compared" in p for p in problems(bad_hash))
    c["the_readings_agree_with_the_last_recorded_probe"] = not any(
        "disagree with the last recorded probe" in p for p in problems())
    moved_row = json.loads(json.dumps(doc))
    moved_row["rows"][0]["quote_found"] = not moved_row["rows"][0]["quote_found"]
    c["a_reading_that_moved_without_a_probe_is_caught"] = any(
        "disagree with the last recorded probe" in p for p in problems(moved_row))
    a1 = {"date": "2026-12-01", "rows": 1, "prev": None}
    a2 = {"date": "2026-12-02", "rows": 1, "prev": line_hash(a1)}
    a3 = {"date": "2026-12-03", "rows": 1, "prev": line_hash(a2)}
    c["a_history_chain_that_links_is_accepted"] = chain_problem([a1, a2, a3]) is None
    edited = [a1, dict(a2, rows=2), a3]
    c["an_edited_history_line_breaks_the_chain"] = chain_problem(edited) is not None
    c["a_removed_history_line_breaks_the_chain"] = chain_problem([a1, a3]) is not None
    c["a_mark_the_text_does_not_support_is_caught"] = any(
        "is marked" in p for p in problems(
            dict(json.loads(json.dumps(doc)),
                 rows=[dict(r, quote_kind="run") if r["id"] == "aip" else r for r in doc["rows"]])))
    c["a_quotation_cut_by_a_heading_is_not_a_sentence"] = (
        kind_should_be([r for r in doc["rows"] if r["id"] == "touchstone"][0])[0] == "run")
    c["every_mark_follows_the_text"] = all(
        kind_should_be(r)[0] == r.get("quote_kind") for r in doc["rows"])
    c["a_gap_with_no_stated_closure_is_caught"] = any(
        "no event that would close it" in p for p in problems(
            dict(json.loads(json.dumps(doc)),
                 rows=[dict(r, unsupported_aspect="no_such_gap") if r["id"] == "aip" else r
                       for r in doc["rows"]])))
    c["a_closure_for_a_gap_no_row_names_is_caught"] = any(
        "which no row names" in p for p in problems(
            dict(json.loads(json.dumps(doc)), rows=[])))
    _saved = dict(CLOSES)
    CLOSES["no_such_gap"] = ("an event nobody could check", "someone we invented")
    c["an_invented_party_is_caught"] = any(
        "outside the closed list" in p for p in problems())
    del CLOSES["no_such_gap"]
    assert CLOSES == _saved
    _cl = dict(json.loads(json.dumps(doc)))
    _r = [r for r in _cl["rows"] if r["id"] == "aivs"][0]
    _r["closes_observed"] = {"date": "2026-12-07", "artefact": "https://example.org/x",
                             "where": "a table on that page"}
    c["a_closure_of_the_gap_the_row_still_names_is_caught"] = any(
        "says both" in p for p in problems(_cl))
    _r["closes_observed"]["artefact"] = "no/such/file.md"
    _r["closes_observed"]["replaces"] = "no_verifier"
    c["a_closure_without_an_artefact_that_exists_is_caught"] = any(
        "neither a file in this repository nor an https address" in p for p in problems(_cl))
    c["the_status_sentence_counts_what_the_rows_carry"] = (
        "0 of %d rows record an observed closure" % len(doc["rows"]) in closure_status(doc))
    # A crosswalk page is part of what the table claims, so the guard is exercised three ways:
    # a page that is gone, a page that silently drops a term, and a row that points nowhere.
    import tempfile as _tf
    _d = _tf.mkdtemp()
    _spec = {"aivs": {"en": "x.md", "zh": "x.md", "source": "draft-stone-aivs",
                      "terms": ["row_hash", "verify.py"]}}
    _one = {"rows": [{"id": "aivs", "what_we_lack": "a mapping in x.md"}]}
    c["a_cited_crosswalk_that_is_missing_is_caught"] = any(
        "which is not in the repository" in p
        for p in crosswalk_problems(_one, _spec, _d))
    with open(os.path.join(_d, "x.md"), "w", encoding="utf-8") as f:
        f.write("draft-stone-aivs maps row_hash only")
    c["a_crosswalk_that_drops_a_term_is_caught"] = any(
        "1 of the 2 terms" in p and "never mentions verify.py" in p
        for p in crosswalk_problems(_one, _spec, _d))
    with open(os.path.join(_d, "x.md"), "w", encoding="utf-8") as f:
        f.write("draft-stone-aivs maps row_hash and verify.py")
    c["a_complete_crosswalk_passes"] = crosswalk_problems(_one, _spec, _d) == []
    c["a_row_that_does_not_point_at_its_crosswalk_is_caught"] = any(
        "does not point at it" in p
        for p in crosswalk_problems({"rows": [{"id": "aivs", "what_we_lack": "a mapping"}]},
                                    _spec, _d))
    c["the_action_log_recomputes_from_the_files_it_names"] = action_log_problems() == []
    _al = [json.loads(l) for l in open(os.path.join(os.path.dirname(HERE), ACTION_LOG),
                                       encoding="utf-8") if l.strip()]
    _bad = dict(_al[0])
    _bad["exit_code"] = 0
    _t = _tf.mkdtemp()
    os.makedirs(os.path.join(_t, "records"))
    with open(os.path.join(_t, "records", "actions_one_run.jsonl"), "w", encoding="utf-8") as f:
        f.write(json.dumps(_bad) + chr(10))
    c["a_tampered_action_row_is_caught"] = any(
        "do not produce" in p for p in action_log_problems(_t))
    _pr = dict(_al[1])
    _pr["prev"] = None
    with open(os.path.join(_t, "records", "actions_one_run.jsonl"), "w", encoding="utf-8") as f:
        f.write(json.dumps(_al[0]) + chr(10) + json.dumps(_pr) + chr(10))
    c["an_action_row_that_forgets_the_row_before_it_is_caught"] = any(
        "does not name the digest of the row before it" in p for p in action_log_problems(_t))
    # A read digest may be outlived only by a later row that records the bytes the file has now.
    # Three cases, because the rule is only worth having if both halves of it are enforced.
    def _chain(pairs):
        d = _tf.mkdtemp()
        os.makedirs(os.path.join(d, "records"))
        prev, out = None, []
        for i, dig in enumerate(pairs, 1):
            r = {"at": "2026-12-08T00:00:0%d+08:00" % i, "command": "python x.py", "exit_code": 0,
                 "n": i, "prev": prev, "reads": [{"path": "t.txt", "sha256": dig}],
                 "saw": "one line", "writes": []}
            body = {k: v for k, v in r.items() if k != "digest"}
            r["digest"] = "sha256:" + hashlib.sha256(
                json.dumps(body, sort_keys=True, separators=(",", ":"),
                           ensure_ascii=False).encode()).hexdigest()
            prev = r["digest"]
            out.append(r)
        with open(os.path.join(d, "t.txt"), "w", encoding="utf-8") as f:
            f.write("second\n")
        with open(os.path.join(d, "records", "actions_one_run.jsonl"), "w", encoding="utf-8") as f:
            for r in out:
                f.write(json.dumps(r) + chr(10))
        return d
    _first = "sha256:" + hashlib.sha256(b"first\n").hexdigest()
    _second = "sha256:" + hashlib.sha256(b"second\n").hexdigest()
    c["a_read_a_later_row_supersedes_is_accepted"] = action_log_problems(_chain([_first, _second])) == []
    _stale = action_log_problems(_chain([_first]))
    c["a_read_no_later_row_supersedes_is_caught"] = any(
        "no later row records the bytes it has now" in p for p in _stale)
    c["a_later_row_that_repeats_the_old_digest_is_caught"] = any(
        "no later row records the bytes it has now" in p
        for p in action_log_problems(_chain([_first, _first])))

    # The same rule on the write side, and the determinism rule's one exclusion. A rule that covered
    # reads only would have convicted the first honest render after it was written, which is exactly
    # how this repository has failed before: the check was right and the thing it checked was newer.
    def _rows(pairs):
        d = _tf.mkdtemp()
        os.makedirs(os.path.join(d, "records"))
        prev, out = None, []
        for i, (reads, writes, cmd) in enumerate(pairs, 1):
            r = {"at": "2026-12-08T00:00:0%d+08:00" % i, "command": cmd, "exit_code": 0, "n": i,
                 "prev": prev, "reads": [{"path": p, "sha256": s} for p, s in reads],
                 "saw": "one line", "writes": [{"path": p, "sha256": s} for p, s in writes]}
            body = {k: v for k, v in r.items() if k != "digest"}
            r["digest"] = "sha256:" + hashlib.sha256(
                json.dumps(body, sort_keys=True, separators=(",", ":"),
                           ensure_ascii=False).encode()).hexdigest()
            prev = r["digest"]
            out.append(r)
        with open(os.path.join(d, "t.txt"), "w", encoding="utf-8") as f:
            f.write("second\n")
        with open(os.path.join(d, "records", "actions_one_run.jsonl"), "w", encoding="utf-8") as f:
            for r in out:
                f.write(json.dumps(r) + chr(10))
        return d

    T = "t.txt"
    # different commands, so the pair is not also a determinism claim: one rule per fixture
    c["a_write_a_later_row_supersedes_is_accepted"] = action_log_problems(_rows(
        [([], [(T, _first)], "python a.py"), ([], [(T, _second)], "python b.py")])) == []
    c["a_write_no_later_row_supersedes_is_caught"] = any(
        "no later row records the bytes it has now" in p for p in action_log_problems(_rows(
            [([], [(T, _first)], "python a.py")])))
    c["a_later_row_that_repeats_the_old_write_digest_is_caught"] = any(
        "no later row records the bytes it has now" in p for p in action_log_problems(_rows(
            [([], [(T, _first)], "python a.py"), ([], [(T, _first)], "python a.py")])))
    # the determinism rule: skipped when the later run read what the earlier run wrote
    c["determinism_is_set_aside_when_the_run_consumes_its_own_output"] = action_log_problems(_rows(
        [([], [(T, _first)], "python probe.py"),
         ([(T, _second)], [(T, _second)], "python probe.py")])) == []
    # and still enforced when it did not - the control, so the exclusion is not a blanket amnesty
    c["determinism_still_fires_for_a_run_that_read_nothing_of_its_own"] = any(
        "not deterministic" in p for p in action_log_problems(_rows(
            [([], [("out1.txt", _first)], "python pure.py"),
             ([("in.txt", _first)], [("out2.txt", _second)], "python pure.py")])))
    c["the_page_can_name_which_pairs_it_set_aside"] = isinstance(action_log_skipped, list)
    _crlf = os.path.join(_t, "lf.txt")
    with open(_crlf, "wb") as f:
        f.write(b"a\r\nb\r\n")
    c["the_action_log_reads_a_file_the_same_way_on_both_checkouts"] = (
        hashlib.sha256(_action_bytes(_crlf)).hexdigest()
        == hashlib.sha256(b"a\nb\n").hexdigest())
    c["the_evaluation_log_matches_what_the_instrument_decides_today"] = evaluation_log_problems() == []
    _ev = [json.loads(l) for l in open(os.path.join(os.path.dirname(HERE), EVAL_LOG),
                                       encoding="utf-8") if l.strip()]
    _bad_ev = [dict(x) for x in _ev]
    _bad_ev[0]["status"] = "fail"
    with open(os.path.join(_t, "records", "actions_one_evaluation.jsonl"), "w",
              encoding="utf-8") as f:
        for x in _bad_ev:
            f.write(json.dumps(x) + chr(10))
    c["an_evaluation_row_that_disagrees_with_the_instrument_is_caught"] = any(
        "where the instrument now says" in p for p in evaluation_log_problems(_t))
    _short_ev = [dict(x) for x in _ev[:-1]]
    with open(os.path.join(_t, "records", "actions_one_evaluation.jsonl"), "w",
              encoding="utf-8") as f:
        for x in _short_ev:
            f.write(json.dumps(x) + chr(10))
    c["an_evaluation_log_missing_its_verdict_row_is_caught"] = bool(evaluation_log_problems(_t))
    c["findings_are_read_from_the_module"] = "scope_widens" in findings()
    ok = all(c.values())
    print(json.dumps({"ok": ok, "checks": c}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
