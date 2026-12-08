# Compliance mappings

The roadmap has carried `local compliance mappings citing basis and version` as **not yet** since the
first round, with the reason beside it: *no mapping exists to cite; `local/` carries a citation field,
not a mapping*. That distinction is the whole design.

A citation on a rule says where the rule came from. A mapping says **which clause of somebody else's
instrument a rule of ours answers, at which version of that instrument somebody read it** — and the
gap between those two sentences is where compliance claims get made that nobody can check.

`compliance/` closes the gap in the only direction this bench can defend: it maps, and refuses to
conclude.

## Three things make a mapping checkable

- **The instrument is pinned, arithmetically.** A mapping carries the clause it read, verbatim, and
  the sha256 of exactly those bytes. The checker recomputes the digest; a pin that is not the digest
  of the quote is refused, because that is a claim about a document nobody read.
- **The rule exists.** Every `control` is an id in `local/core.json` — a rule this repository can
  answer about itself right now. A mapping to a control that does not exist will look complete for as
  long as nobody opens it.
- **The words are limited.** A mapping may say `answers`, `partly answers` or `does not answer`. It
  may not say comply, conform, certify, satisfy or meet. Those are legal conclusions; this bench is
  not a lawyer, and a table that can print them will eventually be quoted as if it were one.

## What is actually in the table

One row, and the page says so. It maps Article 12(1) of Regulation (EU) 2024/1689 to
`core.report.signed`, and answers **partly** — a signed acceptance report is a record of an event, but
the Article is about recording over the lifetime of a system, and this bench records a run.

A table that fills itself is the failure this file is written against, so one honest row is the whole
current state.

## Running it

```
python compliance/compliance.py --check      every mapping, against the tree
python compliance/compliance.py --render     writes compliance/MAPPINGS.md from the data
python compliance/compliance.py --selftest   13 cases, each one a rule broken on purpose
```

Station 59 writes bad mappings to disk — no version, a pin that is not the quote's digest, a mapping
to a rule that does not exist, a row that says we comply, a basis that says "satisfies", no basis, no
clause, no day, and the same clause mapped twice — and requires each refusal to name what broke. Two
correct rows go in as controls: an `answers` row and a `does not answer` row, because a checker that
refuses everything passes the other thirteen and is useless.

## What this does not say

It cannot say the clause means what the mapping says it means. That is a reading, done by a person,
and the only record of it is the `basis` line — which is checked for being present and for not using
the forbidden words, not for being right.

It cannot say the instrument has not moved since. The pin names the bytes that were read, not that
they are current; a mapping whose text has been amended will still pass, and the row will be wrong in
the way that costs the most: quietly.

It cannot say a gap is closed. `does not answer` is a row too. The honest table is the one with gaps
printed on it, and this one has one row and admits it is nearly empty.