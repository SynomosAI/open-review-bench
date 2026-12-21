# WG2 #17 enforcement-state rows — editorial-merge transcription

Executable transcription of the merged editorial piece for
fg-tida-wg2/wg2-ibea-charter issue #17: the merged D5 fixture F2a–F9
(F2 in two runs, uncorrected and corrected, so the fixture itself
shows pending review outranking remediation), Gouda's F2–F9 as posted
(comment 7770606406), Zhiyuan Ji's nine rows (comment 7769702579), and
twelve supplementary stacked combinations, including the
release-revoked/release-expired counterparts of F7/F8 and the
uncorrectable-action row that exercises the block branch of the
remediate/block criterion.

Decisions and the decision-evidence object (grant vs release revoked
or expired) are derived from raw fields; expected decisions are
compared afterwards, never fed in. There is no WG2 code to execute, so
this is not a conformance result.

Run:

    python3 wg2_17_editorial_check.py

Expected output includes `merged: 9/9`, `stacks: 12/12`,
`always-permit over merged fixture: wrong 8/9` and
`mutations moved: 6/6`.

Record: 2026-12-16, Linux x86_64, Python 3.12.3, same-operator, double
run byte-identical.
