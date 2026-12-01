# Finance statements through the bench

Run on the fixed list below. `match = no` means the bench and I disagreed about which shape the statement should land in — the important column.

| # | Sub-domain | Expected | Got | Match | Cards it landed on |
|---|---|---|---|---|---|
| F01 | payments / KYC | `GAP` | `HUMAN` | **no** | none |
| F02 | payments / KYC | `GAP` | `GAP` | yes | `GAP-08/grant_current` |
| F03 | lending | `HUMAN` | `HUMAN` | yes | none |
| F04 | lending | `GAP` | `HUMAN` | **no** | none |
| F05 | AML | `GAP` | `GAP` | yes | `GAP-17/jurisdiction_evidence` |
| F06 | AML | `GAP` | `GAP` | yes | `GAP-10/authority_ref` |
| F07 | market data | `HUMAN` | `HUMAN` | yes | none |
| F08 | custody | `GAP` | `HUMAN` | **no** | none |
| F09 | settlement | `SUBJECT` | `HUMAN` | **no** | none |
| F10 | stablecoin / passport | `GAP` | `GAP` | yes | `GAP-18/passport_subject` |
| F11 | stablecoin / passport | `GAP` | `GAP` | yes | `GAP-06/grantee_enrolled`, `GAP-18/passport_subject`, `GAP-19/verifier_declared` |
| F12 | insurance | `HUMAN` | `HUMAN` | yes | none |
| F13 | governance | `HUMAN` | `HUMAN` | yes | none |
| F14 | record integrity | `SUBJECT` | `HUMAN` | **no** | none |

| Result | Count |
|---|---|
| statements | 14 |
| shape as expected | 9 |
| gap | 5 |
| human | 9 |
| subject | 0 |
