# Redaction

The roadmap has carried `redacted evidence` as **not yet** since the first round, and the reason
beside it is the sharpest sentence on that page: *there is no redaction tool; deleting a line changes
the hash the report was signed over*. Read it twice, because it is not a complaint about tooling. It
says that every way this bench could redact something today produces evidence that is either gone or
unsigned, and both of those look exactly like a file.

So `redaction/` does not redact. It says what a redaction has to be before the tree will believe one,
and refuses everything else.

## A redaction is a pair

The redacted file, and a record that names it. The record carries four things that make it checkable
without the original:

- the sha256 of the bytes that are here now, so a record cannot describe a tree nobody has;
- one entry per removed span — what it was, and the sha256 of the span itself, so a holder of the
  original can check that the claim is about the bytes it says it is about;
- the literal strings that must no longer appear, because a hash proves a span existed, never that
  it is gone;
- what was kept, and the signature that is now over the redacted bytes.

A redacted file with no record is an absence. A record whose hash does not match the file is a claim
about a tree that no longer exists. A record that leaves the old signature in place is signed over
bytes that are gone — which is the exact failure the roadmap row names.

## The floor holds

Four things may not be redacted, because redacting them is withdrawal wearing a redaction's name: the
verdict, the station counts, the commit the run is bound to, and the reason a station gave. A record
whose `kept` list drops any of them is refused, and the refusal names the field. **A person may
remove who; not what was decided.**

Two files are refused outright: the report body and its signature. A report is not redacted, it is
superseded — that path already exists, in `deletion/` (retraction) and in `reports/lifecycle.jsonl`
(republish). Redacting the report would be a third word for the same operation, and the tree has two
too many already.

## Running it

```
python redaction/redaction.py --check      every record, against this tree
python redaction/redaction.py --render     writes redaction/REDACTION.md from the data
python redaction/redaction.py --selftest   12 cases, each one a rule broken on purpose
```

Station 58 in the acceptance battery runs those cases, then writes bad records to disk and hands them
to the checker — a marker still present in the file, a hash that matches nothing, a record still
signed over the old bytes, a `kept` list missing the reason, a citation to a document that is not in
the tree, a process named as the person, and a record that redacts the report itself. One correct
record goes in too, because a checker that refuses everything passes the rest and is useless.

## What this does not say

It cannot tell whether the span a person removed was the right thing to remove. It cannot prove the
markers are the only places the value appeared — proving that needs the original, and the original is
the one thing this tree must not keep. It says nothing about a redaction performed before the record
existed: a tree that redacted in the past and wrote nothing down will pass, because the checker reads
records and absence, not history.

What it does say is narrower and true: no file in this tree can be presented as redacted unless the
redaction was declared, the declaration still matches the bytes on disk, and what was decided
survived the cut.