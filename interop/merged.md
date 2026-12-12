# Engine reports, kept side by side

Every report below is kept. Nothing here computes a verdict of verdicts; where two engines
used different words for one subject, the disagreement is a row, not a rounding.

| subject | engine | operator | verdict | rules | status |
|---|---|---|---|---|---|
| sha256:36737 | foreign-minimal 0.3.0 | self | pass | foreign-minimal/any-station-fails/1 | compatible |
| sha256:36737 | orb-adapter 0.3.0 | self | PASS | uc30-record/1.1 | compatible |

Outside engines: 0. A self run, however many engines it uses, is still one desk.

## Two words for one subject: sha256:36737eb420e

Verdicts in this group: PASS, pass.

Why they differ: the two engines read the same bytes and answer in two vocabularies: foreign-minimal asks whether any acceptance station failed under its own three-word scale, orb-adapter reads the signed report through the rule version the report names. The words differ because the scales differ, not because the runs disagree; this entry is the account the next difference is compared with, not a claim that two vocabularies are one.

Rules on each side: foreign-minimal/any-station-fails/1, uc30-record/1.1.

Check it: `python interop/engine.py --emit && python interop/merge.py --check`


What this does not prove: that any of these verdicts is right. Two engines agreeing
means two rule sets reached the same word; it does not mean the word is true.
