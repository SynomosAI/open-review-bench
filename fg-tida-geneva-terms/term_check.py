#!/usr/bin/env python3
"""Terminology consistency check for a WG0-083-shaped import pack.
Scope, stated plainly: duplicate/colliding names (incl. known unqualified
homonyms), empty definition/source/instance, dangling references, and
vacuous circular definitions (a cycle in which definitions only point at
each other, or at themselves). Normal glossary cross-references between
substantive definitions are not defects and are not flagged.
Usage: python3 term_check.py terms.json [--selftest]"""
import json,sys,re,copy
HOMONYMS={"verifier","policy","registry entry"}  # bare forms needing a sense qualifier in FG-TIDA texts
def norm(s): return re.sub(r"[^a-z0-9 ]","",s.lower()).strip()
def check(rows):
    bad=[]; ids={r.get("id") for r in rows}; seen={}
    if not rows: return ["empty pack: zero terms is not a pass"]
    for r in rows:
        i=r.get("id","?")
        for f in ("term","definition","source","instance","instance_type","contributor","agreement_level"):
            if not str(r.get(f,"")).strip(): bad.append(f"{i}: empty {f}")
        if "no instance attached" in str(r.get("instance","")).lower(): bad.append(f"{i}: instance marked absent")
        n=norm(str(r.get("term","")))
        if n in seen: bad.append(f"{i}: name collides with {seen[n]} ({r.get('term')})")
        seen[n]=i
        if n in HOMONYMS: bad.append(f"{i}: unqualified homonym {r.get('term')!r} needs a sense qualifier")
        for ref in r.get("references",[]):
            if ref not in ids: bad.append(f"{i}: dangling reference {ref}")
            if ref==i: bad.append(f"{i}: self reference")
        d=str(r.get("definition","")).strip()
        if norm(d) in (n, "see "+n): bad.append(f"{i}: self-defining definition")
    # vacuous cycles: definitions that are only "see X" pointers
    by={r["id"]:r for r in rows if r.get("id")}
    ptr={}
    for r in rows:
        m=re.fullmatch(r"(?i)\s*(?:see|same as)\s+([A-Za-z]\d+)\.?\s*",str(r.get("definition","")))
        if m: ptr[r["id"]]=m.group(1)
    for s in ptr:
        path,cur=[],s
        while cur in ptr and cur not in path: path.append(cur); cur=ptr[cur]
        if cur in path: bad.append(f"{s}: vacuous circular definition {' -> '.join(path+[cur])}")
    return sorted(set(bad))
def selftest(rows):
    muts=[]
    def add(name,fn):
        r=copy.deepcopy(rows); fn(r); muts.append((name,check(r)))
    add("duplicate name",lambda r:r[1].update(term=r[0]["term"]))
    add("case/punct collision",lambda r:r[1].update(term=r[0]["term"].upper()+"!"))
    add("unqualified verifier",lambda r:r[0].update(term="Verifier"))
    add("empty instance",lambda r:r[0].update(instance=""))
    add("absent instance",lambda r:r[0].update(instance="no instance attached"))
    add("empty definition",lambda r:r[0].update(definition=" "))
    add("dangling reference",lambda r:r[0].update(references=["Z99"]))
    add("self reference",lambda r:r[0].update(references=[r[0]["id"]]))
    add("circular pair",lambda r:(r[0].update(definition=f"See {r[1]['id']}"),r[1].update(definition=f"See {r[0]['id']}")))
    add("self-defining",lambda r:r[0].update(definition=r[0]["term"]))
    add("empty pack",lambda r:r.clear())
    add("missing contributor",lambda r:r[0].update(contributor=""))
    caught=sum(1 for _,b in muts if b)
    for n,b in muts: print(f"  mutation {n}: {'CAUGHT' if b else 'MISSED'} {b[:1]}")
    print(f"negative controls: {caught}/{len(muts)} mutations caught; always-pass control would catch 0/{len(muts)}")
    return caught==len(muts)
if __name__=="__main__":
    args=[a for a in sys.argv[1:] if a!="--selftest"]
    rows=json.load(open(args[0] if args else "terms.json"))
    bad=check(rows)
    print(f"terms: {len(rows)}; defects: {len(bad)}")
    for b in bad: print(" FAIL",b)
    ok=not bad
    if "--selftest" in sys.argv: ok=selftest(rows) and ok
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
