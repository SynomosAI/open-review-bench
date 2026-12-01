# Finance statements through the bench

Run on the fixed list below. `match = no` means the bench and I disagreed about which shape the statement should land in — the important column.

| # | Sub-domain | Expected | Got | Match | Cards it landed on |
|---|---|---|---|---|---|
| F01 | payments / KYC | `GAP` | `HUMAN` | **no** | none |
| F02 | payments / KYC | `GAP` | `GAP` | yes | `GAP-08/grant_current` |
| F03 | lending | `HUMAN` | `HUMAN` | yes | none |
| F04 | lending | `GAP` | `GAP` | yes | `GAP-14/stage_evidence` |
| F05 | AML | `GAP` | `GAP` | yes | `GAP-17/jurisdiction_evidence` |
| F06 | AML | `GAP` | `GAP` | yes | `GAP-10/authority_ref` |
| F07 | market data | `HUMAN` | `HUMAN` | yes | none |
| F08 | custody | `GAP` | `HUMAN` | **no** | none |
| F09 | settlement | `HUMAN` | `HUMAN` | yes | none |
| F10 | stablecoin / passport | `GAP` | `GAP` | yes | `GAP-18/passport_subject` |
| F11 | stablecoin / passport | `GAP` | `GAP` | yes | `GAP-06/grantee_enrolled`, `GAP-18/passport_subject`, `GAP-19/verifier_declared` |
| F12 | insurance | `HUMAN` | `HUMAN` | yes | none |
| F13 | governance | `HUMAN` | `HUMAN` | yes | none |
| F14 | record integrity | `SUBJECT` | `SUBJECT` | yes | none |

| Result | Count |
|---|---|
| statements | 14 |
| shape as expected | 12 |
| gap | 6 |
| human | 7 |
| subject | 1 |

## What this does not prove

- that any bank would write these sentences, or that fourteen is a sample of anything;
- that a statement landing on a card is a statement we can settle; landing on a card means we name the hole;
- that the `expected` column is right: it is one person's judgement, written before the run.
