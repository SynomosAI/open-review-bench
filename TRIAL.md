# Trial: we use it ourselves for a week before inviting anyone

Decision on 2026-12-01: this is not released to outsiders yet. It gets used by us first, for five working days, and every day's use is written down. A bench that breaks on its own first ten sentences has no business asking a stranger for theirs.

## The week, one action per day

| Day | What we do | What we want to see |
|---|---|---|
| 1 | Take one real thing we cannot fully evidence, write it as one sentence, open an issue | does `Echo` land on a card we agree with, or say `HUMAN`? If `HUMAN`, is the three-column ask correct? |
| 2 | Ask for a subject we know exists (`骨架:核心不变量`, `运转:CI`) | does the command it prints actually rebuild that history, unchanged? |
| 3 | Write a sentence that should be caught and is not | is the miss a keyword gap (a card fix) or a limit of string matching (a wording fix)? |
| 4 | Try to break it: blank body, one word, a huge pasted text, a link dump | does it still answer once, and never invent a verdict? |
| 5 | Read every page as if we had never seen it: README, TRY, STATUS, FORMATS, docs | where do we have to already know something the page never says? |

## The log (one row per day, in this file)

| Day | sentence used | what came back | wrong? how | fixed? commit |
|---|---|---|---|---|
| 1 | `本台可以承接 W3C VC Data Model 2.0 的一致性测试套件` | `HUMAN` — the three-column ask (object / where the evidence sits / how far you can go), plus "this creates no record" | not wrong, but it exposes a real hole: no card is about *hosting or being judged by an upstream suite*, so every sentence like this must fall to `HUMAN`. The most common outward claim we make has nowhere to land. Written down, not fixed (it needs a new kind of object, not a keyword) | open, see below |
| 2 | subject `骨架:核心不变量`; asked whether the command it prints actually rebuilds that history | first rebuild printed `dossier.json sha256 7bfcefd2…`; a second rebuild printed `sha256 46e04c15…` — **the same history, two different digests** | yes, and it was our most load-bearing kind of wrong: the dossier stamped itself with the wall clock (`generated_at = now`), so every rebuild hashed differently. A digest nobody can reproduce is not evidence; "your numbers must match ours" was false for the one artefact that carries the numbers | **fixed in code, same day**: `generated_at` replaced by `as_of` = the newest record's own timestamp, so the file is a function of its contents only; `acceptance.py` now rebuilds twice and refuses to pass if any of `dossier.json` / `dossier.md` / `DOSSIER.sha256` differs by one byte |
| 3 | put the repository itself on the bench: took the public tarball as a stranger would, in an empty directory, and ran every command the front page tells a reader to run | the front page said `37 python scripts, 67 pages`; the copy a stranger gets has **29 scripts and 57 pages**, and `python panorama.py --check` failed there. Two smaller things fell out: `pins_fetch.py --fetch` gave up after one dropped connection, and the `--check` failure said nothing about *which* number was wrong | yes, and of a specific kind: the page was describing **our working copy**, not **what a reader receives** — scratch files (eight `_patch_*.py`, `out_demo/`, `import/report_*.md`, four local notes) were being counted. A front page that overstates the repository is the same failure as a digest nobody can reproduce, only easier to notice | **fixed, same day**: counts now ignore local-only folders (anything starting with `_` or `.`, plus `out*`, `imports`, `import`, `uc30`, `fixtures`), the imported-plan report no longer counts, `--check` now prints the disagreeing line and the live numbers, `pins_fetch.py` retries three times while the fingerprint stays the only acceptance condition. A 23rd CI step (`python panorama.py --check`) now runs in a fresh clone, which is where the drift was invisible before. CI 23/23 green at `f0628f0`; stranger copy 8/8 steps rc=0. Same day, later: the same test showed three English pages (`CONTRIBUTING.md`, `PRIVACY.md`, `ROUNDS.md`) existed locally in the **pre-split** versions — `d80c14f`/`02ddc52`/`ea21d28` had moved the Chinese out and shortened them, and our working copy had never been refreshed, which is how the counts drifted in the first place. Local copies replaced with the repository's; the outward list is now declared at 54 pages, 39 URLs, 48 commands, with CI refusing to pass when the two disagree |
| 4 | eight degenerate inputs through the matcher: empty, whitespace only, one word, a 120 000-character paste, a 120-link dump, control characters, a Chinese sentence with an emoji, a pasted yaml block | every case exited 0 and printed exactly one shape: `EMPTY` for empty and whitespace-only, `HUMAN` for the other six; slowest was the 120 KB paste at 0.66 s; no reply contains a verdict word | two things wrong, neither of them in the matcher itself. (a) The CLI prints an internal state (`unknown`, `unknown-empty`, `unknown-human`) while `reply.md` heads with a shape (`GAP`/`SUBJECT`/`HUMAN`/`EMPTY`), and no page said the two vocabularies differ - my first harness read stdout, found no shape in any of the eight answers, and would have reported eight failures. (b) `--out` defaulted to `.`, so a stranger running `python probe.py --text "..."` from the repo root got `reply.md` and `probe.json` dropped into the tree - the same class as day 3's "the tool writes into the tree". | fixed same day: both vocabularies and their mapping (`unknown-human` is `HUMAN`) are written in the docstring, `--out` now defaults to empty and writes nothing unless asked, and the harness reads the first line of `reply.md` instead of stdout. Re-run: 8/8 exactly one shape, worst case 0.66 s, no files left behind |
| 5 | read the front pages as a stranger: README, TRY, STATUS, FORMATS, PANORAMA, OUTREACH, docs/pins, docs/filing-a-worksheet | two claims I expected to be missing were present and correct - the Python floor (3.10+, tested 3.13) and the one optional dependency (`cryptography`, only for signing); what was missing was the status | two gaps. (a) The front page never said the bench is **in trial and not released**: `TRIAL.md` existed, but only PANORAMA mentioned it, as a bare code span, so a stranger reading README would believe this is an open service and that issues are answered as a service. (b) No page said where output goes or that `out*/` is disposable: a reader saw `--out dossier/out/core` and had to infer it. | fixed same day: README now opens with a dated status block in both languages (`in trial, not released ... days 1-4 logged, day 5 blank, no review requests taken on anyone's behalf`) linking TRIAL.md, and TRY now says outputs go only to the `--out` you name and that anything under `out/`, `out_nine/`, `out_demo/` is gitignored scratch. Exit condition of the week is met on paper: five rows filled, every `wrong? how` addressed by a commit or a written reason |
| 6 | close the last of AIP's four narrowing dimensions: make budget a finding instead of a note that says NOT CHECKED | does a chain whose money grows get caught, and does anything get caught that should not be? | two things wrong, one of them by design. (a) In AIP a budget is `{currency, ceiling}`, not a number; my first plan compared the ceilings and would have passed a hop that went from EUR 25000 to USD 9000 - a different currency is not a smaller budget. Fixed by counting such a pair as *not comparable* rather than guessing, and printing the count. (b) **Eight places in the repository said "six"**: the docs page title, the AIP table row, the JSON notes, `ats/ats.md`, `ats/pics.md`, the PDF generator's three sentences, the acceptance message and the CI step name. That is the fourth time a number owned by code went stale in prose, so the ledger entry is the pattern, not the number. | fixed same day: `budget_widens` added (ceiling rises, disappears under a parent that stated one, or changes currency), `aip-budget-widened` is the third AIP chain, selftest 21 -> 26 checks; every "six" re-read by grep rather than by memory; PDF rebuilt from the generator (`--check` identical) | same day, pushed, CI 26 steps green |
| 7 | take a stranger's own two-hop record and let it narrow the expiry, but write the second date unpadded (`2027-3-31`) | is a chain that clearly narrows reported as widening? | yes, and it was our **worst kind of wrong**: a false finding on a lawful record. `expires` was compared as text, so `2027-3-31` sorted after `2027-06-30`; anyone bringing a hand-written record would have been told their narrowing was a widening, and the answer would have looked confident. | fixed same day: dates are parsed to calendar days (`2027-3-31` = `2027-03-31`), a child date that is not a date cannot be shown to narrow and is reported rather than guessed, a parent date that is not a date is counted and not compared; selftest 26 -> 30 checks | same day, pushed, CI green |
| 7b | while fixing it, check what `datetime.date.fromisoformat` actually accepts | does the stdlib call do what the fix assumes? | no: it refuses `2027-3-31`, so my first fix was a no-op and the selftest caught it before the push - the second time this week that a selftest, not my reading, found the mistake | kept a small explicit `YYYY-M-D` parser with the values validated by `date`; the docstring says why the stdlib call is not used | same day |
| 8 | same test one field over: hand-type a lawful record where the second hop's scope is `" read "` and its `follows` is `"h1 "` | does a space produce a finding? | yes, two: `order_undeclared` **and** `scope_widens` on a record that says exactly what it means. Same class as day 7, different field - text shaped by hand, compared as bytes. | fixed same day: ids, `follows` and scope entries are trimmed before comparison; empty scope entries are dropped and counted; case is deliberately **not** trimmed, because `READ` and `read` may be two permissions, and that stays a finding (a selftest asserts it). selftest 30 -> 33 checks | same day, pushed, CI green |
| 9 | point the first hop's authority at an HTTP policy link | does the most natural way to cite a policy document pass? | no - `authority_not_resolvable`, because the rule was a four-item prefix whitelist (`urn:`, `did:`, `org:`, `ext:`) rather than a rule about references. A stranger with a web link and a stranger with a clause number were both told their record points nowhere. | fixed same day: any URI scheme counts as absolute; a bare label still does not, because it is spelled exactly like a hop id. The widening is disclosed in `docs/delegation.md` as a change of judged criteria on 2026-12-02. selftest 33 -> 36 checks | same day, pushed, CI green |
| 10 | ask for the same answer twice, once as text and once as `--json`, on a record with one empty scope entry | do the two outputs of one tool agree about what was checked? | no, and this was the quiet kind: `--json` said `"clean": true` while the text said *1 empty scope entry was dropped*, and `notes` was `{}` for every file that was not an AIP chain. A consumer reading JSON would believe everything was compared. A bench that hides its own blind spots from programs is worse than one that hides them from people, because the program is what gates a merge. | fixed same day: `notes` is now always the list of counts of what was not compared, in both outputs; selftest 36 -> 40 checks, one of them asserting `notes` is all zeros when nothing was skipped | same day, pushed, CI green |
| 11 | give two hops the same id (`h1` twice) in an otherwise lawful record | does an ambiguous record come back clean? | yes - `no finding on these seven invariants`, while `authority: "h1"` could point at either hop. Every comparison still matched, because matching is not resolving. This is the third kind of wrong this week: not a false finding, not a stale number, but **an ambiguous record waved through**. | fixed same day: a reused id is `authority_not_resolvable` on the second hop, counted as `duplicate_hop_ids` in text and JSON; selftest 40 -> 43 checks | same day, pushed, CI green |
| 12 | close the inconsistency day 11 left: write `"max_depth": "2"` on a three-hop chain | does the same habit (a number in quotes) get the same treatment in every field? | no - the budget ceiling `"25000"` was read as a number, while the depth limit `"2"` made the whole file **unreadable** (`exit 3`, "non-integer max_depth"). Not a wrong answer, but a door that only opens for people who happen to type JSON numbers. | fixed same day: `max_depth` accepts an integer or a numeric string and a three-hop chain against `"2"` is now `depth_exceeded` rather than a refusal; a word is still refused rather than guessed. selftest 43 -> 46 checks | same day, pushed, CI green |
| 13 | take the sentence every strategy deck ends with - *this is independently reviewed* - and try to put it in `claims/claims.json` at E3 | does the ladder hold, or does a letter raise a level? | Two of the three refusals were right on the first run, and **one was silently wrong**: the selftest case meant to prove *a refused claim that has quietly become supportable is flagged* passed while proving nothing, because the fixture filed the receipt under `x` and the refused entry was `r`, so no reviewer was ever matched. A test that cannot fail is the same defect class as a digest nobody can reproduce - it was the second time this week a selftest, not my reading, was the thing that had to be fixed. | fixed same day: E2 without a command refused, E3 without an independent receipt refused, a maintainer's own name not counted as an outsider, E4 requiring two distinct reviewers, and the fixture corrected so the promotion check actually bites; 12 checks | same day, pushed, CI green |
| 14 | file a receipt that says *independent*, with seven of the eight fields and no `coi` | does the ladder refuse a receipt whose conflict of interest is simply missing? | it refused, correctly - but the same run exposed the mirror-image defect: a receipt with all eight fields and no legacy `kind` key was **not counted**, so a claim that had real outside evidence would have stayed at E2 forever. Two names for one fact (`kind` vs `independence`) is the fourth appearance of the same class this week, and this time it failed in the safe direction, which is exactly why nobody would have noticed. | fixed same day: the eight receipt fields are validated (`coi` blank = omission, refused; `none declared` = declaration, accepted; `self-review` / `second-run-by-us` / `maintainer` counted as receipts but not as independence), `reviews_for` accepts either vocabulary, counts go through one helper; 16 checks | same day, pushed, CI green |
| 15 | put a six-label mapping column on the delegation table in `COMPETITORS.md` | does the page that describes who is ahead of us survive being read closely? | no: while adding the column I read the sentence above it and found it said **two more invariants on 2026-12-02** - the repository has had three since `budget_widens` landed, so the page an outsider reads had been under-counting our own invariants for two days, on the one page dedicated to telling strangers how far behind we are. Fifth time a number owned by code went stale in prose; the first time it happened on the competitiveness page, where a wrong smaller number flatters us. | fixed same day: both language versions now say three, and each of the six rows carries one of the six labels (**Partial** twice, **Conceptual** three, **Unsupported** once - OpenFGA is a runtime decision engine, not a record reader, so nothing of ours maps onto it); the label is a reading and the page says so. | same day, pushed, CI green |

## Rules during the trial

1. **Every defect gets fixed before the next day's test**, not batched into a release. The point of a week is to leave no known defect behind.
2. **A defect we cannot fix in a day is written down here** with the reason, so the release decision is made with it visible.
3. **Nothing goes to an outsider until day 5 is clean** — including the outbound drafts, which stay unsent.
4. **Readership stays zero during the week**, and that is fine: this week is for finding our own breakage, not for looking popular.

## Defects carried, not fixed (rule 2)

| found on | defect | why it is not fixed | cost of releasing with it |
|---|---|---|---|
| day 1 | a sentence about *hosting or being judged by an upstream test suite* always returns `HUMAN`, because the 19 cards are about fields of an assurance case, not about capability claims | fixing it means a new object class (an asset claim) and that is a design decision, not a keyword edit | an outsider asking "can you take the W3C suite" gets a three-column ask instead of an answer; the bench looks like it does not know its own inventory |
| day 3 | the stranger-copy script we keep beside the repository runs eight commands, the workflow runs twenty-two; a defect that only shows up after the steps it skips (the import tool writing a report into the tree) was invisible to it and only CI caught it | closing it means running the whole workflow locally, which needs a Linux shell and the same pip step; on this machine that is a second toolchain to keep true | our "a stranger can run it" claim rests on a script that is a subset of CI, and the gap between the two is exactly where something can hide |

## Additions made inside the trial window (disclosed, not counted as clean)

The freeze below says this week adds no tools. That was broken four times, on this date, by
things this repository now ships:

| added | what it is | why it was not deferred |
|---|---|---|
| `delegation/chain_check.py` | four invariants on an AI-to-AI delegation record | the case came from a real conversation about agent-to-agent authorisation, and a bench with no answer for it was missing the case people actually ask about |
| `ats/` | test purposes, a PICS-style declaration, a two-page attachment | the delegation invariants needed a shape a laboratory could adopt |
| `interop/filed.py` + `FILING.md` | the channel an outsider files a line through | before it, `interop/filed.jsonl` was 0 bytes with no stated rules |
| `pins_fetch.py` | rebuilds the five pinned texts from public URLs and their hashes | the last `SKIP` in `acceptance.py` was only un-runnable for people who were not us |
| `claims/` | five evidence levels, the claims we make, and the ones we refuse to make | an outside reader kept asking *which of these sentences is evidence and which is aspiration*; a ladder in prose would have been another aspiration |

The honest reading: the trial is running while the thing under trial keeps changing. That is a
weaker trial than the one described above, and the release decision should be read with it.

## Exit condition for release

- five log rows filled, every `wrong? how` cell addressed either by a commit or by a written reason;
- one full acceptance run (`python acceptance.py`, 22 stations) green on a clean copy of the repository,
  *including* the stations that need `python pins_fetch.py --fetch` first;
- the day-5 reading pass produces no "I would not have known this" note left unanswered.

## day16 - the attacks named, and a scheduler that does not exist

Landed: `gaming/vectors.json` plus `gaming/vectors.py`, CI step 18. Ten attacks that would make
this bench look better than it is; six have a detector that is a real file and a real command,
and four (g6 `_`-prefix counting, g7 username-based outsider, g8 contribution padding,
g9 no held-out tests) are published as **nothing today** with the cost written out. The check
refuses a row that cites a check that no longer exists, so "we catch it" cannot point at nothing.

Carried defect: doc 15 proposes a unified task pool with priority, cost, budget and stop
conditions across nine projects. What exists here is one line of that: `budget_widens` in
`delegation/chain_check.py` refuses a chain whose budget or depth was widened without approval.
That is a budget rule for a chain of delegated steps, not a resource budget for a set of agents,
and there is no pool, no priority order, no capacity, and no second project in this repository to
schedule against. Nine projects, one maintainer, one work copy: the scheduler is the person.

## day17 - the ask became checkable, and a page our own count does not see

`outreach/letter_check.py` imports the real validator and runs it over the receipt printed in the
review request. First run: the letter asked for `"independence": "outside"`, which is not in the
vocabulary (`independent`, `self-review`, `second-run-by-us`, `maintainer`). A stranger following
the letter exactly would have had the receipt refused. Fixed, and now CI step 24 fails if the
offered example and the validator ever disagree again.

The invitation is now reachable from the repository itself: a section in `README.md`, and an issue
form at `.github/ISSUE_TEMPLATE/review-invitation.md` for a reviewer who would rather open the
conversation than wait to be asked. Nothing has been posted anywhere; no recipient is named.

Carried defect, and it is the same family as g6: `panorama.py` skips directories whose name starts
with a dot, so the issue form is a page a stranger reads and our published page count does not see.
Page count stayed 66 while the tree gained a page. Not fixed here, because fixing the skip rule
recounts every published number; recorded instead.


## day18 - the page about our surface stopped being hand-typed

`docs/outward.md` is the page a stranger reads to learn how much of this repository is aimed at
them. It said 54 pages. The surface was 62. The page that describes the surface understated the
surface by eight pages - and it did so while claiming the numbers came from the check.

Fixed at the root, not at the text: `outward_check.py` now writes that page from the same derived
data it verifies, and `--check` fails when the file and the render disagree. Editing the page by
hand turns CI red on the next run.

What this cost: `outward_check.py` is a bound deliverable under R8, so changing it failed
`requirements/requirements.py --check` immediately, quoting the hash it had on review. Re-binding
required `--resign R8 --why ...`, and the reason is now a line in `requirements.json` rather than
something said in chat. That is the mechanism doing its job on its own author, which is the only
test of it worth recording.

Still not true: two other pages (`docs/delegation.md`, the gap-card counts) were corrected to match
running scripts the day before, and neither is generated. The number guard covers three facts out of
roughly thirty prose numbers, so "our prose numbers are right" remains false as a general claim.


## day19 - three counts, three scopes, and the Chinese page that never got the fix

`panorama.py`, `outward_check.py` and `zh_cover.py` each count pages, and they disagreed by up to
five. Two of the three skipped every directory starting with a dot, which meant the issue form a
stranger can fill in was invisible to two counts and, from day17, recorded rather than fixed. The
skip rule now excludes `.git` only. Pages move to 67 (panorama) and 66 (zh coverage); the surface
list stays at 62 by choice, because the `ats/` markdown twins and the `.github` templates are not
pages we point a stranger at.

The differences are now a declared artefact, `docs/counts.json`, and `docs/number_check.py` fails
if the sets stop differing exactly as declared - a page entering or leaving a scope is a check now,
not a silent drift in a published number.

`docs/delegation.zh-CN.md` still said the checker ran 21 checks. The English page had been corrected
two days earlier and the Chinese one was not touched, which is the ordinary way a bilingual pair
diverges. `README.md`'s Chinese line still said the gap cards run 7 checks. Both fixed, and both
facts are now guarded in the number check, so the guard covers the Chinese pages rather than the
English ones only.

`zh_drift.py` then reported 1 pair of 22 with different shape: the Chinese invitation letter was
missing `Proposed source` and `Contact`. Written; the reading is 20 same / 0 differ / 2 bilingual.

None of this is verified by anybody outside. It is four counts that now agree with their own scripts,
which is a weaker statement than "the numbers are right".


## day20 - the gap cards stopped being prose

Last group of hand-typed counts: "19 gap cards" and "2 covered / 9 analogous / 8 undecidable"
appeared on five pages in seven phrasings, including `docs/coverage.md` stating the same three
numbers three separate ways - a title, a table, and a total. The guard now reads them out of
`gap-cards/gap_cards.py --selftest` and requires each page to contain the computed phrasing. Sixteen
facts are guarded; every one of them is a number a command settles.

Proof that it bites, done here and not asserted: changing one "2" to "3" in `README.md` made the
check print `FAIL gap_split: README.md does not contain the computed value ...`; reverting made it
pass again. That is a self-inflicted red run, which is the only kind I can produce without an
outsider.

What is still prose on these pages, and will stay so: judgement sentences, dates, links, counts of
things no script enumerates. The guard's own limit is written into its output: it covers facts a
command can compute, and claims that "our numbers are right" beyond those sixteen remain false.


## day21 - the door, and what happens when I try to walk through it myself

day17 made the ask checkable; it did not make the receipt acceptable. A stranger pasting the line
from the letter would have been trusting that we would take it, and taking it would have been a
sentence in an issue. `receive/ingest.py` now exists: it validates the receipt against the same
validator that decides evidence levels, refuses blank fields, refuses an independence word outside
the four we use, refuses a self-declared example, refuses a duplicate, and refuses a receipt signed
by an account that maintains this repository.

Tested by attempting the cheat: I wrote a receipt for claim R7, filled every field correctly, and
signed it `stevenzhao07`. The door said:

    REFUSED _tmp_selfreceipt.json
      stevenzhao07 maintains this repository, so a receipt from that account is not independent

Then the file was deleted and the ledger checked again: 0 receipts. The refusal is the whole point;
an entry rule that I can satisfy proves nothing.

What this still does not do: it cannot tell whether a reviewer is who they claim to be, and it
cannot make R7 `VERIFIED` without an actual person. The commit being reviewed lives in the free-text
`scope` field, so a receipt can be complete and still not say which commit it was about - a weakness
named in the script's own docstring rather than fixed by inventing a ninth field the letter does not
ask for.

Readings: 46 scripts, 45 counted by panorama's own rule, 38 CI steps, 0 receipts, 0 VERIFIED.


## day22 - the invitation left the repository, and only as far as its own issue list

Until today the letter's status block read `Status: DRAFT / Submission record: Not submitted`, which
was true and also useless: the ask had never left the page it was written on. Issue
https://github.com/SynomosAI/open-review-bench/issues/12 now carries it, posted from the repository's
own account into the repository's own issue list. No third-party site, no named recipient, no address
of anyone who did not ask for it.

Making that a checkable fact required changing the state vocabulary rather than the sentence:
`outreach_check.py` now accepts two states - `Status: DRAFT` with a submission record, or
`Status: SUBMITTED <date>` with an issue link in this repository - and refuses a SUBMITTED letter with
no link, a link to some other repository, or a date that does not parse. Nine self-tests, three of
them about that state alone. What it cannot check: whether the issue is still open, or whether anyone
reads it. Reachability is not the same as being seen.

Adding the rule immediately caught another letter: `outreach/FG-TIDA-input-draft.md` declared DRAFT
with a submission record that named no record. The rule was relaxed to accept "No TIDA document
number", because that is what a filed-through-a-group draft honestly says; the general point stands.

The surface grew by one URL, the issue link itself, so the declaration moved from 43 to 44 URLs and
the generated page followed without being retyped.

Still zero: receipts, VERIFIED, ACCEPTED. An issue is an ask, not a review.

Two CI steps went red on the way (#610, #611, #612) and neither was a surprise in the end: the
probe receipt still covered 43 URLs while the surface had become 44, and the coverage table had gone
stale behind two edits to a bilingual page. Both are the family this repository keeps meeting - a
generated artefact outliving the thing it was generated from. Fixed by rerunning the generators
(#616 green, 38 steps). The coverage check now prints the first differing lines instead of only
saying "out of date", because a failure that names nothing costs a round trip.

## day 23 - where the same question is already being asked

Today the bench got a page it did not have: `docs/orgs.md`, six rows on standards work that asks a
question this repository also asks. Three of the six are closer than expected. FG-TIDA's terms of
reference ask for "machine-readable trust metadata" and "evidence criteria at each stage of the trust
lifecycle" and "a common way for a government system to check an agent's authorization before
allowing it to act" - the last of those is the same sentence our chain reader is a refusal to answer
badly. WIMSE has already run a session titled around requirements, test vectors and implementation
results for cross-organisational agent delegation, and one of its slides reports an independent
implementation finding a bug in approval reuse. AIVS, a W3C community group started this year, opens
by saying there is no agreed way to prove what an agent did, in what order, and whether the record
was altered, verifiable without network access - which is our premise with different nouns.

None of that is a relationship, and the page says so in its own section. What is new and checkable is
narrower:

- `interop/orgs.json`, six rows, and `interop/orgs_check.py` (8 self-tests) refusing a row whose link
  is not in the declared outward surface, whose status is not one of read/requested/unreachable,
  whose command does not exist, whose `asks` is too short to be a statement of what they want, or
  whose text contains a boast. CI step 39.
- One measured negative, from reading rather than supposing: AAT's example expresses constraints as
  nested objects (`constraint_type` / `values`), and our dialect reads flat string sets, so their
  example does not parse into ours. That is the only row where the gap was settled by trying.
- One honest unreachable: the specification link in the AIVS group's launch message did not resolve
  on 2026-12-02 (`raw.githubusercontent.com/bkauto3/Conduit/main/spec/AIVS.md`), so the row records
  the announcement, not the spec. Reading it is the next stack of work.

Numbers moved: outward surface 62 -> 63 pages, 44 -> 50 urls; scripts 46 -> 47 (39 out of scope with
stated reasons, 8 governed); panorama 46 scripts / 68 pages. 22/22 stations, 0 broken links, 16
retyped facts still agree.

What is still not true: no submission to any of the six, no reply from any of them, no external
receipt in the ledger, and the receipt file is still 0 bytes.

## day 24 - the one gap that was settled by trying

`interop/parse_probe.py` was the only item worth doing next from day 23's list, so it is what day 24
is. It takes the two AAT payloads from the draft (§3.6.1 root, §3.6.2 derived), transcribed by hand
into `interop/samples/` with the section number and the fetch date on each, and runs them through our
own reader. Eleven self-tests, CI step 40, `--check` compares the regenerated JSON against the file.

The result is not the flat "does not parse" the page said yesterday. It splits in two on the same
object:

- tool set: root authorises `read_file` and `search_index`; derived carries `read_file`; our subset
  comparison settles it and names `search_index` as the tool the child dropped. Decided, and
  recomputed by anyone who runs the command.
- argument constraints: `path` is `one_of` over two values in the parent, `exact` over one in the
  child, nested two deep. Our dialect wants `tools` to be a list of identifiers per hop and models
  no argument at all, so `one_of -> exact` is outside anything we can decide. The probe reports
  `ours_can_decide_argument_subsumption: false` with the reason.

That is the whole finding, and it is worth more than a page of adjectives: on two published objects,
we can answer which tools and cannot answer which arguments. It also fixes yesterday's overstatement
on `docs/orgs.md`, which is why the page was edited rather than left alone - the AAT row said the
nested constraints "do not parse into our flat dialect", and that was true and too coarse.

Numbers: 63 pages, 50 urls, 53 commands (the probe added one command); scripts 47 -> 48, 39 out of
scope with reasons, 8 governed; 22/22 stations, 0 broken, 16 facts agree.

Still not true, unchanged: no submission, no reply, no external receipt, ledger still 0 bytes, and
this probe judges nobody's specification - it only says what our reader can and cannot do with it.

## day 25 - the first place where being strict is wrong

Day 24 left one item: does AIP's example go through the reader the way AAT's did. It does not, and the
answer is worse for us than "unreadable".

The sample is a two-link chain built to AIP-02 section 3.1's field list, not copied from an example in
the draft: L0 permits `tool:*` and `budget_ceiling` 500 cents, L1 narrows to `tool:search` and 200.
Section 3.4 says an ancestor wildcard permits a narrower literal, so that hop narrows, and their V4
walk should pass it. Ours does not:

- our loader refuses the links outright - `a hop has no id`. AIP defines no hop identifier; it
  establishes order by signature chaining and by `issuer(Li) == delegate(L(i-1))`.
- after adding only the four fields our dialect demands and nothing else, our checker returns
  `scope_widens` on that hop. That is a false finding, produced by our reader, on a chain their rules
  call correct: our comparison is literal set membership and has no wildcard rule, so `tool:search`
  under `tool:*` looks like an addition.
- the budget pair is never compared. Their ceiling is an integer number of cents, currency agreed out
  of band; our checker demands a currency string first. Rather than invent a currency, the probe
  reports that no comparison was made.

Eighteen self-tests now, seven of them about AIP, one of which exists to assert that we call the
finding our own false positive rather than a defect in their draft. `docs/orgs.md` was edited again,
for the same reason as yesterday: the AIP row said our seven are a weak subset of section 3.4, and the
truer sentence is that our reader is wrong about one narrowing their rules allow.

Numbers unchanged from day 24: 63 pages, 50 urls, 53 commands, 48 scripts, 22/22 stations, 0 broken,
16 facts agree.

Still not true: no submission, no reply, no external receipt; and this probe still judges nobody's
specification - it only reports what our own reader does with two of their objects, one of which it
gets wrong.

## day 26 - the row I had called unreachable

Yesterday it was `unreachable`: the W3C community group's launch message pointed at
`github.com/bkauto3/Conduit/blob/main/spec/AIVS.md`, and that returned link dead. Two fetches today
(master branch, then the repository page, which robots.txt forbids automated access to) failed the
same way. The specification is not missing, though: it is an individual Internet-Draft,
`draft-stone-aivs-01`, on datatracker, and reading it took one request.

So the `unreachable` was our reading failure, and `docs/orgs.md` now says so. What replaced it is a
comparison that folds into arithmetic:

- their audit row is seven named fields hashed as canonical-JSON sha256 with `prev_hash` inside the
  hashed input; our ledger row supplies three of the seven by name (`kind`, `at`, `prev`) and has no
  `row_id`, `session_id`, `tool_name` or `cost_cents` at all. Same primitive, different field lists,
  not interchangeable, and the probe refuses to convert rather than invent a session id.
- their AIVS-Micro is six fields and its `signature` may literally be `unsigned`; our eight-field
  receipt overlaps it in nothing, because our schema has no signature field to leave empty. Their
  unsigned case is the only case we could ever occupy.
- their section 9.2 lists truthfulness, origin integrity, timeliness, key authenticity and
  non-repudiation as what the format does not prove. We did not have to be told that; it is our E0-E4
  distinction, arrived at from the other side.

`interop/aivs_probe.py`, 10 self-tests, CI step 41, `interop/samples/aivs-spec-fields.json` carrying
the section numbers it was transcribed from. My first self-test run asserted two supplied fields and
five absent; the probe said three and four, and the assertion was corrected to match the arithmetic
rather than the probe being bent to match the assertion.

Numbers: 63 pages, 51 urls (the CG link went in, one came out), 53 commands; scripts 49, 39 out of
scope with reasons, 8 governed; 22/22 stations, 0 broken, 16 facts agree, 36 of 36 CI commands
portable.

Still not true: no submission, no reply, no external receipt, ledger still 0 bytes; and this is still
not conformance - we have no AIVS verifier, we only typed their field lists and compared sets.

## day 27 - the diff table, and the section that says we cannot grade it

The last item on day 23's list was the machine-readable difference between our seven findings and
WIMSE's rules. It exists now: `interop/wimse_diff.json`, checked by `interop/wimse_diff.py` (9
self-tests, CI step 42), twelve rows against `draft-asor-wimse-agent-delegation-chain-00` section 4.2
(five subsumption conditions) and section 6 (eight verification steps).

The arithmetic, which the checker recomputes rather than trusting a sentence:

- 3 strong: scope narrowing, monotonic expiry, bounded depth - same question, our instrument weaker.
- 1 partial: budget - they have five typed constraint types and fail closed on unknown ones; we have
  one numeric ceiling in one currency.
- 3 different instrument: who delegated, which hop this follows, whether the authority resolves. They
  answer with signatures and a parent byte-commitment; we ask the record to declare the fields.
- 5 theirs only: holder binding, status-list revocation, request authorisation, fail-closed unknown
  constraints, and seven adversarial vectors.

Two structural decisions, both of them refusals:

- the finding names are read out of `delegation/chain_check.py` at check time, not retyped into the
  table, so a finding renamed in the module and not here turns the CI red instead of drifting;
- the table carries `who_could_settle_this`, naming an outsider who knows the draft and has not read
  our table, and listing what we do not claim (priority, equivalence, conformance, that any of their
  seven vectors passes). The checker refuses a table that has nothing to say there.

Numbers: 63 pages, 51 urls, 53 commands; scripts 50, 39 out of scope with reasons, 8 governed; 22/22
stations, 0 broken, 16 facts agree, 37 of 37 CI commands portable.

Still not true: no submission, no reply, no external receipt, ledger still 0 bytes; the diff is a
reading of their text by the party that benefits from it, and only an outsider can say whether the
three rows marked "same question" are fair.

## day 28 - the comparison page, held to its own data

`competitors/rows.json` had been sitting there since the competitors page was first written, with
`competitors/check.py` never built and a real defect in the page: the table declared four columns
and every row carried five cells, one of them empty. AIP and AAT had no links at all, and both said
they were read on 2026-12-01 while the data said 2026-12-02.

The checker now holds the page and the data together, and the first run found exactly the two rows
the summary said it would:

- every row's URL must appear on exactly one page line, and that line must carry the row's read date;
  AIP and AAT failed both, and were fixed by adding the links and moving the date;
- the label and every per-finding mapping must come from the six-word vocabulary, and every finding
  named must be a finding of `delegation/chain_check.py`, read out of the module at check time;
- `verified_by` must be exactly `us`. No author of these six works has read this table, so any other
  value would be a claim we cannot make.

The header/body mismatch was fixed by deleting the empty cell rather than by widening the header, because
the empty cell was a column nobody could fill: "how our seven map" is already the label column.

9 self-tests, CI step 43. Numbers: 63 pages, 51 urls, 53 commands; scripts 51, 39 out of scope with
reasons, 8 governed; 22/22 stations, 0 broken, 16 facts agree, 38 of 38 CI commands portable.

Still not true: this checks the page against the rows, not the rows against the works. Every label in
that table is still our reading, taken on a stated date, with nobody from AIP, AAT, Biscuit, Macaroons,
OpenFGA or RFC 9396 having seen it.

## day 29 - the door, and the only comment on it is ours

Every remaining item in this repository was, by day 28, something a command could settle. So the
one thing worth doing today was to look at the door instead of building another gate: read the state
of issue #12, the single request for an independent run.

It is open. It has exactly one comment (2026-12-02, 01:57 UTC), and that comment is written by the
repository's own echo bot - a string match against the gap cards which prints, in its own footer,
"not a review, not a verdict". Watchers zero, forks zero, stars one.

That is now stated on `STATUS.md` under "The one invitation, and who answered it", with the part that
matters more than the count: a zero produced by silence is not evidence that the work was read and
rejected, and this page cannot tell those two apart. Saying which one it is would require a person.

No new script, no new number, no tightened claim. The repository's own checks are unchanged: 0 broken
links, 22/22 stations, 16 retyped facts agreeing, and zh-drift regenerated because a page changed.

What is now true that was not true this morning: the bench can point at the door and at the fact that
only its own echo has spoken through it. What is still not true: that anyone outside has run the two
commands, that any receipt exists, that any of the six standards efforts has read the tables about
them, or that the labels in the comparison page mean what an outsider would mean by them.

## day 30 - the copy we test must be the copy we publish

Four reds in a row came from the same cause: a file existed here and never went up. `rows.json` was
referenced by its own checker and absent upstream; a regenerated `PANORAMA.md` was not pushed; a new
`STATUS.md` row pushed the command count from 53 to 54 without regenerating `outward/surfaces.json`.
Each gate caught the next one - which is the gates working - but always after the push.

So today's one thing is `publish_parity.py`: one fingerprint per published file, taken from GitHub's
own blobs, with CRLF normalised to LF. 10 self-checks, CI step 44.

What the hand run found, before the tool existed:

- 66 apparent differences, 63 of them nothing but CRLF. A checker that reports line endings would
  have buried the real rows - which is why normalisation is in the tool, not in the reviewer's eye.
- Of the three that remained, `acceptance_report.json` was also only line endings. The two real ones
  were `FORMATS.md` and `.github/workflows/triage.yml`, and **the published copy was newer than
  mine**: upstream had the concurrency guard, the one-reply-per-issue check, title+body merged, and
  the live-evidence table. Pushing my copy would have been a regression. Pulled instead, did not push.
- `.gitignore` was missing `_acc/`, the acceptance run's scratch directory.

Design consequence, stated in the file so it cannot be forgotten: files our own checks rewrite
(`acceptance_report.*`, `PANORAMA.md`, `docs/outward.md`, `docs/zh-*.md`, `outward/surfaces.json`,
`outward/last-probe.json`, `uc30/uc30_report.json`, `import/report_*.md`) are exempt from byte
comparison but must still exist; and the checker cannot verify its own bytes, so it exempts itself.
That is a hole, and it is written down rather than covered.

Two more reds before green, both mine: #718 failed on the front-page numbers because I regenerated
`PANORAMA.md` and did not push it; #723 failed on the surface declaration for the same shape of
reason; #727 failed on the parity gate itself, because the inventory was frozen one commit behind.
The first landing of a parity gate cannot pass - it would have to describe bytes that do not exist
yet - and that is the honest cost of adding it.

Then the machine went offline for about half an hour while the inventory was being refrozen. Python's
urllib to api.github.com started timing out at that point, PowerShell's HttpClient did not, so the
freeze was rewritten to use the latter with a retry per blob (240 blobs, 0 failures). Nothing was
pushed twice; the first push had not happened.

Green: #729 `c217eae`, 44 steps, parity reporting 240 published files, 0 unpublished, 0 missing,
0 changed.

What this proves and does not: the tree tested here is byte-identical to the published tree (modulo
the exempt list above). It does not prove the content correct, does not prove anyone else ran it, and
does not touch the six standards tables.

## day 31 - the finding that was ours

Day 25 recorded that AIP allows `tool:*` on one hop and `tool:search` on the next (their §3.4), and
that our checker called that hop `scope_widens`. We wrote it down as `false_positive: scope_widens`,
said out loud that a stricter reader can be wrong, and left it standing. Leaving it standing is worse
than being wrong once: every chain our reader judges carries the same error.

So today it was fixed at the source, in `delegation/chain_check.py`:

- a trailing `*` is a prefix wildcard: `tool:*` covers `tool:search` and also the narrower `tool:se*`;
- the guardrails are kept and each has a self-check: a wildcard child under a concrete parent is still
  widening, `tool:*` does not cover `domain:search`, `read` does not cover `READ`, and a `*` in the
  middle of an entry is a character (no specification we have read gives it meaning, so we do not
  invent one);
- 48 self-checks became 57, and `docs/delegation.md` plus its Chinese pair now state the new count,
  which `docs/number_check.py` holds to.

The probe's record was not quietly improved: `interop/parse_probe.json` keeps
`was_false_positive_before_2026_12_03: scope_widens` next to `false_positive: null`. A reader can see
both the error and its repair. What still comes back on that chain is one finding, and it is also
ours: `authority_not_resolvable`, because AIP establishes order by signature and issuer/delegate
linking, and we added no hop reference.

R1 was bound to `delegation/chain_check.py`, so it was re-signed with that reason recorded rather than
having its hash refreshed silently; the verdict did not move - nine requirements, still none VERIFIED.

What this changes: our reader no longer produces a finding on a hop their clause list calls lawful.
What it does not change: the budget pair is still not compared (their ceiling is integer cents, ours
insists on a currency string), their links still cannot enter our loader unchanged (no hop id), and
none of their authors has read any of this.

## day 32 - the question we refused to answer, answered on their fields

`interop/parse_probe.py` has said since day 24 that we cannot decide argument subsumption: our chain
dialect has no argument, only a scope entry. That sentence was true and it was also a place to stand
still. The two AAT payloads (§3.6.1, §3.6.2) carry `path` as `one_of` two values in the parent and
`exact` one value in the child. Nothing about that question needs our dialect; it needs their fields
and a subset rule.

So `interop/arg_subsumption.py` (12 self-checks, CI step 45):

- `exact` and `one_of` are read as value sets; a proper subset is **narrowing**, the same set is
  **equal**, anything else is **widening**;
- a parameter the parent constrains that the child drops is widening; a parameter only the child
  constrains is narrowing; a tool the parent never granted is widening;
- a constraint type we have not read comes back **undecided** with the type named - not guessed.

On the two samples it returns `narrows`, one row: `read_file(path)`, 1 of 2 values, recorded in
`interop/arg_subsumption.json` and re-checked every run. The probe now keeps its truthful
`ours_can_decide_argument_subsumption: false` and adds `decided_elsewhere`, so a reader sees both the
limit of the dialect and where the question was answered.

What it still does not decide, written into the module: whether their `one_of` means "these values
only" or an order (we read it as a set and say so), and nothing about signatures, holder binding or
revocation.

Housekeeping that the gates forced, in order: `docs/delegation.md` self-check count (57), coverage
table (53 scripts, 8 governed), panorama (52 by its own counting), surface declaration (54 commands,
40 CI commands portable). Each of those is a number that a script owns; none was typed by hand.

## day 33 - the silent zero

`gaming/vectors.json` g6 said, in our own words: "real and currently open - panorama.py excludes
`_`-prefixed directories from its counts, so a file moved into `_local/` disappears from the numbers
without any check complaining". A bench whose whole claim is that numbers are held to their sources
cannot keep a count it can hide a file from.

So the prefix rule is gone. `panorama.py` now skips only directories declared in
`panorama/ignored.json`, each with a reason, and fails on all three ways the list can lie:

- an underscore directory that is not declared -> `FAIL hidden directory: _hiddenprobe` (tested by
  creating one, and by deleting it again);
- a declared directory that no longer exists -> `FAIL stale directory`;
- a declaration without a reason -> refusal at load.

The counts did not move: 52 scripts, 68 pages, same as before, which is the point - the rule changed
and no number had to be re-explained. What changed is that hiding is now loud.

g6 is marked covered, with `panorama/ignored.json` and `python panorama.py --check` named as what
catches it; seven of ten attacks now have a real check behind them. Three remain null and stay
described: g7 (a receipt filed by username rather than a person), g8 (contribution padding), g9
(self-serving labels).

The first push of this fix went red three times, and each red was a real defect in the fix rather than
in the thing being fixed:

- the vectors selftest asserted *four* open gaps by count; with g6 closed the count became three, and
  the selftest failed. It now names the open ones by id (`g7`, `g8`, `g9`) instead of counting them,
  because a count silently re-derives itself while a name does not;
- step 19 failed because R5 is bound to `gaming/vectors.py`'s hash; re-signed with the reason and the
  verdict left at UNVERIFIED;
- step 39 failed because this machine has `_acc/`, `_local/`, `_remote/`, `out/`, `out_nine/` and a
  fresh clone does not, so my new "a declared directory that is missing is a failure" rule fired on the
  five directories that are *supposed* to be local-only. The list now says, per directory, whether it
  must exist in a fresh checkout (`in_clone`), the stale rule applies only to those, and the walk skips
  `.git` as code rather than as a declaration. Both cases were then re-tested in a copied tree with the
  local-only directories left out: clean, and a planted `_sneak/` still fails.
- and then step 39 failed a fourth time on `FAIL hidden directory: __pycache__`, which is a directory
  CI creates by itself. Bytecode caches and `.git` are now skipped by the walk as non-content, and the
  hidden-directory rule no longer sees them.
- and then step 39 failed again, twice, for two different reasons: the page I regenerated after
  changing the list (`PANORAMA.md` 9 vs 8) was pushed two commits late; and CI writes
  `import/report-*.md` before the count runs, which this machine never has, so the clone counted one
  page more than the repository did. The generated report directory is now declared too
  (`in_clone: false`), and the page was re-generated after the last change to the list, not before it.
Run 782 at `22fcd2a` is green: 45 steps, 45 passed, 0 failed. Recording the sequence because the
count of reds on one change is the honest measure of how much of it I got right first time: five.

That is the seventh time in this repository that a gate caught me on the day I wrote the gate. It is
also the reason the gates exist: the defect was invisible on the machine that had the directories.

What this does not do: it does not stop a file being *added* and counted; it stops one being
*removed* from the count by where it is put. Those are different attacks and only the second is
closed today.

## day 34 - who filed it

g7 said, in our own words: "E3 is decided by checking the reviewer's name against a maintainer list,
which is a username test, not a relationship test. A fresh account passes it."

Closing it means admitting what the old field was: `reviewer` was a string the filer typed. So a
receipt now carries `identity` - `{"basis": ..., "pointer": ...}` - and `receive/identity.py` decides
which bases count:

- `public-key` with a fingerprint (32-64 hex characters);
- `organization-domain` with a domain, no scheme, no address;
- `persistent-id` with an ORCID or a DOI;
- `signed-artifact` with an `https://` page;
- `username-only` refused by name, because that is the shape g7 described.

One pointer on one claim and one scope is one reviewer: a second name filing the same pointer is
refused as a repeat, so renaming does not create a second review. The invitation now tells a stranger
what to write, in both languages, and `receive/ingest.py --selftest` fails if the letter's block and
the validator's fields drift apart.

What this is not: it does not prove the person is that person. It cannot, and the receipt says so -
`checkable`, never `checked by us`. The residue is named in `receive/identity.py`, in
`docs/evidence-levels.md`, and in g7's own note: someone who supplies a checkable pointer while
claiming to be someone else still passes. What changed is that a bare name cannot.

Nine requirements became ten: R10 binds the receipt door to this file's bytes and its own command,
verdict UNVERIFIED - the gate exists, no receipt has come through it. Eight of ten attacks now have a
real check; the two still open are g8 (contribution padding) and g9 (self-serving labels), and the
selftest names them.

## day 35 - a record that counts effects

g8 said: "no contribution record exists to inflate: interop/filed.jsonl is 0 bytes. The risk is that
the first record we do build copies doc 5's count-based taxonomy rather than an effect-based one."

So the first record is built now, before the first filing, and it counts effects. One sentence in
`contributions/ledger.py`: a row is not a contribution; an effect is. The vocabulary is five words -
`text-change`, `test-added`, `bug-reproduced`, `artifact-located`, `record-corrected` - and a filing
that says "was involved" is refused as a label.

Refused by name: an effect outside the vocabulary; an artifact that is neither a path in the tree nor
an `https://` location; evidence that does not exist, so the effect cannot be checked; a second filing
of the same contributor, effect and artifact; a `split_of` parent or child, because a parent and its
parts counted together is exactly the inflation g8 described; an orphan `split_of`.

The printed number is distinct (contributor, effect, artifact) triples, never rows. The ledger ships
empty, so the number is **0** - and `--check` prints that zero with the same voice as any other
number, because zero is a real answer.

Eleven requirements now: R11 binds this file's bytes and its own command, verdict UNVERIFIED, since
the rule is exercised and no effect has yet been filed. Nine of ten attacks have a real check; g9
(overfitting to published tests, with no held-out set and no rotation) is the last one still named
without a detector, and the selftest says so.

## day 36 - mutations they were never shown

g9 said: "there are no held-out tests and no rotation, so overfitting cannot be measured at all; the
twin and lookalike steps catch lookalike *cards*, not memorised answers".

The measurement that does not need a second author is mutation: change the data in ways the checker
was never shown and see whether it refuses. `gaming/mutation.py` mutates the two records whose
checkers are pure functions of the data, and derives the set at run time so it cannot become a fixture:

- every claim raised to E4 with no receipt behind it - 6 mutations, 6 caught;
- every claim with its `command` removed - 6 mutations, 6 caught;
- two claims sharing one id - 1 mutation, caught only after the fix below;
- every hop naming a URN authority losing it - 8 mutations, 8 caught;
- two hops sharing one id, per chain - 7 mutations, 7 caught;
- the first hop deleted, where the recorded finding changes - 5 mutations, 5 caught.

26 must-catch mutations, 26 caught, **0 survived**, plus 2 declared `equivalent` with a reason each
(deleting the first hop of a `dangling-authority` chain leaves its recorded finding in place). An
equivalent mutation without a reason fails, so equivalence cannot become where survivors hide.

The duplicated-claim-id mutation **survived on the first run**, which is the point of running it:
`claims/evidence_levels.py` checked levels but never checked that two claims did not share an id. The
fix is one loop in `check()`, and R2 was re-signed with that reason, verdict unchanged.

Twelve requirements now: R12 binds `gaming/mutation.py`, UNVERIFIED. **All ten attacks in
`gaming/vectors.json` now have a real check behind them** - and that is a statement about having
detectors, not about having survived anything: nobody outside has run these.

What this does not do: it measures two data records, not the checkers' code paths; an "equivalent"
verdict is a judgement a reader has to accept or reject; and a mutation set derived from our own data
is still our own data.

## day 37 - playing the stranger, badly on purpose

The letter asks for two commands and one line. Nobody had checked that the two commands, run in a
clean copy by someone with only `python3`, actually finish. `receive/stranger_path.py` plays that
person:

1. it reads the commands **from the letter's own fenced block**, so the letter cannot drift away from
   what is tested;
2. it copies the tree into a temporary directory with the local-only directories left out
   (`_local/`, `_acc/`, `_remote/`, `out/`, `out_nine/` - none of which exist in a clone);
3. it runs each command there and requires exit 0;
4. it builds the receipt from the letter's JSON template and passes it through the door.

What it establishes: the ask is executable without an account, and the receipt shape it asks for is
accepted by our own validator. What it does **not** establish: that a stranger did it. The receipt
built here is stamped `second-run-by-us`, is never appended to the ledger, and the scope line says it
was a clean copy of HEAD run by the maintainer. This is the same rule that keeps "we simulated an
outsider" from ever being printed as "an outsider reviewed us".

Thirteen requirements now: R13 binds this file, UNVERIFIED - the requirement itself is "the invitation
can be executed", and the only evidence that counts for it is a stranger's receipt, which is still zero.

What this does not do: it does not fetch the letter's links or check that a stranger's environment
matches ours (Python version, no network, Windows line endings); and the clean copy is a copy, not a
`git clone`, so nothing here proves the published repository is what a clone produces.

## day 38 - the copy is the published tree, and the ask says what it needs

Yesterday's stranger path copied the working tree and skipped the local-only directories by name.
That was a guess about which local files are not published, and the guess was wrong twice: the copy
carried `demo_sign_index.json` and `uc30/uc30_report.json`, neither of which any clone would contain.
A stranger handed those files is not running the repository we published.

So `clean_copy()` no longer copies the working tree. It reads `publish/inventory.json` and copies
**exactly the files listed there**, then hashes each one the way git does (`blob <len>\0<bytes>`,
line endings normalised before comparing, because this machine writes CRLF and git stores LF). The
gate is: no published file may be missing from the copy. Hash drift is reported, not failed - drift
means "edited after the last freeze", which is normal between a code push and a freeze, and calling it
a failure would make the check red for the whole working day.

Measured, in that order:

- before the freeze: 247 of 248 files, 101 needing line-ending normalising, 2 drifted (the letter and
  this file, both edited after the previous freeze);
- froze 248 published files at `c40a570`;
- after the freeze, same check: 247 of 248, **0 drifted**, both commands still exit 0.

The letter now also states what it needs - `python3`, and network for the first command - in both
languages. Until today the letter asked for two commands and never said the first one fetches links;
a reviewer on an air-gapped machine would have read that failure as our bug.

What this still cannot say: the copy is built from the inventory, so if the inventory is wrong the
copy is wrong in the same way - the hash comparison is against that same inventory, which makes this
self-consistent rather than independently checked. And 247 of 248: the one skipped file is
`publish/inventory.json` itself, which always records the version before it, so it can never match
itself. That skip is a hole of exactly one file, declared here rather than hidden.

## day 39 - asking someone else what we published

Yesterday's copy check compares the inventory with a copy built from the inventory. Same source twice:
if the inventory is wrong, both are wrong together and the check still says ok. That is
self-consistency, and day 38's own note said so.

`publish/tarball_check.py` breaks the circle by asking GitHub's tarball endpoint - public, tokenless,
and indifferent to us - what it serves at the frozen commit, then hashes each served file the way git
does and compares it with `publish/inventory.json`.

First run, immediately red: 0 missing, 0 extra, **42 differing**. Cause is this machine, not GitHub:
42 files were pushed with CRLF, while the inventory records the LF-normalised hash. So the repository
we publish carries mixed line endings, and our own record of it hides that. The check now counts those
under their own heading - "differ only by line endings (served as CRLF, recorded as LF)" - which prints
the number 42 on every run instead of normalising it out of sight.

At `c40a570`: 248 served, 248 listed, 0 missing, 0 extra, 0 differing, 42 CRLF. That is the closest
thing to a third party saying our published tree is what we claim it is, and it still is not a third
party saying the work is good.

What it does not say: the 42 CRLF files are still CRLF in the published repository - a reader on a
link-fetching tool may see different bytes than we measure; and the tarball is one endpoint's view,
not `git clone`, so `.gitattributes` or archive substitutions would not show up here.

## day 40 - the table gained the only column that decides anything

`COMPETITORS.md` was six rows saying how other works relate to us: do we cover the same ground. That
is the flattering question, and it cannot be acted on. It never named one thing those works have that
we do not.

The table is now four layers - upstream (the specifications we review), peers (instruments that would
grade us), downstream (implementations that would consume a finding), adjacent (research lineage) -
and eleven rows. Every row must carry `what_we_lack`: a concrete artifact or capability, refused if it
is empty, "nothing" or shorter than a dozen characters. The page is rendered from the rows, so a
hand-written sentence cannot survive; and every row carries a `reachable` measured by `--probe`, so a
row cannot point at a page nobody opens.

Wrong on the first probe: the Macaroons link I had been using since day 2 -
`research.google/pubs/macaroons-...` - does not resolve. It sat in a table that `linkcheck.py` passes,
because that page was never in the link set. Replaced with the NDSS 2014 paper page, which answers.

What the eleven rows say we lack, in short: no execution of AIP's wildcard semantics against a
running implementation; no parser for AAT's typed constraints; no signature verification for any of
WIMSE's seven vectors; no parser for `authorization_details`; no end-to-end walk of an AIVS flow; no
score and no adopter, while Scorecard has both; no provenance for our own build, which is what SLSA
would ask us first; no call into any verifier (Biscuit), no query to any decision engine (OpenFGA), no
SPIRE deployment ever run; and not one reproduced proof step from the Macaroons paper.

That list is the honest answer to "are we the best": a table of works we have never exercised, graded
by us alone, is not a ranking - it is a to-do list we wrote ourselves.

## day 41 - one step of the Macaroons construction, reproduced

Yesterday's table said we had never reproduced a single proof step from the Macaroons paper.
`interop/macaroon_step.py` reproduces the mechanical step, not the analysis: an HMAC chain
`m1 = HMAC(root, c1)`, `m2 = HMAC(m1, c2)`, so a holder can append caveats without the root key and a
verifier holding the root key recomputes the whole chain and reaches the same value.

Seven checks, all on our own construction: attenuation verifies; a caveat widened to `time < 2099-12-31`
does not verify against the old MAC; a dropped caveat does not; reordering does not; a foreign root key
does not; the empty chain is the root value; appending keeps the earlier prefix.

The first version of the "tampered caveat" case was wrong in the way these cases usually are wrong: it
computed a MAC over the altered caveat and compared it with itself, which of course verified. The case
had to be "the altered caveat checked against the *original* MAC". That is written into TRIAL rather
than quietly fixed, because a check that cannot fail is worse than no check.

What this does not establish: nothing about the paper's security analysis (no proof step), nothing about
Biscuit's Datalog policy language, and nothing about any implementation - it reproduces a mechanism we
wrote, in the shape the paper describes.

The macaroons row in `competitors/rows.json` now says exactly that, and the page is rendered from it.

## day 42 - the seven vectors do not exist, and that is the finding

Yesterday's next step was "make WIMSE Appendix B's seven vectors executable". Reading the appendix
first turned that into a correction: **Appendix B carries no vectors**. It says a permissively licensed
reference implementation (`attenu-guard`) and a set of test vectors "accompany this draft", and it
names the seven categories those vectors cover - widened scope, exceeded ceiling, spliced parent,
exceeded depth, non-monotonic expiry, revoked entry, replayed token. That is a list of failure modes,
not a fixture file, and our table had been claiming "seven worked vectors in Appendix B" since day 2.

So `interop/wimse_vectors.py` builds one adversarial chain per named category in the draft's field
names and requires our shape rules to reject each one *for that reason*, with the baseline chain
required to pass - because rejections that also reject the good chain prove nothing. Eight checks.
Signatures are not verified anywhere: an unsigned chain and a forged one look identical to us, and that
sentence is printed on every run.

Two bugs on the first run, both mine: the "widened scope" case was actually a narrowed scope (so it
passed), and the replay rule compared a nonce against a list it had already filtered. Both were
rewritten until each case failed for its own named reason.

The row in `competitors/rows.json` now says what the appendix says, and that we have never fetched
`attenu-guard`'s own vectors - the ones a real interop run would use.

## day 43 - the sentences get checked too, one word of them

Day 42 found that a row had claimed "seven worked vectors in Appendix B" for a month, and nothing in
the repository looked at the sentences - only at links, dates and labels. So every row now carries an
`anchor`: one literal phrase that must appear on the page the row cites, measured by `--probe` when the
row's link is probed. No anchor, or an anchor the page does not contain, fails.

Eleven anchors, all found: `attenuation`, `subsumption`, `attenu-guard`, `authorization_details`,
`attestation`, `scorecard`, `provenance`, `token`, `relation`, `workload`, `caveat`.

What this does and does not do: it proves the cited page contains that word. It does not prove the page
supports the whole sentence - "attenu-guard" appears in the WIMSE appendix, and that alone cannot
distinguish "vectors accompany the draft" from "vectors are in the appendix", which is the mistake it
would have caught only because I changed the sentence first. Anchoring is a floor, not a review.

Also confirmed this round, after the machine came back: run #895 `c128dc0`, 51 steps, no failing step -
that is the run day 42 could not read, so day 42's freeze is now closed rather than merely pushed.

## day 44 - from one word to eighty characters

Day 43's anchor was a single word, which proves almost nothing: `attenu-guard` appears in the WIMSE
appendix whether the vectors are in the appendix or merely accompany it. So every row now also carries
`quote`: an 80-character run of the cited page's own text, and `--probe` re-fetches the page, strips the
tags, decodes the entities, collapses the whitespace and requires the run to be there verbatim.

Eleven runs, all found, among them:

- WIMSE: `permissively licensed reference implementation (the "attenu-guard" library) and a set of
  offline-verification test vectors (chains that MUST verify and ...` - the sentence that says the
  vectors accompany the draft, which is what the row now says;
- AAT: `AATs use typed constraints with structural subsumption, a bound on delegation depth, and
  holder-bound proof of possession at each invocation.`;
- RFC 9396: a table-of-contents run naming `authorization_details` - a weak quote, kept because it is
  what the page actually contains, not because it reads well.

Two limits, both visible rather than smoothed over: the runs are **text runs, not sentences** - several
begin mid-word, because that is where the anchor happened to fall; and one run being on the page still
does not prove the *rest* of the row. It is a floor under the sentence, not a reading of it.

What would have caught day 42's error automatically: a row claiming vectors *inside* Appendix B has no
run of Appendix B text saying so - it could only quote "a set of ... test vectors ... accompany this
draft", which contradicts the claim. The gate cannot see the contradiction; a reader can.

## day 45 - a quote that says what it is

Day 44's rule was "eighty characters, found on the page". That admitted two things it should not have:
runs cut mid-word (`al delegation chain model...`, starting inside "neutral"), and runs that are
fragments where the page does have a sentence to offer. So each row now names `quote_kind`:

- `sentence` - the run begins and ends where a sentence does, so it can be read as the source speaking;
- `run` - a stretch of the page that is not a sentence, admitted only if it starts and ends on a word
  boundary, never mid-word.

Measured today: **6 of 11 rows quote a whole sentence; 5 are runs** (scorecard is prose, biscuit and
openfga and spiffe are marketing paragraphs whose sentence boundaries do not survive the page's markup,
macaroons' only eighty-character sentence-bearing string is the paper's title). Of the 6, 4 also start
after a stop; the other 2 start after a heading or a figure caption, and `quote_sentence_start` is
recorded per row so that is visible rather than assumed.

RFC 9396 got a real sentence at last, and it is a weak one in a different way: "The registration of
authorization details types with the AS is outside the scope of this specification." That is a
disclaimer, not a description of the mechanism, and it says "authorization details" with a space where
the spec's field is `authorization_details`. It is what the prose on that page says; the rest of the
page's mentions of the field are JSON examples and figure captions.

The word-boundary check is what would have caught day 44's real defect - a run that began inside
"neutral" and therefore quoted a word nobody wrote. Starting after a heading or caption is still
allowed, and that is the difference between a gate and a reading.

## day 46 - the Chinese page quotes the same bytes, not the same meaning

The English page has carried a quoted run per row since day 44; the Chinese page carried none, and
nothing compared the two. Now `--render-zh` writes a marked table into `COMPETITORS.zh-CN.md` straight
from `rows.json`, and `--check` regenerates the block and compares it **byte for byte** with what is
on disk. Eleven rows, same work, same layer, same quote, same character count, same sentence-or-run
marking.

What the table does not do is translate. Every quote is the English sentence as the source wrote it.
That is a deliberate gap: a translated quote is a second claim, made by us, about what the sentence
means, and nobody here is qualified to sign that for an AIP invariant, an AAT constraint grammar or a
WIMSE appendix. So the Chinese page tells a reader "this is their sentence, here is how long it is, ask
the English page if you want to see how it sits in the row" - and says so in the section's own words.

Drift, measured rather than smoothed: with the new section, `zh_drift.py` reads COMPETITORS as
**+9 headings** against its English base rather than same shape. The two pages are now formally
different in structure, and the number says so; the quote table is the reason, and it is a reason
that is machine-checkable, not a hand-wave.

What this still cannot show: that a reader of Chinese and a reader of English come away with the
same understanding. Byte equality of a quotation is not equality of comprehension, and the section
that carries it is written by us, in our voice, with our judgement of what the sentence is worth.

## day 47 - a quote that says which half of the sentence it carries

Every row now has `quote_supports`: one line naming what the quotation establishes and what it leaves
unproven. The checker refuses three things - an empty line, a line shorter than forty characters, and
a line that never says "not". A line like "it supports everything and proves the row" is rejected by
name.

Written for all eleven, and the honest ones are the uncomfortable ones:

- WIMSE: the quote establishes that the vectors **accompany** the draft rather than sit in Appendix B.
  It establishes nothing about our ever running them; we have not.
- RFC 9396: the quote establishes that type registration is out of scope. It establishes nothing about
  how the parameter narrows, because the prose on that page never says so.
- Biscuit, OpenFGA, SPIRE: the quotes establish what the thing is. They establish nothing about
  anything having run; no implementation has ever run against these checks.

The gate can tell a vague line from a specific one only by shape - length, the word "not", a list of
banned phrases. It cannot tell a real limitation from an invented one. A row whose `quote_supports`
says "does not show that we ran them" while we in fact ran them would pass, and that is a lie the
checker cannot see. What it can see is that no row is allowed to be silent about the boundary.

## day 48 - "we cannot verify signatures", turned into a count

The WIMSE row said signature verification is something we cannot do. A sentence. Now there is a file:
`interop/proof_gap.py`.

First it counts. Every hop of every vector we build - baseline plus the seven cases, 22 hops - is
inspected for a signature, MAC, proof or keystream field. **0 of 22.** So the reason we do not verify
signatures is not that we skipped it; there is nothing in our records to verify. That distinction
matters, because "we skipped it" invites "then go do it", and the honest answer is "with what key,
attached to what hop, by whom".

Second it builds a verifier for **our own construction, not theirs**: an HMAC over each hop's
canonical form, chained through the parent. It catches a changed number, a stale proof, a proof
moved to another hop, and a wrong key. It does **not** catch a chain that widens its scope: attach
valid proofs to the widened chain and it verifies, while the structural checks still refuse it. That
is the sentence this file exists to make executable - cryptography says who said it, not whether
saying it was allowed.

The first version I wrote was wrong in the same way day 41's was: I attached fresh proofs to an
already-tampered chain and asked whether verification failed, which it obviously did not. The test only
means something if the proof is attached first and the byte changed after. Fixed, and now in the
self-test as `a_changed_number_does_not`.

What this file cannot show: anything about the draft's own vectors. It never touches them, it says
"our construction" everywhere it could be misread, and `--check` scans its own body for phrases that
would turn it into a claim about WIMSE.

## day 49 - every script CI runs now has a promise behind it

Day 48 left one loose end and said so: `interop/proof_gap.py` was run by CI and bound to nobody. It is
now R18.

The promise R18 states is narrow on purpose:

  * the count of proof material is **derived** from the vectors, not typed into the file;
  * a verifier the file builds must catch a changed byte, a stale proof, a moved proof and a wrong key;
  * the same verifier must **accept** a chain that widens its scope, while the structural checks still
    refuse it.

That third clause is the point. A requirement that only said "catches tampering" would be satisfied by
a verifier nobody could use honestly, because a valid signature over an unauthorized chain is exactly
the failure this repository exists to name. R18 requires the file to keep demonstrating that signature
and authorization are different questions.

The scope says what it does not cover, in the same row: it does not verify WIMSE signatures, it never
touches the draft's vectors, and `verification_method` reads "own run in CI; no third party has run it".

Arithmetic moves with it: 18 requirements, **17 of 61 scripts governed**, 44 declared out of scope with
a category and a reason each. Requirements are still all UNVERIFIED - binding a hash is not verifying a
claim, it is only refusing to let the claim drift.

What this does not fix: R18's expected values are ours. The seven structural cases and the four
verifier refusals are all judged by code we wrote against a reading we made; a stranger with the file
can recompute them, and none of them is thereby verified.

## day 50 - a runbook whose numbers are checked

R18 said the file must count and must demonstrate. It said nothing about a stranger being able to
follow it. Now `docs/runbook-proof-gap.md` is one page: what you need (python3, nothing else), the
one command, five stable output lines, what each line means, a table of what to look at when it
fails, and what the whole thing does not prove.

The five lines are not typed into the gate. `proof_gap.py` prints them from the same run that decides
`ok`, and `--check` compares them with the marked block in the runbook. Change the fixtures and the
hop count moves; the gate then fails with "the runbook's expected output is ..., this run printed ...".
Hand-editing the numbers to match is possible, and that is the one cheat the check cannot see - but it
makes the runbook disagree with the next run, which is exactly what a reader would notice.

One thing this forced into the open: a new English page with no Chinese counterpart moves the coverage
table, so `zh_cover.py` now reads **22 mirrored / 24 not, of 68 pages**. The runbook is one of the 24.
A Chinese reader clicking it lands in English, and the table says so rather than implying a translation
that does not exist.

What a stranger still cannot check: whether our run is the run they would get on another machine with
another Python, and whether the seven structural rejections are judged correctly. The runbook tells
them where to look; it cannot read the draft for them.

## day 51 - the runbook now shows it failing

Day 50 gave a stranger the passing run. A passing run is the easy half: it tells you the numbers, not
whether the gate would notice if they moved. `--fault` provokes five failures, each on a copy, and each
prints the line the gate would then report:

- `material` - a hop carrying a proof field, so the count is 3 and not 0;
- `tamper-order` - the day 48 mistake itself: proofs attached to an already-changed chain, so the
  "catches one changed number" fact reads false;
- `widened` - a chain that is not actually widened, so the demonstration loses its subject;
- `runbook` - an expected block that no longer matches the run;
- `missing-runbook` - the page deleted, which the gate treats as failure and not as a skip.

Both blocks in the runbook are checked, not just the passing one: change a fixture, edit a fault, and
the runbook's quoted output fails to match on the next run. That is the difference between a page that
describes the gate and a page that is part of it.

Two limits stay. The fault list is five because those are the five the file can stage honestly; a
sixth - "someone edited the numbers in the markdown to match" - cannot be staged, so it is not on the
list. And every one of these faults is still a fault **we** provoke; a stranger running `--fault` sees
our five, not their own.

## day 52 - their bad chain, not only ours

Day 51 showed five ways the gate can fail, all staged by us. A reader could watch, not participate.
`--fault-file` changes that: hand it a JSON file with a `chain` and, optionally, the `expect` name you
think our rules should report, and it answers in three lines - how many hops it saw, which names our
rules raise, and whether the name you stated is among them.

The interesting outcome is not success. Exit 2 with "your chain was not caught under the name %r" is a
finding either way: either a hole in our rules, or a misunderstanding by the author. Both are worth
keeping, and neither is a compliment.

A missing field is reported **by name before any judgement**, so a malformed file cannot be mistaken for
a chain our rules let through. That ordering is the whole difference between "we failed to catch it" and
"we could not read it", and the two must never be confused in a bench.

The example chain in the runbook is checked like the other two blocks: change it in the script, and the
runbook's quoted output fails on the next run.

What this still cannot do: it judges with our rules. A chain that is malformed in a way our seven
categories do not name will come back "caught=nothing it names" - and that is a gap in our vocabulary,
not a proof that the chain is sound.

## day 53 - five fragments became five sentences

Day 45 classified 11 quotes as 6 whole sentences and 5 runs. The runs were honest but useless as
quotations: they began mid-clause and stopped wherever the interesting word ended, so a reader could
verify the words and not the sentence.

All five now end at a full stop, begin at a capital, and run past 100 characters: AIVS on external time
attestation, Biscuit on its command line and language bindings, OpenFGA on where its model comes from,
SPIFFE/SPIRE on one identity control plane, and macaroons on chained-HMAC credentials.

Replacing the quote forced three of the `quote_supports` sentences to be rewritten - the new sentence
supports less than the old fragment did, and saying otherwise would have been the same fault as before
with better formatting.

Then a check that was missing: each row now records **what the page prints immediately before its
quote** - up to sixteen characters - and prints it on both pages. A quote can be a whole sentence and
still open in the middle of a paragraph; the reader now sees which, instead of trusting a label. A row
that leaves that field blank is refused.

What this still cannot do: it cannot tell a sentence that the author meant as a caveat from a sentence
that reads like one. Seven quotes - not five, as this entry first said - start at a capital after a
heading or a colon rather than after a previous sentence; that is now printed row by row on the page,
and not fixed.

## day 54 - the label stopped being a promise

Day 53 made the seven mid-paragraph quotes look like sentences and printed what precedes each one.
That fixed the shape and left the label unchecked: a row could call itself a sentence and open anywhere.

Now it cannot. `quote_sentence_start` was a recording and became a refusal: a row whose kind is
"sentence" and whose page opens the quote after something other than a stop fails the run. The
self-check gained the case - flip that flag on one row and the file must go red.

All eleven quotes now start where the page starts a sentence and end at a stop. Two rows had to move
their URL to a page that carries such a sentence: Biscuit's landing page only has list fragments, so the
row now cites `doc.biscuitsec.org/reference/specifications`; OpenFGA's home page opens its Zanzibar
sentence after a menu heading, so the row now cites `openfga.dev/docs/concepts`. Both are the same
projects, one page inward, and the surfaces table moved from 47 URLs to 49 because of it.

Support text was rewritten with the quotes, not after them: the Biscuit quote now supports "attenuation
adds a signed block", not "we can verify one" - we cannot.

What this still cannot do: word boundaries and sentence boundaries are typing, not meaning. A quote can
start at a stop, end at a stop, and still be the least interesting sentence on the page - which is why
each row separately has to say what it does not support.

## day 55 - what each quote passed over

Day 54 left one criticism standing: a quote can start at a stop, end at a stop, and still be the least
interesting sentence on the page. Nothing in the file answered it.

Now each of the eleven rows names a **second sentence from the same page** and says why it chose the one
it did. The second sentence is not decorative: it must be found on the cited page, word-bounded, at least
forty characters, and it must not sit inside the chosen quote. A row with no such sentence is refused; so
is a row whose sentence the page does not print.

The reasons are the plain ones and they are all faintly embarrassing. The AIP row passed over the draft's
own summary of what AIP is for, because that reads like the invariant and would have skipped the rule. The
RFC 9396 row passed over the AS enriching the data - the opposite direction from narrowing. The SLSA row
passed over a pointer to a tutorial, because "they publish tools" is true and useless. The Macaroons row
passed over a comparison with public-key schemes, because that is a claim we cannot test.

Both pages now list these in a column each: chosen sentence, passed-over sentence, reason. The Chinese
page carries the same three, because they are generated from the same rows.

What this still cannot do: it checks that the second sentence exists and that a reason is at least sixty
characters. It cannot check that the reason is the real one. A row could name a plausible sentence and
write a plausible excuse, and this bench would pass it - which is why the reasons are short, concrete, and
each points at something a reader can go and read.

## day 56 - the excuse got a type, and three rows had the wrong one

Day 55 required a reason for passing a sentence over, and said plainly that a plausible excuse would
pass. That was true and it was the hole.

Now the reason must name one of seven defects, and each is checked against the page: `other_system`
(the sentence names a different work, which the chosen quote does not), `different_subject`,
`missing_anchor` (the sentence never uses the row's anchor term, while the chosen quote does),
`page_chrome`, `no_consequence` (the sentence stops before the consequence word the chosen quote
carries), `comparative`, `direction_adds`.

The first version of the rule failed on three rows, and each failure was a sentence of mine that had
looked fine:

- WIMSE's passed-over sentence was tagged `missing_anchor`, but the chosen quote also lacks
  `attenu-guard`, so nothing was gained - it is now `no_consequence` on `attenuation`.
- RFC 9396's was tagged `direction_adds`, but the chosen quote says "enrichment" too, so the contrast
  was invented - it is now `different_subject` on `enriches`.
- SPIRE's was tagged `missing_anchor`, but neither sentence uses `workload` - it is now
  `different_subject` on `framework`.

Two self-checks joined in: a code outside the list is refused, and a defect the page does not show is
refused. Both pages list the code beside the reason.

What this still cannot do: the codes cover seven kinds of weakness and a sentence can be weak in a
kind that is not on the list. `no_consequence` also trusts one token, so a sentence that reaches the
word without the sense would pass. This narrows the lie; it does not remove it.

## day 57 - a word in brackets is not an assertion

`no_consequence` was the weakest of the seven codes: it asked whether the chosen quote contained the
consequence word, and a word can sit inside a parenthetical aside and mean nothing. A sentence could
pass by writing "(attenuation is the point)".

Now the word has to occur outside parentheses, square brackets and quotation marks in the chosen quote.
The check walks the string, tracks bracket depth and open quotes, and only counts occurrences at depth
zero. A self-check pins the case: a quote whose only "attenuation" sits in brackets is refused.

Both rows that use this code were already clean - WIMSE's quote asserts attenuation across a depth-two
chain, Biscuit's asserts a new block being signed - so nothing changed on the page. That is also the
honest part: this closes a hole that nobody had fallen into yet, and a hole closed before use is not
evidence that the earlier text was right, only that it was not wrong in this way.

The self-check count in this file is now 32. What this still cannot do: depth zero in a string is not
meaning. "Attenuation" outside brackets, in the middle of a disclaimer, still passes.

## day 58 - "does not support" became a claim you can grep

`quote_supports` was the last free-text field with real power: it said what the quote does not cover,
and the only checks were length, the word "not", and a list of boastful phrases.

Now every row also declares `unsupported_aspect` from ten codes - no_execution, no_parser, no_verifier,
no_mapping, no_weights, no_provenance, no_implementation, no_runtime, no_deployment, no_analysis - and
the row's own `what_we_lack` must contain at least one of that code's words. AIP's gap says "an execution
of their §3.4 wildcard semantics", so it may claim no_execution. Macaroons' gap says "the paper's
security analysis", so it may claim no_analysis. A row that claims no_weights while its gap says nothing
about weights is refused.

The two self-checks are the ones that matter: a code outside the list is refused, and an aspect the row
never calls a gap is refused. Both pages carry the code in a column of their own.

What this still cannot do: the code is checked against a sentence the row wrote, not against the page.
A row can have a real gap, name it correctly, and still attach that gap to a quote that does not fit it.
The fit between quote and gap is now the only unchecked link left in this table.

## day 59 - the last unchecked link, measured instead of fixed

Day 58 left one link unguarded: whether the quote and the gap are about the same capability. I said it
was hard, and it is, so this round measures it rather than pretending to close it.

Two things were added. Each row names `gap_link`: a phrase **inside its own quote**, at least twelve
characters, at word edges, not the whole quote - the place a reader should look. And the page now prints
a computed fact beside every gap: does that quote use any of its aspect's words, outside brackets.

The answer is 1 of 11. Only SLSA's quote says "provenance", which is its gap; the other ten quotes do not
mention the capability their gap is about. That is not a formatting problem, it is the finding this
bench should have printed fifty days ago: for ten of eleven rows, the sentence we quote and the
capability we admit lacking are different subjects, and a reader who wants to check "do they even talk
about this" now sees the answer on the page.

Fixing ten rows means finding, on each page, a sentence that both opens at a sentence boundary (day 54),
mentions the capability in question (day 59), and survives day 55's passed-over comparison. I did not
have such a sentence for most of them tonight, and inventing one would be the fault this table exists to
prevent.

What this still cannot do: it checks which words appear, not whether the phrase and the gap mean the
same thing. "Provenance" in a list of ingredients is the word without the claim.

## day 59 (continued) - three quotes that now name the thing the gap names

Last entry measured 1 of 11. This one moves it to 4 of 11 without touching a rule.

AAT now quotes: "A parser or protocol binding MUST preserve the exact mathematical value until this
check is complete; once an input has been reduced to a double, lost precision cannot be recovered."
That sentence is about a parser keeping precision for their check, which is the capability our lack
names. The sentence passed over - "This ordering prevents parser-based denial-of-service attacks on
maliciously crafted payloads" - is about hostile input ordering, a different subject.

WIMSE Chain now quotes: "A verifier that encounters an unknown constraint type MUST treat the action
as denied (fail-closed), never as unconstrained." That puts an obligation on the verifier, which is
what our records never exercise. Passed over: the revocation-latency sentence, a different subject.

AIVS now quotes: "Implementations MUST check the aivs_version field in manifest.json to determine
which serialization to apply during verification." That is a field-level rule at verification time.
Passed over: the audit-row contents sentence, a different subject.

All three keep the old discipline: whole sentence, opens after a stop, verbatim on the page, a
passed-over sentence recorded with a defect code the checker verifies, a reason, a gap phrase inside
the quote, and a supports-line that says what the sentence does not cover. Nothing in the checker was
loosened; the count moved because the quotes changed.

What is still true and worth printing: seven rows still quote a sentence that never says the word
their gap is about, and "mentions the word" is still not "is about the same thing". AAT's sentence
mentions a parser without showing the subsumption relation; WIMSE's mentions a verifier without the
narrowing algorithm; AIVS's mentions a field without the mapping we admit lacking.

## day 59 (continued 2) - seven of eleven

Scorecard now quotes "The risk level adds a weighting to the score, and this weighting is compiled into a
single, aggregate score", the sentence that says a weight exists. Passed over: the general statement of
what the checks do.

SPIRE moves to its server-configuration page and quotes "SPIRE supports configuring federation
relationships in the SPIRE Server configuration file (static relationships) and through the Trust Domain
API (dynamic relationships)." The first sentence I tried, "SPIRE Server can be configured to federate
...", failed the sentence-start rule - the page prints it after a section heading ("federation
configuration"), not after a stop - so it was dropped for the one on the same page that does open after
a stop. That is the rule doing its work on my own choice, not on someone else's.

Biscuit quotes "Since a Biscuit implementation at version N can receive a valid token generated at
version N-1, new implementations must be able to recognize older formats." Passed over: the refusal rule
for a newer block format.

Mentions: 4 of 11 -> 7 of 11. Four rows remain: AIP (execution), RFC 9396 (parser), OpenFGA (runtime),
Macaroons (analysis). For OpenFGA the page's "runtime" appears only in navigation ("Runtime Issues"), and
I am not going to pass a menu item off as a sentence; for Macaroons the paper page's "analysis" appears in
section headings. Those two may need a different page rather than a different sentence.

Still not supportable: a word in a sentence is not the same as the sentence being about the thing. SPIRE's
sentence names the configuration file, not a running server; Scorecard's names a weighting, not its
values.

## day 59 (continued 3) - eight of eleven, and why three stop here

AIP now quotes the narrowing sentence: "In the flows of AIMS Sections 10.4 through 10.6, narrowing is done
by an authorization server or a transaction token service, which evaluates its policy and issues a new
token, through token exchange [RFC8693], transaction tokens [I-D.ietf-oauth-transaction-tokens], or
identity and authorization chaining across domains [I-D.ietf-oauth-identity-chaining]." Three hundred and
fifty-six characters with bracketed references, accepted verbatim and after the stop that closes "Division
of labor." Passed over: their own note that AIP has no way to require execution-time evidence of human
approval.

Mentions: 7 of 11 -> 8 of 11. Three rows stop, and I checked the reason by counting the word on the page
rather than guessing:

- RFC 9396: "parser" occurs 0 times on the RFC page. Nothing to point at.
- Macaroons: "analysis" occurs 0 times on the NDSS symposium page. The paper page is a listing, not the
  paper.
- OpenFGA: "runtime" occurs 39 times, and every prose occurrence is the viewer's own JavaScript
  (setRuntime, runtime.selectLanguages) or the navigation item "Runtime Issues". The one sentence that
  reads as prose sits inside a code block with JSX markers around it, so it is not a sentence anyone could
  quote.

So the count is 8 of 11 and will stay there until the cited pages change or a different page is cited:
RFC 9396 would need a page that says "parser", Macaroons a page carrying the paper's text, OpenFGA a docs
page where "runtime" appears in a paragraph rather than in the viewer script.

Still not supportable: AIP's sentence names who narrows, not their §3.4 wildcard semantics being executed;
a word on the page is still not the claim.

## day 59 (continued 4) - the abstention becomes a measurement, and it caught my own counter first

The last entry ended with three rows that could not quote a sentence naming their gap. "Could not" is the
kind of sentence this repository is supposed to distrust, so it is now a number.

`--probe` counts two things per cited page: how many times the row's gap word appears at all, and how many
whole sentences on that page both contain it and open after a stop. The page prints both. And the checker
now reddens any row whose quote does not name its gap when the page actually offers such sentences:

- RFC 9396: 0 occurrences of "parser", 0 quotable sentences.
- Macaroons: 0 occurrences of "analysis", 0 quotable sentences.
- OpenFGA: 39 occurrences of "runtime", 0 quotable sentences.
- (For contrast, SPIRE's page names "server" 374 times in 103 quotable sentences, and its quote names it.)

The first version of that counter said OpenFGA offered 6 quotable sentences, and the rule immediately
reddened the row. They were the viewer's own JavaScript: `setRuntime`, `runtime.selectLanguages`, wrapped in
backticks and braces - sentences by punctuation, code by content. So the counter gained one rule: a sentence
containing code syntax is not an offer. With that, OpenFGA reads 0 again, and the check passes for the
reason it should pass, not because I removed the rule.

What this cannot do: it still counts a word, not a claim. And the three pages are cited for what they are -
an RFC, a symposium listing, a docs site - so "0 quotable sentences" is a fact about those pages, not about
the works behind them. A page carrying the Macaroons paper text, or an RFC 9396 implementation guide that
says "parser", would move the count; none has been found yet.

## day 59 (continued 5) - the counter was counting menus

The instrument from the last entry had a second false positive, and the search for pages is what exposed
it. I went looking for an OpenFGA docs page where "runtime" appears in prose, found
`setup-openfga/overview` reporting one quotable sentence, and printed it: it was 2061 characters of the site
menu - "Navigation Setup OpenFGA Docs Concepts Configuration Options Install SDK Client Playground
Reporting Adopters Blog Pricing ...". It passed every structural test because punctuation, not content, was
all the test looked at.

So the counter gained one more rule: a candidate carrying three or more site-chrome words is not an offer.
That is the same shape of mistake as the JavaScript, caught the same way - by reading what the number
counted. Selftest 37 -> 39. Side effect, printed rather than hidden: AIVS 21 -> 17 quotable sentences, SPIRE
103 -> 100.

Where the three rows stand after this round's page hunt, all with counts measured this evening:

- RFC 9396, "parser": 0 on the RFC's HTML rendering, 0 on its plain-text rendering, 0 on Authlete's RAR
  guide, and two Curity pages that answer 404. The word does not appear on the pages I can reach.
- OpenFGA, "runtime": the only pages with prose occurrences are the docs pages whose "runtime" lives in the
  viewer script or the menu; `cli` and `best-practices` report 3 occurrences each and 0 quotable
  sentences.
- Macaroons, "analysis": the paper exists as PDF on three hosts (NDSS, Stanford theory, Chalmers). Our
  checker reads HTML; on a PDF its text extraction is noise, so citing one would make `quote_found` a
  fiction. That is a limit of our instrument, not of the paper.

So the count stays 8 of 11, and now for a reason that is printed three times rather than argued once.

## day 59 (continued 6) - CI tested a tree it was not labelled with

Tonight's third unexplained red sent me to the workflow itself, and the defect was ours, not the
dispatcher's. CI began with `git clone --depth 1 ... .`, which clones the **default branch head**. It never
checked out the commit the run is labelled with. On a push those coincide, which is why fifty-two green
runs said nothing about it. On anything else - a dispatch to an older ref, a pull request - the run wears
one commit's name and tests another tree's contents.

The fix, in one step, without any action: fetch `$GITHUB_SHA` at depth one, detach onto `FETCH_HEAD`, read
`refs/heads/main` from the remote, and print which case you are in - "this run tests the head of main (<sha>)"
or a warning naming both commits when they differ. The label and the tree can no longer disagree silently.

I also shipped a guard against removing that step: `exit/exit_test.py` now reddens when the workflow has no
`git checkout --detach FETCH_HEAD` on `"$GITHUB_SHA"`, with a selftest line of its own.

What this does not fix, and should be said plainly: a `workflow_dispatch` pointed at an *older* ref runs the
workflow file that old commit carries, so its steps and its expectations are that commit's. Our side cannot
change what an old tree says about itself. What we can do - and now do - is make every run we control
report the commit it actually read, and refuse to run a workflow that stops doing that.


## day 59 (continued 7) - the gap phrase has to say the gap word

The last unmechanised link in the quote layer was the gap phrase. `gap_link` only had to be a run of twelve
characters or more sitting inside the chosen quote - which a phrase describing the neighbourhood of the gap
passes just as easily as a phrase naming it. The first row it was pointed at, AIP, failed it.

AIP's quote read "In the flows of AIMS Sections 10.4 through 10.6, narrowing is done by an authorization
server ...", and its gap phrase was "narrowing is done by an authorization server". The quote was counted as
mentioning execution only because the word "flows" occurs in it - the plural of "flow", inside a pointer to
two sections of another draft. That is a word, not a capability. The checker now refuses it: if the quote
mentions the gap, the gap phrase itself must carry the gap word, outside brackets.

AIP's row therefore changed its quote rather than its link. It now quotes the sentence in which AIP says it
has no way to mark a class of actions as requiring execution-time evidence of a human approval, nor to carry
or verify such evidence - the closest thing on that page to what we lack - and the passed-over sentence is
the flows sentence, declined as `different_subject` on the token "narrowing". The quote supports that AIP
states no such requirement; it does not show their 3.4 wildcard semantics being executed, and we have run
nothing of theirs.

The same rule exposed a second hole: an abstention - a quote that does not mention the gap - was measured,
never explained. If the page offered whole sentences that do use the word, the row carried two counts and
nothing else. Now it must also name, from a closed list, why none of those sentences is about the gap
(`word_incidental`, `different_subject`, `no_consequence`), and print them verbatim; `--probe` captures up
to three of the page's own sentences beside the counts. None of the three abstaining rows needs a sample -
rfc9396 counts 0 words, openfga 39 words but 0 quotable sentences, macaroons 0 - and the pages say so.

Result, measured: 8 of 11 rows quote a sentence that mentions the gap capability, and all eight gap phrases
now carry the gap word themselves. Checker selftest 39 -> 41. This still does not say the phrase and the
gap are the same thing - a word can be present while the capability is not, which is exactly why the counts
and the reasons are printed beside it instead of being summarised into a score.


## day 60 - the entry was walked end to end, and it was counting the wrong number

Every earlier note about the one-sentence entry was a note about the script. This one is about the path a
stranger actually takes: a GitHub account, a new issue, one sentence, a comment back.

I opened issue #29 myself, titled so nobody mistakes it for an outside receipt, and watched. The triage run
(47662133981) started at 14:39:21Z and the comment landed at 14:39:25Z - four seconds - and it was the `GAP`
shape, naming `GAP-14` and the field `stage_evidence`. The sentence I used was the example the page gives.

The reply also said "the 23 gap cards" and "all 23 cards". It said 20 two hours earlier: the number was typed
into the reply text while the repository held 23. Five published pages had the same number wrong (21), and
the guard that exists to catch exactly this - `docs/number_check.py` - was reading only README, CONTRIBUTING
and docs/coverage.md. The Chinese front page was further out: it said 2 covered / 9 analogous / 8 undecidable
and 21 cards, where the file holds 3 / 11 / 9 and 23.

So the entry works, and it was telling every stranger a smaller table than it has. Both halves are now on
record: the pages and the reply read the count off the cards, the guard reads five more pages, and its
self-test puts a sentinel on `TRY.md` rather than on the README, because a guard that reads only the README
is how this survived.

What this does not change: it is my own dry run. The sentence, the account and the repository are one
operator's, the reply is a string match, and no outside person has stood behind any row. The `verified_by`
column still reads `us` on all 29 rows, and this note is not allowed to move it.

Ground left open by the run: the reply says "about a minute" and took four seconds, which I have not put on
any page - one observation is not a latency claim. The template asks for evidence and a negative control; my
issue supplied neither, and the reply did not ask for them, which is worth a decision rather than a patch:
an entry that answers a bare sentence may be teaching people to send bare sentences.


## day 61 - twenty of the twenty-three cards answer to ordinary words, three answer only to ours

The page says the matcher is a table. It does not say that the table has two vocabularies and that one of
them is ours alone: the field as we spell it (`inclusion`, `policy_eval`, `policy_ref`) and phrases mapped
onto it ("stage evidence", "reason code", "outside replay"). A stranger has the second vocabulary. Nothing
had ever counted how much of the card list exists in it.

`python probe.py --vocab` now does. Of the 23 cards, 20 can be reached without typing a field name. Three
cannot: `inclusion`, `policy_eval`, `policy_ref` list only the field name itself, so those three are reachable
only by someone who already knows how we write them - which is the same as not reachable from outside. All 53
listed phrases were run through the matcher, not only read off the table: 53 of 53 land on the card they are
listed for, so the table and the matcher agree with each other.

What that number is not: a measure of how people talk. It counts phrases we wrote, so a phrase nobody would
say counts exactly as much as one everybody says, and a card with five phrases is not five times easier. The
only honest reading is the narrow one - three cards sit behind our spelling and 20 do not.

Two smaller things, both from the same walk. The page said "Wait about a minute"; the only timing we have is
our own issue at 4 seconds, and an average over one observation is not an average, so the page now prints the
observation and says nobody has timed a stranger. And the two selftest lines that keep this number honest run
every alias through `match()`, so a later table edit that strands a phrase fails in CI instead of on somebody's
first sentence.

The same walk turned up one more stale count on the page a Chinese reader lands on: TRY.zh-CN.md said the
sentence lands on “we admit 19 gaps”, and the guard did not read that page either. Fixed to 23, and the guard
now carries the fact for it, with a sentinel on the Chinese page in its self-test. That makes 23 retyped facts.

## day 62 - one phrase, one card, and the three cards no plain sentence reaches

Yesterday counted how many cards have words a stranger could say. It did not say what one sentence does to the
list: whether a phrase that is listed for one card quietly reaches two. It does not. Every one of the 53 listed
phrases was put through the matcher and matched exactly one card - the one it is listed for, and no other; the
count of cards per phrase is 1.00, and the list of phrases reaching more than one card is empty. That is the
narrow half of the trade: nothing spreads, so nothing is found by accident either.

Then the three cards that have no such words were tested the way a stranger would meet them. Six plain sentences
were written about inclusion, policy evaluation and policy reference - two each - and all six came back
`HUMAN`, which is to say the entry saw nothing in them at all:

- "we cannot show that our result was included in their ledger"
- "nothing proves the item was taken into the register"
- "the rule was checked against the policy in force that day"
- "we cannot show which policy version judged the request"
- "the record does not name the policy it was decided under"
- "we cite a policy but never say which one"

Both pages now say this in one line each, because a reader who has been told the entry answers sentences should
also be told which three subjects it will not see. A selftest line names the three fields and reads them off the
tables, so the day an alias is added the guard fails and the page has to be rewritten rather than left claiming
something the matcher no longer does.

Six sentences written by me are not evidence about how strangers write. They are evidence of a shape: for those
three cards the matching is a field-name lookup, not a reading, and the page now says so instead of leaving the
reader to discover it.

## day 63 - the guard read a list of pages, and the pages it did not read still said nineteen

Three rounds have been spent fixing a number on the pages named in the guard, and each round found the same
number on pages the guard does not name. So this round stopped naming pages: `docs/number_check.py --sweep`
walks every markdown file in the tree, finds every sentence that states a card count in either language, and
compares it with the table.

Fifty-four such statements exist across 26 pages. The sweep found four pages still saying 19: COMPETITORS.zh-CN
(three places), CONTRIBUTING.zh-CN, README.zh-CN (two places, one of them a command comment that also said the
self-test had 7 checks where it now has 9) and FORMATS.zh-CN. All fixed to 23 and 9.

The sweep cannot decide what a number means, so it does not try: "13 gap" on the competitor table is the number
of gap kinds, "1 gap" is a station's own fixture, "2 cards" is a paragraph about two examples, and TRIAL's own
dated entries quote the numbers pages used to carry. Each of those is listed in an `EXCUSED` table with a reason
next to it, and `--sweep` prints the excuse list, so an excuse is a decision a reader can see rather than a filter
that hides the problem. Two self-test lines hold both ends: a wrong count on a page nobody listed must fail, and a
dated entry quoting an old number must pass without taking a real stale number with it.

What this does not do: it reads counts, not claims. A page can be wrong about everything else and pass, and a
count written in words ("two dozen cards") is invisible to it. It closes the particular hole that survived three
rounds of hand-fixing, and nothing wider.

## day 64 - the invitation was a sentence, and its reply never said what was missing

Four rounds of counting our own table produced four numbers and no outside receipt. The reason is not only that
nobody came: the door asked for things nobody had to bring, and answered as if they had. The issue template
asks for evidence and a negative control, both optional, and the reply answered a bare sentence without noting
that half of what a person needs was absent. Asking in a template nobody is held to is not asking.

So the reply now names it: a sentence with no evidence line and no negative control is answered as before, and
then told, in one line before the machine stamp, which of the two it did not bring and that this reply judges
neither. Two self-test lines keep it from becoming noise in the other direction: a bare sentence must be told,
and a full issue must not be nagged. The template now says both fields are optional and that the reply will say
so, which is the same fact from the other side.

There is also a page for the run itself, `docs/outsider-run.md` (and its Chinese twin): three steps, the exact
commands, the expected output, and what counts as a receipt - the commands, the exit codes and the output
including the parts that failed. It says what we will not do with a paste: not edit it, not summarise it into a
PASS, not quote it as an endorsement.

The page opens by saying that it has produced zero outside receipts so far, and that the one end-to-end walk on
file is mine. A page that invited strangers while implying somebody had already come would be the same error as
a count typed into a string.

What this does not do: it does not make anyone run it. The only thing that changes the `verified_by` column is a
person with no relation to us pasting their own output, and no amount of page-writing substitutes for that.

## day 65 - the three cards that only answered to our spelling now answer to words

Day 62 left three cards behind their field names - `inclusion`, `policy_eval`, `policy_ref` - and six plain
sentences that fell through to `HUMAN`. The fix is words in the table, and the risk of the fix is the opposite
of the hole: a word that is too wide catches sentences that are not about the gap at all.

So eight sentences that must match nothing were written and run **before** anything was added: a policy
published in a year, a register of companies, a registered domain, a software version, and the four the
self-test already carried. All eight were clean against the old table, which is the only reason they are worth
holding now.

Seventeen phrases were then added - six for inclusion, five for policy evaluation, six for policy reference -
and the measurement is: all 70 listed phrases land on the card they are listed for and on no other; all 23 cards
are reachable without typing a field name; the six sentences from day 62 land on GAP-03, GAP-22 and GAP-23 as
intended; and the eight sentences that must match nothing still match nothing.

Two self-test lines carry the change. One holds the six sentences to their cards, so a later edit that strands
them fails in CI. The other holds the eight negatives to zero matches, so the price of widening the table is
paid where it can be seen. The line that used to pin *three cards are field-only* is gone, because it is no
longer true - a guard that outlives its fact becomes a lie with a green tick.

What this does not change: 23 of 23 phrases we chose is not 23 of 23 ways people speak. The table is wider than
yesterday and still finite, and every phrase in it was written by us.

One defect found in CI and fixed here: the acceptance station keeps the last 1200 characters of a command's
stdout and parses them as one JSON document. Five more checks pushed the pretty-printed self-test past that line,
so the station parsed half a document and reported `JSONDecodeError` while the matcher was correct. The self-test
now prints compact JSON, 1095 characters, inside the budget the station already had. Widening the station's own
window was tried first and withdrawn: `acceptance.py` is governed by R21 and carries a reviewed hash, so editing
it turns a display limit into a re-signature, and the cheaper fix was the one that stayed inside the contract.

## day 66 - the mark stopped being a judgement

The table marks every quotation a sentence or a run, and the paragraph beside it said the mark was a decision
about grammar that the string cannot settle: 21 of 29 were marked sentence and all passed the mechanical test,
but 4 of the 8 marked run passed it too. That paragraph was wrong in a way worth naming. The checker already
refused a quotation marked sentence when the page opened it after anything other than a full stop, and already
counted the block boundaries inside it - so the marks were following a rule of three parts, and only the
paragraph describing them had forgotten two of the three.

The first attempt at a fix relabelled two rows as sentence because their text passes the mechanical test
(`falsify`, `spdx-3-completeness`). The checker refused both within a minute, and it was right: `falsify` opens
after a url tail and `spdx-3-completeness` opens after the markdown heading `## Description`. The labels were
not the defect; the sentence describing them was.

What is in place now: `kind_should_be()` derives the mark from three measured facts - the mechanical test of one
sentence, whether the page opened the quotation after a stop, and whether a block boundary falls inside it -
and `problems()` refuses a mark the text does not support in either direction. The note beside the table counts
the three reasons separately (4 fail the test, 2 open after something else, 2 are cut by a heading), so the mark
can be used to predict the text again. Two self-tests hold it: the three reasons are each counted, and a mark
that calls a heading a sentence is caught by the same rule that judged the rows.

The lesson is the one this file keeps relearning: a paragraph that describes a guard goes stale in exactly the
direction nobody is checking. The guard here was fine; the prose had drifted two criteria behind it.

## day 67 - the column a reader was missing

The table carried sixty-eight fields per row and not one of them answered the question a reader actually has:
when does this gap close, and who closes it. That was the fourth thing on the list I gave myself, and it is the
first one that is about the reader rather than about us.

What is in place: `CLOSES` maps each of the 13 gap kinds to two things - an artefact somebody could point at, and
the party who could bring it, from a closed list (a third party, the work's authors, anyone who has run it, us).
The English page prints one line per row (`what would close this gap: ... (who could bring it: ...)`) and a
paragraph with the counts: 8 rows on a third party, 19 on the work's authors, 1 on anyone who has run it, and 1
that we could close ourselves (`no_mapping` - a published crosswalk). The Chinese page prints the same counts and
does not translate the conditions, because a translation nobody has checked against the original is a second
claim.

Four things refuse it: a row naming a gap with no stated closure; a closure stated for a kind no row uses (the
list drifting from the table); a party outside the closed list; and a page that has lost either the paragraph or a
row's line. Three self-tests hold the first three.

No row says 'when their roadmap finishes'. A roadmap is not an artefact, and the paragraph says so.

## day 68 - the closure column stopped being a wish

Yesterday's column said what would close each gap and who could bring it. It ended with a sentence I typed:
none of these exists yet as far as this table has read. That is the exact sentence that goes stale in silence -
the same failure as day 66, one day later, in the paragraph I had just written.

So the sentence is computed now. A row may carry `closes_observed: {date, artefact, where}`, and the paragraph
counts those rows instead of asserting anything: today it reads 0 of 29, pages last read 2026-12-06, and says
plainly that nothing in the table claims a closure.

Four ways a future claim will be refused: no date; no artefact; an artefact that is neither a file in this
repository nor an https address; no place to look; and - the one that matters - recording a closure of the very
gap the row still names, which would have the row say the gap is open and closed at once.

Three self-tests hold it: the contradictory claim, the artefact that does not exist, and the count in the
sentence matching what the rows carry.

## day 69 - the row that said we never walked their flow

For seventy days the aivs row carried the same sentence: we compare field sets and have never walked
one of their flows end to end. It was true, and it was the only gap in the table that we, alone,
could close. So I closed part of it and wrote down the part I did not close.

`docs/aivs-crosswalk.md` maps nine terms of draft-stone-aivs to the objects in this repository, one
row each, with a column that says no where the answer is no. Then it walks their verification
algorithm (section 8) beside our offline verifier, step by step, in their order and in ours.

Walking it turned up something the field-set comparison could not: their section 4.3 says only seven
fields enter the hash, and inputs, outputs and error are 'informational' - so the record of what the
agent did can be replaced wholesale while every row hash still verifies. Their section 9.2 names
fabrication at origin instead, which is a different and larger admission. Ours digests the whole
entry, so the same edit moves the digest. We come out ahead there, and behind on two other counts:
their `aivs_version` selects which serialization a verifier applies, and we have no selector at all;
and their signature is optional with a self-asserted key, where ours refuses to run without a
revocation table.

The row now points at the page, and the page has to carry all nine terms or the check fails. Three
new refusals hold the coupling: a crosswalk named in a row that is not in the repository; a row that
does not point at its own crosswalk; a crosswalk that silently drops a term. Two flows - Micro proofs
and per-bundle chaining - remain only read, and the row says so in the same sentence that names the
page. No closure is recorded.

## day 70 - two hundred bytes, and what they cannot carry

Yesterday the crosswalk walked their verification algorithm by reading it. Today I built one: six
fields per section 7.2, the pipe payload per section 7.4, an Ed25519 key generated for the walk, and
four runs. The payload came to 235 characters, and the URL inside it is the draft's own page, so the
transcript names nothing the repository does not already point at.

Three things came out that reading did not give me.

A proof that ships `unsigned` verifies as SKIP, and their exit codes are defined only for full
bundles. Any caller that reads 'not FAIL' as accepted will report an unsigned proof as verified. For
a badge rendered on demand that is not an edge case; it is the normal case.

A URL containing a literal pipe splits the payload into six parts instead of five. Verification from
the JSON object is untouched, because the verifier rebuilds the string from the fields - but a DNS
TXT record or an inline badge carries the string and not the object, and there the split is lost.

And the signature covers the DOM, not the number the badge shows. Their section 7.1 lists a score
badge as a use case; the six fields bind a URL, a DOM hash, a time, a scanner version and an origin.
Whatever the badge claims about the score rests on the renderer.

None of that is a defect so much as the arithmetic of a small proof: five facts fit, and it carries
five. I put the section on the page with the exact payload and the four results, and I still record
no closure. The row's gap is that we have no short form of our own; building one for a transcript
does not give us one to ship.

## day 71 - the last flow, and the gap that turned out to be two

Section 6.8 of their draft is one optional file: each bundle may carry the SHA-256 of the bundle
before it. I built two bundles to their section 6.1 layout, chained the second to the first, and ran
four things. All four behaved as the text implies, and two of them behaved worse than the text
implies.

Deleting the first bundle leaves the second verifying. Rows, chain hash, signature: all intact.
`previous_bundle_hash` is a field nobody can check when its referent is gone, and the format has no
way to say how long a series should have been. Their completeness claim is written for one bundle, so
the draft is not wrong; the reader who takes 'a tamper-evident sequence' at face value is.

The link is the hash of a container, not of content. Gzip and tar headers carry modification times,
so re-packing the identical audit log, manifest and signature produced a different hash and the link
broke with the record unchanged. Two readers holding the same bytes cannot agree on the chain unless
they also hold the same container.

And then the thing this round was supposed to settle. For five rounds I have been closing the aivs
gap one flow at a time, on the theory that the crosswalk was the only gap in the table we could close
by ourselves. Walking the fourth flow made the theory false in an interesting way: what is left is not
a flow we have not read. It is that their log counts actions and ours counts runs, and the table has
never said what our action is. So the gap is still `no_mapping`, with a different sentence - a mapping
at their unit, not a reading of their flows - and no closure is recorded.

I would rather have closed it. But the closure column was built to refuse exactly this: a table that
records a closure of the gap it still names has begun lying in a way the reader cannot see. Its first
honest use is to report that the gap we thought was closable is two gaps, and one of them is not ours
to close by reading.

## day 72 - the word the table had been using without defining

Six rounds of narrowing ended with the gap reduced to a sentence I could not write: their unit is an
action and ours is a run. Reading it again, the sentence was not the problem. We had never defined an
action, so there was nothing for their unit to fail to match.

So `docs/what-an-action-is.md` defines one: a command, its exit code, the digests of what it read and
wrote, one line of what it saw, chained by `prev`. Three instances sit in
`records/actions_one_run.jsonl`, taken from a real run of the instrument on one fixture - FAIL,
STATE_VERSION_MISSING, the same verdict the record has carried since December.

The part I like is that the definition is now checked, not written. `competitors/check.py` recomputes
every digest from the row's own fields, re-hashes every file either side names, follows the `prev`
links, and compares the stdout of the two runs byte for byte. It caught me three times: twice while I built it, and once in CI, where the digests of the same text
files came out different because a Windows checkout keeps CRLF and the runner keeps LF. The fold is
now declared on the page, and so is what it costs. The two times it caught me: once
when the page and the row drifted apart on the chain's last digest, once when I edited `rows.json`
after the log was written and row 3's read digest went stale. A definition that cannot drift is worth
more than a better sentence.

And it did not close the gap. One row of ours covers 82 artefacts inside a single evaluation; their
format would have a row per call. The gap is now named at the right resolution - operation level -
which is progress of a kind that does not show up in any count.

Four of their eleven fields have no counterpart here, and two of those are things we simply do not
have: a session object and a cost. I wrote both down instead of finding a near-enough word for them.

## Day 73 - one command is twenty decisions, and the log has to say so

Yesterday's log was three rows, one command each. The gap it left was arithmetic: a single
`python uc30/check_uc30.py` decides twenty fields and a verdict, so "one action" sat one level
too high to compare with anything.

`records/actions_one_evaluation.jsonl` moves the unit down one level: 21 rows for one case, one
per field the instrument decides, then the verdict. Thirteen `ok`, one `fail`
(`state_version` / `STATE_VERSION_MISSING`), six `na` because the lifecycle extension does not
apply to that fixture. The `na` rows stay in. A field that did not apply is a decision, and a log
that keeps only the fields that spoke is a log that hides the ones that did not.

The rows are not a transcription of a report. `competitors/check.py` imports
`uc30/check_uc30.py`, recomputes `fields()` and `check()` on the fixture, and requires the log to
match the instrument's answer field for field, in order, with the same status, code and verdict.
Edit a rule in the instrument and step 50 goes red until the log is regenerated.

Two things went wrong in the process, and both were caught by the checks rather than by reading.

The first: editing the row's `what_we_lack` dropped its pointer to `docs/aivs-crosswalk.md`, and
`crosswalk_problems` refused the row for publishing a crosswalk that the table then does not
mention. The pointer is back.

The second: the run log's third row records the digest of `competitors/rows.json` as read. That
file changed, so the recorded digest stopped matching, and the log said it had read something it
had not. The fix was not to leave the stale digest and not to pretend: the command was re-run
(exit 0, same sentence), the digest replaced with the one it now reads, the row re-timed, and the
chain after it recomputed. A log whose reads are not re-checked rots quietly into fiction.

What this still is not: their action is one tool call by one agent inside a session, and ours is
one field decision inside one evaluation of one case. No session, no ordering across calls, no
cost, and the two counts are not the same kind of number. The `aivs` row still records no closure.

## Day 74 - the two logs had to agree, and one of them keeps going stale

Yesterday ended with an arithmetic objection I could only state in prose: our finest unit is a
field decision, theirs is a call, and the numbers do not compare. Prose is where claims go to be
believed rather than checked.

`competitors/check.py` now compares the two logs. Every row of the run log that states a verdict
for the fixture must agree with the evaluation log's verdict, and its exit code must be the one
the instrument gives that verdict (`PASS` -> 0, `FAIL` -> 1). The evaluation log must hold exactly
one row per field the checker declares, plus the verdict row. Break either file alone and step 50
fails.

What the files now say without anyone's help: one command decides twenty fields and returns one
verdict; thirteen of those decisions were made for this case and six were declared not applicable;
calls, zero. So the relation is arithmetic we can check, and what is left is not arithmetic. It is
an object we do not have - a call made by an agent, judged by our instrument - and no such run
exists here.

The friction this round exposed is worth writing down, because it will recur. The run log's third
row records the digest of `competitors/rows.json` as read. That file changes nearly every round,
because it is where the table's rows live, so the log goes stale nearly every round, and the check
that catches it is the check that also proves the log is not fiction. Twice today I had to
recompute that digest and re-chain. The honest reading is not that the rule is wrong; it is that
I pointed an immutable log at a mutable file. A log that names what it read should name things
that do not change under it - a fixture, a checker, a rendered page in a frozen commit - and the
next time this row needs repair I should ask whether the row should be reading that file at all
rather than keep re-timing it.

Still no closure for `aivs`. Sixth narrowing, same object missing.

## Day 75 - the repair gets a name, and stops being a hand edit

Day 74 ended with a suspicion: the run log's third row reads a file I edit nearly every round, so
the log goes stale nearly every round, and the fix has been me recomputing a digest by hand at
failure time. Three rounds of that. The suspicion was right, and the conclusion I drew from it was
wrong.

I had written that maybe the row should not read that file at all. That is one answer, but it is
the answer that hides the problem: a log that only reads things that never change is a log that
records very little, and the competitor table is exactly the sort of thing a check on this
repository should be able to say it read. The real defect was that the repair had no name. Done by
hand, a restamp and a forged digest produce the same file, and the reader has no way to tell which
happened.

`--restamp` fixes that. It re-reads what the logs name, rewrites only the digests that moved,
re-times only the rows it touched, re-chains both logs, and prints every replacement as
log/row/path/old/new. It leaves `saw` alone, because what a run concluded is not a thing that gets
refreshed. Missing files are reported and exit 2 rather than skipped, so a deleted artefact cannot
quietly disappear out of the record. Two self-checks: one corrupted digest in a scratch copy is
reported as exactly one path; a second run changes nothing and leaves the bytes identical.

What it does not do is decide whether a read should happen at all. That question is still open,
and it is now written down as open rather than answered by a hand edit. Next round, when the
competitor table moves again, the repair will be a command with output in the log of the run,
which is the smallest thing that makes it auditable.
