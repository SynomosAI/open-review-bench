# multi-level chain, withdrawal race, two enforcement points, unknown order
def verdict(chain, order_known):
    if any(s=="withdrawn" for s in chain): return "FAIL"
    if any(s=="unknown" for s in chain) or not order_known: return "NOT EVALUABLE"
    return "PASS"
cases=[
 (["established"]*4,True),
 (["established","established","withdrawn","established"],True),
 (["established","unknown","established"],True),
 (["established"]*4,False),
]
for c,o in cases: print(c,o,verdict(c,o))
