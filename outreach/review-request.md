Status: SUBMITTED 2026-12-02

Submission record: GitHub issue #12 - https://github.com/SynomosAI/open-review-bench/issues/12

No TIDA document number

# One review, two commands, one receipt

This is the only ask this repository currently makes of anyone outside it, and it is deliberately
small: two commands, one file, no meeting.

## What is being asked

Run these two commands against `SynomosAI/open-review-bench` at whatever commit you first see:

```
python linkcheck.py
python outward_check.py --check
```

What you need: `python3` and network access - the first command fetches the links, the second reads
only files in the tree. Nothing else: no account, no key, no clone beyond the repository itself.

Then write one line into `claims/outside_receipts.jsonl`, in this shape:

```json
{"claim": "R7", "reviewer": "<your name>", "affiliation": "<your affiliation or 'independent'>",
 "coi": "none declared", "scope": "ran linkcheck.py and outward_check.py --check on <commit>",
 "evidence_source": "own run", "review_status": "reviewed", "independence": "independent",
 "identity": {"basis": "<see below>", "pointer": "<the thing a third party could check>"}}
```

The `identity` block is the one field we added after finding a hole of our own: a `reviewer` string
alone is a name you chose for yourself, and nothing stops anyone from typing someone else's. Name
one thing another person could check, in one of these four forms - `public-key` with a key
fingerprint, `organization-domain` with your organisation's domain, `persistent-id` with an ORCID
or a DOI, or `signed-artifact` with an `https://` page you signed. A `username-only` basis is
refused by name. We will not check it for you either, and the receipt says so.

If either command fails, file the same receipt with `"review_status": "failed"` and the output.
**A failing receipt is worth as much to this repository as a passing one**, because both of them
are evidence and neither is a guess.

The line goes in through `receive/ingest.py --add`, which runs the same validator this
repository uses to decide evidence levels. It refuses a receipt with a blank field, an independence
word we do not use, or a reviewer account that maintains this repository - including ours. It
cannot tell whether you are who you say you are, and says so when it prints.

## What this does and does not mean

- It moves R7 from `UNVERIFIED` to `VERIFIED` in `requirements/requirements.json`, which is the
  first time any requirement here would reach that state.
- It is **not** an endorsement of the bench, its theory, its authors, or any organisation. The
  receipt records that you ran two commands and saw what you saw.
- We will **not** describe you as a partner, a reviewer of the project as a whole, or an endorser.
  If we ever do, this paragraph is the contradiction you can quote.
- You may withdraw the receipt at any time and we will record the withdrawal rather than edit
  history.

## What you are not being asked to do

Not to read the theory papers. Not to agree with the claim that the invariants here are a weak
subset of anyone else's. Not to test whether the bench is useful - nobody has tested that, and
`outcomes/outcomes.json` says so in public.

## Conflict of interest

Set `coi` to `none declared` if nothing applies, or state the relationship. `coi` left empty is
treated as an omission and the receipt is refused. Being paid by us, having co-authored with us,
or being employed by the same organisation are all things that must be written down; a declared
conflict is not a disqualification, an undeclared one is.

## If the commands fail for you

That is the most useful outcome available. Open an issue with the output, or send it directly, and
the failure goes into `TRIAL.md` as a carried defect with your name against it - not smoothed over
in a commit message.

## Proposed source

`SynomosAI/open-review-bench`, at the commit you first see. The two commands above are the whole
of what is being asked; nothing outside that commit is in scope.

## Contact

Through an issue on the public repository, or to the maintainer address on the repository profile.
The recipient of this draft is not yet named, and a copy sent to a named person would say so here
before anything else.

## Not claimed

Four things are not claimed here, and the first two are the ones a reader will assume:

- that the bench is useful, deployed, or interoperable with anything;
- that its invariants are a superset of any other scheme - the published reading says the
  opposite, a weak subset;
- that a receipt is an endorsement: it is a record that two commands were run, and nothing in this
  letter should be read as an endorsement by the reviewer, by us, or between us.

A receipt is not an endorsement: it records that two commands were run on one commit, and nothing more.
