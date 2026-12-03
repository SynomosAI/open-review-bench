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
}

STAGE_VERDICTS = ("pass", "fail", "cannot-determine")


def _blank(value):
    return value is None or (isinstance(value, str) and not value.strip())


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
    extra = stages_doc["classes"].get(device_class) or []
    if [k for k in extra if k not in kinds]:
        return "cannot-determine", "L10"
    if str(record.get("rule_version") or "").strip() not in stages_doc["versions"]:
        return "cannot-determine", "L07"
    if _blank(record.get("approver")):
        return "cannot-determine", "L08"
    if str(record.get("owner") or "").strip() == str(record.get("approver") or "").strip():
        return "fail", "L09"
    return "pass", None


def judge_supplier(record, stages_doc, known_ids=None):
    as_of = stages_doc["as_of"]
    tiers = set(stages_doc["supplier"]["tiers"])
    if record.get("tier") not in tiers:
        return "cannot-determine", "S01"
    qual = record.get("qualification") or []
    good = [q for q in qual if isinstance(q, dict) and not _blank(q.get("ref"))
            and not _blank(q.get("kind")) and not _blank(q.get("valid_to"))]
    if not good:
        return "cannot-determine", "S02"
    audit = record.get("audit") or {}
    if not isinstance(audit, dict) or _blank(audit.get("ref")) or _blank(audit.get("valid_to")):
        return "cannot-determine", "S02"
    if str(audit["valid_to"]) < as_of:
        return "fail", "S03"
    critical = bool(record.get("critical_component"))
    notice = record.get("change_notice") or {}
    if critical and (not isinstance(notice, dict) or _blank(notice.get("ref"))):
        return "cannot-determine", "S04"
    if record.get("outsource_process"):
        proc = record.get("process_record") or {}
        if not isinstance(proc, dict) or _blank(proc.get("ref")):
            return "cannot-determine", "S06"
    if record.get("tier") == 2 and not (record.get("flow_down") or []):
        return "cannot-determine", "S05"
    for entry in record.get("flow_down") or []:
        if not isinstance(entry, dict) or _blank(entry.get("supplier")) or _blank(entry.get("ref")):
            return "cannot-determine", "S07"
    if record.get("tier") == 3:
        chain = record.get("chain") or []
        if not isinstance(chain, list) or not chain:
            return "cannot-determine", "S08"
        for link in chain:
            if not isinstance(link, dict) or _blank(link.get("supplier")) or _blank(link.get("ref")):
                return "cannot-determine", "S07"
            name = str(link["supplier"])
            if name == record.get("id") or name not in (known_ids or set()):
                return "cannot-determine", "S09"
        if record.get("outsource_process"):
            ver = record.get("verification") or {}
            if not isinstance(ver, dict) or _blank(ver.get("ref")):
                return "cannot-determine", "S10"
    return "pass", None


def judge_all(records, stages_doc):
    """Every record, judged; a supplier record is judged by its own five checks."""
    out = []
    for r in records["records"]:
        kind = r.get("kind", "stage")
        if kind == "supplier":
            ids = {x["id"] for x in records["records"] if x.get("kind") == "supplier"}
            verdict, code = judge_supplier(r, stages_doc, ids)
        else:
            verdict, code = judge_stage(r, stages_doc)
        out.append({"id": r["id"], "kind": kind, "verdict": verdict, "code": code,
                    "expect": r.get("expect") or {}})
    return out
