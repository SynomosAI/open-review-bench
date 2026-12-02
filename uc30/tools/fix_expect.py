import json
p='fixtures/EXPECTED.json'
d=json.load(open(p,encoding='utf-8'))
for r in d['expected']:
    if r['case']=='fx_scope_absent':
        r['verdict']='FAIL'; r['reason']='SCOPE_NOT_COVERING'
        r['why']='a grant with no scope authorises no act; the record still claims three, so it is a violation, not a blank'
json.dump(d,open(p,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
open(p,'a',encoding='utf-8').write('\n')
print(len(d['expected']))
