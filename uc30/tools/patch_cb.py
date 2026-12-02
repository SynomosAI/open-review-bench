import io,re
p='tools/contract_battery.py'
s=open(p,encoding='utf-8').read()
s=s.replace("""def c19(d):
    d['evidence'][0]['produced_at'] = '2026-11-26T19:00:00+09:00'   # 10:00Z, after the 09:00Z commit""",
"""def c19(d):
    d['evidence'][0]['produced_at'] = '2026-11-26T19:00:00+09:00'   # 10:00Z, after the 09:00Z commit


def c20(d):
    d['evidence'][0]['produced_at'] = '2026-11-26T09:00:00+09:00'   # 00:00Z, before the 09:00Z commit""")
s=s.replace("""    ('C19 order: produced after commit, written +09:00', AUTH, c19),
]""","""    ('C19 order: produced after commit, written +09:00', AUTH, c19),
    ('C20 order: legal time written +09:00', AUTH, c20),
]""")
s=s.replace("MUST_PASS = {'C04', 'C19'}","MUST_PASS = {'C04', 'C20'}")
open(p,'w',encoding='utf-8').write(s)
print('ok')
