#!/usr/bin/env python3
"""Contamination disclosure: direct/derivative/temporal/distributional/acquired, unknown allowed."""
FIELDS=["direct","derivative","temporal","distributional","acquired"]
def validate(d): return all(d.get(f) in ("yes","no","unknown") for f in FIELDS)
if __name__=="__main__":
    assert validate({f:"unknown" for f in FIELDS}) and not validate({})
    print("contamination 2/2")
