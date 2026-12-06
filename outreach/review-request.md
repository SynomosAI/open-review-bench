Status: SUBMITTED 2026-12-02, narrowed 2026-12-05

Submission record: GitHub issue #12 - https://github.com/SynomosAI/open-review-bench/issues/12

No TIDA document number

# One command, one receipt

This is the only ask this repository currently makes of anyone outside it, and it was narrowed on
2026-12-05 to the smallest shape that still yields evidence: **one command, on one file, no clone
beyond the repository itself.**

The narrowing is not a concession, it is what the record says. Two outsiders arrived here within two days
of each other, and neither of them ran this bench: #24 brought his own standard and asked us to judge it,
#25 ran a different repository of ours. So the truthful count of outside runs of this bench is zero, and the
ask is now the smallest shape that could turn that zero into a one: one command, one receipt. An earlier
version of this letter said two people had run material here; that was wrong, and the correction is stated
rather than quietly replaced.

## What is being asked

Run this one command against `SynomosAI/open-review-bench` at whatever commit you first see:

```
python linkcheck.py
```

It walks every page in the tree, resolves each relative link against the files in the tree, prints a
`BROKEN  page -> target` line for every link it cannot resolve, and ends with a three-field summary:

```text
{"ok": true, "broken": 0, "pages": <number of pages in your copy>}
```

The page count is whatever your commit holds — it was 92 when the command was first written and it grows
as pages are added, so the field is not a target. `"ok": true` and `"broken": 0` are.

**It opens no socket.** What you need is `python3` and the repository itself: no network, no account, no
key, no service — which is also why it cannot fail for a reason outside your control. On the machine that
wrote this letter it took 0.2 seconds; the whole repository is a 959 KB zip.

An earlier version of this paragraph said the command fetches each outward URL and prints a line per URL.
That is what `outward_probe.py` does, not this command, and a stranger who ran the letter as written would
have got a summary instead of the lines it promised. The description was corrected on 2026-12-06 after a
same-operator dry run of this letter; that run is recorded in `docs/stranger-dry-run.md`.

If your run prints `"ok": true`, that is the whole of R7. Nothing else in this repository is in scope of
this ask.

Then write one line into `claims/outside_receipts.jsonl`, in this shape:

```json
{"claim": "R7", "reviewer": "<your name>", "affiliation": "<your affiliation or 'independent'>",
 "coi": "none declared", "scope": "ran linkcheck.py on <commit>",
 "evidence_source": "own run", "review_status": "reviewed", "independence": "independent",
 "identity": {"basis": "<see below>", "pointer": "<the thing a third party could check>"}}
```

The `identity` block is the one field we added after finding a hole of our own: a `reviewer` string
alone is a name you chose for yourself, and nothing stops anyone from typing someone else's. Name
one thing another person could check, in one of these four forms - `public-key` with a key
fingerprint, `organization-domain` with your organisation's domain, `persistent-id` with an ORCID
or a DOI, or `signed-artifact` with an `https://` page you signed. A `username-only` basis is
refused by name. We will not check it for you either, and the receipt says so.

If the command fails - dead link, blocked host, timeout - file the same receipt with
`"review_status": "failed"` and the output. **A failing receipt is worth as much to this repository
as a passing one.** A dead link found by someone outside is a defect we cannot see from inside,
because our own probe runs from our own network.

The line goes in through `receive/ingest.py --add`, which runs the same validator this repository
uses to decide evidence levels. It refuses a receipt with a blank field, an independence word we do
not use, or a reviewer account that maintains this repository - including ours. It cannot tell
whether you are who you say you are, and says so when it prints.

## If you want to do a second thing

`python outward_check.py --check` is the other command this letter used to ask for. It is R8, it
reads only files in the tree, and it is optional. Running it is a second receipt, not a condition
of the first one being accepted.

`python acceptance.py --ci --out-dir tmp-acc` runs all 25 stations instead of one, and it is the
strongest second thing available: 41 seconds after five seconds of `pip install -r requirements.txt`,
and it does not need a git checkout — a zip copy works. Until 2026-12-06 it did not: one station
(`packet provenance`) refused a copy with no `.git`, and the fix is recorded in
`docs/stranger-end-to-end.md` along with what the run cost on a machine that had never held this
repository.

## What this does and does not mean

- It moves R7 from `UNVERIFIED` to `VERIFIED` in `requirements/requirements.json`. It says nothing
  about R8 or about any other requirement.
- It is **not** an endorsement of the bench, its theory, its authors, or any organisation. The
  receipt records that you ran one command and saw what you saw.
- We will **not** describe you as a partner, a reviewer of the project as a whole, or an endorser.
  If we ever do, this paragraph is the contradiction you can quote. As of 2026-12-05, no outside run of
  this bench exists; issues #24 and #25 are both on file, and neither is one, which is why this letter
  still asks.
- You may withdraw the receipt at any time and we will record the withdrawal rather than edit
  history.

## What you are not being asked to do

Not to read the theory papers. Not to agree with the claim that the invariants here are a weak
subset of anyone else's. Not to run the rest of the tree. Not to test whether the bench is useful -
nobody has tested that, and `outcomes/outcomes.json` says so in public.

## Conflict of interest

Set `coi` to `none declared` if nothing applies, or state the relationship. `coi` left empty is
treated as an omission and the receipt is refused. Being paid by us, having co-authored with us,
or being employed by the same organisation are all things that must be written down; a declared
conflict is not a disqualification, an undeclared one is.

## If the command fails for you

That is the most useful outcome available. Open an issue with the output, or send it directly, and
the failure goes into `TRIAL.md` as a carried defect with your name against it - not smoothed over
in a commit message.

## Proposed source

`SynomosAI/open-review-bench`, at the commit you first see. `linkcheck.py` and the URL list it
reads are the whole of what is being asked; nothing outside that commit is in scope.

## Contact

Through an issue on the public repository, or to the maintainer address on the repository profile.
The recipient of this draft is not yet named, and a copy sent to a named person would say so here
before anything else.

## Not claimed

Four things are not claimed here, and the first two are the ones a reader will assume:

- that the bench is useful, deployed, or interoperable with anything;
- that its invariants are a superset of any other scheme - the published reading says the
  opposite, a weak subset;
- that a receipt is an endorsement: it is a record that one command was run, and nothing in this
  letter should be read as an endorsement by the reviewer, by us, or between us;
- that asking for less means less evidence. One command that someone outside actually runs is
  worth more than eight fields nobody fills in.

A receipt is not an endorsement: it records that one command was run on one commit, and nothing more.