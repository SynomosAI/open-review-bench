#!/usr/bin/env python3
REQ=["schema_version","record_id","subject","test_suite","implementation","environment","run","cases","result_summary","provenance"]
def validate(d): return all(k in d for k in REQ) and all(c.get("status") in ("pass","fail","skip","error","not-run") for c in d.get("cases",[]))
if __name__=="__main__":
    d={k:{} for k in REQ};d["cases"]=[{"case_id":"c1","status":"pass"}]
    assert validate(d) and not validate({})
    print("evidence-record 2/2")
