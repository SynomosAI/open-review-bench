import copy, json, os, sys
sys.path.insert(0, os.getcwd())
import check_uc30 as C
FX = 'fixtures'
AUTH = json.load(open(os.path.join(FX,'fx_authorized.json'), encoding='utf-8'))
new=[]
d = copy.deepcopy(AUTH); d['case']='fx_batch4_proofs'
d['evidence'].append(dict(copy.deepcopy(d['evidence'][2]), item_id='d4',
                          kind='verification-note', produced_by='a2',
                          artifact_sha256='a'*64, produced_at='2026-11-26T08:00:00Z'))
d['claims']['d4'] = {'claim': 'the fourth artefact was checked by a second agent', 'source': 'note d4'}
d['batch']['leaves'].append({'item_id':'d4','artifact_sha256':'a'*64})
hs=[C.leaf_hash(l['item_id'], l['artifact_sha256']) for l in d['batch']['leaves']]
d['batch']['root']='sha256:'+C._root(hs)
for i,l in enumerate(d['batch']['leaves']): l['proof']=C._proof(i,hs)
new.append((d,'PASS',None,'a four-leaf batch exercises both branches of the tree split; every proof must reach the root'))
d = copy.deepcopy(AUTH); d['case']='fx_boundary_order_equal'
d['evidence'][0]['produced_at']=d['batch']['committed_at']
hs=[C.leaf_hash(l['item_id'], l['artifact_sha256']) for l in d['batch']['leaves']]
d['batch']['root']='sha256:'+C._root(hs)
for i,l in enumerate(d['batch']['leaves']):
    if 'proof' in l: l['proof']=C._proof(i,hs)
new.append((d,'PASS',None,'produced at the commit instant is not late; the boundary must not be read as violence'))
for doc,*_ in new:
    json.dump(doc, open(os.path.join(FX,doc['case']+'.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)
    print('authored', doc['case'])
exp=json.load(open(os.path.join(FX,'EXPECTED.json'),encoding='utf-8'))
have={x['case'] for x in exp['expected']}
for doc,v,r,why in new:
    if doc['case'] not in have: exp['expected'].append({'case':doc['case'],'verdict':v,'reason':r,'why':why})
json.dump(exp, open(os.path.join(FX,'EXPECTED.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('rows', len(exp['expected']))
