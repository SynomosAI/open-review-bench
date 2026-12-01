# A delegation chain, judged on four things only

**English** · [中文](delegation.zh-CN.md)

When one agent hands authority to another, the question people actually ask is "is this
delegation lawful?" We cannot answer that, and this page is not an attempt to. What can be
decided from the record alone is narrower, and it is enough to be useful:

| finding name | what it means |
|---|---|
| `delegator_not_declared` | a hop does not say who delegated to it |
| `scope_widens` | a hop's scope is not a subset of the hop it rests on |
| `authority_not_resolvable` | a hop's authority points at no earlier hop, and is not an external reference for the first hop |
| `order_undeclared` | a hop does not say which hop it follows |

Four chains are recorded in `delegation/chains.json`: one clean two-hop chain, one that widens
scope at the second hop, one with a hop that names no delegator, one whose evidence points at an
authorisation that is not in the record. Each chain states what the record forces us to find;
`--check` recomputes it and fails if the two disagree, so the recorded expectation cannot drift
away from the checker.

```
python delegation/chain_check.py --check      # recorded expectations still match
python delegation/chain_check.py --selftest   # the checker still bites
python delegation/chain_check.py --file yours.json
```

Exit code: `0` no finding, `2` at least one finding, `3` the file could not be read as a chain
(so nothing was decided). The three are different answers and should not be collapsed.

## Bring your own chain

The file is a JSON object with `chains`, each having `id`, optional `expect`, and `hops`.
A hop has `id`, `delegator`, `delegate`, `scope` (list), `authority`, optional `follows` and
`evidence`. Nothing about our chains is required — you can bring one chain of your own and get
the four findings back. `delegation/chains.json` is the shape reference.

## What this does not do

- It does not decide whether the delegation is lawful, who is accountable, or whether the
  delegate is who it claims to be. Every subject in the recorded chains is a label, not an
  authenticated party.
- It does not check that scope subsets are semantically correct: `["read"]` is a subset of
  `["read","pay"]` because the strings match, not because the meanings were compared.
- It does not replace a person reading the chain. When all four invariants hold, the answer is
  "no finding on these four invariants", which is a weaker sentence than "the chain is sound".
- The four chains are ours. No enterprise deployment was observed; all organisations, agents and
  clauses are invented, and the page says so rather than implying a field record.
