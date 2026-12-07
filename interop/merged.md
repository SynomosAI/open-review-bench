# Engine reports, kept side by side

Every report below is kept. Nothing here computes a verdict of verdicts; where two engines
used different words for one subject, the disagreement is a row, not a rounding.

| subject | engine | operator | verdict | rules | status |
|---|---|---|---|---|---|
| sha256:c3215 | foreign-minimal 0.2.0 | self | pass | foreign-minimal/any-station-fails/1 | compatible |
| sha256:c3215 | orb-adapter 0.2.0 | self | FAIL | uc30-record/1.1 | compatible |

Outside engines: 0. A self run, however many engines it uses, is still one desk.

## Two words for one subject: sha256:c3215daf5cd

Verdicts in this group: FAIL, pass.

Why they differ: the two engines answer different questions on the same bytes: foreign-minimal asks whether any acceptance station failed and sees none, while orb-adapter reads the signed report through the repository rule version, whose summary for this run is FAIL; one reads stations, the other reads the report the stations produced, and neither reading is corrected here

Rules on each side: foreign-minimal/any-station-fails/1, uc30-record/1.1.

Check it: `python interop/engine.py --emit && python interop/merge.py --check`


What this does not prove: that any of these verdicts is right. Two engines agreeing
means two rule sets reached the same word; it does not mean the word is true.
