# Thirteen stages, four device classes, three supplier tiers and one closure flow

This is the first increment towards a lifecycle, and the page is written to be read
before the numbers: 13 stages are named, each with an obligation and evidence kinds,
and three supplier tiers with 10 checks. 113 fixtures judge to 32 pass, 28 fail and 53
cannot-determine. The reason codes are 49, all of them reachable by a fixture.

One hole closed this round: a stage's evidence date used to be checked for emptiness only, so `"at": "not-a-date"` was a string and passed. A day no calendar can produce is now the same defect as no day at all -- `L06`, undated evidence -- and `"2026-02-31"` is refused for the same reason. Blank stays allowed there: three fixtures say "undated" by leaving the field empty and are refused at the point of use, which is a judgement about the record, not about the spelling of a date.

And the same three-part question asked of evidence: an evidence item is what it is, what it points at, and when. Kind was the part nobody required, so an item with no kind counted toward no requirement and was discarded without a word. It is now `L13`, evidence-kind-absent -- unless it was the only evidence of a required kind, in which case the earlier `L05` fires first, because then the record has no evidence at all rather than one bad item.

And the reference itself. Nothing here can open `doc/c10ii-0` -- there is no document store in this repository, so "resolves nowhere" is not a test anyone can run. What was still true is that the only question asked of a reference was whether it was empty, so forty x's sat in a record as a reference. It is now `L14`, evidence-ref-malformed: the string must name one of the namespaces this set uses (`doc`, `cert`, `audit`, `capa`, `flow`, `cn`, `verify`, `process`), a slash, and a term. That is a weaker claim than resolution and it is stated as such: it says the string is shaped like a reference, not that the reference exists.

The same rule, applied where it had not been: the four closure steps and the supplier's qualification, audit, change notice, process record, flow-down, chain and verification references were all accepted on "not empty" alone. They are now `F14`, step-ref-malformed, and `S23`, ref-malformed -- a new code rather than a reuse, because "the step has no reference" and "the step's reference is not a reference" are different sentences. That closes the reference family: 56 silent reference cases became 0, and the page says so instead of leaving the number to drift. A report's closure reference is not in this family: it names a record in this set and is resolved by `R02`, not by shape.
Before the discount, one hole closed this round: a closure step is a reference, a date and a party, and the party was optional. Blank the party who verified effectiveness and the self-verification check had nothing to compare, so a rule was defeated by saying less. A step that names nobody is now `F13`, step-unattributed -- not `F05`, because the step is there, only anonymous.

 And once more, in the same family: the closure compares its intended use with the one the vigilance record names, and comparing two blanks finds them equal. Both blanked, the check passed. `F11` now covers absent as well as different, which is what `R05` already did on the report side -- the same fact, decided the same way in both places.

A third one, found by looking for the shape instead of waiting for it: the stage judge compares owner with approver to catch self-approval, and a blank owner is not equal to a named approver, so it passed. Blank owner is now `L12`, owner-absent. Because the same shape had now appeared three times, it is no longer hunted one at a time: `--guards` reads the judge's source, finds every comparison between two values read out of a record, and refuses any that has no stated reason next to it. There are twelve, in two shapes: three compare two record values with each other, and nine compare one record value with a named literal, where a blank lands in whichever branch it lands in. Each has a reason; the list cannot grow in silence.

One number to discount every `pass` by: `--nested` changes values inside list and object fields, one sub-field at a time, and 40 of 5,208 such changes still come back pass -- a flow-down naming a supplier in no chain, a step performed by nobody. The judge types those sub-fields and then stops looking. The count is printed by the tool so it cannot drift unremarked, and in three parts: `open=none`, `declared=by=34@E6`, `by_design=supplier=6`. The six are not a hole: a tier-2 flow-down may name a party this record set holds no record for, because you flow requirements down to parties you do not audit -- fixture `S7-tier2-flowdown` pins that as a pass, while the upward `chain` rule is the opposite on purpose. The thirty-four are a name that is present and cannot be shown to be true: checking it needs a personnel roster, an input from outside this repository. That is declared in `uc30/SCOPE.md` as exclusion `E6`, and the diagnostic prints the marker so the claim can be traced; `acceptance.py` refuses the receipt if `E6` is not in that file. Every unit of the discount now has a source, and `open=none` says nothing is hiding in the total.

Two families are closed and the page no longer carries their numbers: `ref` (150 to 56 to 0, across three judges) and `kind` (108 to 78 to 0). A name is now a kind only if the stage document declares it -- `L15`, evidence-kind-unknown, and `S24` for qualifications. Before this, any string was a kind: an item could say its kind was forty x's, match no requirement, and leave the record passing, because nothing compared an unrecognised name to anything. The declared list holds two spellings of the same certificate (`iso-13485-cert`, `iso-13485-certificate`) because the fixtures use both; that duplication is named in the stage document rather than smoothed away, since a vocabulary that quietly accepts synonyms cannot check anything.

`--kinds` is the diagnostic that made this the next step rather than a guess: it blanks one item's kind at a time and splits the result into guarded (a rule refuses the record), shadowed (another item still carries a required kind, so nothing depended on this one) and unguarded (a record passes with the requirement unmet -- the shape of the old defect). That third class came out zero before this round's rule and is asserted zero after it, so the claim is a reading rather than a hope.

Those labels are not free text. `uc30/SCOPE.md` carries a marker for every exclusion and for every pass that is the design, and `python uc30/lifecycle/scope_check.py --check` holds the two lists together in both directions: a label a receipt prints must exist in the statement, a marker declared with a claim must be printed by something, and a marker left unmeasured must say why in the same line. A label with nothing behind it and a statement with nothing citing it are the same drift seen from two sides, so one check refuses both.

## What the class adds

A class adds evidence, it does not add stages: whatever the stage asks for, the class asks for
one or two more pieces, because the obligation is heavier.

| device class | evidence the class adds on top of the stage's |
|---|---|
| `IIa` | none |
| `IIb` | `classification-rationale` |
| `III` | `classification-rationale`, `notified-body-opinion` |
| `IVD` | `analytical-performance-report`, `classification-rationale` |

The mapping is a working list written for the fixtures, not a transcription of any regulator's
classification rules. A class this module does not know is refused (`L11`), not defaulted.

## What it asks a record to hold

| stage | obligation | what the stage asks for | evidence the record must carry | basis named |
|---|---|---|---|---|
| `design-input` | D1 | what the device is for, and what it must do, stated before it is built | `intended-use-statement`, `design-input-list` | MDR Annex II 1.1 |
| `risk-management` | R1 | each identified hazard has a control and a residual-risk decision | `hazard-log`, `risk-control-record` | ISO 14971 clause 4-7 |
| `verification-validation` | V1 | the requirements were verified against outputs, and validated against the intended use | `verification-report`, `validation-report` | IEC 62304 clause 5.5-5.7 |
| `clinical-evaluation` | C1 | clinical evidence supports the intended use, or its absence is justified | `clinical-evaluation-report`, `literature-review` | MDR Annex XIV Part A |
| `manufacturing-transfer` | M1 | the process that makes the device is specified, and the transfer to it is recorded | `process-specification`, `transfer-record` | ISO 13485 clause 7.5.1 |
| `labelling-udi` | U1 | the label and the unique device identifier match what was registered | `label-proof`, `udi-record` | MDR Article 27 |
| `post-market-surveillance` | P1 | events after release are collected, and the plan for collecting them is current | `pms-plan`, `event-log` | MDR Article 83-86 |
| `change-control` | X1 | a change to the device or its process was assessed before it took effect | `change-request`, `impact-assessment` | ISO 13485 clause 7.3.9 |
| `vigilance` | G1 | a serious incident was reported within the time the regulator allows | `incident-report`, `trend-report` | MDR Article 87 |
| `software-update` | O1 | a software change was assessed for its effect on the device before release | `change-impact-analysis`, `regression-report` | IEC 62304 clause 6.2 |
| `periodic-re-evaluation` | E1 | the clinical evaluation was re-examined against what post-market data showed | `ce-update`, `pms-feed` | MDR Article 61(11) and Annex XIV |
| `packaging-sterility` | K1 | the sterile barrier was validated for the shelf life that is claimed | `sterility-validation`, `shelf-life-study` | MDR Annex I 11.5 / ISO 11607 |
| `distribution-traceability` | T1 | each unit can be traced from release to the party that received it | `distribution-record`, `udi-carrier-proof` | MDR Article 25 and Article 27 |

The basis column names where the obligation comes from. Naming a document is not implementing
it: no regulator's text is reproduced here, and no record judged by this module is a submission.

## The supplier tiers

A supplier record carries the supplier, its tier, qualification evidence with a validity date,
an audit with a validity date, whether the part is critical, a change notice where it is,
whether a process was outsourced and what was passed down to the tier below. A tier-3 record
also names the chain above it, and every link must resolve to a supplier inside this record
set: that is chain resolution inside one set, not propagation across sets.

| check | what it refuses |
|---|---|
| tier | a record that does not say which tier the supplier sits at |
| qualification | evidence with no reference, no kind, or no validity date |
| audit | an audit whose validity ended before 2026-12-03 |
| change notice | a critical component that moved with no notice |
| flow-down | a tier-2 record with no list of what was passed down |
| outsourced process | a process marked outsourced with no process record naming it |
| flow-down entry | an entry that names neither the supplier below nor a reference |
| chain | a tier-3 record that names nothing about the tiers above it |
| chain link | a link naming a supplier this record set does not contain, or itself |
| tier-3 controls | an outsourced process at tier 3 with no reference to how the tier below was controlled |

## Closing a field safety corrective action

A corrective action is judged as a flow, not a stage: four dated steps in an order a person
could have run, a closure date that does not precede the effectiveness check, and effectiveness
verified by somebody other than the party that acted.

| step | what the record must show |
|---|---|
| `containment` | the affected stock is stopped where it is, with a date |
| `root-cause` | why it happened, with a date |
| `action` | what was changed, by whom, with a date |
| `effectiveness` | somebody checked that the change worked, with a date |

The four names and their order are this module's working shape, not a transcription of any
regulator's CAPA form. `F06` fires when the dates could not have happened in that order;
`F07` when the verifier is the actor; `F08` when the closure is dated before the check.
The record must also name the vigilance record that opened it: `F09` when it names none,
`F10` when the name does not resolve to a vigilance record in this set, and `F11` when the
closure and the vigilance record are about different intended uses. That is a resolution
inside one set, like the supplier chain, not a link across sets.

## Reporting a serious incident

The third record in the chain is the report to the competent authority. It must name the closure it belongs to (`R01`, `R02`), carry a description and a seriousness classification (`R04`), name the same device as that closure (`R05`), and arrive inside the window the stage document gives its seriousness class (`R03`). The windows are data in that document, not constants in code: 15 days for a serious incident, 2 for a serious public health threat, 10 for death or an unanticipated serious deterioration. A class the document gives no window for is refused (`R06`), not defaulted to the serious-incident window.

The edges are tested, not only the middle: `R11` and `R12` sit at exactly fifteen days and one day past it, `R13`/`R14` at two and three, `R15`/`R16` at ten and eleven. The judge passes the edge day and fails the day after, which is what "not later than" means.

The three numbers are anchored, not transcribed from memory. Since this round they are also checked against the anchor in both directions: the day count in each sentence's own description, and the day count inside the sentence itself. Changing `serious` to 14 while the quotation still says 15 is refused (`windows=3/fail`), and so is a class that keeps a window after its sentence is deleted.

> Manufacturers shall report any serious incident as referred to in point (a) of paragraph 1 immediately after they have established the causal relationship between that incident and their device or that such causal relationship is reasonably possible and not later than 15 days after they become aware of the incident.
>
> — Article 87(3), Regulation (EU) 2017/745

> Notwithstanding paragraph 3, in the event of a serious public health threat the report referred to in paragraph 1 shall be provided immediately, and not later than 2 days after the manufacturer becomes aware of that threat.
>
> — Article 87(4), Regulation (EU) 2017/745

> Notwithstanding paragraph 3, in the event of death or an unanticipated serious deterioration in a person's state of health the report shall be provided immediately after the manufacturer has established or as soon as it suspects a causal relationship between the device and the serious incident but not later than 10 days after the date on which the manufacturer becomes aware of the serious incident.
>
> — Article 87(5), Regulation (EU) 2017/745

Read on 2026-12-04 from <https://www.legislation.gov.uk/eur/2017/745/chapter/VII/adopted/data.xht>. Read from one mirror of the adopted text. EUR-Lex returned an empty body in this session, so the quotation rests on a single source; the sentences are reproduced verbatim, not paraphrased.

## What it does not do

- It does not judge whether an obligation was met in substance. `pass` means the record holds
  the pieces that make the claim decidable; it does not mean the claim is true.
- The stage list is a working list, not a regulator's list: a stage this module has not
  modelled is refused, not guessed at (one fixture carries an unknown stage to show that).
- Four device classes appear in the fixtures, and the class mapping is a working list rather
  than Annex VIII transcribed; classes outside it are refused (`L11`).
- The supplier tiers go three deep, and only inside one record set: subcontractors of
  subcontractors resolved across separate record sets, country of origin, and a validated
  process chain are not modelled.
- The closure links to the vigilance record inside the same set, by identifier only. It does not
  follow that record's own evidence, and it does not model a recall.
- No real supplier record, no real device record and no regulator has been involved.

## How to run it

```
python uc30/lifecycle/run_lifecycle.py            # judge the fixtures, print one receipt line
python uc30/lifecycle/run_lifecycle.py --json     # the same, as data
python uc30/lifecycle/run_lifecycle.py --codes    # every code in the table is produced
```

The receipt line: `lifecycle v1 stages=13 codes=49 records=113 graded=113 ungraded=0 records_sha256=84634ab17efa5375 set_completeness=no-assertion ... result=PASS`.

`graded` counts the records that carried an answer key (`expect`) and `ungraded` the rest. The key is ours, not the world's: a record set handed over by someone else has none, and until this round a missing key was read as the expectation `""`, so every verdict disagreed with it and the checker could only ever be pointed at its own fixtures. Absence of an answer is now absence of an answer: such records are judged and counted, not graded, and they cannot make the run fail. `unreached_codes` is treated the same way -- with a key present an unreached code is a gap in the test set, without one it is a statement about what this run could check, and it is printed but not charged to the data.

`records_sha256` is the first 16 hex digits of the records file as bytes, taken before parsing: a claim about a set is a claim about *that* file, and a receipt that names only the count would let two different files of 105 records pass for one another. The four diagnostic receipts (`mutation`, `reverse`, `vacuity`, `metamorphic`) carry it too: a count of blanks without the set it was counted on is a sentence about nothing in particular. All five take `--records <path>`: until this round the four read the shipped fixtures before the flag was parsed, so the flag was silently ignored on exactly the runs whose numbers nobody could check. A diagnostic also refuses `--completeness`, because a diagnostic is not a verdict on a set.

`set_completeness` is about the record set, not about any one record, and it is SPDX 3's vocabulary rather than mine: a set of records is complete, known to be incomplete, or not asserted either way. This run takes the third. `--completeness complete` (or `incomplete`) is refused unless `--basis` carries the reason and `--basis-file` points at the artefact that reason describes, because nothing inside the file can show that the records are the whole set -- someone chose them, and the receipt should say so. A sentence on its own is not enough: forty characters take a second to type, and this is precisely the claim a reader cannot check from inside the data, so it has to point at something openable and hashable. A basis file under 200 bytes, a path that cannot be read, and the records file offered as its own basis are all refused. A claim that is accepted prints `basis_chars`, `basis_sha256` (16 hex digits of the basis sentence), `basis_file` and `basis_file_sha256` (16 hex digits of the artefact), so the file can be produced later and matched; a claim with no basis prints none of them.

## Which obligations are quoted, and which are mine

Six of the thirteen stages carry a sentence quoted from Article 10 of Regulation (EU)2017/745. The other seven are a working list with no sentence behind them, and they arenamed as such below rather than folded into the count.

> Devices shall achieve the performance intended by their manufacturer and shall be designed and manufactured in such a way that, during normal conditions of use, they are suitable for their intended purpose.
>
> — Article Annex I 1, for stage `design-input`

> Manufacturers shall establish, document, implement and maintain a system for risk management as described in Section 3 of Annex I.
>
> — Article 10(2), for stage `risk-management`

> Manufacturers shall conduct a clinical evaluation in accordance with the requirements set out in Article 61 and Annex XIV, including a PMCF.
>
> — Article 10(3), for stage `clinical-evaluation`

> Manufacturers shall ensure that procedures are in place to keep series production in conformity with the requirements of this Regulation.
>
> — Article 10(9), for stage `manufacturing-transfer`

> Manufacturers shall ensure that the device is accompanied by the information set out in Section 23 of Annex I in an official Union language(s) determined by the Member State in which the device is made available to the user or patient.
>
> — Article 10(11), for stage `labelling-udi`

> Manufacturers of devices shall implement and keep up to date the post-market surveillance system in accordance with Article 83.
>
> — Article 10(10), for stage `post-market-surveillance`

> Changes in device design or characteristics and changes in the harmonised standards or CS by reference to which the conformity of a device is declared shall be adequately taken into account in a timely manner.
>
> — Article 10(9), for stage `change-control`

> Manufacturers shall report any serious incident as referred to in point (a) of paragraph 1 immediately after they have established the causal relationship between that incident and their device or that such causal relationship is reasonably possible and not later than 15 days after they become aware of the incident.
>
> — Article Art.87(3), for stage `vigilance`

> For devices that incorporate software or for software that are devices in themselves, the software shall be developed and manufactured in accordance with the state of the art taking into account the principles of development life cycle, risk management, including information security, verification and validation.
>
> — Article Annex I 17.2, for stage `software-update`

> Manufacturers of class IIa, class IIb and class III devices shall prepare a periodic safety update report ('PSUR') for each device and where relevant for each category or group of devices summarising the results and conclusions of the analyses of the post-market surveillance data gathered as a result of the post-market surveillance plan referred to in Article 84 together with a rationale and description of any preventive and corrective actions taken.
>
> — Article Art.86(1), for stage `periodic-re-evaluation`

> Devices labelled as sterile shall be processed, manufactured, packaged and, sterilised by means of appropriate, validated methods.
>
> — Article Annex I 11.5, for stage `packaging-sterility`

> The Unique Device Identification system ('UDI system') described in Part C of Annex VI shall allow the identification and facilitate the traceability of devices, other than custom-made and investigational devices, and shall consist of the following:
>
> — Article Art.27(1), for stage `distribution-traceability`

Quoted sentences come from the capture files, each of which names its source:
> <https://www.legislation.gov.uk/eur/2017/745/annex/I/adopted>
> <https://www.legislation.gov.uk/eur/2017/745/article/10/adopted>
> <https://www.legislation.gov.uk/eur/2017/745/article/27/adopted>
> <https://www.legislation.gov.uk/eur/2017/745/article/86/adopted>
> <https://www.legislation.gov.uk/eur/2017/745/chapter/VII/adopted/data.xht>


No sentence is quoted for: `verification-validation`. Those stages are asked for because a reviewer would want
them checked, not because a sentence names them. The same file, one language on each page.

## What this page cannot tell you

It counts 113 records, and every one of them was written by me. It cannot tell you that any real device file has passed through it, how many real files there are (zero), whether anyone outside this machine has run it (nobody has), or that the judge agrees with a regulator. The stage quotes stand on one mirror of the text; 1 of the thirteen stages still have no sentence, and the pages say which. The tree head is signed and time-stamped, and no operated log holds it, so a stranger has no inclusion proof to ask for. A threshold rule -- k independent attestations before a step counts -- is not implemented here, and no field in a receipt expresses it.

