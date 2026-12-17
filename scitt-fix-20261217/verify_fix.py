#!/usr/bin/env python3
import hashlib,glob,json,os,sys
base=os.path.join(os.path.dirname(__file__),'test-vectors/scitt-rfc9162')
ok=0;files=sorted(glob.glob(base+'/v1/*/expected.json'))
for p in files:
    e=json.load(open(p));d=hashlib.sha256(b'\x00'+bytes.fromhex(e['leaf_entry']['leaf_input_hex'])).hexdigest();ok+=d==e['leaf_entry']['digest_hex']
print(f"leaf-digests-prefixed: {ok}/{len(files)}")
sums=0;total=0
for line in open(base+'/SHA256SUMS'):
    h,rel=line.split();total+=1;sums+=hashlib.sha256(open(os.path.join(base,rel),'rb').read()).hexdigest()==h
print(f"sha256sums: {sums}/{total}")
