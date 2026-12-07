# Engine reports, kept side by side

Every report below is kept. Nothing here computes a verdict of verdicts; where two engines
used different words for one subject, the disagreement is a row, not a rounding.

| subject | engine | operator | verdict | rules | status |
|---|---|---|---|---|---|
| sha256:5d0a6 | foreign-minimal 0.3.0 | self | pass | foreign-minimal/any-station-fails/1 | compatible |
| sha256:5d0a6 | orb-adapter 0.3.0 | self | PASS | uc30-record/1.1 | compatible |

Outside engines: 0. A self run, however many engines it uses, is still one desk.

## Two words for one subject: sha256:5d0a6b0de1c

Verdicts in this group: PASS, pass.

Why they differ: the two engines read the same bytes and this run answers fail and FAIL: foreign-minimal asks whether any acceptance station failed under its own three-word scale, orb-adapter reads the signed report through uc30-record/1.1, and a round earlier the same pair answered pass against FAIL, so the entry is kept as the account the next difference is compared with rather than as a claim that two vocabularies are one

Rules on each side: foreign-minimal/any-station-fails/1, uc30-record/1.1.

Check it: `python interop/engine.py --emit && python interop/merge.py --check`


What this does not prove: that any of these verdicts is right. Two engines agreeing
means two rule sets reached the same word; it does not mean the word is true.
