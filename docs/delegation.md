# A delegation chain, judged on seven things only

**English** · [中文](delegation.zh-CN.md)

When one agent hands authority to another, the question people actually ask is "is this
delegation lawful?" We cannot answer that, and this page is not an attempt to. What can be
decided from the record alone is narrower, and it is enough to be useful:

| finding name | what it means |
|---|---|
| `delegator_not_declared` | a hop does not say who delegated to it |
| `order_undeclared` | a hop does not say which hop it follows |
| `scope_widens` | a hop's scope is not a subset of the hop it rests on |
| `expires_widens` | a hop expires later than the hop it rests on, or does not say when it expires |
| `authority_not_resolvable` | a hop reuses an id another hop already used (nothing can resolve to it uniquely), or a hop's authority points at no earlier hop; for the first hop, the authority is not an absolute reference (it carries no URI scheme), so the record cannot show it points outside itself |
| `depth_exceeded` | the chain is longer than the `max_depth` it itself declares |
| `budget_widens` | a hop's ceiling is higher than the one it rests on, is missing under a parent that stated one, or is in another currency than the parent's |

The last three were added on 2026-12-02 and they are narrow on purpose. `expires_widens` compares
two dates as calendar days, not as text: `2027-3-31` and `2027-03-31` are the same day and neither
produces a finding. `budget_widens` compares one number inside one currency; a percentage, a per-tool budget or a ceiling written as prose is
not compared at all and is counted as *not comparable* rather than guessed at. `expires_widens` compares
calendar days, not lifetimes, clock skew or time zones. `depth_exceeded` counts hops, not anything
the hops mean. Before that date this page listed four; those four are unchanged.

## Seven chains, and what each one is for

`delegation/chains.json` records seven chains. Four are the ones this page started with, three
are new:

| chain | what it shows | expected finding |
|---|---|---|
| `two-hop-clean` | an agent narrows a paid scope to read-only and passes it to a tool | none |
| `three-hop-widened` | the second hop hands on more scope than it was given | `scope_widens` |
| `missing-delegator` | a hop that does not say who delegated to it | `delegator_not_declared` |
| `dangling-authority` | evidence points at an authorisation not in the record | `authority_not_resolvable` |
| `ai-to-ai-to-ai` | agent → agent → agent, narrowing in scope and in time, inside a declared limit of three | none |
| `expires-widened` | scope narrows at every hop, but the second hop claims a later expiry than its own warrant | `expires_widens` |
| `depth-beyond-limit` | a chain that declares a limit of two hops and then runs to three | `depth_exceeded` |

`ai-to-ai-to-ai` is the one that answers "can you test a delegation of a delegation?" — it is a
three-hop chain, and the answer is a finding list, not a certificate. `expires-widened` is the
sub-agent that outlives its warrant, which is the failure mode a scope-only checker misses.

Each chain states what the record forces us to find; `--check` recomputes it and fails if the
two disagree, so the recorded expectation cannot drift away from the checker.

```
python delegation/chain_check.py --check      # recorded expectations still match
python delegation/chain_check.py --selftest   # the checker still bites (21 checks)
python delegation/chain_check.py --file yours.json
```

Exit code: `0` no finding, `2` at least one finding, `3` the file could not be read as a chain
(so nothing was decided). The three are different answers and should not be collapsed.

## Bring your own chain

The file is a JSON object with `chains`, each having `id`, optional `expect`, optional
`max_depth`, and `hops`. A hop has `id`, `delegator`, `delegate`, `scope` (list), `authority`,
and optional `follows`, `expires` (a `YYYY-M-D` date), `max_depth` (an integer, or an integer in quotes) and `evidence`. Nothing about our chains
is required — you can bring one chain of your own and get the seven findings back.
`delegation/chains.json` is the shape reference.

## If your chain is written in AIP's names

`draft-prakash-aip` describes a chain with `tools`, `domains`, `budget`, `expires` and
`max_depth`. You do not have to translate it into our shape: pass it with `--aip` and the
checker converts two of those dimensions into scope entries.

| AIP field | what the checker does | what it does not do |
|---|---|---|
| `tools` | becomes `tool:<name>` entries in scope; a child list that is not a subset is `scope_widens` | no check that a tool name means what the string says |
| `domains` | becomes `domain:<name>` entries; same subset rule | no domain semantics, no suffix matching: `pay` is not `payment` |
| wildcard (`*`) | caught only because `*` is not in the parent set | a wildcard written as `all`, or an implicit "same domains as parent", is not modelled |
| `budget` | `{currency, ceiling}`: `budget_widens` when the ceiling rises, disappears under a parent that stated one, or changes currency | no per-tool budget, no percentages, no conversion |
| `expires` | `expires_widens` as on our own chains | no renewal, revocation or clock skew |
| `max_depth` | `depth_exceeded`; the limit may be written as `2` or as `"2"`, because a number typed into YAML or a form is often text | no counting of anything but hops; a limit written as a word is refused, not guessed |

`delegation/aip-example.json` holds three such chains: `aip-clean` (tools and domains narrow,
expiry shortens, the ceiling drops from 25000 to 0) and `aip-domain-wildcard` (tools
narrow but the second hop swaps a concrete domain for `*`), and `aip-budget-widened` (everything
narrows except money, which rises from 25000 to 40000).

```
python delegation/chain_check.py --aip delegation/aip-example.json
python delegation/chain_check.py --aip delegation/aip-example.json --check
```

## If you want the answer as JSON

`--json` prints the same seven findings as an object, so another tool can consume them:

| key | what is in it |
|---|---|
| `tool` | the string `delegation/chain_check.py`, so a consumer knows what answered |
| `digest` | sha256 over `[[chain id, findings]]`, the same value the text output shows |
| `chains` | per chain: `id`, `hops`, `clean`, `findings` (each `{hop, finding}`) |
| `notes` | always: what this run did **not** compare - `empty_scope_entries`, `unreadable_expires`, `duplicate_hop_ids`, `budget_pairs_compared`, `budget_pairs_not_comparable`. With `--aip` it also carries the budget legend and `budget_checked` |

Two properties are deliberate: there is **no timestamp**, so the bytes are stable and a
consumer can diff them; and `--json` exits `0` even when there are findings, because exit codes
are for humans gating a push. Use `--check` (not `--json`) in a gate.

```
python delegation/chain_check.py --json --file mine.json > findings.json
```

If your CI wants to refuse a widened chain, gate on the finding list, not on the exit code of
`--json`:

```
python delegation/chain_check.py --file mine.json > findings.txt; test $? -eq 0
```

The second command is the honest gate today: exit `0` means no finding, `2` at least one, `3`
unreadable. `--json` is for reading, not for gating.

## What this does not do

- It does not decide whether the delegation is lawful, who is accountable, or whether the
  delegate is who it claims to be. Every subject in the recorded chains is a label, not an
  authenticated party.
- It does not check that scope subsets are semantically correct: `["read"]` is a subset of
  `["read","pay"]` because the strings match, not because the meanings were compared.
- A first hop's authority is accepted with **any** URI scheme (`urn:`, `did:`, `doc:`,
  `https:`, `mailto:`, ...): which scheme a record uses is not ours to decide. A bare label such as
  `policy-clause-9.2` is not accepted, because it is spelled exactly like a hop id. Before 2026-12-02
  only four prefixes (`urn:`, `did:`, `org:`, `ext:`) were accepted, so an HTTP policy link was wrongly
  reported as unresolvable; the rule was widened on that date and this sentence is the disclosure.
- A hop id must be unique inside its chain. Two hops both called `h1` make every `authority: "h1"`
  ambiguous, so the second one is a finding and the count appears in the text and in `notes`
  (`duplicate_hop_ids`). Before 2026-12-02 such a record was reported as clean.
- Surrounding whitespace is not a difference: `" read "` in a scope list and `"h1 "` after `follows`
  are trimmed before comparison, so a hand-typed record is not accused of widening over a space. Case
  is **not** trimmed, because `READ` and `read` may be two different permissions. An empty scope
  entry is dropped and counted rather than silently treated as authority.
- A date is read as a calendar day and nothing more: `2027-03-31` against `2027-06-30` is a
  narrowing, while a value that is not a date cannot be shown to narrow and is reported, not
  guessed. Renewal, revocation and clock skew are still not modelled.
- It does not replace a person reading the chain. When all seven invariants hold, the answer is
  "no finding on these seven invariants", which is a weaker sentence than "the chain is sound".
- The seven chains are ours. No enterprise deployment was observed; all organisations, agents
  and clauses are invented, and the page says so rather than implying a field record.

## All four AIP dimensions are now read, one of them thinly

`draft-prakash-aip` narrows delegation along four dimensions: tools, budget, domains and time.
Since 2026-12-02, tools and domains are checked as `tool:` / `domain:` string sets (with `*` caught
only because it is absent from the parent set), time has `expires_widens`, depth has
`depth_exceeded`, and budget has `budget_widens`. Budget is the thinnest of the four: it compares
one ceiling number inside one currency, so a per-tool budget, a percentage, or two hops whose
currencies differ are counted as **not comparable** and change no finding.

One thing has to be said plainly: a domain is here a string in a set, not a domain. `pay` and
`payment` are unrelated; a wildcard written `all`, or an implicit "same domains as parent", is
not caught. Saying "we test AIP" would still be false; saying "we check three of its four
dimensions, two of them only as strings" is what the code does.
