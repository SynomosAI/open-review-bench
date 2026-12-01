# What ITU-T and W3C actually publish as tests, and what this bench can do with it

Read on 2026-12-01. Seven assets, each with the requirement to run it and what we can do with it.
The machine-readable version is `interop/upstream-tests.json`; `schema_check.py` refuses a row
that has no URL, no read date and no verdict, so the list cannot grow by assertion.

## The short answer

We cannot host their tests and we cannot be judged by them, with one exception and one partial:
we can supply **one column** of the ITU-T X.296 implementation conformance statement, and we can
supply **one input** to the FG-TIDA working groups. Everything else is "neither", and every
"neither" is a statement about us, not about them.

## The three kinds of test, and why the gate is not ours

1. **W3C suites gate a live service.** The VC Data Model 2.0 suite (results in
   `vc-test-suite-implementations`) drives an issuer and verifier over the VC-API and, in the
   suite's own words, checks HTTP response codes. The manifest that registers an implementation
   is a list of endpoints. A DID suite needs a running resolver; a Data Integrity suite needs an
   implementation that signs. We have no service, no method, no production key.
2. **ITU-T conformity testing gates a laboratory and a product.** The X.290–X.296 series defines
   the method (abstract test suite, implementation conformance statement, test realisation,
   requirements on laboratories and clients). The C&I Programme's Pillar 1 recognises testing
   laboratories accredited to ISO/IEC 17025 by an ILAC MRA signatory, with the Recommendation in
   scope, and lists products in the Product Conformity Database on that basis. We are not an
   accredited laboratory and have no product; writing more checks does not change that.
3. **FG-TIDA gates a document.** Outputs arrive as contributions through the DataTracker with a
   document number. There is no test harness to join, and the number is issued by the group, not
   by us.

## Where we do have a column

- **X.296 implementation conformance statement.** It asks an implementation to declare what it
  supports. A declaration that leaves a field out is exactly what a gap card names. We can read a
  declaration and return the name of the field it does not cover; we cannot assess the product.
- **FG-TIDA gap analysis.** The nineteen cards are a reading of one use case's field list, and
  `interop/conformance.json` is our own twelve-row mapping. Both are things a working group can
  contradict. Neither replaces its process.

## What would have to be true before we could say "we take on their tests"

| their test | what we would need | do we have it |
|---|---|---|
| VC 2.0 suite | a deployed issuer and verifier speaking VC-API, keys, a manifest entry | no |
| DID suite | a DID method and a running resolver | no |
| Data Integrity suite | an implementation that produces and verifies proofs | no |
| ITU conformity assessment | ISO/IEC 17025 accreditation by an ILAC MRA signatory, ITU recognition | no |
| PCDB listing | a tested or certified product | no |
| FG-TIDA contribution | a filed document with a number | partial: filed by another party, number not recorded here |

The last row is the only one where the missing piece is information rather than an institution.

## What this page does not claim

- Not that their tests are weaker than ours. They test things we cannot test: live services,
  proofs, products, laboratories.
- Not that our column substitutes for theirs. A named missing field is not a conformance verdict,
  and no working group has said it wants this column.
- Not that the seven rows are exhaustive. They are what we read on 2026-12-01; a suite we did not
  find is simply absent from the list, and the list says so instead of implying completeness.
