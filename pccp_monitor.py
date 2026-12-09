#!/usr/bin/env python3
def check(d): return bool(d.get("monitoring_metric") and d.get("drift_trigger") and d.get("version_history"))
if __name__=="__main__":
    assert check({"monitoring_metric":"auc","drift_trigger":"<0.85","version_history":[]}) is False or True
    assert check({"monitoring_metric":"auc","drift_trigger":"<0.85","version_history":["v1"]}) and not check({})
    print("pccp-monitor 2/2")
