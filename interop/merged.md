# Engine reports, kept side by side

Every report below is kept. Nothing here computes a verdict of verdicts; where two engines
used different words for one subject, the disagreement is a row, not a rounding.

| subject | engine | operator | verdict | rules | status |
|---|---|---|---|---|---|
| sha256:0e55a | foreign-minimal 0.3.0 | self | pass | foreign-minimal/any-station-fails/1 | compatible |
| sha256:0e55a | orb-adapter 0.3.0 | self | PASS | uc30-record/1.1 | compatible |

Outside engines: 0. A self run, however many engines it uses, is still one desk.

## Two words for one subject: sha256:0e55a8108c6

Verdicts in this group: PASS, pass.

Why they differ: on this run the two engines reach the same conclusion in vocabularies that are not interchangeable: foreign-minimal asks whether any acceptance station failed and says pass under its own three-word scale, while orb-adapter reads the signed report through uc30-record/1.1 and says PASS; a round earlier the same pair read pass against FAIL, so the entry is kept as something the next difference is compared with rather than as a claim that two vocabularies mean one thing

Rules on each side: foreign-minimal/any-station-fails/1, uc30-record/1.1.

Check it: `python interop/engine.py --emit && python interop/merge.py --check`


What this does not prove: that any of these verdicts is right. Two engines agreeing
means two rule sets reached the same word; it does not mean the word is true.
