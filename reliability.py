#!/usr/bin/env python3
import subprocess,sys,tempfile
def pass_k(r,k): return sum(1 for i in range(len(r)-k+1) if all(r[i:i+k]))/max(1,len(r)-k+1)
def isolated(cmd):
    with tempfile.TemporaryDirectory() as d: return subprocess.run(cmd,cwd=d,capture_output=True,text=True, encoding="utf-8", errors="replace",timeout=60).returncode
if __name__=="__main__":
    assert pass_k([1,1,1,0],3)==0.5 and isolated([sys.executable,"-c","print(1)"])==0
    print("reliability 2/2")
