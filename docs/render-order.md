# The order the pages are rendered in is written down once

Almost nothing in this repository is written by hand that a script could write. The scripts are not independent, though, and the dependencies run the other way from the way they are usually listed:

- `publish/manifest.py` records the bytes of every output, so a manifest rendered before those outputs records bytes that are about to change.
- `ip/ip.py` counts files with `git ls-files`, so its matrix is stale for every file that is not committed yet — it is only true after a commit, and `--freeze-core` acts on a commit too.
- `panorama.py` counts pages and scripts, `zh_cover.py` counts the Chinese mirror of those pages, `outward_check.py` counts pages and urls, and `diagnose/diagnose.py` reads all three counts in its own check "pages agree with scripts".
- `docs/number_check.py` has no writer at all: it reads the numbers the others left and refuses a page that retypes one.

Three rounds running, that order was carried in a head and got it wrong. Round 21 rendered the manifest before `diagnose` and `trust`. Round 22 rendered the IP matrix before its files were committed, and CI went red on `the matrix on disk is stale`. Both times the failure was a difference a single ordered command would have removed.

`converge.py` writes the order down once, with the reason each step sits where it does, and runs it.

## The plan

Round 24 added three steps that were being run by hand and went stale on the tree while every step here passed: `engines`, `merge` and `quality`. Each cost one red CI run to find, which is exactly the failure this file exists to make cheaper.

Eighteen steps, fifteen of them with a writer:

    audit → panorama → zh_cover → outward → diagnose → complexity
          → trust → ip → dataset → engines → merge → quality
          → number_check (no writer) → loop → manifest

`loop` is the odd one: it reads the git log rather than any file in the tree, and writes down what the round itself cost — how many commits, how many of those exist only because a signature is bound to bytes, how many seconds. Two rounds in a row ended with that measurement written down as the next round's first task and never done, because doing it is the step the loop eats. Putting it in the plan means it runs whether or not anyone remembers, and its number appears in the manifest like any other output. It goes before the manifest and after `number_check` for the same reason the manifest does: the log is only complete once the round's commits exist, and the count is only honest if nothing above it is still writing. What it counts is the **closed** rounds: the round it is written in is still moving, and the commit carrying the file is itself one more line in the log, so a number that included it could never be checked — the first CI run of this step went red on exactly that, one commit later than the local tree. The open round is written down and not checked, and becomes checkable when the next round commits. A truncated log is not a smaller answer to this question but a different one: the workflow used to fetch two commits, and this step is the reason it now fetches the history (`git fetch --unshallow`), after the last step that truncates it.

**The first number this step produced was wrong, and by its own instrument.** Round 28 reported 17 rounds, 623 commits, 220 overhead, 35.3%. Round 29 split that aggregate by kind and found the split did not add up: the parser looked for `round NN` anywhere in the subject, and three old commits say things like `validity: what the test is worth (v2.3, round 35)` — a round number in a parenthesis, from before this numbering was used for commits. Round 35 therefore swallowed every census commit after it, and hundreds of unnumbered commits with it. Anchoring the pattern at the start of the subject gives **15 closed rounds, 165 commits, 104 of them the loop — 63.0%**, with `census` 53, `bind` 19, `freeze` 13, `render` 19. The real overhead was nearly twice the reported one, and what found it was splitting a number instead of admiring it.

**One census per round.** The largest slice was the census freeze, and the log says why: round 28 froze the census four times (v163–v166), because each freeze was taken while the tree still had changes coming. A census says *the tree is this, at this commit*; a second freeze in the same round means the first was early, and each early freeze costs a commit and a render. From round 29 a closed round with more than one census commit is refused by name. Rounds 13, 22, 23, 26, 27 and 28 are listed in the tool with the reason they are exempt — a rule with an unwritten amnesty is a rule nobody can check. Round 29 is exempt too, with all three of its freezes and the parity failure behind each.

**A file that records a moving thing never arrives.** Round 29 also kept the round it was written in inside the file, "for information", and that is why it could not keep its own ordering: every commit after the render changed that round's counts, so `release-loop.json` was stale again the moment the render was committed, and the next commit needed another render. The schema is `orb.release-loop/2` now: the file holds **only closed rounds**, and the open round is printed and never written. The proof is a self-check, not an argument — the same repository is measured, a commit lands inside the open round, and the written bytes must come out identical; then a file that does carry `open_round` is refused by name.

**The freeze is in the tree now.** Every round froze the census with a script kept outside the repository, and that script had no opinion about the tree it read: round 29 froze v168 over nine uncommitted renders. `publish/freeze.py` refuses a dirty working tree by name, recomputes the entries from the commit's git objects rather than from files on disk (`--verify`), and carries a nine-case self-test including "a commit this checkout does not hold is refused, not guessed". A census is a statement about a commit, so the tool that writes one now refuses anything that is not a commit.

**Tail overhead.** Of the 126 overhead commits in 17 closed rounds, **31 came after the last work commit in their round** — the share that ordering alone can remove, because a round that renders before it freezes has no such gap. It is printed on every render next to the share, and it is the number to move next.

**And the tail is a gate now, not a number — but not the gate that was written first.** The obvious rule was "refuse a render after the last work commit", and it refused this round: a round goes work, then bind (re-signing changes a core asset, so the IP matrix goes stale), then render, then census. That render is not waste. What is always waste is a commit behind the census: the census says "the tree is this, at this commit", and anything committed after it makes that false one commit later, buying a second freeze (already refused) and another render. So from round 32 the gate is that the census closes the round, and a closed round with a commit after its census is refused by name with the count. Rounds before 32 are not judged — the amnesty is a threshold with a date, not a list with no end.

A round that renders twice renders the second time for a signature. Re-signing a verdict rewrites `requirements/requirements.json`, and while that file was frozen byte-for-byte, every re-sign moved a core asset, so the IP matrix went stale and the plan had to be rendered again — the signature was part of the file's identity. From round 33 the register is hashed over what it claims (outcome, task, requirement text, deliverable, command, review scope, verdict, status) and not over what a re-sign legitimately rewrites (`sha256`, dates, history). Writing a new claim still moves it; signing an old one no longer does.

**The share was wrong a third time, and the third correction is the smallest number yet.** Every earlier reading classified a commit by looking for a word anywhere in its subject. Round 33 anchored it: a commit is the act its subject begins with (`round NN kind:`), with the keyword reading kept only as a fallback for subjects that do not follow the convention. On the same 20 closed rounds the anchored reading gives **213 commits, 93 of them the loop, 43.7%** — against 63.3% from the unanchored one. The difference was never work being cheaper than believed; it was subjects that mention the census counting as freezes. Rounds 22, 20, 19 and 18 each held four or five `freeze census vNNN` commits, and a rule that cannot tell a freeze of the census from a mention of it cannot bound the freeze. With the reading fixed, the largest slice is census again — 54 of 93 — which is the shape round 29 predicted and could not measure.

**A measuring instrument that changes now has to show its old reading.** The share was corrected three times in five rounds (29, 32, 33), and each time the new number arrived looking like a discovery. `release/reread.py` loads a classifier from its source blob — not from the tree, so the old one can be run — reads the same log with both, and writes both readings and their delta into `release/rereads.jsonl`. `release/loop.py --check` refuses a classifier whose sha256 is not the one the last record was made with, so the reading can only move through a record. The first record compares the unanchored classifier at `dc51c0b` with the anchored one, both read over the log as it stood at `8233b8f`: **64.3% against 44.2% over the same 224 commits**, minus 20.1 points, split by kind. The record names the commit it was taken at, and a record pinned to a commit the checkout does not hold is refused by name — a reading nothing can re-take is a quotation, not a measurement.

**The file that carries the numbers now names the reading it came from.** `publish/release-loop.json` is re-rendered every round, which made it the last place where a number could appear with nothing behind it: a reader saw 44.2% and had no way to learn which instrument produced it. `measure()` now writes `rendered_by` — the record's id, the commit its reading was taken at, and the instrument's sha256 — and `--check` refuses a published file that names no record, names one that is not in `release/rereads.jsonl`, or names one older than the last record. The record's shape and id are imported from `release/reread.py`, not re-defined: round 33 already paid for one rule written twice.

**And the reading has to survive leaving the tree it was taken in.** Every reading so far was taken once, where it was written, so nothing showed it was a measurement rather than a property of that working directory. `retake()` clones the repository into a temporary directory, checks out the record's own commit there, loads the classifier from that commit's blob, and refuses any difference in closed rounds, commits, overhead commits or the share. It runs inside `reread.py --check`, so the plan and CI take every reading twice — once here, once in a checkout nobody has edited. It rules out a reading that depended on the working tree's state; it does not rule out a mistake in the instrument, and the record says that instead of calling the second reading external.

**Two checkouts agreeing proves nothing if they agree on a rewritten history.** A record pinned a commit by name, and a name survives an amend: rewrite the history behind it and both the tree and a fresh clone read the rewritten log and agree with each other. So `--emit` now also writes `log {digest, commits, first}` — a sha256 over the ordered commit ids the reading was taken from. Ids only: the subjects and times are what the classifier reads, and a digest over them would be a digest over the answer. `--check` refuses a record with no digest, and refuses one whose history at the pinned commit no longer hashes to it; the re-take compares the clone's digest too.

`--plan` prints the same list with the reason attached to each line, which is the part that matters: a step whose reason is not written down is a step nobody can move safely. `problems()` refuses the plan outright when the manifest is anywhere but last, when a name appears twice, or when a step carries no reason.

The position of `diagnose` is the one that was wrong in the first revision of this file. Its "pages agree with scripts" check reads what `panorama`, `zh_cover` and `outward` wrote, so putting it before them makes it report yesterday's counts as a finding and then write a report that is stale the moment those three run. The tool caught this itself, on its own first `--check`, and the fix was to move three steps rather than to add an exception.

## What it refuses

- A plan that does not end with the manifest: the last step records the bytes of everything above it.
- A step named twice. This is not hypothetical — it happened while moving `outward` forward, and `--run` refused to start rather than run one of the two copies.
- A step with no reason.
- A step whose writer is not a writer: the render form must end in `--write`, `--render`, `--emit`, or be a script that writes with no flag.
- **A script that reads the report and writes, and that the plan neither renders nor accounts for.** `NOT_A_RENDER` is the list of the ones that are deliberately not steps, each with a reason (`reports/sign.py` signs an act, not a page; `cite/cite.py` needs the network; the event-driven tools write when something happens, not when a page is rendered). An entry in that list which says `step: quality` counts only while that step really is in the plan.

And during a run, the **first failure stops the plan**. Every step after it is printed as `not run`. A report cannot be assembled out of a plan that got halfway.

**A truncated log is not a shorter answer.** The log pin failed the first time CI read it: the
record said 237 commits at `af28ae1`, the checkout read 32, and the report said the history had been
rewritten behind the reading. Nothing had been rewritten. The reading had been taken in a shallow
copy of this repository — 954 of the 2520 commits the published history holds — and a shallow copy's
log is a prefix of the real one. Every number taken from it was small, self-consistent and wrong, and
the re-take could not see it: two checkouts agree perfectly when both are short, and the short one
never disagrees with itself. `reread.py` now asks git whether this checkout is shallow, and when a
record disagrees *and* the copy is short it says so instead of accusing the history. The record taken
in the shallow copy is withdrawn into `release/rereads-withdrawn.jsonl` rather than amended, because
it was never a reading of this history — amending it would have left a number in the file that no log
ever produced. Re-taken on the complete history, the same round reads 23 closed rounds, 2516 commits
and 46.0% overhead, against 23 rounds, 237 commits and 46.5% from a log an eleventh the size: the
ratio barely moved, which is the clearest sign that it had never been measuring what it claimed.

The second way this failed is worth its own line, because it looks like nothing: `retake()` used to
clone the repository by path. A CI checkout is a commit fetched by sha, with no branch and no remote
ref, and a clone of a ref-less repository is an **empty** repository. The second checkout is now a
fresh repository with the named commit fetched into it, and it refuses to read a shallow one — a
second checkout that is shorter than the first is not a second opinion.

**A reading says where its history starts.** Round 37 pinned the log by digest and CI walked
straight into the hole: a digest over commit ids says *which* commits were read and says nothing about
whether the log began at the beginning, because a prefix of a log is also a list of ids and hashes to
something. The record now carries `log.roots`, from `git rev-list --max-parents=0` — one history starts
once, and a history cut in three places grows three roots. `root_problem()` separates four cases that
all used to read as "the history changed":

- the same root: nothing to say;
- a history that starts elsewhere: a different log, and no number over one describes the other;
- more than one root: the shape of a grafted copy, not of one history;
- a shallow checkout: truncation, not a rewrite — the answer round 37 should have given.

`--check` refuses a record that does not name its roots, and the gate bit on real data the moment it
was written: the record from round 37 carries no roots and is now refused by name. `retake()` compares
the second checkout's roots too, so a second opinion cannot be a shorter one.

The CI step that completes the history stopped saying "history was already complete" when it failed.
`git fetch --unshallow --quiet || echo ...` is the same mistake the plan refuses everywhere else — a
step that could not do its job reporting success — and it is the reason a shallow checkout could reach
the station that measures the log. A failed unshallow is now red, a checkout that still answers
`shallow` afterwards is red, and the step prints the commit count and the root it completed to.

**A reading carries a line somebody else can run.** Every check in this repository runs here,
with this instrument, on this machine; that boundary has been written down for a dozen rounds and was
never crossable, because the numbers left as prose and prose cannot be recomputed. Each record now
carries a credential, derived from its own log fields and never typed:

    orb-read 87926784b994 ec302a18714c 0208bc4da300e7fc 2535

`orb-read` then the commit, the root the history starts at, the first sixteen hex digits of the digest
over the ordered commit ids, and how many commits that is. `--emit` prints it on its own line, because
it is the part that leaves the machine. `--check` refuses a record with no credential, a line of the
wrong shape, and a line that disagrees with the record it sits in; `retake()` re-derives the line from
the second checkout, so it is something another copy produces rather than something this one asserts.

To disagree with it, three commands and nothing else — git and python3:

    git clone --quiet https://github.com/SynomosAI/open-review-bench && cd open-review-bench
    git log 87926784b994 --pretty=%H > ids.txt
    python3 -c "import hashlib;ids=open('ids.txt').read().split();print(len(ids), hashlib.sha256(chr(10).join(ids).encode()).hexdigest()[:16])"

That prints `2535 0208bc4da300e7fc`, and `git rev-list --max-parents=0 87926784b994` prints the root.
Run on this machine against the record the credential names, it gave exactly the four values above —
which proves the line is re-computable, and proves nothing about whether anyone else has done it.

**Two implementations, or it is a format.** A credential that only the file which wrote it can
compute is a format: the same code run twice agrees with itself by construction, and a slip in that code
survives both runs. `release/recompute.py` reads the five tokens and recomputes all four values from
git — `git log --pretty=%H`, `git rev-list --max-parents=0`, `hashlib` — importing nothing from
`release/reread.py`. When it disagrees it names the field, because "the two differ" is the sentence that
makes a reader check both files instead of the one that is wrong. It sits in the plan between `reread`
and `manifest`, and the workflow runs it a second time on its own, outside the plan, so the plan is not
the only place the two are allowed to meet.

What it cannot do is written at the top of the file rather than left to be discovered: it confirms the
arithmetic, never the rule. If the digest were defined over subjects as well as ids, this implementation,
written to the same definition, would agree with the other one and both would be wrong about what a
reader expects. A second implementation catches mistakes in the doing, and nothing else.

The step count is eighteen now, fifteen with a writer: `recompute` and `dispute` have none, like `number_check` and
`reread` — a check that writes is a check that can move the thing it is checking.

**The rule lives in the tree now.** Round 40 put two implementations on the same question and they
agreed — about the numbers, and about nothing else, because each one carried its own copy of the rule.
`release/reading-spec.json` is now the rule: what the commit prefix is, which command finds the root and
in what order, what is counted, and for the digest the algorithm, the input, the join character, the
encoding and how many digits are shown. `release/reading_spec.py` loads it and refuses a spec whose bytes
changed without a new line in `release/reading-spec-history.jsonl`, and refuses a line with no reason —
the same discipline a requirement gets when its deliverable moves.

Both implementations read that rule instead of holding one. `reread.py` hashes with the algorithm the
spec names; `recompute.py` takes the shown width out of the spec's own sentence rather than hard-coding
16, so a spec that says twenty digits changes both without either file being touched. A record now
carries `log.spec`, and a record taken under another version is refused by name rather than compared:
two numbers taken under two rules are not two opinions about one thing.

The gate bit on real data the moment it landed — every record in the tree predates the spec and was
refused for not naming the version it was taken under. That is why the record was taken again this
round instead of edited: `orb-read 278e03b6 ec302a18714c 37010b02a87572d0 2553`.

What this finishes and what it does not. It finishes silent drift: two copies of a rule can no longer
move apart without somebody writing down that they did. It does not make the rule right — one file
obeyed by both implementations means a wrong rule is wrong twice, and the two-implementation check no
longer reaches the definition at all. That was always true; it is written here so that it is not
discovered by somebody quoting this round as proof the number is correct.

## What it deliberately does not do

- **It does not commit, freeze the census, or re-freeze core assets.** Those act on a commit, and a command that renders and commits at once leaves no moment where a reader can see the tree in between. `--plan` prints them as the after-run steps instead.
- **It does not decide that a failure is tolerable.** There is no `--force`.
- **It only sees a reader that names the report's path literally.** `validity/quality.py` and `interop/merge.py` build that path from pieces, so the scan could not have found them; they are steps because a person put them there after two CI runs asked why their outputs were stale. The scan catches the ordinary case and the reason list carries the rest — it is not a proof that no writer is missing.

## The station

`the order the derived files are rendered in is written down, not remembered` runs `--selftest`, `--plan` and `--check`, parses the printed plan (eighteen steps, manifest last, every step with a reason), and takes a `git status --porcelain` snapshot either side of the read-only pass. A check form that writes is caught as a changed tree, which is the only way to notice that "read-only" was a claim rather than a property.

Its self-test injects a failing step and a step with no writer: the run stops, the later step never prints, it is reported as not run, and the writer-less step is skipped out loud. It also takes a reader out of the plan in memory and requires the coverage gate to name it.

## Running it

    python converge.py --plan        # the order, with reasons
    python converge.py --check       # every step's read-only form, stop at the first disagreement
    python converge.py --run         # every writer, in order
    python converge.py --selftest

After `--run`: commit, then `python ip/ip.py --freeze-core`, then freeze the census in a commit of its own. `converge.py` does none of those, and says so when it finishes.

## What was not found

Every number above says what was measured. None of them said what was looked for and not found, and the
difference matters: a repository with no disputes and a repository where nobody looked are the same
silence from outside.

So the ledger exists, and it is empty. `release/disputes.jsonl` holds zero lines today, and the zero is
the record. `release/dispute.md` says what belongs there — a credential that, recomputed by you, comes out
to different four values — and what does not: a record taken under another spec version (the credential
names its rule), a number from a shallow checkout (that is the copy being short), or a disagreement about
what should have been measured, which is a better question than a ledger can hold.

`release/dispute.py --render` writes `release/dispute-state.json`: which credential the emptiness is
about, the date it was checked, and how many entries are open. Two things about that file are the point.
It is dated against a specific reading, so last round's "no dispute" cannot be inherited by this round's
numbers — `--check` refuses a state whose `as_of` is not the credential in the tree. And an open entry
cannot be cleared by rendering: the count goes up, the entry is named, and the state says so in words.

    {"on": "…", "by": "…", "credential": "orb-read …", "claim": "…", "status": "open"}

That line is never deleted, only edited to `settled` with the reason. A dispute that vanishes is not a
dispute that was answered.

The station sits after `recompute` in `converge.STEPS`, which is why the plan is now eighteen steps with
fifteen writers: the finding has to be re-affirmed for the reading the steps above settled. It is one of
the three steps with no analysis of its own — it reads what the chain says and writes down whether anyone
has contradicted it.

**What this does not do.** An empty ledger proves nobody wrote to it. It does not prove anyone read the
credential and agreed, and the verdict stays UNVERIFIED on exactly that ground. This round makes the claim
falsifiable and dated; it does not make it third-party.


## A door somebody can walk through

Round forty-two left the ledger empty and said so. It also left the door at JSON — five keys on one line,
with the right quoting — which is to say the door opened onto people who already know how this repository
is built. An empty ledger with an unreadable door is another way of saying nobody looked.

`release/dispute-intake.py` takes four labelled lines instead, the way a person writes them into an issue:

    who: your name or handle
    credential: orb-read <commit> <root> <digest> <count>
    recomputed: <count> <digest> <root>
    ran: <the commands you ran, on one line>

It checks what can be checked before anything is written: the credential is five tokens in the shape the
rule names, the commit and root are hex of the length a credential shows, the digest is hex of the width
`release/reading-spec.json` states (read from the spec, not hard-coded, so a rule that says twenty digits
changes the intake too), and the count is a number.

And then the check that earns its place: **if your recomputation agrees with the credential, the draft is
refused.** You have confirmed the reading rather than disputed it. Filing a line that argues nothing would
fill a ledger whose whole value is that it is empty.

Two modes, deliberately separated: `--file draft.txt` prints the row it would write and writes nothing;
`--file draft.txt --append` writes one line, and then says to run `dispute.py --render`. A person can see
what would be filed before filing it.

The self-test is eight cases, and three of them are the failures that matter: agreement is refused rather
than filed, a draft with no author is refused, and a digest cut to the width the rule does not name is
refused with the width in the reason. The template is one command — `--template` — so the four lines never
have to be remembered or retyped from a page.

**What this does not do.** It makes the door walkable. It does not make anyone walk through it, and the
ledger is still zero lines: an intake that nobody used is a well-lit empty room. The verdict on R94 and R95
stays UNVERIFIED for that reason, and will until a line arrives that this repository did not write.


## Who settled it

Last round opened the door; the ledger still had two states and an author for only the first one. `settled`
could be produced by editing a line, and nothing downstream could tell that from a dispute somebody actually
answered. That is the same shape as the silence this chain has been removing — an outcome with no author.

So the answer gets fields, written by `release/dispute-answer.py` and checked by `dispute.py`:

- `answered_by` and `answered_on` — who, and when;
- `answered_as_of` — which reading the answer is about, so an answer cannot float free of a number;
- `why` — the reason, required, no flag that skips it;
- `claim_sha256` — the digest of the complaint as it was when answered.

That last field is the interesting one. Answering a dispute is not the place to rewrite it, and a digest
taken at answer time makes that checkable rather than promised: `--check` recomputes it and refuses a settled
line whose claim has changed since. Two more refusals go with it — a settled line with no author, and the same
dispute answered twice.

The tool has three modes, and none of them is quiet: `--list` prints what is open, a bare call prints the row
it would write, `--append` writes it and says to re-render the state.

**Rehearsed end to end, on temp files, not on the ledger.** A draft went in as four lines of text, was filed,
the state said one open dispute, the answer was written, the state said no open dispute, and a settled line
with a rewritten claim was refused by name. The repository's own ledger came out of that rehearsal with zero
lines, which is the point: the path works and has still carried nothing.

**What this does not do.** It makes a silent settlement impossible by this route, and it is our own route. A
person with write access can still produce a settled line with a plausible author and a plausible reason; the
digest stops them changing the complaint, not from answering it. The verdict stays UNVERIFIED.


## An apology and a fix

An answer that admits the reading was wrong and changes nothing is a legitimate outcome — and it is a
different outcome from an answer that changes the thing. Until this round the ledger could not tell them
apart, because `settled` carried a reason and nothing else.

So `led_to` is now required, in one of two shapes, and the difference is the point:

    {"commit": "fea2187e", "file": "release/dispute-intake.py"}   # this is what the answer changed
    "none: the reading was right and the credential matches"       # and this is why nothing needed to change

The first shape is checked against git, not against itself: the commit has to exist (`git show` succeeds) and
it has to be a commit that touched that file. Point at the wrong file and the check says so, with the files
the commit actually touched. Point at a commit that is not in this history and it says that instead. The
second shape is allowed only with a sentence — "acknowledged, nothing to fix" is a real outcome and a
reasonable one, but it has to be argued, not implied.

Three refusals come with it: no `led_to` at all, a `none:` with nothing after it, and a `{commit, file}`
whose file the commit never touched.

**Rehearsed against real history, on a temp ledger.** An answer pointing at `fea2187e` and
`release/dispute-intake.py` was accepted and git agreed the commit touched twenty-two files including that
one; the same commit pointed at `uc30/tools/fix_expect.py` was refused with the actual file list; a
nonexistent commit was refused as one git cannot show; and an `--acknowledged-only` answer went through
without claiming a change. The repository's own ledger came out of it with zero lines.

**What this does not do.** It proves the commit touched the file, not that the change was caused by this
dispute or that it fixed anything. A person can cite an unrelated commit that happened to touch the same file.
The verdict stays UNVERIFIED, and this is the specific reason it does.


## What the change was

`led_to` proved that a commit touched a file. It could not tell a commit that happened to touch it from one
that changed it, because "touched" is a true statement about a list of paths.

So the named change now carries three numbers, taken by `dispute-answer.py` and recomputed by
`dispute.py --check`:

    {"commit": "fea2187e", "file": "release/dispute-intake.py",
     "added": 186, "removed": 0, "file_sha": "b06bd618a17c"}

`added` and `removed` come from `git show <commit> --numstat -- <file>`, `file_sha` from
`git rev-parse <commit>:<file>` — the blob the file became. A citation whose numbers do not recompute is
refused, with both the recorded and the actual values in the reason; a `led_to` that names the file and not
the change is refused too, because naming the file is not saying what changed in it.

The state file now also carries `changed_lines`, added and removed across every answered dispute. That is
the number the ledger was missing: whether "we took it seriously" cost one line or a hundred and eighty-six
is now visible rather than implied.

**Rehearsed against real history on a temp ledger.** The intake fix is `+186/-0` at blob `b06bd618a17c`; an
answer recording those numbers was accepted; the same answer claiming `+99` was refused with
"git says 186/-0 at b06bd618a17c"; a `led_to` with the commit and file but no counts was refused. The
repository's own ledger came out at zero lines.

**What this does not do.** It proves the commit did that to that file. It does not prove the dispute caused
it, and a person who edits a file for their own reasons can cite that commit afterwards. The fingerprint
narrows the lie from "any commit touching this path" to "a commit that made exactly this change"; it does not
close it, and the verdict stays UNVERIFIED for that reason.

## Who signed it

The answer had a name on it. A name is a thing a person types, so nothing in the ledger distinguished
"Jane answered this" from "someone wrote the word Jane".

Now the answer is signed: Ed25519 over three fields, in this order, pipe-separated --

    claim_sha256 | led_to | answered_on

-- with the key whose public half is published at `trust/keys/report-signing-2026.pub.pem`
(`ed25519:658a2ae150e0cbd5`). Not the whole line: a signature over the line would have to be re-made every
time anything else about it was touched, and these three are what a reader checks. The stored record also
says which key signed it and what the signature covers.

`dispute.py --check` now refuses four things it used to take on trust: a settled line with no
`answered_sig`; a signature that does not hold over that line's own three fields; a signature naming a key
we do not publish; and a signature from a key that has been revoked, using the same compromised/retired rules
the report signer already follows. The refusals name the reason and, where it helps, the message that failed.

`dispute-answer.py` is the only path that writes a settled line, and it now refuses to write without a key.
Three refusals before anything reaches the ledger: no private key on this machine (a checkout can check the
ledger and cannot answer in it); a key that is not the published one (a signature nobody can look up is
unforgeable and meaningless in the same breath); and a key that has been revoked.

**Checked by a second implementation, not by the first one agreeing with itself.**
`offline_verifier/verify.py --ledger` takes the ledger, the public key and nothing else, rebuilds the signed
message from the row's own fields, verifies each settled line, re-checks the claim digest, and re-checks
revocation. It imports nothing from `release/`. On a ledger with no settled answers it exits 3 and prints
NOT_APPLICABLE: an empty file is not a pass, it is a question nobody has asked yet.

**Rehearsed on a temp ledger with the real key.** One open dispute was answered and signed; `dispute.py
--check` returned zero problems; the independent verifier agreed, five facts of five. Then four edits after
signing were each refused: the change count moved from 186 to 185, the day moved to the next day, `led_to`
rewritten to claim nothing needed changing, and the row re-pointed at a claimed `none:` reason. A machine
with no private key was refused; a valid key that is not the published one was refused and named both key
ids. The repository's own ledger came out at zero lines, as before.

**What it does not do.** It proves these three values were signed by the holder of that key. It does not
prove the answer is right, and it does not prove the key holder is the person named in `answered_by` -- that
field is still typed text, and the signature says "this key approved these three values", nothing about civil
identity. It also means one person has to hold the key: the ledger is unforgeable by everyone else and
answerable by exactly one, which is a real limit of a one-operator bench and is written down as one.

**The nearest neighbour.** The CVE Program's dispute policy (effective 2 July 2025) is the closest public
process to this one: a disputing party must submit a rationale with evidence, an adjudicator must acknowledge
it in writing within three business days, the record is tagged "disputed" with a reason, both positions are
kept, and a dispute may persist indefinitely with the program making no determination of its own. What they
have that we do not is a third party: someone outside the publisher who decides, with a stated deadline, and
whose decision can be final. Our ledger has one operator who signs their own answers, and no adjudicator
above them. What we have that this table could not find elsewhere is the signature bound to the change itself
-- three fields, recomputed by git, checkable by a stranger with the public key and no copy of our code.

## A reason, and a second look

A signed answer used to cover three things: which complaint it answered, what it led to, and the
day. The sentence explaining *why* sat beside the signature, not inside it. That was a hole with a
specific shape: anyone could leave the signature alone and rewrite the reason, and every check in
the tree would still pass -- the signature was still valid over the fields it covered, and the
reason was simply not one of them. The ledger would then hold a perfectly signed answer with a
caption where the reasoning should be, and "we closed it because we looked and the number is right"
could become "we closed it" after the fact.

So the message grew a fourth field. It is now `claim_sha256|why_sha256|led_to|answered_on`, and each
answered line records which fields its signature covers, in a field called `signs`. A signature that
claims the older three-field shape is not silently accepted: it is refused by name, because a
signature over an older message is a claim about a different set of fields. The ledger holds no
answered lines today, so nothing had to be migrated; that is luck of timing, and it is written down
rather than assumed.

Two checks follow, and they are deliberately different in strength. The reason's digest is recomputed
from the sentence in the file -- that needs no key, no signature, no cryptography, and it catches the
common case, someone editing the words after the fact. The signature catches the rest. Both are
reported separately so a reader can see which one fired. The wording of the first, in the code, is
"a reason that can be replaced after it was given is a caption, not a reason".

**A changed mind is a new line.** The other half of this round is what to do when an earlier answer
was wrong. The temptation is to edit the old line: fix the reason, re-sign, done. That would leave a
ledger where history is whatever the last editor believed. Instead a rehearing is filed as a new
dispute, through the same plain-text intake, with two extra labels:

```
rehears: 0123456789abcdef
again: the clone behind that recount was depth one, so it saw one commit
```

`rehears` is the digest of the complaint whose answer is being revisited; `again` says what changed.
Both or neither -- one without the other is refused, a rehearing that names a digest no settled line
carries is refused, and `again` shorter than a sentence is refused, because "I was wrong" with no
statement of what was wrong is not something a reader can check. The old line keeps its signature and
its reason, the new line carries the correction, and the state file counts both: `signed_answers`,
`changed_lines`, `rehears`.

**Rehearsed on a temp ledger with the real key.** Two disputes were filed through the plain-text
intake, answered and signed with the published key, the second one rehearsing the first. `dispute.py
--check` returned zero problems. The independent verifier, which imports neither writer, rebuilt both
messages from the rows' own fields and reported fifteen facts of fifteen. Then, each refused: the
reason swapped after signing (caught by the digest check, not the signature), a signature declaring
the old three-field shape (refused by name), and a rehearing pointing at a digest nobody settled
(caught by both). The repository's own ledger came out at zero lines, as before.

**The nearest neighbour.** Scholarly retraction is the mature version of this problem, and COPE's
retraction guidelines settle it the same way: retraction is described as "a mechanism for correcting
the literature and alerting readers to publications that contain such seriously flawed or erroneous
data that their findings and conclusions cannot be relied upon", the notice is a new publication
linked to the article rather than an edit to it, and the guidelines hold that retracted articles
should not be removed from the electronic archive. That is our rule too, arrived at from the other
direction. What they have that this bench does not: an editor with authority to retract against the
authors' wishes, and an institution behind the notice. What this bench has that a journal does not:
the correction is a row whose fields are checked by two implementations and whose reason cannot be
swapped after the fact, in a file a stranger can read without our code.

**What it still does not do.** A rehearing is a claim by whoever files it, signed by whoever answers
it. It records that an earlier answer was revisited and what the revisiting said; it does not prove
the second answer is better than the first. And the reason is bound, not judged: a signed, digest-
checked, perfectly preserved reason can still be a bad one.

## Evidence that arrives while the dispute is open

Round 48 finished two ends of this chain and left the middle empty. A settled answer could be revised
by naming the answer (`rehears`). An unanswered complaint could only be re-filed, and the ledger
refuses the same claim twice. So a filer who found a second document on the afternoon they filed had
no move: their evidence either had to be squeezed into the first message, which they had already
sent, or held until an answer came and then filed as a revision of it -- which is a strange thing to
do with evidence that was never answered.

The middle is now a line of its own, and the intake accepts it in the same four-line form plus two
labels:

```
supplements: ff27417b299a19e7
added: the 2025 edition of the same clause, which I did not quote the first time
```

Both or neither. `supplements` must be the digest of a complaint that is still open in this ledger --
if it has already been answered, the refusal says so and names the other route, because a settled
dispute is revisited by saying what changed, not by adding evidence behind the answer. `added` must
be a sentence, because "here is more" with no line a reader can check is the same file sent twice.
Filing the identical piece of evidence against the same dispute twice is refused. A supplement does
not become a second open dispute: the state counts `supplements` beside `open`, and one argument with
two documents in it reads as one argument.

**The answer has to name it, and the signature covers it.** This is the part that took the round from
bookkeeping to a gate. The signed message grew a fifth field, in this order:

```
claim_sha256|why_sha256|more|led_to|answered_on
```

`more` is the digests of the evidence filed against that dispute, sorted and comma-joined, or `-`
when there was none -- `-` and blank are different claims, and a field that renders both as nothing
makes them look the same. The answer tool fills the field from the ledger rather than from the
operator's memory, and `--answered-more` exists only so a caller can be refused for naming a subset:
an answer that picks which evidence it answers is answering a version of the complaint nobody filed.
Two checks follow from that. The settled line's digests must equal the ledger's, which needs no key.
And the signature, which covers them, stops holding the moment another piece arrives -- so late
evidence breaks the answer's signature instead of slipping in behind it.

**Rehearsed on a temp ledger with the real key.** A stranger filed a dispute through the plain-text
door; the same stranger then added a second document while it was unanswered; the answer named it
without being asked. The state reported one open dispute and one supplement. `dispute.py --check`
returned zero problems on a rendered state, and the independent verifier -- which imports neither
writer -- rebuilt the five-field messages from the rows and reported nine facts of nine. Then a third
document filed after the signing: `settled_problems` reported "answers a dispute with 2 piece(s) of
evidence added to it and names 1", and the verifier said the same in its own words. An answer asked
to name zero of one piece was refused. The repository's ledger came out at zero lines, as before.

**The nearest neighbour.** Patent opposition has the mature version of this problem and solves it by
preclusion: under Art. 114(2) EPC the European Patent Office "may disregard facts or evidence which
are not submitted in due time", and the Guidelines say the decision weighs the evidence's relevance,
the stage reached and the reasons for the delay. That is a court-like answer -- a deadline, a
discretion, and a party who can lose the right to be heard by being late. This bench has none of
those and should not pretend to: it cannot judge relevance, it has no deadline to enforce, and its
one operator is not an adjudicator. What it does instead is weaker and checkable: every piece of
evidence that arrives is written down with a date, and the answer cannot be given without naming it.
Admissibility is not decided here; acknowledgement is required.

**What this still does not do.** A supplement is evidence, not a ruling that the evidence is good. An
answer can name a document and dismiss it in one sentence, and that sentence is signed and cannot be
swapped -- but nothing in the tree says whether dismissing it was right. And the evidence arrives
from whoever filed it: a stranger can add ten documents and make the answer longer without making it
better.

## Naming a document is not reading it

Round 49 made the answer name every piece of evidence filed against the dispute, and in doing so it
created a hole exactly the size of the fix. Two answers now produce the same line: one that read the
document and found it changed nothing, and one that never opened it. Both name it. The ledger counted
them the same, and the signature covered the naming.

So the answer says what the document did -- and there are two outcomes, because a reader can check two.

```
answered_weigh: [
  {"claim_sha256": "907bba32c3a3b15a", "verdict": "held",
   "why": "recounted with the 2025 edition included; the count is 2553 in both"},
  {"claim_sha256": "ff27417b299a19e7", "verdict": "changed",
   "why": "the 2025 edition says 2559, so the number in the answer is wrong"}
]
```

`held` and `changed`, and nothing else. "Considered" is refused by name, because it is exactly the
claim that cannot be caught being false. Every entry needs a sentence of its own: `why` shorter than a
sentence is refused, since "looked at it" with no consequence is the same record as "did not look". The
weighing must cover exactly the pieces the answer names -- not a subset, and not a document that was
never filed. And a `changed` verdict with no recorded change is refused, in the writer and in the
checker: an answer that moved has to point at what moved, and `none: nothing needed to change` next to
"this evidence changed my mind" is a contradiction, not a nuance.

**The verdicts are inside the signature.** The message grew a fifth field, so it is now

```
claim_sha256|why_sha256|more|weighed|led_to|answered_on
```

where `weighed` is the sorted `digest=verdict` pairs, and `-` when nothing was filed. The sentences stay
in the row where a human reads them; the digest covers the verdicts, because the verdict is the part
that could otherwise be flipped from `held` to `changed` after signing with nobody the wiser. That is
the whole reason for the round: the honesty of a weighing cannot be checked by anyone, but its stability
can, and a claim that cannot be quietly revised is worth more than a claim that is merely sincere.

**Rehearsed on a temp ledger with the real key.** A stranger filed through the plain-text door; the same
stranger added a second document while it was open; the answer was refused for naming it without
weighing it, then accepted once it said `held` with a consequence ("recounted with the 2025 edition
included; the count is 2553 in both"). The signed message read
`…|907bba32c3a3b15a|907bba32c3a3b15a=held|none:nothing to change…`; the independent verifier, importing
neither writer, reported eleven facts of eleven. Then the verdict in the file was flipped from `held` to
`changed` by hand: `weigh_problems` refused the row and the verifier went red on two facts at once -- the
signature and its own reading of the verdicts. A `changed` verdict with `none:` behind it was refused by
the writer, and `considered` was refused as not being one of two outcomes. The repository's ledger is
still zero lines.

**The nearest neighbours.** Criminal appeal has the mature form of this question and answers it with a
required finding rather than a field: under Fed. R. Crim. P. 52(a), "Any error, defect, irregularity, or
variance that does not affect substantial rights must be disregarded" -- the court does not merely note
the error, it must decide whether the outcome stands, and that decision is in the reasoned judgment.
Patent opposition has the other half: where late evidence is not admitted, the EPO Guidelines require the
department to inform the party "in the decision" that the evidence was not submitted in due time and,
being irrelevant, will be disregarded (E-VI, 2). Both put the disposition on the record, and both leave
the judgement to an adjudicator with reasons.

That is the difference worth stating. A court's harmless-error finding is reviewable because a second
court can disagree about whether the outcome would have changed; here, one operator answers, and no
second reader is empowered to overrule the verdict. What this bench adds is narrower and does not need a
judge: the verdict is a fixed field, it must be one of two words, it must cover everything named, a
"changed" must land somewhere, and all of it sits inside a signature that breaks if anyone edits it
afterwards. Reviewability is not created; revisability is removed.

**What this still does not do.** `held` is still the answerer's word. A careful reader and a lazy one
produce the same verdict with different sentences, and nothing in the tree can tell the sentences apart
in quality -- only in length. The one asymmetry is that a lie of omission now costs more: leaving the
document out is refused, and calling it `changed` without recording the change is refused, so the cheap
lie has been taken away and the expensive one -- writing a confident sentence about a document you did
not read -- is left in plain sight, signed.

## An argument that grows one document a day

Round 49 let evidence arrive after the answer was written, as its own line. That was right, and it had
no bottom. A dispute could take a second document the day the answer went out, a third the day after,
and a fourth on the day someone asked whether it was answered -- and every piece reopened the answer,
because the answer has to name and weigh everything filed against it. The answer could always be one
document out of date, and the honest way to keep up was never to sign. An instrument whose correct use
is "do not use it" has already failed.

So a dispute takes three pieces of added evidence, and each one carries a sentence.

```
supplements: 907bba32c3a3b15a
added: the 2025 edition of the same clause, which I did not quote the first time
late_because: I found the 2025 edition only after I had already sent the first message
```

`late_because` is required, and it is required to be a sentence: under fifteen characters is refused,
so "later" and "再看" do not pass. Its digest is written beside it as `late_sha256`, computed the same way
as every other digest here, so a reason replaced after filing is caught by the verifier with no key at
all -- which is the point of putting it in the row rather than in a paragraph. The reason is not judged
for being good. It is judged for existing, for being specific enough to disagree with, and for staying
the same. A fourth piece is refused at the door with both remaining routes named -- a new complaint, or
`rehears:` if the old one has been answered -- and refused again by the writer's checker and by the
independent verifier if someone types it into the file.

**The signature did not change.** `claim_sha256|why_sha256|more|weighed|led_to|answered_on` — six fields,
as in round 50. The cap is a rule about how many lines may exist, not about what an answer says, so the
answer keeps signing exactly what it always signed, and `state_of` gained one counter,
`supplements_at_cap`, so the file can be asked how many disputes are full.

**Rehearsed on a temp ledger with the real key.** A stranger filed; a piece was refused for arriving
with no reason; three pieces were accepted, each with its own sentence and each recording
`late_sha256=45a22da4…`, `694acabf…`, `c60f41ca…`; the fourth was refused with the text naming
`rehearing`; the state read `open=1 supplements=3 at_cap=1`; one answer weighing all three was accepted
and the signed message carried `5aeed62e1754ff55=held,957ce0138d8648ea=held,f8de8592e2c0fabf=held`, with
`dispute.py` reporting 0 problems and the independent verifier 19 facts of 19. Then the late reason in
the file was rewritten by hand: `supplement_problems` refused it ("carries the late reason
'45a22da4c0c97a7c' records but the sentence beside it hashes to '8727c2…'") and the verifier went red on
the late-reason fact alone. A fourth piece typed straight into the file was refused by both. The
repository's ledger is still zero lines.

**The nearest neighbours.** Patent opposition knows this problem by its symptom: in T 0969/14 the board
described "the drip-feed of arguments" as a recognised way of stretching an oral hearing, and the EPO
Guidelines list, among the things to be weighed when evidence arrives late, its relevance, the stage the
proceedings have reached, and the reasons given for the delay (E-VI, 2). Both name the right variables.
Neither turns them into a number: the weighing happens in the deciding body's head, is written up as a
conclusion, and is reviewable only by disagreeing with the conclusion. The party learns the reason was
insufficient after the fact, with no way to have known beforehand how much was too much.

That is the difference worth stating. A board can weigh an excuse because it has authority and a written
decision; this bench has neither. What it can do is make the reason a line with a digest and the
patience a constant: three, printed in the template, so a party knows exactly how many times a complaint
can grow before the door closes and can count what is left. The cap does not judge whether an argument
is worth hearing. It prices the delay, and it prices it in public.

**What this still does not do.** Three is a number we chose, not one derived from anything -- a fourth
document may be genuinely decisive. The comfort is that the choice is visible in the template and in
the constant, so it can be argued with, which is more than can be said for a discretion exercised in a
room. And a reason can still be true and unhelpful: nothing checks that "I found it later" is not a
description of not looking. That lie stays cheap, and it stays signed.

## One reading, one open complaint

Round 51 capped the evidence a dispute can take at three pieces and, in the same message, told the filer
past the cap to "file a new complaint". That is a lock fitted to one side of a door. A fresh complaint on
the same reading has a new digest, so it starts with three more pieces; and two open complaints on one
reading mean two answers, two signatures, and nothing in the ledger saying which answer speaks for the
reading. The cap had priced nothing, because the thing it capped could be replaced.

So the door asks the ledger two questions before it writes an ordinary complaint, and the checker asks
the same two of the file.

```
if this reading already has an open complaint:
    "one reading gets one open complaint ... add evidence with supplements: <digest>, or wait"
if this reading was already answered:
    "a second complaint on it is a rehearing: file it with rehears: <digest> and an again: sentence"
```

Both refusals name what to do instead and carry the digest to name, because a refusal that does not say
which line it is about is a refusal the filer has to guess at. Neither is about what an answer says, so
the signed message is unchanged at six fields; what changed is which lines may exist.

**A `rehears` was already the right shape; nothing had required it.** Round 48 built the rehearing so a
settled answer could be argued with instead of edited, and round 51's cap leaned on it. But nothing said
a second complaint on an answered reading *had* to be one, so a filer could file the same reading fresh,
keep the earlier answer standing, unrevised, and collect three more pieces of evidence for the trouble.
The rule is now a rule: after an answer, a complaint on that reading must name the answer it argues with.

**Rehearsed on a temp ledger with the real key.** A stranger filed (`ff27417b299a19e7`); filing the same
reading again was refused with the open digest named and the `supplements:` route spelled out; evidence
was added instead (`907bba32c3a3b15a`) and accepted; the answer named and weighed it, `dispute.py`
reporting 0 problems; filing the same reading a third time was refused with `rehears: ff27417b299a19e7`
printed in the message; filing it as a rehearing was accepted (`12ec4260c7b90b16`, `rehears
ff27417b299a19e7`), 0 problems, 14 facts of 14 in the independent verifier; and two open complaints on
one reading, typed straight into the file, were refused by both. The repository's ledger is still zero
lines.

**The nearest neighbours.** The EPO has this rule and says it in one sentence: in T 0009/00 the board
held that a person who files two oppositions to the same patent "acquires party status as opponent only
once", and that "no one is entitled to have an administrative authority or a court take a second
substantive decision on a case which has already been settled (ne bis in idem)". The common law has the
same rule from the other end -- "in general, a party may not split a single claim into separate
lawsuits", the prohibition existing "to prevent vexatious and oppressive litigations".

Both are stronger than what is here: a court can hold a second suit precluded, and an opposition
division can declare the second opposition inadmissible, including on the ground that it was filed by
the same party twice. This bench cannot dismiss anything. What it can do is make the second complaint
address the first answer instead of starting again: the digest has to be in the row, the sentence saying
what changed has to be in the row, and the earlier answer stays exactly where it was, signed, for a
reader to compare against.

**What this still does not do.** The rule keys on the credential, which is a string the filer pastes in.
Two people disputing the same reading are one reading here, so the second of them is refused and told to
add evidence to a complaint that is not theirs -- the counting is per reading, not per person. And a
filer who can recompute a different reading honestly can open a complaint on that one; the rule stops
re-filing the same reading, not arguing about a different one.

## The age of an unanswered complaint

Round 52 left one open complaint per reading. The effect is that "nobody has answered" became the only
way a reading could stay in dispute, and nothing measured how long it stayed that way: `state_of` printed
`1 open dispute` for a complaint an hour old and for one four months old, so a reader could not tell a
queue from a graveyard.

The age now comes from the row -- `on` against `checked_on`, the date the state was last read, both
written in the tree -- and deliberately not from the clock at check time. If it read the clock, the same
commit would be green the day it was pushed and red a month later with nothing changed, and a build whose
colour depends on the calendar teaches people to re-run rather than to read.

Past thirty days (`MAX_SILENT_DAYS`) the row must carry `pending`: one sentence, at least fifteen
characters, saying who is looking and where it is stuck, with `pending_sha256` beside it. A one-word note
is refused at the writer; a sentence swapped afterwards is refused by `check()` and, separately, by the
independent verifier reading the same rows. It is written with `release/dispute.py --pending <digest>
--says "..."`, which refuses a digest that is not an open complaint. `state_of` gained
`oldest_open_days` and `pending`.

Under thirty days nothing is demanded. A complaint answered in a fortnight never produces a note, so the
instrument stays quiet where it has nothing to say.

**Rehearsed on a temp ledger with the real key.** Filed today (`ff27417b299a19e7`): no note asked for.
Aged by hand to 2026-10-01: `dispute.py` refused with "has been unanswered for 69 day(s), and says
nothing about who is looking", `oldest_open_days=69 pending=0`. `soon` and the empty string were refused
at the writer, and so was a digest nobody had filed. A real sentence -- "it is on my desk and the second
reader is back on Friday the 12th" -- was recorded: 0 problems, `pending=1`, 4 facts of 4 in the
independent verifier. The sentence rewritten afterwards was refused by `dispute.py` naming both digests
(`c39dd2b56e2423ca` against `9caad228a3ef8fa9`) and red in the verifier on that one fact, and nothing
else. With no `--as-of` the verifier reports the age as unchecked rather than passing it. The
repository's ledger is still zero lines.

**The nearest neighbours.** 5 U.S.C. §555(b) puts the duty in one sentence: "With due regard for the
convenience and necessity of the parties or their representatives and within a reasonable time, each
agency shall proceed to conclude a matter presented to it." It is a duty with no number and no
consequence attached. The GDPR gets closer to what is here: a controller answers "without undue delay and
in any event within one month of receipt of the request", may extend "by two further months where
necessary", and "shall inform the data subject of any such extension within one month of receipt of the
request, together with the reasons for the delay" (Art. 12(3)).

The GDPR is the closer model: a number, an extension, and a duty to give reasons. Two differences, both
against this bench. It tells the person -- the extension has to reach the data subject -- whereas here the
note sits in a file the filer has to come back and read, and nothing is sent. And it is policed by a
supervisory authority, whereas here the only consequence is a red build, which a maintainer can outrun by
typing any fifteen characters. The sentence has to exist and has to stay the same; nothing makes it true.

**What this still does not do.** Thirty is a number we chose, a month because a month is the unit people
already think in. `pending` is written by the operator, not by the filer, and no field records who typed
it -- the note says who is looking, and nothing checks the claim. And a maintainer who never opens the
ledger still passes, as long as the tree is checked on a day inside the window.

## The note that says who is looking is signed

Round 53 made a complaint past thirty days carry a sentence saying who is looking. It accepted the
sentence as written. That made a note and a name the same shape: anyone who can write to the ledger can
make a dispute look attended to, and the reader of the state file -- who is exactly the person the note is
for -- had no way to tell a maintainer from a stranger with an editor. The round before that had already
made an answer carry a signature; the note beside it was still free text.

So the note is signed, over its own four fields:
`claim_sha256|pending_sha256|pending_by|pending_on`. `pending_by` is the key id, `pending_on` the day, and
`pending_sig` the signature, made with the same published ed25519 key that answers a dispute. The two
refusals are the same two: a key that is not the published one, and a key that has been revoked. It is
written with `release/dispute.py --pending <digest> --says "..." [--on YYYY-MM-DD]`; a checkout without
the private key can read a note and cannot write one, which is the limit worth stating.

Both implementations check it from different directions. `dispute.py`'s `pending_problems` rebuilds the
message from the row and verifies against the published key; `offline_verifier/verify.py` writes the same
four-field message again, with its own constant, and reports one fact per note. The digest check from
round 53 stays where it was, because a signature over a digest does not notice a sentence swapped behind
it -- that is what the second check is for.

**Rehearsed on a temp ledger with the real key.** A complaint filed and aged by hand to 2026-10-01, no
note: both sides red with "has been unanswered for 69 day(s)". A note signed by `ed25519:658a2ae150e0cbd5`
on 2026-11-02 over `ff27417b299a19e7|c39dd2b56e2423ca|ed25519:658a2ae150e0cbd5|2026-11-02`: 0 problems,
5 facts of 5 in the independent verifier. Then four attacks. Signature deleted: refused as "a pending
note and no pending_sig". Re-attributed to `ed25519:someone-else`: the signature no longer holds over the
four fields. Sentence rewritten with the digest left behind: refused by the digest check, and red in the
verifier on that fact. Day moved to 2026-12-09: signature fails. The untouched row still passes 0
problems, and the repository's ledger is still zero lines.

**The nearest neighbours.** FRCP 11(a): "Every pleading, written motion, and other paper must be signed
by at least one attorney of record in the attorney's name -- or by a party personally if the party is
unrepresented", and "The court must strike an unsigned paper unless the omission is promptly corrected
after being called to the attorney's or party's attention." EPC Rule 50(3) says the same for filings:
documents filed after the application "shall be signed", and if one has not been signed the Office
invites the party to do so, "otherwise it shall be deemed not to have been filed."

Both are stronger than what is here in one direction, and weaker in another. Stronger: an unsigned paper
is struck, and an unsigned filing is deemed never to have happened -- a human authority removes it.
Weaker: a human decides whether the omission is promptly corrected, and the party is invited before
anything is lost. Here nothing is removed and nobody is invited: the build goes red the moment an unsigned
note exists, and no discretion enters into it. What both rules have that this does not is a reason for
signing beyond identity -- Rule 11(b) makes the signature a certification that the paper is not presented
"for any improper purpose". This signature says who and when. It does not promise the note is true, and
no mechanism here could.

**What this still does not do.** One key is one signer: a maintainer who shares the key shares the "who",
and nothing separates "this is the person who answers disputes" from "this is the person who says somebody
is looking". The note is signed by an operator, so a note saying "the second reader is back on Friday" is
signed by whoever holds the key, not by the second reader. And the sentence's content is still unverified
prose: a signature says a key wrote it, never that anybody opened the file.

## Two keys, because one key was doing both jobs

Round 54 signed the note that says who is looking, and signed it with the key that answers disputes. Read
that sentence twice: the person behind on a dispute certifying that they are not behind on it. The
signature proved the answerer can type. It did not prove anybody was looking, and it let the one party
with an interest in the note's content be the party that wrote it -- which is the shape every
self-certification has.

So there are two keys. `report-signing-2026.pub.pem` (`ed25519:658a2ae150e0cbd5`) answers disputes;
`standing-2026.pub.pem` (`ed25519:40970108745af73b`) says who is looking. The note's `pending_by` must be
the standing key, and a note bearing the answering key's id is refused by name rather than by
verification -- the refusal says which job was done, not merely that a signature failed. `dispute.py
--pending` signs with the standing key and refuses to run with the answering key even when that key's
signature would verify; the offline verifier looks for the standing public half beside the key it was
handed (or at `--standing-key`), and if it is not there the note is not passed on the answer key's word.

The private halves are two files on the same machine: `~/.orb_report_key.pem` and
`~/.orb_standing_key.pem`. Both are published as public halves, both are covered by the same revocation
table, and neither is in the repository.

**Rehearsed on a temp ledger with the real keys.** Signing a note with the answering key was refused
before anything was written ("A note that says somebody is looking, signed by the key that answers
disputes, is the person behind the dispute certifying that they are not behind it"). The standing key
signed it: 0 problems, 5 facts of 5 in the verifier. A row then forged with the answering key's real
signature was refused by both, the message naming the answering key rather than calling the signature
invalid. And a verifier run with no standing key at all was red on that fact, with the reason given.
The repository's ledger is still zero lines.

**The nearest neighbours.** SEC auditor independence, 17 CFR 210.2-01: the Commission asks whether a
relationship "places the accountant in the position of auditing his or her own work", and will not
recognise an accountant as independent if they are not "capable of exercising objective and impartial
judgment". 28 U.S.C. §47 is the same idea with no adjectives: "No judge shall hear or determine an appeal
from the decision of a case or issue tried by him."

Both are stronger in that they disqualify the person outright; this bench cannot disqualify anybody. What
it can do is refuse the signature and print which key did it, which is a smaller thing than removing a
judge and a larger thing than a comment asking people to use different keys. And unlike both, it is
mechanical: no motion, no objection, no discretion -- a note signed by the wrong key is red the moment it
exists.

**What this still does not do.** The separation is a role in the ledger, not two people: the operator
holds both private keys, on one machine, so the standing key names a job and not an independent party. A
determined operator can sign a note saying anything. What the two keys buy is that the record can no
longer be honest-looking by accident, and that a reader can see which role spoke -- not that two
different humans checked each other. Real separation would need a second person holding the standing key,
which is a staffing decision this repository cannot make for anyone.


## Round 56 — who holds a key, written down as a chain

Round 55 gave the note about who is looking its own key, and left the obvious hole one level up: the second
key lived in the same home directory on the same machine, and nothing in the tree said who held which. A
reader comparing two ids had to take the operator's word for the one thing the operator's word is least
worth. Two keys, one custodian.

So custody is now a file with a shape, `release/custody.jsonl`, and the shape is the point:

* every line names one key, one role, one holder, the key it came from, and the day -- five fields;
* the line is signed by the key it names, over those five fields. A key that has not signed its own custody
  line has not agreed to be described;
* a role's first line starts from nothing, and every later line must name the key it took over from. A
  replacement is then visible as a replacement rather than as a second first line;
* a handover carries a **second** signature, made by the key being left behind. A role that changes hands on
  the arriving party's word alone is a claim to a role, not a transfer of one;
* one key cannot hold both roles. Round 55 said the two jobs need two keys; this says it where a reader can
  check it instead of in a comment beside the code that does it.

Three places ask the chain, and they ask it separately. `release/dispute.py --pending` refuses to sign a note
unless the standing key it is about to use is the line the chain leaves in that role, so a key somebody has
already handed on cannot keep signing. `release/dispute.py --render` writes the custody it was rendered under
into `release/dispute-state.json`, and `--check` refuses a state that describes an arrangement the chain has
since replaced. `offline_verifier/verify.py` rebuilds the chain from the file with its own code, resolves each
`key_file` against the checkout, and reports four facts: the chain is signed and unbroken, the key you were
handed for answers is the one in that role, the key beside it is the one in the other, and no key holds both.

**Why a chain and not a sentence.** A sentence about custody can be edited by the party it describes, and the
edit leaves no trace. A chain can be read from the top, and a line that names the wrong parent is refused even
though it verifies perfectly on its own -- which is exactly the failure a per-line check cannot see. The five
fields and the pipe are the same trick the dispute ledger already uses, applied one level down, to the keys
themselves.

**The rehearsal.** `orb_rehearse56.py`: the two real keys, a generated third key, a temporary chain, ten
checks. A handover signed by the leaving key and the arriving key was accepted and moved the role; after it,
the leaving key was refused ("the custody record leaves the standing role with ed25519:8f34af94823f0bf0, and
this key is ed25519:40970108745..."); the answering key was refused for the standing role; a handover the
arriving key signed alone was refused ("...on the incoming party's word alone is a claim to a role, not a
transfer of it"); an acceptance signed by the answering key was refused by name; a handover whose holder was
edited after both signatures was refused because the line no longer verified. The repository's ledger is still
zero lines.

**The nearest neighbours.** 21 CFR 11.10(g) requires "authority checks to ensure that only authorized
individuals can use the system, electronically sign a record ... or perform the operation at hand", and
11.10(j) written policies "that hold individuals accountable and responsible for actions initiated under
their electronic signatures". NIST SP 800-57 Part 1 calls the key's owner "the entity that is associated with
the public key and authorized to use the private key", and says the private key "should be under the sole
control of the entity that owns the key pair". UCC 3-201(b) is the handover rule: negotiation "requires
transfer of possession of the instrument and its indorsement by the holder" -- the taker cannot indorse for
the giver.

Each is stronger than this file in one way and weaker in another. The CFR rules are enforced by an inspector
and cover a whole system; this covers two keys in one repository and is enforced by a build. NIST describes
custody as a property of an organisation with people in it; here custody is a line of JSON with a signature,
which is thinner and also checkable by a stranger. The UCC rule has courts behind it; this has a self-test.
What this adds that none of the three does: the handover is a **recorded** event with both signatures in the
same file as the result, so a reader can see not only who holds the role but who let go of it.

**What this still does not do.** Deleting the last line rolls the role back to the key before it, and nothing
in the file objects -- an append-only claim inside a file anyone can rewrite has no memory of what was
removed; the rehearsal prints that result rather than hiding it. Both lines name the same holder, and the tools
say so in as many words: the split is between keys, not between people. And no authority reads this chain
except a build; a custodian who ignores it is stopped from signing and from nothing else.


## Round 57 - a custody line that never ends is a claim nobody has to confirm

Round 56 made custody a chain, and the chain had no end. A line written on one afternoon kept speaking for
its role forever: the day it was signed was the day somebody was at the keyboard, and every day after that was
inherited without anybody saying anything. A custody claim that never has to be repeated survives the
departure, the sale and the forgotten laptop, and it says none of that in its own words.

So every line now carries a sixth field, `until` -- the last day it speaks for its role -- and the field is
signed along with the rest:

```
role|kid|holder|from|at|until
```

* a line with no end date is refused on the day it is written, not on the day it matters;
* a line may not speak for more than **365 days** (`MAX_DAYS`), so "until 2099" is refused as an end date
  nobody will ever reach;
* when the last line for a role stops speaking, the role has **no holder**. Not the previous holder: none.
  The chain does not decay gracefully into an old claim, it decays into silence, and silence is reported as
  a refusal rather than as a pass with a stale name on it;
* `python release/standing.py --check --as-of 2027-12-10` asks the chain about a day that has not happened,
  which is also how the tests ask without waiting.

**Renewal is not handover.** A renewal is the same key saying "still me": `from` is its own id (which a
handover may never be), it is flagged `renews: true`, and it must push the end date forward past the line it
replaces. That last rule is what stops renewal from becoming a free way to add a signature to a claim that
already had one. A renewal needs no second signature, because there is nobody else to ask -- and the tools say
so rather than implying otherwise.

**Two implementations, one number.** `release/standing.py` and `offline_verifier/verify.py` each carry
`365`, each build the six-field message themselves, and each decide independently whether a role is still
speaking on the day asked about. A verifier that imported the writer's constant would agree with the writer by
construction, which is the failure this bench exists to avoid.

**Why an end date is the honest half.** A chain of signatures proves that each line was written by the key it
names. It cannot prove that the person is still there, still willing, or still the right person -- the key does
not know who is holding it. An end date does not prove that either. What it does is make the silence visible:
after that day, the tree refuses to sign as that role until somebody appears and says they are still it. The
claim stops being free to keep.

**The rehearsal.** `orb_rehearse57.py`, fifteen checks on the two real keys and a temporary copy of the chain:
the tree's chain is clean today and holds nobody on 2027-12-10; a renewal signed by the real standing key
brings the role back past its end date; a renewal that does not push the end forward is refused; a renewal
that also changes the holder is refused; a self-handover that does not call itself a renewal is still refused;
a line that would speak for 26,663 days is refused; a line with no end date is refused; the signer's gate
refuses the standing key once its line has run out; and the independent verifier, given the same ran-out chain
and `--as-of 2027-12-10`, reports the role as ran out while passing the same chain on the day it is signed for.
The repository's ledger is still zero lines.

**The nearest neighbours.** NIST SP 800-57 Part 1 Rev.5, section 5.3: "A cryptoperiod is the time span during
which a specific key is authorized for use by legitimate entities or the keys for a given system will remain
in effect", and "if a key is compromised, its cryptoperiod shall no longer be considered valid". 21 CFR
11.10(d) requires "limiting system access to authorized individuals", and 11.10(g) "authority checks to ensure
that only authorized individuals can use the system, electronically sign a record ... or perform the operation
at hand".

Both are stronger and both are weaker than this. The CFR controls are enforced by an inspector and cover a
whole validated system; here the enforcement is a build that refuses to sign, and the scope is two keys in one
repository. NIST sets cryptoperiods inside an organisation that knows its own risk appetite and can shorten a
period mid-flight; here the number is fixed at 365 in two files and changes only by editing both, which is
also the only audit trail on the change. What this has that neither states: the end date is inside the
signature, so an expired line cannot be quietly stretched by editing a JSON field -- the edit breaks the
signature, and the break is what a reader sees first.

**What this still does not do.** Deleting the last line still rolls the role back to the line before it; the
expiry rule narrows that hole (once the earlier line's own end has passed, the rollback produces silence
rather than a holder) but does not close it, and the rehearsal prints the narrowed result rather than a
promise. A renewal is one person's word about themselves, which is exactly as strong as the original line and
no stronger. And 365 is a policy, not a measurement: nobody has shown that a year is the right span for this
repository, only that a span has to exist and that the tools now disagree with anyone who removes it.

## Round 58 - the chain's length, signed by both keys

Round 57 closed one hole and named another in the same paragraph: deleting the last custody line rolls the
role back to the line above it, and every remaining line still verifies. The chain could not notice. A chain
has no memory of how long it used to be.

So the tree publishes an anchor, `release/custody-anchor.json`, and it is deliberately not one custodian's
statement about his own file:

```
anchor|answering=<count>:<head>|standing=<count>:<head>|at|until
```

* `<count>` is how many lines that role has;
* `<head>` is the sha256 of every signed message in that role, in order, each followed by a newline -- the
  whole chain, not only its last line, because a head over the last line alone would let an earlier line be
  rewritten under an unchanged head;
* **both keys sign the same bytes**. One signature is refused, and the refusal says why: an anchor signed by
  one custodian is that custodian's note to himself about his own file;
* the anchor carries its own end date under the same 365-day cap (`MAX_DAYS`), because an anchor that is
  true forever is an anchor nobody has to renew, which is exactly the hole round 57 named.

The refusals follow the shape of the hole rather than a checklist:

* the chain is **shorter** than the anchored length -- "the record you were given is shorter than the one
  that was signed for, so at least one line was taken out after it was written";
* the chain is **longer** -- lines arrived that nobody signed for, and they stay refused until somebody
  anchors them;
* the chain is the anchored **length and not the chain** -- a line was rewritten in place, and the two heads
  differ;
* the anchor is dated before the last line it covers, has run out, was edited after signing, or was signed
  twice by one key.

Each of these is a new reason for `python release/standing.py --check` and `python release/dispute.py
--check` to fail, and `offline_verifier/verify.py` recomputes the counts and the heads from the custody file
with its own copy of the rule and its own copy of `365`.

**What it changes about deleting a line.** Deletion stops being invisible. It is still possible -- no commit
in a git repository is prevented by a file -- but it is no longer a shorter chain that verifies. It is a chain
that disagrees with two signatures, and both implementations report the disagreement. The anchor is one more
file that can itself be deleted, which is why its absence is a refusal rather than a pass: "no
custody-anchor.json beside the chain".

**Anchoring is routine, not a ceremony.** `python release/standing.py --anchor --answering-key ... 
--standing-key ...` refuses to run over a chain that does not verify, refuses the same path given twice, and
writes the file only after checking its own output. Both key paths are required with no defaults, because a
default would be filled in by whichever key was at hand.

**Numbers.** The custody module's self-test is 48/48 (twelve new checks: an anchor accepted; the last line
deleted; a line rewritten in place; a line added after the anchor; one signature only; the same key twice;
the wrong key for a role; an anchor edited after signing; no end date; an anchor that ran out; a tree with no
anchor at all). The dispute module is 97/97. The independent verifier is 52/52, seven of them new. The
rehearsal is 18/18 on the two real private keys and a temporary copy of the chain.

**The nearest neighbours.** RFC 6962, section 3.5, has a log sign a structure carrying `tree_size` and
`sha256_root_hash`: "Every time a log appends new entries to the tree, the log SHOULD sign the corresponding
tree hash and tree information". The Go checksum database serves `$base/latest` as "a signed, encoded tree
description ... [which] provides the size of the tree and the hash of the tree head at that size", and the
reference requires that lookup data never be used without authenticating it "against the signed tree hash
and authenticating the signed tree hash against the client's timeline of signed tree hashes".

What this borrows is the pair -- length and head under a signature -- and the idea of a client keeping the
old heads, which here is the anchor file in the tree. What it does differently is forced by the scale: no
Merkle tree, so no inclusion or consistency proofs; the head is a hash over two lines, and a reader who wants
to check one line just reads the file. And the anchor is signed by the parties whose custody it describes,
not by an independent log operator.

That last difference is the honest weakness, so it is written here rather than left to be found: an anchor
co-signed by the two custodians is co-signed by the people with the most to gain from a chain that agrees
with itself. It raises the price of a quiet deletion from "one commit" to "one commit plus two signatures on
the same afternoon from two keys that are supposed to be in different hands". In this repository they are not
in different hands yet, which `--show` has said since round 56 (`holders_split: false`) and says again now.

**What this still does not do.** The anchor is not published outside the repository, so a reader handed a
whole tree -- chain, anchor and all -- is handed a consistent story about a chain that may have been cut
before the anchor was re-signed. Closing that needs an external witness: a log that keeps the head, a
timestamp, or another repository that records it. That is the next thing, not this round's claim.

## Round 59 - the head has to go somewhere that is not this repository

Round 58 anchored each role's chain as a length and a head, signed by both keys. It named its own limit in
the same breath: the anchor sits beside the chain, in the same repository, under the same two keys, so a
person holding both ends can cut a line and re-sign the anchor, and the result is a consistent story about a
shorter chain. An anchor that nobody outside has ever seen is a promise the promiser can keep editing.

So the tree keeps a witness log, `release/witness.jsonl`: one line each time the head is published somewhere
else, naming where. Each line is also a statement a reader can check offline:

```
orb-anchor v1 answering=<count>:<head> standing=<count>:<head> until=<date> anchor=<sha256[:32]> where=<place> at=<day>
```

* **the counts may never fall.** A later line reporting fewer lines for a role than an earlier one is refused
  outright: "a head that gets shorter is the thing the anchor exists to make visible, so it cannot be the
  thing the witness log quietly records". This is the rule that catches the re-anchoring attack, because an
  attacker who deletes a line has to publish a shorter count to be consistent;
* **one head per length.** Two different heads for the same number of lines are refused: the same length is
  the same chain;
* **the last line has to be about the anchor in the tree** -- its counts, its heads, its `until`, and the
  sha256 of the anchor file itself. Re-anchor without telling anybody and the log says so: "the head moved and
  nobody outside was told";
* **the place has to be a place.** `--where` must be `git:owner/repo` or a url; a path inside this checkout is
  refused with "a copy beside the original witnesses nothing", and a bare relative path is refused because it
  would resolve against the repository it is written from;
* **a head nobody republishes for a year stops counting** -- the same 365-day cap, for the same reason as
  round 57: a witness nobody has heard from in a year is not a witness.

`python release/witness.py --check` runs these, `--emit --where ...` appends a line and prints the text to
publish, and `offline_verifier/verify.py` recomputes the same five facts from the same files with its own
copy of the rule and its own copy of `365`.

**What this is and is not.** Publishing the line into a second repository run by the same operator makes the
head harder to change quietly; it does not make it impossible. Two repositories under one account are two
locations, not two witnesses, and the documentation says so in those words rather than letting a reader
infer a guarantee from the word "witness". What the log buys is concrete and testable: the deletion attack
that round 58 could only describe now has to produce a decreasing count, and a decreasing count is refused by
both implementations, offline, in a tree with no network.

**The rehearsal.** `orb_rehearse59.py`, fourteen checks on the two real private keys and a temporary chain,
anchor and witness log. The interesting one is the attack with the attacker's best case: a three-line chain,
the last line deleted, and the anchor re-signed with *both* real keys over the shortened chain -- at that
point `standing.py --check` passes and `chain_problems` passes, because both roles are still named and every
remaining line verifies. The witness log refuses it, and the independent verifier refuses it. Adding a
witness line for the shortened chain does not help the attacker: the count went down, and a count that goes
down is refused before anybody is asked to believe anything.

**Numbers.** `release/witness.py` 12/12; `offline_verifier/verify.py` 52 -> **58/58**; `release/dispute.py`
97 -> **100/100**; rehearsal **14/14**. The real witness line -- one line, `git:zhaoxinghua09-cell/
ai-seats-bridge`, published on 2026-12-09 -- is in `release/witness.jsonl` and is reproduced verbatim in the
bridge section that carries this round.

**The nearest neighbours.** RFC 6962, section 1: "Those who are concerned about misissue can monitor the logs,
asking them regularly for all new entries, and can thus check whether domains they are responsible for have
had certificates issued that they did not expect." The Go checksum database goes further and keeps the
memory on the client side: lookup data must not be used without authenticating the signed tree hash "against
the client's timeline of signed tree hashes".

Both put the memory outside the log's own repository -- in monitors, or in the client's stored heads. This
round puts it in a log of its own, in a second repository, because that is what a repository with two keys
and one operator can actually reach. The honest ranking: a monitor run by a stranger is stronger than a
second repository run by the same person, and both are stronger than an anchor that never left home.

**What this still does not do.** `holders_split` is still false, so the same person still signs both halves
of the anchor and writes the witness line. The outside copy is not fetched by any check -- deliberately, so
that the check works on a machine with no network -- which means a reader who never fetches it is trusting
the log's own account of where it went. And the 365-day republish rule is a policy, like every other number
in this tree: nobody has measured how often a head should be republished, only that a head nobody
republishes cannot be called watched.

## Round 60 -- the time, from somebody who is not us

Round 59 made the head travel outside this repository. It also wrote down, in this file, what that was
worth: two repositories under one account are two locations, not two witnesses, and the tree's own check
never fetched the copy it named -- so a reader who never fetched it was trusting the log's account of
itself. This round answers the part of that which can be answered without inventing a second person: the
date of the claim, certified by a clock that does not belong to us.

**What a timestamp is, and is not.** An RFC 3161 timestamp is an authority signing a structure that says
"these bytes, this digest, existed at this time". It never sees a chain, so it cannot say a word about
whether anything inside is true. What it fixes is *when the claim was made*: a head cannot be quietly
re-dated afterwards without disagreeing with a token that was issued before the rewrite. That is the one
property the whole chain of rounds kept asking for and could not get from a signature -- a signature says
who, a timestamp says when, and until now "when" was whatever the file itself said.

**The shape.** `release/stamp.py` asks a public authority for a token over the exact bytes of the last
witness line, refuses the answer if it is not evidence, and keeps the token where the tree can check it
again:

    release/stamps/<day>-<digest8>.tsr     the token, the bytes as they came back
    release/stamps/index.jsonl             one row per token: which line, which digest, which authority
    trust/tsa/pins.json                    the authorities this tree accepts, by public-key digest

The pin is the whole point of the file. A token that verifies against a key written down *after* the token
arrived proves nothing but that somebody can generate certificates; so `trust/tsa/pins.json` names the
digest of a SubjectPublicKeyInfo, the certificate that ends the chain, and the policy OID that authority
issues under. Pinning is a decision, and changing it shows up as a change to one small file.

**What the checks refuse.** Not the token's self-description -- the checks recompute the imprint from the
witness line, verify the signature over the DER of the signed attributes, walk the chain leaf to pinned
root with validity judged at the token's own time, and compare the policy. So: a token about other bytes is
refused ("a timestamp proves something about the bytes it was asked about, and it was not asked about
these"); a token signed by an unpinned key is refused ("a signature by a key nobody published before the
fact is a self-portrait"); a token from the same key under another policy is refused ("the answer came from
somebody else wearing the same name"); a token dated around another day is refused; a token edited after it
was issued is refused; and a witness line with no token at all is refused, because a line naming a place
proves *where* the head went, not that anybody outside agreed it existed on that date.

**Checked again, by different code.** `offline_verifier/verify.py` carries `stamp_facts`: the same six
questions asked from the token bytes, written a second time on purpose. It does not import `release/stamp.py`
and does not read the index's opinion of itself except to find the file. Its self-test builds a throwaway
authority, forges tokens with a real key, and proves the verifier refuses the forgeries it built: wrong
imprint, wrong key, wrong policy, wrong day, tampered signature, and a token that is not a token.

**The attack this round exists for.** Take a temporary chain, annex a witness line, get a token, then
backdate the line by one day. The witness log still parses, the counts still only rise, the head is still
one head per length, the anchor still matches -- every rule from rounds 58 and 59 passes. The token does not:
it imprints the old bytes. The rehearsal shows exactly this, and then shows the same refusal coming from the
independent verifier, which does not share a line of code with the writer.

**Numbers.** `release/stamp.py` self-test **15/15**; `release/witness.py` 12/12; `release/standing.py`
48/48; `release/dispute.py` 100 -> **105/105**; `offline_verifier/verify.py` 58 -> **65/65**; rehearsal
**17/17**. Two real tokens are in the tree, both issued on 2026-12-09 UTC by DigiCert Trusted Root G4 under
policy 2.16.840.1.114412.7.1, chaining to a pin recorded on 2026-12-10.

**The nearest neighbours.** RFC 3161 is the standard itself and needs no summary; what matters is who
normally uses it and why. Software supply chains timestamp their signatures so that a key which expires
later cannot cast doubt on a signature made earlier -- the token is the defence against "signed after the
fact". Public blockchains get the same property from a shared history, at a price nobody here is paying.
This tree borrows the cheapest version: one public authority, one token per line, verified offline against
one pinned key. The honest ranking: a token from a stranger is stronger evidence about a *date* than any
signature by the author, and weaker evidence about *authorship* -- which is what it is used for here and
nothing else.

**What this still does not do.** The authority attests existence, not authorship, not correctness, and not
that anyone read the line. It is a clock, not a witness with a memory. The pin is a public key, so it will
need re-pinning when that authority rotates -- a maintenance debt written here rather than discovered
later. `holders_split` is still false: the same person holds both keys on one machine, and no timestamp
fixes that. And the tokens are obtained by the operator, not by CI, because CI has no business holding a
request that reaches the network -- the check that runs in CI is the offline one, and it is the one that has
to be right.

## Round 61 -- an undated publication has a deadline

The last line of round 60 said what was still missing, in its own words: the tokens are obtained by the
operator, not by CI, so "the date is trustworthy" still depended on the operator remembering to ask. This
round does not pretend a workflow can ask a public clock on the author's behalf. It removes the part that
relied on memory: an undated publication now has a deadline, and missing it is something the tree checks.

**Two states that looked the same.** Inside a tree, a witness line with no token is one shape. It can mean
"the authority was unreachable that day" or it can mean "nobody bothered". The witness log cannot tell them
apart, the stamp index cannot, and CI -- which never touches the network -- certainly cannot. Everything in
this round exists to make those two states distinguishable from inside the tree.

**The shape.** One new file, written by the asking side rather than by the checking side:

    release/stamps/attempts.jsonl     one row per ask: which line, which day, what came back, why

And one new number in `release/stamp.py`:

    MAX_WAIT_DAYS = 2                 how long a published line may sit undated

`emit()` now writes an attempt row on every path, including the paths that raise: a refused token, an
unreachable authority, a token whose clock disagrees with the line. A failed ask is recorded before the
exception reaches the operator, which is the only ordering that survives an operator who is in a hurry.

**What the check now refuses.** Three states, not two. A line with a token is checked as in round 60. A
line with no token is tolerated only while it is young *and* somebody wrote down that they asked -- and it
is named in the output while it waits ("inside its 2-day grace"), not silently passed. Past the deadline it
is refused: "a publication that stays undated stops being a publication and becomes a claim about intent".
A line with no token and no attempt behind it is refused outright ("an undated publication with no attempt
behind it is a day the tree cannot account for"). And an attempt dated days before the line it is for is
refused, because a clock cannot be asked about a line before the line exists. And an attempt row that says
`issued` while no token is filed under it is refused: a claim of success with nothing to show is worse than
an honest failure, and this was the one gap the rehearsal found in the first draft of the rule.

**Checked again, by different code.** `offline_verifier/verify.py` gains `STAMP_ATTEMPTS` and
`STAMP_WAIT_DAYS` and two more facts: whether the tree keeps a record of asking at all, and whether any
undated line is inside its grace. The second implementation does the arithmetic itself -- it does not
import `release/stamp.py` and does not read that module's opinion of its own deadline. Its self-test gains
three fixtures: waiting-inside-grace (passes, and says so), never-asked (refused), expired (refused).

**In CI, one named step, and it does not ask.** A new step, "the dates in the witness log, re-checked
offline and not re-asked", runs `stamp.py --selftest` and `stamp.py --check`. The check reads token bytes
and the attempt log; it opens no socket. The exit test counts it among the repository's portable commands
(70 of 70) and continues to refuse any CI step that fetches: the one thing CI is not allowed to do here is
become the operator that keeps the promise for us.

**One thing backfilled, and it says so.** The attempt log starts mid-story. The two rows in it were written
on 2026-12-10 from the tokens' own `gen_time`, and each row carries `backfilled_on: 2026-12-10` -- a
reader is entitled to know that these two rows are a reconstruction, not a recording. Rows written from
here on are written when the ask happens, and carry no such field.

**Numbers.** `release/stamp.py` 15 -> **23/23**; `release/dispute.py` 105 -> **110/110**;
`offline_verifier/verify.py` 65 -> **71/71**; `exit/exit_test.py` **70 of 70** CI commands portable;
`converge.py --check` 18 steps green; rehearsal **19/19**.

**The nearest neighbours.** The idea of a bounded obligation is older and better stated than anything here.
RFC 6962 (Certificate Transparency) defines it for logs: the log's signed answer "is the log's promise to
incorporate the certificate in the Merkle Tree within a fixed amount of time known as the Maximum Merge
Delay (MMD)", and section 7.3 names the failure as a species of misbehaviour -- a log "can misbehave in two
ways: (1) by failing to incorporate a certificate with an SCT in the Merkle Tree within the MMD". That is
the shape this round copies: a promise with a deadline, where missing it is a defined fault rather than a
matter of interpretation.

The supply-chain tools take the stricter and simpler road. TestifySec's CI/lock rejects an untimestamped
collection with "untimestamped evidence cannot satisfy a time constraint (fail-closed)", and its `maxAge`
constraint rejects a timestamp older than a duration at verification time. OpenAdapt's receipt tooling
refuses `--no-timestamp` outright under its own baseline. And the failure mode when a timestamp is present
but not *used* is a real CVE: in sigstore-go up to 1.2.0, a bundle's signing timestamp was not compared
against the validity window of the key that signed it, so held expired key material produced bundles that
verified -- fixed in 1.2.1.

**Where this goes past them, and how far.** All three refuse at verification time and stop there: an
untimestamped artifact is simply not accepted, which is correct and which also means the state "we could not
reach a clock today" is never represented. Here it is represented, bounded, and visible -- a third state
between "dated" and "rejected", with a deadline that a check can miss. That is a smaller guarantee than
fail-closed in one direction, and a larger one in another: fail-closed cannot tell an outage from an
omission either. Two honest limits. The deadline is a policy, not a measurement -- 2 days is chosen, not
derived. And the attempt log is unsigned: whoever writes the tree can insert a plausible attempt row
retroactively, so this raises the cost of an omission and does not make it impossible. What it does make
impossible is the quiet version: the tree can no longer carry an undated line that nobody tried to date and
call it published.

**What this still does not do.** CI proves the *dates* are consistent offline; nothing here proves an ask
reached an authority at the moment the log says. `holders_split` is still false. And the rule that a
provider exits on time matters as much as the rule that dates exist -- the two are separate promises, and
only the second one is checked by a stranger today.

## Round 62 -- the sentence has to be a calculation

Round 61 ended by naming its own gap: the deadline existed, but only inside the tools. A reader who wanted to
know whether anything here had been dated late had to run our code and believe its output. That is the same
shape of trust the last five rounds kept chipping at, only one level up -- this time the claim was not a
count or a signature but a sentence: "nothing was dated late".

**The claim, in the smallest form that survives a stranger.** Four numbers and a digest:

    orb-wait v1 lines=2 dated=2 open=0 worst=0 b1b2c9110a2e

`lines` is how many witness lines the tree publishes, `dated` how many carry a date, `open` how many are
still waiting, `worst` the largest number of days between the day a line claims and the day a clock answered
for it. The digest is taken over one canonical line per witness line -- its day, its line digest, the day it
was dated, the token's own `gen_time`, and the wait in days. Every input is either in `release/witness.jsonl`,
in `release/stamps/index.jsonl`, or in `release/stamps/attempts.jsonl`; nothing else is consulted, and the
digest cannot be produced by a tree with a different history.

**What the account refuses.** A line dated more than two days after the day it claims ("a date obtained that
late is a date about a later story"); a line still undated after two days; a line dated more than two days
*before* the day it claims -- that last tolerance exists because a timestamp is taken in UTC and a witness
line is dated in local time, so a token can legitimately carry the previous calendar date, and the same two
days is the tolerance round 60 already uses for tokens. And a credential whose numbers or digest this tree
does not reproduce is refused, which is the whole point: the credential is a test, not a title.

**Two implementations, one sentence.** `offline_verifier/verify.py` gains `wait_facts`: it computes the same
four numbers and the same digest by its own route and prints the credential it derived. The independent
verifier does not import `release/wait.py`, does not read that module's helpers, and does not take the
credential from the tree -- it rebuilds it and shows the result, so a reader comparing the two strings is
comparing two calculations rather than one calculation and one quotation.

**In CI.** A second named read-only step runs `release/wait.py --selftest` and `--check`. It reads three
files; it opens no socket; it cannot make the claim true, only false. `exit/exit_test.py` counts it among the
repository's portable commands (71 of 71) and still refuses any step that fetches.

**The rehearsal.** The new rehearsal (`waits`) drives a temporary tree through the four states that matter:
dated on the day, dated three days late, still open and young, still open and stale. It also checks the
digest's sensitivity -- moving one line's dated day by one changes the credential, and every other field with
it -- and checks that a credential from a different tree is refused even when its four numbers happen to be
right.

**Numbers.** `release/wait.py` self-test **15/15**; `release/dispute.py` 110 -> **115/115**;
`offline_verifier/verify.py` 71 -> **75/75**; `exit/exit_test.py` **71 of 71** CI commands portable;
`converge.py --check` 18 steps green; rehearsal **21/21**. The tree's own credential is
`orb-wait v1 lines=2 dated=2 open=0 worst=0 b1b2c9110a2e`, reproduced by both implementations.

**The nearest neighbours.** The principle -- a published number that anyone can recompute, rather than a
score to be believed -- is the auditor's half of Certificate Transparency. RFC 6962 puts it plainly: Merkle
trees "avoid the need to blindly trust logs", and clients "can instead request the proof from a trusted
auditor (since anyone can compute the audit proofs from the log)". *Anyone can compute* is the standard this
round is measured against.

The contrast is a published score. OpenSSF Scorecard runs 18 checks and reports 0-10 per check plus "an
aggregate score, which is a weight-based average of the individual checks weighted by risk". That aggregate is
a number you receive; you can re-run the tool, but you cannot recompute the badge from the repository alone,
and the weights are the project's own choice. Its own commentary concedes the risk: "the aggregate can hide a
critical weakness". A score is easier to read than a credential and much easier to argue with.

**Where this goes past them, and how far.** CT's audit proofs are stronger than anything here -- they are
cryptographic and they bind a specific certificate to a specific tree. Ours binds a *sentence about lateness*
to three small files, and the binding is a hash, not a proof: a reader who recomputes gets equality or
inequality, and equality tells them our arithmetic agrees with itself, not that our record of "when we asked"
was written honestly. That record is unsigned (round 61 says so in the same words). What the credential does
buy is cheap refusal: a tree that backdates a line, or drops a token, or keeps a line open past the deadline,
cannot print the same string, and any reader with ten lines of Python can see that without trusting us.

**What this still does not do.** The digest covers the account, not the honesty of the account's inputs. A
line that was dated late and then had its attempt row moved would still print a small `worst`; the token's
`gen_time` is in the digest precisely so that moving the attempt row alone is not enough, but a forger who
moves both is not caught by this file. That is why the credential is not the last word and `verify.py` reads
the tokens themselves. And none of this needs registering anywhere: a credential nobody fetches proves
nothing to anybody, which is the oldest limitation in this repository and still true.

## Round 63 -- the counter could not read its own house style

Round 62 closed by naming a fault in the instrument rather than in a round: round 53 wrote
`feat(dispute): round 53 - ...`, the round number sat after a colon, and `ROUND` was anchored at the start of
the line, so eighty commits were counted behind round 52's census. Round 52's excuse said the fix was to widen
the anchor, and that it would renumber every round after 52. This is that round.

**One strip, then anchor again.** The instrument now removes the one prefix a public convention defines --
`type(scope)!: ` -- and looks for the round number at the start of what follows. Not a search anywhere in the
subject: round 35 is the standing proof of why not (`validity: ... (v2.3, round 35)` once swallowed every
census after it). The prefix list is the conventional one, and it is deliberately short.

**What the recount found.** Twenty-eight closed rounds became **thirty-eight**. Rounds 48 and 51 to 61 were
always in the log, each with its own commits, censuses and renders; they had simply been invisible, folded into
the round before them. Being visible is not free: the gates ran on them for the first time, and two rounds
failed.

Round 56 has **four commits behind its census** -- the manifest, the dataset, the self-diagnosis and the outward
surface, re-rendered after v204. Round 60 froze the census **twice**, v209 and then v210, because a `fix(exit)`
had to land after the first census declared asn1crypto. Both are now written down in the tables that own those
gates, each with its reason, and both say the same two things: the act was real, and the gate could not see the
round while it happened. A gate that cannot be computed is not a gate that was passed.

**An excuse for a problem that no longer exists is a second, quieter lie.** Round 52's entry is gone, and the
code says why it was retired rather than deleted quietly: the count is now right, round 52 has nothing behind
its census, and keeping an excuse there would have made the table a list of things we once believed.

**The instrument was flattering itself by 4.3 points.** Widening the anchor exposed a second bias, in the same
function. `VERBS` mapped `bind`, `rebind`, `render`, `re-render`, `freeze` and `census`; it did not map
`re-sign`, though `BIND` (the keyword fallback) does. The fallback is only consulted when the subject does *not*
begin with a round number, which it always does, so **every re-sign in the history counted as work**. Overhead
moves from **41.9% to 46.1%** on the same commits with the same round boundaries: 251 work and 48 bind,
against 264 and 31 before. Only one direction was ever possible -- the measurement understated the thing it
exists to measure.

**And the tail got bigger, not smaller.** Sixty-one overhead commits came after the last work commit in their
round, against forty-three when the instrument could see twenty-eight rounds. Nine rounds' worth of ordering has
been sitting in the log unmeasured; discovering it does not add a single commit.

**What did not change, and should not.** Rounds 38 to 47 and rounds 49 and 50 named no round anywhere in their
subjects -- not before a colon, not after one. No parser can recover a number that is not in the log, so the
span stays, now with a sentence saying what round 63 could and could not see. The commit total is 466, five more than the 461 the instrument read before -- and those five are round 62's
own commits, which entered the count when round 63's first commit closed it. Not one commit was added;
round 62 simply stopped being the open round.

**Numbers.** `release/loop.py` self-test **37/37** (adds: a prefix plus a number starts that round; a prefix
without a number invents none; a number inside a scope is not a start; the mid-subject parenthesis is still not
one; the kind is read after the prefix; and the two excuses sit in the tables their gates consult);
rehearsal **13/13**; rounds **38**, commits **466**, overhead **46.1%**, tail **61**; `converge.py --check` 18
steps green.

**The nearest neighbours.** Conventional Commits 1.0.0 is the grammar this round had to read: "Commits MUST be
prefixed with a type, which consists of a noun, `feat`, `fix`, etc., followed by the OPTIONAL scope, OPTIONAL
`!`, and REQUIRED terminal colon and space", and rule 15 adds that implementors "MUST NOT" treat the units as
case-sensitive. commitlint and semantic-release consume exactly that prefix -- one to reject a malformed
subject, the other to derive a version number -- and both stop at the colon, because after it the text is
`description`, free-form and human.

That is the whole finding, and it is not a criticism of them. A tool that reads a public grammar reads what the
grammar promises; our round number was never in the promise. It was in the free-form part, where any reader is
entitled to put anything, and the instrument had been treating the free-form part as if it started at column
zero. The convention is right; the reader was wrong.

**Where this goes past them, and only that far.** A private convention on top of a public one is exactly the
kind of thing that rots silently: the writes stay valid, the reading drifts, and nothing errors. What this
round buys is that the drift is now visible in a number -- 28 became 37, 41.9% became 46.2% -- and that the
two rounds the recount indicted are named. What it does not buy is a guarantee about the next subject: a commit
whose subject lies is still counted wrong, and the tool says so in its own header. The spec-sanctioned place
for a number like this is a footer (`Round: 53`, the `git interpret-trailers` slot), and the log has 461
subjects that are not going to be rewritten; so the honest arrangement is to read the free-form part carefully
and to say, every time, that a reading of prose is a weak instrument.

**What this still does not do.** It does not number the ten rounds that never named themselves, and it does not
make `publish/release-loop.json` any more than a reading of commit subjects. It also does not decide whether
round 56's four trailing renders were avoidable -- the table says they happened and that the gate could not see
them, which is all a table can honestly say about a round that is already closed.

## Round 64 -- the round boundary stops being read out of prose

Round 63 made the reading of a subject more forgiving and the number moved: 28 closed rounds became 38. That
is what a weak instrument looks like when it is repaired -- it is still an instrument that reads a sentence.
The commit subject is free text. Nothing in git promises that a round number will be there, nothing stops a
subject from containing the words "round 12" for another reason, and nothing makes two readers agree on where
the number ends. For sixty-three rounds the loop's boundary was a regular expression over that text, and the
file admitted it in its own header without doing anything about it.

**A round now has a place of its own.** Commits carry `Round: N` in the trailer block -- the slot
`git-interpret-trailers` defines, at the end of the message, tokens separated from their values by a colon,
one per line. The measurement reads it through git rather than through a regular expression of ours:

```
git log --pretty=%H<US>%ct<US>%s<US>%(trailers:key=Round,valueonly,separator=%x1F)%x1e
```

`git-log(1)` documents that option as displaying "the trailers of the body as interpreted by
git-interpret-trailers", that `key=<key>` matches case-insensitively with the trailing colon optional, and
that specifying a key turns on `only` -- so the field cannot contain a trailer that was not asked for. That
last property is the whole point: the instrument no longer decides what a round number looks like, git does,
and it does it the same way for every reader.

**Three ways it can go wrong, and all three are refusals.** A commit can carry two `Round` trailers that
disagree: git joins them with the value separator, the instrument reads both, and refuses the commit by name
rather than averaging them. A trailer can fail to be a number: refused by name, not skipped. A subject can
contradict the trailer it carries: the trailer wins and the contradiction is written into the reading, because
two places said different things and no reading of either can tell which one is right. A commit with neither
is not guessed at; inside a round it is counted into that round and marked unnumbered, before any round it is
left out entirely.

**The number this produces, and what it admits.** The measurement publishes `attribution`, the count of
closed-round commits by where their round came from:

| source | commits |
|---|---|
| `by_footer` | 0 |
| `by_subject` | 352 |
| `unnumbered` | 118 |
| disagreements | 0 |

That `0` is not a boast, it is the starting line. The trailer exists from this round's own commits onward, so
`by_footer` can only grow, and it will never reach the whole history without rewriting it -- which this project
does not do. The 118 is new information: 118 of the 470 closed-round commits name no round anywhere, and were
counted only by their position in the log between two numbered commits. Nothing printed that number before
this round. A reader can now see exactly how much of the count rests on prose, and how much rests on a field
git parses.

**Two defects found after the self-tests were green, both this round's subject one level down.** The fixtures
wrote `Round: 63`; `valueonly` hands back `64`, with the key stripped, so the reader found no key, fell back
to the subject for every commit in the history, and the self-tests passed because they had been written in a
shape git never emits. That is now a case in the shape git actually produces. And the first version of
`attribution` counted only commits that named their round, printing 352 + 0 + 0 beside a commit count of 470 --
an attribution that does not sum is worse than none, because it looks like a decomposition.
`attribution_problems()` refuses it by name and `check()` calls it. Along the way the log read itself by lines,
so a footer value containing a newline split one commit into two rows and lost its number; records are now
terminated with `%x1e` and regrouped by field.

**What this still does not do.** It does not rewrite the 470 closed-round commits, so `by_subject` stays 352.
It does not make a subject that lies countable. And `by_footer` is 0 in this file because the file is measured
over closed rounds only -- the round in which the trailer arrived is by definition still moving, so the first
commit carrying a trailer is exactly the one that cannot be in the table it made.

## Round 65 -- the count of unnamed commits gets the commits

Round 64 ended on `unnumbered 118`, and that was a total, not a reading. A reader can check a list line by line
against the log it came from; the only way to check a count is to trust it, which is the thing sixty-four
rounds have been spent refusing to do. So the number now arrives with the commits behind it:

```
"unnumbered_list": [
  {"round": 15, "sha": "a59adaf83ac8", "subject": "record: issue #31"},
  {"round": 16, "sha": "296e116d1f5e", "subject": "bench: report template and auto-record script"},
  ... 118 entries
]
```

Every commit counted into a closed round that names no round anywhere, with the round it fell into, its sha,
and what its subject says. Sorted by round and then sha, because two honest renderings of the same log have to
produce the same file -- an order that depended on iteration would turn agreement into noise, and a diff
between two readers would stop meaning anything.

**What is refused, and why each refusal is a different failure.** A count with no list, or a list whose length
is not the count: one of the two is wrong and the file does not say which, so neither is published. An entry
that does not name a round, a commit and a subject: an entry that cannot be looked up is not evidence. A list
in some other order: the file would not be reproducible. And `check()` compares the list to the log line by
line, so a file that keeps the total and drops one commit is caught by the line that is missing -- the
self-test proves exactly that, by deleting the last entry and leaving the count alone.

**The number moved because the round before it closed.** The trailer arrived in round 64, so round 64 could not
be in the table it made; this round closes it and the attribution now reads:

| source | commits |
|---|---|
| `by_footer` | 5 |
| `by_subject` | 352 |
| `unnumbered` | 118 |
| disagreements | 0 |

That is 475 commits over 40 closed rounds, and `by_footer` is the first non-zero it has ever been. It will
never be large: it counts only the rounds that were written after the trailer existed, and nothing in this
project rewrites the 475 commits that came before. What a reader gets is not a bigger number but a checkable
one -- 5 commits that can be verified without reading a single sentence, 352 that need the sentence, 118 that
have no sentence to read at all, and now a list for those 118.

**What this still does not do.** It does not give the 118 their rounds back: a commit that named no round is
still counted by position, and the list makes that visible rather than fixing it. It does not shorten
`by_subject`. And the list is a reading of subjects it does not own -- a subject that lies about its work is
still listed with the lie in it, which is the honest way to list it.

### Round 65, note added after the census: the first outside line

At 20:44 UTC on 2026-12-09, while this round's census v215 was already frozen and the push was still
finishing, the record bot appended a line to `REPORTS.md` on behalf of an account called `zambodotdev`:

```
- 2026-12-09 - issue #32 by zambodotdev: Outside run record: uibc conformance corpus 0.5.8, strict 58/58,
  at bench commit 90ee9938
```

Two things about it are worth stating apart from each other. It is the first line in that file written by an
account that does not work on this repository, and it points at a commit of this repository rather than
describing the work in prose -- which is why it was possible to check that `90ee9938` is round 64's head.

And it does not close the gap this project has carried since round 39: nobody outside has recomputed
`orb-read` or `orb-wait`. The record is about a different instrument, the conformance corpus, and a reader who
wanted to check the loop's numbers still has only this tree's own scripts.

The consequence for the loop was mechanical: `REPORTS.md` changed after the census, so `publish_parity.py`
correctly went red in CI with `changed: 1`, on a file no commit in this round had touched. Reverting the line
was not an option -- deleting an outside record to make a check green is the opposite of what the check is
for -- so the census was taken again in the same round (v216) and round 65 joins round 60 in the table of
rounds that froze twice, with the reason rather than the excuse.

### Round 65, note added after the second census: the checker learns one file grows

A second line arrived the same way, for issue #33, at 20:47 UTC -- twenty seconds after the round's second
freeze. Freezing a third time would have been a round chasing a bot, so the question moved from the census to
the checker, where it belonged.

`REPORTS.md` is written by the record workflow whenever somebody outside opens an issue. Its bytes therefore
cannot be compared with a frozen copy and stay equal for long. It now leaves the byte comparison and enters a
narrower rule that the file actually obeys: it may grow, by appending, and it may not be rewritten or cut.
`publish_parity.py` reads the frozen copy out of the inventory's commit and compares it with the tree:

```
REPORTS.md only grew since the freeze: yes (1 line(s) appended after it)
```

A rewritten line is refused by number, a cut is refused as a removal, and a checkout that cannot see the
frozen commit says so instead of passing. Three self-checks cover the three outcomes; parity's own run is
46/46.

What it costs: an edit to `REPORTS.md` that only appends -- deleting one of our own lines and writing two
others, say -- is no longer caught by bytes. What it buys: an outside person opening an issue can no longer
turn this repository's CI red, and the freeze stops being something a stranger's schedule can move.

## Round 66 -- the commit that named no round gets a second reader

Round 65 ended with a list of 118 commits that name no round anywhere, and was honest about what that was
worth: a list of commits that cannot be placed is the same question written 118 times. This round asks the
other record in the tree -- the census ledger -- where each of them landed.

The derivation is arithmetic, not prose. `git rev-list <census commit>` answers whether a census contains a
commit, so for every unnumbered commit the instrument finds the first census that contains it, and the note
on that ledger line says which round was over. The answer is accepted only where the census before it is at
most one round away; past the last named census it says `open end`; where the ledger skips several rounds it
says how many rounds wide the gap is and refuses to pick one. Ancestry also replaced order here: an earlier
draft read "the first census after this line" off a date-ordered log and attributed forty-odd round-37
commits to round 41, because a commit whose date is older than its parent's sits in the wrong place in that
order. Ancestry cannot be skewed by a clock.

What it found is the point of the round. Of the 120, 107 are bracketed and 13 are not. Of the 107, 16 land in
the round they were counted into, and 91 do not -- 68 of those in round 37 alone, which is the span that
swallowed rounds 38 to 47 because those ten never named themselves in a commit subject. So round 64's number
was not wrong about how many unnumbered commits there were; the attribution was wrong about where they were,
and it was wrong in one direction: the count carried ten rounds of history inside one round's envelope.

`publish/release-loop.json` now carries `boundary_drift`, one row per disagreeing commit with both rounds and
the interval between them, sorted by round then sha. `check()` refuses a file with no drift list, a drifted
commit the file does not name, a named commit that no longer drifts, and a list in another order. The
instrument does not choose between the two readings, and that is deliberate: "the round a commit's date put
it in" and "the round it was frozen into" are both true of the same commit, and a reader who wants one of
them can count from the rows.

loop.py self-test 53 -> 60/60. The four new fixture cases run on a temporary repository with a ledger that
names its rounds, so the derivation is proven on ancestry rather than on a hand-written log.

## Round 67 -- the row has to be re-runnable, not just well-formed

Round 66 published 91 commits whose two derivations disagree and 13 it could not place, and left the
reader with a problem: to check one row, you had to trust a regular expression you could not see and a
sort order you could not repeat. A row that only the instrument can reproduce is a claim with a shape.

So the step from a ledger note to a round is now two published cases. A note is read as the round it
opens with; failing that, as the only round it names anywhere; a note that names two rounds and opens with
neither is not a mark at all, and `census_note_problems` prints it by version number so the interval it
would have narrowed is visibly wider instead of quietly right. How many lines each rule read is printed
and not written: 141 ledger lines, 52 marks (41 from the opening clause, 11 as the only round named), 89
lines that name no round, and no line that names two without opening with one. It is printed because the
first attempt published it and the census that carried the file then wrote one more ledger line, so the
same reading disagreed with the ledger one commit later -- 141 against 142 with nothing changed in the
history. A count that the act of freezing moves is a count that can never agree with the tree that carries
it, which is round 29's lesson arriving at this instrument three rounds after it was learned.

Every derived row now carries the two censuses it came from -- version, round and the frozen commit --
which makes each one two commands:

```
git merge-base --is-ancestor <commit> <census before>   # expect: not an ancestor
git merge-base --is-ancestor <commit> <census after>    # expect: an ancestor
```

`loop.py --explain <sha>` prints exactly that pair for one commit, with the ledger line to grep. The 13
commits that could not be placed are no longer a number either: `unanchored_list` names each with the
interval it fell in and why, so "the ledger is thirteen rounds wide here" can be argued with.

`check()` now refuses a drift or unanchored table that differs in either direction, a row with no reason,
a drift row missing its interval, and a file that publishes the ledger counts at all. 91 rows, 13
refusals, 52 marks, 89 unread lines: all of it recomputable from two files and two git commands, and the
counts a reader cannot check against the tree are the ones the tree does not claim.

## Round 68: the derivation on a page nobody has to install

Round 67 made one commit explainable: `loop.py --explain <sha>` prints the two censuses a commit sits
between and the two `git merge-base --is-ancestor` commands that redo the bracketing. It answers the
question completely, and only for someone who has the repository and a python. The reader looking at a
`boundary_drift` row in a browser still had nothing. A derivation that requires the instrument to be
installed is available to the people who wrote the instrument.

`release/explain.py` renders `publish/explain.md`, and the page is the whole derivation in one file:

- the rule, in the same two readings the instrument uses, so a reader can disagree with the rule rather
  than with a number;
- the two commands and the one `grep` that redo any single row;
- one line per commit for every commit in the log that names no round -- 120 of them at this census --
  carrying the round it is placed in, the census before it, the census after it, and the reason: 107
  placed, 13 refused with the interval they fell in.

Searching the page for twelve characters is the whole interface. Nothing on it needs this repository to
be opened, and nothing on it needs python.

**What the page is not.** It is written by the same code that derives the rows in
`publish/release-loop.json`, so a wrong rule is wrong here in the same words. It is a readable copy of a
measurement, not a second measurement; the second measurement is `release/recompute.py`, and no one
outside has run either. The page says this about itself, on the page, because a reader who finds a
mistake should know in advance whether they are reading a claim or a check.

**The step, not the script.** A script that renders a page and is not in the plan goes stale behind a
green plan -- round 24 paid for that twice. So `explain` is a step: it runs after the loop reading, which
it depends on for nothing but agrees with by construction, and before the manifest, which records its
bytes. The plan is now 19 steps, 16 of them with a writer. `--check` refuses a page the log has outgrown,
and a missing page is refused by name rather than read as "nothing to say".

## Round 69: the refusals stop being a count

Round 68 put 120 unnumbered commits on one page: 107 placed, 13 refused. A refusal that says only "not
placed" is a number with a shrug -- the reader learns that something is missing but not what, and has no
way to tell a gap in the record from a bug in the rule. This round each of the thirteen gets a sentence
saying which ledger line would place it.

The thirteen split two ways. Two sit before the first census whose note names a round at all: nothing
brackets them on the left, so the page says so, and says that the earliest named census (v131, round 17)
does contain them without being able to say whether they were made inside that round or before it began.
Eleven sit in one wide span where the ledger names no round between v136 (round 18) and v172 (round 31):
`_missing()` writes out the span and the two censuses that bound it.

**What the sentence does not promise.** The first draft said "one sentence closing round 19 would place
it as round 19". That is true of the table and false of the derivation: a census closes a round and
contains the commits made up to its own commit, so a note that merely names a round in the gap places
nothing. The sentence now says what actually has to exist -- a census taken inside the span, containing
the commit, closing the round the commit was made in -- and a self-test asserts that the promise is not
made. This is the third time in two rounds that the interesting work was deleting an over-claim from a
sentence rather than adding a feature to it.

**The page, and where a reader finds it.** `publish/explain.md` grew from 28,166 to 32,890 characters and
`release/explain.py` from 7 to 15 self-tests. The README now points at the page in its first screen,
directly under "Start here", with the same caveat the page carries about itself: same code as the
derivation, so a wrong rule is wrong there in the same words.

## Round 70: a refusal gets a door of its own

Round 69 made each of the thirteen refusals name the sentence that is missing. That gave a reader
something to read and nothing to do with it. A dispute could quote a row of the page; a refusal is not a
row of the page in the same sense -- it is the page saying it has nothing to put there. So the intake now
takes a second draft shape, four lines, judged against the page rather than against the repository:

    who: <name>
    refusal: <8-12 hex>
    recomputed: <round number>
    ran: <the ancestry command that was actually run>

The fourth line must name `git merge-base --is-ancestor`, one of the two commands the page prints under
every row, because a claim about a round is a claim about which census contains a commit and there is no
way to make it except by asking git. `--template-refusal` prints the four lines so nobody has to remember
them, the way `--template` already did for a reading.

**What the door refuses, and why each one is worth a sentence.** Seven drafts are turned away and each
gets its own reason. Naming the round that closed *before* the commit, and naming the round that closed
*after* it: both are the two mistakes a person makes by reasoning about rounds with the table in front of
them and the rule behind them, so the refusal says which census is which. A round outside the interval the
page gives is a different complaint and says so. A commit the page places is disputed by recomputing the
reading, not here. A commit at the open end has no round to claim yet. `recomputed: none` is agreement
written as a complaint. A draft carrying both a `credential:` line and a `refusal:` line is two objects in
one envelope. And a sha the page does not carry is not a refusal of anything -- this door disputes a
refusal, and the page has to be making one.

**It reads the page and cannot compute.** The intake has no git and no log; it parses the table out of
`publish/explain.md` and checks the draft against it. That is deliberate and it is also the door's honest
limit, which is the same limit the page already prints about itself: the table is one copy of the
derivation, so the door inherits its errors. What the door adds is not a second measurement but a second
reader -- the filer finds out that they have mis-said the round before somebody has to answer them.

**No new state.** A refusal complaint files as `credential: refusal <sha12>`, which puts it in its own
group in the ledger, and the one-open-complaint-per-credential rule already turns a second complaint into
a rehearing. Three rounds of dispute machinery were reused without being touched, which is the reason the
prefix was chosen over a `kind`-based branch.

Self-tests 33 -> 50, `release/dispute-intake.py` 35,457 characters, and the page now 35,025 characters
with 133 rows, 120 placed and 13 refused.

**The fourteenth refusal lasted one census.** While the round was being written the page carried 133 rows
with 14 refused, the extra one being the owner's #45, which sat after v225 with nothing behind it. This
round's own census is what placed it: v225 (round 69) and v226 (round 70) bracket it, so it became a row
with two censuses around it and a round to sit in. Nothing was edited to make that happen -- the door and
the page both simply stopped saying something that had stopped being true. It is also the cleanest
demonstration the round could have asked for of what a refusal actually is: a statement about where the
record ends, which a census extends.

**And the reading had to be re-taken, for the fourth round running.** The plan refused at the loop step:
the file said 518 commits, the log had 530. The owner's #45 landed on origin after the last census, and the
twelve commits behind it -- the merge and the nine numbered ones it carried -- sit inside round 69's
interval, which the stored reading predated. Rendering the reading again moved closed rounds from 44 to 45
and the page from 129 rows to 132. That is the same failure the round-69 CI red was: a reading that was
true when it was written and stopped being true when the history under it moved. It is now caught locally by
`converge.py --check` before the push instead of by CI after it, which is the only thing that has changed
about it.

## Round 71: the answer to a refusal has to quote the row it answered

Last round opened a door that takes a refusal complaint. This round asks what the answer to one is worth.
An answer to a reading could always be checked because the reading is a credential the answer names; a
refusal had nothing of the kind, so an answer could say "we looked at it, it is fine" and the reader had
no way to tell which row was looked at, or whether it said what the answer claims.

So the answer carries the row. `quoted_row` is the page's line, copied byte for byte, and
`quoted_row_sha256` is its digest under the same sixteen-hex rule the rest of the record uses. The signed
message grows a seventh field for it -- `claim_sha256|why_sha256|more|weighed|led_to|answered_on|
quoted_row_sha256` -- and it is always present, empty for an answer that quotes nothing, so there is one
shape and not two. Widening a signed shape is normally the expensive kind of change; here it cost nothing,
because `release/disputes.jsonl` is still zero bytes. No answer has ever been signed, so no signature was
invalidated by a rule written to check one.

**What is refused, and why each is a different dishonesty.** An answer with no quote is an answer to a
page the reader cannot see. A quote whose digest is not over its own bytes is an answer edited after it
was signed -- the same failure round 48 closed for `why`, arriving through a new field. A line that is not
a refusal row at all (`not placed`, a leading twelve-hex cell) is a row from somewhere else. A row about a
different commit is an answer to a different complaint. And a row no committed version of the page has
ever carried is a row written this morning to answer with.

**The one that needed thinking about.** `_page_lines_across_history()` reads every commit that touched
`publish/explain.md` and collects the lines, rather than reading the file as it is now. The reason is
last round's own lesson: a refusal stops being true the moment a census brackets the commit, and an answer
written before that is still the answer to the row it quoted. Checking against the current page would
refuse the honest case and accept a row invented today. Measured on this repository: 218 distinct row
lines across the page's history in 2.0 seconds, the row for `690ef959ec4c` present, an invented row absent.

Self-tests 115 -> 126, `release/dispute.py` 92,671 characters, and the ledger still empty -- which is the
honest state of a door nobody has walked through, and the reason all of this is UNVERIFIED.

## Round 72: the answer can be judged without the tree

Round 71 made an answer quote the row it answered. The check, though, lived in `release/dispute.py` and
read the page: the digest, the row and the seven fields all came out of the repository. A reader who
receives one answer, one public key and nothing else — the reader this whole line of work is for — still
could not tell a real answer from a well-formatted one.

`offline_verifier/verify.py` grows a third mode: `--answer <file> --key <pub>`. It opens the answer file,
the quoted bytes inside it, and the key. No repository, no git, no page. It returns ten facts:

- the file parses as json;
- it quotes a row;
- the quoted bytes hash to the `quoted_row_sha256` it carries;
- the quoted line has the shape of a refusing row: a leading eight-to-twelve-hex cell and `not placed`;
- the row is about the commit the credential names (`refusal <sha12>`);
- the seven-field message rebuilt inside this file covers seven fields;
- the answer names the key it was given;
- it names the seven fields it is signed over;
- the signature holds over that message;
- the key was not revoked on the day it signed, from `revocations.json` beside the key.

`row_digest(line)` — sha256 of the trimmed bytes, first sixteen hex — is written again in this file rather
than imported from `release/dispute.py`. That is on purpose and it has a price: the two implementations
must be kept in step by hand. This round the field order was copied, not assumed, because a silently
diverging pair would make the "second implementation" claim false while both files still looked right.

What this mode cannot do is say the row was ever on the page. That is a question about history, and this
is the mode for readers who do not have the history. It says so in its own docstring rather than letting
a green run imply more than it checked.

Self-tests 75 -> 84. The nine new cases build a refusal row and a key here, sign the answer, then refuse
it one way at a time: a digest not over the bytes, no digest, a signature that does not hold, a quote that
is not a refusing line, another commit's credential, a key revoked as compromised, a file that is not
json — plus the accepting case, so the mode cannot pass by refusing everything. Two polarity bugs in the
revocation fact were found by these cases, not by reading the code: `revoked()` returns `(ok, why)` and the
fact first read it as `(bad, why)`, which failed every honest answer.

One live run outside the tree: the `690ef959ec4c` line as it stands in `publish/explain.md`, signed with
the report key, checked from `C:\Windows\Temp` — ten facts, zero refused. `release/dispute.py` 92,671
characters, `verify.py` 84/84, ledger still empty, verdict still UNVERIFIED.

## Round 73: one command, and nothing to install

Round 72 made an answer checkable from the answer file and the key. The checker needed the
`cryptography` library. That is a small thing to ask and a large thing to mean: a stranger who wants
to check a claim would first have to install something, and trusting a supply chain in order to
verify a signature is the problem wearing the solution's coat.

`offline_verifier/check-answer.py` is one file, standard library only, that prints ten facts and
exits 0 or 1:

```
python3 offline_verifier/check-answer.py --answer answer.json \
        --key trust/keys/report-signing-2026.pub.pem --receipt
```

It carries an ed25519 verifier written inside it from RFC 8032 section 5.1 — point decompression,
the twisted Edwards addition law, scalar multiplication, and the `[S]B = R + [k]A` check — and it
lifts the key out of the PEM with a regular expression rather than a parser. About a second per run.

`--receipt` appends one line meant to be pasted back:

```
orb-answer-check v1 facts=10 refused=0 verdict=PASS key=ed25519:... answer_sha256=... history=not-checked
```

`history=not-checked` is not decoration. This program cannot say the quoted row was ever on the
page, because that is a question about committed history; the receipt says so in the one line a
reader is most likely to quote.

This is the third implementation of the seven-field message. `release/dispute.py` writes it,
`offline_verifier/verify.py` rebuilds it with `cryptography`, and this file rebuilds it with the
standard library. Two of them agreeing within one afternoon is how this round found two things the
round-72 checker would have passed silently: the key id is sha256 over the whole
SubjectPublicKeyInfo and not over the 32 raw bytes, and `led_to` has three shapes — `git:...`,
`none:why`, and `other:<whatever>` — where a dropped shape would make two different rows sign the
same bytes. Both were caught by a real answer refused by a correct program. A third defect was caught by nothing
inside this file at all: CI's lesson scanner refused a string-date comparison in the retirement branch,
which is lesson L1/L6 exactly -- a lesson recorded in this tree and not applied in a file written eleven
rounds after it. The date is now parsed, and three cases pin the behaviour that text order would get wrong.

Selftests 23/23, five of them pinned to RFC 8032 test vector 1 so the ed25519 code is checked
against the standard and not only against the writer beside it. The round-72 live answer, checked
from `C:\Windows\Temp` by this program: ten facts, zero refused. Still nobody outside has run it.

## Round 74: the way back

Rounds 72 and 73 made an answer checkable by a stranger and made the check need nothing installed. Both
produced something to hand out. Neither left a place to put the answer back. A reader who ran the checker
and got `verdict=PASS` had two options: keep it to himself, or paste it somewhere a person would read and a
program would not. In a tree whose whole subject is "what makes a number believable", an outside receipt
that only a human can read is an outside receipt that never enters a count.

The return path has three parts.

`receipts/README.md` is the door: the exact command, the exact line it should print for the shipped answer
`outward/answers/690ef959ec4c.json`, and a plain statement of what the machine does not check.

`receipts/answer_receipt.py` reads one pasted line back and judges it on seven things: the line has the
shape our checker prints, the counts are plausible, the verdict agrees with its own refusal count, it says
`history=not-checked`, the key id is one of the PEMs in `trust/keys/` (computed from the file, not looked up
in a list), the answer hash is a file in `outward/answers/` (computed from the bytes, not looked up), and the
submitting login is not a maintainer's. `--json` prints the ledger row. `--selftest` is 16/16.

`.github/workflows/receipt-check.yml` runs on issues labelled `outside-receipt`: it lifts one line matching
`^orb-answer-check v1` out of the body, caps it at 400 characters, writes it to a file, and hands the file to
the reader. It executes nothing from the issue.

Two things about it are worth stating where they can be checked rather than assumed.

The seventh check is the one that matters. `trust/maintainers.json` lists the logins that own this
repository, and a receipt from one of them is recorded `own dry run` — never `outside`. The same line of
text, run twice, on this machine: with `--actor someone-else` it passes seven of seven and is recorded
`outside`; with `--actor zhaoxinghua09-cell` the seventh check refuses it and it is recorded `own dry run`.
That is the evidence discipline of this project written into a program instead of a paragraph. A missing
maintainers file makes every login outside, which is the wrong way to fail; the reader says so in its own
README rather than hiding it.

And the ledger `outward/answer-receipts.jsonl` is zero bytes. Not "no receipts were needed" — no receipts
arrived. It gains a row when a login that is not on that list submits one, and the row records the login, the
standing word, the key id and the answer hash. A reader who wants to know how much outside confirmation this
tree has should read the file's line count, and today that number is 0. Building the door is not walking
through it, and this round does not claim otherwise anywhere in the tree.

## Round 75: the list that decides who is outside

Round 74 built the door and wrote one word per receipt: `outside`, `own dry run`, or `unattributed`. That
word came from `trust/maintainers.json`, a file we control. A maintainer can delete his own login from it,
and the next receipt he submits is recorded `outside` — with nothing in the tree to show that an edit
happened, because a standing word without the version of the list behind it is an unsourced claim wearing
a program's clothes.

So every ledger row now carries it:

```
"judged_against": {"file": "trust/maintainers.json", "sha256_16": "5842965a3a9b7303"}
```

and `--check-ledger` reads `outward/answer-receipts.jsonl` back and refuses five things: the older
`orb-answer-receipt/1` schema, so the field cannot be dodged by citing history; a row with no digest; a
row naming a digest this file has never had in any commit — a row rewritten after the fact; a row whose
recorded standing its own receipt no longer supports; and a row judged against a list that has changed
since, which is printed as *the list changed after the row was written* rather than as a lie, because an
edit that flips nobody's standing is still an edit a reader has to be told about.

`git log` is what makes the third check possible. The program walks every committed version of the file,
hashes each, and accepts a row only against one of those digests. When git cannot be read it says
`git history unreadable, so no digest is confirmed` instead of printing a clean bill — the failure this
tree keeps naming, in a new place.

Zero rows passes, and is printed as `0 rows -- no receipt from anyone has arrived`, because an empty
ledger and an unreadable one look identical to a checker that only prints "ok". Self-test 16/16 → 27/27,
eleven of the new cases on the ledger and the list. `selftest.yml` runs the check on every push.

The ledger is still zero bytes. This round made the door harder to walk through the back.
## Round 76: the archive has no .git in it

Round 75 gave every ledger row the digest of the maintainers list that judged it, and read the ledger back
against the history of that list. The history came from `git log`. Then look at what we actually hand
people: a zip. There is no `.git` inside a zip. So the reader this whole return path was built for — the
one who downloads the archive, unpacks it and runs the check — was the one reader for whom the check had
no history at all, and it did not say so. It said this:

```
line 1 names maintainers digest 5842965a3a9b7303, which this file has never had
```

about an honest row, in a copy where that digest is exactly what the file has. An accusation produced by a
missing source is worse than a shrug: it is the same output for a row rewritten after the fact and for a
row nobody touched, and only one of those is a defect.

So the check now has three answers, and it never collapses two of them into one:

- **confirmed** — the digest is one the list has had, and it is the current one;
- **changed** — the digest is one the list has had, and the list has moved since: *the list changed after
  the row was written*;
- **unchecked** — no history could be read at all. The rows are counted, named by line number, and printed
  as `unchecked`, which is neither a clean bill nor an accusation.

Two sources feed it. `git log` when there is a working copy. And `outward/maintainers-history.json`, which
`--write-history` writes out of git: every version `trust/maintainers.json` has had, newest first, each with
its commit, its date, its sha256 prefix and the logins that were on it. That file is what a copy with no
`.git` can be checked against, and it is worth exactly what rebuilding it costs — a stranger with the public
repository runs `--write-history` and diffs the two.

Which makes staleness a failure, not a footnote: if the list gains a version and the published file is not
rebuilt, the next honest row names a digest the published file does not carry, and the reader with no git
calls that row rewritten. `--check-history` compares the published file against git and exits non-zero when
they differ; `selftest.yml` runs it, so the file cannot quietly fall behind.

One defect came out of writing the tests for it. `maintainers_versions()` and `maintainers_history()` both
took a repository path and then computed the file's path relative to *this* tree, so pointing them at any
other repository made git walk a path outside it, git refused, and the function answered `None` — which the
caller reads as "the history cannot be read". The function whose job is to say "no history here" could not
read a second repository at all, and said "no history" about it. The self-test that builds a small
repository in a temporary directory is what caught it, and it is now part of the 41 checks this file runs.

Still standing: an outside reader now has a way to check a row without git, and there is still no row to
check. The ledger is zero lines. Every refusal path above is exercised by fixtures this maintainer wrote,
which is why the count is printed rather than implied.

## §77 · The default call is the strongest one, and it says where it looked

Round 76 gave `--check-ledger` a second source of history. It left the first source in charge of the
default: `--check-ledger` alone still read only `git log`, so in the archive we ship -- a zip, which
carries no `.git` -- the command a reader runs first found no history at all and answered `unchecked`.
The published digest list was in the same archive, one directory away, and the program did not look.
A check whose best answer needs a flag the reader has to know about is, for that reader, still the
weakest answer.

`history_for_ledger()` now returns three things instead of one: the digests, the name of the source,
and the reason. It tries `git log`, falls back to `outward/maintainers-history.json`, and the summary
line says which answered and why:

```
ledger: 0 rows -- no receipt from anyone has arrived; the list's history has 1 digest(s),
  read from git (read from git log in this working copy)

ledger: 0 rows -- no receipt from anyone has arrived; the list's history has 1 digest(s),
  read from the published list (git cannot be read here, so the list's history was taken
  from maintainers-history.json)

ledger: 0 rows -- no receipt from anyone has arrived; no digest list could be read
  (neither source: git cannot be read here and no published digest list could be read either),
  so the list version behind 0 row(s) is unchecked, not confirmed
```

The order is a judgement, not a preference: a working copy can see versions the published file may
have missed, so git goes first; the published file is second because it is the only one a zip carries.
`--history <path>` still overrides both, for a reader who wants a specific file rather than the
nearest one. And the third state is unchanged in substance -- a missing source is still not a verdict
-- but it is now named as a missing source instead of being implied.

The three runs above are not hypothetical. The first is this working copy. The second and third are a
directory holding only `receipts/`, `trust/` and `outward/` with no `.git` anywhere: with the
published list it exits 0 naming it, and with that file deleted it exits 0 naming neither source. A
check that tells the truth about not knowing is worth more than one that guesses in the reader's
favour.

One new refusal came with the source choice. If the digest of the list now on disk is not any version
the history carries, the check prints one line before the rows:

```
BROKEN the list on disk is 51cd236ae8ddce0e, and that is not one of the 1 version(s) this history
  carries -- either it was edited and not committed, or the published history has fallen behind it
```

Both halves are the same symptom with the same consequence: the ledger's rows are being judged
against a version no reader can obtain. Edit the list and forget to commit, and the version is local
only. Commit it and forget `--write-history`, and the published history is behind, which is the state
that made round 76's own honest rows look rewritten. The message names the digest on disk and the
number of versions it checked, and refuses to guess which failure happened -- because the program can
see the symptom and cannot see the cause.

This fires with zero rows, which is the point: a list nobody can verify is worth nothing whether or
not anyone has been judged by it yet. A temporary repository with one commit and an edited list
prints exactly that line and exits 1.

Self-test 41 -> 46. What the five new cases do not cover: no real receipt has ever arrived, so the
path where a row is judged against a list reached through the published file has never run on real
data. Both sources are still the same one operator's, and `confirmed` and `changed` remain unsampled.

## §78 · Two readings, and the sentence that refuses to call one of them agreement

Round 77 made the default call fall back from git to the published list, and name which one answered.
That removed a silence and left a subtler failure in place: when both sources are readable and they
disagree, the program answered from one of them and said nothing about the other. A reading that is
right about its own source and wrong about the other source's rows is the exact shape of error this
bench exists to refuse -- the second opinion was available and was not taken.

```
python3 receipts/answer_receipt.py --check-ledger --both
```

judges the ledger twice, prints each reading with its source, and then each difference, attributed to
the side it comes from:

```
ledger [git]: 0 row(s), 0 problem(s), 0 unchecked (read from git log in this working copy)
ledger [the published list]: 0 row(s), 1 problem(s), 0 unchecked (read from maintainers-history.json)
  BROKEN [the published list] the list on disk is 95280ef2ed0431ac, and that is not one of the 1
    version(s) this history carries -- either it was edited and not committed, or the published
    history has fallen behind it
  DISAGREE only the published list refuses: the list on disk is 95280ef2ed0431ac, ...
both readings: 1 difference(s); the two sources do not give the same answer
```

Any difference exits 1, and so does a problem inside either reading. The fixture above is a real
repository with two versions of the list, whose published file had its newest version removed: git
carries the digest and clears the ledger, the published file does not carry it and refuses once. Both
sentences are true of the same tree, and printing only one of them would have been a choice this
program is not entitled to make silently.

The case that matters most is the one with nothing to compare:

```
one source only: the published list -- there is nothing to compare it with, which is not agreement
```

Two readings that match are evidence about the sources. One reading is evidence about one source, and
printing "they agree" for it would be the same mistake this line of work keeps finding in other
people's checks: a check that reports a conclusion it could not have reached. The program says which
it has.

`selftest.yml` runs the flag beside `--check-history`, so a list committed without `--write-history`
now fails in CI twice over and for two different reasons: the drift gate calls the published file
stale, and the two readings name the rows that would have been judged differently.

Self-test 46 -> 51. What is still unsampled: both readings are empty of rows, because no receipt has
ever arrived, so the comparison has never run on a ledger with a row written by someone else. The
agreement above is agreement about zero rows, which is worth saying out loud rather than letting the
word `agree` carry more than it has.

## §79 · One line you can carry, and a refusal to carry it out of context

Round 78 made the check compare two readings and refuse to call one of them agreement. The comparison
itself was still a sentence: a reader believes it, or re-runs the program. Rounds 39-41 established
what a reading owes a stranger -- a line that names the reading instead of asserting it, recomputable
from the bytes in the archive. This comparison was the only reading in `receipts/answer_receipt.py`
that still had no such line, and it is the one a stranger is most likely to be shown.

```
python3 receipts/answer_receipt.py --check-ledger --both --credential
  ->  orb-ledger-dual v1 rows=0 sources=2 agree=yes git=458f7b2871790cce published=458f7b2871790cce
```

Each digest is the sha256 of a canonical rendering of that reading -- sorted keys, sorted lists, no
spaces, ASCII -- so the value cannot depend on the order a dictionary happened to iterate in on the
machine that wrote it. `rows` is the count; `sources` is how many readings that copy could take;
`agree` is `yes`, `no` with a `differences=` count, or `n/a`. The word that matters is `n/a`:
`sources=1` is never printed as agreement, because one reading is not agreement.

A reader who has the archive and does not trust the line runs:

```
python3 receipts/answer_receipt.py --check-credential "orb-ledger-dual v1 rows=0 ..."
```

which re-derives the line from the bytes in front of them and refuses every field that does not match,
by name:

```
REFUSED the git= digest is deadbeefdeadbeef in the line and 458f7b2871790cce when this copy
  re-derives it, so either the tree differs or the reading was not taken from these bytes
```

The line is **copy-specific on purpose**, and this is where it earns its keep. A credential taken in an
extracted archive says `sources=1 agree=n/a`; checked in a working copy that can read git it is
refused, and says exactly why:

```
REFUSED the line says agree=n/a and this copy finds agree=yes
REFUSED the line has no git= field; this copy's reading has 458f7b2871790cce
REFUSED the line says sources=1 and this copy finds sources=2
```

So a line cannot travel from the weaker copy into the stronger one and be passed off as the stronger
one's evidence; and a line from the stronger copy is not a claim about what the archive could see. Both
directions are refused by name rather than reconciled, which is the opposite of what a summary would
do to them.

Self-test 51 -> 59. What the line still cannot do: it digests a reading, so it is exactly as good as
the reading's definition, and the reading is still being taken by the same operator who wrote the
definition. `git=` and `published=` were equal in this tree (both `458f7b2871790cce`) because with
zero rows the two readings are literally identical -- the digest proves the reading, not the source.

## §80 · The archive carries the line, and the line is a gate

Round 79 made the comparison a line a stranger can recompute. The line existed in a terminal, which
is to say it existed for the operator and for nobody else. A credential printed but not published
leaves the archive exactly where it was: the reader holds the bytes and no statement about them.

`outward/ledger-dual.txt` is now part of the tree:

```
python3 receipts/answer_receipt.py --write-dual     # write it from the bytes here
python3 receipts/answer_receipt.py --check-dual     # fail if the tree has moved since
```

The file opens with a header that says what it is, how to recompute it, how many sources the writing
copy could read, and what it does **not** prove, then carries the line:

```
orb-ledger-dual v1 rows=0 sources=2 agree=yes git=458f7b2871790cce published=458f7b2871790cce
```

`--check-dual` re-derives that line from the bytes beside it and refuses every field that does not
match, which turns the published line into a gate rather than a souvenir: change the ledger, the
maintainers list, or its published history, and CI goes red until `--write-dual` is run again. The
refusal names the file and the command that fixes it.

Three refusals came with the file, because a published line has three ways to be absent while looking
present: the file is not there (`a published line nobody can read is worse than no line, because the
absence is silent`); the file carries no line beginning `orb-ledger-dual` (nothing to recompute); and
the file carries two such lines (`a file that states two readings of one ledger does not state a
reading`).

The header is part of the artifact on purpose. A stranger who finds only this file should not have to
find this document first to learn the thing that matters most: the digests are digests of **readings**,
not of sources. In this tree `git=` and `published=` are equal — both `458f7b2871790cce` — because with
zero rows the two readings are literally identical. That equality says the readings agree. It does not
say either source is honest, and it is not evidence that anyone outside has ever read anything.

Self-test 59 -> 65. Still unsampled, and now written into the shipped file rather than only here: no
receipt has ever arrived, so the published line is a line about an empty ledger. It is a gate on our
own instrument, run once per round, and the file says so.

### §80b · The third state, found by running the check on the thing we ship

`--check-dual` shipped with two answers, `current` and `STALE`. The first run inside the extracted
archive showed that both are wrong there. The line was written where two sources were readable; a zip
carries one. Re-derived there, the file looked stale -- `the line carries a git= field this copy cannot
derive`, `the line says sources=2 and this copy finds sources=1` -- and the archive was being told its
own published line was broken, which is false and would teach every reader to ignore the check.

The third state:

```
published line: current in this copy's part -- agree, git, sources cannot be checked here, because
  this copy can read fewer sources than the one that wrote the line; the fields it can derive agree
```

The rule is narrow: when the line names more sources than this copy can read, exactly `git`, `sources`
and `agree` are reported as unchecked, by name, and everything else is still computed and still
refused. So an edited ledger or an edited published digest list inside the archive still fails -- the
`published=` digest and the row count are derivable there -- and only the fields the archive genuinely
cannot see are excused, each one printed rather than implied.

This is the same shape as round 76: a missing source is not a verdict, and now a smaller source is not
a defect. Both are named states with their own words, and neither is allowed to borrow the word the
stronger copy uses.

### §81 · The archive is run by itself, on every push

Round 80 found a defect that could not have been found inside the repository. The published line
passed its own check in the working copy, passed CI, and then reported `STALE` the first time it was
read in an extracted zip -- because the line was written where two sources of history were readable
and the zip carries one. A check that only ever runs in the repository can be green there and wrong in
the only copy most readers will ever hold.

So the archive is now a subject, not an output:

```
python3 receipts/answer_receipt.py --make-archive OUT
python3 receipts/answer_receipt.py --check-archive OUT
```

`--make-archive` writes the artifact we ship: every tracked file, and no `.git`. `--check-archive`
refuses, before running anything, an archive that is not there, is not a zip, carries `.git`, or lacks
`receipts/answer_receipt.py` or `outward/ledger-dual.txt`. A copy that can read the repository's own
history is not the copy a reader gets, so an archive carrying `.git` is not tested -- it is rejected.

If the archive is sound it is extracted into a temporary directory with no `.git` in it, and the copy
judges itself with its own copy of the program:

- the published line must come back `current in this copy's part`, naming the fields it cannot derive.
  A copy that prints the strong word `current` without admitting it reads fewer sources is refused:
  either the archive carries git, or the check did not notice what it was reading.
- the ledger must pass under the sources the copy has.

Then two drills decide whether that judge is worth anything. The row count in the extracted line is
edited to `rows=999`, and the `published=` digest to `deadbeefdeadbeef`, and each must be refused by
the copy. A check inside the archive that passes a doctored line is named a rubber stamp in the exit
report, because that is what it would be.

Both commands run in `selftest.yml` on every push. The number this round can be held to is that the
artifact a reader gets is the artifact that was tested, in the state it will be read in -- not a tree
that merely resembles it.

### §82 · The count is the census's, not the packer's

Round 81 let the archive judge itself, and left one number ungoverned: how many files are in it. That
number was typed by whoever ran the packer. A tree with one answer missing packs into a smaller archive
that passes every other check, because nothing in the archive knows what it should have contained.

So the count is now read, not chosen. `--check-archive` opens the archive, reads
`publish/inventory.json` -- the census file the freeze wrote -- and holds the archive's real file count
against the `files` that file names, before extracting anything:

```
FAIL archive -- 738 file(s), census v249 names 739
  REFUSED the archive holds 738 file(s) and census v249 names 739: a file is missing
```

Fewer is `a file is missing`; more is `there is a file the census does not know about`. Neither is
called an improvement: an archive with a different count is a different tree, and a reader inside it
cannot tell. An archive that carries no census file, or one whose census cannot be read, is refused
before the count can be quietly reported as unchecked.

This is round 29's rule applied one level out: a number that describes a tree has to be taken from the
instrument that froze the tree, not from the hand that packed it.

### §83 · The delivery keeps the receipt

Round 82 made the archive's file count a gate, and the gate only ever ran in CI. The artifact handed to
a reader was still checked by hand, if at all, and nothing in the tree said whether the checker that
ships with it had ever been run against a real archive. A closing criterion that lives in a habit is
not a criterion.

So a check writes itself down. `--check-archive --record` appends one line to
`outward/archive-checks.jsonl`, and the line carries the digest of **the program that took the
reading**:

```
orb-archive-check v1 tool=60f33cbe4cd7ad62 files=739 bytes=2486417 sha256=080af094f126950b \
  refused=0 verdict=PASS
```

`--check-archive-record` then refuses to call the round closed unless the last line was taken by the
program in the tree:

- no record file, or an empty one, is refused -- an archive nobody recorded was never run;
- a line whose `tool=` is not this file's digest is refused, naming both digests, because the checker
  changed after the last archive was run and the artifact has not been tested by the code that ships
  with it;
- a recorded `verdict=REFUSED` is refused twice over: a recorded failure is not a closing criterion.

CI runs the gate on every push. That makes the habit structural in one direction: change the checker
without running it against a real archive and recording the run, and the step goes red. What it still
cannot do is prove that the archive a reader downloads is byte-for-byte the one in the record -- the
record names a sha256, and a reader can compare it only if they know which file was shipped.

### §83b · The line you typed is the line bash runs

Round 83 turned CI red, and the code it was testing was fine. The new comment block had been written
with a literal two-character sequence -- a backtick and an `n` -- where a newline was meant. YAML read
it as text, so the `run: |` block became **one long line**: a command, then `` `n `` and a comment, then
`` `n `` again. Bash saw a backtick, opened a command substitution, and ran the word after it. In the
CI image that word resolved to `nvm`, which opened an interactive prompt about Node versions; the
prompt's own output -- ` Use up/down arrow keys to select a version ... : node/2` -- was spliced into
`sys.argv`. `argparse` said `unrecognized arguments: ...` and exited 2, and the failing step was named
`the ledger of outside receipts, and the list that decides who is outside`, which has nothing to do
with the mistake.

Nothing in the diff looked wrong, because the defect is two characters inside a line of prose, and a
reviewer reading prose reads it as prose. That is the whole class of bug this round is about: **the
workflow file is code, and it is read as code by a shell, not by a reader**.

So `docs/workflow_check.py` reads the bytes of every file under `.github/workflows`:

- a backtick the shell would run, refused by line **and column**, because the reader has to be able to
  look at that character;
- a tab, refused: YAML does not allow one for indentation and a shell does not read one the way a
  reader does;
- a line indented **less than the `run: |` block it sits in** but more than the key, refused with both
  numbers, because that line is outside the command it looks like part of;
- a `run: |` with no commands under it, a missing final newline, and CRLF -- the last one because a
  line-ending change makes the diff show every line as edited and hides the real edit.

It is deliberately not a linter with opinions. A backtick in a comment is not refused, because bash
never reads a comment. A backtick escaped with a backslash is not refused, because bash reads it as a
literal character. A backtick inside a heredoc opened with a **quoted** word is not refused, because a
quoted heredoc expands nothing -- an unquoted one does, and the backtick there is a real command. A
check that refuses text the shell never runs becomes noise, and noise gets waived; the value here is
that every refusal names something that would actually have run.

Self-test 13/13. The drill that matters: the round-83 defect was put back into a copy of
`selftest.yml`, and the check refused it at line 299 column 92; the fixed tree reads six workflow
files and refuses nothing. CI runs `--selftest && --check` on every push.

What it cannot do: it reads text, not bash. A `$(...)`, a quoted heredoc holding Python that lies, or a
command that succeeds while doing the wrong thing are all invisible to it, and it never executes the
workflow. It closes the case where a character that looks like prose is a program.

### §83c · The battery must not write into the tree it judges

`acceptance.py --ci` writes its report where it is told, and the default is the repository root. Run
it there on a machine that is not a workflow and the tree's archived report becomes
`run_id: local-<timestamp>`, `tree_dirty: true` -- a record of a run no workflow made, written from a
checkout that already differed from its commit. The publish gate refused it on the next push:

```
the report in the tree names run 'local-2026-12-11T03:20:53+0800', which no workflow writes
the report was written from a tree that already differed from its commit
```

Nothing was wrong with the 71 stations that passed. What was wrong is that a report about the tree was
written into the tree before the tree was committed, so the file describes a tree that never existed as
a commit, and the next reader cannot tell which of the two trees it is about.

The archive keeps the last report a workflow wrote, because that one can be pointed at: it names a run
number anyone can open. A local run is real evidence and is not a smaller thing -- it just has to stay
outside the tree, in `--out-dir`, where CI's own step already puts it. The archived report was restored
to run `48169989875`, and parity passes again.

The rule this leaves: **a report about a tree may be committed, but a run may not write the tree it is
reporting on.** The gate that catches it (`publish_parity.py`, "the report in the tree was written by a
workflow") was already there, and it caught it. The mistake was mine and it cost one push.

### §84 · A record of a check is worth nothing until it names a file

Round 83 made the delivery carry proof that the checker had been run against a real archive. It left
one hole, and the closing line of that round said so: the record named a sha256, but nothing in the
tree said **which file** was shipped, so a reader had no file to hold the digest against.

Two things close it.

`--ship-archive ZIP` is now the only way an archive enters the record. It runs the same check
`--check-archive` runs -- extract with no `.git`, let the copy judge itself, doctor two lines and
require both refusals -- and only if all of that passes does it write anything. On success it writes
two lines from the same reading: the `orb-archive-check v1` line, whose `sha256=` is a 16-character
prefix, and a line in `outward/shipped-archives.jsonl` carrying the archive's **name, file count, byte
length and full 64-character sha256**. An archive that fails its check publishes nothing, and the
refusal prints that nothing was written, because a list that gains an entry for a file nobody judged is
worse than no list at all.

`--check-archive-record` now asks three questions instead of one:

- the line was written by **this program** (round 83);
- the archive it names is in the published list **with the same digest and the same byte length** -- a
  same-named file with a different digest is refused as "the published file is not the file this record
  read";
- the file count it read is the count the census names.

The third needs a subtraction, and the reason is worth stating because it is a property of the object,
not a convention. **An archive cannot contain a record of its own digest**: writing the line changes the
file, which changes the digest the line names. So `make_archive` leaves out the two record files by
name -- `outward/archive-checks.jsonl` and `outward/shipped-archives.jsonl` -- and every comparison
between an archive and the census subtracts however many of those two the census lists. Without that,
each ship would fail the next check by exactly one file, and the honest fix would look like a fudge.

Self-test 86 -> **95**. Nine of the new ones are on this: a record with no published list is refused by
the name of the list; a record whose archive is published with the same digest and whose count meets
the census is current; a list that is not there is refused rather than read as agreement; a record
naming an archive the list does not hold is refused and the refusal names what the list does hold; the
same name with a different digest is refused; a count that disagrees with the census is refused with
both numbers; a missing census is refused rather than called unchecked; an archive that fails its own
check publishes nothing; and the archive leaves the two record files out.

What this still cannot do: it proves the file **in the record** passed, and that the file **in the
list** is the one the record read. It does not prove that the file a reader downloaded is either one --
a reader holding a zip has to compare the sha256 themselves, and the tree now gives them a value to
compare against, which is the most a file in a repository can do for a file outside it.

### §85 · The file has to hold the tree's own census, not one behind it

Round 84 ended with a sentence that was honest and useless: the archive it delivered carried census
v259, the tree was on v261, and nothing refused it. A reader who opened that zip and read `files: 742`
out of it was reading a number from a tree the repository no longer was. The record said *which file*
was published; it did not say *which tree the file is a copy of*.

`--ship-archive` now refuses that, before it writes anything. The archive carries
`publish/inventory.json`; the tree carries one too. Two questions, and both are refusals:

- **different version** — `the archive holds census v259, this tree names v261: the file is a copy of a
  tree this tree no longer is, and the counts a reader takes from it would be that tree's counts`;
- **same version, different count** — `same version number, different tree`.

And an archive that carries no readable census is refused by the same gate rather than being shipped
with the number unlocated.

The second half of this round was the thing that makes the first half usable. A ship writes two lines
into `outward/archive-checks.jsonl` and `outward/shipped-archives.jsonl`, and until now every such line
made `publish_parity` report `changed`, which meant a census after every ship — the recursion again:
the census would have to name a line that changes the file that line is about. So the two record files
joined parity's exempt list. Exempt from **what**, exactly, is the point:

- exempt from the byte comparison, because being different after a run is the definition of fresh;
- **not** exempt from being read. `records_append_only()` asks git whether each of them is the frozen
  file plus appended lines, and refuses a rewrite or a deletion. The exemption is by name, not by
  pattern, so it cannot swallow a file that merely looks like a log.

Measured, on this round's real work: **one** census freeze, against three in round 84 and six in round
83. The three freezes of round 84 were not laziness; two of them were this recursion being paid in
cash each time.

Self-test: `answer_receipt.py` 95 -> **98** (older census refused with both numbers named; a tree whose
census cannot be read refused rather than assumed; the same version over a different count refused by
name), `publish_parity.py` 46 -> **47**.

What it cannot do: this gate compares the archive against the census **on the machine that shipped it,
at the moment it shipped**. It does not travel. A reader holding the zip can make the same comparison
by hand — the zip's `publish/inventory.json` against the tree they fetched — and that is the only form
this check can take outside the repository.

### §86 · The comparison the reader was told to make by hand, written down

Round 85 closed with a sentence that admitted the shape of its own limit: *this gate compares the
archive against the census on the machine that shipped it, at the moment it shipped. It does not
travel.* A reader holding the zip was told to compare the file's `publish/inventory.json` against the
tree they fetched, by hand. Telling somebody to run a comparison is not the same as giving them one to
run.

Two changes, and the second is the one that matters.

**The published line now says which census its file carries.** `--ship-archive` writes
`census=v262@ecb01392` into the entry, taken from the archive it just opened -- and it can only get
there after the gate has proved that value equals the tree's. So the agreement is no longer a fact that
existed for one moment at the till; it is a fact written into the record.

**`--check-archive-record` re-judges it.** A fourth question: does the census the entry names equal the
census this tree names? After one more freeze the answer is no, and the refusal says both numbers --
`the published file carries census v262@ecb01392 and this tree names v263@...: the file was true of a
tree this one is not`. An entry from before this round that says nothing is refused for saying nothing,
rather than passed on silence.

**`--check-archive-against ZIP`** is the reader's check, and it takes the file as the subject rather
than the record. Its bytes are hashed here; the questions are what the record says about the file *with
this name*: the digest, the byte length, and the census the file carries against the census of the tree
the reader is reading. A file rebuilt from another tree is refused by digest, which is what a reader's
check is for. A file the record never named is refused by name, and the refusal lists what the record
does name.

Self-test 98 -> **106**. `answer_receipt.py` now refuses, by name: a record one census behind; an entry
that does not say which census it carries; a file with the record's name and another tree's bytes; a
name the record never published; a file one census too old for the tree in front of it.

What it still cannot do: tell a reader that the tree they fetched is the tree on GitHub. That is a
different comparison, and the honest name for it is "fetch it again from the commit the record names".

### §87 · The digest proves which file it is, not that the file is sound

Round 86 gave the reader a command. It had one leg: hash the bytes here, hold the digest against what
the record says about the file with this name, and hold the census the file carries against the census
of the tree being read. That leg has a shape worth naming, because everything in this repository until
now rested on it: **it trusts the record**. If the list says a doctored file's digest, the leg agrees.

The second leg needs nothing from the tree. `archive_problems()` -- the check the shipping gate already
runs -- extracts the copy, lets it read its own published line, and doctors that line twice; both
doctored runs must be refused by the copy itself. `--check-archive-against` now runs it too, by
default, and every problem it finds arrives prefixed `the copy in your hands does not pass its own
check:`. `--no-self-check` exists to switch it off, and it is named that way on purpose: an option that
says what it removes is easier to be suspicious of than one that says "quick".

The drill, on the real delivered archive, not a stub. Take `ORB-R86-READERS-CHECK.zip`, rewrite the one
data line of `outward/ledger-dual.txt` from `rows=0` to `rows=999`, rebuild the zip, and write a
one-line published list that names **its** digest, its byte length and its census -- in other words,
give the file a record that agrees with it perfectly:

- digest leg only: `NO PROBLEM`. The file is exactly the file that list names. That is all a digest can
  say;
- both legs: refused, and the refusal is the copy's own words --
  `the copy refuses its own published line (rc=1): published line: STALE -- orb-ledger-dual v1 rows=999 ...`.

So the two legs answer different questions and the second one cannot be obtained from the first: *is
this the file* versus *does this file stand behind itself*.

Self-test 106 -> **111**: the copy inside judges itself on a passing file; a copy whose own line says
STALE is refused with the copy's words in the refusal; a published list that matches a doctored file
byte for byte is still refused; and with the leg switched off that same file passes, which is the whole
reason the leg exists.

What it still cannot do: prove that the tree the reader fetched is the tree on GitHub, or that the
checker inside the file was itself written honestly. The second is the recursion every self-checking
artifact has, and the answer this repository gives is not a fourth check -- it is the other seat, the
one that has not arrived.

### §87b · An excuse per round is not a rule; the rule is what git can check

Round 85 wrote an entry in `AFTER_CENSUS_EXCUSED` for its one commit behind the census, and round 86
would have needed the identical entry, and round 88 the next. A table that grows by one true sentence
per round stops being read by round 90, and a gate nobody reads is a gate that has been switched off in
a slower way.

So the entry was retired and the gate now checks the sentence instead of taking it. A commit behind the
census is allowed only when **every path it touched is one of the two record files** --
`outward/archive-checks.jsonl` or `outward/shipped-archives.jsonl` -- read from `git show --name-only`
for that commit, one commit at a time. Anything else, including one rendered page riding along with the
record, is refused, and the refusal names the path that made it fail:

`round N committed 1 time(s) after its census (commit 3fcf00c4 also touched docs/render-order.md)`

Read from the history on this machine, that check now returns two notes and no refusals: round 85 and
round 86 each have exactly one commit behind their census, and in both the touched paths are the two
record files and nothing else. The claim in the retired entry is now verified rather than asserted.

`loop --selftest` 67 -> **70**: a commit touching only a record file is allowed; the same commit is
refused when one other path rides along and the refusal names the path; a commit git cannot read is not
treated as an empty one.

The limit is worth stating: this proves which paths a commit touched, not why. A round that ships a
broken archive and writes an honest line about it still passes this gate -- which is correct, because
the gate is about ordering, and the archive's soundness is judged by the two legs of
`--check-archive-against`.

### §87c · Two seats can take the same census number, and only the merge shows it

The round this time did not start from the tree it ended on. `origin/main` had moved fifty commits
while this branch stood still: another seat's line, merged through a pull request, which carried its
own census. Both lines froze **v264** from the same parent, and each was right about the tree it
named. Nothing in either tree disagreed with itself; the two trees were simply not each other.

The merge is where that becomes a fact a reader can see. After it, round 86 has two census commits
behind it and a merge commit that changed nothing this gate can read. `loop --check` refused it, and
both refusals were correct: the count is right about the commits. Round 87's answer is not to
renumber the other seat's census — that would rewrite a frozen reading — but to freeze again on the
merged tree. That cost two freezes in this round, `v266` and then `v267`, because the loop's reading
had to be emitted after the merge before the tree could be named. The round pays that price and says
so rather than freezing quietly on a tree it did not read.

Three things the merge made visible, each fixed at the source and not by exemption:

- 26 scripts arrived that no requirement governs. They are declared out of scope **by name, with a
  category and a reason**, in `requirements/coverage.json`; the count moved 173 -> 199 scripts, and
  the rest of the tree's bindings were re-signed because the merge brought a utf-8 decode fix into
  files they were bound to. A binding that no longer matches its file is refused, not grandfathered.
- two files that reach the network arrived with no border row: `outward_gate.py` and
  `aikr-trust-kr-check/aikr_onunknown_check.py`. Both fetch a URL taken from the text being checked,
  so the destination host is not this repository's choice; they are recorded as two flows whose
  country is `unknown` **with the reason written in**, which is the one form that passes.
- fifteen modules arrived with no lifecycle entry, and one submitted checker made the surface grow,
  so `outward/last-probe.json` was re-taken: 112 urls, 96 reached, 1 recorded error, 15 unreachable
  after repeats, 2 login doors. A receipt that covers the old surface is refused, and the surface is
  not trimmed to fit the receipt.

What this section does not claim: that the merge was avoidable. A shared branch cannot be closed by
one seat, and the census has to be in the tree it names, so the freeze lands before the push that
discovers the collision. What changed is that the cost is now written down where the gate can read
it: round 86's entry in `GRANDFATHERED` and in `AFTER_CENSUS_EXCUSED` names the collision, and the
class rule refuses any future round that tries to buy the same quiet with a per-round excuse.

### §88 · The tree in your hands, held against the tree GitHub serves

Every leg before this one held the file against something kept here: a digest in a list we write, a
census in the tree it names, a copy inside the archive checking itself. None of them answered the
question a stranger actually has. The digest proves which file it is, not where it came from; the
copy's own check proves the copy is internally sound, not that its bytes are the bytes the public
repository has. A careful forger with write access here can make all of it agree.

`--check-tree-against ZIP` compares content instead of claims. The archive is read into git's own
tree hash — `sha1("blob <n>\0" + bytes)` per file, then `sha1("tree <n>\0" + entries)` up the
directories, with a directory sorted as `name/` but written as `name`, which is the one place this
is easy to get wrong and the self-test compares it against `git write-tree` rather than against our
own arithmetic. GitHub is then asked two things: which tree its commit has, and what that tree
contains. The listing is turned into the same hash and the numbers are compared.

Four things this round had to learn before it could print a verdict.

- **A claim cannot live inside the tree it is about.** The first version read the commit from
  `publish/inventory.json`, which is the census commit — not the commit the bytes were packed from,
  and those are two different commits in every round. Run against round 87's real archive it
  refused, and it was right: two files differed, `publish/inventory.json` and one more. So
  `--make-archive` now writes `orb-archive-source v1 commit=… tree=… files=…` into the **zip
  comment**, outside the tree, and the check reads the note from there. An archive made before this
  round has no note, falls back to the census, and is refused rather than trusted — drill 4.
- **Two numbers, and they are not the same number.** `git rev-parse <commit>^{tree}` gives
  `d6566fd6…` for the commit round 87 shipped; the copy in a reader's hands can never hash to that,
  because an archive cannot carry the two files that record its own check. What it can equal is that
  tree with those two paths removed: `c229b9e5…`. The verdict prints both and says which one your
  files match, so nobody is invited to compare the wrong pair.
- **A note has to agree with GitHub before it is believed.** `tree=` in the comment is held against
  the tree GitHub reports for the named commit; a note that names one commit and another commit's
  tree is refused before a single file is compared (drill 2). A forger who gets that far still has
  to make the content agree.
- **Being unable to ask is a refusal, not a pass.** No network, a 404, or a truncated listing all
  end the run with a refusal that says the comparison was not made. `--offline` prints the hash and
  says in the verdict line that a number to compare is not a pass.

Drills, all against the real round-87 archive rebuilt from `413a2473`:

| # | what was done | verdict |
|---|---|---|
| 0 | nothing | passes: `c229b9e5` on both sides |
| 1 | one byte changed inside `README.md` | refused, names `README.md`, `ec2690be` against `c229b9e5` |
| 2 | note patched to name `95dbaa0e` with a zeroed `tree=` | refused: the note is not consistent with GitHub |
| 3 | note patched to name `95dbaa0e` **with its real tree** | **passes** |
| 4 | note stripped, as in any archive before this round | refused: falls back to the census commit, two files differ |

Drill 3 is the bound, and it is worth stating plainly: `413a2473` and `95dbaa0e` differ only in
`outward/shipped-archives.jsonl` and `outward/archive-checks.jsonl`, the two files an archive cannot
carry, so after removing them the two commits are the same tree and no content check can tell them
apart. The check is therefore a statement about **the commit's tree with the two record files
removed** — it pins the code, the documents and every other file in the copy to what GitHub serves,
and it cannot pin which of two commits that differ only in those two files was packed. Naming a
commit is still worth doing, because it makes the claim falsifiable; it just is not the whole claim.

### §88b · The gate counted round 87's three freezes the morning after

`loop --check` walked onto round 88's clean tree and refused round 87: `froze the census 3 times`.
That count is correct and no one had seen it before, because the third of those freezes was the last
commit of round 87 and the gate is read on a tree that contains the whole round only once the round
is over. So the retort a gate deserves here is not "it was fine at the time" — it is to write the
cause where the gate reads it, which is the same table round 86 used for the same collision: v266 was
taken on the merged tree, the loop reading had to be re-emitted after the merge before a census could
name it, and the ship's two record lines arrived last. Three freezes, one cause, and each of them true
of the commit it named.

What is not claimed: that the rule now covers it. The census table is still per round — a round that
wants a second freeze writes a paragraph and a person reads it. Round 87 tried a class rule for the
gate that counts commits behind a census (§87) and it worked; the class rule for *this* gate is not
built, and the difference is written down rather than glossed: the commits between v266 and v267
include this round's own work as well as another seat's and a merge, so "every commit in between is
someone else's" would not have passed it either. A rule that fit this case would have to know which
commits came from a shared branch, and the tree does not say.

### §89 · The order was wrong, and the ship was the one that did not notice

Round 88 built an archive, shipped it, committed the two record lines and pushed — the order every
round had used. Then the new leg refused the file it had just published: `GitHub did not say which
tree 85250aea has`, because at the moment of shipping that commit existed on one machine. The reader
in the other seat would have got a file whose own note names a commit nobody can look up, and the
record would have said the file was checked.

A check that notices is not a gate. `--ship-archive` now asks the reader's question before it writes
anything: it reads the copy into git's tree hash, asks GitHub for the commit the copy names, and
compares — the same call, the same two numbers, run at ship time instead of read time. A refusal
appends one sentence to the reader's own refusal, because the reason to stop is different here:
nothing was written, and the fix is an order, not a file.

> nothing was written to outward/shipped-archives.jsonl: a record of a file whose commit GitHub cannot
> serve is a record a reader cannot use -- push the commit, then ship

What follows is the honest order, and it is not the one this bench used for eighty-eight rounds:
**push first, ship second.** The record lines are the only commits allowed behind a census (round 87's
class rule), so moving them after the push costs nothing the gate can see, and it buys the one thing
that matters: every row in `outward/shipped-archives.jsonl` now names a commit that a stranger can
look up at the moment the row was written.

The row carries the two numbers now, so a reader does not have to run anything to know which pair to
compare:

| field | what it is |
|---|---|
| `tree` | the hash of the 788 files in the file you were given |
| `tree_at_commit` | the same tree with the two record files taken back out — equal to `tree` by construction, and equal to GitHub's tree for the named commit once those two paths are removed |

Three self-tests, and the middle one is the one that would have caught round 88:

- an archive whose commit GitHub cannot serve is refused, nothing is written, and the refusal says to
  push first;
- an archive whose bytes differ from the commit it names is refused by the reader's own refusal plus
  one sentence about the record;
- a file whose commit is servable is shipped, and the row carries both numbers.

The drill is this round itself: the archive was built, checked, and then handed to `--ship-archive`
**before** the push. It was refused, with the sentence above. The push landed, the same command was
run again, and the row was written. That is the difference between a check and a gate, and it cost
one command.

What is still not proven: that the row was written *after* the bytes stopped changing. The gate proves
the commit is readable and the bytes match it; it cannot prove that no later commit changed the tree
again, because that is what the census is for, and the census is frozen before the archive is built.

### §90 · Forty-one rounds of asking, and never once a way to answer

Every round since the ledger existed has ended with the same sentence: nobody outside has run this.
Forty-one rounds of it. The reason was not that the tools were missing — `--check-answer` has judged a
stranger's receipt since round 71 — but that a stranger had no single command to run on the *file*, and
no desk to hand the result to. A paragraph saying "please run the checks" is not an invitation; it is a
hope.

Two commands, and they are each other's mirror:

    python3 receipts/answer_receipt.py --outside-run ORB-R90-....zip --by your-login
    python3 receipts/answer_receipt.py --check-outside-row the-line-you-pasted

The first runs the archive the way its reader will — the copy inside judges itself, with its own
program, in a directory with no `.git` — and prints one line:

> orb-outside-run v1 by=… archive=… files=788 bytes=… sha256=… tree=… census=v270@… tool=d3c0c9a7…
> facts=5 refused=0 verdict=PASS checked_on=2026-12-12

The second reads that line back at the desk, and **every field is held against a source that is not
the line**: the login must not be on `trust/maintainers.json`; the name and the full digest must be in
`outward/shipped-archives.jsonl`; the file count, the tree and the census must be the ones that list
carries for that file; the checker digest must be the one that wrote that line; and the run cannot be
dated before the file was published.

The field that matters most is the first. A row signed in with our own login is **refused**, with the
reason written into the refusal:

> zhaoxinghua09-cell maintains this repository, so a run under that login is a dry run of mine, not an
> outside run — it is refused, and a list that counted it would be counting me twice

That is the whole point of the round. The count of outside runs is still zero, and now zero is a
number a gate produced rather than a number nobody measured.

**The drill, run on this machine, refusing twice for two different reasons.** The round 89 archive was
handed to `--outside-run` and then to the desk:

1. `--by zhaoxinghua09-cell` → refused: *that login maintains this repository*.
2. the same line with the login swapped to `some-outsider` → refused a second time, for a reason I did
   not plan: *the line was produced by checker d3c0c9a7e74e2688 and the checker that judged this file
   was 305311e3d8c6f6f9*. The archive in hand was packed by round 89's program; this round's program
   is a different file; a run of the new checker does not answer the question the old file was
   published under.

The second refusal is the more useful one, because it found a rule I had not written down: the checker
digest pairs a run with the copy that judged the file, so relabelling a row to a stranger's login does
not make it a stranger's row. It also means this round could not be demonstrated against last round's
file at all — the clean pass has to be shown on the archive that carries this round's program, which
is the archive built below.

Nine self-tests, from 126 to 135: the reader's line is produced with all seven numbers; it reads back
clean; our own login is refused; a blank login is refused; a wrong tree is refused; a date before the
publication is refused; reordered fields are refused; `refused=2 verdict=PASS` is refused; and a run of
a file the repository never published is refused with a `FAIL` line.

What the desk cannot do, and the documentation says so in both languages: the login is a claim and the
maintainers list is the only screen for it. The desk proves the numbers reproduce for the file we
shipped; it cannot prove the person was far away. A row that passes is worth what the count of rows is
worth — which is why the count is not the claim. The claim is that a fake now has to be a fake that
recomputes.

### §91 · A verdict that is printed and dropped is a remark, not a count

Round 90 gave a stranger a command and gave the desk a verdict. The verdict had nowhere to go: it was
printed, read, and forgotten. So the count of outside runs was still zero, and the sentence "nobody
outside has run this" was still a sentence — true, and unmeasurable, which is the worst combination,
because it can be repeated for another forty rounds without anyone being able to contradict it.

There is a third record file now, `outward/outside-runs.jsonl`, and it is a record in the full sense:
it is written by one command, it cannot live inside an archive (an archive cannot carry a record of
itself, which is why the two older record files are excluded from the zip by name and this one joins
them), and it is exempt from publish parity by name and append-only by rule.

    python3 receipts/answer_receipt.py --accept-outside-row the-line-you-pasted
    python3 receipts/answer_receipt.py --check-outside-ledger

The first runs the desk from round 90 and, only if it passes, writes the row: who ran it, which file,
which day, the tree and census it saw, the checker digest, and the pasted line itself. The key that
makes two rows one row is **(file, login, day)** — "Running it twice is not two readers" — so a reader
who runs the file twice in one afternoon is one observation, and a reader who comes back next month is
two, which is worth seeing and not the same thing as a second reader.

The second asks the question again, of every counted row, against the published list **as it stands
now** — because the list grows and the maintainers list can be edited, and a count that was honest when
it was written can stop being honest without anybody touching the count. Three things are refused:

- a row whose login is on `trust/maintainers.json` — the count includes our own dry run;
- a row that repeats another row's (file, login, day), refused by line number;
- a row whose pasted line no longer passes the desk, so the count cannot outlive the file it is about.

And the diagnosis stops being a sentence. `GAP-8E750B` ("ledgers are growing") now reads this file and
reports its row count, so the finding has something to point at and will close itself the day a row
arrives — from someone whose login is not on the maintainers list. It is still open. It says so.

**What the ledger cannot do.** It cannot tell a real outside run from a row that was pasted with a
login I have never seen. The desk checks the numbers, not the person; the maintainers list is the only
screen, and a login I have not seen passes it. So the ledger's zero is a measured zero and not a proven
absence — and the honest reading of a non-zero row is "somebody said so, and the numbers reproduce".

That is exactly the line the drill walked. On this machine, with this tree:

1. `--accept-outside-row` on a line under `zhaoxinghua09-cell` → refused, *that login maintains this
   repository*, nothing written;
2. the same line with the login changed to `some-outsider`, accepted into a **scratch** ledger (not
   the real one), because the desk cannot see that it was my machine;
3. the same line accepted twice → the second refused, *not two readers*;
4. the real `outward/outside-runs.jsonl` stays empty, and `--check-outside-ledger` prints
   *0 row(s), 0 login(s) -- nobody outside has run this yet*.

The second step is the reason the real ledger is untouched: a row I produced is a dry run under a
name I invented, and leaving it in the count would be the same lie as counting my own run under my own
login. The count that matters is the one a gate can keep honest, and this gate's honest answer today
is zero.

### §92 · The borrowed name does not get past the machine

Round 91 ended with a hole it had already walked into twice: a row could be produced here, labelled
with a login nobody has seen, and the desk would pass it, because the desk asked who and not where. The
drill said so out loud — *accepted into a scratch ledger, because the desk cannot see that it was my
machine* — and then wrote the sentence down and moved on. This round closes it.

The line carries one more field, `host`: the digest of platform, node name and machine type, sixteen
characters, no hostname and no address in it:

> … verdict=PASS checked_on=2026-12-12 **host=290f8af4ccd78e36**

And the desk refuses a row whose `host` is the tag of the machine doing the checking:

> this row was produced on the machine that published the file (host 290f8af4ccd78e36): that is a dry
> run of mine under a borrowed name, and it is refused here rather than counted and explained later

That is a definition, not a guess: a run on the publishing machine is not an outside run, whatever
login it wears. So the drill from rounds 90 and 91 was repeated and **now fails at step two** — the line
`by=some-outsider`, produced here, is refused by the machine, and `outward/outside-runs.jsonl` stays at
zero bytes. The trick that worked twice no longer works.

**What was measured, and what was not.** The question this round was told to answer was "how many
logins answer from one machine", and the honest answer is that it cannot be answered yet: the ledger
holds **0 rows**, so there is nothing to count. Rather than write a rule from nothing — a refusal with
a guess inside it — the check now *reports* what it sees and refuses nothing:

> outside runs on record: 0 row(s), 0 login(s), 0 machine(s) -- nobody outside has run this yet

and, when rows do arrive, `note, not a refusal: N machine(s) answered under more than one login (…).
Two logins on one machine may be one reader with two accounts; this is counted, not judged`. The
measurement has a place to appear; it does not have a verdict yet.

`host` is not a switch. The command line never passes it; the machine names itself. It exists as a
parameter only so the self-test can stand in for a computer that is not this one — after this round a
row produced here is refused here, which is the point and also makes an honest fixture impossible
without it. Four new self-tests, 141 to 145: the line ends with the tag; a row carrying this machine's
tag is refused whatever login it wears; a host that is not sixteen hex characters is refused; and two
logins on one machine keep the ledger clean while making the situation visible.

What this still cannot do: the tag is computed by the same program the row comes from, so a forger who
edits the field can claim another machine. The desk is a filter for the honest mistake — running here
and calling it outside — not a proof of distance. It is the third time this round has had to say that,
and saying it again is cheaper than a reader believing the count proves more than it does.

## §93 · The machine's name no longer comes from the program that writes it

Round 92 put the machine in the line and let the machine describe itself; the description was the
program's own arithmetic over three strings it read itself. That is testimony, not evidence.

This round asks the platform first. On Windows, `HKLM\SOFTWARE\Microsoft\Cryptography\MachineGuid` —
a value written when the system was installed, readable without running any code in this tree. Failing
that, the MAC address the kernel reports for an interface; and only when neither answers, the three
platform strings of round 92.

The source travels with the name, because the three are not worth the same:

| `host_src` | where the name comes from | worth |
|---|---|---|
| `registry` | a value the installer wrote before this program existed | the program is reporting, not inventing |
| `mac` | the interface's own address | weaker: a VM can be cloned, a card replaced |
| `platform` | the round-92 fallback | the machine did not identify itself, and the reader can see that |

On this machine the two differ, which is the one check that the name is not the fallback wearing a new
hat: `host=44180f3e98c0e94e` with `host_src=registry`, against the fallback `290f8af4ccd78e36`.

The desk refuses `host_src=given` — a name this program was handed is exactly what the field exists to
rule out — and refuses any source it does not know. The ledger's summary says where the names came
from (`names from: registry`), so a count of machines inherits the weakness of its sources instead of
hiding it.

"Could not get it" is now a result, not a crash: `host_ident()` never raises, and an operating system
that will not answer produces `host_src=platform`. That is the shape the round asked for — do not
promise the outside answer, write down which answer you got.

Four new self-tests, 145 to 149: the name is the same twice and its source is one of the three; the
name did not come from the fallback (or, on a machine that has nothing better, says so); a row saying
its name was handed to it is refused; a row naming an unknown source is refused.

What this still cannot do: any process that can read the registry can read the same GUID and print
whatever it likes in the field. What changed is narrower and real — a default run no longer *needs* the
program to be trusted for this field, and a machine that could not answer says so in the line.

## §94 · The name comes with the place, and with a second number nobody has to trust us for

Round 93 stopped the program from inventing the machine's name. It still left the name as a bare
number: a reader could see `44180f3e98c0e94e` and had nothing to hold it against.

The line now carries where the value was read and a commitment to it:

```
host=44180f3e98c0e94e host_src=registry
host_ev=HKLM/SOFTWARE/Microsoft/Cryptography/MachineGuid host_check=e9ed939806c16b2e
```

`host_check` is a second, separately salted digest of the same underlying value (`sha256("check|" +
value)`), which is the point: anyone who can read that machine's registry recomputes **both** numbers
and finds out whether the line told the truth about the value — without believing this program, and
without this program being present. That is the first check in this repository that an outside reader
can run against a machine rather than against our code.

The desk uses the pair in three ways, and each has teeth:

| rule | what it catches |
|---|---|
| `registry` must name `HKLM/SOFTWARE/Microsoft/Cryptography/MachineGuid`; `mac` must name `uuid.getnode` | a name that claims a source but points nowhere, so nobody could recompute it |
| `platform` must be `host_ev=none host_check=none` | a machine that could not identify itself claiming a value it never read |
| a row whose `host_check` is *this* machine's commitment must also carry *this* machine's name | one of the two fields was edited: a commitment to our value under somebody else's name |

A machine owner who wants to hand the numbers over without running a whole archive gets
`--host-fingerprint`, which prints the same four fields.

Five new self-tests, 149 to 154: source, place and commitment agree; a name read from a value carries a
commitment while the fallback says it has none; a registry name pointing nowhere is refused; a
self-declared fallback that still commits is refused; our commitment under another name is refused.

What this still cannot do: a forger who has read another machine's value can produce a consistent pair
for it. What changed is narrower and, for the first time, outside our hands — the line is now
*checkable by a third party who has the machine*, not only by one who trusts the program.

Drill on the round-92 archive, three refusals and an empty ledger: the row produced here is refused by
the machine and by the checker digest; `host_ev=none` under `host_src=registry` is refused with the
reason that nothing in the line points at a value a reader would recompute; and our own
`host_check` under `host=0123456789abcdef` is refused because the pair has to agree.

## §95 · What a pair of digests cannot prove, and what it can be made to carry

The round began by asking for a proof that `host` and `host_check` come from the same value. There is
no such proof: a digest throws the value away, and two digests of one value are exactly as
indistinguishable from two digests of two values as the value is unguessable. Writing a check that
"confirms" it would be writing a check that always says yes.

So the round does the other thing, and says which. The six numbers that describe a machine now travel
in a seventh, bound to the row they were taken for:

```
host_bind = sha256("bind|host|src|ev|check|archive|sha256|by|checked_on")[:16]
```

Anyone — the desk, a reader, a stranger with the line — recomputes the same number from the same eight
fields. What that buys is not forgery resistance but **belonging**: a genuine fingerprint taken on a
cooperative outsider's machine, handed over in good faith, can no longer be pasted onto a different
archive, a different login or a different day without the bind disagreeing. Before this round the four
numbers were free-floating; a good fingerprint from anywhere fitted any row.

The refusal names the move, not the field:

> host_bind=… is not what these six numbers and this row give (…): the machine's numbers belong to the
> run they were taken for, and moving a good fingerprint onto another archive, login or day is refused

And `--host-fingerprint --for-archive ZIP --by LOGIN` prints the whole thing as one postable line —
`orb-host-claim v1 host=… host_src=… host_ev=… host_check=… for=… by=… checked_on=… host_bind=…` — so
a reader who is handed a fingerprint is handed the run it belongs to as well.

Four new self-tests, 154 to 158: the bind recomputes from the row's own eight fields; a fingerprint
moved onto another day is refused though all six of its numbers are well formed; moved onto another
login, refused; and the postable credential's bind is the same number the desk computes for that row.

The honest limit is now written where the claim is: a forger who invents a machine and computes the
bind himself produces a self-consistent row, and the desk will take it — see §95a in the drill log. The
bind makes fingerprints belong; it does not make them true.

## §96 · Two kinds of machine, counted apart

Last round gave the fingerprint a place to belong. This one asks a smaller and more useful question:
of the machines on record, how many of them can anybody actually recompute?

A row whose source is `registry` or `mac` points at a value that somebody who has that machine can
read and hash. A row whose source is `platform` is a machine that could not identify itself: it has a
name, and nothing behind it. Counting both as "machines" would spend the second kind's weakness on the
first kind's strength, in one number that looks the same either way. So the ledger prints two:

```
outside runs on record: 0 row(s), 0 login(s), 0 machine(s) -- nobody outside has run this yet
```

and once there are rows:

```
  3 of 4 row(s) point at a value anyone who has that machine can recompute; 1 did not name itself at
  all, and these two numbers are never added together
```

`ledger_split()` computes the two lists; the sentence is a print of that computation, not a claim laid
over it.

The desk also stopped letting a claim go half-checked where it can be fully checked. When a row claims
*this* machine, all three parts — the source, the place, the commitment — are held to what this machine
reads right now, and each mismatch is named separately:

> host=… is this machine's name but host_ev=…: reading registry here gives HKLM/SOFTWARE/Microsoft/
> Cryptography/MachineGuid

Before this round a row could carry this machine's name with somebody else's commitment and only the
pair rule would fire, which said "one of the two was edited" without saying which. Now the machine is
asked, and the answer is quoted.

Three new self-tests, 158 to 161: this machine's name with a source this machine does not use is
refused and the refusal names the source it does; this machine's name with somebody else's commitment
is refused with the recomputed value quoted; and a ledger holding both kinds of machine keeps the two
counts apart.

The limit does not move: for a machine that is not this one, the desk can check shape and self-agreement
(§95) but not the value, because it does not have the registry to read. What changed is that this is now
a counted, printed fact about the ledger rather than a caveat in a document.


CI caught the ninth round in a row that wrote a test about this machine: the round-93 case asserted that
the name did not come from the platform fallback, which is true here and false on a runner that has no
registry. The case now reads "the name came from the platform that answered, or the machine said plainly
it could not", and the round-96 case picks the source this machine does not use instead of assuming it
is `registry`. A test that only passes on the machine that wrote it is a test of the author, not of the
rule; the fallback path was run here by standing in for a machine that answers nothing, 161/161.

## §97 · A check that raised measured nothing

Round 96 learned this the hard way. The `ledger of outside receipts` check inside `diagnose/diagnose.py`
called `io.open` and the file had no `import io`. Every run raised `NameError`. The summary counted the
row as `UNKNOWN` and printed `9 of 10 checks pass` -- a sentence that reads like one weak answer and was
in fact one absent question. Six rounds of "nobody outside has run this" were guarded by a check that
had never opened the file.

`UNKNOWN` is a result: the check was asked and could not answer. A raise is not a result. Round 97 adds
a fourth word, `BROKEN`, and four rules around it:

- an exception inside a check is recorded as `BROKEN`, and its detail says the row is not a reading of
  the repository (a real `UNKNOWN` keeps its own word -- there the check was in fact asked);
- a `BROKEN` row becomes a finding at **P0** whatever the check is about: every other priority judges
  how bad a finding is, and a check that never ran has no finding, only a hole;
- the headline counts it apart, in words that cannot be read as a pass rate: `1 check(s) raised and
  measured nothing`;
- `--check` refuses the report outright (`BROKEN <check> raised and measured nothing, so it is not a
  reading`), and the rendered report grows a section saying the same thing next to the table.

The drill: `raise RuntimeError("drill: this check never ran")` inserted into `c_modules`, then
`--write` and `--check`. The headline read `8 of 10 checks pass; 2 open finding(s), 1 of them P0;
1 check(s) raised and measured nothing`; the registry carried `GAP-76F1D8 / P0 / BROKEN` with a remedy
that says the sentence has never been tested; `--check` exited 1 naming the row; the file was restored
byte-identical (`restored bytes identical: True`) and the run went back to `10 check(s), one gap, 0 problem(s)`. Self-test 7 → 12.


## §98 · A finding that never moves

`GAP-8E750B` -- "nobody outside has run this" -- has been on the list since round 91 and said exactly the
same sentence in every report. Nothing distinguished it from a gap that had appeared an hour ago: both
were one row in one table. A finding that is listed, unchanged, for six reports is either not being
worked on or not being read, and the report could not say which, because it did not know how long.

`diagnose/gap-age.json` now holds, per gap id, when it was first seen, when its evidence last changed,
how many reports have carried it, and for how many of those it has said the same thing. The backlog grows
an `observed` column that reads `6 time(s), same wording since 2026-11-01`, and a sentence under the table
naming every gap at or past the threshold (six).

Three limits are written into the same paragraph rather than left for a reader to discover:

- `observed` counts **reports, not days** -- a round can write the report more than once, so the number
  is a lower bound on how long the finding has stood. A count that looks like a duration and is not one
  is the kind of number this repository exists to refuse;
- the age is evidence, not a gate: a stale gap still does not fail `--check`, because "this has not
  moved" is a fact about the maintainer's attention, not about the tree;
- a gap that changes its wording resets the count (`same_for` returns to 1) and keeps its first sighting,
  so a finding that is being worked on stops being stale the moment its evidence moves.

The drill: `GAP-8E750B`'s record was set to five observations dated 2026-11-01, then `--write` ran. It
printed one line naming `GAP-8E750B` as having said the same thing for six reports, the backlog carried
`same wording since 2026-11-01` and the "counts reports, not days" line. The file was restored.

Reading is not observing: `--check` recomputes the diagnosis to compare it with the files on disk, and a
read that counted itself as an observation would make every check disagree with the last write by
exactly one. The first version did that and was caught in one run; `age_gaps(..., advance=False)` is the
branch that fixes it, and a self-test now holds it. Self-test 12 → 19.

## §99 · Who else could count

Round 98 gave every finding an age. Every number in that age was typed by `diagnose/diagnose.py` about
itself, and a reader had no second opinion about any of it: the count of reports, the same-wording count,
the two dates, the digest. This round is that second opinion, and it is written the way
`offline_verifier/check-answer.py` is written -- standard library only, no import from this repository,
no git, no network, no page.

`offline_verifier/check-age.py --tree . --gap GAP-8E750B` reads three files a tree ships
(`diagnose/gap-age.json`, `diagnose/capability_gap_registry.json`, `diagnose/improvement_backlog.md`)
and judges thirteen facts: the age file parses; it names a threshold that is a whole number of at least
one; the gap is in the file; the gap is a row in the registry this tree ships; **the record's digest is
`sha256(check|evidence)[:16]` of that row**; the record names the check the row names; both dates parse;
the last change is not before the first sighting; the counts are whole numbers of at least one; the
same-wording count does not exceed the observations; the page carries a row; the row says "same wording
since" exactly when `same_for >= stale_after`; and it dates that sentence the day the record does.

Two of those are worth naming. The digest makes the age belong to a row that is *in this tree*: an age
record carried over to a tree whose finding has different evidence is refused, because the digest follows
the evidence. The stale sentence makes the page and the record answer to one rule: a page that calls a
fresh finding stale, or says nothing about a stale one, or dates it on another day, is a contradiction
inside one archive.

**What it cannot recompute, it will not pass.** A tree ships one diagnosis report, so a count of six
reports cannot be re-derived from the bytes -- only the arithmetic applied to six can be. The first
version of the tool printed PASS for that, and the drill showed why that was wrong: the count was raised
from six to forty and the backlog page rewritten to say forty, and every fact the tool could judge still
held. A green line over a number it never measured is the exact failure the rest of this archive exists
to refuse. So the verdict has a third word. `PARTIAL` means every checkable fact held and the number in
the middle of them was not one of the checkable facts; it exits 3, and the receipt carries
`count=not-in-these-bytes` so that a reader who pastes the line back carries the limit with the number.

The drill, on the real files. With `GAP-8E750B`'s digest replaced by `deadbeefdeadbeef`, one refusal and
exit 1. With the count raised to forty and the page rewritten to agree, zero refusals and **verdict
PARTIAL, record 40** -- the tool saying, in its own output, that it could not reach the number it was
asked about. Both files were restored and hashed back to their original bytes.

**The gate.** A new station, "an age can be recomputed, and the count it cannot reach is printed", runs
the self-test (21/21), scans the tool for network and repository imports, requires the verdict on this
tree to be PARTIAL with `count=not-in-these-bytes`, and requires a copy whose every digest was replaced
to be refused. A future version that prints PASS over an uncounted number fails the battery rather than
shipping a greener line.

**What this still cannot say.** That six reports were ever written. That the finding is worth fixing.
That an old finding is wrong -- only that it is old. Three of those sentences are printed by the tool
itself, in the block after the facts, because a limit a reader has to discover is a limit that will be
mistaken for a pass.

## §100 · A report somebody else can carry

The gate has had two exits since round 21: carry the run's report into the tree, or write the station down
as waiting. Round 99 took the second exit twice in one round, and the reason is not laziness. Carrying
meant retyping a fifty-kilobyte JSON that nobody could check, so the only honest thing to do with a
laptop was to admit the gap. The workflow had been printing the report's bytes and their digest for a
dozen rounds -- the comment beside that block says "a transcription that can be checked against the
digest it printed is not a transcription" -- and no command read them back. A digest printed for a reader
who never comes is a decoration.

`stations/carry.py` is that reader. `--run <id>` fetches a run's log, takes the last report the log
prints, decodes it, hashes it, and compares the hash with the digest printed on the line above. Then it
refuses unless every one of these holds: the report names **this** run; `tree_dirty` is `false`; the ref
is `refs/heads/main`; the tested commit exists in this repository; that commit is behind HEAD; and the
report answers **every** station `acceptance.py` asks of a CI run, read out of the source and not out of
a report.

That last clause is the one that makes the tool a gate rather than an errand. Without it, "carry the
report" would be cheaper than answering the station that was added, and the pressure that produced round
21 -- a battery that grows while the archived report does not -- would return through the new door. With
it, carrying a report is only possible after a run has answered everything, so the shortcut and the long
way arrive at the same place.

**The half that was missing.** The workflow printed the JSON only. `schema_check.py` reads the markdown,
so a tree with a carried JSON and a stale markdown would describe itself in one format and contradict
itself in another. This round added `ORB-REPORT-MD sha256= / base64=` beside the existing pair, and the
tool refuses a log that carries one half: half a report is not the report.

**On a real run, before it could be used.** The green run 48994497121 carries the JSON and no markdown,
because it predates the workflow change. Run against it, the tool reads the log, verifies the JSON's
digest, matches the run id, finds the commit behind HEAD, counts seventy-two stations answered -- and then
refuses, naming the missing half:

```
REFUSED (1):
 - this log prints no markdown report: without ORB-REPORT-MD sha256= / base64= the two files cannot be
   carried together, and half a report is not the report
orb-report-carry v1 run=48994497121 commit=none stations=0 json=none md=none refused=1 verdict=REFUSED
```

The receipt is the point: a refusal prints its own line, so a reader who keeps the line has the reason
and not only the absence.

**The gate.** A new station, "a run's report can be carried into the tree, and a shorter one cannot",
runs the tool's fifteen self-checks, requires the workflow to print both halves under their own tags,
requires the tool not to import the network at module scope -- a saved log must be readable offline --
and then feeds it two real files: a report answering two stations this tree does not ask, which must be
refused in the words "must not be cheaper than answering", and a log with the markdown half removed,
which must be refused by name.

**What this still cannot say.** That the log
was not edited between the run and the carry -- the digest covers the bytes, not the transport. And that
the commit it names is the one CI actually checked out, beyond what the binding block says about itself.
Those two limits are printed by the tool in its refusals, not summarised here as reassurance.

## §101 · A red report is refused, and the station that failed is named

Round 100's last paragraph listed the hole and did not close it: "a red run's report can be carried, and
the station count would still rise". That sentence was worse than it looked, because of something round 22
did for a different reason. The acceptance step wraps the battery in `set +e`, so the report is printed
whether the battery passed or failed -- a red run leaves a **red report** in its log, with the failed
stations marked `FAIL`. Round 100's tool checked seven things about identity: these bytes, this digest,
this run, this commit, this branch, a clean tree, and enough stations. It never read `ok`. So the one
report nobody should carry was the one it would carry most willingly: a full-length report whose stations
were there and whose verdict was red.

The three refusals this round adds:

* **any station without a PASS.** *"the report is a run that did not pass: 8 of 73 station(s) carry no
  PASS (lifecycle increment [FAIL]; a report can be corrected without erasing it [FAIL]; audit describes
  the run [FAIL] (+5 more)). A carried report says this tree's stations were answered; a red run answers
  none of them, and carrying it would turn a failure into a record."* A station that is neither pass nor
  fail -- `ok` is `null`, which the battery writes for a station it could not reach -- is refused by the
  same sentence, because a shrug is not an answer.
* **a count that disagrees with its rows.** `passed`, `failed`, `total` and `answered_not_a_boolean` are
  the numbers a reader quotes back (`73 of 73`). A report whose rows say sixty-five passed and whose
  `passed` says sixty-nine has a verdict nobody computed, and the count is the part that gets copied into
  a commit message.
* **a report that counts nothing.** Three of the four fields absent is not a smaller report, it is a
  report whose summary was never written.

The `answered_not_a_boolean` field is a list of rows in the current writer and a number in older copies;
the tool reads both, because a refusal that fires on a format change is a refusal about the wrong thing.

**On the real red run.** Run 49006987101 (commit 2b3f8e4e) failed three stations of the battery that
round 100 left red, and its log carries a printed report with 65 passed and 8 failed. Fed to round 100's
tool that report is carried: the digests match, the run matches, the commit is behind HEAD, and seventy-
three stations are answered. Fed to this round's tool:

```
REFUSED (1):
 - the report is a run that did not pass: 8 of 73 station(s) carry no PASS (lifecycle increment [FAIL];
   a report can be corrected without erasing it [FAIL]; audit describes the run [FAIL] (+5 more)). A
   carried report says this tree's stations were answered; a red run answers none of them, and carrying
   it would turn a failure into a record
```

**The gate.** The station now runs nineteen self-checks, and the two new ones are the two shapes that
matter here: a report whose second station is flipped to `FAIL` with the counts moved to match (it must be
refused and the station named), and a report that miscounts its own rows without any station failing (it
must be refused for the count). The station also feeds the tool a red fixture in its own temporary log,
because the self-test of a tool that only refuses what its author typed is a test of the author.

**What this still cannot say.** Whether a green report's *details* are true -- the tool reads `ok`, not
the sentence beside it. And it cannot tell a report that was red and got edited to green from one that was
green: the digest covers the bytes as printed, so the question becomes whether the log is the log, which
is the transport limit §100 already named.

## §102 · A green report under whose rules?

§101 closed the door on red reports and left a smaller door open beside it. A report can be green and still
be an answer to a question this tree stopped asking. `acceptance.py` already names the rules a run applied
-- `binding.rule_version`, a hash of the three files that hold them (`acceptance.py`,
`requirements/requirements.json`, `governance/rule_changes.json`), because a hand-kept version number is a
second thing to forget. That name was written and never read: round 100's tool checked the run, the commit,
the branch, the tree and the count, and no part of it asked which rules the count was reached under.

So `73 of 73` could be a true sentence about a battery nobody runs any more. The station list grows almost
every round; a report carried from three rounds back answers the names it was asked, and if the tree still
asks those names the count still matches -- which is exactly how a station quietly stops being asked twice
over: once by growing the list faster than the report, and once by carrying an old report whose list was
shorter.

The three refusals this round adds:

* **no rules named.** `binding.rule_version` missing or not `rules-<8 hex>`: *"the report does not say which
  rules it applied ... a verdict without the rules it was reached under is a number with no subject."*
* **rules the named commit does not contain.** The version is recomputed from `git show <commit>:<path>`
  over the same three files and compared: *"the report says it ran rules-713411cc and the commit it names
  (2b3f8e4e…) hashes to rules-…: the run applied rules that commit does not contain, so the claim is not
  about those bytes."* This is the shape a hand-edited report takes when somebody fixes the version to
  match the tree.
* **rules this tree has moved away from.** When the commit is honest and the tree has since changed one of
  the three files: *"this tree's rules have moved since that run: the report is green under
  rules-713411cc, and this tree asks under rules-765e22d6. A green report under older rules answers
  questions nobody is asking now, so it is not carried -- re-run and carry that."*

The two latter faults are named separately because they are different faults and a reader told only "not
this tree's" cannot tell a liar from a stale file. A report whose commit is not a sha at all is refused once
-- about the commit -- and not scolded a second time about rules it never mentioned; one fault named twice
reads as two.

**On a real run.** Run 49017542562 (commit 4b63a1ed, the round-101 push) is green and carries: 73 stations,
`refused=0`. Run 49006987101 -- the red run §101 used -- now gets both sentences at once, because it is red
*and* older than the current rules:

```
REFUSED (2):
 - the report is a run that did not pass: 8 of 73 station(s) carry no PASS (…)
 - this tree's rules have moved since that run: the report is green under rules-713411cc, and this tree
   asks under rules-765e22d6. A green report under older rules answers questions nobody is asking now,
   so it is not carried -- re-run and carry that
```

**The gate.** The station's self-test is 23 checks now; the four new ones are: a report with no
`rule_version` refused, a report naming a version its commit does not hash to refused with both versions
printed, a report green under rules the tree has moved away from refused as stale with the tree's version
printed, and a report whose commit is not a sha refused once and only once. `rules_at()` is a second
implementation of `acceptance.py`'s hash on purpose: two implementations that agree on this tree and on
`HEAD` are a check on each other, and the numbers printed above came from both.

**What this still cannot say.** The report in *this* tree had the same fault until round 103, which took the
whole chain (see §103): `acceptance_report.json` was measured at 4f12f5ea under `rules-713411cc` while the
tree asked `rules-765e22d6`. It is re-made from the run of the commit round 103 pushes, so the two versions
now agree -- and `preflight.py` prints both of them on every run, so the next time they part it is said out
loud instead of discovered.

## §103 · The tree's own report has to pass the same gate

§102 ended with an admission that made the round uncomfortable: `stations/carry.py` refused a report green
under rules the tree had left, and the report in the tree was exactly that. Carrying the newer run over it
broke four of `diagnose.py`'s checks at once, so §102 tried, saw the four, and reverted. This round does what
that round said it would, and it is mostly a chain rather than a decision:

```
carry --run 49020455913 --write     73 stations, refused=0
reports/report.py --make            73 cases, summary PASS, level E2
reports/sign.py --sign              ed25519:658a2ae150e0cbd5
cite/cite.py --anchor               DigiCert 2026-12-12T20:17:14Z, cfd835ec8c16
release/stamp.py --emit             token under policy 2.16.840.1.114412.7.1
reports/report_zh.py --render       73 cases, 0 problems
reports/lifecycle.py --republish    R1 ALTERED bd6196612c4b -> cfd835ec8c16, with the reason recorded
audit.py --write                    6 files under audit/ from 73 stations
trust/trust.py --render             22 capabilities, 21 limitations
diagnose/diagnose.py --write        the checks re-run against the new report, 0 problems
```

The order is not a preference: each step reads the previous one's output, and the lifecycle step refuses to
run without a reason that says why the bytes changed. The reason written into `reports/lifecycle.jsonl` is the
honest one -- the old bytes were the numbers of a battery this tree has left -- and it is a record rather than
a quiet overwrite.

**The gate this round adds.** `preflight.py` now reads `binding.rule_version` from the report in the tree and
prints both versions on every run:

```
acceptance_report.json answers 73 of the 73 station(s) a CI run asks, in a report written by run 49020455913;
0 registered as waiting on the next run; 1 local-only station(s) are outside the comparison; 0 problem(s);
the report was measured under rules-45354e95 and this tree asks rules-45354e95
```

A report that names no rules is refused there, in the same words `stations/carry.py` uses. A report from
older rules is *not* refused -- the tree is allowed to hold an older battery's numbers, and
`stations/unanswered.json` is the honest way to say a re-run is owed -- but the sentence ends with "the rules
moved, so these numbers answer an older battery and a re-run is owed", printed on every run, so the distance
cannot be discovered later as a surprise. `preflight.py`'s self-test went from 16 to 19 checks: a report that
names matching rules passes, one that names none is refused, and one from older rules carries both versions
out so the page can print the distance.

**What this still cannot say.** Whether the re-made report's cases are true. It says what a workflow run
produced; the run is the evidence, and the only thing standing behind it is the log, which is §100's oldest
limit. And the chain above is still run by one person on one machine: the four breaks §102 hit would have
been found by anybody, but nobody else has run it.

## §104 · The version is not the answer; the file that moved is

Round 103 taught the tree's own preflight to say which rules its report was measured under. On the tree it
printed two versions that differed, and that was the end of what it could say: `rules-713411cc` against
`rules-765e22d6` tells a reader *that* something moved, not *what*. A number that only says "not the same"
leaves the reader to trust one hash against another, which is the same act of faith the rule version was
supposed to remove.

The report already carried the three digests -- `binding.rules` is a row per file, written by the same
`rules_block()` that computes `rule_version`. Nothing read them. This round the policy is:

1. The rows must be the three files this tree's rules are made of, in that order. Anything else is refused
   as rows for the wrong objects rather than compared.
2. The rows must hash back to the version printed. A report whose version does not follow from its own rows
   is refused, not compared: it cannot say which battery it came from, so it cannot be one of two.
3. When the versions differ, the file that moved is named with both digests, and the files that did not move
   are named as well.

On this tree, before the round's chain was re-run:

```
$ python3 preflight.py --check
acceptance_report.json answers 73 of the 73 station(s) a CI run asks, in a report written by run
49020455913; 0 registered as waiting on the next run; 1 local-only station(s) are outside the comparison;
0 problem(s); the report was measured under rules-45354e95 and this tree asks rules-d79fdf54 -- the rules
moved, so these numbers answer an older battery and a re-run is owed; the difference is in
requirements/requirements.json (the report hashes d951278ee16c, this tree hashes 2b59413f1429);
acceptance.py, governance/rule_changes.json did not move
```

That line is a true reading and it is worth reading twice: the station code did not change, the governance
log did not change, and one row was added to the requirements file after the report was made. A reader who
sees the filename knows what kind of change it was without opening anything; a reader who sees only
`d79fdf54` against `45354e95` cannot.

Self-test 19 -> 26. The seven new checks are the ones a version number cannot make: rows that hash to their
version pass with nothing named as moved; one moved file is named with both digests and the other two are
named as still; two moved files are named in the order the rules are made of; a version that does not follow
from its rows is refused; rows for the wrong files are refused by name; two rows where the rules are three
files are refused; and a report from before the rows existed is compared by version rather than refused for
what it never had.

**What this still cannot say.** Which *change* in the file moved it. A digest names bytes, not intent: a
reformatted requirements file and a new requirement produce different digests and neither sentence says
which. That is the next honest distance, and it is why `governance/rule_changes.json` exists beside the
requirements file -- the two together could say "the bytes moved and no rule change was registered", which
is a contradiction worth refusing.

## §105 · A move that is visible is not yet a move that was answered for

Round 104 could name the rule file that moved. On this tree it named `requirements/requirements.json` and said
`acceptance.py` and `governance/rule_changes.json` did not move -- which is the difference between a hash to be
trusted and a file to be opened. It was still not an answer to the question a sceptic actually asks: *did
anybody write down why?*

`requirements/requirements.json` was not in the governance register. The register declared exactly one rule,
`uc30`, and refused that file changing without an entry; the requirements file -- the rows every count in this
tree is read against -- could be edited with nothing written anywhere. Round 104's own reading made that
concrete: the drift named the file, and nothing in the repository said whether the change had a reason.

The round has three parts.

1. **The register can hold a rule declared later.** `governance/rule_changes.py` allowed only the first entry
   of the whole file to start from nothing (`i != 1`), which made adding a second rule impossible without
   inventing a history for it. The rule is now per rule: a rule declared later may start from nothing once,
   and the same rule starting from nothing a second time is refused. Self-test 7 -> 9.
2. **The requirements file is a governed rule.** `rules.requirements` declares its path, the semantics id
   `orb-requirements/1` and what it decides ("which outcomes the tree promises and which file answers each of
   them"). `RC-0002` registers the bytes as they stood, with `affects: ["none"]` and a basis that says why no
   report moved on account of it.
3. **preflight reads the register beside the drift.** For each moved rule file it now prints one of three
   things: `the move is registered as RC-nnnn` when the tree's bytes are the bytes the newest entry records;
   `no governance entry records these bytes` with both digests; or `no governance entry covers it at all, so
   nobody has written down why`. Self-test 26 -> 31.

The gate bit immediately, twice, in the round that built it:

```
$ python3 governance/rule_changes.py --check
FAIL the rule register (1 problem(s))
  rule 'requirements' changed and nobody wrote it down: requirements/requirements.json hashes to
  e1cba06d08ab, the last entry recorded d0eb706a0a49
```

That was R159 being registered -- the row that describes this very reading. It needed `RC-0003`. Then the five
re-signs (R42, R73, R157, R158, R159) rewrote the same file's bytes, because a signature and its reason are
stored in the rows, and the register refused again at `62701aaed527`. That is `RC-0004`, whose whole content is the honest distinction: *a digest move is not always a rule
move.* The round's closing freeze added `RC-0005`, recording the bytes after the last signature. So one
round's work produced five entries: a starting point, the row that raised the bar, and two that say the
file moved without a single promise changing.

After the chain was re-run the tree reads:

```
0 problem(s); the report was measured under rules-<this tree> and this tree asks rules-<this tree>
```

with no drift sentence at all -- because the report was re-made from the run of the commit that carries the
register reading, so the three digests behind the version are the ones a reader will find.

**What this still cannot say.** Whether the reason written in an entry is a *good* reason. The gate checks
that an entry exists, climbs, names what it affects and runs to at least eight words; it cannot check that the
words are true, and an entry that says "needed for the next round" satisfies every structural test. That is
the next honest distance, and it is the reason the register now has to be read by a person, not only by
`--check`.

## Round 106 — the register is a bar too, and it cannot name its own bytes

Round 105 could print, about a file that had moved, `no governance entry covers it at all`. The last time it
printed that, the file was `governance/rule_changes.json`. The register governed the station code and the
requirements file and not itself, so the one edit that would make every other reason unverifiable -- an entry
rewritten after the fact, or an inconvenient one dropped -- was the one edit nothing would notice. Every
reason would still be present, and none would be checkable.

The obstacle is arithmetic, not policy. An entry that records the digest of the register's own bytes is
wrong the moment it is written, because writing it changes those bytes. Pinning the digest into a second
file only moves the question: that file then has the same problem.

So the register governs itself **by prefix**. An entry whose rule is `register` records the digest of the
entries that stood before it, canonically serialised -- one compact JSON object per entry, sorted keys, joined
by newlines. `--check` recomputes that prefix from the same file, with no git, no second copy and no
timestamp. Round 106 declares the rule (`orb-register/1`, starting at `1.0.0`) and writes `RC-0006` with the
prefix digest of `RC-0001`..`RC-0005`.

What the prefix catches is exactly the fault that matters. Appending a new entry leaves every earlier prefix
untouched, so ordinary work never trips it. Editing an entry, inserting one in front, or deleting one changes
the bytes every later entry was written on, and the register refuses to load:

```
the register's own entry RC-0006 records 4f8a1c02d3be for the entries before it,
and they hash to 91b7e0d55c34: an entry was edited, inserted or dropped after it was written
```

Three self-checks were added for the shape (a register that names its own prefix passes; an edited entry is
refused; an inserted entry is refused), and `preflight.py` learned to read the register's own path as governed
by prefix rather than by its file digest -- otherwise every round would report the register as moved with no
entry recording its bytes, which is now permanently true and permanently fine. Preflight's drift sentence for
that file reads:

```
governance/rule_changes.json moved and the move is registered as RC-0006 -- the register governs itself by
prefix, so its entry names the entries behind it rather than these bytes
```

**What this does not fix.** The prefix digest says *the entries have not changed since the last one about the
register was written*. It does not say the reasons in them are true, and it does not stop an author from
writing an entry and its reason in the same sitting. It closes the silent-edit door, not the plausible-sentence
door.

**The cost of this round, stated plainly.** The report chain needs a run produced *after* the rules settle,
and a run needs the tree pushed, and a push needs the census, and the census hashes the tree that contains the
report. So a round that moves the rules and then re-chains the report pays for two censuses. Round 104 paid
this and was flagged; round 106 pays it again and writes the second one down in `release/loop.py`
(`GRANDFATHERED[106]`) rather than letting the gate go quiet. A gate whose exemptions are written by the party
it gates is worth exactly as much as the sentence attached -- which is the same limit this round is about.

## Round 107 — the reason must name the reading it rests on

Round 105 gave every rule move a written reason and round 106 made the register answer for itself, and
neither looked at the reason's *content*. The only test was length: eight words. Eight words are cheap. A
person can write them having opened nothing, and the register would file that sentence beside entries
written by somebody who had the run, the report and the frozen tree in front of them. Both look the same in
the file, and the file is what a reader gets.

So every entry now carries a `reading`: a kind, an id, and one clause saying what the reading showed. Four
kinds, each resolved against an artefact in this tree rather than against the writer's word:

| kind | id looks like | what `--check` does |
| --- | --- | --- |
| `report` | `cfd835ec8c16` | looks for those bytes in `reports/lifecycle.jsonl` |
| `census` | `v295@c4294529` | looks for version 295 at commit c4294529 in `publish/ledger.jsonl` |
| `run` | `49058130301` | looks for the id in the acceptance report or an `outward/*.jsonl` log |
| `file` | `preflight.py@68b1f5d8c7cf` | hashes the file and compares |

An entry naming `run 99999999999` is refused by name: `no log in this tree mentions that run`. An entry
naming `preflight.py@deadbeefdead` is refused with the digest the file actually has. An entry with no
`reading` at all is refused as *resting on nothing a reader can open*. Self-test 10 → 13.

**The backfill paid for itself.** Nine existing entries had no reading, so all nine were backfilled -- and
the backfill edited the five entries that `RC-0006`'s prefix digest covers. Round 106's gate refused the
edit on the spot. The author of the gate had to rewrite the prefix digest it records, in the same commit
that added the demand. That is the gate working, and it is worth stating plainly: the only reason this
round could backfill at all is that the previous round left a check that could say *no*.

**What this earns, exactly.** That the writer had that artefact in front of them. Not that they read it
correctly, and not that the artefact supports the reason. A `census` reading is the weakest of the four --
naming the frozen tree a change was made on says nothing about whether the change was a good idea. The gap
between "the reading exists" and "the reading says what the entry claims" is the next honest distance, and
it is a semantic one, not a structural one.

**The standing cost, again.** A round that moves the rules and re-chains the report pays two censuses,
because the report can only be made from a run that exists after the rules settle. Round 106 wrote that in
`GRANDFATHERED[106]`; round 107 pays it again and writes `GRANDFATHERED[107]`. Two rounds in a row is no
longer an accident -- it is the design's fixed price for rounds whose subject is the rule files, and a
reader should treat the exemption table as a record of that price rather than as a list of leniencies.

## Round 108 — a citation nobody can open is worse than no citation

Round 107 gave every entry a `reading` and let it be one of four kinds, and one of the four was wrong in a
way that only shows to a stranger. A `census` reading named a frozen tree: `v296@ad17aa3d`. This checkout
carries `publish/ledger.jsonl`, which records that such a census existed, and `publish/inventory.json`, which
is the census *now* -- one tree, replaced every round. So the citation pointed at something a reader can
confirm happened and cannot open. That is worse than an entry admitting it rests on a sentence, because it
looks sourced.

The kind is gone. Three remain, and each resolves to bytes the tree actually holds:

| kind | what `--check` opens |
| --- | --- |
| `report` | the lifecycle log's line for those report bytes |
| `run` | the acceptance report, or an `outward/*.jsonl` log that mentions the run |
| `file` | the file, hashed now, compared with the digest the entry names |

Eleven entries were re-pointed: the nine that named a census now name the report the tree carried on the day
they were written (`0f358444b796`, `fa87089851fc`, `0dcb83e3ca2f`), and `RC-0001` still names
`uc30/check_uc30.py`, which has not moved. The re-point rewrote the five entries `RC-0006`'s prefix digest
covers, so the round-106 gate refused the edit a second time -- the second round in a row where the repair
of the reasons had to answer to the check that guards them.

A census citation is now refused in words rather than by a code:

```
names census v296@ad17aa3d, and a census is a picture of one tree -- this checkout keeps only the newest,
so the citation cannot be opened by the reader who receives it
```

**What this round is, honestly.** It is a retraction. Round 107 shipped a kind and called it the weakest of
the four; round 108 tested that weakness against the person the register is written for and found the kind
had to go. A register that can only add checks would be a register that never learns, so the entry that
records this is `RC-0012` and the requirement that binds it is `R162`, and both say *removed*, not *added*.

**What is still true of the three remaining kinds.** Each proves the artefact existed and can be opened. None
proves the writer read it correctly, and none proves the artefact supports the sentence beside it. `file` is
now the strongest, because it can be re-hashed by anyone with the checkout; `report` is the most useful,
because a report is what a reader came for. The distance left is between *openable* and *true*.

**The price, fourth time.** Four consecutive rounds with two censuses each, `v298` and `v299` this time, and
`GRANDFATHERED[108]` says what the table has become: the cost of repairing the reasons is the same as the
cost of adding one, because a report can only be replaced by a run made after the rule bytes settle.

## Round 109 — the number beside the citation has to come from it

Round 108 made every reading openable. Openable is not the same as agreeing. A sentence could name a
lifecycle line that exists -- `0dcb83e3ca2f`, seq 313 -- and then put a figure beside it the line does not
hold: *the report answers 424242 stations*. The line opens, the sentence lies, and every check up to round
108 passed, because they inspected the door and not what was written on it.

The rule now: a reading sentence must carry at least one number of two digits or more, and **every** such
number must appear in the bytes the entry cites -- the lifecycle lines holding that report digest, the run
logs, or the file itself. A sentence with no figure is refused because it can disagree with nothing.

```
RC-0003: the sentence says 'the same lifecycle seq 311 line, unchanged by the round that raised R159',
and 0f358444b796 does not hold 159 anywhere in the bytes it names
```

That refusal is not hypothetical. It fired on **my own** rewritten sentence when the rule went in: `R159`
is a requirement id, and requirement ids are nowhere in the lifecycle line it cited. The figure had to be
taken out, not argued for. The same happened to `R161` in `RC-0010`. Two sentences in one sitting, caught by
the check they were written to satisfy.

**All thirteen entries were rewritten** so each number comes from its own citation:

| entries | number carried | where it comes from |
| --- | --- | --- |
| `RC-0002`..`RC-0005` | `311` | the `seq` of the lifecycle line holding `0f358444b796` |
| `RC-0006`..`RC-0010` | `312` | the `seq` of the line holding `fa87089851fc` |
| `RC-0011`..`RC-0013` | `313` | the `seq` of the line holding `0dcb83e3ca2f` |
| `RC-0001` | `256` | the checker's own body, which is the sha256 checker |

**What this buys, and what it does not.** A reader can now do two things in one pass: confirm the reading
opens, and confirm the sentence's figure is in it. What is still unproven is that the figure *means* what
the sentence claims -- `seq 313` is a sequence number, not a station count, and the check cannot tell
whether "seq 313 holds these bytes" is a fair description of a line whose `why` says something else. What
it can tell is that a writer who invents a figure gets refused by name, with the figure printed.

**The price, fifth time.** `v300` and `v301`. `GRANDFATHERED[109]` says what the repetition means: rule,
then run, then report, then census -- the order this tree insists on puts the census last, so any round
that touches a rule pays two freezes.

## Round 110 — a reason that can be false is not a reason

Round 109 made the sentence carry a number from its citation. A number is not an assertion. `seq 313` is in
the line, the word *bytes* is in the line, and a sentence can join them any way it likes: *seq 313 holds
these bytes* passes the figure check and says nothing the record can refuse.

So the reading is now a query. Where it names a record -- a lifecycle line, which is JSON holding the
report's digest, or `acceptance_report.json` -- the entry must carry:

```json
"claim": {"field": "seq", "op": "==", "value": 313}
```

`--check` parses the record, takes that one field, and compares. Two operators, `==` and `startswith`. A
field the record does not hold is refused **with the fields it does hold**; a mismatch prints both values.
A record reading with no claim is refused too: prose fits any record, which is why it is worth nothing.

```
RC-0014: the claim says seq == 999, and the record it cites holds 313 -- a number beside a citation
has to be about that record
```

**Why a file reading is exempt, and why that is not a loophole.** A file reading's `id` already *is* the
digest of its own bytes; `file` means "this file hashes to this". There is nothing left to query, because
the identity and the assertion are the same object. `RC-0001` therefore keeps its sentence and no claim.
The exemption is written into `R164` so that a reader can check the asymmetry is deliberate rather than
forgotten.

**Thirteen claims, all `seq`.** `RC-0002`..`RC-0005` claim `== 311`; `RC-0006`..`RC-0010` claim `== 312`;
`RC-0011`..`RC-0014` claim `== 313`. Each equals the `seq` of the lifecycle line holding the digest that
entry names -- which is what the sentence was already saying in prose, now said in a form that can fail.

**What this finally buys.** A stranger can now falsify a reason without reading the writer's mind: parse the
line, read `seq`, compare. Before this round the only way to disagree with an entry was to disagree with its
prose. After it, there is a field whose value either matches or does not.

**What it still does not buy.** The claim is one field chosen by the writer. `seq == 313` is true and it is
not evidence *for* anything; it is a receipt that the line was opened, at the exact point the sentence says
it was. A writer who wants to look scrupulous can pick a field that is trivially true. What this round
removes is the free sentence, not the free choice of field.

**The price, sixth time.** `v302` and `v303`. `GRANDFATHERED[110]` now says the thing plainly: rule, then
run, then report, then census -- the report cannot precede the run, the census cannot precede the report,
so a round that touches a rule pays twice.

## Round 111 — the field is not the writer's to choose

Round 110 gave each record reading a claim and, in its last paragraph, named the hole: the writer picks the
field, so the writer picks one that is trivially true. `seq == 313` is true of the line and proves nothing
but that the line exists. This round closes it the only way that works: the field is fixed by the kind of
record.

| kind | the one claim allowed |
| --- | --- |
| `report` | `sha256 startswith <the digest the entry already names>` |
| `run` | `run_id == <the run the entry already names>` |

A claim on any other field, with any other operator, or whose value is not a prefix of the digest it cites,
is refused. The value is tied to the id deliberately: a true claim about a *different* record is still a
false citation, and tying the value to the id makes that impossible rather than unlikely.

```
RC-0002: a report reading can only claim sha256 startswith <digest>; the field is not the entry's to
choose, because the free choice is how a writer picks a field that is trivially true. Got seq == '313'
```

**Thirteen claims replaced.** Every report entry now asserts that the lifecycle line it cites carries a
`sha256` beginning with the very digest the entry names. That is not a receipt that the line was opened; it
is the citation checking itself. If somebody edits a line to swap the digest, the claim fails with both
values printed.

**And one error of this tree's own, recorded rather than patched.** Round 110 wrote that its self-tests went
from 17 to 20. The file it committed had 23. The number was the previous round's, carried forward by the
hand that wrote it — and nothing here compares a sentence in `requirements/requirements.json` with a count
anywhere, because the figure rule of round 109 reads the register's reading sentences and not the
requirements file's prose. Two changes follow from that, and only one of them is a rule:

- `R164` is left exactly as written, and `R165` records that it is wrong, with the commit that contradicts
  it. A row that says what was claimed is worth more than a row that says what should have been.
- The count of self-tests is printed by `--selftest` and no longer stated by a writer in this section.

**What this buys.** A citation now checks itself: the claim's value must be the digest the entry names, and
the record must agree. The remaining freedom is gone -- a writer cannot choose a cheap field, because there
is only one field. What is still not checked is whether the digest in the lifecycle line corresponds to the
*report file* in the tree; that link is the chain's job, and it is checked elsewhere by digest, not by an
entry.

**The price, seventh time.** `v304` and `v305`. `GRANDFATHERED[111]` says the mechanism is unchanged and
now the least interesting part of the entry: rule, then run, then report, then census.

## Round 112 — the log is compared with the file, once

Rounds 106 to 111 built a citation that checks itself. Every one of those checks reads
`reports/lifecycle.jsonl`, and that log is a record the same hand writes. A line can declare
`sha256:<x>` for a report whose bytes are `<y>`; every entry still passes, because every entry reads the
line. Round 112 puts the first comparison between the record and the thing it describes.

If a line is the **newest** for its report, the digest it declares must equal the digest of
`reports/<report_id>.json`, computed on the spot:

```
the newest lifecycle line (seq 317) says ORB-REPORT-0001 hashes to 000000000000, and
reports/ORB-REPORT-0001.json hashes to 3e1e56bd75cc -- the log and the file disagree,
and every citation in this register reads the log
```

Older lines are left alone, and that is a decision rather than an omission: an older line describes bytes
that were replaced on purpose, and a log that agreed with today's file would not be a log. The rule is
narrow and it is the first of its kind here -- it holds only for the line whose `seq` is the maximum.

**The negative case is built, not hoped for.** `--selftest` copies the report and the log into a temporary
directory, replaces the newest line's digest with sixty-four zeroes, and asserts the refusal. The tree under
test is copied, doctored and judged; the working tree is never edited to prove a point.

**What this buys, and what it still does not.** A reader can now ask a question that no earlier round could
answer: is the digest in the log the digest of the file? Before this round the answer was "the log says so".
What is still not compared is the report's *content* against the stations it claims to answer -- the 73
verdicts in `reports/ORB-REPORT-0001.json` are checked by the chain (`report.py --check`, `converge`), not by
this register.

**The plan noticed first.** `converge.py --check` refused the round twice: the register now names
`reports/lifecycle.jsonl` and carries a write mark, so the render plan asked which step renders it.
Neither does, and the honest answer is not a new step: `NOT_A_RENDER` gained one entry saying the
register compares the log with the file, writes nothing into the tree, and that its only write is the
doctored copy `--selftest` builds in a temporary directory. A gate that has to be answered in prose is
a gate that was read.

**The price, eighth time.** `v306` and `v307`, and `GRANDFATHERED[112]` is the shortest of the eight: the
mechanism is a fact about the order, not about the round.

## 113 · The numbers the report prints are the run's numbers

Round 112 built one comparison between a record and the bytes it describes. The report that came out of it
was still, in the one place that matters most to a reader, testimony about itself: it printed `summary: PASS`
and carried 73 cases, and no line in this tree held either number against the run whose id it names. A
report that called one case FAIL and still said PASS would have passed every gate above.

So the same register gains a second comparison, one notch further out. `report_count_problems(root=None)`
reads the newest report -- found through `reports/lifecycle.jsonl`, the same door round 112 uses -- takes
`run_id` from it, and reads `acceptance_report.json`. If the two name different runs, the answer is a
refusal with a reason, not a pass: a count taken from another run is the count of another run. If they name
the same run, three things are compared against the run's own arithmetic: the number of cases, the number of
cases whose `result` is PASS, and the summary word. The last one is the interesting one, because it is what a
human reads first: PASS in the summary with 72 of 73 cases passing is a word ahead of the count it stands for,
and a summary that says anything else while all 73 passed is a word behind it.

Two negatives, both built in a temporary copy of the tree: one case flipped to FAIL is refused by the count
("one of the two counts was written by hand"), and a report whose `run_id` is changed to 0 is refused by the
run ("a count taken from another run is the count of another run"). `--selftest` is 26 -> 29.

What this buys: a stranger holding the archive can check a report's headline numbers with `jq` against the
run that produced them, without trusting `reports/report.py`. What it does not buy: that the 73 stations were
the right stations to run, or that their verdicts are right -- that is still the chain's, and the boundary is
written here so the next round does not have to rediscover where it is.

**The price, ninth time.** `v308` and `v309`, and `GRANDFATHERED[113]` is the shortest of the nine: the order
is the cost now, not the decision.
