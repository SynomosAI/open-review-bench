# Works we know of and have not measured yet

`COMPETITORS.md` is generated from `competitors/rows.json`, and a row is only admitted when we have
read the page, dated the reading, fingerprinted the bytes and named something the other work has that
we lack. This page is the other list: work we have heard of, with a source, and **no row**, because
nobody here has read it under that rule. Nothing on this page is a comparison result, and nothing here
may be quoted as one.

本页是"知道但还没按行读"的清单。`COMPETITORS.md` 的每一行都要读过、记日期、留指纹、并写出我们缺什么；
没做到这四件事的，只进本页，不进表。本页任何一条都不是对比结论。

## Adjacent commercial layer (a different product, not a different answer)

Named in our own landscape research on 2026-12-03; not read by us since, so no row.

| Work | What it sells | What we do not have, if the description holds |
|---|---|---|
| HardwareCompliance | AI drafting of eSTAR submissions | a submission pipeline, and any regulatory filing experience |
| Greenlight Guru | QMS for device makers | a quality system, document control, audit trails inside a customer's process |
| Tata Elxsi AnaTel | agent delivery with evidence attached | delivery engineers and a customer base |

The comparison that matters here is not feature parity: each of them produces documents or records
inside a vendor's own system, and none seals a per-check verdict that a third party recomputes from the
record alone. That sentence is our claim about them, written from their own public descriptions, and it
has not been tested by opening their product.

## Adjacent open layer

Re-checked on 2026-12-05/06. The earlier version of this table said three of these had "no verifiable
public artefact located"; that was wrong, and the correction matters more than the table: at least four
works in this layer have public, installable, fingerprinted artefacts. "The open layer has no competitors"
is a sentence this repository must not print again.

| Work | Why it is close | Artefact and fingerprint (read 2026-12-06) | What they have that we do not |
|---|---|---|---|
| Allowly — `@allowly/verifier`, `allowly-receipt-format` | signed decision receipts (allow / deny / confirm / escalate) with verifiers published to npm and PyPI, offline, Ed25519 + RFC 8785 canonicalization | npm `@allowly/verifier` latest 5.1.0, integrity `sha512-g1ySvrq…WwQaQg==`; PyPI `allowly-receipt-format` 5.1.0, sha256 `a8488f7c…31dfd16`, uploaded 2026-11-03 | a running policy engine in the execution path, a browser verifier, and MCP/n8n/Zapier integrations — they ship the decision, we only judge the claim. Their own spec §7.1 states the receipt does not prove when signing happened, that the action happened, or that authorization was informed; we would call that NOT EVALUABLE and name the missing field, they say it in prose |
| Concord (Softsensor) — `concord-verify` | governed worktree per task, hash-chained journal, and a verifier whose stated purpose is to check a receipt "without trusting the coordinator that produced it" | npm `concord-verify` 0.1.0, shasum `5ce4a1d292bbc34b061dd3a6813678f676a330ec` | a control plane that gates and locks the work before it runs, and 1,400+ governed changes claimed in production; we have no execution gate and no fleet |
| AGT — Microsoft Agent Governance Toolkit / AgentMesh | DID identity, Merkle-chained audit logs, `GovernanceVerifier`, published formal specs (identity, trust, hypervisor, SRE, MCP gateway, audit) | formal specs published in v3.6.0 (2026-05-12), release notes v3.7.0 (2026-05-18); npm `@ninelives/agent-governance-sdk` public preview | a vendor's backing, a hypervisor with privilege rings and quotas, and six formal specifications; we have one page of requirements and a matcher |
| ERDL and `erdl-vectors` | frozen cross-implementation vectors with two independent runners; the methodological bar for "two implementations agree byte-for-byte" | repository confirmed to exist (`OpenOBA/erdl-vectors`; an independently maintained 44-vector set also exists) | two genuinely independent implementations. We have one, and we say so |

Still no row in `COMPETITORS.md` for any of them, and the reason is unchanged: a row there requires that
we have read the page in full, dated the reading, fingerprinted the bytes and named a gap. What is new is
that the fingerprints and the gaps now exist for four of them. Reading their pages in full is the next
step, and it is not a claim that we are better than they are.

One check runs against this list rather than against our own text: a sentence such as "the receipt is
signed and verified", with nothing named, is the shape Allowly's own §7.1 admits to. As of 2026-12-06 that
sentence lands on `GAP-07` (scope present) instead of on a PASS — `probe.py --selftest` carries it as a
positive case, and `probe.py --concept-rate` counts it. The pattern uses a lookahead so a sentence that
does name what was verified, or names a scope, is not caught.

## What a script can reach, measured 2026-12-06

This is the one column where the comparison is not our opinion: we pointed a reader at each page and wrote
down what came back.

| Page | Result | Its own words, or the reason there are none |
|---|---|---|
| `allowly.ai/spec` | refused: robots.txt disallows automated access | no quotation is possible from that page, so the §7.1 limit above is cited from the npm package README, not from the specification |
| `softsensor.ai/concord` | fetched | "The journal covers Concord lifecycle operations, not every agent tool call." Their scope sentence, in their own documentation |
| `microsoft.github.io/agent-governance-toolkit/releases/RELEASE_NOTES_v3.6.0/` | fetched | "Audit and Compliance v1.0 - Merkle-chained logs, retention, evidence export" |
| every page this repository publishes | fetched by `outward_probe.py` on each run, 81 URLs, receipt in `outward/last-probe.json` | we refuse ourselves the option the first row shows: no page here is closed to a script, so any claim on a page is one a stranger can pull down and diff |

Two of the three are reachable and one is not, and the honest reading is not that the unreachable one has
something to hide: a specification behind robots.txt may simply be a business decision. What it does mean is
that a comparison written from that page cannot quote it, and any table claiming to compare against Allowly
would be quoting a summary. Ours quotes what it could reach, and says which row it could not.

## One run against their words, 2026-12-06

Reaching a page and judging a sentence from it are different acts, and the second one happened for the
first time on 2026-12-06. Four sentences from the works above (§7.1's limit, the npm README's binding
claim, a third-party summary, and Concord's scope line) were passed to `probe.py`. Result: one correct,
one correct after the matcher was taught to read "does not prove", one wrong card, two missed.

That record is on its own page, including the card that was reached wrongly and the change that stopped it:
[`docs/first-neighbour-run.md`](first-neighbour-run.md). It is here because it changes how the table above
should be read: the case set on the front page is our own words, and against somebody else's words the
matcher is not at 7/7. Anyone comparing us to these works should start from that page, not from this one.

Their code was run next, not only their prose: [`docs/neighbour-verifier-run.md`](neighbour-verifier-run.md)
records downloading `allowly-receipt-format` 5.1.0 from PyPI, its digest matching the one pinned in
November, and the two invocations that can be made without an account.

## What would move a line from this page into the table

One reading with a date, a byte fingerprint, a quotation that survives a re-read, and one sentence
naming what they have and we do not. On 2026-12-06 two of the seven made it: Concord and the Agent
Governance Toolkit release notes are now rows 27 and 28 of `COMPETITORS.md`, quoted verbatim with a
passed-over sentence each, a reading date and a body fingerprint, and each naming an object we do not
have — one attestation over a fleet-wide chain head, and a decision record that a tree cannot rebuild.

Allowly did not make it on the first three routes, and the reason is a fact about its routes rather than
about its work:

| Route tried | What came back |
| --- | --- |
| `allowly.ai/spec` | robots.txt disallows automated access, so nothing on that page can be quoted by us |
| `www.npmjs.com/package/@allowly/verifier` | HTTP 403 to a non-browser reader |
| `registry.npmjs.org/@allowly/verifier` | fetched, 47,627 bytes, but the README sits inside JSON, so every line break and every quotation mark is escaped; our checker requires a quotation it can find verbatim in the parsed page, and it cannot find one there |
| `pypi.org/project/allowly-receipt-format/` | HTTP 200 with 3,036 bytes that contain no README — a JavaScript challenge page; the JSON endpoint has the text, but it is the same escaping problem |

A fourth route did: `github.com/Allowly-AI/allowly-receipt-format`, the repository README, 200 and 7,437
bytes of plain Markdown, body fingerprint `8252cb212bf5a7ec`. It is now row 29. The sentence it carries
is their own, from the Status section:

> It does not prove final transaction enforcement, input truth, human approval, provider execution or
> full receipt-history completeness.

That is the strongest thing in the row, and it is not a comparison: it is a neighbour stating, in one
sentence, which links of the chain its receipts leave unproven. The reason it took a fourth route to
record is worth keeping — the first three failures were real, and the fourth succeeded only because a
repository README is a page a reader can be quoted from.

What the row says we lack, in our own language: no immutable policy edition named per verdict, nothing
recording which engine ran and on what input, and no checkpoint that commits one day's decisions as a
single signed set. The third one is the interesting gap — their `receipt.checkpoint` lets a holder prove
completeness rather than assert it, and nothing in this repository does that.

So the honest count is now: 29 rows in the table, 5 names left on this page, 0 comparisons. Allowly is
both on this page and in the table, and the two entries do not say different things about it.

## What happened to the three gaps, one day later

The row named three things we lacked. Two of them changed on 2026-12-06, and the third one changed for a
reason worth writing down.

1. **A checkpoint that commits a day's decisions as one set** — built: `records/checkpoints.py`, a record
   per checkpoint carrying the row count, the head digest and the `prefix_sha256` of those rows byte for
   byte, refusing six kinds of quiet edit, and the first record anchored in a comment outside this
   repository so a holder does not need our word for it. See [ledger-checkpoint](ledger-checkpoint.md).
2. **Which engine, over what input** — half built, and the half we were missing was the input. The receipt
   now carries one root over every fixture file, recomputed by a second implementation that imports nothing
   from the checker. See [receipt-inputs](receipt-inputs.md). It is a name for the bytes, not a judgement
   that they are the right bytes.
3. **An immutable policy edition, issued** — not built, and not buildable here. A version string plus the
   checker bytes is a self-description; the word that matters in their field is *issued*, and issuing is
   something a party other than the author does. We record the version and say who computed it. Until
   someone outside holds a copy, that gap stays open, and it should.

That is the shape of this page's usefulness: the row was not a scoreboard item we could clear by writing
more code. One gap was ours to close, one was half ours, and one is not ours to close at all.

## Where the two now sit in the card ledger

Writing a page about a gap and leaving the gap out of the register is the same quiet change the register
exists to prevent, so the two fields are now cards, and the counts moved with them.

- **GAP-22 `policy_eval` — covered.** Not because the field stopped being hard, but because the half a
  reader can check now exists: the receipt names the engine by the sha256 of the checker that ran, and the
  inputs by one root over 67 files that a reader rebuilds with `sha256sum` and `sort`. What it still does
  not name is a policy document separate from the code, because here the checker is the policy.
- **GAP-23 `policy_ref` — out of scope, deliberately.** A signed policy version needs a signer who is not
  the author. A version we signed ourselves would carry exactly the defect the card describes, so the card
  says none rather than showing a self-signature and calling it coverage.

Twenty-three cards, 3 covered / 11 analogous / 9 out of scope; `gap-cards/cards-lock.json` re-locked at
`21ec4cf7…` in the commit that says why, and both the acceptance station and the CI step now assert the
new split instead of the old one.