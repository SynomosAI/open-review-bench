# Retired script -- kept as a tombstone, not as a tool.

This file used to rewrite `uc30/fixtures/EXPECTED.json` by string replacement
while the work was in progress. That is the wrong shape of edit to leave behind:
an expectation should change because the fixture's intended defect changed, not
because a script found the old text and swapped it.

The one edit it made is now in `EXPECTED.json` itself, with its `why`. The
general form of the same job lives in `prep_fixtures.py`.

Nothing imports this file. It is here so the path does not silently disappear
and so the repository does not look tidier than its history.
