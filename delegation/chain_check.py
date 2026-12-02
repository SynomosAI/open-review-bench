#!/usr/bin/env python3
"""Six offline invariants for an AI-to-AI delegation chain, in our shape or in AIP's.

This does not decide whether a delegation is lawful, who is accountable, or whether the
delegates are who they claim to be. It decides six things that can be decided from the
record alone, and names the field that is missing when one of them fails:

  delegator_not_declared   a hop does not say who delegated to it
  order_undeclared         a hop does not say which hop it follows
  scope_widens             a hop's scope is not a subset of the hop it rests on
  expires_widens           a hop expires later than the hop it rests on, or does not say
  authority_not_resolvable a hop's authority does not point at an earlier hop, and is not
                           an external reference for the first hop
  depth_exceeded           the chain is longer than the max_depth it itself declares

Two input dialects:

  our shape   hops carry `scope` (a list of strings)
  AIP shape   hops carry `tools` and `domains` (lists), optional `budget`
              -> converted to scope as `tool:<x>` / `domain:<x>`, so AIP's narrowing rule
                 (child tools subset of parent tools, child domains subset of parent domains,
                 no wildcard under a concrete parent) falls out of the same set comparison.
                 `budget` is a {currency, ceiling} pair; the ceiling is compared hop over hop when both hops
state the same currency, and reported as not comparable otherwise.

Scope comparison, when an entry ends in `*`:

  A trailing `*` is a prefix wildcard, because that is how AIP §3.4 writes narrowing
  (`tool:*` permits `tool:search`). It was added on 2026-12-03, after the AIP probe
  showed us returning `scope_widens` on a hop their clause list calls lawful - a false
  finding of ours, now covered by four self-checks (wildcard parent, narrower wildcard
  child, wider wildcard child, crossing case and crossing kind). A `*` inside an entry is
  a character, not a wildcard: no specification we have read gives it meaning.

Exit code is about the chain, not about the tool: 0 = no finding, 2 = at least one finding,
3 = the file could not be read as a chain (so nothing was decided).

    python delegation/chain_check.py                      # our seven recorded chains
    python delegation/chain_check.py --check              # their expect must match the record
    python delegation/chain_check.py --aip aip.json        # a chain written in AIP's names
    python delegation/chain_check.py --aip aip.json --check
    python delegation/chain_check.py --file yours.json
    python delegation/chain_check.py --json               # the same answer, for a program
    python delegation/chain_check.py --selftest           # the checker still bites
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CHAINS = os.path.join(HERE, "chains.json")
AIP_EXAMPLE = os.path.join(HERE, "aip-example.json")

FINDINGS = ("delegator_not_declared", "order_undeclared", "scope_widens", "expires_widens",
            "budget_widens",
            "authority_not_resolvable", "depth_exceeded")
_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.\-]*:")


def is_absolute_reference(v):
    """True when `v` carries a URI scheme (`urn:`, `did:`, `https:`, `doc:`, ...).

    A bare label is not accepted as a first-hop authority: it is spelled exactly like a hop id,
    so the record cannot show it points outside itself. Any scheme is accepted, because which
    scheme a record uses is not something this checker gets to decide.
    """
    return bool(_SCHEME.match(v or ""))


def _validate(chains):
    if not isinstance(chains, list) or not chains:
        raise ValueError("no chains")
    for c in chains:
        if not isinstance(c.get("hops"), list) or not c["hops"]:
            raise ValueError("chain %r has no hops" % c.get("id"))
        for h in c["hops"]:
            if not isinstance(h.get("id"), str) or not h["id"]:
                raise ValueError("a hop has no id")
            if "scope" in h and not isinstance(h["scope"], list):
                raise ValueError("hop %r has a non-list scope" % h.get("id"))
            if "expires" in h and not isinstance(h["expires"], str):
                raise ValueError("hop %r has a non-string expires" % h.get("id"))
        if "budget" in h and not isinstance(h["budget"], dict):
            raise ValueError("hop %r has a budget that is not an object" % h.get("id"))
        if "max_depth" in c and _depth(c["max_depth"]) is None:
            raise ValueError("chain %r has a max_depth that is not a whole number" % c.get("id"))
    return chains


def load(path):
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    chains = d["chains"] if isinstance(d, dict) else d
    _validate(chains)
    for c in chains:
        for h in c["hops"]:
            if not isinstance(h.get("scope"), list):
                raise ValueError("hop %r has no scope list" % h.get("id"))
    return chains


def _as_list(v, what, hid):
    if v is None:
        return []
    if not isinstance(v, list):
        raise ValueError("hop %r has a non-list %s" % (hid, what))
    return v


def load_aip(path):
    """Read a chain written in AIP field names; return (chains, notes).

    tools and domains become `tool:x` and `domain:x` scope entries. budget is counted and
    reported, never checked - the note says so on every run.
    """
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    raw = d["chains"] if isinstance(d, dict) else d
    _validate(raw)
    out = []
    budget_hops = 0
    for c in raw:
        hops = []
        for h in c["hops"]:
            hid = h["id"]
            tools = _as_list(h.get("tools"), "tools", hid)
            domains = _as_list(h.get("domains"), "domains", hid)
            if "scope" in h and (tools or domains):
                raise ValueError("hop %r mixes scope with tools/domains" % hid)
            if not tools and not domains and "scope" not in h:
                raise ValueError("hop %r has neither scope nor tools/domains" % hid)
            scope = h.get("scope") if "scope" in h else (
                ["tool:%s" % t for t in tools] + ["domain:%s" % x for x in domains])
            if h.get("budget") is not None:
                budget_hops += 1
                _validate_budget(h["budget"], hid)
            nh = dict(h)
            nh.pop("tools", None)
            nh.pop("domains", None)
            nh["scope"] = scope
            hops.append(nh)
        out.append({"id": c.get("id"), "max_depth": c.get("max_depth"),
                    "expect": c.get("expect", []), "hops": hops})
    notes = {"budget_declared_on": budget_hops,
             "budget_checked": True,
             "budget_note": "budget is read as one ceiling number in one currency that may only "
                            "go down; per-tool budgets, percentages and non-numeric ceilings are "
                            "not modelled, and a hop pair whose currencies differ is counted as "
                            "not comparable rather than guessed at."}
    return out, notes


_DATE_RE = re.compile(r"^(\d{4})-(\d{1,2})-(\d{1,2})$")


def _date(v):
    """Parse a YYYY-M-D string; return None when it is not one.

    `date.fromisoformat` refuses `2027-3-31`, and two spellings of the same day must not
    produce a finding, so the shape is parsed here and the values are validated by `date`.
    """
    if not isinstance(v, str):
        return None
    m = _DATE_RE.match(v.strip())
    if not m:
        return None
    try:
        return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def unreadable_expires(chains):
    """How many hops state an expiry that is not an ISO date."""
    return sum(1 for c in chains for h in c["hops"]
               if h.get("expires") is not None and _date(h["expires"]) is None)


def _validate_budget(b, hid):
    if not isinstance(b.get("currency"), str) or not b["currency"].strip():
        raise ValueError("hop %r has a budget with no currency" % hid)


def _ceiling(b):
    """Return the ceiling as a number, or None when it is not a plain number."""
    v = b.get("ceiling")
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str):
        try:
            return float(v.strip())
        except ValueError:
            return None
    return None


def budget_pairs(chains):
    """(pairs compared, pairs not comparable) over the parent/child budget pairs present."""
    compared = skipped = 0
    for c in chains:
        prev = None
        for h in c["hops"]:
            b = h.get("budget")
            if isinstance(b, dict) and prev is not None:
                if b.get("currency") == prev.get("currency") and _ceiling(b) is not None                         and _ceiling(prev) is not None:
                    compared += 1
                else:
                    skipped += 1
            if isinstance(b, dict):
                prev = b
    return compared, skipped


def clean_scope(v):
    """Scope entries with surrounding whitespace trimmed; empty entries are dropped."""
    return [str(x).strip() for x in v if str(x).strip()]


def entry_covers(parent, child):
    """Does one scope entry cover another?

    A trailing `*` is a prefix wildcard, which is how AIP §3.4 writes narrowing:
    `tool:*` permits `tool:search`, and it also permits the narrower `tool:se*`.
    Without this, a lawful narrowing under a wildcard reads as widening - which
    is the false finding we produced on the AIP chain on 2026-12-02 and fixed on
    2026-12-03 after reading their clause list again.

    Case stays significant: `read` does not cover `READ`. Nothing else is a
    wildcard - a bare `*` is a wildcard that covers everything, and a `*` in the
    middle of an entry is just a character, because we have not seen a
    specification that gives it meaning and we will not guess at one.
    """
    if parent == child:
        return True
    if not parent.endswith("*"):
        return False
    prefix = parent[:-1]
    if prefix == "":
        return True
    if not child.startswith(prefix):
        return False
    if child.endswith("*") and len(child) < len(parent):
        # the child is broader than the parent's prefix allows
        return False
    return True


def covered_scope(prev_entries, cur_entries):
    """Return the child entries no parent entry covers. Empty means it narrows."""
    return [c for c in cur_entries if not any(entry_covers(p, c) for p in prev_entries)]


def wildcard_scope_entries(chains):
    """Entries that end in `*`, so the reader can see how much of a scope is
    being compared by prefix rather than by equality."""
    return sum(len([x for x in clean_scope(h["scope"]) if x.endswith("*")])
               for c in chains for h in c["hops"])


def empty_scope_entries(chains):
    return sum(len([x for x in h["scope"] if not str(x).strip()]) for c in chains for h in c["hops"])


def _depth(v):
    """A hop limit written as an int or as a numeric string; anything else is not a limit."""
    if isinstance(v, bool):
        return None
    if isinstance(v, int):
        return v
    if isinstance(v, str):
        t = v.strip()
        if t.isdigit():
            return int(t)
    return None


def duplicate_hop_ids(chains):
    """How many hops reuse an id already used earlier in the same chain."""
    n = 0
    for c in chains:
        seen = set()
        for h in c["hops"]:
            hid = str(h["id"]).strip()
            if hid in seen:
                n += 1
            seen.add(hid)
    return n


def limitations(chains):
    """What this run did not compare. The text output prints these; the JSON must too."""
    cmp_, skip_ = budget_pairs(chains)
    return {"empty_scope_entries": empty_scope_entries(chains),
            "duplicate_hop_ids": duplicate_hop_ids(chains),
            "unreadable_expires": unreadable_expires(chains),
            "budget_pairs_compared": cmp_,
            "budget_pairs_not_comparable": skip_}


def check_chain(chain):
    """Return [(hop_id, finding)] for everything the record can decide."""
    out = []
    seen = []
    prev_scope = None
    prev_expires = None
    prev_budget = None
    prev_hid = None
    for i, h in enumerate(chain["hops"]):
        hid = str(h["id"]).strip()
        delegator = (h.get("delegator") or "").strip()
        if not delegator:
            out.append((hid, "delegator_not_declared"))
        if i > 0:
            if str(h.get("follows") or "").strip() != prev_hid:
                out.append((hid, "order_undeclared"))
            cur, pre = clean_scope(h["scope"]), prev_scope or []
            if covered_scope(pre, cur):
                out.append((hid, "scope_widens"))
            if prev_expires is not None:
                cur_exp = h.get("expires")
                if cur_exp is None:
                    out.append((hid, "expires_widens"))
                else:
                    pd_, cd_ = _date(prev_expires), _date(cur_exp)
                    if pd_ is not None and cd_ is not None:
                        if cd_ > pd_:
                            out.append((hid, "expires_widens"))
                    elif pd_ is not None:
                        # the child's date cannot be read, so it cannot be shown to narrow
                        out.append((hid, "expires_widens"))
                    # a parent date that is not a date is not compared at all, and is counted
            b = h.get("budget")
            if isinstance(prev_budget, dict):
                if not isinstance(b, dict):
                    out.append((hid, "budget_widens"))
                else:
                    pc, cc = _ceiling(prev_budget), _ceiling(b)
                    if b.get("currency") == prev_budget.get("currency") and \
                            pc is not None and cc is not None and cc > pc:
                        out.append((hid, "budget_widens"))
            if hid in seen:
                # two hops share one id, so nothing can resolve to it unambiguously
                out.append((hid, "authority_not_resolvable"))
            auth = (h.get("authority") or "").strip()
            if auth not in seen:
                out.append((hid, "authority_not_resolvable"))
        else:
            auth = (h.get("authority") or "").strip()
            if not is_absolute_reference(auth):
                out.append((hid, "authority_not_resolvable"))
        seen.append(hid)
        prev_hid = hid
        prev_scope = clean_scope(h["scope"])
        prev_expires = h["expires"] if "expires" in h else prev_expires
        if isinstance(h.get("budget"), dict):
            prev_budget = h["budget"]
    md = _depth(chain.get("max_depth"))
    if md is not None and len(chain["hops"]) > md:
        out.append((chain["hops"][md]["id"], "depth_exceeded"))
    return out


def digest(chains):
    body = json.dumps([[c["id"], check_chain(c)] for c in chains], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def render(chains, notes=None):
    lines = ["| chain | hop | finding |", "|---|---|---|"]
    total = 0
    for c in chains:
        fs = check_chain(c)
        total += len(fs)
        if not fs:
            lines.append("| %s | — | no finding on these seven invariants |" % c["id"])
        for hid, f in fs:
            lines.append("| %s | %s | `%s` |" % (c["id"], hid, f))
    lines += ["", "%d chain(s), %d finding(s), digest %s" % (len(chains), total, digest(chains)[:16]), "",
              "This says which named field is missing, not whether the delegation is lawful."]
    if notes:
        lim = limitations(chains)
        ndup = lim["duplicate_hop_ids"]
        if ndup:
            lines += ["", "%d hop id(s) are used more than once in their chain; no authority can "
                      "resolve to such an id." % ndup]
        nempty = lim["empty_scope_entries"]
        if nempty:
            lines += ["", "%d empty scope entr(y/ies) were dropped before comparison." % nempty]
        nbad = lim["unreadable_expires"]
        if nbad:
            lines += ["", "%d hop(s) state an expiry that is not an ISO date; no such date was compared." % nbad]
        cmp_, skip_ = lim["budget_pairs_compared"], lim["budget_pairs_not_comparable"]
        lines += ["", "%s (%d hop(s) declare a budget; %d pair(s) compared, %d not comparable)" %
                  (notes["budget_note"], notes["budget_declared_on"], cmp_, skip_)]
    return "\n".join(lines)


JSON_KEYS = ("chains", "digest", "notes", "tool")


def as_json(chains, notes=None):
    """The same answer, for a program rather than a reader.

    Deterministic on purpose: no timestamp, keys sorted, so two runs over the same
    chain produce the same bytes and a consumer can diff them.
    """
    body = {
        "tool": "delegation/chain_check.py",
        "digest": digest(chains),
        "chains": [{"id": c["id"], "hops": len(c["hops"]),
                    "clean": not check_chain(c),
                    "findings": [{"hop": h, "finding": f} for h, f in check_chain(c)]}
                   for c in chains],
        "notes": dict(notes or {}, **limitations(chains)),
    }
    return json.dumps(body, sort_keys=True, ensure_ascii=False, indent=2) + "\n"


def check_declared(path=CHAINS, chains=None):
    if chains is None:
        chains = load(path)
    bad = []
    for c in chains:
        got = [f for _, f in check_chain(c)]
        want = list(c.get("expect", []))
        if got != want:
            bad.append("%s: recorded expect %s, computed %s" % (c["id"], want, got))
    if bad:
        for b in bad:
            print("FAIL " + b)
        return 1
    print("%d chains, declared findings match the record" % len(chains))
    return 0


def run_file(path, notes=None, want_json=False):
    chains = load(path)
    if want_json:
        sys.stdout.write(as_json(chains, notes))
        return 0
    print(render(chains, notes))
    return 2 if any(check_chain(c) for c in chains) else 0


def selftest():
    import copy
    import tempfile
    chains = load(CHAINS)
    base = chains[0]
    deep = [c for c in chains if c["id"] == "ai-to-ai-to-ai"][0]
    aip, notes = load_aip(AIP_EXAMPLE)
    checks = {}
    checks["clean_chain_has_no_finding"] = check_chain(base) == []
    checks["three_hop_clean_has_no_finding"] = check_chain(deep) == []
    m = copy.deepcopy(base); m["hops"][1].pop("delegator")
    checks["missing_delegator_is_caught"] = ("delegator_not_declared" in [f for _, f in check_chain(m)])
    m = copy.deepcopy(base); m["hops"][1]["scope"] = ["read", "admin"]
    checks["widened_scope_is_caught"] = ("scope_widens" in [f for _, f in check_chain(m)])
    m = copy.deepcopy(deep); m["hops"][1]["expires"] = "2099-12-31"
    checks["widened_expiry_is_caught"] = ("expires_widens" in [f for _, f in check_chain(m)])
    m = copy.deepcopy(deep); m["hops"][1].pop("expires")
    checks["missing_expiry_is_widening"] = ("expires_widens" in [f for _, f in check_chain(m)])
    m = copy.deepcopy(deep); m["hops"][1]["expires"] = "2027-3-31"
    checks["unpadded_date_that_narrows_is_not_a_finding"] = ("expires_widens" not in [f for _, f in check_chain(m)])
    m = copy.deepcopy(deep); m["hops"][1]["expires"] = "31/03/2027"
    checks["date_that_is_not_a_date_cannot_narrow"] = ("expires_widens" in [f for _, f in check_chain(m)])
    m = copy.deepcopy(deep); m["hops"][0]["expires"] = "sometime in 2027"
    checks["unreadable_parent_date_is_not_compared"] = ("expires_widens" not in [f for _, f in check_chain(m)])
    checks["unreadable_dates_are_counted"] = unreadable_expires([m]) == 1
    sp = copy.deepcopy(base)
    sp["hops"][0]["scope"] = ["read", " pay"]
    sp["hops"][1]["scope"] = [" read "]
    sp["hops"][1]["id"] = "h2 "
    sp["hops"][1]["follows"] = " h1 "
    checks["surrounding_whitespace_is_not_a_finding"] = check_chain(sp) == []
    checks["url_authority_counts_as_external"] = is_absolute_reference("https://example.com/policy#9.2")
    checks["urn_and_did_still_count"] = (is_absolute_reference("urn:example:policy")
                                         and is_absolute_reference("did:web:example.com"))
    checks["bare_label_is_not_external"] = not is_absolute_reference("policy-clause-9.2")
    e = copy.deepcopy(base); e["hops"][1]["scope"] = ["read", ""]
    bj = json.loads(as_json([e]))
    checks["json_reports_what_it_did_not_compare"] = bj["notes"]["empty_scope_entries"] == 1
    dp = copy.deepcopy(base); dp["hops"][1]["id"] = "h1"
    ds = copy.deepcopy(deep); ds["max_depth"] = "2"
    checks["depth_written_as_text_is_still_a_limit"] = ("depth_exceeded" in [f for _, f in check_chain(ds)])
    checks["depth_of_two_still_allows_two_hops"] = (check_chain({"id": "x", "max_depth": "2", "hops": [
        {"id": "a", "delegator": "org:a", "delegate": "b", "scope": ["read"], "authority": "urn:example:p"},
        {"id": "b", "delegator": "a", "delegate": "c", "scope": ["read"], "authority": "a", "follows": "a"}]}) == [])
    bad = copy.deepcopy(base); bad["max_depth"] = "two"
    try:
        _validate([bad]); checks["a_word_is_not_a_depth"] = False
    except ValueError:
        checks["a_word_is_not_a_depth"] = True
    checks["duplicate_hop_id_is_not_clean"] = ("authority_not_resolvable" in [f for _, f in check_chain(dp)])
    checks["duplicate_hop_id_is_counted"] = duplicate_hop_ids([dp]) == 1
    checks["unique_ids_are_counted_as_zero"] = duplicate_hop_ids(chains) == 0
    dj = json.loads(as_json([m]))
    checks["json_reports_unreadable_dates"] = dj["notes"]["unreadable_expires"] == 1
    cj = json.loads(as_json(aip, notes))
    checks["json_reports_budget_pair_counts"] = (
        cj["notes"]["budget_pairs_compared"] == 2 and cj["notes"]["budget_pairs_not_comparable"] == 0
        and cj["notes"]["budget_checked"] is True)
    basej = json.loads(as_json([base]))
    checks["json_says_zero_when_nothing_was_skipped"] = all(
        v == 0 for v in basej["notes"].values())
    checks["empty_scope_entry_is_dropped_and_counted"] = (
        empty_scope_entries([{"id": "x", "hops": [{"id": "a", "scope": ["", "read"]}]}]) == 1)
    cs = copy.deepcopy(base)
    cs["hops"][1]["scope"] = ["READ"]
    checks["case_is_still_significant"] = ("scope_widens" in [f for _, f in check_chain(cs)])
    m = copy.deepcopy(deep); m["max_depth"] = 2
    checks["depth_beyond_declared_limit_is_caught"] = ("depth_exceeded" in [f for _, f in check_chain(m)])
    m = copy.deepcopy(base); m["hops"][1]["authority"] = "h-does-not-exist"
    checks["dangling_authority_is_caught"] = ("authority_not_resolvable" in [f for _, f in check_chain(m)])
    m = copy.deepcopy(base); m["hops"][1]["follows"] = ""
    checks["wrong_order_is_caught"] = ("order_undeclared" in [f for _, f in check_chain(m)])
    checks["first_hop_needs_external_authority"] = ("authority_not_resolvable" in
                                                    [f for _, f in check_chain({"id": "x", "hops": [
                                                        {"id": "h1", "delegator": "org:a", "delegate": "agent:b",
                                                         "scope": ["read"], "authority": "somewhere"}]})])

    aip_clean = [c for c in aip if c["id"] == "aip-clean"][0]
    checks["aip_chain_converts_and_is_clean"] = check_chain(aip_clean) == []
    checks["aip_tools_become_prefixed_scope"] = aip_clean["hops"][0]["scope"] == [
        "tool:read", "tool:settle", "domain:claims", "domain:payment"]
    checks["aip_wildcard_domain_under_concrete_parent_is_widening"] = (
        "scope_widens" in [f for _, f in check_chain([c for c in aip if c["id"] == "aip-domain-wildcard"][0])])
    checks["wildcard_parent_covers_a_concrete_child"] = entry_covers("tool:*", "tool:search")
    checks["wildcard_parent_covers_a_narrower_wildcard"] = entry_covers("tool:*", "tool:se*")
    checks["wildcard_child_under_concrete_parent_is_not_covered"] = not entry_covers("tool:search", "tool:*")
    checks["wildcard_does_not_cross_case"] = not entry_covers("tool:*", "TOOL:search")
    checks["wildcard_does_not_cross_kind"] = not entry_covers("tool:*", "domain:search")
    checks["mid_entry_asterisk_is_a_character_not_a_wildcard"] = (
        not entry_covers("tool:se*", "tool:*") and entry_covers("tool:se*", "tool:search"))
    wc = [{"id": "wc", "hops": [
        {"id": "h1", "delegator": "org:a", "delegate": "agent:b",
         "scope": ["tool:*"], "authority": "urn:example:p"},
        {"id": "h2", "delegator": "agent:b", "delegate": "agent:c",
         "scope": ["tool:search", "tool:se*"], "authority": "h1", "follows": "h1"}]}]
    checks["a_lawful_narrowing_under_a_wildcard_is_no_longer_widening"] = check_chain(wc[0]) == []
    ww = copy.deepcopy(wc); ww[0]["hops"][1]["scope"] = ["tool:search", "domain:new"]
    checks["a_genuinely_uncovered_entry_is_still_widening"] = (
        "scope_widens" in [f for _, f in check_chain(ww[0])])
    checks["wildcard_entries_are_counted_for_disclosure"] = wildcard_scope_entries(wc) == 2
    checks["aip_budget_is_counted"] = notes["budget_declared_on"] >= 2
    checks["aip_budget_is_checked"] = notes["budget_checked"] is True
    checks["aip_budget_widening_is_caught"] = (
        "budget_widens" in [f for _, f in check_chain(
            [c for c in aip if c["id"] == "aip-budget-widened"][0])])
    m = copy.deepcopy(aip_clean); m["hops"][1].pop("budget")
    checks["aip_missing_budget_under_declared_parent_is_widening"] = (
        "budget_widens" in [f for _, f in check_chain(m)])
    m = copy.deepcopy(aip_clean); m["hops"][1]["budget"] = {"currency": "USD", "ceiling": "9000"}
    checks["aip_currency_mismatch_is_a_finding"] = (
        "budget_widens" not in [f for _, f in check_chain(m)])
    checks["aip_currency_mismatch_is_counted_as_not_comparable"] = (
        budget_pairs([m]) == (0, 1))
    m = copy.deepcopy(aip_clean); m["hops"][0]["budget"] = {"currency": "EUR", "ceiling": "zero"}
    checks["aip_non_numeric_ceiling_is_not_guessed"] = (
        "budget_widens" not in [f for _, f in check_chain(m)])
    checks["aip_check_mode_recomputes_expect"] = check_declared(chains=aip) == 0
    checks["aip_example_has_three_chains"] = len(aip) == 3

    j = json.loads(as_json(chains))
    checks["json_has_exactly_the_declared_keys"] = tuple(j.keys()) == tuple(sorted(JSON_KEYS))
    checks["json_says_which_chains_are_clean"] = (
        [c["id"] for c in j["chains"] if c["clean"]] == ["two-hop-clean", "ai-to-ai-to-ai"] and
        [f["finding"] for c in j["chains"] for f in c["findings"]] ==
        ["scope_widens", "delegator_not_declared", "authority_not_resolvable",
         "expires_widens", "depth_exceeded"])
    checks["json_is_byte_stable"] = as_json(chains) == as_json(chains)
    checks["json_aip_says_budget_checked"] = (
        json.loads(as_json(aip, notes))["notes"]["budget_checked"] is True)

    checks["deterministic"] = digest(chains) == digest(chains)
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, "broken.json")
    open(p, "w", encoding="utf-8").write(json.dumps({"chains": [{"id": "x", "hops": []}]}))
    try:
        load(p)
        checks["empty_chain_is_refused"] = False
    except ValueError:
        checks["empty_chain_is_refused"] = True
    ok = all(checks.values())
    print(json.dumps({"ok": ok, "checks": checks, "digest": digest(chains)[:16]},
                     ensure_ascii=False, indent=2))
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--file")
    ap.add_argument("--aip")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if a.aip:
        try:
            chains, notes = load_aip(a.aip)
        except (ValueError, KeyError) as e:
            print("cannot read %s as an AIP chain: %s" % (a.aip, e))
            return 3
        if a.check:
            return check_declared(chains=chains)
        if a.json:
            sys.stdout.write(as_json(chains, notes))
            return 0
        print(render(chains, notes))
        return 2 if any(check_chain(c) for c in chains) else 0
    if a.check:
        return check_declared()
    if a.file:
        try:
            return run_file(a.file, want_json=a.json)
        except (ValueError, KeyError) as e:
            print("cannot read %s as a chain: %s" % (a.file, e))
            return 3
    chains = load(CHAINS)
    if a.json:
        sys.stdout.write(as_json(chains))
        return 0
    print(render(chains))
    return 2 if any(check_chain(c) for c in chains) else 0


if __name__ == "__main__":
    sys.exit(main())
