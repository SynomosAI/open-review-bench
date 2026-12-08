# The bench as a dataset

This page describes `dataset/`: three comma-separated tables and a manifest, exported from records
that already exist in this repository. It is here because row 1 of `GLOBAL.md` said there was no
public research dataset, and a bench that judges other people's data and publishes none of its own
is not in a position to ask.

Nothing below was collected elsewhere. If a number in these tables is wrong, the record it came from
is wrong, and `dataset/build.py --check` will say so.

## What is in it

| file | one row per | columns |
|---|---|---|
| `stations.csv` | station in the last run | `id`, `station`, `status`, `detail` |
| `requirements.csv` | requirement | `id`, `deliverable`, `sha256`, `verdict`, `command` |
| `limits.csv` | admitted limit | `id`, `owner`, `statement` |

`DATASET.json` carries the commit the tables were built from, the run the stations came from, the
row count of each file and the sha256 of each file. The counts are checked against the rows, and
`requirements.csv` is checked against the files it binds: a published hash that no longer matches a
file on disk is refused, not annotated.

Statuses are the five words the bench uses — `PASS`, `FAIL`, `NOT_APPLICABLE`, `UNKNOWN`,
`BLOCKED`. There is no sixth word and no partial pass; a station that could not run says `BLOCKED`
and names why in `detail`.

## What this dataset cannot support

- It cannot support a claim about other people's benches. Every row describes this repository; nothing here is a measurement of anyone else's tool, and no row was collected from an outside source.
- It cannot support a claim of independent validation. One operator ran the stations, on one machine, on two platforms. The verdict column says `UNVERIFIED` for that reason, and a reader should read it as "this file is the deliverable and nobody else has checked it".
- It cannot support a trend or a benchmark score. The tables are one run, keyed to one commit; a second run on another commit is a different dataset, not a longer series.
- It cannot support a legal or audit conclusion. `limits.csv` is the list of things the bench already admits it does not have, and a row there is an admission, not a caveat to be traded away.
- It cannot support a citation that implies peer review. There is no DOI and no external anchor (`LIM-17`); citing this page cites a working record.

No outside party has used this dataset. When one does, `reuse.outside_receipts` in `DATASET.json`
stops being zero, and the card has to name where the receipt is; until then the sentence above
stays in this file and the checker refuses a card that drops it.

## How to read a row without being misled

`requirements.csv` publishes the sha256 of the file each requirement binds. That hash is a receipt
for *which bytes were reviewed*, not for *whether the review was right*. The `verdict` column is
`UNVERIFIED` unless a named person outside this repository has signed a review, and no row in this
repository has ever been `VERIFIED` — the checker refuses a `VERIFIED` row with no signature behind
it.

## Reproducing it

```
python dataset/build.py --render
python dataset/build.py --check
python dataset/build.py --selftest
```

`--render` rewrites the tables from `acceptance_report.json`, `requirements/requirements.json` and
`trust/registry.json`. `--check` re-reads the files on disk and refuses a table that no longer says
what the record says. `--selftest` breaks the dataset on purpose, twelve ways, and requires each
break to be caught by name.

Chinese page: [CARD.zh-CN.md](CARD.zh-CN.md).