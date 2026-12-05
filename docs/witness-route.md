# R2 and R3: the two things this bench cannot do for itself

Two roles are missing from every record here, and no amount of work inside this repository creates
them. This page states the mechanism, the first step that has actually been taken, and what would
count as done. It is a plan with one landed step, not a claim that either role is filled.

本页写两件台子替自己做不了的事：持有人签名（R2）与独立见证（R3）。有机制、有已经落地的第一步、有"什么算完成"。
这不是"已具备"，是"路线 + 第一步"。

## R2 — the holder's own key

| | |
|---|---|
| Who | the person the record is about, acting on their own machine |
| What | an Ed25519 key they generate and keep; this repository never sees the private half |
| How recorded | one `approval` line in `records/all.jsonl`, carrying the public key fingerprint and the digest of the record it approves |
| What we can check | that the signature verifies against the public key and that the digest matches a record we hold |
| What we cannot check | that the key belongs to that person. Identity is an assumption until someone outside attests it |
| Status | **not done.** No holder has signed. `human_sign.py` can refuse a seat signing for a person; it cannot produce a holder |

The refusal path is the part that exists and is tested: `python human_sign.py selftest` (4 checks),
including the case where a seat tries to sign on someone's behalf and is refused.

## R3 — an independent witness

| | |
|---|---|
| Who | a person or organisation with no employment, contract or co-authorship relationship with us |
| What they do | run one command against one artefact, paste what it printed into an issue, and say what they think is wrong |
| What it becomes | one line in `claims/outside_receipts.jsonl` with the scope they state, plus one line in `filed.jsonl` if they file it themselves |
| What it is not | not a certificate, not an endorsement, not a verdict on them |
| Status | **not arrived.** Two outsiders appeared inside two days and neither ran this bench: #24 is a request to judge the requester's own standard, #25 is a run report about `rats-verifier-outcome-fixtures`, a different repository of ours. Zero outside runs, zero signatures, and `claims/outside_receipts.jsonl` is empty again after an earlier version of this bench wrongly counted both |

## The first step, landed 2026-12-05

The invitation in #12 asked for a bench-wide run: two commands, one receipt, eight fields. Two weeks of
silence followed, and then two people arrived without using it. What they actually did was smaller than
what we asked for: **one command, one artefact, one issue.**

So the invitation changes shape rather than volume. The next invitation names a single artefact (the
AER-1 sample receipt, or the rats fixture pack), gives the one command that recomputes it, and asks for
the output to be pasted in an issue. A witness who wants to go further can; nobody is asked to run the
bench before they have run one thing.

## What would let this page say "filled"

- R2: one `approval` record whose signature verifies against a key the holder published somewhere we do
  not control.
- R3: one receipt from a person we have no relationship with, covering an artefact **and** stating that
  they were not asked to run it by us — recorded with its date, and left in place even if it disagrees.

Until both lines exist, `STATUS.md` keeps both rows in "Does not work yet", and any page that says
otherwise is wrong and should be corrected the same day.