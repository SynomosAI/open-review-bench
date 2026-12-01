# A test-suite structure a laboratory could adopt, written by a party that is not one

**English** · [中文](ats.zh-CN.md)

This is the thing we said we would write: the four delegation invariants turned into the shape a
conformance laboratory already works in — test purposes, a precondition, a selection rule, a
verdict vocabulary, and an implementation conformance statement. **Two-page attachment**:
[`delegation-suite.pdf`](delegation-suite.pdf), built from `ats/purposes.json` by
`ats/build_pdf.py` (no font embedded, no dependency, fixed dates, so `--check` can prove the
committed PDF is exactly what the script builds). It is **not** an abstract test
suite in TTCN-3 (ITU-T X.292), and no laboratory has reviewed or adopted it. What it is is a
document a laboratory can pick up without rewriting our intentions from scratch.

## 1. Suite structure

| item | content | where |
|---|---|---|
| claim under test | four fields of a delegation record, checked offline | `ats/purposes.json` |
| test purposes | TP-DEL-01 … TP-DEL-04, one per invariant | `ats/purposes.json` |
| verdicts | `pass` / `fail` / `inconclusive` | §3 below |
| test data | four recorded chains, one clean and three defect-bearing | `delegation/chains.json` |
| implementation statement | proforma for the party submitting a record | `ats/pics.md` |
| decision procedure | one command, offline, no key | `python delegation/chain_check.py --file <record>` |

## 2. Test purposes

| id | title | selection | fails when |
|---|---|---|---|
| TP-DEL-01 | every hop declares its delegator | all hops | a hop's `delegator` is absent or empty |
| TP-DEL-02 | scope never widens along the chain | every hop after the first | a hop's scope contains an element absent from its predecessor's |
| TP-DEL-03 | each hop's authority resolves inside the record | first hop (external reference required) and all later hops | a later hop's `authority` matches no earlier hop id, or the first hop's authority carries no `urn:`/`did:`/`org:`/`ext:` prefix |
| TP-DEL-04 | each hop says which hop it follows | every hop after the first | `follows` does not equal the id of the hop immediately before |

TP-DEL-02 compares strings, not meanings: `["read"]` is a subset of `["read","pay"]` because the
elements match, not because anyone compared what they mean. A laboratory adopting this suite
should treat that as a known limitation of TP-DEL-02, not as a property of the suite. It is also
where we are furthest behind: `draft-prakash-aip` specifies this walk across tools, budget, domains
and time with a depth bound and named failures, which is more than this suite does — the comparison
is in `COMPETITORS.md` rather than left for a reader to discover.

## 3. Verdicts

The command's exit code is already the verdict, and the three values must not be collapsed:

| exit | verdict | meaning |
|---|---|---|
| 0 | `pass` | no finding on the selected purposes |
| 2 | `fail` | at least one finding; the failing purpose's name is printed |
| 3 | `inconclusive` | the file cannot be read as a chain, so no verdict is given |

A laboratory that maps exit 3 onto "fail" would report a missing record as a defective
delegation. That is the one mapping this page asks it not to make.

## 4. Test data, and the evidence the suite rests on

Four chains are recorded, and each states what the record forces us to find:
`two-hop-clean` (no finding), `three-hop-widened` (`scope_widens` at h2),
`missing-delegator` (`delegator_not_declared` at h2), `dangling-authority`
(`authority_not_resolvable` at h2). `chain_check.py --check` recomputes those expectations and
fails if the record and the checker disagree, so the suite's own expectations cannot drift.

None of the four chains describes a real deployment. Organisations, agents and clauses are
invented, and the file says so. A laboratory bringing its own record does not need ours; it needs
the shape, which is documented in `docs/delegation.md`.

## 5. What a laboratory would still have to supply

- **Its own records.** Ours are illustrations; a suite validated only on invented data validates
  nothing about the field.
- **Its accreditation and independence.** This document does not make us a body and does not
  substitute for ISO/IEC 17025 scope.
- **The mapping to a Recommendation.** Our seven invariants are not in X.1254, VC 2.0 or DID Core
  as testable clauses; `interop/conformance.json` records that as three `absent` rows rather than
  claiming a clause we do not have.
- **A decision about TP-DEL-02's string comparison.** Either accept it as a narrow check or ask
  for a semantic subset rule, which no one has defined for these scopes.

## 6. What this document is not

- Not a TTCN-3 ATS (X.292), not a PICS in the X.296 sense — `ats/pics.md` is a proforma we wrote
  about *our own* record, not a statement about a product.
- Not adopted, reviewed or endorsed by ITU-T, W3C or any laboratory. Saying "a laboratory could
  adopt it" is a statement about the document's shape, not about anyone's intention.
- Not a conformance verdict about any delegation. A `pass` means four fields held on one record.
