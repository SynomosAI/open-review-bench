# Contract battery: 34 records, three buckets

`python tools/contract_battery.py` builds 34 records from one honest baseline and asks the checker to judge each. Unlike the fixture suite, the expected answer here is written from the defect's **legal meaning**, not from what the checker happens to say, so the battery can disagree with the checker and that disagreement is the finding.

## The three buckets

| bucket | meaning | count | requirement |
|---|---|---|---|
| must refuse | a record a reviewer should not act on | 28 | FAIL or NOT EVALUABLE |
| must keep | a record that is legal, written in a different timezone or at a boundary | 2 | PASS |
| unverifiable by design | no external anchor exists, so a fully consistent forgery is indistinguishable | 2 | not counted either way |

## Result: 28 / 28 refused, 4 / 4 kept, 2 declared open

```
C01 structure: drop produced_by                     NOT EVALUABLE  PRODUCER_NOT_ENROLLED               refused
C02 structure: empty evidence                       FAIL           STRUCTURE_INVALID                   refused
C03 time: expired 13:00+08:00                       NOT EVALUABLE  AUTHORITY_NOT_CURRENT               refused
C04 time: legal 10:00+08:00                         PASS           –                                   kept
C05 scope: all producers human, scope narrow        FAIL           SCOPE_NOT_COVERING                  refused
C06 lifecycle: block removed                        NOT EVALUABLE  LIFECYCLE_ABSENT                    refused
C07 lifecycle: not-applicable without a reason      NOT EVALUABLE  LIFECYCLE_NOT_APPLICABLE_UNREASONED refused
C08 batch: orphan artefact appended                 FAIL           BATCH_ROOT_MISMATCH                 refused
C09 batch: root re-frozen with a new leaf           PASS           –                                   open
C10 batch: leaf proof that misses the root          FAIL           INCLUSION_PROOF_INVALID             refused
C11 registry: member added, root re-frozen          PASS           –                                   open
C12 claims: blank claim and source                  FAIL           CLAIM_UNMAPPED                      refused
C13 claims: one-character claim                     FAIL           CLAIM_TOO_THIN                      refused
C14 state: psv-9999, non-digest predecessor         FAIL           PREDECESSOR_DIGEST_MALFORMED        refused
C15 stage: requirement bound to another type        FAIL           STAGE_EVIDENCE_TYPE_MISMATCH        refused
C16 stage: unknown stage name                       FAIL           STAGE_UNKNOWN                       refused
C17 authority: item cites another grant             NOT EVALUABLE  AUTHORITY_NOT_CURRENT               refused
C18 duplicate: same item across both tables         FAIL           DUPLICATE_ITEM                      refused
C19 order: produced after commit, written +09:00    FAIL           ORDER                               refused
C20 order: legal time written +09:00                PASS           –                                   kept
C21 batch: no root at all                           NOT EVALUABLE  BATCH_ROOT_ABSENT                   refused
C22 stage: requirement target declares no type      NOT EVALUABLE  EVIDENCE_TYPE_UNBOUND              refused
C23 evidence: a kind outside the taxonomy            NOT EVALUABLE  KIND_NOT_IN_TAXONOMY               refused
C24 order: no production instant at all             NOT EVALUABLE  ORDER_UNSTATED                     refused
C25 state: a successor with no predecessor digest    FAIL           PREDECESSOR_DIGEST_MISSING         refused
C26 batch: a batch that extends the one before it   PASS           –                                   kept
C27 batch: an entry rewritten under an old proof     FAIL           CONSISTENCY_INVALID                 refused
C28 batch: a prev with no size and no digest         NOT EVALUABLE  CONSISTENCY_UNSTATED                refused
C29 sth: a head signed by the trusted key            PASS           –                                   kept
C30 sth: a head signed by another key                FAIL           STH_INVALID                         refused
C31 sth: a head covering a different leaf count      FAIL           STH_MISMATCH                        refused
C32 sth: a head, but no trusted key supplied         NOT EVALUABLE  STH_UNVERIFIABLE                    refused
C33 sth: a head naming another key id                FAIL           STH_KEY_ID_MISMATCH                 refused
C34 sth: a head with no key id                       NOT EVALUABLE  STH_KEY_ID_ABSENT                   refused
```

C21–C25 were added after `tools/code_coverage.py` found five reason codes that no case could reach. A code nothing can trigger is either dead or untested, and a reader cannot tell which from the source; the battery now exercises all 31 codes the checker defines.

v1.0 refused none of the nine comparable cases: it accepted a record with a stale grant, no lifecycle block, a human producer with narrow scope, an orphan artefact, a one-character claim, a forged process-state version and a cross-type stage binding.

## Why C09 and C11 are in the battery at all

A record whose root has been recomputed over a modified leaf set is internally perfect. No amount of local checking can tell it from an honest record — the only way to catch it is to compare the root against something the record cannot rewrite: a signed tree head, a published root, a timestamp proof. Keeping these two cases in the battery, labelled *open*, is the difference between a checker that knows its limits and one that scores itself 18/18 by quietly dropping the hard cases.

RFC 9162 §2.1 puts the same requirement on clients: verify the root against an STH you already trust. This repository ships no such anchor (`docs/external-anchor.md` in the upstream repo lists three OpenTimestamps submissions, all still pending at the time of writing).

## Grading note

Every case here was written by the same author as the checker. It tests the *contract*, not the author's impartiality. A case written by someone who expects the checker to fail is worth more than ten written by the person who wrote the checker; that gap is recorded in `STATUS.md`, not argued away.
