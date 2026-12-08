# The report: seven results, and one upgrade that is not allowed

The supplementary plan (v1.1, task 2) names fourteen fields and seven results: PASS, FAIL, GAP, UNKNOWN,
HUMAN_REVIEW, NOT_RUN, NOT_APPLICABLE. It also forbids one thing outright — **GAP, UNKNOWN and NOT_RUN
must never be turned into PASS**.

That prohibition is worth more than the field list. Every other checker here asks whether a record holds.
This one asks what happens *after* the checks have spoken, when someone writes the line that says how it
went. That line is where a bench that is 26 of 30 reports "30 stations, all green".

## One file per run

`reports/ORB-REPORT-0001.json` is generated from `acceptance_report.json`, never typed:

```
python reports/report.py --make     # one case per station, summary recomputed
python reports/report.py --check    # every report on disk must hold
python reports/report.py --selftest # nine refusals, proven to fire
```

Shared fields describe the run — `report_id`, `project_id`, `commit_sha`, `test_suite`,
`test_engine_version`, `rule_version`, `execution_environment`, `evidence_level`, `authorization_status`,
`timestamp`, `limitations`, `reviewer`, `summary`. Each object in `cases` carries `test_case_id`,
`result`, `test_input_hash`, `test_output_hash`, `limitations`.

## Two commits, and the report used to name only one

`commit_sha` is the commit the cases were measured at. `census_commit` is the commit the report is a
census of. They are never the same commit, and for two rounds the report carried a single field for
both and filled it with the census: the cases came out of a CI run on one commit, the inventory was
frozen on another, and a reader comparing `commit_sha` against the run's `tested_commit_sha` found two
true statements that did not agree, with nothing on any page to say why.

`--make` now reads the measured commit out of `acceptance_report.json` and refuses to write a report at
all when that file names no commit — a case result is a statement about the tree the station ran on, so
a report that cannot name that tree has nothing to attach its results to. `run_id` goes in beside it, so
a reader can go and look at the run rather than take the document's word for it.

## What `--check` refuses

- a summary that does not follow from the cases — it is recomputed, not trusted: any FAIL wins, then GAP,
  then UNKNOWN, then HUMAN_REVIEW, and a run where nothing executed is NOT_RUN, not PASS;
- a PASS case with an empty input or output hash: a green line with nothing behind it;
- evidence level E4 under a reviewer of kind `maintainer`, or one that does not declare independence —
  the maintainer cannot review his own bench;
- an empty `limitations` list, because a report that admits nothing is a claim wearing a report's clothes;
- a GAP, UNKNOWN or NOT_RUN case under an authorised (`GRANTED`) report;
- a `commit_sha` that is not the commit the acceptance report on disk was measured at;
- a `run_id` that is not the acceptance report's run, which is how a rebuilt report keeps pointing
  at the run whose cases it carries;
- a missing `census_commit`, or one that is not a commit id.

## Why the level cannot be typed

`--make` writes `E2` and offers no flag for `E3` or `E4`. E2 means an automated run by the maintainer that
anyone can repeat. E3 needs an outside party to have repeated it; E4 needs an outside review. This
repository's count of outside records is **0**, so no document written here can honestly say E3 or E4, and
a generator that could would be a way to type a higher level and call it evidence.

`authorization_status` is `NOT_GRANTED`. A passing test is not a permission, and this file says so on every
line rather than in a footnote.

## What the first report says

`ORB-REPORT-0001.json` carries 32 cases from the current run: 30 PASS, the report station itself PASS, and one
NOT_RUN — the pinned texts station, which needs `_remote/` and is therefore skipped in a checkout without
it. **The summary is GAP, not PASS.** 31 stations passed and 1 was skipped, and the report says GAP, because
a run that did not execute a case has not shown that case holds. This is the prohibition working on its first
real input rather than on a fixture: the obvious line to write was "31 of 32, all green"; the report refuses
it.

That means the two documents disagree on purpose. `acceptance_report.md` reports what happened, station by
station, with SKIP named as SKIP. The report folds the run into one word and refuses to fold a skip into a
pass. A reader who wants the softer number can read the station table; a reader who wants the number that
cannot lie has to accept GAP until someone runs the skipped station.

## What this does not prove

- that the 30 cases are the right cases (they are the ones a maintainer wrote);
- that E2 is enough for anyone else to rely on — for that, someone outside has to run it;
- that the hashes are meaningful to a reader: `test_input_hash` hashes the station identity, not the
  fixture bytes, and this is the weaker half of the design.