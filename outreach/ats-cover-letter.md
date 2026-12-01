# Cover note for the two-page attachment

**Status: DRAFT — Not submitted.**
Submission record: No TIDA document number (this note is not an ITU contribution and has no
document number; if it is ever filed as one, the number and the filing date go here).
Recipient: a testing laboratory, **not yet named**. This file exists so that the envelope is
ready before the address is decided; nothing here has been sent.

## Proposed source

Open Review Bench (`SynomosAI/open-review-bench`), maintained by Steven Zhao. The bench is not
an organisation and does not speak for one.

## Contact

Reply on the repository issue tracker, or by the address this note was sent from. No other
channel is monitored.

## What is attached

`ats/delegation-suite.pdf`, two pages: four test purposes (`TP-DEL-01`…`TP-DEL-04`) for an
AI-to-AI delegation record, the verdict mapping, and an implementation statement about our own
record. It is built from `ats/purposes.json` by `python ats/build_pdf.py`, and
`python ats/build_pdf.py --check` fails if the committed PDF is not exactly what that script
produces.

## What we are asking

One hour, one record of yours. Run `python delegation/chain_check.py --file <your record>` and
tell us what the four findings say. If the answer is wrong, that is the useful answer; the
repository has a place to record it — `interop/worksheet.json`, one row per judgement, filed with
`python interop/file_worksheet.py`.

We are not asking for a review of the bench, an endorsement, or a place in a programme. One
record, four findings.

## What cannot be shown, and what is not claimed

- That this suite is adopted anywhere. No laboratory has seen it, and none has been asked before
  this note.
- That our four chains are field data. All subjects are invented; no deployment was observed.
- That a pass means a delegation is sound. It means four fields held on one record.
- That `TP-DEL-02` catches every widening. It compares strings, so `["rd"]` against `["read"]
  passes, wrongly.
- That we are a conformity assessment body. We hold no accreditation and no product.

## What the reader should not take from this

Citations to ITU-T, W3C or any laboratory in the repository are references, not endorsements, and
sit in `interop/upstream-tests.json` with a read date attached so that they can be checked and
contradicted. Nothing in this note implies that any of them has agreed with us.
