# When the rule is the thing that moved

A benchmark is a rule and a set of cases. The cases are visible; the rule is code. The failure that
does not announce itself is not a wrong rule — it is a rule that changed, so that a report signed
last month is quietly compared against a bar nobody wrote down.

This project judges records with `uc30/check_uc30.py`, which carries `VERSION = '1.1.0'` and
`SEMANTICS = 'uc30-record/1.1'`; `reports/report.py` copies that semantics id into every report it
writes. Until this round nothing connected the three: the file could change, the id could stay, and
every check would still pass on the machine where the change was made.

## What is now on disk

`governance/rule_changes.json` is a register with one row per change:

| field | what it holds |
|---|---|
| `from`, `to` | versions; `null` only in the first row, which says the register starts here |
| `rules_sha256` | the digest of the rule file **as it stood after the change** |
| `why` | at least eight words — the same floor as a lifecycle correction |
| `affects` | the published reports this moved, or `["none"]` with a reason |
| `verdict_changes` | the case ids whose verdicts flipped, or `[]` |

`governance/rule_changes.py --check` refuses six shapes, each with a sentence rather than a code:
a digest that no longer matches the file ("*changed and nobody wrote it down*"), a version that goes
backwards, a reason under eight words, an entry that does not say what it moved, `["none"]` while
listing moved cases, and a case listed twice. `--selftest` proves each refusal against a mutated
copy in memory; acceptance station 43 adds the one probe a self-test cannot make — a copy of the
register on disk with the digest moved must be refused by the real `--check`.

The station also requires one semantics id in three places: the checker's constant, the register's
declaration, and the report's `rule_version`. Any two agreeing is a coincidence.

## What the outside does, and what it costs

The best-documented 2026 account of rule-side gaming is *The Leaderboard Illusion* (Singh et al.,
2025): Meta tested 27 Llama-4 variants on Arena before publishing the best one; two identical
checkpoints submitted under different names diverged by 17 points; the top two providers each
received an estimated 19–20% of battle data while 83 open-weight models shared under 30%; and
Arena-distribution fine-tuning bought up to 112% relative gain on ArenaHard while MMLU slightly
declined. None of that is cheating. It is what a published mechanism does when the people being
measured can see it — the Stackelberg shape formalised in the Stanford *AI Measurement Science*
text (designer publishes the mechanism; builder optimises against the published mechanism, not
against the world).

A 2026 social-choice treatment (*How Hard is it to Rig a Benchmark?*) makes it computable: for an
ordinal benchmark, choosing datasets to train on so a target model tops the board is shift bribery,
NP-hard under Borda and mean-win, and for any given suite one can compute the minimum fraction of
tasks a developer must train on to top it. That number — not a pledge of good faith — is the honest
disclosure a leaderboard owes its readers.

Goodhart's four variants (Manheim & Garrabrant, 2018) all apply to a *verification* bench too, in a
shape that is easy to miss because nobody is competing for a score here: the measure is "stations
pass", and the person who writes both the stations and the thing tested is the same person. That is
exactly why the checks in this repository are written to fail against a broken copy rather than to
pass against the real one — and why this register exists rather than a policy paragraph saying
"changes will be documented".

Process frameworks ask for the same thing without making it checkable: ISO/IEC 42001 and the NIST
AI Risk Management Framework both require documented change control for an evaluation system, and
neither specifies an artifact that can be refused. A digest in a row is smaller than either
framework and does one thing they cannot: it fails the build.

## What this does not do

- **It does not verify the past.** The register begins at 1.1.0. Earlier versions of the checker
  were not kept, so their digests cannot be recovered; row 1 says so instead of inventing a history.
  Same limitation as `LIM-11`.
- **It does not stop a determined editor.** Anyone who can change the rule file can also change the
  row that records it — the register has no signature and no second signer, exactly like the
  revocation table. What it stops is the change that nobody meant to hide: the one-line fix, the
  version left alone, the report that silently becomes incomparable.
- **It does not say a change was right.** A well-documented bad rule passes. Rows record movement,
  not judgement, and `verdict_changes` is our account of what flipped, not a re-run of every
  historical report against the new rule.
- **It covers one rule.** `uc30` is the rule this bench judges by today. The acceptance stations,
  the requirement ledger and the trust registry are governed by other mechanisms; folding them into
  this register would be a second project, and pretending it is already done would be the failure
  this page is about.