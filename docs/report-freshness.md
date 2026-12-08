# The report in the tree has to answer the stations this tree asks

Every report check in this repository compares a report with another report. `stations/ledger.py` holds the archived report beside a fresh run and refuses an id that fell out of the list. `audit.py` compares archived verdicts with the current run, by name. `dataset/build.py` compares its own table with the archived station list. All three treat the archived report as the description of the battery, which means none of them can see the battery grow.

Round 21 did exactly that. The bench went from 69 stations to 70, the report kept in the tree still listed 69, and the whole run came back green — the checkers were agreeing with the older list. The newest station had never been answered anywhere the tree could show, and nothing said so.

`preflight.py` is the check that says so. It runs in the workflow before the battery, on every push.

## What it reads

It parses `acceptance.py` with `ast` and collects the station calls, without running them. Running the battery would answer a different question: the list of stations is the thing being checked.

Two things it will not guess:

- **A name that is not a literal.** If a station call passes a variable instead of a string, the checker does not silently skip it — it refuses the whole comparison, because a station that can hide from the list makes the list worthless.
- **The local-only station.** The pinned-texts station is registered under `if not a.ci`, so a CI run cannot answer it. The checker finds that guard in the source rather than keeping a second list of exceptions, which would be a second place to forget.

## What it refuses

Held against the report in the tree, in both directions:

- a station this tree asks that the report has never answered — unless `stations/unanswered.json` carries the station, a `YYYY-MM-DD` date, and a reason of at least 40 characters;
- an excuse the report now answers (a stale excuse is how a gap stops being visible);
- an excuse for a local-only station, which is already outside the comparison, and an excuse for a station `acceptance.py` does not register;
- a station the report answers that this tree no longer asks — unless `stations/retired.json` covers it, so a disappearance is a decision;
- a report with no `run_id`, or one whose `run_id` starts with `local-` (only a workflow run may describe the tree);
- a `total` that disagrees with the rows, and a report naming no stations at all.

## The register

A station added after the last workflow run honestly has no answer yet. That case is written down, not excused in silence:

    stations/unanswered.json

carries the station's name, the date it was added, and why no run has answered it. The floor on the reason is the same one `stations/retired.json` uses. The entry is refused as stale the moment the report answers the station, so the register cannot outlive the gap it describes — the fix is to carry the workflow's report into the tree, not to leave the note there.

## What this does not do

- It does not check that the report is true, or that its verdicts are right. It checks which questions the report answers.
- It does not replace `stations/ledger.py`: that one refuses a station that was dropped between two runs, and this one refuses a station that was added and never answered. Both directions matter and neither is the other.
- It does not follow a station rename. An id is what is counted, so renaming prose is free; renaming an id looks like a retirement and needs the register.
- It does not make the tree's report current. It makes the lag visible and makes it fail the build until somebody either carries the report in or writes the register.

## Running it

    python preflight.py --selftest
    python preflight.py --check

The self-test runs 16 checks against a fixture battery whose newest station is behind the register, including the stale excuse and the station the report answers but the tree dropped.