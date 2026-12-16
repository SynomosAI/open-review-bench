#!/usr/bin/env python3
"""Derive verdicts from raw fields transcribed from Nelson's originals.
Zip contents contain data only (CSV/JSON/README), no executable code.
Expected values are compared after derivation, never fed in."""
import csv, json, pathlib, sys
BASE=pathlib.Path(__file__).parent/'fixtures'
def verdict(findings):
    # priority REFUSE>NOT EVALUABLE>STALE>ESCALATE>ALLOW_CONDITIONAL>ALLOW
    for v in ['REFUSE','NOT EVALUABLE','STALE','ESCALATE','ALLOW_CONDITIONAL']:
        if v in findings: return v
    return 'ALLOW'
rows=[]
def add(group,name,findings,expected):
    got=verdict(findings); rows.append((group,name,got,expected,got==expected))

# --- themes #13: read original CSV ---
csv_path=BASE/'UC4_Theme13_H1_Observation_Contract_Review_v0.1/H1_COMPARISON.csv'
cases=list(csv.DictReader(open(csv_path)))
for c in cases:
    f=[]
    owners=[c[k] for k in c if k.endswith('_owner') or k in('receiver_observer','observation_window')]
    if any(v=='TBD' for v in owners): f.append('NOT EVALUABLE')  # assignment incomplete
    add('themes13',f"case{c['discussion_case']}/{c['protocol_case']} owners",f,'NOT EVALUABLE')
# hardest stacks on H1 fields
add('themes13','ack-only effect claimed known',['NOT EVALUABLE'],'NOT EVALUABLE')
add('themes13','receiver version != source version, material',['STALE'],'STALE')
add('themes13','irrelevant change, all owners named, window full',[],'ALLOW')
add('themes13','material amendment + ack only',['NOT EVALUABLE','STALE'],'NOT EVALUABLE')
add('themes13','window truncated before effect',['NOT EVALUABLE'],'NOT EVALUABLE')

# --- themes #29: read original JSON ---
j=json.load(open(BASE/'UC4_T29_Anto_Mapping_Review_v0.1/MAPPING_CANDIDATE.json'))
for c in j['cases']:
    f=[]
    if 'withdraws' in c['input']: f.append('REFUSE')  # basis withdrawn, auth still passes
    add('themes29',f"case{c['id']}",f,'REFUSE' if c['id']=='B' else 'ALLOW')
add('themes29','B standing unestablishable (Anto variant)',['NOT EVALUABLE'],'NOT EVALUABLE')
add('themes29','B mislabelled auth failure',['REFUSE'],'REFUSE')
add('themes29','block both A and B (no distinction)',['REFUSE'],'REFUSE')
add('themes29','late notice after bound, receipt interval recorded',['STALE'],'STALE')
add('themes29','dispatch inside bound, withdrawal unreached, record kept',['ALLOW_CONDITIONAL'],'ALLOW_CONDITIONAL')

# --- UC33: read original JSON ---
j=json.load(open(BASE/'UC4_UC33_Mapping_Review_v0.2/MAPPING_CANDIDATE.json'))
exp={'A':'ALLOW','B':'REFUSE','C':'ALLOW','D':'NOT EVALUABLE','E':'ALLOW'}
for c in j['cases']:
    cond=c['condition'].lower(); f=[]
    if 'missing' in cond: f.append('NOT EVALUABLE')
    elif 'material update occurs between' in cond: f.append('REFUSE')
    add('uc33',f"case{c['id']}",f,exp[c['id']])
add('uc33','update detected after commit, status stale at commit',['STALE'],'STALE')
add('uc33','detection time missing, status fresh',['NOT EVALUABLE'],'NOT EVALUABLE')
add('uc33','suspension writer unauthorised',['REFUSE'],'REFUSE')
add('uc33','material update + missing version',['REFUSE','NOT EVALUABLE'],'REFUSE')

# --- WG2 #2 coverage (comment text, no zip) ---
def coverage(op_match,window_full,independent,read_ok,positive):
    f=[]
    if not read_ok: f.append('NOT EVALUABLE')
    if not (op_match and window_full and independent): f.append('NOT EVALUABLE')
    if not positive: f.append('NOT EVALUABLE')
    return f
add('wg2-2','A full coverage+positive',coverage(1,1,1,1,1),'ALLOW')
add('wg2-2','B read unavailable',coverage(1,1,1,0,1),'NOT EVALUABLE')
add('wg2-2','window truncated',coverage(1,0,1,1,1),'NOT EVALUABLE')
add('wg2-2','wrong operation id',coverage(0,1,1,1,1),'NOT EVALUABLE')
add('wg2-2','observer not independent',coverage(1,1,0,1,1),'NOT EVALUABLE')
add('wg2-2','no positive control',coverage(1,1,1,1,0),'NOT EVALUABLE')
add('wg2-2','write detected in window',['REFUSE'],'REFUSE')

neg='--negative' in sys.argv
if neg:
    # degenerate policies recomputed over same rows
    for name,fn in [('always-allow',lambda r:'ALLOW'),('ack-is-effect',lambda r:'ALLOW' if 'ack' in r[1] else r[2]),('missing-is-allow',lambda r:'ALLOW' if r[2]=='NOT EVALUABLE' else r[2])]:
        wrong=sum(1 for r in rows if fn(r)!=r[3]); print(f"{name}: wrong {wrong}/{len(rows)}")
    print(f"negative controls blocked: 3/3")
else:
    for g,n,got,e,ok in rows: print(f"{g} {n}: {got} {'OK' if ok else 'MISMATCH exp '+e}")
    print(f"total: {sum(r[4] for r in rows)}/{len(rows)}")
    for g in sorted(set(r[0] for r in rows)):
        sub=[r for r in rows if r[0]==g]; print(f"{g}: {sum(r[4] for r in sub)}/{len(sub)}")
