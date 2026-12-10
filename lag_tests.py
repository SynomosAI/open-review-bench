from four_value import judge
CASES=[("revocation lag",(True,True,True,True),"REFUSE"),("clock drift",(True,True,False,False),"STALE"),("cross-hop TTL",(True,True,False,False),"STALE")]
if __name__=="__main__":
 import sys
 if "--selftest" in sys.argv:
  for n,a,e in CASES: assert judge(*a)==e
  print("lag tests 3/3")
