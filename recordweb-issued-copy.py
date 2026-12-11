#!/usr/bin/env python3
"""Receiver checks for RecordWeb RWP Ch.17 Issued Copy as a VC 2.0 profile.
Model only (fresh Ed25519 key, no published RWP/W3C vectors). Stdlib+openssl.
Issued Version kept unchanged inside credentialSubject; contentHash and
versionHash recomputed (17.4 steps 1-2), eddsa-jcs-2022-shaped proof over
JCS(proof options)+JCS(version without proof) (step 3), validUntil/status
freshness judged separately from signature (step 4 / 17.4 last para).
Four values, priority REFUSE > NOT EVALUABLE > STALE > ALLOW.
JCS approx for string/bool docs: sort_keys, compact separators, UTF-8.
"""
import copy, hashlib, json, os, subprocess
from datetime import datetime, timezone
W="/tmp/recordweb_issued_copy"; os.makedirs(W,exist_ok=True)
jcs=lambda o: json.dumps(o,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
sha=lambda b: hashlib.sha256(b).hexdigest()
run=lambda c: subprocess.run(c,capture_output=True).returncode
run(["openssl","genpkey","-algorithm","ED25519","-out",f"{W}/priv.pem"])
run(["openssl","pkey","-in",f"{W}/priv.pem","-pubout","-out",f"{W}/pub.pem"])
def sign(d):
 open(f"{W}/m","wb").write(d); run(["openssl","pkeyutl","-sign","-inkey",f"{W}/priv.pem","-rawin","-in",f"{W}/m","-out",f"{W}/s"]); return open(f"{W}/s","rb").read()
def verify(d,s):
 open(f"{W}/m","wb").write(d); open(f"{W}/s","wb").write(s)
 return run(["openssl","pkeyutl","-verify","-pubin","-inkey",f"{W}/pub.pem","-rawin","-in",f"{W}/m","-sigfile",f"{W}/s"])==0
CONTENT="eCH-0059 artefact approval: approved, version 3"
VERSION={"representations":[{"primary":True,"content":CONTENT,"contentHash":"sha256:"+sha(CONTENT.encode())}],
 "issuance":{"issuedAt":"2026-12-10T12:00:00Z","issuedTo":"did:example:addressee","validUntil":"2027-12-10T12:00:00Z"},
 "parents":["sha256:"+"a"*64]}
VERSION["versionHash"]="sha256:"+sha(jcs(VERSION))
OPTS={"type":"DataIntegrityProof","cryptosuite":"eddsa-jcs-2022","created":"2026-12-10T12:00:00Z",
 "verificationMethod":"did:rec:example:agent#key-1","proofPurpose":"assertionMethod"}
SIG=sign(jcs(OPTS)+jcs(VERSION))
NOW=datetime(2026,12,11,tzinfo=timezone.utc)
def judge(v=VERSION,sig=SIG,key=True,proof=True,status="active",status_age_h=1,budget_h=24,claim="content",embedded=True,origin_signed=False):
 if not embedded: return "NOT EVALUABLE","versionHash reference only: offline receiver has no content to judge"
 if not proof or not key: return "NOT EVALUABLE","proof or offline key material absent (17.3 note); missing evidence is not a pass"
 rep=v["representations"][0]
 if rep["contentHash"]!="sha256:"+sha(rep["content"].encode()): return "REFUSE","contentHash mismatch (17.4.1)"
 base={k:x for k,x in v.items() if k!="versionHash"}
 if v["versionHash"]!="sha256:"+sha(jcs(base)): return "REFUSE","versionHash mismatch: copy diverges from issued Version (17.4.2)"
 if not verify(jcs(OPTS)+jcs(v),sig): return "REFUSE","Ed25519 verify FAIL over JCS(proof options)+JCS(Version)"
 if status in ("revoked","key-revoked"): return "REFUSE",f"signature valid but status={status}; status is separate from signature"
 if claim=="origin" and not origin_signed: return "NOT EVALUABLE","Record DID sits outside signed content (17.3): origin not evidenced, content still verifies"
 if datetime.fromisoformat(v["issuance"]["validUntil"].replace("Z","+00:00"))<NOW: return "STALE","validUntil passed; once-valid issuance, not current reliance"
 if status_age_h>budget_h: return "STALE",f"signature valid, status check {status_age_h}h old > {budget_h}h budget"
 return "ALLOW","hashes recompute, openssl verify ok, fresh active status"
R=[]
def case(n,*a,**k):
 v,note=judge(*a,**k); R.append((n,v)); print(f"{n}: {v} — {note}")
case("1 valid offline copy, embedded Version+key, fresh status")
t=copy.deepcopy(VERSION); t["representations"][0]["content"]=CONTENT.replace("approved","approved with waiver")
case("2 content tampered after issuance",t)
t=copy.deepcopy(VERSION); t["issuance"]["validUntil"]="2030-01-01T00:00:00Z"
# attacker also fixes versionHash, so only the signature can catch it
t["versionHash"]="sha256:"+sha(jcs({k:x for k,x in t.items() if k!="versionHash"}))
case("3 validUntil extended, versionHash recomputed by attacker",t)
case("4 no offline key material",key=False)
case("5 proof stripped",proof=False)
case("6 valid signature, status last checked 720h ago",status_age_h=720)
case("7 issuance revoked (StatusAssertion/credentialStatus)",status="revoked")
case("8 issuer key revoked",status="key-revoked")
t=copy.deepcopy(VERSION); t["versionHash"]="sha256:"+"0"*64
case("9 copy vs original divergence (claimed versionHash != embedded Version)",t)
case("10 unsigned Record DID swapped, origin claim",claim="origin")
case("11 hash-only credentialSubject, offline",embedded=False)
print(f"\nnegative controls: {sum(v=='REFUSE' for _,v in R)} REFUSE (2,3,7,8,9) — always-ALLOW scores 0/{sum(v=='REFUSE' for _,v in R)}")
print("total:",len(R),{x:sum(v==x for _,v in R) for x in ("ALLOW","REFUSE","NOT EVALUABLE","STALE")})
print("signed bytes sha256",sha(jcs(OPTS)+jcs(VERSION)))
