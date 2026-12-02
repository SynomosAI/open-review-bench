# Mutation score: what it measures, and what it does not

`python tools/mutation_score.py` flips one relational operator in the checker source, runs the fixture suite against the mutant, and counts a mutant *killed* when the suite notices.

Result on this suite: **29 mutants, 27 valid, 25 killed, 92.6 % MSI**. Two mutants were invalid (the mutant crashed the suite with a `RecursionError`; a crashing mutant tests nothing) and two survived.

The set grew from 27 to 29 mutants when the checker gained the signed-tree-head path, and two survivors that had been argued equivalent were killed outright by new fixtures rather than by argument: no fixture had ever carried `batch.prev`, so the consistency branch and the tree-head branch were dark to the fixture suite even though two separate tools exercised them. `fx_prev_extends` and `fx_prev_sth_nokey` close that gap. A dark branch is not an equivalence, and the earlier version of this file was wrong to treat it as one.


## Scope: the decision functions only

Mutated: `carrier`, `structure`, `fields`, `check`, `verify_proof`, `_root`, `when`.
Not mutated: CLI dispatch, report/metric counters, `--stable-check`, and the fixture-authoring helpers (`_proof`, `root_of`).

Two reasons for the exclusions, both worth stating because they are the sort of choice that can flatter a score:

- **Plumbing is not a verdict.** A mutant in `if a == ['--report']` changes which report you get, never whether a record passes. It cannot be "killed" by a suite whose job is verdicts, so counting it as a survivor overstates blindness.
- **Authoring helpers cannot be reached at check time.** `_proof` builds the proofs my own fixtures carry; the checker never calls it. Mutating it therefore changes nothing observable — that is an equivalence, not a tautology I get to hide. The honest form of this concern is different: a bug in `_proof` and a matching bug in `verify_proof` could cancel out. The counter is the four-leaf fixture, whose proofs are verified leaf-by-leaf against a root derived independently by `_root`; and `verify_proof` itself is mutated and killed.

The first run, with a wider scope that included boolean swaps and CLI plumbing, scored 51.1 % (24 killed / 47 valid). That number is kept in `tools/mutation_score.log` history rather than deleted: it is the honest reading of "how much of the whole file does the suite pin", as opposed to "how much of the verdict logic".

## What raised it

| step | MSI |
|---|---|
| all relational operators, whole file | 51.1 % |
| decision functions only | 75.0 % |
| + expiry == commit, claim == 8 chars, single-leaf batch | 78.6 % |
| + four-leaf batch with proofs, produced == commit | 88.0 % |
| + a batch that extends an earlier head, and a head with no key id | 92.6 % |

Each step is a fixture added because a specific mutant survived, not a score tuned after the fact. The four-leaf batch mattered first: with four leaves, the tree-split boundary and the proof index boundary are both exercised; a two- or three-leaf tree never reaches them. The last step closed the two dark branches described above.

## The two survivors, and why I call them equivalent

1. **L417** — which item a malformed `state_version` is reported against. The mutation picks a different item to name in the detail string. The verdict and the reason code are unchanged, so no fixture can distinguish them. Equivalent at the level this checker promises (verdict + reason code), divergent at the level of the human-readable detail. If detail strings ever become contractual, this stops being equivalent and needs its own fixture.
2. **L121, `size <= 0` → `size < 0`** — the two differ only when `size == 0`, and then only in whether the guard fires or the loop runs over an empty proof; both paths return `False`, and no record can tell them apart. The `index >= size` sibling that used to survive here is now killed: `boundaries()` calls the verifier with `index == size` directly.

If a future version makes detail strings part of the contract, or starts returning something other than `False` for an empty tree, these become real holes. That is written down here so the equivalence claim is a decision someone can revisit, not a footnote.


## What the score does not say

It says nothing about whether the *right* fixtures exist. A suite can kill every mutant of a checker that asks the wrong questions. That is why the contract battery (`docs/CONTRACT.md`) exists separately: the battery asks whether the checker refuses the records a regulator would refuse, and it is graded against records written to be refused for a stated legal reason, not against the checker's own output.
