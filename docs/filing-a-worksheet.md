# Filing a worksheet

`interop/worksheet.json` is twelve rows. Each row takes one requirement from ITU-T X.1254,
W3C VC 2.0, W3C DID Core or IETF RFC 9943, states our verdict, and leaves a box for yours.

This is the only part of this repository that asks an outsider to write something down, so
it is worth saying exactly what happens to it.

## What you do

1. Open `interop/worksheet.json`. Read `interop-report.md` first — the row ids are the same.
2. On each row, set `your_verdict` to `covered`, `analogous`, `absent` or `no view`.
   `no view` means "I read it and I am not judging it", and it is counted separately.
3. If you disagree with our verdict, put what you are looking at in `your_note` and a URL or
   file in `your_evidence`. A disagreement with no note is still filed, but it is filed as
   a bare disagreement.
4. Fill `filer.name` (a name, or the literal `anonymous`) and `filer.date` (YYYY-MM-DD).
5. Run:

```
python interop/file_worksheet.py --file interop/worksheet.json --dry-run
python interop/file_worksheet.py --file interop/worksheet.json
```

Then send a pull request adding the line to `interop/filed.jsonl`.

## What is refused

- A sheet with no row filled. An empty form is not a submission.
- A verdict outside the four words.
- A missing row, or a row id that is not in the table.
- A filer block with no name and no `anonymous`, or no date.
- A file over 1 MiB, or something that is not JSON.
- The same bytes twice: the sha256 is the identity, so a resubmission is one line.

## What the line says, and what it does not

Each line carries the digest, the declared filer name and affiliation, the date, how many
rows were filled, how many were `no view`, and each disagreement as `ROW: you X / we Y`.

It says: **this content was submitted to this repository, with this digest, on this date.**
It does not say: that the filer exists, that they are independent of this project, that any
filed verdict is right, or that anyone here read it. The filer name is what the filer wrote
about themselves — it is not verified, and we have no way to verify it.

Filing is not reviewing. A bench that counted a submission as a review would have rebuilt
exactly the thing it was made to avoid.

## Status

`interop/filed.jsonl` is empty. Zero filings, zero outside verdicts. Every expected value in
this repository was written by the same hand; the first line in that file is the first thing
here that a stranger wrote, and until it exists the honest description of this project is
"our own record, not a reviewed one".
