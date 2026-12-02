# A receipt from outside

This form exists so that a reviewer can start the conversation themselves rather than waiting to be
asked. It asks for the same two commands and the same single receipt as
`outreach/review-request.md` at the repository root.

Nothing here is an endorsement by you, and nothing you write will be described as one.

## What was run

```
python linkcheck.py
python outward_check.py --check
```

## Which commit

Paste the commit hash you ran against. A receipt without a commit is a receipt without a subject.

## What you saw

Paste the output of both commands. A failing run is a valid receipt; a failing run with no output
is not.

## Your receipt line

```json
{"claim": "R7", "reviewer": "<your name>", "affiliation": "<your affiliation or 'independent'>",
 "coi": "none declared", "scope": "ran linkcheck.py and outward_check.py --check on <commit>",
 "evidence_source": "own run", "review_status": "reviewed", "independence": "independent"}
```

Set `review_status` to `failed` if either command failed. `coi` left empty is treated as an
omission and the receipt is refused; `none declared` is a declaration and is accepted.

## What will happen to it

It is appended to `claims/outside_receipts.jsonl` and R7 moves from `UNVERIFIED` to `VERIFIED` in
`requirements/requirements.json`. If it is a failing receipt, the failure goes into `TRIAL.md` as a
carried defect with the commit against it. You can withdraw it at any time and the withdrawal is
recorded rather than the history being edited.
