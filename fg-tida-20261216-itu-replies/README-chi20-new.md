# WG2 Chi20 new-examples check (2026-12-16)

Executable transcription of Zhiyuan Ji's two new examples in
fg-tida-wg2/wg2-ibea-charter: issue 22 comment 7764106150 (the
generation record withheld from the path on the second pass) and
issue 21 comment 7764134016 (may P2 read L7: R1 explicit coverage,
R2 explicit exclusion, R3 silent on the category, plus the optional
section 8.5 queue variant).

Every finding is derived from raw inputs: grant and successor
provision, model list, generation record when the path holds it,
email disclosure content, certifier covered/excluded category sets,
timestamps and the 30 s maximum age. The defective variants are
executed, not printed: reporting M1 on both passes, reusing the B7
approval for the L7 read, reporting R2 and R3 both as exclusions,
partial transfer, and a queue-entry-only check.

Run:

    python3 wg2_chi20_new_check.py

Expected: `total: 17/17`, last line beginning
`same-decision-different-record:`.

Record: 2026-12-16, Linux x86_64, Python 3.12.3, same-operator,
double run byte-identical. Service records are synthetic; no WG2
code exists to execute, so this is a transcription of the thread
cases, not a conformance result. Corrections welcome in the
original threads.
