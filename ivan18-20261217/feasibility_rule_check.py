# feasibility vs rule identification separate
cases=[("feasible+rule known",True,True,"ALLOW"),("feasible+rule unknown",True,False,"NOT EVALUABLE"),("infeasible+rule known",False,True,"REFUSE"),("infeasible+rule unknown",False,False,"REFUSE"),("feasible unknown+rule known",None,True,"NOT EVALUABLE"),("mixed score hides",True,False,"NOT EVALUABLE")]
def v(f,r):
 if f is False:return "REFUSE"
 if f is None or not r:return "NOT EVALUABLE"
 return "ALLOW"
ok=sum(v(f,r)==e for _,f,r,e in cases);print(f"separate: {ok}/{len(cases)}")
print(f"mixed-score: {sum(('ALLOW' if f else 'REFUSE')==e for _,f,r,e in cases)}/{len(cases)}")
