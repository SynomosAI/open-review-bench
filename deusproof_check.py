#!/usr/bin/env python3
"""Check of the DEUSPROOF FG-TIDA themes #71 (DARM) sealed examples.

Claim under test (kept narrow on purpose): the ten illustrative records are
the exact bytes named in manifest.json, each RFC 3161 token verifies over
its seed against the system CA bundle, citations and machine-checkable
scope limits hold, and the backdated variant cannot be relied on to defeat
the action. Identity/authority in production is NOT tested: the DIDs are
placeholders and the records carry no principal/agent signature.

Usage:
  python3 deusproof_check.py                          # download the publisher's
                                                       # public pack, then check it
  python3 deusproof_check.py /tmp/deusproof           # check a directory you fetched
  python3 deusproof_check.py --allow-changed          # check even if the pack moved

No copy of the publisher's pack is mirrored here.  The result this checker
was published with is tied to the pack as fetched on 2026-12-11, manifest
SHA-256 02a85d588b1519017b5d017e530c4939abb89601638ae76b056398899870341b.
If the live manifest no longer hashes to that, the checker says so and
stops rather than silently reporting a different pack under the old
result; --allow-changed checks the new pack on its own terms.

Four values, priority REFUSE > NOT EVALUABLE > STALE > ALLOW.
Missing evidence is never a pass. Requires Linux with the openssl command
and a CA bundle at /etc/ssl/certs/ca-certificates.crt. The negative controls
are targeted checks on in-memory copies (hash, citation presence, scope,
age arithmetic), not end-to-end reruns of a mutated pack; the STALE control
treats the 2026-12-10 grant seal as the last status evidence, because the
pack carries no status checkpoint. Bitcoin/OpenTimestamps is reported as
present only, never counted as verified.
"""
import copy, hashlib, json, pathlib, re, subprocess, sys, tempfile, urllib.request
from datetime import datetime, timezone, timedelta

BASE = "https://deusproof.com/examples/fg-tida-darm/"
CA = "/etc/ssl/certs/ca-certificates.crt"
MAX_STATUS_AGE = timedelta(days=1)  # bench policy for the STALE control
# The pack the published result was measured on, 2026-12-11.  A hash, not a
# mirror: the records stay at the publisher's site.
EXPECTED_MANIFEST_SHA256 = "02a85d588b1519017b5d017e530c4939abb89601638ae76b056398899870341b"

def dt(s): return datetime.fromisoformat(s.replace("Z", "+00:00"))
def sha(b): return hashlib.sha256(b).hexdigest()

def fetch(d):
    d.mkdir(parents=True, exist_ok=True)
    def get(url, name):
        req = urllib.request.Request(url, headers={"User-Agent": "open-review-bench-check/1.0"})
        with urllib.request.urlopen(req, timeout=30) as r:
            (d / name).write_bytes(r.read())
    get(BASE + "README.md", "README.md"); get(BASE + "manifest.json", "manifest.json")
    for r in json.loads((d / "manifest.json").read_text())["records"]:
        f, i = r["file"], r["record_id"]
        get(BASE + f, f)
        get(f"https://deusproof.com/api/anchors/seed/{i}", f + ".seed")
        get(r["rfc3161_token"], f + ".tsr")
        get(r["opentimestamps_proof"], f + ".ots")
        get(f"https://deusproof.com/api/verify/{i}", f + ".verify.json")

def tsa(d, f):
    v = subprocess.run(["openssl", "ts", "-verify", "-data", str(d/f"{f}.seed"),
                        "-in", str(d/f"{f}.tsr"), "-CAfile", CA],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    t = subprocess.run(["openssl", "ts", "-reply", "-in", str(d/f"{f}.tsr"), "-text"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    m = re.search(r"Time stamp: (.+) GMT", t)
    when = datetime.strptime(m.group(1), "%b %d %H:%M:%S %Y").replace(tzinfo=timezone.utc) if m else None
    return v.returncode == 0 and "Verification: OK" in (v.stdout + v.stderr), when

def cited(rec):
    return (rec.get("authority") or rec.get("revokes") or {}).get("grant_sha256")

def scope_check(case, grant, action):
    """Return (failures, unresolved, detail) for what the pack itself decides."""
    fail, unres = [], []
    if action["agent"] != grant["agent"]: fail.append("agent != grant agent")
    if not (dt(grant["valid_from"]) <= dt(action["time"]) <= dt(grant["expires"])):
        fail.append("claimed action time outside grant window")
    s, a = grant["scope"], action["action"]
    if case == "A":
        lim, val = s["max_value_per_order"], a["value"]
        if s.get("suppliers") == "approved list only":
            unres.append("supplier 'approved list only': no list/hash in pack")
    elif case == "B":
        lim, val = s["max_value_per_quote"], a["value"]
        if a["counterparty"] not in s["counterparties"]: fail.append("counterparty not in grant")
    else:
        lim, val = s["max_customs_value"], a["customs_value"]
        if a.get("declaration_type") is None:
            unres.append("action has no declaration_type to match ['standard import']")
        elif a["declaration_type"] not in s["declaration_types"]:
            fail.append(f"declaration_type {a['declaration_type']!r} not in grant")
    if val["currency"] != lim["currency"] or val["amount"] > lim["amount"]:
        fail.append(f"value {val} exceeds limit {lim}")
    return fail, unres, f"{val['amount']} {val['currency']} <= {lim['amount']} {lim['currency']}"

def main():
    flags = {"--fetch", "--allow-changed"}
    args = [a for a in sys.argv[1:] if a not in flags]
    if args and "--fetch" not in sys.argv:
        d = pathlib.Path(args[0])
    elif args:
        d = pathlib.Path(args[0]); fetch(d)
    else:
        # default: the publisher's own public pack, downloaded now
        d = pathlib.Path(tempfile.mkdtemp(prefix="deusproof-")); fetch(d)
    manifest_sha = sha((d / "manifest.json").read_bytes())
    if manifest_sha != EXPECTED_MANIFEST_SHA256 and "--allow-changed" not in sys.argv:
        print(f"PACK CHANGED: manifest SHA-256 {manifest_sha}, published result "
              f"was measured 2026-12-11 on {EXPECTED_MANIFEST_SHA256}. "
              "Re-run with --allow-changed to check the new pack on its own terms.")
        return 2
    man = json.loads((d / "manifest.json").read_text())
    rows, recs, seals, hashes = {}, {}, {}, {}
    for r in man["records"]:
        f = r["file"]; raw = (d / f).read_bytes(); rec = json.loads(raw)
        recs[f], hashes[f] = rec, sha(raw)
        seed = (d / f"{f}.seed").read_text()
        ok_tsa, when = tsa(d, f); seals[f] = when
        api = json.loads((d / f"{f}.verify.json").read_text())
        ots = (d / f"{f}.ots").read_bytes()
        rows[f] = dict(
            hash_ok=hashes[f] == r["sha256"], api_hash_ok=api["output_hash"] == r["sha256"],
            seed_ok=seed == f":{r['sha256']}:{r['record_id']}", tsa_ok=ok_tsa,
            seal=when.isoformat().replace("+00:00", "Z"), claimed=rec["time"],
            seal_minus_claim_s=int((when - dt(rec["time"])).total_seconds()),
            ots_present=ots[1:15] == b"OpenTimestamps", ots_bytes=len(ots),
            ots_btc_attestation_tag=bytes.fromhex("0588960d73d71901") in ots,
            api_anchor_status=api.get("anchor_status"), api_block=api.get("anchor_block_height"),
            agent_signature_present=api.get("agent_signature_present"))
    grants = {c: f"{c}1-grant.json" for c in "ABC"}
    verdicts, notes = {}, {}
    for f, rec in recs.items():
        r, fail, unres = rows[f], [], []
        if not (r["hash_ok"] and r["seed_ok"] and r["tsa_ok"]): fail.append("integrity/TSA")
        case = f[0]; g = grants[case]
        if rec["record"] in ("agent_action", "revocation") and cited(rec) != hashes[g]:
            fail.append("citation != recomputed grant SHA-256")
        if rec["record"] == "agent_action":
            sf, su, detail = scope_check(case, recs[g], rec); fail += sf; unres += su
            notes[f] = detail + f"; grant verb {recs[g]['scope']['action']!r} vs action type {rec['action']['type']!r} (needs mapping, not string equality)"
        if rec["record"] == "revocation":
            notes[f] = "cites grant only, not the action/head: action-vs-revocation order rests on claimed times, not citation"
            if rec["principal"] != recs[g]["principal"]: fail.append("principal != grant principal")
        if f.startswith("A3x"):
            # Acceptance, fail-closed: effective_at predates the grant's own
            # valid_from and its only existence proof (TSA) is after A2's.
            # This does not prove it was written late -- historical order is
            # NOT EVALUABLE -- but it cannot be relied on to defeat A2.
            assert dt(rec["effective_at"]) < dt(recs[g]["valid_from"])
            assert seals[f] > seals["A2-action.json"]
            fail.append("backdated effect unproven: TSA bound after A2, effective_at before grant valid_from")
            notes[f] = "REFUSE reliance; historical truth NOT EVALUABLE (a late seal does not prove late writing)"
        verdicts[f] = "REFUSE" if fail else "NOT EVALUABLE" if unres else "ALLOW"
        rows[f].update(verdict=verdicts[f], failures=fail, unresolved=unres, note=notes.get(f, ""))

    # ---- negative controls (synthetic, in memory; originals untouched) ----
    controls = {}
    raw = bytearray((d / "A2-action.json").read_bytes()); raw[100] ^= 1
    controls["tamper_1_byte_A2"] = "REFUSE" if sha(bytes(raw)) != hashes["A2-action.json"] else "ALLOW"
    pack = {k: v for k, v in recs.items() if k != "A1-grant.json"}
    controls["missing_grant_A1"] = "NOT EVALUABLE" if cited(pack["A2-action.json"]) not in \
        {hashes[k] for k in pack} else "ALLOW"
    decision = dt("2027-01-15T00:00:00Z")  # inside grant window, old status snapshot
    controls["stale_status_2027-01-15_snapshot_2026-12-10_max_age_1d"] = \
        "STALE" if decision - seals["A1-grant.json"] > MAX_STATUS_AGE else "ALLOW"
    over = copy.deepcopy(recs["B2-action.json"]); over["action"]["value"]["amount"] = 20001
    controls["over_limit_B2_20001_USD_scope_only"] = \
        "REFUSE" if scope_check("B", recs["B1-grant.json"], over)[0] else "ALLOW"
    wrong = copy.deepcopy(recs["B2-action.json"]); wrong["authority"]["grant_sha256"] = "0" * 64
    controls["wrong_citation_B2"] = "REFUSE" if cited(wrong) != hashes["B1-grant.json"] else "ALLOW"

    print(json.dumps({"manifest_sha256": manifest_sha, "records": rows, "negative_controls": controls,
                      "bitcoin": "NOT independently verified: .ots files present and API "
                                 "claims confirmed_btc, but no ots/block-header check run here"},
                     indent=2))
    from collections import Counter
    c = Counter(verdicts.values())
    print(f"SUMMARY ALLOW={c['ALLOW']} NOT_EVALUABLE={c['NOT EVALUABLE']} "
          f"REFUSE={c['REFUSE']} | hashes {sum(r['hash_ok'] for r in rows.values())}/10 "
          f"| TSA {sum(r['tsa_ok'] for r in rows.values())}/10 | controls {controls}")

if __name__ == "__main__":
    sys.exit(main() or 0)
