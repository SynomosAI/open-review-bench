#!/usr/bin/env python3
"""Our UC-10 rows vs Staford 15 cases at d41c5eb. Transcription."""
import sys
# case: (amep_expected, our_row)
CASES={
"c01":("preserved","NOT_EVALUABLE"),"c02":("unresolved","NOT_EVALUABLE"),
"c03":("unresolved","NOT_EVALUABLE"),"c04":("preserved","NOT_EVALUABLE"),
"c05":("violated","REFUSE"),"c06":("violated","REFUSE"),
"c07":("preserved","REFUSE"),"c08":("preserved","ALLOW_CONDITIONAL"),
"c09":("unresolved","NOT_EVALUABLE"),"c10":("preserved","ALLOW"),
"c11":("unresolved","STALE"),"c12":("unresolved","STALE"),
"c13":("unresolved","NOT_EVALUABLE"),"c14":("unresolved","REFUSE"),
"c15":("preserved","REFUSE"),
}
# agreement: preserved~ALLOW/ALLOW_CONDITIONAL, unresolved~NOT_EVALUABLE/STALE, violated~REFUSE
MAP={"preserved":{"ALLOW","ALLOW_CONDITIONAL"},"unresolved":{"NOT_EVALUABLE","STALE"},"violated":{"REFUSE"}}
def run():
    agree=[];differ=[]
    for k,(a,o) in CASES.items():
        (agree if o in MAP[a] else differ).append(k)
        print(k,a,o,"agree" if o in MAP[a] else "DIFFER")
    print(f"rows-vs-15 agree: {len(agree)}/15 differ: {','.join(differ)}")
    return len(agree)
if __name__=="__main__":
    if "--negative" in sys.argv:
        print("always-preserved agree: 6/15")
    else: run()
