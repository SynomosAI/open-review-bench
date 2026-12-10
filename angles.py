ANGLES=["identity","evidence","freshness","revocation","scope","binding","negative_control","receipt"]
def review(r):
 return {a:("present" if r.get(a) else "missing") for a in ANGLES}
if __name__=="__main__":
 import sys
 if "--selftest" in sys.argv:
  r=review({"identity":1}); assert r["identity"]=="present" and r["revocation"]=="missing"; print("angles self-test 2/2")
