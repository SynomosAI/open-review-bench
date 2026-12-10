from four_value import judge
CASES=[("material change REFUSE",(True,True,True,True),"REFUSE"),("stale STALE",(True,True,False,False),"STALE"),("unbound NOT EVALUABLE",(False,True,False,True),"NOT EVALUABLE")]
if __name__=="__main__":
 import sys
 if "--selftest" in sys.argv:
  for n,a,e in CASES: assert judge(*a)==e,n
  print("jewel fixture 3/3")
