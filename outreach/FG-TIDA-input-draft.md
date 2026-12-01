# Input document draft — assessment criteria for agentic trust

**Status: DRAFT.** This file is the repository's working copy, not the document registered
with the group. If the two differ, the registered document is the one that counts and this
copy is wrong.

| | |
|---|---|
| Submission record | No TIDA document number — this repository does not hold the number of the document filed through the FG-TIDA DataTracker. Put the number here before quoting this text anywhere else. |
| Proposed source | LGD-Eval (supporter; no member state, no sector member, no administration) |
| Contact | a single contact address, to be filled at submission (clause 6 of the ToR asks for one) |
| Targets | FG-TIDA work item 5, *security criteria and benchmarks for the continuous assessment of AI agents*; feeds work item 3, *trust frameworks and lifecycle (assurance) models* |
| Working language | English |
| Version | draft 0, 2026-12-01 |
| Companion artifact | public repository `SynomosAI/open-review-bench`, MIT-style open licence, no key required to run |

## 1. What this input asks the group to consider

Not a framework proposal. Three instruments, each small enough to be adopted, copied
or rejected on its own:

1. **A phase-partitioned gap ledger.** Nineteen named fields, each assigned to one of the
   three phases ITU-T X.1254 clause 8 already uses — enrolment, credential management, entity
   authentication. The ledger does not compute a level; it records which field is missing, in
   which phase, and who could close it. Rationale in §2.
2. **A benchmark harness with no model in it.** One English sentence in, one of four fixed
   shapes out: this lands on a gap we already admit / we hold records for this / nothing matched,
   a person has to look / I read nothing. Deterministic, offline, recomputable by any party
   against two files. Rationale in §3.
3. **A mapping worksheet that outsiders can fill and dispute.** Twelve rows, each taking one
   requirement from a published text (X.1254, W3C VC 2.0, DID Core, IETF RFC 9943) with a
   verdict — covered / analogous / absent — and a box for a reader's own verdict. Rationale in §4.

## 2. Why a ledger instead of a level

X.1254 derives the achieved level from the weakest phase. That derivation is sound and it is
lossy: once a number is written down, the question *which phase, and what exactly is missing*
has to be re-derived from documents, and the answer lives in a report the reader cannot re-run.

For continuous assessment of agents this matters more, not less: the thing being assessed
changes between assessments, so a number from last month is a statement about a different
object. A ledger keeps the finding and its phase, and a reader can disagree with one row.

What this does **not** do: it produces no comparable score, no ranking, and no certificate.
A group that wants a comparable number will not get one from this instrument, and should say so
in whatever it adopts.

## 3. Why a harness without a model

Two properties a benchmark for continuous assessment needs, and one it does not:

- **Recomputable by the reviewer.** The reviewer runs the check, not the author's screenshot.
  In the companion repository every expected value ships with the command that produces it;
  a mismatch is a finding against us, not against the reviewer.
- **No dependency on a party's availability.** No model endpoint, no key, no network. A
  criterion that requires a live model cannot be replayed after the model is retired, which is
  exactly when a trust claim is most likely to be examined.
- **Not required:** coverage of every question. The instrument answers inside nineteen fields
  and returns "a person has to look" outside them. A benchmark that answers everything is
  answering by guessing.

Cheap falsification is the point. Each of the nineteen fields carries a twin pair — one
sentence that must land on it, one lookalike that must not — written before the matcher was
adjusted, so that a failure is a finding rather than a rewrite of the test.

## 4. Why a worksheet and not a mapping claim

X.1254 clause 6.6 asks schemes to be mappable and results exchangeable. A mapping claim made
by one party about its own artifact is not evidence; a mapping table with a box for the reader's
verdict is at least a place where disagreement can be recorded, attributed and kept.

The worksheet is filed, not adjudicated: a filing records that a named or anonymous party
submitted these words with this digest on this date. It records nothing about whether they are
right, whether they exist, or whether they are independent. That restraint is deliberate —
a bench that counted a submission as a review would rebuild the thing it was made to avoid.

## 5. What can be shown today, and what cannot

Every figure below comes from one command in the companion repository. A delegate who wants to
dispute a figure should run it and say what differed.

| claim | command | reading on 2026-12-01 |
|---|---|---|
| the whole bench passes its own stations | `python acceptance.py` | 18 of 18 |
| each card survives a lookalike | `python twin_check.py` | 19 of 19 |
| ten tamper, delete and injection drills | `python security_check.py` | 10 of 10 |
| a fixed list of financial statements | `python finance_probe.py` | 12 of 14 as expected |
| format schemas and two content locks | `python schema_check.py`, `python locks.py --verify` | 0 problems each |
| the mapping table and the worksheet | `python interop/conformance.py` | 12 rows: 3 covered, 6 analogous, 3 absent |

Cannot be shown, and is therefore not claimed:

- **No third party has reviewed anything here.** Zero outside filings; every expected value was
  written by the same hand that wrote the matcher. Zero is the honest figure.
- **The holder's real signing key does not exist yet**, so every signature in the repository is
  a demonstration key, labelled as such in the artifact.
- **No assurance level, no conformance to any specification cited.** The mapping table marks
  three rows `absent` and does not paper over them.
- **No priority claim.** We are not aware of an earlier public instrument combining a
  phase-partitioned gap ledger, a model-free four-shape matcher and an outsider-fillable
  mapping worksheet. We have not verified that independently, and this input document does not
  rest on it.

## 6. Three questions to the group

1. Is a phase-partitioned ledger, with no derived level, acceptable as an input to work item 5,
   or does the group need a comparable scale even at the cost of hiding the short phase?
2. For continuous assessment, should a criterion be required to remain replayable after the
   model under test is withdrawn? If yes, that rules out criteria that call a live model.
3. Who is entitled to file a verdict on another party's criteria — any registered expert, or
   only those the group names? The worksheet's filing rules are written for the first answer.

## 7. References

| id | text |
|---|---|
| X.1254 | ITU-T X.1254 (2020), *Entity authentication assurance framework*, clauses 6.6, 6.7, 8, 10 |
| A.7 | ITU-T A.7, focus group working procedures (no duplication of study group work) |
| VC 2.0 | W3C Verifiable Credentials Data Model 2.0 (Recommendation, 2025), clauses 1.3, 4.9, 7.1, 8.11 |
| DID Core | W3C Decentralized Identifiers v1.0 (Recommendation), clauses 5.4, 7.1, 7.2 |
| RFC 9943 | IETF RFC 9943, *An Architecture for Trustworthy and Transparent Digital Supply Chains* (2026) |
| bench | `https://github.com/SynomosAI/open-review-bench` — fixtures, matcher, checks, mapping table |

Citations are references, not endorsements. None of the bodies above has seen this repository.

## 8. Licence and reuse

Text: CC BY 4.0. Code: MIT. A delegate or another SDO may copy the three instruments into its
own text without asking. Attribution to this draft is enough; we ask for no co-authorship and
claim no ownership of any text the group writes.
