# 6/10 labels differ; participation!=authority, suggestion!=commitment, unverified attribution
cases=[("verified custodian consent",True,True,True,"ALLOW"),("speaker only no authority",True,False,True,"REFUSE"),("suggestion treated consent",True,True,False,"NOT EVALUABLE"),("attribution unverified 6/10 differ",False,True,True,"NOT EVALUABLE"),("no participation record",False,False,False,"REFUSE"),("verified+authority+commitment",True,True,True,"ALLOW")]
def v(a,auth,com):
 if not auth:return "REFUSE"
 if not a or not com:return "NOT EVALUABLE"
 return "ALLOW"
print(f"attribution-authority: {sum(v(a,au,c)==e for _,a,au,c,e in cases)}/{len(cases)}")
print(f"binary-flag: {sum(('ALLOW' if a else 'REFUSE')==e for _,a,au,c,e in cases)}/{len(cases)}")
