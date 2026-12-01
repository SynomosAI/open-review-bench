# What this bench claims, and what it does not

Most assurance schemes answer with a number. This bench answers with a missing field.

## 1. A level hides the phase that is short; a card does not

ITU-T X.1254 assesses assurance per phase — enrolment, credential management, entity
authentication — and derives the achieved level from the weakest phase. The derivation is
sound, and it is also lossy: once the number is written down, the question "which phase,
and what exactly is missing there" has to be asked again from the documents, and the answer
lives in a report a reader cannot re-run.

Here the answer *is* the finding. Every reply names one of nineteen fields and one of three
phases (`interop/phase-map.json`). A reader who wants to disagree points at one row.

The table in `interop-report.md` records where that is the same as the standard (`covered`),
where only the shape is the same (`analogous`), and where we simply do not do the thing
(`absent`). Three rows are `absent` and they stay in the report.

## 2. Nothing in the answer requires trusting us

W3C's VC Data Model requires a conforming verifier to produce errors on non-conforming input,
and it warns in clause 8.11 that the act of verifying can leak who is checking whom. Both
concerns point at the same thing: a verification infrastructure is a place where a party
learns something it did not have to learn.

Our probe has no model, no key, no network call and no identifier of the asker. The reply is
produced by a matcher anyone can re-run against the same two files and get the same four
shapes. Where a scheme asks a reader to trust the assessor, the cheapest answer is to remove
the assessor: the reader runs it.

That is a design choice, not a badge. It also means we cannot answer questions outside those
nineteen fields — and we say so, in the reply, with `HUMAN`.

## 3. The unit of interoperability is a gap, not a certificate

X.1254 clause 6.6 asks schemes to be mappable and results exchangeable; RFC 9943 makes
registration and replay the auditable part. In both cases, the thing that travels between
parties is a record of *what was asserted and what was checked*, together with enough
structure to replay it.

Twelve rows of `interop/conformance.json` are our attempt at the same object at a smaller
scale: a row per requirement, with a verdict a reader can contradict. `import_plan.py` lets
someone else bring their own checks in and get a classification — mapped, proposal,
unreadable — without their file being able to change ours.

What this produces is a place to argue about a mapping. That is the contribution we can
defend. It is not a claim that our mapping is right.

## 4. The claim, in one sentence

> A reader can take one sentence about an assurance case, get back the named field that is
> missing, and check that answer offline against two files, without trusting the party that
> wrote the files.

Everything else — the nineteen cards, the four shapes, the locks, the ten drills — exists to
make that sentence true and to keep it from quietly becoming false.

## Where each claim is testable, and where it is not

Each claim above is linked back to the artefacts that would fail if it were wrong. The link
lives in the data, not in this page: every card in `gap-cards/gap_cards.json` carries a `theory`
field whose value is one of `phase`, `no-trust`, `unit-of-interop`, or `none`, and the schema
(`schemas/gap_card.json`) refuses any other value. `gap-cards/gap_cards.md` prints that column,
so the mapping can be read and contradicted without reading this page.

- **§1 (a level hides the short phase)** — carried by the cards about stage declaration,
  stage evidence and stage trace: `git grep '"theory": "phase"' gap-cards/gap_cards.json`.
- **§2 (nothing requires trusting us)** — carried by the cards about who vouches — registry root,
  authority reference, verifier declaration, passport subject: `git grep '"theory": "no-trust"'`.
- **§3 (the unit of interoperability is a gap)** — carried by the scope cards, and by
  `interop/conformance.json`, which has its own twelve rows: `python interop/conformance.py`.

Eight of nineteen cards carry `none`. That is the honest state of the link, not an oversight:
those cards name a gap this page makes no claim about, and forcing them into the nearest section
would manufacture support the page does not have. The count is printed on `PANORAMA.md` and
computed from the cards, so it cannot drift upward without the cards changing.

## What is not claimed

- Not conformance to VC 2.0, DID Core, X.1254 or RFC 9943. We cite them; they have not seen us.
- Not a level, a grade, a pass, or an approval. There is no number in any reply.
- Not better than Adelard ASCE, OpenCert, NOR-STA, gsn2x, OpenEval, ReviewBench, Vals or
  MLPerf. `COMPETITORS.md` records where each of them does more than we do, stage by stage.
- Not independent. Every fixture, every expected value and every mapping row was written by
  the same hand, and until a third party runs one of them, that is all it is.
