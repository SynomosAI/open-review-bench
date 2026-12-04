# Receipt means three different objects

"Receipt" is now used for three things that are not the same thing, all of them current in the same standards conversation. A page that says "receipt" without saying which one is not precise enough to be argued with, and we have been imprecise in our own files.

| Name | Where it is defined | What it proves | Who holds it |
|---|---|---|---|
| COSE Receipt | IETF RFC 9942, with RFC 9943 as the architecture around it | that a Transparency Service registered a statement, in a signed structure a relying party can verify | the service, handed to the party that submitted the statement |
| Action Receipt | `draft-noa-scitt-ai-agent-receipt-01` | that an agent performed an action, described in the receipt itself | the party that ran the agent |
| Evidence Receipt | `draft-emirdag-scitt-ai-agent-execution-01` | that evidence about an execution exists and is bound to it; the draft states it is not yet in COSE form | the party that executed |

The three differ on the question a reader is actually asking. The first answers *who else saw this*. The second answers *what was done*. The third answers *what was there to show for it*. A document that mixes them lets a reader believe they have the first when they have the third.

## What we hold

`records/ledger-lock.json` is none of the three. It holds a row count, a head digest and per-row digests, all computed by us, on one machine, so that a replay detects truncation and in-place edits. It is replay detection, not registration: no third party holds a copy, and no signature over it is countersigned by anyone else. When we say "receipt" about it we mean this and nothing more.

## The rule we now follow

1. Never write "receipt" alone. Name the object: COSE receipt, action receipt, evidence receipt, or ledger-lock.
2. Say who holds the artifact. If the answer is "only us", the word receipt is doing work it cannot support.
3. A transparency claim needs a second holder. Until a stranger holds a copy, we say replay detection and stop there.

This page is the tie-breaker for `SCITT-1` in [the interoperability table](../interop-report.md) and for any future row that arrives with the word receipt in it.
