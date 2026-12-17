# v2: release_names_check, provenance, canary_independent fields (Faruk gaps)
def adjudicate(r):
 if r.get('provenance')=='forecast_signed_as_measured':return 'REFUSE'
 if not r.get('canary_independent',True):return 'NOT EVALUABLE'
 if r.get('release') and not r.get('release_names_check'):return 'NOT EVALUABLE'
 if r.get('release'):return 'ALLOW_CONDITIONAL'
 return 'ALLOW'
cases=[('c08 bound release',{'release':1,'release_names_check':1},'ALLOW_CONDITIONAL'),
('c09 unnamed release',{'release':1,'release_names_check':0},'NOT EVALUABLE'),
('c14 mislabelled provenance',{'provenance':'forecast_signed_as_measured'},'REFUSE'),
('c13 operator canary',{'canary_independent':0},'NOT EVALUABLE'),
('clean act',{},'ALLOW')]
print(f"faruk-gaps: {sum(adjudicate(r)==e for _,r,e in cases)}/{len(cases)}")
