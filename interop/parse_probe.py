#!/usr/bin/env python3
"""Their examples, fed to our reader. What comes out is a measured gap, not an opinion.

Two AAT payloads from draft-niyikiza-oauth-attenuating-agent-tokens-02, transcribed into
interop/samples/ with their section numbers. This does not verify their signatures, does not
judge whether their attenuation rules are right, and does not decide whether the derived token
is a lawful attenuation. It answers three narrower questions, per sample:

  1. can our dialect read the tool set at all            (a yes or a no with the field named)
  2. which constraint types are present, and how deep    (a count, not a verdict)
  3. can we decide the attenuation between two samples   (tool subset: yes; argument subsumption:
                                                          we have no model of arguments)

    python interop/parse_probe.py             # regenerate interop/parse_probe.json
    python interop/parse_probe.py --check     # the file on disk still matches the samples
    python interop/parse_probe.py --selftest  # the probe still distinguishes the two cases
"""

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SAMPLES = os.path.join(HERE, "samples")
OUT = os.path.join(HERE, "parse_probe.json")
ROOT_SAMPLE = "aat-root-3.6.1.json"
CHILD_SAMPLE = "aat-derived-3.6.2.json"
AIP_SAMPLE = "aip-wildcard-chain.json"
DIALECT_NOTE = ("our delegation dialect expects each hop to carry `tools` and `domains` as "
                "lists of identifiers; AAT carries `tools` as an object mapping tool identifiers "
                "to constraint maps, so there is no place in our shape for an argument constraint")

if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def load(name):
    with open(os.path.join(SAMPLES, name), encoding="utf-8") as f:
        return json.load(f)


def aat_entries(doc):
    ad = doc.get("authorization_details")
    if not isinstance(ad, list):
        return []
    return [e for e in ad if isinstance(e, dict) and e.get("type") == "attenuating_agent_token"]


def walk_constraints(obj, depth=1):
    """Collect (constraint_type, depth) for every constraint object under a tools map."""
    got = []
    if isinstance(obj, dict):
        if "constraint_type" in obj:
            got.append((str(obj["constraint_type"]), depth))
        for k, v in obj.items():
            if k in ("values", "value", "max", "min") or k == "constraint_type" or k == "optional":
                continue
            if isinstance(v, dict):
                got.extend(walk_constraints(v, depth + (0 if "constraint_type" in obj else 1)))
    return got


def read_one(name):
    doc = load(name)
    src = doc.get("_source", {})
    entries = aat_entries(doc)
    rec = {"sample": name, "section": src.get("section"), "url": src.get("url"),
           "entries": len(entries)}
    if not entries:
        rec["our_dialect"] = {"readable": False,
                              "why": "no attenuating_agent_token entry, so nothing to read"}
        rec["tools"] = []
        rec["constraints"] = []
        return rec
    tools = entries[0].get("tools")
    if isinstance(tools, dict):
        names = sorted(tools)
        args = {t: len([k for k in tools[t] if isinstance(tools[t].get(k), dict)])
                for t in names if isinstance(tools[t], dict)}
        cons = []
        for t in names:
            cons.extend(walk_constraints({t: tools[t]}))
        rec["our_dialect"] = {"readable": False, "why": DIALECT_NOTE,
                              "tools_is": "object", "our_shape_expects": "list of identifiers"}
        rec["tools"] = names
        rec["argument_counts"] = args
        rec["constraints"] = [{"type": c, "depth": d} for c, d in cons]
    else:
        rec["our_dialect"] = {"readable": isinstance(tools, list) or tools is None,
                              "why": "tools is not an object, which the draft requires"}
        rec["tools"] = names if isinstance(tools, list) else []
        rec["constraints"] = []
    return rec


def aip_attempt():
    """Their link field list, through our loader; then through our checker with our fields added.

    Two separate questions, deliberately not merged: does our loader accept their links at all,
    and if we add only the fields our dialect demands, does our checker find anything on a hop
    their section 3.4 calls a lawful narrowing.
    """
    import tempfile
    from importlib.util import module_from_spec, spec_from_file_location
    spec = spec_from_file_location("orb_chain_check", os.path.join(ROOT, "delegation", "chain_check.py"))
    cc = module_from_spec(spec)
    spec.loader.exec_module(cc)
    raw = load(AIP_SAMPLE)["links"]
    out = {"sample": AIP_SAMPLE, "links": len(raw),
           "what_this_is_not": ["a signature check", "a verdict on their V4 walk",
                                "a claim that our dialect is a subset of theirs"]}
    chain = {"id": "aip-wildcard", "max_depth": raw[0].get("max_depth"),
             "hops": [dict(h) for h in raw]}
    fd, tmp = tempfile.mkstemp(suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({"chains": [chain]}, f, ensure_ascii=False)
        try:
            cc.load_aip(tmp)
            out["loader"] = {"accepted": True, "why": ""}
        except ValueError as e:
            out["loader"] = {"accepted": False, "why": str(e)}
    finally:
        os.unlink(tmp)
    # our dialect demands id, delegator, follows, authority on every hop; AIP defines none of them
    hops = []
    for i, h in enumerate(raw):
        nh = {"id": "L%d" % i,
              "scope": ["tool:%s" % t for t in h.get("tools", [])] +
                       ["domain:%s" % d for d in h.get("domains", [])],
              "expires": h.get("expiry"), "authority": h.get("issuer")}
        nh["delegator"] = h.get("issuer")
        if i:
            nh["follows"] = "L%d" % (i - 1)
        if isinstance(h.get("budget_ceiling"), int):
            nh["budget_ceiling"] = h["budget_ceiling"]
        hops.append(nh)
    findings = [(hid, f) for hid, f in cc.check_chain({"id": "aip", "max_depth": raw[0].get("max_depth"),
                                                       "hops": hops})]
    out["with_only_our_required_fields_added"] = {
        "findings": [f for _, f in findings],
        "which_aip_would_also_report": [],
        "false_positive": "scope_widens" if any(f == "scope_widens" for _, f in findings) else None,
        "was_false_positive_before_2026_12_03": "scope_widens",
        "explanation": "L0 permits 'tool:*' and L1 declares 'tool:search'. Their section 3.4 says an "
                       "ancestor wildcard permits a narrower literal, so this hop narrows. On "
                       "2026-12-02 our comparison was literal set membership with no wildcard rule "
                       "and reported this hop as widening: a false finding produced by our reader, "
                       "on a chain their rules call correct. On 2026-12-03 the wildcard rule was "
                       "implemented in delegation/chain_check.py against the clause text and four "
                       "self-checks, so the finding is gone. What is still ours is the finding below.",
    }
    out["with_only_our_required_fields_added"]["our_dialect_artifacts"] = [
        "authority_not_resolvable: our finding wants a hop id to resolve to; AIP establishes order "
        "by signature chaining and by issuer(Li) == delegate(L(i-1)), and we did not add a hop "
        "reference, so this finding is ours, not theirs"]
    out["budget"] = {
        "theirs": "budget_ceiling is an integer number of cents; the currency is agreed out of band",
        "ours": "a budget must carry a currency string, checked before anything else",
        "consequence": "the pair cannot be compared without inventing a currency, so no ceiling "
                       "comparison is reported rather than a guessed one",
    }
    return out


def probe():
    root = read_one(ROOT_SAMPLE)
    child = read_one(CHILD_SAMPLE)
    subset = sorted(set(child["tools"]) - set(root["tools"]))
    dropped = sorted(set(root["tools"]) - set(child["tools"]))
    consts = sorted({c["type"] for c in root["constraints"] + child["constraints"]})
    deepest = max([c["depth"] for c in root["constraints"] + child["constraints"]] or [0])
    return {
        "probe": "their AAT examples, through our reader",
        "what_this_is_not": ["a signature check: we verify none",
                             "a judgement of their attenuation rules",
                             "a conformance claim of any kind"],
        "samples": [root, child],
        "attenuation_between_the_two_samples": {
            "tool_subset_holds": not subset,
            "child_tools_not_in_parent": subset,
            "parent_tools_dropped": dropped,
            "ours_can_decide_tool_subset": True,
            "ours_can_decide_argument_subsumption": False,
            "argument_reason": "constraints live at argument level; our seven findings are about "
                               "scope sets over hops, and no argument is modelled anywhere in "
                               "the checker, so a path going one_of -> exact is outside what we "
                               "can decide",
            "decided_elsewhere": {
                "by": "interop/arg_subsumption.py",
                "since": "2026-12-03",
                "how": "on their own field shapes rather than by converting them into ours: "
                       "`exact` and `one_of` are read as value sets, and a proper subset is "
                       "narrowing; unread constraint types come back UNDECIDED with the type named",
                "record": "interop/arg_subsumption.json",
                "verdict_on_these_two_samples": "narrows on one row: read_file(path) 1 of 2 values",
                "still_not_decided": "signatures, holder binding, and whether one_of means "
                                     "'these only' or an order - we read it as a set and say so",
            },
            "constraint_types_present": consts,
            "deepest_constraint_nesting": deepest,
        },
        "verdict": "readable at tool-set level by our checker, and at argument level by "
                   "interop/arg_subsumption.py; not readable through our chain dialect, which has "
                   "no argument to model",
        "aip": aip_attempt(),
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    got = probe()
    text = json.dumps(got, ensure_ascii=False, indent=1, sort_keys=False) + "\n"
    if a.check:
        if not os.path.exists(OUT):
            print("FAIL no interop/parse_probe.json on disk")
            return 2
        with open(OUT, encoding="utf-8") as f:
            if f.read() != text:
                print("FAIL parse_probe.json does not match what the samples produce")
                return 2
        print("%s: %d samples, %s" % (got["probe"], len(got["samples"]), got["verdict"]))
        return 0
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print("%s: %d samples, %s" % (got["probe"], len(got["samples"]), got["verdict"]))
    return 0


def selftest():
    c = {}
    r = read_one(ROOT_SAMPLE)
    ch = read_one(CHILD_SAMPLE)
    c["root_tools_are_read"] = r["tools"] == ["read_file", "search_index"]
    c["derived_drops_search_index"] = ch["tools"] == ["read_file"]
    c["dialect_is_reported_unreadable"] = r["our_dialect"]["readable"] is False
    c["the_reason_names_the_field"] = "tools" in r["our_dialect"]["why"]
    c["root_constraint_is_one_of"] = sorted(x["type"] for x in r["constraints"]) == ["one_of"]
    c["derived_finds_exact"] = sorted(x["type"] for x in ch["constraints"]) == ["exact"]
    c["nesting_is_two_not_one"] = max(x["depth"] for x in r["constraints"]) >= 2
    p = probe()
    c["tool_subset_is_decided"] = p["attenuation_between_the_two_samples"]["tool_subset_holds"] is True
    c["argument_subsumption_is_refused"] = (
        p["attenuation_between_the_two_samples"]["ours_can_decide_argument_subsumption"] is False)
    c["and_the_probe_says_where_it_is_decided"] = (
        p["attenuation_between_the_two_samples"]["decided_elsewhere"]["by"]
        == "interop/arg_subsumption.py")
    c["dropped_tool_is_named"] = p["attenuation_between_the_two_samples"]["parent_tools_dropped"] == [
        "search_index"]
    c["an_empty_tools_map_counts_no_arguments"] = r["argument_counts"]["search_index"] == 0
    a = probe()["aip"]
    c["aip_loader_refuses_their_link_fields"] = a["loader"]["accepted"] is False
    c["the_refusal_names_the_missing_field"] = "id" in a["loader"]["why"]
    c["our_checker_no_longer_flags_the_lawful_narrowing"] = "scope_widens" not in a[
        "with_only_our_required_fields_added"]["findings"]
    c["the_old_false_positive_is_kept_in_the_record"] = a[
        "with_only_our_required_fields_added"]["was_false_positive_before_2026_12_03"] == "scope_widens"
    c["and_no_false_positive_is_reported_now"] = a[
        "with_only_our_required_fields_added"]["false_positive"] is None
    c["aip_reports_none_of_these_findings"] = a[
        "with_only_our_required_fields_added"]["which_aip_would_also_report"] == []
    c["a_narrower_expiry_produces_no_finding"] = "expires_widens" not in a[
        "with_only_our_required_fields_added"]["findings"]
    c["budget_is_not_compared_rather_than_guessed"] = "currency" in a["budget"]["ours"]
    ok = all(c.values())
    print(json.dumps({"ok": ok, "checks": c}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
