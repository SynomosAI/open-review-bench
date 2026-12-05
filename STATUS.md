# Status, in one page

What works today, where the evidence is, and what it still cannot do. No adjective in this table is an achievement claim; each row points at something a reader can run or open.

Last measured: 2026-12-05. Acceptance 25 of 25 stations; probe selftest 18 checks; gap cards 2 covered / 11
analogous / 8 undecidable over 21 cards.

## Works, with a link

| Capability | Evidence | Limit you should know |
|---|---|---|
| A stranger says one sentence in an issue, a machine answers in about a minute | [#4](https://github.com/SynomosAI/open-review-bench/issues/4) GAP · [#5](https://github.com/SynomosAI/open-review-bench/issues/5) SUBJECT · [#6](https://github.com/SynomosAI/open-review-bench/issues/6) HUMAN · [#10](https://github.com/SynomosAI/open-review-bench/issues/10) EMPTY | string match only; a paraphrase it has not seen lands in `HUMAN` |
| The reply shape is fixed per outcome | [FORMATS.md](FORMATS.md), 4 shapes, self-test fails on drift | four shapes only; anything else is not expressible |
| One issue gets one machine comment, never two | [#3](https://github.com/SynomosAI/open-review-bench/issues/3) shows the second trigger cancelled | relies on `concurrency`, not on the script |
| 21 named gaps, each with an owner and a rerun command | [docs/coverage.md](docs/coverage.md) · `python gap-cards/gap_cards.py --selftest` | 2 covered / 11 analogous / 8 out of scope (19 are UC30 fields, 2 added for replay claims) — that is a small number |
| Two people outside ran single artefacts we publish and wrote it up | [#24](https://github.com/SynomosAI/open-review-bench/issues/24) · [#25](https://github.com/SynomosAI/open-review-bench/issues/25) · `python receive/ingest.py --check` | both are unsigned run reports, each covering one artefact; nobody outside has run the bench end to end |
| Any subject's whole history in one command | `python dossier/approval_dossier.py --records records/all.jsonl --subject '<s>'` | only subjects that already have records |
| A seat may not sign for a person | `python human_sign.py selftest` (4 checks, refusal path included) | the demo key is labelled non-holder everywhere |
| Weekly self-test with no human online | `selftest.yml`, Mondays 01:00 UTC | runs checks only; writes nothing |
| The copy we tested is the copy we published | `python publish_parity.py --check` (10 checks, offline; run before each push) | one fingerprint per file against an inventory frozen from the published commit, CRLF normalised; files our own checks rewrite are exempt but must still exist. CI cannot enforce it: enforcing it there needs a fresh freeze per push, which is a treadmill, so CI only runs the self-test and the maintainer runs the check |

## Does not work yet

| Missing | Why it matters | Who can fix it |
|---|---|---|
| Holder's real key | without it, no real approval exists | the holder, in person |
| Independent witness | the bench cannot verify itself | a third party with no relationship to us |
| External timestamp confirmed | three `.ots` stamps are still pending | the calendars, then time |
| Cross-issue memory | a near-duplicate sentence is not recognised | adding a deterministic similarity pass |
| Medical 12-stage preset | only one case is walked through | domain work, not code |
| Semantic understanding | wild phrasing falls to `HUMAN` | a model fallback, but it must be labelled a guess |
| Reader statistics | GitHub shows us aggregate counts only: 1 star, 0 watchers, 0 forks on 2026-12-05 | not fixable by us; and never to be described as "someone read it" |

## The one invitation, and who answered it

On 2026-12-02 the bench posted one request for an independent run as issue #12 in this repository: two
commands, one receipt, eight fields. Checked on the same day, the issue is open and has exactly one
comment - written by this repository's own echo, a string match against the gap cards that says it is
not a review and not a verdict.

So the honest reading of the door, on 2026-12-05, is narrower than "nobody came" and wider than "someone
verified us". Two people did come - #24 and #25 - and both ran a single artefact and wrote it up in an
issue, not through #12. Nobody has run the bench end to end, nobody has signed anything, and the
invitation in #12 still carries no outside comment. The lesson recorded here is about the invitation
rather than about the visitors: what outsiders actually did was one command against one artefact, so the
next version of the invitation is one-command and names a single artefact, not a bench-wide run.

## What this page is not

It is not a certificate, a ranking, or a comparison result. It is the same table we would want an outsider to fill in about us — published early, so that when a row is wrong, someone can say so in an issue and the machine will answer them.
