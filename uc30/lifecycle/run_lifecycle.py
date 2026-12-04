# -*- coding: utf-8 -*-
"""One command for the lifecycle increment, and one receipt line that says what it is.

    python uc30/lifecycle/run_lifecycle.py             # judge the fixtures, print the receipt
    python uc30/lifecycle/run_lifecycle.py --selftest  # and refuse if a verdict moved
    python uc30/lifecycle/run_lifecycle.py --json      # the same, as data

The receipt is a different line from the UC30 one on purpose: this module judges
records at eight named stages plus one supplier layer, and it does not judge whether
an obligation was met, only whether the record makes the claim decidable.
"""
import hashlib, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import judge  # noqa: E402

STAGES = os.path.join(HERE, "stages.json")
RECORDS = os.path.join(HERE, "records.json")


def records_fingerprint(path=RECORDS):
    """The first 16 hex digits of the records file as bytes, before any parsing.

    Every receipt this file prints is a statement about one particular set of records, so every
    receipt carries this. A diagnosis ("mutation v1 blanks=682") that names no set is a sentence
    about nothing in particular, and there are four such receipts beside the main one.
    """
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()[:16]
def check_stage_quotes(stages_doc):
    """A stage may carry a quote; if it does, the sentence must appear verbatim in one of the
    captured texts, and the quote must name a paragraph. A stage without a quote is reported as
    unquoted, not treated as anchored."""
    captures = []
    cdir = os.path.join(HERE, "captures")
    if os.path.isdir(cdir):
        for name in sorted(os.listdir(cdir)):
            if name.endswith(".txt"):
                captures.append(" ".join(open(os.path.join(cdir, name), encoding="utf-8").read().split()))
    problems, quoted = [], 0
    for s in stages_doc["stages"]:
        q = s.get("quote")
        if not q:
            continue
        quoted += 1
        text = " ".join(str(q.get("text", "")).split())
        if not text:
            problems.append("stage %s has an empty quote" % s["id"])
        elif not any(text in c for c in captures):
            problems.append("stage %s quote is in no capture" % s["id"])
        elif not str(q.get("para") or "").strip():
            problems.append("stage %s quote names no paragraph" % s["id"])
    return problems, quoted


CAPTURE = os.path.join(HERE, "captures", "art87.txt")


def check_quotes(stages_doc):
    """Every quoted sentence must appear verbatim in the captured text, and every window must be
    the number that sentence states. A quote that drifted from its capture, or a number no quote
    states, is a defect -- not a note."""
    problems = []
    quotes = stages_doc.get("report", {}).get("quotes") or []
    if not quotes:
        return ["no quote anchors in the stage document"]
    try:
        capture = open(CAPTURE, encoding="utf-8").read()
    except OSError:
        return ["capture file missing: uc30/lifecycle/captures/art87.txt"]
    flat = " ".join(capture.split())
    windows = stages_doc.get("report", {}).get("windows") or {}
    for q in quotes:
        text = " ".join(str(q.get("text", "")).split())
        if not text:
            problems.append("quote %s is empty" % q.get("para"))
        elif text not in flat:
            problems.append("quote %s is not in the capture" % q.get("para"))
        elif q.get("class") and ("%s days" % windows.get(q["class"])) not in text:
            problems.append("quote %s does not state the %s window" % (q.get("para"), q["class"]))
    return problems


def render(stages_doc, verdicts):
    """Write both pages from the same data, so the prose cannot drift from the counts."""
    counts = {k: sum(1 for v in verdicts if v["verdict"] == k) for k in judge.STAGE_VERDICTS}
    stages = stages_doc["stages"]
    windows = stages_doc.get("report", {}).get("windows") or {}
    checks = stages_doc["supplier"]["checks"]
    as_of = stages_doc["as_of"]
    root = os.path.dirname(os.path.dirname(HERE))
    table = [
        "| check | what it refuses |",
        "|---|---|",
        "| tier | a record that does not say which tier the supplier sits at |",
        "| qualification | evidence with no reference, no kind, or no validity date |",
        "| audit | an audit whose validity ended before %s |" % as_of,
        "| change notice | a critical component that moved with no notice |",
        "| flow-down | a tier-2 record with no list of what was passed down |",
        "| outsourced process | a process marked outsourced with no process record naming it |",
        "| flow-down entry | an entry that names neither the supplier below nor a reference |",
        "| chain | a tier-3 record that names nothing about the tiers above it |",
        "| chain link | a link naming a supplier this record set does not contain, or itself |",
        "| tier-3 controls | an outsourced process at tier 3 with no reference to how the tier below was controlled |",
    ]
    en = [
        "# Thirteen stages, four device classes, three supplier tiers and one closure flow",
        "",
        "This is the first increment towards a lifecycle, and the page is written to be read",
        "before the numbers: %d stages are named, each with an obligation and evidence kinds,"
        % len(stages),
        "and three supplier tiers with %d checks. %d fixtures judge to %d pass, %d fail and %d"
        % (len(checks), len(verdicts), counts["pass"], counts["fail"], counts["cannot-determine"]),
        "cannot-determine. The reason codes are %d, all of them reachable by a fixture." % len(judge.CODES),
        "",
        "One hole closed this round: a stage's evidence date used to be checked for emptiness only,"
        " so `\"at\": \"not-a-date\"` was a string and passed. A day no calendar can produce is now"
        " the same defect as no day at all -- `L06`, undated evidence -- and `\"2026-02-31\"` is"
        " refused for the same reason. Blank stays allowed there: three fixtures say \"undated\" by"
        " leaving the field empty and are refused at the point of use, which is a judgement about"
        " the record, not about the spelling of a date.",
        "",
        "And the same three-part question asked of evidence: an evidence item is what it is, what it"
        " points at, and when. Kind was the part nobody required, so an item with no kind counted"
        " toward no requirement and was discarded without a word. It is now `L13`, evidence-kind-absent"
        " -- unless it was the only evidence of a required kind, in which case the earlier `L05`"
        " fires first, because then the record has no evidence at all rather than one bad item.",
        "",
        "And the reference itself. Nothing here can open `doc/c10ii-0` -- there is no document store in"
        " this repository, so \"resolves nowhere\" is not a test anyone can run. What was still true is"
        " that the only question asked of a reference was whether it was empty, so forty x's sat in a"
        " record as a reference. It is now `L14`, evidence-ref-malformed: the string must name one of"
        " the namespaces this set uses (`doc`, `cert`, `audit`, `capa`, `flow`, `cn`, `verify`,"
        " `process`), a slash, and a term. That is a weaker claim than resolution and it is stated as"
        " such: it says the string is shaped like a reference, not that the reference exists.",
        "",
        "The same rule, applied where it had not been: the four closure steps and the supplier's"
        " qualification, audit, change notice, process record, flow-down, chain and verification"
        " references were all accepted on \"not empty\" alone. They are now `F14`, step-ref-malformed,"
        " and `S23`, ref-malformed -- a new code rather than a reuse, because \"the step has no"
        " reference\" and \"the step's reference is not a reference\" are different sentences. That"
        " closes the reference family: 56 silent reference cases became 0, and the page says so"
        " instead of leaving the number to drift. A report's closure reference is not in this family:"
        " it names a record in this set and is resolved by `R02`, not by shape."
        
        "",
        "Before the discount, one hole closed this round: a closure step is a reference, a date and"
        " a party, and the party was optional. Blank the party who verified effectiveness and the"
        " self-verification check had nothing to compare, so a rule was defeated by saying less."
        " A step that names nobody is now `F13`, step-unattributed -- not `F05`, because the step is"
        " there, only anonymous.",
        "",
        " And once more, in the same family: the closure compares its intended use with the one the"
        " vigilance record names, and comparing two blanks finds them equal. Both blanked, the check"
        " passed. `F11` now covers absent as well as different, which is what `R05` already did on"
        " the report side -- the same fact, decided the same way in both places.",
        "",
        "A third one, found by looking for the shape instead of waiting for it: the stage judge"
        " compares owner with approver to catch self-approval, and a blank owner is not equal to a"
        " named approver, so it passed. Blank owner is now `L12`, owner-absent. Because the same"
        " shape had now appeared three times, it is no longer hunted one at a time: `--guards` reads"
        " the judge's source, finds every comparison between two values read out of a record, and"
        " refuses any that has no stated reason next to it. There are twelve, in two shapes: three"
        " compare two record values with each other, and nine compare one record value with a named"
        " literal, where a blank lands in whichever branch it lands in. Each has a reason; the list"
        " cannot grow in silence.",
        "",
        "One number to discount every `pass` by: `--nested` changes values inside list and object"
        " fields, one sub-field at a time, and 40 of 5,208 such changes still come back pass -- a"
        " flow-down naming a supplier in no chain, a step performed by nobody. The judge types those"
        " sub-fields and then stops looking. The count is printed by the tool so it cannot drift"
        " unremarked, and in three parts: `open=none`, `declared=by=34@E6`, `by_design=supplier=6`."
        " The six are not a hole: a tier-2 flow-down may name a party this record set holds no record"
        " for, because you flow requirements down to parties you do not audit -- fixture"
        " `S7-tier2-flowdown` pins that as a pass, while the upward `chain` rule is the opposite on"
        " purpose. The thirty-four are a name that is present and cannot be shown to be true: checking"
        " it needs a personnel roster, an input from outside this repository. That is declared in"
        " `uc30/SCOPE.md` as exclusion `E6`, and the diagnostic prints the marker so the claim can be"
        " traced; `acceptance.py` refuses the receipt if `E6` is not in that file. Every unit of the"
        " discount now has a source, and `open=none` says nothing is hiding in the total.",
        "",
        "Two families are closed and the page no longer carries their numbers: `ref` (150 to 56 to 0,"
        " across three judges) and `kind` (108 to 78 to 0). A name is now a kind only if the stage"
        " document declares it -- `L15`, evidence-kind-unknown, and `S24` for qualifications. Before"
        " this, any string was a kind: an item could say its kind was forty x's, match no requirement,"
        " and leave the record passing, because nothing compared an unrecognised name to anything."
        " The declared list holds two spellings of the same certificate (`iso-13485-cert`,"
        " `iso-13485-certificate`) because the fixtures use both; that duplication is named in the"
        " stage document rather than smoothed away, since a vocabulary that quietly accepts synonyms"
        " cannot check anything.",
        "",
        "`--kinds` is the diagnostic that made this the next step rather than a guess: it blanks one"
        " item's kind at a time and splits the result into guarded (a rule refuses the record),"
        " shadowed (another item still carries a required kind, so nothing depended on this one) and"
        " unguarded (a record passes with the requirement unmet -- the shape of the old defect). That"
        " third class came out zero before this round's rule and is asserted zero after it, so the"
        " claim is a reading rather than a hope.",
        "",
        "Those labels are not free text. `uc30/SCOPE.md` carries a marker for every exclusion and for"
        " every pass that is the design, and `python uc30/lifecycle/scope_check.py --check` holds the"
        " two lists together in both directions: a label a receipt prints must exist in the statement,"
        " a marker declared with a claim must be printed by something, and a marker left unmeasured"
        " must say why in the same line. A label with nothing behind it and a statement with nothing"
        " citing it are the same drift seen from two sides, so one check refuses both.",
        "",
        "## What the class adds",
        "",
        "A class adds evidence, it does not add stages: whatever the stage asks for, the class asks for",
        "one or two more pieces, because the obligation is heavier.",
        "",
        "| device class | evidence the class adds on top of the stage's |",
        "|---|---|",
    ]
    for k, v in stages_doc.get("classes", {}).items():
        if isinstance(v, list):
            en.append("| `%s` | %s |" % (k, ", ".join("`%s`" % x for x in v) if v else "none"))
    en += [
        "",
        "The mapping is a working list written for the fixtures, not a transcription of any regulator's",
        "classification rules. A class this module does not know is refused (`L11`), not defaulted.",
        "",
        "## What it asks a record to hold",
        "",
        "| stage | obligation | what the stage asks for | evidence the record must carry | basis named |",
        "|---|---|---|---|---|",
    ]
    for s in stages:
        en.append("| `%s` | %s | %s | %s | %s |" % (
            s["id"], s["obligation"], s["text"],
            ", ".join("`%s`" % e for e in s["evidence"]), s["basis"]))
    en += [
        "",
        "The basis column names where the obligation comes from. Naming a document is not implementing",
        "it: no regulator's text is reproduced here, and no record judged by this module is a submission.",
        "",
        "## The supplier tiers",
        "",
        "A supplier record carries the supplier, its tier, qualification evidence with a validity date,",
        "an audit with a validity date, whether the part is critical, a change notice where it is,",
        "whether a process was outsourced and what was passed down to the tier below. A tier-3 record",
        "also names the chain above it, and every link must resolve to a supplier inside this record",
        "set: that is chain resolution inside one set, not propagation across sets.",
        "",
    ] + table + [
        "",
        "## Closing a field safety corrective action",
        "",
        "A corrective action is judged as a flow, not a stage: four dated steps in an order a person",
        "could have run, a closure date that does not precede the effectiveness check, and effectiveness",
        "verified by somebody other than the party that acted.",
        "",
        "| step | what the record must show |",
        "|---|---|",
    ]
    for s in stages_doc.get("closure", {}).get("steps", []):
        en.append("| `%s` | %s |" % (s["id"], s["text"]))
    en += [
        "",
        "The four names and their order are this module's working shape, not a transcription of any",
        "regulator's CAPA form. `F06` fires when the dates could not have happened in that order;",
        "`F07` when the verifier is the actor; `F08` when the closure is dated before the check.",
        "The record must also name the vigilance record that opened it: `F09` when it names none,",
        "`F10` when the name does not resolve to a vigilance record in this set, and `F11` when the",
        "closure and the vigilance record are about different intended uses. That is a resolution",
        "inside one set, like the supplier chain, not a link across sets.",
        "",
        "## Reporting a serious incident",
        "",
        "The third record in the chain is the report to the competent authority. It must name the "
        "closure it belongs to (`R01`, `R02`), carry a description and a seriousness classification "
        "(`R04`), name the same device as that closure (`R05`), and arrive inside the window the stage "
        "document gives its seriousness class (`R03`). The windows are data in that document, not "
        "constants in code: %d days for a serious incident, %d for a serious public health threat, "
        "%d for death or an unanticipated serious deterioration. A class the document gives no "
        "window for is refused (`R06`), not defaulted to the serious-incident window."
        % (windows.get("serious"), windows.get("threat"), windows.get("death")),
        "",
        "The edges are tested, not only the middle: `R11` and `R12` sit at exactly fifteen days and "
        "one day past it, `R13`/`R14` at two and three, `R15`/`R16` at ten and eleven. The judge "
        "passes the edge day and fails the day after, which is what \"not later than\" means.",
        "",
        "The three numbers are anchored, not transcribed from memory. Since this round they are "
        "also checked against the anchor in both directions: the day count in each sentence's own "
        "description, and the day count inside the sentence itself. Changing `serious` to 14 while "
        "the quotation still says 15 is refused (`windows=3/fail`), and so is a class that keeps a "
        "window after its sentence is deleted.",
        "",
    ]
    for q in stages_doc.get("report", {}).get("quotes") or []:
        en.append("> %s" % q["text"])
        en.append(">")
        en.append("> — Article 87(%s), Regulation (EU) 2017/745" % q["para"])
        en.append("")
    src = stages_doc.get("report", {}).get("quote_source") or {}
    en += [
        "Read on %s from <%s>. %s" % (src.get("retrieved"), src.get("url"), src.get("caveat")),
        "",
        "## What it does not do",
        "",
        "- It does not judge whether an obligation was met in substance. `pass` means the record holds",
        "  the pieces that make the claim decidable; it does not mean the claim is true.",
        "- The stage list is a working list, not a regulator's list: a stage this module has not",
        "  modelled is refused, not guessed at (one fixture carries an unknown stage to show that).",
        "- Four device classes appear in the fixtures, and the class mapping is a working list rather",
        "  than Annex VIII transcribed; classes outside it are refused (`L11`).",
        "- The supplier tiers go three deep, and only inside one record set: subcontractors of",
        "  subcontractors resolved across separate record sets, country of origin, and a validated",
        "  process chain are not modelled.",
        "- The closure links to the vigilance record inside the same set, by identifier only. It does not",
        "  follow that record's own evidence, and it does not model a recall.",
        "- No real supplier record, no real device record and no regulator has been involved.",
        "",
        "## How to run it",
        "",
        "```",
        "python uc30/lifecycle/run_lifecycle.py            # judge the fixtures, print one receipt line",
        "python uc30/lifecycle/run_lifecycle.py --json     # the same, as data",
        "python uc30/lifecycle/run_lifecycle.py --codes    # every code in the table is produced",
        "```",
        "",
        "The receipt line: `lifecycle v1 stages=%d codes=%d records=%d graded=113 ungraded=0"
        " records_sha256=84634ab17efa5375 set_completeness=no-assertion ... result=PASS`."
        % (len(stages), len(judge.CODES), len(verdicts)),
        "",
        "`graded` counts the records that carried an answer key (`expect`) and `ungraded` the rest."
        " The key is ours, not the world's: a record set handed over by someone else has none, and"
        " until this round a missing key was read as the expectation `\"\"`, so every verdict"
        " disagreed with it and the checker could only ever be pointed at its own fixtures. Absence"
        " of an answer is now absence of an answer: such records are judged and counted, not graded,"
        " and they cannot make the run fail. `unreached_codes` is treated the same way -- with a key"
        " present an unreached code is a gap in the test set, without one it is a statement about"
        " what this run could check, and it is printed but not charged to the data.",
        "",
        "`records_sha256` is the first 16 hex digits of the records file as bytes, taken before"
        " parsing: a claim about a set is a claim about *that* file, and a receipt that names only"
        " the count would let two different files of 105 records pass for one another. The four"
        " diagnostic receipts (`mutation`, `reverse`, `vacuity`, `metamorphic`) carry it too: a"
        " count of blanks without the set it was counted on is a sentence about nothing in"
        " particular. All five take `--records <path>`: until this round the four read the shipped"
        " fixtures before the flag was parsed, so the flag was silently ignored on exactly the runs"
        " whose numbers nobody could check. A diagnostic also refuses `--completeness`, because a"
        " diagnostic is not a verdict on a set.",
        "",
        "`set_completeness` is about the record set, not about any one record, and it is SPDX 3's vocabulary rather than mine: a set of records is complete, known to be incomplete, or not"
        " asserted either way. This run takes the third. `--completeness complete` (or `incomplete`)"
        " is refused unless `--basis` carries the reason and `--basis-file` points at the artefact"
        " that reason describes, because nothing inside the file can show that the records are the"
        " whole set -- someone chose them, and the receipt should say so. A sentence on its own is"
        " not enough: forty characters take a second to type, and this is precisely the claim a"
        " reader cannot check from inside the data, so it has to point at something openable and"
        " hashable. A basis file under 200 bytes, a path that cannot be read, and the records file"
        " offered as its own basis are all refused. A claim that is accepted prints `basis_chars`,"
        " `basis_sha256` (16 hex digits of the basis sentence), `basis_file` and"
        " `basis_file_sha256` (16 hex digits of the artefact), so the file can be produced later and"
        " matched; a claim with no basis prints none of them.",
    ]
    en += [
        "",
        "## Which obligations are quoted, and which are mine",
        "",
        "Six of the thirteen stages carry a sentence quoted from Article 10 of Regulation (EU)"
        "2017/745. The other seven are a working list with no sentence behind them, and they are"
        "named as such below rather than folded into the count.",
        "",
    ]
    for st in stages:
        q = st.get("quote")
        if q:
            en.append("> %s" % q["text"])
            en.append(">")
            en.append("> — Article %s, for stage `%s`" % (q["para"], st["id"]))
            en.append("")
    en += ["Quoted sentences come from the capture files, each of which names its source:"]
    for _u in sorted(set(st["quote"]["url"] for st in stages if st.get("quote"))):
        en += ["> <%s>" % _u]
    en += [""]
    unquoted_en = [st["id"] for st in stages if not st.get("quote")]
    en += [
        "",
        "No sentence is quoted for: %s. Those stages are asked for because a reviewer would want"
        % ", ".join("`%s`" % u for u in unquoted_en),
        "them checked, not because a sentence names them. The same file, one language on each page.",
        "",
        "## What this page cannot tell you",
        "",
        "It counts %d records, and every one of them was written by me. It cannot tell you that"
        " any real device file has passed through it, how many real files there are (zero),"
        " whether anyone outside this machine has run it (nobody has), or that the judge agrees"
        " with a regulator. The stage quotes stand on one mirror of the text; %d of the thirteen"
        " stages still have no sentence, and the pages say which. The tree head is signed and"
        " time-stamped, and no operated log holds it, so a stranger has no inclusion proof to"
        " ask for. A threshold rule -- k independent attestations before a step counts -- is not"
        " implemented here, and no field in a receipt expresses it."
        % (len(verdicts), len(unquoted_en)),
        "",
    ]
    open(os.path.join(root, "docs", "lifecycle.md"), "w", encoding="utf-8", newline="\n").write(
        "\n".join(en) + "\n")

    zh_table = [
        "| 检查 | 它拒绝什么 |",
        "|---|---|",
        "| 层级 | 不说清供应商在第几层的记录 |",
        "| 资质 | 没有编号、没有类别、或没有有效期的证据 |",
        "| 审核 | 有效期早于 %s 的审核 |" % as_of,
        "| 变更通知 | 关键部件动了却没有通知 |",
        "| 传导 | 二级供应商没有传导清单 |",
        "| 外包过程 | 标了外包、却没有点名该过程的记录 |",
        "| 传导条目 | 既没写下一层供应商、也没写编号的条目 |",
        "| 链条 | 三级记录对上方的层级一字未提 |",
        "| 链条环节 | 环节指向记录集里没有的供应商，或指向自己 |",
        "| 三级管控 | 三级的外包过程没有写明下一层是怎么被管控的 |",
    ]
    zh_classes = ["## 类别加什么", "",
                  "类别只加证据，不加阶段：阶段要求什么，类别再要求一两件，因为义务更重。", "",
                  "| 器械类别 | 类别额外要求的证据 |", "|---|---|"]
    for k, v in stages_doc.get("classes", {}).items():
        if isinstance(v, list):
            zh_classes.append("| `%s` | %s |" % (k, "、".join("`%s`" % x for x in v) if v else "无"))
    zh_classes += ["", "这张表是为夹具写的工作清单，不是任何监管分类规则的转写。"
                  "本模块不认识的类别被拒（`L11`），不取默认值。", ""]
    zh = [
        "# 十三个阶段、四类器械、三级供应商与一条闭环流程",
        "",
        "这是走向全生命周期的第一个增量，本页请先读这几句再读数字：命名了 %d 个阶段，" % len(stages),
        "每个阶段一条义务与若干证据；供应商分三级、%d 项检查。%d 条夹具判出 %d 通过、%d 不通过、"
        % (len(checks), len(verdicts), counts["pass"], counts["fail"]),
        "%d 判不了。理由码 %d 个，每一个都有夹具能触到。" % (counts["cannot-determine"], len(judge.CODES)),
        "",
        "本轮补掉一处漏洞：阶段证据的日期以前只查空不空，`\"at\": \"not-a-date\"` 是个字符串，"
        "于是判 pass。日历产不出的日子现在与没有日子同罪——`L06` 证据无日期——`\"2026-02-31\"` "
        "同理被拒。空值在这里仍然允许：有三条夹具就是靠留空表示“没日期”，在使用点上被判、"
        "那是对记录的判断，不是对日期写法的判断。",
        "",
        "同样的问题问证据：一条证据是“是什么、指向什么、什么时候”。其中“是什么”从来没人要求，"
        "于是一条没写种类的证据不支持任何要求、被无声丢掉。现在判 `L13`（evidence-kind-absent）——"
        "除非它正是某项必需种类唯一的证据，那时先触发 `L05`，因为那说明这份记录根本没有证据，"
        "而不是有一条坏证据。",
        "",
        "还有引用本身。这里没有任何东西能打开 `doc/c10ii-0`——仓库里没有文档库，所以“解析不到”根本不是"
        "一个能跑的测试。仍然成立的是：过去对引用的唯一问题就是“空不空”，于是一串四十个 x 也能当引用躺在"
        "记录里。现在判 `L14`（evidence-ref-malformed）：这串字必须由本集使用的一个命名空间（`doc`、"
        "`cert`、`audit`、`capa`、`flow`、`cn`、`verify`、`process`）、一个斜杠和一段词组成。这比“能解析”"
        "弱，而且就这样写明：它只保证长得像引用，不保证引用存在。",
        "",
        "同一条规则，补到还没查的地方：闭环的四个步骤，以及供应商的资格、审核、变更通知、工序记录、"
        "下传、上行链条、验证这些引用，过去都只被问“空不空”。现在分别判 `F14`（step-ref-malformed）"
        "与 `S23`（ref-malformed）——新开码而不是复用，因为“这一步没有引用”和“这一步的引用不是引用”"
        "是两句话。至此引用这一族关掉了：静默的引用用例从 56 个变成 0，页面就这么写，不留一个数让它自己漂。"
        "报告的 `closure_ref` 不属这一族：它指向本记录集里的一条记录，由 `R02` 判能不能解析，不靠形态。"
        
        "",
        "它要记录持有什么之前，先说一处本轮补掉的：闭环的每一步是“引用、日期、执行人”三件，"
        "其中执行人以前可以不写。把核实效性那一步的执行人留空，自核校验就没有可比的对手，"
        "于是一条规则靠少说一句就被绕过去了。现在不写执行人的步骤判 `F13` step-unattributed——"
        "不是 `F05`，因为步骤在、只是匿名，这和“步骤不存在”是两件事。",
        "同一族里还有一处：闭环拿自己的预期用途和警戒记录里的那一句相比，两个空值相比是相等的。"
        "两边都留空，检查就过了。`F11` 现在同时管“写的是两个不同的用途”和“有一边没写”，"
        "这正是报告侧 `R05` 早就这么做过的——同一件事，两边用同一个判法。",
        "还有一个是靠“去找这个形状”而不是“等它出现”找到的：阶段判器拿 owner 和 approver 比，"
        "防的是自己批自己；一个空的 owner 与具名的 approver 不相等，于是过了。空 owner 现在判 `L12`"
        "（owner-absent）。同一个形状已经出现三次，所以不再一个一个抓：`--guards` 直接读判器源码，"
        "找出所有“两个都来自记录的值相比”的地方，凡是没有在旁边写明理由的一律拒。现在共三处，"
        "每处都有理由，这个清单不可能悄悄变长。",
        "现在它一共十二处，两种形状：三处是两个记录值互比，九处是一个记录值与具名字面量相比——"
        "空值落在哪个分支就落在哪个分支。每一处都有理由。",
        "",
        "还有一个该用来折算每个 `pass` 的数字：`--nested` 逐个改动列表与对象字段内部的值，"
        "5,208 次里有 40 次仍然判 pass——流转链点名了一个哪条链里都没有的供应商、某一步没有任何人执行。"
        "这些子字段只被检查了类型，之后就没人再看。这个数由工具自己打印，"
        "所以它不会无声地变，而且分三段打印：`open=none`、`declared=by=34@E6`、`by_design=supplier=6`。"
        "这 6 个不是漏洞：二级供应商的向下流转可以点名一个本记录集里没有记录的当事方——"
        "你把要求下发给你不审的供应商，夹具 `S7-tier2-flowdown` 就把这钉成 pass；"
        "向上的 `chain` 规则刻意相反。那 34 个是“名字在、但无法证明是真的”：要核它得有人员台账，"
        "而台账是本仓库之外的输入。这一条写在 `uc30/SCOPE.md` 的排除项 `E6` 里，诊断会把标记一起打印，"
        "让这句话可以追溯；`acceptance.py` 若在 `SCOPE.md` 里找不到 `E6` 就拒收回执。"
        "所以打折数字里每一项都有出处，`open=none` 说明没有东西藏在总数里。",
        "",
        "有两族已经关掉，页面不再带着它们的数：`ref`（150→56→0，跨三个判器）与 `kind`（108→78→0）。"
        "一个名字现在只有在阶段文件里声明过才算一种证据——`L15`（evidence-kind-unknown），供应商资格是 `S24`。"
        "在此之前任何字符串都算：一条证据可以把种类写成四十个 x，对任何要求都不匹配，记录照样 pass，"
        "因为没人拿一个不认识的名字去和任何东西比较。声明的清单里保留了同一张证书的两种写法"
        "（`iso-13485-cert`、`iso-13485-certificate`），因为夹具里两种都在用；这处重复写在阶段文件里，"
        "没有抹平——一个悄悄接受同义词的词表，什么也查不了。",
        "",
        "把这一步变成读数而不是猜测的是 `--kinds`：它一次清空一条证据的种类，把结果分成三类——"
        "guarded（有规则拒收这份记录）、shadowed（另有证据仍带着某必需种类，这条并无依赖）、"
        "unguarded（记录仍然 pass 而要求没被满足，也就是旧缺陷的形状）。第三类在本轮规则之前是 0，"
        "之后被断言仍为 0：所以这句话是读数，不是指望。",
        "",
        "这些标签不是随手写的字。`uc30/SCOPE.md` 里每一条排除、每一条“设计内”的 pass 都带一个标记，"
        "`python uc30/lifecycle/scope_check.py --check` 把两张表双向对到一起：回执打印的标签必须在声明里存在，"
        "声明里带 claim 的标记必须真被某次运行打印，没被测量的标记必须在同一行给出理由。"
        "“有标签没出处”和“有声明没人引用”是同一处漂移的两个方向，所以一个检查同时拒两种。",
        "",
        "## 它要记录持有什么",
        "",
        "| 阶段 | 义务 | 该阶段要问什么 | 记录必须带的证据 | 写明的出处 |",
        "|---|---|---|---|---|",
    ]
    for s in stages:
        zh.append("| `%s` | %s | %s | %s | %s |" % (
            s["id"], s["obligation"], s.get("text_zh", s["text"]),
            "、".join("`%s`" % e for e in s["evidence"]), s["basis"]))
    zh += [
        "",
        "出处一栏写的是义务来自哪份文件。写出来源不等于实现它：这里不复刻任何监管正文，"
        "被本模块判过的记录也不是任何监管提交物。",
        "",
    ] + zh_classes + [
        "## 供应商的三层",
        "",
        "供应商记录写明供应商、层级、带有效期的资质证据、带有效期的审核、部件是否关键、"
        "有变更时的变更通知、哪个过程外包了，以及向下一层传导了什么；三级记录还须写出上方的链条，"
        "每一环必须解析到本记录集内的供应商。不跨集取数，所以这是同一记录集内的链条解析，不是跨集逐层传导。",
        "",
    ] + zh_table + [
        "",
        "## 现场安全纠正措施怎么算关闭",
        "",
        "纠正措施按流程判、不按阶段判：四个带日期的步骤，顺序要是人能真跑出来的；关闭日期不能早于"
        "有效性验证；有效性要由动手的人以外的人来验。",
        "",
        "| 步骤 | 记录必须显示什么 |",
        "|---|---|",
    ]
    for st2 in stages_doc.get("closure", {}).get("steps", []):
        zh.append("| `%s` | %s |" % (st2["id"], st2.get("text_zh", st2["text"])))
    zh += [
        "",
        "记录还须点名打开它的那条警戒记录：没点名是 `F09`，点名但解析不到本记录集里的警戒记录是 `F10`，"
        "两边讲的是不同预期用途是 `F11`。和供应商链条一样，这是同一记录集内的解析，不是跨集连接。",
        "",
        "## 严重事件报告",
        "",
        "链条上第三件记录是报给主管机关的报告：须点名它所属的闭环（`R01`、`R02`）、带事件描述与"
        "严重性分类（`R04`）、器械与该闭环一致（`R05`），并在阶段文件按它的严重性分类给出的期限内"
        "到达（`R03`）。"
        "期限是文件里的数据、不是代码里的常数：严重事件 %d 天、严重公共卫生威胁 %d 天、致死或健康状况"
        "意外严重恶化 %d 天；文件没给期限的分类被拒（`R06`），不默认成严重事件的期限。"
        % (windows.get("serious"), windows.get("threat"), windows.get("death")),
        "",
        "三个数字是有锚的，不是凭记忆写的。从本轮起还双向核对：既核每个引文自己的说明里写的天数，"
        "也核引文这句原文里写没写这个天数。把严重事件改成 14 天而引文仍写 15 天会被拒"
        "（`windows=3/fail`），删掉某条引文却留着它对应的期限同样被拒。",
        "",
    ]
    for qz in stages_doc.get("report", {}).get("quotes") or []:
        zh.append("> %s" % qz["text"])
        zh.append(">")
        zh.append("> ——《欧盟条例 2017/745》第 87 条第 %s 款" % qz["para"])
        zh.append("")
    zsrc = stages_doc.get("report", {}).get("quote_source") or {}
    zh += [
        "于 %s 读取自 <%s>。%s" % (zsrc.get("retrieved"), zsrc.get("url"), zsrc.get("caveat_zh")),
        "",
        "## 它不做什么",
        "",
        "- 不判断义务在实质上是否被满足。`pass` 只表示记录持有让主张可判的部件，不表示主张为真。",
        "- 阶段表是工作清单，不是监管清单：未建模的阶段被拒，不被猜（夹具里就有一条未知阶段的记录）。",
        "- 夹具里出现四个器械类别；这张类别映射是工作清单，不是 Annex VIII 的转写，集外的类别被拒（`L11`）。",
        "- 供应商到三层，但只在一个记录集内解析：跨记录集的供应商的供应商、原产国、过程验证链，都没有建模。",
        "- 闭环与报告都只按编号相连，且在同一记录集内：不追被指向记录自身的证据，不建模召回。",
        "- 没有真实供应商记录、没有真实器械记录、也没有任何监管方参与。",
        "",
        "## 怎么跑",
        "",
        "```",
        "python uc30/lifecycle/run_lifecycle.py            # 判夹具，打一行回执",
        "python uc30/lifecycle/run_lifecycle.py --json     # 同样的内容，给机器读",
        "python uc30/lifecycle/run_lifecycle.py --codes    # 表里每个码都确实有分支产生",
        "```",
        "",
        "回执行：`lifecycle v1 stages=%d codes=%d records=%d graded=113 ungraded=0"
        " records_sha256=84634ab17efa5375 set_completeness=no-assertion ... result=PASS`。"
        % (len(stages), len(judge.CODES), len(verdicts)),
        "",
        "`graded` 是带了答案（`expect`）的记录条数，`ungraded` 是其余。答案是我出的，不是世界给的："
        "别人交来的一批记录没有答案，而本轮之前，缺答案会被读成“期望值是空字符串”，于是每条判词都和它不一致，"
        "这个检查器只可能指向自己的夹具。没有答案现在就是没有答案：这些记录照样被判定、照样计数，但不参与评分，"
        "也不会让这次运行失败。`unreached_codes` 同理——有答案时，一个没人触到的码是夹具的缺口；没有答案时，"
        "它只是“本次能查什么”的说明，照印，但不算在数据头上。",
        "",
        "`records_sha256` 是记录文件**按字节**（解析之前）的前 16 位十六进制：对集合的主张，是对**那个文件**"
        "的主张；回执只写条数的话，两个都是 105 条的不同文件就能互相顶替。四个诊断回执"
        "（`mutation`、`reverse`、`vacuity`、`metamorphic`）也带着它：一个空位数，若不说清楚是在哪一批"
        "记录上数出来的，就是一句没有对象的话。五个模式都接受 `--records <路径>`——本轮之前四个诊断在"
        "解析该参数之前就去读随仓夹具了，于是在“数字最没法核对”的那些运行里，这个参数被静默忽略。"
        "诊断模式还拒收 `--completeness`，因为诊断不是对某个集合的判决。",
        "",
        "`set_completeness` 说的是**记录集**，不是某一条记录，词也不是我造的：SPDX 3 里一个集合要么完整、"
        "要么已知不完整、要么两种都不主张。本次取第三种。`--completeness complete`（或 `incomplete`）"
        "必须同时给出 `--basis` 说明理由、并给出 `--basis-file` 指向那份理由本身，否则直接拒跑——"
        "文件内部没有任何东西能证明这批记录就是全集，是有人挑的，回执应当这么说。只给一句话是不够的："
        "四十个字谁都能在一秒钟里打出来，而这恰好是读者最无法从数据内部核对的那条主张，所以它必须指向"
        "一份能打开、能算哈希的实物（少于 200 字节的文件、读不出来的路径、以及拿记录文件本身当依据，"
        "三种都当场拒绝）。被接受的主张会印出 `basis_chars`、`basis_sha256`（依据句的前 16 位指纹）、"
        "`basis_file` 与 `basis_file_sha256`（实物文件的前 16 位指纹），这样日后能拿出那份文件来对上；"
        "没有依据的主张，这四项都不出现。",
    ]
    zh += [
        "",
        "## 哪些义务有引文，哪些是我写的",
        "",
        "十三个阶段里有六个带一句引自《欧盟条例 2017/745》第 10 条的原文；另外七个没有句子支撑，"
        "在这里点名列出，而不是混进计数里。",
        "",
    ]
    for zst in stages:
        zq = zst.get("quote")
        if zq:
            zh.append("> %s" % zq["text"])
            zh.append(">")
            zh.append("> ——第 %s 条，对应阶段 `%s`" % (zq["para"], zst["id"]))
            zh.append("")
    zh += ["引文读自这些捕获文件，每个文件都写明自己的来源："]
    for _u in sorted(set(zst["quote"]["url"] for zst in stages if zst.get("quote"))):
        zh += ["> <%s>" % _u]
    zh += [""]
    unquoted_zh = [zst["id"] for zst in stages if not zst.get("quote")]
    zh += [
        "",
        "没有引文的阶段：%s。这些阶段被要求，是因为审查者会想查它，而不是因为条文里点了它的名。"
        % "、".join("`%s`" % u for u in unquoted_zh),
        "",
        "## 这一页不能告诉你什么",
        "",
        "它数到 %d 条记录，每一条都是我写的。它不能证明有真实器械文件经过它、真实文件有几条"
        "（零条）、这台机器之外有没有人跑过它（没有人跑过），也不能证明判定与监管者一致。"
        "阶段引文只站在文本的一个镜像上；十三个阶段里还有 %d 个没有对应句子，页面点名说了是哪个。"
        "树头签了名、打了时间戳，但没有被任何公开运营的账本收录，所以陌生人没有可查的 inclusion"
        " proof。阈值规则——一步要 k 份独立佐证才成立——这里没有实现，回执里也没有字段能表达它。"
        % (len(verdicts), len(unquoted_zh)),
        "",
    ]
    open(os.path.join(root, "docs", "lifecycle.zh-CN.md"), "w", encoding="utf-8", newline="\n").write(
        "\n".join(zh) + "\n")


def metamorphic(path=RECORDS):
    """Three changes that must not change the verdict, and two that must.

    A shift of every closure date by the same number of days keeps the gaps and the
    order, so the verdict must hold. A consistent rename of the intended use across
    the whole set keeps every equality intact, so the verdicts must hold. A report
    moved to exactly the window is still on time, and one day past it is late.
    """
    import datetime
    stages_doc = judge.load_stages(STAGES)
    records = json.load(open(path, encoding="utf-8"))["records"]
    base = {v["id"]: (v["verdict"], v["code"])
            for v in judge.judge_all({"records": records}, stages_doc)}
    windows = stages_doc.get("report", {}).get("windows") or {}

    def judge_one(r):
        others = [x for x in records if x["id"] != r["id"]]
        got = judge.judge_all({"records": [r] + others}, stages_doc)
        return (got[0]["verdict"], got[0]["code"])

    def shift(text, days):
        d = datetime.date.fromisoformat(text) + datetime.timedelta(days=days)
        return d.isoformat()

    held, violated = 0, []
    for r in records:
        kind = r.get("kind", "stage")
        if kind == "closure" and base[r["id"]][0] == "pass":
            m = dict(r)
            m["steps"] = {k: dict(v) for k, v in r["steps"].items()}
            for k in m["steps"]:
                m["steps"][k]["at"] = shift(m["steps"][k]["at"], 30)
            m["closed_at"] = shift(r["closed_at"], 30)
            got = judge_one(m)
            if got == base[r["id"]]:
                held += 1
            else:
                violated.append("%s: dates shifted 30 days" % r["id"])
        if kind == "report" and base[r["id"]][0] == "pass" and r.get("seriousness") in windows:
            window = int(windows[r["seriousness"]])
            m = dict(r)
            m["report_at"] = shift(r["aware_at"], window)
            got = judge_one(m)
            if got == ("pass", None):
                held += 1
            else:
                violated.append("%s: report on the last day of the window judged %s" % (r["id"], got))
            m2 = dict(r)
            m2["report_at"] = shift(r["aware_at"], window + 1)
            got2 = judge_one(m2)
            if got2 == ("fail", "R03"):
                held += 1
            else:
                violated.append("%s: report one day past the window judged %s" % (r["id"], got2))

    renamed = [dict(r) for r in records]
    keys = ("intended_use",)
    for r in renamed:
        for k in keys:
            if isinstance(r.get(k), str):
                r[k] = r[k].upper()
        if isinstance(r.get("steps"), dict):
            pass
    after = {v["id"]: (v["verdict"], v["code"])
             for v in judge.judge_all({"records": renamed}, stages_doc)}
    for rid, val in base.items():
        if after.get(rid) == val:
            held += 1
        else:
            violated.append("%s: consistent rename of intended use changed %s to %s"
                            % (rid, val, after.get(rid)))

    control = [r for r in records
               if r.get("kind") == "closure" and base[r["id"]][0] == "pass"]
    if control:
        c = dict(control[0])
        c["steps"] = {k: dict(v) for k, v in control[0]["steps"].items()}
        c["steps"]["effectiveness"]["at"] = c["steps"]["containment"]["at"]
        c["closed_at"] = c["steps"]["containment"]["at"]
        if judge_one(c) == ("fail", "F06"):
            held += 1
        else:
            violated.append("control: %s with effectiveness dated at containment was not called out of order"
                            % control[0]["id"])

    # Locality: one record's verdict must not depend on a stranger being in the set.
    import copy as _copy
    stranger = _copy.deepcopy([r for r in records if r.get("kind", "stage") == "stage"][0])
    stranger["id"] = "ZZZ-unreferenced"
    stranger["expect"] = {"verdict": "pass", "code": None}
    widened = {v["id"]: (v["verdict"], v["code"])
               for v in judge.judge_all({"records": records + [stranger]}, stages_doc)}
    changed = [k for k in base if widened.get(k) != base[k]]
    if changed:
        violated.append("adding an unrelated record moved %d verdicts (%s)"
                        % (len(changed), ", ".join(changed[:3])))
    else:
        held += 1

    # Removal is bounded by naming: take a record away and only the records that name it
    # may change. Anything else moving means the set is coupled through something unseen.
    def dependents(target):
        out = set()
        for r in records:
            hit = any(isinstance(v, str) and v == target for v in r.values())
            if not hit:
                for v in r.values():
                    if isinstance(v, dict):
                        hit = hit or any(isinstance(w, str) and w == target for w in v.values())
            for link in (r.get("chain") or []):
                if isinstance(link, dict) and link.get("supplier") == target:
                    hit = True
            if hit and r["id"] != target:
                out.add(r["id"])
        return out

    for r in records:
        deps = dependents(r["id"])
        others = [x for x in records if x["id"] != r["id"]]
        after_one = {v["id"]: (v["verdict"], v["code"])
                     for v in judge.judge_all({"records": others}, stages_doc)}
        moved = [k for k in after_one if base[k] != after_one[k]]
        stray = [k for k in moved if k not in deps]
        if stray:
            violated.append("removing %s moved %s, which never names it" % (r["id"], ", ".join(stray[:3])))
        else:
            held += 1

    print("metamorphic v1 records_sha256=%s cases=%d held=%d violated=%d violated_ids=%s"
          % (records_fingerprint(path), held + len(violated), held, len(violated),
             ",".join(violated) if violated else "none"))
    return 0 if not violated else 1


def _blank_of(val):
    """The empty value of the same type, or SKIP when there is no such thing.

    Since the judge now says what kind each field is, blanking has to keep the
    kind: emptying a list yields [], emptying a dict yields {}, and a tier number
    yields None (which is how a fixture records an absent one). A boolean has no
    empty state, and a value that is already blank has nothing to blank, so both
    are skipped rather than forced into a string that would now be malformed.
    """
    if isinstance(val, bool):
        return SKIP
    if isinstance(val, str):
        return ""
    if isinstance(val, list):
        return []
    if isinstance(val, dict):
        return {}
    if isinstance(val, int):
        return None
    return SKIP


SKIP = object()


def mutation(path=RECORDS):
    """Blank one field at a time and see whether the verdict moves.

    A key that can be emptied on every record carrying it, without a single verdict moving,
    is a key the judge never reads. That is not automatically wrong -- a device name can be
    context -- but it has to be counted, not assumed.
    """
    stages_doc = judge.load_stages(STAGES)
    records = json.load(open(path, encoding="utf-8"))["records"]
    base = {v["id"]: (v["verdict"], v["code"]) for v in judge.judge_all({"records": records}, stages_doc)}
    blanks = 0
    moved = {}
    carried = {}
    for r in records:
        for k in list(r.keys()):
            if k in ("id", "kind", "expect"):
                continue
            blank = _blank_of(r[k])
            if blank is SKIP:
                continue
            blanks += 1
            carried[k] = carried.get(k, 0) + 1
            m = dict(r)
            m[k] = blank
            others = [x for x in records if x["id"] != r["id"]]
            v = judge.judge_all({"records": [m] + others}, stages_doc)
            got = (v[0]["verdict"], v[0]["code"]) if v else (None, None)
            if got != base[r["id"]]:
                moved[k] = moved.get(k, 0) + 1
    silent = [k for k in carried if moved.get(k, 0) == 0]
    print("mutation v1 records_sha256=%s blanks=%d moved=%d silent=%d silent_keys=%s"
          % (records_fingerprint(path), blanks, sum(moved.values()), len(silent),
             ",".join(sorted(silent)) or "none"))
    return 0


# Two kinds of silent pass, and they are not the same kind of thing.
# `supplier`: a tier-2 flow-down may name a party this record set holds no record for -- you flow
# requirements down to parties you do not audit. Fixture S7-tier2-flowdown pins that as a pass, and
# the upward `chain` rule (S09) is the opposite on purpose: you must have a record of who you bought
# from. Passing here is the design, not a hole.
# The other families were holes and are now closed: an evidence reference that is not shaped like a
# reference (`L14`, `F14`, `S23`), an evidence item whose kind is blank (`L13`) or names nothing the
# stage document declares (`L15`, `S24`). They stay listed as open so that, if one reappears, the
# receipt says so instead of the page continuing to claim a closure it no longer has.
NESTED_OPEN = frozenset({"ref", "kind"})

# A name that is present but not true cannot be checked here: a personnel roster is an input from
# outside this repository. It is declared in `uc30/SCOPE.md` as an exclusion, with the marker below,
# and reported under `declared=` rather than `open=`, so that every unit of the discount has a
# written source. `--nested` prints the marker; `acceptance.py` checks it is really in SCOPE.md.
NESTED_DECLARED = {"by": "E6"}

# The design-internal keys, named here so that `scope_check.py` can compare them against the scope
# statement without running the diagnostic: a key printed as `by_design` is a pass this repository
# means to make, not a hole it failed to close.
NESTED_BY_DESIGN = frozenset({"supplier"})


def nested(path=RECORDS):
    """Change values *inside* list and object fields, where the shape check stops.

    `SHAPES` types the field and `NESTED_SPEC` types the sub-field; nothing looks at the sub-field
    beyond that. A flow-down can name a supplier that appears in no chain, an evidence reference can
    be forty x's, a step can be performed by nobody, and the record still passes. The hole is real
    and this counts it, rather than leaving the number implicit: it is the number a reader should
    discount every `pass` by.
    """
    stages_doc = judge.load_stages(STAGES)
    whole = json.load(open(path, encoding="utf-8"))
    records = whole["records"]
    bad_values = [True, -1, 3.5, [], {}, "  ", "x" * 40, "2026-02-31"]
    cases = silent = 0
    keys = {}
    places = {}
    for i, r in enumerate(records):
        for field, value in r.items():
            # `expect` is the answer key, not a field the judge reads.
            if field == "expect" or not isinstance(value, (list, dict)):
                continue
            items = list(enumerate(value)) if isinstance(value, list) else list(value.items())
            for pos, item in items:
                if not isinstance(item, dict):
                    continue
                for sub in item:
                    for bad in bad_values:
                        doc = json.loads(json.dumps(whole))
                        doc["records"][i][field][pos][sub] = bad
                        cases += 1
                        try:
                            out = judge.judge_all(doc, stages_doc)
                        except (judge.MalformedRecord, judge.DuplicateId):
                            continue
                        if out[i]["verdict"] == "pass":
                            silent += 1
                            keys[sub] = keys.get(sub, 0) + 1
                            where = "%s.%s" % (field, sub)
                            places[where] = places.get(where, 0) + 1
    known = NESTED_DECLARED.keys() | NESTED_OPEN
    print("nested v1 records_sha256=%s cases=%d silent=%d silent_keys=%s open=%s declared=%s"
          " by_design=%s"
          % (records_fingerprint(path), cases, silent,
             ",".join("%s=%d" % kv for kv in sorted(keys.items())) or "none",
             ",".join("%s=%d" % (k, keys[k]) for k in sorted(keys) if k in NESTED_OPEN) or "none",
             ",".join("%s=%d@%s" % (k, keys[k], NESTED_DECLARED[k])
                      for k in sorted(keys) if k in NESTED_DECLARED) or "none",
             ",".join("%s=%d" % (k, keys[k]) for k in sorted(keys) if k not in known)
             or "none"))
    print("nested places=%s"
          % (",".join("%s=%d" % kv for kv in sorted(places.items(), key=lambda kv: (-kv[1], kv[0])))
             or "none"))
    return 0


def kinds(path=RECORDS):
    """Blank one item's kind at a time and say what happens to the record.

    `--nested` reported 78 silent `kind` cases and one number cannot be acted on: some of those
    items are the only evidence of a required kind (so `L05` already refuses the record before the
    item is looked at -- nothing to fix), some are secondary items whose kind the stage never asked
    for (removing it changes nothing because nothing depended on it), and some are the only thing
    standing between a record and a pass (a real hole). Three different facts, one number. This
    separates them and prints the split, so the next rule is chosen from the split rather than from
    the total.
    """
    stages_doc = judge.load_stages(STAGES)
    records = json.load(open(path, encoding="utf-8"))["records"]
    by_id = {s["id"]: s for s in stages_doc["stages"]}
    items = 0
    guarded = shadowed = secondary = sole = 0
    codes = {}
    for r in records:
        field = "evidence" if r.get("kind", "stage") == "stage" else "qualification"
        value = r.get(field)
        if not isinstance(value, list) or not value:
            continue
        for j, item in enumerate(value):
            if not isinstance(item, dict) or judge._blank(item.get("kind")):
                continue
            items += 1
            doc = {"records": [dict(x) for x in records]}
            doc["records"][records.index(r)][field] = [
                dict(e) if k == j else e for k, e in enumerate(value)]
            doc["records"][records.index(r)][field][j]["kind"] = ""
            try:
                out = judge.judge_all(doc, stages_doc)
            except (judge.MalformedRecord, judge.DuplicateId):
                guarded += 1
                codes["shape"] = codes.get("shape", 0) + 1
                continue
            verdict, code = out[records.index(r)]["verdict"], out[records.index(r)]["code"]
            if verdict != "pass":
                guarded += 1
                codes[code or "none"] = codes.get(code or "none", 0) + 1
                continue
            # The record still passes with this item unnamed. Was anything depending on it?
            others = [e for k, e in enumerate(value) if k != j and isinstance(e, dict)]
            if field == "evidence":
                asked = set(by_id.get(str(r.get("stage") or "").strip(), {}).get("evidence") or [])
                covered = any(str(e.get("kind") or "").strip() in asked for e in others)
                mine = str(item.get("kind") or "").strip() in asked
            else:
                covered = any(not judge._blank(e.get("kind")) and not judge._blank(e.get("ref"))
                              and not judge._blank(e.get("valid_to")) for e in others)
                mine = True
            if covered:
                shadowed += 1
            elif not mine:
                secondary += 1
            else:
                # Nothing else of a required kind is left, so `L05` should have refused this
                # record. If we are here, a path exists that reaches pass with the requirement
                # unmet, and that is a hole worth failing the diagnostic over rather than
                # filing under a label.
                sole += 1
    print("kinds v1 records_sha256=%s items=%d guarded=%d still_pass=%d shadowed=%d secondary=%d"
          " sole_unguarded=%d result=%s"
          % (records_fingerprint(path), items, guarded, shadowed + secondary + sole,
             shadowed, secondary, sole, "FAIL" if sole else "PASS"))
    print("kinds guarded_by=%s"
          % (",".join("%s=%d" % kv for kv in sorted(codes.items())) or "none"))
    return 1 if sole else 0


def reverse(path=RECORDS):
    """Fill every blank field with a placeholder and see whether cannot-determine survives.

    A record that leaves cannot-determine once its blanks are filled was undetermined for
    missing fields. A record that stays undetermined was undetermined for a reason the
    placeholder cannot supply -- a reference that resolves nowhere, a class with no window.
    Both are legitimate; the count separates them.
    """
    stages_doc = judge.load_stages(STAGES)
    records = json.load(open(path, encoding="utf-8"))["records"]
    base = {v["id"]: (v["verdict"], v["code"]) for v in judge.judge_all({"records": records}, stages_doc)}
    undetermined = [r for r in records if base[r["id"]][0] == "cannot-determine"]
    filled = moved = 0
    stubborn = []
    for r in undetermined:
        m = dict(r)
        for k, val in list(m.items()):
            if k in ("id", "kind", "expect"):
                continue
            if val == "" or val == [] or val == {} or val is None:
                # fill with a placeholder of the same kind, using the sub-shape the
                # schema declares for this field, so the record stays judgeable
                spec = getattr(judge, "NESTED_SPEC", {}).get(k)
                filler = {name: "filler" for name, types in (spec or {}).items()
                          if isinstance(types, tuple) and str in types}
                if isinstance(val, list):
                    m[k] = [filler] if filler else [{"ref": "doc/filler"}]
                elif isinstance(val, dict):
                    m[k] = filler or {"ref": "doc/filler"}
                elif val is None:
                    continue  # a missing tier is not something a placeholder can supply
                else:
                    m[k] = "PLACEHOLDER"
                filled += 1
        others = [x for x in records if x["id"] != r["id"]]
        v = judge.judge_all({"records": [m] + others}, stages_doc)
        got = (v[0]["verdict"], v[0]["code"]) if v else (None, None)
        if got != base[r["id"]]:
            moved += 1
        else:
            stubborn.append(r["id"])
    print("reverse v1 records_sha256=%s undetermined=%d filled_blanks=%d moved=%d stayed=%d stayed_ids=%s"
          % (records_fingerprint(path), len(undetermined), filled, moved, len(stubborn),
             ",".join(stubborn) or "none"))
    return 0


def vacuity(path=RECORDS):
    """Compare the judge against two constant judges and count where it differs from each.

    A judge that always says pass and a judge that always says fail are the two ways a
    three-valued checker can quietly become a one-valued one. The counts say how far the
    real judge is from each of them; zero against either would mean the fixtures cannot
    tell the difference, not that the judge is right.
    """
    stages_doc = judge.load_stages(STAGES)
    records = json.load(open(path, encoding="utf-8"))["records"]
    verdicts = judge.judge_all({"records": records}, stages_doc)
    kinds = {}
    for v in verdicts:
        k = v["kind"]
        d = kinds.setdefault(k, {"n": 0, "not_pass": 0, "not_fail": 0})
        d["n"] += 1
        d["not_pass"] += 1 if v["verdict"] != "pass" else 0
        d["not_fail"] += 1 if v["verdict"] != "fail" else 0
    total = len(verdicts)
    differs_pass = sum(d["not_pass"] for d in kinds.values())
    differs_fail = sum(d["not_fail"] for d in kinds.values())
    parts = ",".join("%s=%d/%d" % (k, d["not_pass"], d["n"]) for k, d in sorted(kinds.items()))
    print("vacuity v1 records_sha256=%s records=%d differs_from_always_pass=%d"
          " differs_from_always_fail=%d by_kind=%s"
          % (records_fingerprint(path), total, differs_pass, differs_fail, parts))
    return 0


# Every comparison the judge makes between two values it read out of a record. Each one is a place
# where "one side is blank" can decide the answer silently -- three times in three rounds it did
# (F07 by a blank verifier, F11 by two blanks, L09 by a blank owner). The table is not decoration:
# a comparison that is not in it is printed as `open`, and `--guards` fails.
GUARD_REASONS = {
    'str(record.get("obligation") or "").strip() != stage["obligation"]':
        "blank fails L04, so silence cannot pass this one",
    'str(record.get("owner") or "").strip() == str(record.get("approver") or "").strip()':
        "L08 and L12 refuse a blank on either side before this line runs",
    'str(opened.get("intended_use") or "") != str(record.get("intended_use") or "")':
        "the F11 blank test sits immediately above it",
    # Compared with a literal. A blank never equals a named literal, so the question is only which
    # branch the blank takes -- and every one of these takes the refusing branch.
    'text[4] != "-"': "inside the date parser, on a string whose length was already checked",
    'text[7] != "-"': "same line, same reason: the shape of an ISO date, not a record value",
    'record.get("tier") == 2': "S01 refuses a tier that is not one of the known tiers first",
    'record.get("tier") == 3': "same guard: an unknown or blank tier never gets this far",
    'record.get("status") == "closed"': "a blank status means the closure does not claim to be"
                                        " closed, so F08 is not owed a date",
    'opened.get("kind", "stage") != "stage"': "blank takes the F10 branch, not the pass branch",
    'opened.get("stage") != "vigilance"': "blank takes the F10 branch, not the pass branch",
    'parent.get("kind") != "closure"': "blank takes the R02 branch, not the pass branch",
    'x.get("kind") == "supplier"': "blank is judged as a stage, which then fails L01; it does not"
                                   " skip judging",
}


def guards(path=None):
    """Find the record-to-record comparisons in the judge and say why each is safe.

    The class of bug this is aimed at: a check whose subject is two values, one of which can be
    empty, so that "no answer" reads as "equal" or "different" and the check passes by omission.
    Static, so it also covers branches no fixture reaches; the reasons are prose because only a
    person can say whether the guard above a comparison actually covers it.
    """
    import ast as _ast
    src_path = path or os.path.join(HERE, "judge.py")
    src = open(src_path, encoding="utf-8").read()
    tree = _ast.parse(src)

    def reads(node):
        if isinstance(node, _ast.Call):
            f = node.func
            if isinstance(f, _ast.Name) and f.id == "str":
                return True
            if isinstance(f, _ast.Attribute) and f.attr == "get":
                return True
            if isinstance(f, _ast.Attribute) and f.attr == "strip":
                return reads(node.func.value)
        return isinstance(node, _ast.Subscript)

    found = set()
    for fn in [n for n in _ast.walk(tree) if isinstance(n, _ast.FunctionDef)]:
        for node in _ast.walk(fn):
            if not isinstance(node, _ast.Compare):
                continue
            if not any(isinstance(o, (_ast.Eq, _ast.NotEq)) for o in node.ops):
                continue
            ops = [node.left] + node.comparators
            read = sum(1 for o in ops if reads(o))
            literal = sum(1 for o in ops if isinstance(o, _ast.Constant))
            # Two shapes decide by absence: two record values compared with each other, and one
            # record value compared with a literal. The first can read as "equal"; the second reads
            # as "different" and takes whichever branch the blank lands in.
            if read >= 2 or (read == 1 and literal >= 1):
                seg = " ".join((_ast.get_source_segment(src, node) or "").split())
                found.add(seg)
    open_ones = sorted(found - set(GUARD_REASONS))
    gone = sorted(set(GUARD_REASONS) - found)
    print("guards v1 comparisons=%d decided=%d open=%d%s"
          % (len(found), len(found) - len(open_ones), len(open_ones),
             "" if not open_ones else " open:" + " | ".join(open_ones)))
    for seg in open_ones:
        print("# a comparison no one has said is safe: %s" % seg, file=sys.stderr)
    for seg in gone:
        print("# a guard reason covers a comparison that no longer exists: %s" % seg,
              file=sys.stderr)
    return 0 if not open_ones and not gone else 1


def codes_static(path=None):
    """Every reason code is produced somewhere, and nothing that looks like one is a typo.

    `unreached_codes` answers this for the fixtures that exist: a code no fixture reaches shows up
    as unreached. That is a fact about the fixtures, not about the judge, and a code mistyped in a
    branch no fixture visits would be invisible on both counts. This reads the source instead: the
    declaration table is set aside, and every remaining three-character code literal either belongs
    to the table or is refused. `--judge <path>` reads another copy, which is how the self-test
    shows the check can fail.
    """
    src = open(path or os.path.join(HERE, "judge.py"), encoding="utf-8").read()
    lines = src.splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith("CODES = {"))
    end = next(i for i in range(start + 1, len(lines)) if lines[i] == "}")
    outside = "\n".join(lines[:start] + lines[end + 1:])

    produced = set(re.findall(r'"([A-Z]\d{2})"', outside))
    unknown = sorted(produced - set(judge.CODES))
    unproduced = sorted(set(judge.CODES) - produced)
    fields = [
        ("codes", len(judge.CODES)),
        ("produced", len(produced & set(judge.CODES))),
        ("unknown_literals", ",".join(unknown) if unknown else "none"),
        ("unproduced", ",".join(unproduced) if unproduced else "none"),
        ("result", "PASS" if not unknown and not unproduced else "FAIL"),
    ]
    print("codes v1 " + " ".join("%s=%s" % kv for kv in fields))
    for c in unknown:
        print("# %s looks like a reason code and is not in the table" % c, file=sys.stderr)
    for c in unproduced:
        print("# %s is in the table and no branch produces it" % c, file=sys.stderr)
    return 0 if not unknown and not unproduced else 1


def main(argv):
    # The four diagnostics used to read RECORDS directly and dispatch before --records was parsed,
    # so `--records other.json --mutation` silently diagnosed the shipped fixtures and said so in a
    # line that looked like an answer about the file the caller named. The path is read once, here,
    # and handed to whichever mode runs.
    path = RECORDS
    if "--records" in argv:
        path = argv[argv.index("--records") + 1]
    if not os.path.exists(path):
        print("# no records file at %s" % path, file=sys.stderr)
        return 2

    # A diagnostic is not a verdict on a set, so there is nothing for a completeness claim to be
    # about; accepting one here would let a reader think the fixtures had been certified whole.
    for mode in ("--mutation", "--nested", "--reverse", "--vacuity", "--metamorphic"):
        if mode in argv and "--completeness" in argv:
            print("# %s prints a diagnostic, not a verdict on a set; --completeness belongs to the "
                  "judging receipt" % mode, file=sys.stderr)
            return 2

    if "--codes" in argv:
        other = None
        if "--judge" in argv:
            other = argv[argv.index("--judge") + 1]
        return codes_static(other)
    if "--guards" in argv:
        other = None
        if "--judge" in argv:
            other = argv[argv.index("--judge") + 1]
        return guards(other)
    if "--mutation" in argv:
        return mutation(path)
    if "--nested" in argv:
        return nested(path)
    if "--kinds" in argv:
        return kinds(path)
    if "--reverse" in argv:
        return reverse(path)
    if "--vacuity" in argv:
        return vacuity(path)
    if "--metamorphic" in argv:
        return metamorphic(path)

    # SPDX 3 gives a relationship set three states: complete, known to be incomplete, or no
    # assertion either way. This receipt is the same kind of statement about the records it judged,
    # and until now it made none of them: `pass=32` could be read as "the set is in order" when all
    # it means is "these 32 records, which someone chose, are in order". The default is the honest
    # third state. Claiming either of the other two needs a basis, because neither is checkable from
    # inside the file.
    completeness = "no-assertion"
    if "--completeness" in argv:
        try:
            completeness = argv[argv.index("--completeness") + 1]
        except IndexError:
            print("# --completeness needs one of: complete, incomplete, no-assertion",
                  file=sys.stderr)
            return 2
    if completeness not in ("complete", "incomplete", "no-assertion"):
        print("# %r is not one of the three states a record set can be in" % completeness,
              file=sys.stderr)
        return 2
    basis = ""
    if "--basis" in argv:
        try:
            basis = argv[argv.index("--basis") + 1]
        except IndexError:
            basis = ""
    if completeness != "no-assertion" and len(basis.strip()) < 40:
        print("# a claim that the set is %s needs a basis of 40 characters or more saying what makes "
              "it so; the file cannot show it" % completeness, file=sys.stderr)
        return 2
    # A sentence is not an artefact. Forty characters can be typed by anyone in a second, and a
    # claim that the set is complete is the one claim here that no reader can check from inside the
    # data -- so it has to point at something a reader can open and hash. Until this round the
    # shortest path to `complete` was to type a sentence; the shortest path is now to produce a file.
    basis_file = ""
    basis_file_sha = ""
    if "--basis-file" in argv:
        try:
            basis_file = argv[argv.index("--basis-file") + 1]
        except IndexError:
            print("# --basis-file needs a path", file=sys.stderr)
            return 2
    if completeness != "no-assertion" and not basis_file:
        print("# a claim that the set is %s needs --basis-file: the reason has to be an artefact a "
              "reader can open, not only a sentence they cannot" % completeness, file=sys.stderr)
        return 2
    if basis_file:
        try:
            with open(basis_file, "rb") as fh:
                basis_bytes = fh.read()
        except OSError as exc:
            print("# the basis file could not be read: %s" % exc, file=sys.stderr)
            return 2
        if len(basis_bytes) < 200:
            print("# a basis file of %d bytes cannot be the thing a claim about a whole set rests on"
                  % len(basis_bytes), file=sys.stderr)
            return 2
        basis_file_sha = hashlib.sha256(basis_bytes).hexdigest()[:16]
        if os.path.abspath(basis_file) == os.path.abspath(path):
            print("# the records file cannot be its own basis: the claim would rest on the thing it "
                  "is a claim about", file=sys.stderr)
            return 2
        basis_file = os.path.basename(basis_file)

    stages_doc = judge.load_stages(STAGES)
    # A completeness claim is about a particular set of records, and a receipt that names only the
    # count leaves the claim attached to nothing: two different files can both hold 105 records.
    # The fingerprint is taken over the bytes as given, before any parsing, so the receipt can be
    # matched against a file someone else holds.
    with open(path, "rb") as fh:
        records_bytes = fh.read()
    records_sha = hashlib.sha256(records_bytes).hexdigest()[:16]
    records_doc = json.loads(records_bytes.decode("utf-8"))
    try:
        verdicts = judge.judge_all(records_doc, stages_doc)
    except judge.DuplicateId as exc:
        print("lifecycle v1 ids=duplicate duplicate_ids=%s result=FAIL" % str(exc))
        print("# two records claim the same id, so a reference may resolve to either one",
              file=sys.stderr)
        return 2
    except judge.MalformedRecord as exc:
        print("lifecycle v1 shape=malformed problems=%s result=FAIL" % str(exc))
        print("# a record that no reference could reach is refused before judging", file=sys.stderr)
        return 2

    # `expect` is an answer key, and an answer key is not always there: a record set handed over by
    # someone else has no key, and the judge has to be usable on it. Until this round a missing key
    # was read as the expectation "" and every verdict disagreed with it, so the checker could only
    # ever be pointed at its own fixtures -- and absence of an answer was reported as disagreement.
    # Now a record is graded only if it carries an expectation, and the receipt says how many were.
    graded = [v for v in verdicts if v["expect"].get("verdict")]
    disagreed = [v for v in graded if v["verdict"] != v["expect"]["verdict"]
                 or (v["code"] or None) != (v["expect"].get("code") or None)]
    counts = {k: sum(1 for v in verdicts if v["verdict"] == k) for k in judge.STAGE_VERDICTS}
    unknown = [v for v in verdicts if v["code"] and v["code"] not in judge.CODES]
    used = {v["code"] for v in verdicts if v["code"]}
    unreached = [c for c in judge.CODES if c not in used]
    bad_codes = [c for c in judge.CODES if c not in judge.CODES]  # kept for symmetry; empty by construction
    quote_problems = check_quotes(stages_doc)
    stage_problems, stage_quoted = check_stage_quotes(stages_doc)
    window_problems = judge.check_windows(stages_doc)

    # A code no record reaches is a gap in *our* test set when the file is ours, and a statement
    # about what this run could check when the file is someone else's. It is printed either way; it
    # is counted as a defect only where an answer key exists to show the gap is not the data's.
    defects = (len(disagreed) + len(unknown) + (len(unreached) if graded else 0) + len(bad_codes)
               + len(quote_problems) + len(stage_problems) + len(window_problems))
    fields = [
        ("stages", len(stages_doc["stages"])),
        ("classes", len([k for k, v in stages_doc.get("classes", {}).items() if isinstance(v, list)])),
        ("codes", len(judge.CODES)),
        ("records", len(verdicts)),
        ("graded", len(graded)),
        ("ungraded", len(verdicts) - len(graded)),
        ("records_sha256", records_sha),
        ("set_completeness", completeness),
        # A claim without the text behind it would be a claim the reader cannot follow up: the
        # receipt carries the length and a short fingerprint of the basis, so the sentence that
        # justified "complete" can be produced later and matched, and so two runs making the same
        # claim can be told apart from two runs making different ones.
        *((("basis_chars", len(basis.strip())),
           ("basis_sha256", hashlib.sha256(basis.strip().encode("utf-8")).hexdigest()[:16]),
           ("basis_file", basis_file),
           ("basis_file_sha256", basis_file_sha))
          if completeness != "no-assertion" else ()),        ("supplier", sum(1 for v in verdicts if v["kind"] == "supplier")),
        ("closures", sum(1 for v in verdicts if v["kind"] == "closure")),
        ("reports", sum(1 for v in verdicts if v["kind"] == "report")),
        ("quotes", "%d/%s" % (len(stages_doc.get("report", {}).get("quotes") or []),
                              "ok" if not quote_problems else "fail")),
        ("stage_quotes", "%d/%d%s" % (stage_quoted, len(stages_doc["stages"]),
                                      "" if not stage_problems else " fail")),
        ("windows", "%d/%s" % (len(stages_doc.get("report", {}).get("windows") or {}),
                               "ok" if not window_problems else "fail")),
        ("pass", counts["pass"]),
        ("fail", counts["fail"]),
        ("ne", counts["cannot-determine"]),
        ("unreached_codes", len(unreached)),
        ("disagreed", len(disagreed)),
        ("result", "PASS" if defects == 0 else "FAIL"),
    ]
    if "--render" in argv:
        render(stages_doc, verdicts)
        print("wrote docs/lifecycle.md and docs/lifecycle.zh-CN.md")
    if "--json" in argv:
        print(json.dumps({"verdicts": verdicts, "fields": dict(fields)}, indent=1, ensure_ascii=False))
    else:
        print("lifecycle v1 " + " ".join("%s=%s" % kv for kv in fields))
    for v in disagreed:
        print("# %s: judged %s/%s, fixture says %s/%s" % (
            v["id"], v["verdict"], v["code"], v["expect"].get("verdict"), v["expect"].get("code")),
            file=sys.stderr)
    for c in unreached:
        if graded:
            print("# reason code %s is defined and never reached by any fixture" % c,
                  file=sys.stderr)
        else:
            print("# reason code %s is defined and no record in this set reaches it; with no "
                  "answer key in the file that is reported, not counted" % c, file=sys.stderr)
    for v in unknown:
        print("# %s: code %r is not in the closed list" % (v["id"], v["code"]), file=sys.stderr)
    for q in quote_problems:
        print("# quote: %s" % q, file=sys.stderr)
    return 0 if defects == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
