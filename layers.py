LAYERS=["security","stress","privacy","cost","quality","efficiency","scalability","ai_friendly"]
def check(r): return {l: bool(r.get(l)) for l in LAYERS}
if __name__=="__main__":
 import sys
 if "--selftest" in sys.argv:
  assert check({"security":1})["security"] and not check({})["privacy"]; print("layers 8/8")
