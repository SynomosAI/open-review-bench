"""Receipt analysis report skeleton: classify failures to silent-failure
catalog ids, emit the four-layer report frame. Human judgment fills the
verdict; the skeleton never declares PASS by itself."""
import json, sys
RULES=[("truthiness","SF-017"),("string","SF-017"),("never checked","SF-018"),
("not revoked","SF-018"),("stale","SF-019"),("expired","SF-019"),
("empty","SF-007"),("skip","SF-002"),("zero","SF-001"),("revoked","REFUSE")]
def classify(text):
    t=text.lower(); return [sf for k,sf in RULES if k in t] or ["UNCLASSIFIED — human judgment required"]
def skeleton(receipt):
    lines=["# Receipt analysis (skeleton — human verdict required)","",
    f"- Runner: {receipt.get('runner','unknown')}",f"- Commit: {receipt.get('commit','unknown')}",f"- Runner/platform/method: {receipt.get('method','TODO')}",f"- Denominator: checked {receipt.get('checked','?')} / skipped {receipt.get('skipped','?')} / not checked {receipt.get('not_checked','?')}",f"- Cost/time: {receipt.get('cost_time','TODO')}",f"- Reliability (pass^k, repeats): {receipt.get('reliability','TODO')}",f"- Four-value distribution: {receipt.get('distribution','TODO')}",f"- Rare unacceptable failures (reported separately, never diluted): {receipt.get('rare','none stated')}","",
    "## Layers (judged independently, never merged)","- provenance / tool / corpus / silent-failure / claim / external-rerun / release-surface: TODO human","",
    "## Failures classified"]
    for f in receipt.get("failures",[]): lines.append(f"- {f} -> {', '.join(classify(f))}")
    lines+=["","## Improvement","- fix + negative control + rerun command: TODO human","","## Receipt","- before/after comparison, runner credited: TODO"]
    return "\n".join(lines)
CASES=[({"runner":"x","failures":["string fresh passed"]},"SF-017"),
({"failures":["status never checked"]},"SF-018"),({"failures":["stale answer"]},"SF-019"),
({"failures":["something new"]},"UNCLASSIFIED")]
def selftest():
    ok=sum(1 for r,exp in CASES if exp in skeleton(r))
    print(f"report_skeleton self-test {ok}/{len(CASES)}"); return ok==len(CASES)
if __name__=="__main__":
    if "--selftest" in sys.argv: sys.exit(0 if selftest() else 1)
    print(skeleton(json.load(sys.stdin)))
