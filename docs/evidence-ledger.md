# The evidence ledger: bytes under their own hash, and a deletion that leaves a mark

The supplementary plan (v1.1, task 3) asks for twelve things — the raw exhibit, its hash, its source, when
it was taken, the subject version, the rule version, the run, the judgement, review notes, authorisation,
invalidation and withdrawal. It also names three rules that decide whether the other nine mean anything:

- the raw bytes must be kept apart from the summary;
- a modified exhibit must be detectable;
- a deletion must leave an audit record, and missing evidence must never be read as passing.

## Two files, not one

```
ledger/blobs/<sha256>     the original bytes, filed under their own hash, never edited
ledger/evidence.jsonl     one line per event: taken, cited, retracted
```

If the index held the bytes, editing one index line would edit the evidence and nothing would notice. With
the bytes stored under their hash, an edit makes the file disagree with its own name, and `--verify` finds
it by recomputing every hash on disk.

```
python ledger/ledger.py --take FILE --source S --subject V --rule R --by W
python ledger/ledger.py --cite EV-0001 --in ORB-REPORT-0001
python ledger/ledger.py --retract EV-0001 --why W
python ledger/ledger.py --verify     # every blob, every citation, every orphan
python ledger/ledger.py --report     # writes tamper-report.{json,md}
python ledger/ledger.py --selftest   # 11 checks
```

## Lifecycle

1. **taken** — the file's sha256 is computed, the bytes are copied to `blobs/<hash>`, and one line records
   `source`, `subject_version`, `rule_version`, `at`, `by`, `bytes`, `original_name`. The hash is the file
   name; two files with the same bytes share one blob and are still two events.
2. **cited** — a report names the id. A citation is a separate line, so the same exhibit can be cited by
   many reports, and a report regenerated later keeps citing the same id rather than a copy.
3. **retracted** — the blob moves to `blobs/_retracted/<hash>`, and a line records `why`, `at`, `by`. The
   bytes are still there and still hashed: withdrawal is a statement, not a deletion.

Each event carries a `seq`. Two events routinely land in the same second, so timestamps cannot answer "was
this cited before or after it was withdrawn" — the sequence can.

## What `--verify` reports

- a blob whose bytes no longer hash to its file name — **TAMPERED**;
- a blob named by an event but absent from disk — **gone**, and therefore TAMPERED for the report;
- a citation of an id that was never taken;
- a citation added after its exhibit was retracted (by `seq`, not by clock);
- a blob on disk that no event mentions — an exhibit nobody recorded;
- a citation pointing at a hash the ledger does not hold.

`--report` folds these into one word: **INTACT**, **INCOMPLETE**, or **TAMPERED**, and lists what it does
not prove — that the bytes came from the named source, that the rule version was the right one, that
anyone outside has seen them.

## The first exhibit

`EV-0001` is `acceptance_report.json` from the run at `eec98bb`, 9,324 bytes,
`a3b30bc26da2a3b5…`, source "own run, single operator", rule version `uc30-record/1.1`. `ORB-REPORT-0001`
cites it. If someone edits that report after the fact, `--verify` says TAMPERED and the citation becomes a
problem — the report does not quietly keep passing.

## What this does not prove

- that the file was what the source says it was when it was taken: a hash proves nothing changed *after*
  filing;
- that the rule version named is the one that should have judged it;
- that a retraction was justified — only that it was recorded;
- that anyone outside has seen any of it. The evidence is E2, and the ledger does not raise it.