# Coverage: 3 covered, 11 analogous, 9 out of scope

Twenty-one cards are named in `gap-cards/gap_cards.json`: the nineteen UC30 fields, plus `independent_replay` and `receipt_size_binding`, added 2026-12-05 so that a sentence about an outside replay, or about the tree size a receipt does not bind, lands on a card instead of on `HUMAN`. Each one is a question a reviewer of an assurance case would ask. We do not answer all of them, and this page states which.

| Bucket | Count | Meaning |
|---|---|---|
| **covered** | 3 | we have the thing, and you can rerun the check that produced it |
| **analogous** | 11 | we have something close, and it does not close the gap — the card says what is missing |
| **out of scope** | 9 | we take the question seriously and will not pretend to answer it |

Total: 23. Earlier numbers (0/9/10, then 2/11/8 over 21) were older counts and are withdrawn.

## Why publish the buckets instead of a score

A score invites the question "how did you get 8/10". A bucket invites "show me the card". The second is checkable in a browser, which is the only reason it is worth publishing.

## The three covered

The first two are chain-level facts, not judgements: the digest of the invariant text matches a pinned value, and a rerun of the ledger reproduces the same digests. Neither means the content is correct. `GAP-07` (`scope_present`) and `GAP-13` (`stage_declared`) are the two, and the check that decides them is `uc30/check_uc30.py` reading a field that must be present — presence, not adequacy.

The third is `GAP-22` (`policy_eval`), added on 2026-12-06 and covered only on the half a reader can recompute: the receipt names the engine by the sha256 of the checker that ran (`policy.checker_sha256`) and the inputs by one root over 67 files (`policy.inputs.tree_sha256`), which `uc30/tools/inputs_root.py` rebuilds without importing the checker. It does not name a policy document separate from the code, because on this bench the checker is the policy. A covered card here means "nameable and recomputable", never "correct".

## What is deliberately not claimed

- No number here implies a level of assurance, accreditation, or conformity.
- The count moves only when a card moves; the card is the unit, and the number is derived.

Reproduce: `python gap-cards/gap_cards.py --selftest` (9 checks, asserts 23 cards and the 3/11/9 split).
