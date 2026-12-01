# Filing: how someone outside this repository says they checked something

`interop/filed.jsonl` is a plain file, one JSON object per line. There is no form, no account and
no key. You open a pull request that adds a line, and a maintainer merges it if the line is
well formed. That is the whole process.

**Today the file is empty.** No person outside this repository has filed anything. The checker
prints that in those words rather than printing a reassuring zero, because a channel that is ready
is not a channel that has been used.

## What a filing is

A filing is one person's report: *I looked at this thing you publish, here is what I ran, here is
what it printed, and here is what I think you should change.* It is not a score, not an approval,
and not an endorsement of this bench.

## What a filing is not

- not a verdict on the thing being checked — the maintainers decide whether to change anything;
- not evidence that this bench was evaluated by a disinterested party, even when the filer declares
  no relationship. The `relationship` field is **self-declared**. We count `none` separately and we
  never describe a count as independent verification;
- not a place to ask for a feature. Feature requests go in an issue; a filing without evidence is
  closed with a link to this page.

## What a line looks like

Run `python interop/filed.py --template` and fill it in. Ten fields, all required:

| field | what goes there |
|---|---|
| `id` | `F-0001`, `F-0002`, ... — one per line, never reused |
| `filed_at` | the date you ran it, `YYYY-MM-DD` |
| `filed_by` | a handle. **Not** an email address, not a legal name |
| `relationship` | `none` / `contributor` / `reader` / `declined` — self-declared, see above |
| `asset_kind` | `upstream` (a row of `interop/upstream-tests.json`, named `U-01`…`U-09`), `card` (`GAP-01`…`GAP-19`), `conformance` (a key of `interop/conformance.json`), `suite` (`TP-DEL-01`…`TP-DEL-04`) |
| `asset_id` | one of those identifiers. An identifier we do not publish is rejected |
| `claim` | `confirmed` / `contradicted` / `partial` / `inconclusive` — about *your run*, not about us |
| `evidence_url` | `https://` — a link a reader can follow. Local files and screenshots pasted into the thread do not count |
| `evidence_note` | what the evidence shows, at least twelve characters. "see link" is rejected |
| `note` | what you want changed. The words *certified*, *endorsed*, *approved*, *first ever* are rejected |

## What the checker does, and does not do

`python interop/filed.py --check` validates every line: identifiers exist in this repository, the
evidence link is `https://`, ids are unique, and the note does not use a word this bench does not
use. Exit code 0 means well formed, 2 means at least one line is not, 3 is reserved for a file that
is not JSON lines at all.

It does not check whether you actually ran anything. **No checker can.** A filing is a claim by a
person, and the repository can only keep it in a shape that makes the claim checkable by the next
reader.

`python interop/filed.py --selftest` runs seven checks, six of which are lines that must be
rejected. If one of those starts passing, the channel has stopped discriminating.

## What would change if filings arrived

The honest answer is: our counts would stop being ours alone. The number that matters is not
`21` (our acceptance stations, which we run) but `0` — filings by people with no connection,
which we cannot produce. We cannot make that number move by working harder on this repository.
