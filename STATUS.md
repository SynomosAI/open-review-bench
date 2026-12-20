# Status, in one page

What works today, where the evidence is, and what it still cannot do. No adjective in this table is an achievement claim; each row points at something a reader can run or open.

Last measured: 2026-12-20, main commit 3512922699ec908596ec622c3c61654188cc9601, GitHub Actions run 50610311132 on Linux x86_64 with CPython 3.14.4: acceptance 73 of 73 stations passed under rules-360849be (new record: `acceptance_history/2026-12-20_50610311132/`, not a replacement for the signed 12-13 report). This is a same-operator CI run, not an independent review and not a new signature. The paragraph below is the 2026-12-16 measurement, kept as history: commit 1a452729 plus the repair branch that carried this page, CPython 3.12.3 on Linux x86_64, same-operator run with `requirements.txt` installed (cryptography 51.0.1, asn1crypto 1.5.1): acceptance 73 of 73 stations passed (`python acceptance.py --ci`), probe selftest 28 checks all true. Publish parity was FAILED on 2026-12-15 (19 unpublished, 10 changed against inventory version 309) because the 2026-12-15 checker directories landed without a freeze, a requirements entry or a lifecycle record; this branch registers them and the freeze that follows it re-records the inventory. The paragraph below is the 2026-12-14 measurement, kept as history: acceptance 73 of 73 at 6709fdda, publish parity OK then; without the declared dependencies the same tree read 65 of 73, which is why the environment station names the install first.
The paragraph below is the 2026-12-06 measurement, kept as history, not as today's count:
acceptance 43 of 44 stations locally, 0 failed, 1 skipped (the station that needs
inputs only this machine has); probe selftest 19 checks; gap cards 3 covered / 11 analogous / 9 out of scope
over 23 cards; 82 of 82 fixture rows tied to a checker line; 43 requirements over 105 scripts, 41 governed and
the rest declared out of scope with a reason; 35 of 37 reason codes reached by at least one fixture and the
other 2 reached with a throwaway key, so every code has a route that runs it; 37 reason codes have 37
sentences saying what would make them a pass; 353 malformed inputs produce a verdict and never an exception;
the audit in audit/ is generated from the run it describes; one report in reports/ carries 44 cases and a
summary recomputed from them, which reads GAP because one station was skipped; every version of that report
is an event in reports/lifecycle.jsonl -- nothing is replaced in place -- so a correction leaves a trail, and
`python reports/lifecycle.py --check` refuses a report that cites an exhibit the ledger has withdrawn; the evidence ledger holds 1 exhibit (9,324 bytes) under its own hash with 1
citation, and 11 self-checks prove an edit, a deletion and a late citation are each caught; a verdict carries
the machine it came from: two runs (Windows 11 / CPython 3.13 and Ubuntu 22.04 / CPython 3.12) recorded the
same 36 stations and agree on all 36, so no attribution file exists; a station may not turn "I cannot test
this" into "this failed" -- 11 states, 13 cases and 10 rules, checked before a verdict is written; and the
capability list may not be larger than the evidence: 14 capabilities and 12 limitations in one registry,
rendered to two pages, checked for a forbidden word and for a level above what the reproductions support --
ceiling E2, from zero repository-level outside reproductions; and no part may grow without saying what it
costs: 67 modules, 37 uncovered and named in the debt register, 41 debt items, 2 core modules with their
command lists frozen by sha256, and a part marked new must answer eight questions before it is checked at
all; and every tracked file has a class, a licence and an author, with eight core assets frozen by sha256 so
moving one is a signature; and a rule may not change without a version and a reason: one register entry,
seven self-checks, and a copy whose digest was moved refused by the station that guards it; and what it runs on is named and pinned -- three dependencies, three known-unpinned with a reason and a closing condition, and a tag ref refused on disk. The
self-diagnosis passes 9 of its 10 checks and names the tenth -- a checkpoint chain with one link, six
records, an empty outside-filing ledger -- as a P1 gap.

## Works, with a link

| Capability | Evidence | Limit you should know |
|---|---|---|
| A stranger says one sentence in an issue, a machine answers in about a minute | [#4](https://github.com/SynomosAI/open-review-bench/issues/4) GAP · [#5](https://github.com/SynomosAI/open-review-bench/issues/5) SUBJECT · [#6](https://github.com/SynomosAI/open-review-bench/issues/6) HUMAN · [#10](https://github.com/SynomosAI/open-review-bench/issues/10) EMPTY | string match only; a paraphrase it has not seen lands in `HUMAN` |
| The reply shape is fixed per outcome | [FORMATS.md](FORMATS.md), 4 shapes, self-test fails on drift | four shapes only; anything else is not expressible |
| One issue gets one machine comment, never two | [#3](https://github.com/SynomosAI/open-review-bench/issues/3) shows the second trigger cancelled | relies on `concurrency`, not on the script |
| 21 named gaps, each with an owner and a rerun command | [docs/coverage.md](docs/coverage.md) · `python gap-cards/gap_cards.py --selftest` | 2 covered / 11 analogous / 8 out of scope (19 are UC30 fields, 2 added for replay claims) — that is a small number |
| Outside records on this bench: zero | `python receive/ingest.py --check` returns "0 receipt(s) in the ledger" | two outsiders came (#24 brought his own standard to be judged, #25 ran a different repository of ours); neither ran this bench, and an earlier version of this page wrongly counted both — see REPORTS.md |
| Any subject's whole history in one command | `python dossier/approval_dossier.py --records records/all.jsonl --subject '<s>'` | only subjects that already have records |
| A seat may not sign for a person | `python human_sign.py selftest` (4 checks, refusal path included) | the demo key is labelled non-holder everywhere |
| Weekly self-test with no human online | `selftest.yml`, Mondays 01:00 UTC | runs checks only; writes nothing |
| The copy we tested is the copy we published | `python publish_parity.py --check` (10 checks, offline; run before each push) | one fingerprint per file against an inventory frozen from the published commit, CRLF normalised; files our own checks rewrite are exempt but must still exist. CI cannot enforce it: enforcing it there needs a fresh freeze per push, which is a treadmill, so CI only runs the self-test and the maintainer runs the check |
| A written report keeps PASS, GAP, UNKNOWN and NOT_RUN apart | [docs/reports.md](docs/reports.md) · `python reports/report.py --check` (6 refusals) | the summary is recomputed, never typed, and reads GAP while one station is skipped; the level is E2 and the generator has no flag for E3 or E4; `test_input_hash` hashes the station name, not the fixture bytes |
| A changed exhibit is caught, and a withdrawn one leaves a record | [docs/evidence-ledger.md](docs/evidence-ledger.md) · `python ledger/ledger.py --verify` (11 self-checks) | the bytes sit under their own hash, apart from the index; a hash proves nothing changed after filing, not that it came from where the index says |
| The bench reads its own output and finds where it disagrees with itself | [docs/self-diagnosis.md](docs/self-diagnosis.md) · `python diagnose/diagnose.py --check` (10 checks) | it compares documents, not code; a gap nobody wrote a check for stays invisible, and its single open gap needs someone outside this repository |
| A station may not turn "I cannot test this" into "this failed" | [docs/uncertainty.md](docs/uncertainty.md) · `python uncertainty/uncertainty.py --selftest` (14 checks) | 11 states and 18 forbidden transitions; a state nobody wrote a rule for is still a guess, and the classifier refuses rather than filling in a missing field |
| The capability list may not be larger than the evidence | `python trust/trust.py --check` (12 self-checks) · [trust_transparency_report.md](trust_transparency_report.md) · [known_limitations.md](known_limitations.md) | ceiling E2, from zero repository-level outside reproductions; the registry is edited by hand and the two pages are rendered from it, so a hand edit to a page fails the check |
| Every file is owned, and some may not move quietly | [docs/intellectual-property.md](docs/intellectual-property.md) · `python ip/ip.py --check` (9 self-checks) · [intellectual_property_register.md](intellectual_property_register.md) | no third-party file today, so the class that would catch one is untested against a real copy; the register records authorship, not entitlement |
| No part may grow without saying what it costs | [docs/complexity.md](docs/complexity.md) · `python complexity/complexity.py --check` (9 self-checks) · [complexity_review.md](complexity_review.md) · [technical_debt_registry.md](technical_debt_registry.md) | 37 of 63 parts answer no requirement and are listed as owed; the register is built from the requirement file, so a part the requirement does not name cannot be described, only recorded as debt |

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
commands, one receipt, eight fields. On 2026-12-05 it was narrowed to one command (`python linkcheck.py`,
requirement R7) and one receipt, with the reason stated in the letter. Checked on the same day, the issue is
open and has exactly one comment - written by this repository's own echo, a string match against the gap
cards that says it is not a review and not a verdict.

So the honest reading of the door, on 2026-12-05, is narrower than "someone verified us" and it is not
"nobody came" either. Two outsiders did come, and the correction made today is about what they ran: #24 is
a review request about the requester's own standard (AER-1, his corpus, his canonicalizer), and #25 is a
run report about `rats-verifier-outcome-fixtures`, a different repository of ours, at 8140022a. Neither ran
this bench. So: two visitors, zero runs of this bench, nobody signed anything, and #12 still carries no
outside comment. For a few hours this page said the opposite, having counted a neighbour's record as ours;
that is written down here because a page that hides its own corrections is worth less than one that shows
them. The invitation is unchanged in shape — one command, one artefact — and now states the zero plainly.

## What this page is not

It is not a certificate, a ranking, or a comparison result. It is the same table we would want an outsider to fill in about us — published early, so that when a row is wrong, someone can say so in an issue and the machine will answer them.
