# Redaction, and what makes one a record

Rendered by `python redaction/redaction.py --render`. Nothing on this page is counted by hand.

**0 record(s); 2 file(s) that may never be redacted; 4 field(s) that must be kept.**

## What a redaction has to be

A redacted file and a record that names it. The record carries the hash of the bytes that are here now, the hash of each span that went, and the strings that must no longer appear. Anything else is an absence with a story attached.

No record. Nothing in this tree has been redacted, or nothing has yet been written down. Both readings are the same file, which is the point of the record.

## What may never be redacted

- `reports/ORB-REPORT-0001.json`
- `reports/ORB-REPORT-0001.json.sig`

## What every record must keep

- `verdict`
- `stations`
- `commit`
- `reason`

## What this page cannot say

It cannot tell whether the removed span was the right thing to remove, or whether the markers a person listed are the only places the value appeared. A record proves that a redaction was *declared* and that the declaration still matches the tree. Proving that the declaration is complete needs the original, and the original is the one thing this tree is not allowed to keep.
