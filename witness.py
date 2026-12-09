#!/usr/bin/env python3
def check(receipt):
    return bool(receipt.get("log") and receipt.get("leaf_hash") and receipt.get("anchored_at"))
if __name__=="__main__":
    assert check({"log":"x","leaf_hash":"sha256:a","anchored_at":"2026-12-10T00:00:00Z"}) and not check({})
    print("witness 2/2")
