# -*- coding: utf-8 -*-
"""Judge a lifecycle record at one stage, and a supplier record at one tier.

Three verdicts, the same as the rest of this repository: pass, fail, cannot-determine.
A missing field is never a pass. `cannot-determine` means "the record as handed over
does not carry what this stage asks for", and it is the verdict for every absent
field rather than a quarter of a decision.

This is a first increment, not a lifecycle: eight stages are named, each with two
evidence kinds, and a supplier record with five checks. It does not judge whether an
obligation was met in substance -- only whether the record holds the pieces that make
the claim decidable, and it says so in every reply.
"""

CODES = {
    "L01": ("stage-unknown", "the record names a stage this module does not know"),
    "L02": ("device-class-absent", "no device class, so the obligation cannot be fixed"),
    "L03": ("intended-use-absent", "no intended use, so validation has nothing to point at"),
    "L04": ("obligation-mismatch", "the claim names an obligation that belongs to another stage"),
    "L05": ("evidence-absent", "no evidence of either kind this stage asks for"),
    "L06": ("evidence-undated", "evidence without a reference or a date"),
    "L07": ("rule-version-unpinned", "no known rule version, so the same record may be judged differently later"),
    "L08": ("approver-absent", "no approver, so nobody is answerable for the decision"),
    "L09": ("self-approval", "the owner and the approver are the same party"),
    "L10": ("class-evidence-absent", "the class asks for evidence this record does not carry"),
    "L11": ("class-unknown", "the device class is not one this module knows"),
    "L12": ("owner-absent", "no owner, so the approver has nothing to be compared with"),
    "L13": ("evidence-kind-absent", "an evidence item says what it references but not what it is"),
    "L14": ("evidence-ref-malformed", "an evidence reference is not shaped like a reference this set uses"),
    "L15": ("evidence-kind-unknown", "an evidence item claims a kind the stage document does not name"),
    "S01": ("tier-absent", "the supplier's tier is not named or not known"),
    "S02": ("qualification-absent", "no qualification evidence with a reference and a validity date"),
    "S03": ("audit-expired", "the audit's validity ended before the as_of date"),
    "S04": ("change-notice-absent", "a critical component moved without a change notice"),
    "S05": ("flow-down-absent", "a tier above one carries no flow-down list"),
    "S06": ("outsource-record-absent", "a process was outsourced and no process record names it"),
    "S07": ("flow-down-incomplete", "a flow-down entry names neither the supplier nor a reference"),
    "S08": ("chain-absent", "a tier-3 supplier names nothing about the tiers above it"),
    "S09": ("chain-unresolved", "a chain link names a supplier this record set does not contain, or itself"),
    "S10": ("controls-unverified", "an outsourced process at tier 3 carries no reference to how the tier below was controlled"),
    "S23": ("ref-malformed", "a reference in this supplier record is not shaped like a reference this set uses"),
    "S24": ("qualification-kind-unknown", "a qualification claims a kind the stage document does not name"),
    "S22": ("validity-not-a-date", "a qualification or audit validity string a calendar cannot produce"),
    "F01": ("capa-absent", "a closure that names no corrective-action record"),
    "F02": ("containment-absent", "no containment step with a date"),
    "F03": ("root-cause-absent", "no root-cause step with a date"),
    "F04": ("action-absent", "no corrective action step with a date"),
    "F05": ("effectiveness-absent", "no effectiveness-verification step with a date"),
    "F06": ("steps-out-of-order", "the steps are dated in an order the flow cannot have had"),
    "F07": ("closure-self-verified", "the party that verified effectiveness is the party that acted"),
    "F08": ("closure-date-after-check", "the closure is dated before the effectiveness check it depends on"),
    "F09": ("vigilance-absent", "a closure that names no vigilance record"),
    "F10": ("vigilance-unresolved", "the named vigilance record is not in this set, or is not a vigilance record"),
    "F11": ("vigilance-other-device", "the closure and the vigilance record it names cannot be shown"
                                      " to be about the same intended use: one names none, or they differ"),
    "F12": ("date-not-a-date", "a step or the closure carries a string a calendar cannot produce"),
    "F13": ("step-unattributed", "a step names nobody who performed it, so who acted cannot be read"),
    "F14": ("step-ref-malformed", "a step's reference is not shaped like a reference this set uses"),
    "R01": ("report-closure-absent", "a report that names no closure it belongs to"),
    "R02": ("report-closure-unresolved", "the named closure is not in this set"),
    "R03": ("report-late", "the report is dated beyond the window the rule allows"),
    "R04": ("report-body-absent", "no incident description or seriousness classification"),
    "R05": ("report-other-device", "the report names a different device than the closure it belongs to"),
    "R06": ("seriousness-unknown", "a seriousness classification the stage document gives no window for"),
    "R07": ("report-date-absent-or-unreadable", "no awareness or report date, or one a calendar cannot produce"),
}

STAGE_VERDICTS = ("pass", "fail", "cannot-determine")

# A reference here is not a file that can be opened; there is nothing in this repository to open it
# against. What can still be required is that it be shaped like the references this set uses:
# a namespace, a slash, and a term. "forty x's" is not a weaker reference than `doc/xyz`, it is not
# a reference at all, and it used to be accepted because nobody looked past "not empty".
REF_NAMESPACES = ("doc", "cert", "audit", "capa", "flow", "cn", "verify", "process", "fd")


def _ref_problem(value):
    text = str(value).strip()
    head, _, term = text.partition("/")
    if head not in REF_NAMESPACES or not term:
        return True
    return any(ch not in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789._-" for ch in term)


def _blank(value):
    return value is None or (isinstance(value, str) and not value.strip())


def _calendar_date(value):
    """Return True only for a plain ISO date that exists on a calendar.

    Sorting strings is not reading dates: "aaa" < "bbb" < "ccc" is in order, and so
    is "2026-02-31". The flow check below compares strings, so this runs first and
    refuses anything a calendar cannot produce.
    """
    import datetime
    text = str(value)
    if len(text) != 10 or text[4] != "-" or text[7] != "-":
        return False
    try:
        datetime.date.fromisoformat(text)
    except ValueError:
        return False
    return True


def check_windows(stages_doc):
    """The day counts the judge applies have to be the day counts it quotes.

    `windows` holds three numbers; the three sentences below it are the only reason those numbers
    are not mine. Nothing until now compared the two: a window could be changed to 14 while the
    quotation still said 15, and every receipt would read pass. This ties each class to its quoted
    sentence in both directions -- the number in `supports`, and the number in the sentence itself.
    """
    import re as _re
    problems = []
    report = stages_doc.get("report") or {}
    windows = report.get("windows") or {}
    quotes = report.get("quotes") or []
    quoted = {}
    for q in quotes:
        klass = q.get("class")
        if klass not in windows:
            problems.append("a sentence is quoted for class %r, which has no window" % klass)
            continue
        if klass in quoted:
            problems.append("class %r has two quoted sentences" % klass)
            continue
        quoted[klass] = q
        days = windows[klass]
        supports = str(q.get("supports") or "")
        found = _re.search(r"(\d+)\s*days", supports)
        if not found:
            problems.append("the sentence for %r is described without a day count" % klass)
        elif int(found.group(1)) != days:
            problems.append("class %r judges on %d days and its description says %s"
                            % (klass, days, found.group(1)))
        text = str(q.get("text") or "")
        if not _re.search(r"\b%d days\b" % days, text):
            problems.append("the sentence quoted for %r does not contain '%d days'" % (klass, days))
    for klass in windows:
        if klass not in quoted:
            problems.append("class %r has a window and no quoted sentence behind it" % klass)
    return problems


def load_stages(path):
    import json
    return json.load(open(path, encoding="utf-8"))


def judge_stage(record, stages_doc):
    """Return (verdict, code or None). The first failing check names the reason."""
    by_id = {s["id"]: s for s in stages_doc["stages"]}
    stage = by_id.get(str(record.get("stage") or "").strip())
    if stage is None:
        return "cannot-determine", "L01"
    if _blank(record.get("device_class")):
        return "cannot-determine", "L02"
    device_class = str(record["device_class"]).strip()
    if device_class not in stages_doc.get("classes", {}):
        return "cannot-determine", "L11"
    if _blank(record.get("intended_use")):
        return "cannot-determine", "L03"
    if str(record.get("obligation") or "").strip() != stage["obligation"]:
        return "fail", "L04"
    evidence = record.get("evidence") or []
    kinds = {str(e.get("kind") or "").strip() for e in evidence if isinstance(e, dict)}
    if not kinds.intersection(stage["evidence"]):
        return "cannot-determine", "L05"
    for e in evidence:
        if not isinstance(e, dict) or _blank(e.get("ref")) or _blank(e.get("at")):
            return "cannot-determine", "L06"
        # Evidence is three things: what it is, what it points at, when. Two were required. An item
        # with no kind contributed to nothing -- it counted toward no requirement and was silently
        # discarded -- so a record could carry a claim with no subject and still read pass.
        if _blank(e.get("kind")):
            return "cannot-determine", "L13"
        # Nothing can be opened at a reference, but a string that is not shaped like one is not a
        # reference with a weaker guarantee -- it is a string standing where a reference goes.
        if _ref_problem(e.get("ref")):
            return "cannot-determine", "L14"
        # Any string used to be a kind. A name the stage document never declares therefore matched
        # no requirement -- and because nothing compared it to anything, the item was neither an
        # error nor a contribution: it was invisible, and the record could carry a claim whose
        # subject is nonsense and still read pass.
        if str(e.get("kind")).strip() not in stages_doc.get("evidence_kinds", ()):
            return "cannot-determine", "L15"
        # "not-a-date" is a string, so the blank test above let it through: a stage whose evidence
        # was produced "yesterday" came back pass. A day the calendar cannot produce is the same
        # defect as no day at all -- undated evidence -- so it keeps the same code.
        if _date_problem("evidence", e.get("at")):
            return "cannot-determine", "L06"
    extra = stages_doc["classes"].get(device_class) or []
    if [k for k in extra if k not in kinds]:
        return "cannot-determine", "L10"
    if str(record.get("rule_version") or "").strip() not in stages_doc["versions"]:
        return "cannot-determine", "L07"
    if _blank(record.get("approver")):
        return "cannot-determine", "L08"
    # The self-approval check compares two names. Blank one and they differ, so the check passed --
    # the third time this shape appeared: a comparison deciding itself by the absence of an operand.
    if _blank(record.get("owner")):
        return "cannot-determine", "L12"
    if str(record.get("owner") or "").strip() == str(record.get("approver") or "").strip():
        return "fail", "L09"
    return "pass", None


def judge_supplier(record, stages_doc, known_ids=None):
    as_of = stages_doc["as_of"]
    tiers = set(stages_doc["supplier"]["tiers"])
    if record.get("tier") not in tiers:
        return "cannot-determine", "S01"
    qual = record.get("qualification") or []
    # Same question as the stage and closure judges now ask: a reference that is not shaped like one
    # is a string standing where a reference goes. Qualification, audit, change notice, process
    # record, flow-down and chain references were all accepted on "not empty" alone.
    for q in qual:
        if isinstance(q, dict) and not _blank(q.get("ref")) and _ref_problem(q.get("ref")):
            return "cannot-determine", "S23"
        if isinstance(q, dict) and not _blank(q.get("kind")) and \
                str(q.get("kind")).strip() not in stages_doc.get("qualification_kinds", ()):
            return "cannot-determine", "S24"
    good = [q for q in qual if isinstance(q, dict) and not _blank(q.get("ref"))
            and not _blank(q.get("kind")) and not _blank(q.get("valid_to"))]
    if not good:
        return "cannot-determine", "S02"
    for q in good:
        if not _calendar_date(str(q["valid_to"])):
            return "fail", "S22"
    audit = record.get("audit") or {}
    if not isinstance(audit, dict) or _blank(audit.get("ref")) or _blank(audit.get("valid_to")):
        return "cannot-determine", "S02"
    if _ref_problem(audit["ref"]):
        return "cannot-determine", "S23"
    if not _calendar_date(str(audit["valid_to"])):
        return "fail", "S22"
    if str(audit["valid_to"]) < as_of:
        return "fail", "S03"
    critical = bool(record.get("critical_component"))
    notice = record.get("change_notice") or {}
    if critical and (not isinstance(notice, dict) or _blank(notice.get("ref"))):
        return "cannot-determine", "S04"
    if isinstance(notice, dict) and not _blank(notice.get("ref")) and _ref_problem(notice["ref"]):
        return "cannot-determine", "S23"
    if record.get("outsource_process"):
        proc = record.get("process_record") or {}
        if not isinstance(proc, dict) or _blank(proc.get("ref")):
            return "cannot-determine", "S06"
        if _ref_problem(proc["ref"]):
            return "cannot-determine", "S23"
    if record.get("tier") == 2 and not (record.get("flow_down") or []):
        return "cannot-determine", "S05"
    for entry in record.get("flow_down") or []:
        if not isinstance(entry, dict) or _blank(entry.get("supplier")) or _blank(entry.get("ref")):
            return "cannot-determine", "S07"
        if _ref_problem(entry["ref"]):
            return "cannot-determine", "S23"
    if record.get("tier") == 3:
        chain = record.get("chain") or []
        if not isinstance(chain, list) or not chain:
            return "cannot-determine", "S08"
        for link in chain:
            if not isinstance(link, dict) or _blank(link.get("supplier")) or _blank(link.get("ref")):
                return "cannot-determine", "S07"
            if _ref_problem(link["ref"]):
                return "cannot-determine", "S23"
            name = str(link["supplier"])
            if name == record.get("id") or name not in (known_ids or set()):
                return "cannot-determine", "S09"
        if record.get("outsource_process"):
            ver = record.get("verification") or {}
            if not isinstance(ver, dict) or _blank(ver.get("ref")):
                return "cannot-determine", "S10"
            if _ref_problem(ver["ref"]):
                return "cannot-determine", "S23"
    return "pass", None


STEP_ORDER = ("containment", "root-cause", "action", "effectiveness")


def judge_closure(record, by_id=None):
    """A field safety corrective action is a flow: four dated steps and a closure.

    The judge does not ask whether the action was right; it asks whether the record
    shows a sequence a person could have actually run, and whether the party that
    verified effectiveness is somebody other than the party that acted.
    """
    if _blank(record.get("capa_ref")):
        return "cannot-determine", "F01"
    steps = record.get("steps") or {}
    if not isinstance(steps, dict):
        return "cannot-determine", "F02"
    for name, code in (("containment", "F02"), ("root-cause", "F03"),
                       ("action", "F04"), ("effectiveness", "F05")):
        st = steps.get(name)
        if not isinstance(st, dict) or _blank(st.get("ref")) or _blank(st.get("at")):
            return "cannot-determine", code
    # A step is a reference, a date and a party. Two of the three were required; the third was
    # free. Blank the party who verified effectiveness and the self-verification check below found
    # nothing to compare, so it passed -- a rule defeated by saying less. It is refused now, with
    # its own code, because "who acted cannot be read" is a different thing from "the step is
    # missing": the step is there, and it is anonymous.
    for name in STEP_ORDER:
        if _blank(steps[name].get("by")):
            return "cannot-determine", "F13"
    # The stage judge asks of a reference what can be asked of one here: is it shaped like a
    # reference. The same question was never asked of the four closure steps, so a step could point
    # at forty x's and the flow still read pass.
    for name in STEP_ORDER:
        if _ref_problem(steps[name].get("ref")):
            return "cannot-determine", "F14"
    dates = [str(steps[n]["at"]) for n in STEP_ORDER]
    for d in dates:
        if not _calendar_date(d):
            return "fail", "F12"
    if dates != sorted(dates):
        return "fail", "F06"
    eff = steps["effectiveness"]
    actor = (steps["action"].get("by") or record.get("owner") or "").strip()
    verifier = (eff.get("by") or "").strip()
    if verifier and actor and verifier == actor:
        return "fail", "F07"
    closed = record.get("closed_at")
    if not _blank(closed) and not _calendar_date(str(closed)):
        return "fail", "F12"
    if not _blank(closed) and str(closed) < str(eff["at"]):
        return "fail", "F08"
    if _blank(closed) and record.get("status") == "closed":
        return "cannot-determine", "F08"
    if _blank(record.get("vigilance_ref")):
        return "cannot-determine", "F09"
    opened = (by_id or {}).get(str(record["vigilance_ref"]))
    if opened is None or opened.get("kind", "stage") != "stage" or opened.get("stage") != "vigilance":
        return "cannot-determine", "F10"
    # The comparison below is only a comparison if both sides say which device the action is about.
    # Blank both and they are equal, so the check passed by omission -- the same bypass as a step
    # with no party. The report judge already refuses this shape (`R05`: no device on either side is
    # cannot-determine, not a match); the closure did not.
    if _blank(record.get("intended_use")) or _blank(opened.get("intended_use")):
        return "cannot-determine", "F11"
    if str(opened.get("intended_use") or "") != str(record.get("intended_use") or ""):
        return "fail", "F11"
    return "pass", None


def judge_report(record, stages_doc, by_id=None):
    """A serious-incident report is the third record in the chain: closure, report, event.

    The window is read from the stage document rather than memorised, and a report whose
    date runs past it is a fail -- not a cannot-determine -- because the record itself
    carries the evidence of the lateness.
    """
    if _blank(record.get("description")) or _blank(record.get("seriousness")):
        return "cannot-determine", "R04"
    windows = stages_doc.get("report", {}).get("windows") or {"serious": 15}
    cls = str(record.get("seriousness") or "")
    if cls not in windows:
        return "cannot-determine", "R06"
    window = int(windows[cls])
    if _blank(record.get("closure_ref")):
        return "cannot-determine", "R01"
    parent = (by_id or {}).get(str(record["closure_ref"]))
    if parent is None or parent.get("kind") != "closure":
        return "cannot-determine", "R02"
    dev, parent_dev = str(record.get("device") or ""), str(parent.get("device") or "")
    if not dev or not parent_dev:
        return "cannot-determine", "R05"
    if dev != parent_dev:
        return "fail", "R05"
    aware, sent = record.get("aware_at"), record.get("report_at")
    if _blank(aware) or _blank(sent):
        return "cannot-determine", "R07"
    if not _calendar_date(str(aware)) or not _calendar_date(str(sent)):
        return "fail", "R07"
    if _days_between(aware, sent) > window:
        return "fail", "R03"
    return "pass", None


def _days_between(a, b):
    import datetime
    d1 = datetime.date.fromisoformat(str(a))
    d2 = datetime.date.fromisoformat(str(b))
    return (d2 - d1).days


class DuplicateId(Exception):
    """Two records claim the same id, so a reference can resolve to either twin."""


class MalformedRecord(Exception):
    """A record no reference could ever reach: no id, an id that is not a string,
    an id with spaces around it, or a kind that is not one of the four."""


KINDS = ("stage", "supplier", "closure", "report")

# What each field is allowed to be. The judge used to read only the fields it
# knew and ignore the rest, which meant a field with a typo in its name, or a
# field whose value was [] where a sentence belonged, moved nothing and said
# nothing. Two readings of the same file -- one with `owner: "a"`, one with
# `owner: []` -- both passed; so did a record carrying `intended_usee`. The
# answer is a schema: an unknown key, or a value of the wrong kind, is a record
# that cannot be judged, not a record that passes.
#
# None is allowed only where a fixture legitimately carries it (an absent audit
# and an absent tier); `bool` is kept apart from `int` because Python would
# otherwise accept True where a tier number belongs.
SHAPES = {
    "id": (str,),
    "kind": (str,),
    "stage": (str,),
    "device": (str,),
    "device_class": (str,),
    "intended_use": (str,),
    "owner": (str,),
    "approver": (str,),
    "obligation": (str,),
    "rule_version": (str,),
    "description": (str,),
    "seriousness": (str,),
    "status": (str,),
    "supplier": (str,),
    "closure_ref": (str,),
    "capa_ref": (str,),
    "vigilance_ref": (str,),
    "aware_at": (str,),
    "closed_at": (str,),
    "report_at": (str,),
    "tier": (int, type(None)),
    "critical_component": (bool,),
    "outsource_process": (bool, str),
    "evidence": (list,),
    "chain": (list,),
    "flow_down": (list,),
    "qualification": (list,),
    "audit": (dict, type(None)),
    "change_notice": (dict,),
    "process_record": (dict,),
    "steps": (dict,),
    "verification": (dict,),
    "expect": (dict,),
}
NESTED_SCALARS = (str, int, float, bool, type(None))

# What the objects inside a field's list or dict are allowed to hold. Without
# this, a date could be `true` and a name could be `-1` and the record still
# passed: `steps[...].by` was even called with `.strip()`, so a boolean there
# raised an AttributeError instead of a refusal. Sub-keys are optional -- one
# fixture's chain link carries no ref, which is a chain that names no flow
# evidence -- but a sub-key the judge does not know is refused for the same
# reason a top-level one is.
STEP = {"ref": (str,), "at": (str,), "by": (str,)}
NESTED_SPEC = {
    "evidence": {"kind": (str,), "ref": (str,), "at": (str,)},
    "chain": {"supplier": (str,), "ref": (str,)},
    "flow_down": {"supplier": (str,), "ref": (str,)},
    "qualification": {"kind": (str,), "ref": (str,), "valid_to": (str,)},
    "audit": {"ref": (str,), "valid_to": (str,)},
    "change_notice": {"ref": (str,), "at": (str,)},
    "process_record": {"ref": (str,), "owner": (str,)},
    "verification": {"ref": (str,), "valid_to": (str,)},
    "steps": {"containment": STEP, "root-cause": STEP, "action": STEP, "effectiveness": STEP},
    "expect": {"verdict": (str,), "code": (str, type(None))},
}


def _value_problem(path, value, allowed):
    if isinstance(value, bool) and bool not in allowed:
        return "%s is a boolean, not %s" % (path, " or ".join(t.__name__ for t in allowed))
    if not isinstance(value, allowed):
        return "%s is a %s, not %s" % (path, type(value).__name__,
                                       " or ".join(t.__name__ for t in allowed))
    return None


def _date_problem(path, value):
    """A field that names a day has to hold a day.

    `SHAPES` says these fields are strings, and a string is what "not-a-date" is: it was accepted,
    and a stage whose evidence was produced "yesterday" came back pass. Blank stays allowed here --
    three fixtures say "undated" by leaving the field empty and are refused at the use point with
    their own code, which is a judgement; an impossible date is not a judgement, it is a typo.
    """
    if not isinstance(value, str) or _blank(value):
        return None
    if _calendar_date(value):
        return None
    return "%s is %r, which no calendar produces (YYYY-MM-DD)" % (path, value)


def _nested_problems(path, value, spec):
    """Check one object against a spec: {key: (types,)} or {key: {subspec}}."""
    if not isinstance(value, dict):
        return ["%s is a %s where an object belongs" % (path, type(value).__name__)]
    problems = []
    for k, v in value.items():
        if not isinstance(k, str):
            problems.append("%s has a non-string key %r" % (path, k))
            continue
        if k not in spec:
            problems.append("%s carries %r, which is not a sub-field the judge reads"
                            % (path, k))
            continue
        sub = spec[k]
        if isinstance(sub, dict):
            problems.extend(_nested_problems("%s.%s" % (path, k), v, sub))
        else:
            p = _value_problem("%s.%s" % (path, k), v, sub)
            if p:
                problems.append(p)
    return problems


def _items_problems(path, value, item_spec):
    problems = []
    if not isinstance(value, list):
        return ["%s is a %s where a list belongs" % (path, type(value).__name__)]
    for n, item in enumerate(value):
        problems.extend(_nested_problems("%s[%d]" % (path, n), item, item_spec))
    return problems


def _shape_problems(records):
    problems = []
    for i, r in enumerate(records):
        if not isinstance(r, dict):
            problems.append("#%d is not an object" % i)
            continue
        rid = r.get("id")
        if not isinstance(rid, str) or not rid.strip():
            problems.append("#%d has no string id (%r)" % (i, rid))
        elif rid != rid.strip():
            problems.append("#%d id %r has spaces around it" % (i, rid))
        kind = r.get("kind")
        if kind is not None and (not isinstance(kind, str) or kind not in KINDS):
            problems.append("#%d kind %r is not one of %s" % (i, kind, ", ".join(KINDS)))
        for key, value in r.items():
            if key not in SHAPES:
                problems.append("#%d carries %r, which is not a field the judge reads; "
                                "a name the judge does not know is a fact it cannot hold"
                                % (i, key))
                continue
            allowed = SHAPES[key]
            # bool is a subclass of int; the reverse test keeps True out of a tier
            if isinstance(value, bool) and bool not in allowed:
                problems.append("#%d %s is a boolean, not %s" % (i, key, " or ".join(t.__name__ for t in allowed)))
                continue
            if not isinstance(value, allowed):
                problems.append("#%d %s is a %s, not %s"
                                % (i, key, type(value).__name__, " or ".join(t.__name__ for t in allowed)))
                continue
            if isinstance(value, (dict, list)):
                spec = NESTED_SPEC.get(key)
                path = "%s %s" % (rid or "#%d" % i, key)
                if spec is None:
                    problems.append("%s holds containers but has no declared sub-shape" % path)
                elif isinstance(value, list):
                    for bad in _items_problems(path, value, spec):
                        problems.append(bad)
                else:
                    for bad in _nested_problems(path, value, spec):
                        problems.append(bad)
        # A fixture whose expectation is empty cannot disagree with anything: it
        # would be counted as agreeing no matter what the judge said. `expect` is
        # the only field whose absence of content is a claim about the test itself.
        exp = r.get("expect")
        if isinstance(exp, dict):
            v = exp.get("verdict")
            if v not in ("pass", "fail", "cannot-determine"):
                problems.append("#%d expect.verdict %r is not one of pass, fail, cannot-determine"
                                % (i, v))
            if "code" not in exp:
                problems.append("#%d expect has no code key; a pass states null, not nothing" % i)
            code = exp.get("code")
            if v != "pass" and code is None:
                problems.append("#%d expect.verdict is %r but no code is named" % (i, v))
            if code is not None and code not in CODES:
                problems.append("#%d expect.code %r is not one of the %d codes" % (i, code, len(CODES)))
    return problems


def judge_all(records, stages_doc):
    """Every record, judged; a supplier record is judged by its own five checks."""
    problems = _shape_problems(records["records"])
    if problems:
        raise MalformedRecord("; ".join(problems))
    ids = [r["id"] for r in records["records"]]
    dupes = sorted({i for i in ids if ids.count(i) > 1})
    if dupes:
        raise DuplicateId(", ".join(dupes))
    out = []
    for r in records["records"]:
        kind = r.get("kind", "stage")
        if kind == "supplier":
            ids = {x["id"] for x in records["records"] if x.get("kind") == "supplier"}
            verdict, code = judge_supplier(r, stages_doc, ids)
        elif kind == "closure":
            verdict, code = judge_closure(r, {x["id"]: x for x in records["records"]})
        elif kind == "report":
            verdict, code = judge_report(r, stages_doc, {x["id"]: x for x in records["records"]})
        else:
            verdict, code = judge_stage(r, stages_doc)
        out.append({"id": r["id"], "kind": kind, "verdict": verdict, "code": code,
                    "expect": r.get("expect") or {}})
    return out
