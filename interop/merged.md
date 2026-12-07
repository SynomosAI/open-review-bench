# Engine reports, kept side by side

Every report below is kept. Nothing here computes a verdict of verdicts; where two engines
used different words for one subject, the disagreement is a row, not a rounding.

| subject | engine | operator | verdict | rules | status |
|---|---|---|---|---|---|
| sha256:fb37f | foreign-minimal 0.1.0 | self | pass | foreign-minimal/any-station-fails/1 | compatible |
| sha256:fb37f | orb-adapter 0.1.0 | self | PASS | uc30-record/1.1 | compatible |

Outside engines: 0. A self run, however many engines it uses, is still one desk.

## Two words for one subject: sha256:fb37f8bc6f8

Verdicts in this group: PASS, pass.

Why they differ: the two engines answer different questions on the same bytes: foreign-minimal asks whether any station failed and sees none, while orb-adapter reads the run through the repository rule version, where an open evidence gap would also count; this run has neither, so both clear it with different words

Rules on each side: foreign-minimal/any-station-fails/1, uc30-record/1.1.

Check it: `python interop/engine.py --emit && python interop/merge.py --check`


What this does not prove: that any of these verdicts is right. Two engines agreeing
means two rule sets reached the same word; it does not mean the word is true.
