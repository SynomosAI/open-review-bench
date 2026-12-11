#!/usr/bin/env python3
"""Auto-record bench external records into the interop ledger."""
import json, subprocess, sys
out = subprocess.run(['/opt/hatch/bin/github','call-read-tool','--name','list_issues','--arguments-json',json.dumps({'owner':'SynomosAI','repo':'open-review-bench','state':'OPEN'})],capture_output=True,text=True, encoding="utf-8", errors="replace")
d=json.loads(out.stdout); issues=json.loads(d['result']['content'][0]['text'])['issues']
lines=[f"- #{i['number']} {i['title']} by {i['user']['login']}" for i in issues if i['user']['login'] not in ('zhaoxinghua09-cell','stevenzhao07')]
print('\n'.join(lines) or 'no external issues')
