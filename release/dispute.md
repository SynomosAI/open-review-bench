# Disputing a reading

Any reading in this repository is one line:

    orb-read <commit> <root> <digest16> <count>

If you can make that line come out differently, you have found something. Do not open an issue asking
whether the number is right — recompute it and send the four values you got.

## What to run

    git clone --quiet https://github.com/SynomosAI/open-review-bench && cd open-review-bench
    git log <commit> --pretty=%H > ids.txt
    python3 -c "import hashlib;ids=open('ids.txt').read().split();print(len(ids), hashlib.sha256(chr(10).join(ids).encode()).hexdigest()[:16])"
    git rev-list --max-parents=0 <commit>

That prints the count, the digest and the root. If any of them differs from the credential, the
difference is the dispute.

## What to send

Four labelled lines, the way you would write them into an issue:

    who: your name or handle
    credential: orb-read <commit> <root> <digest> <count>
    recomputed: <count> <digest> <root>
    ran: <the commands you ran, on one line>

Then, with this repository checked out:

    python release/dispute-intake.py --file draft.txt            # checked, nothing written
    python release/dispute-intake.py --file draft.txt --append    # filed
    python release/dispute.py --render                            # the state counts it

The intake refuses a draft for a reason it names: a missing label, a credential that is not five tokens,
a digest that is not the width the rule in `release/reading-spec.json` names, a count that is not a
number — and, most usefully, a recomputation that agrees with the credential. If your numbers are the
same numbers, you have confirmed the reading rather than disputed it, and the tool says so instead of
filing a line that argues nothing.

Behind it, the ledger is still plain JSON, one line per dispute:

    {"on": "YYYY-MM-DD", "by": "<your name or handle>", "credential": "orb-read ...",
     "claim": "<which of the four values you got, and what you ran>", "status": "open"}

`release/dispute.py --render` will then refuse to write "no open dispute": it counts what the ledger
holds and says so in `release/dispute-state.json`. When the disagreement is resolved — by a correction or
by a demonstration that the original was right — the same line is edited to `"status": "settled"` with
the reason in `claim`. The line is never deleted; a dispute that vanishes is not a dispute that was
answered.

## How it gets answered

Settling is not editing a line. `release/dispute-answer.py` is the only path, and it writes five fields a
plain edit would not:

    python release/dispute-answer.py --list
    python release/dispute-answer.py --credential 278e03b6 --by "your name" --why "why you settled it" \
        --led-to <commit>:<path>          # you corrected something: point at the change
    python release/dispute-answer.py --credential 278e03b6 --by "your name" --why "..." \
        --acknowledged-only "why nothing needed to change"     # nothing to fix, and you say so
    python release/dispute.py --render

The settled line keeps the original claim, its author and its date, and gains `answered_by`, `answered_on`,
`answered_as_of` (the reading the answer is about), `why`, `claim_sha256` — the digest of the claim as it
was when answered — and `led_to`, which is either `{"commit": …, "file": …}` or `none: <a sentence>`. The
commit is checked against git: it has to exist, and it has to be a commit that touched that file. An answer
that points at the wrong file is a correction nobody can find.

The named change also carries what the change *was*: `added`, `removed` and `file_sha`, taken by
`dispute-answer.py` from `git show <commit> --numstat -- <file>` and `git rev-parse <commit>:<file>`.
`dispute.py --check` recomputes all three and refuses a fingerprint that does not come out the same, so
citing a commit that happened to touch the file is not enough — the numbers have to be the numbers. `release/dispute.py --check` then refuses three shapes: a settled line with no author, a
settled line whose `claim_sha256` no longer matches the claim it carries (answering a dispute is not the
place to rewrite it), and an answer filed twice. `--by` and `--why` are required; the tool has no mode that
settles quietly.

## Who signed it

A name is typed, so a name was not enough. Every settled line is signed: Ed25519 over
`claim_sha256|led_to|answered_on`, with the key published at `trust/keys/report-signing-2026.pub.pem`
(`ed25519:658a2ae150e0cbd5`). The signature is stored as `answered_sig` (alg, key id, base64 signature,
what it covers), and `dispute.py --check` refuses a settled line that has none, one whose signature does not
hold over its own three fields, one naming a key we do not publish, and one from a revoked key.

`dispute-answer.py` will not write without the private key, will not use a key that is not the published
one, and will not use a revoked key. That is a real limit: the ledger cannot be forged by anyone who does
not hold the key, and it can only be answered by the one who does.

You can check it without our code. With the ledger, the public key and `offline_verifier/verify.py`:

    python3 offline_verifier/verify.py --ledger disputes.jsonl --key report-signing-2026.pub.pem

It rebuilds the signed message from each row's own fields, verifies the signature, re-checks the claim
digest and the revocation table, and prints one line per fact. On a ledger with no settled answers it exits
3 and says NOT_APPLICABLE rather than passing: an empty file is not a clean bill.

## What is not a dispute

- A reading that is older than the current rule. `release/reading-spec.json` is versioned, and a record
  taken under v1 is refused by name rather than compared with v2 — the credential says which rule it
  belongs to.
- A number from a shallow checkout. It will report more roots than the history has; that is the copy
  being short, not the reading being wrong.
- A disagreement about what should have been measured. That is a better question than this file can
  hold, and it belongs in an issue, not in the ledger.

## A reason that cannot be swapped, and a change of mind that cannot be erased

The signature now covers the reason. The message is `claim_sha256|why_sha256|led_to|answered_on`, the
row records the fields it covers in `signs`, and a signature declaring the older three-field shape is
refused by name. The reason's digest is also re-checked without any cryptography, so the common edit
-- someone rewording the reason after the fact -- fails even for a reader who has no key: a reason
that can be replaced after it was given is a caption, not a reason.

A rehearing is a new dispute, not an edit. It goes through the same four-line plain-text intake plus
`rehears:` (the digest of the complaint whose answer is being revisited) and `again:` (one sentence
saying what changed). Both or neither; `rehears` must hit a settled line in the same ledger and must
not point at itself; `again` must be long enough to be a fact. The old line keeps its signature and
its reason. `state_of` counts `signed_answers`, `changed_lines` and `rehears` side by side.

Bound, not judged: none of this decides whether the reasoning is good. It decides that the reasoning
you can read is the reasoning that was signed, and that a later change of mind shows up as a new line
with a date on it rather than as a quiet edit to an old one.

## Evidence that arrives while the dispute is still open

Round 48 finished both ends and left the middle. A settled answer can be revised by naming it
(`rehears`); an unanswered complaint could only be re-filed, which the ledger refuses. A supplement is
the missing move: the same four-line plain-text intake plus `supplements:` (the digest of a complaint
that is still open here) and `added:` (one sentence saying what the earlier message did not include).
Both or neither; a settled target is refused and told to use `rehears`, because an answered dispute is
revised by saying what changed, not by adding evidence behind the answer.

The answer must name the evidence, and the signature must cover it. The message is
`claim_sha256|why_sha256|more|led_to|answered_on`, where `more` is the sorted digests of the evidence
filed against that dispute, or `-` for none. The answer tool fills it from the ledger; `--answered-more`
exists so that naming a subset can be refused. The digests are re-checked without a key, and because
the signature covers them, evidence filed after the signing breaks the signature instead of passing
behind it.

Acknowledgement, not admissibility: patent opposition precludes late evidence (Art. 114(2) EPC, "may
disregard ... not submitted in due time"), which needs a deadline and a judge. This bench has neither,
so it writes the evidence down with a date and refuses an answer that ignores it. Whether the evidence
is any good stays open, and a stranger can add ten documents without adding a reason.

## Naming a document is not reading it

Round 49 required the answer to name every piece of evidence filed against the dispute, which created a
hole the size of the fix: an answer that read the document and found it changed nothing, and one that
never opened it, produced the same line. Round 50 adds the disposition.

`answered_weigh` carries one entry per named piece: `claim_sha256`, `verdict` (`held` or `changed`, and
nothing else -- "considered" is refused as the one claim that cannot be caught being false), and a `why`
sentence of its own. The entries must cover exactly what the answer names, a `changed` verdict with no
recorded change is refused by the writer and the checker, and the verdicts are inside the signature:
`claim_sha256|why_sha256|more|weighed|led_to|answered_on`, where `weighed` is the sorted `digest=verdict`
pairs or `-`.

Rehearsed on a temp ledger with the real key: refused for naming without weighing, accepted once it said
`held` with a consequence, eleven facts of eleven in the independent verifier; then the verdict flipped in
the file by hand, and both implementations refused it -- the signature first, and the verifier's own
reading of the verdicts second.

Two neighbours, quoted: Fed. R. Crim. P. 52(a) requires a harmless-error finding ("Any error ... that does
not affect substantial rights must be disregarded"), and the EPO Guidelines require the department to
inform the party "in the decision" that late evidence will be disregarded (E-VI, 2). Both leave the
judgement to an adjudicator with reasons. Here one operator answers and no second reader may overrule the
verdict: reviewability is not created, revisability is removed.

What it still does not do: `held` remains the answerer's word, and a confident sentence about an unread
document is exactly what the checks cannot tell from a true one. It is only left in plain sight, signed.

## An argument that grows one document a day

Round 49 let evidence arrive after the answer was written, as its own line, with no bottom: a dispute
could take a new document every day, and each one reopened an answer that has to name and weigh
everything filed against it. The answer could always be one document out of date, and the honest way to
keep up was never to sign -- an instrument whose correct use is "do not use it" has already failed.

Round 51 caps a dispute at three pieces of added evidence, and requires each to carry `late_because`, a
sentence of at least fifteen characters saying why it was not in the first message. Its digest is stored
as `late_sha256` beside it, so a reason replaced after filing is caught without a key. The reason is not
judged for quality; it is judged for existing, for being specific enough to disagree with, and for
staying the same. A fourth piece is refused at the door with both routes named (a new complaint, or
`rehears:` if the old one was answered), and refused again by the checker and by the independent
verifier if typed straight into the file. `state_of` gained `supplements_at_cap`.

The signature is unchanged -- six fields, as in round 50 -- because the cap governs how many lines may
exist, not what an answer says.

Rehearsed on a temp ledger with the real key: refused with no reason, three accepted with their own
sentences and digests, the fourth refused naming `rehearing`, `open=1 supplements=3 at_cap=1`, one
answer weighing all three accepted and signed, 0 problems in `dispute.py`, 19 facts of 19 in the
verifier; then the late reason rewritten by hand -- refused by `supplement_problems` and red in the
verifier on that fact alone -- and a fourth piece typed in by hand, refused by both.

Two neighbours: in T 0969/14 the board named "the drip-feed of arguments" as a way of stretching an oral
hearing, and the EPO Guidelines weigh relevance, the stage reached, and the reasons given for delay
(E-VI, 2). Both name the right variables and leave them in a deciding body's head, reviewable only by
disagreeing with the conclusion. Here the reason becomes a line with a digest and the patience becomes a
constant printed in the template, so a party can count how many times a complaint can grow. The cap does
not judge whether an argument is worth hearing; it prices the delay, in public.

What it still does not do: three is a number we chose. A reason can be true and unhelpful, and "I found
it later" is not distinguishable from "I did not look". That lie stays cheap, and it stays signed.

## One reading, one open complaint

Round 51 capped a dispute at three pieces of added evidence and told the filer past the cap to "file a new
complaint" -- a lock on one side of the door, since a fresh complaint on the same reading carries a new
digest and three more pieces, and two open complaints on one reading mean two answers and nothing saying
which one speaks for the reading.

Round 52 asks the ledger two questions before writing an ordinary complaint, and the checker asks the
same two of the file: a reading with an open complaint gets no second one (add evidence with
`supplements: <digest>`, or wait), and a reading that was already answered takes a second complaint only
as a rehearing (`rehears: <digest>` plus an `again:` sentence). Both refusals carry the digest to name.
Neither is about what an answer says, so the signed message is unchanged at six fields.

Rehearsed on a temp ledger with the real key: filed, refused for re-filing while open, evidence added
instead, answered and weighed (0 problems), refused for re-filing after the answer with `rehears:
ff27417b299a19e7` printed, accepted as a rehearing (0 problems, 14 facts of 14 in the independent
verifier), and two open complaints typed into the file refused by both.

Neighbours, quoted: in T 0009/00 the EPO board held that a person filing two oppositions to the same
patent "acquires party status as opponent only once", and that "no one is entitled to have an
administrative authority or a court take a second substantive decision on a case which has already been
settled (ne bis in idem)"; the common law bars a party from splitting a single claim into separate
lawsuits, to prevent "vexatious and oppressive litigations". Both are stronger -- they can dismiss the
second proceeding. Here nothing is dismissed; the second complaint is made to argue with the first
answer, which stays where it was, signed.

What it still does not do: the rule keys on the credential string, so two people disputing one reading
count as one and the second is told to add evidence to a complaint that is not theirs; and a filer who
honestly recomputes a different reading can open a complaint on that one.

## The age of an unanswered complaint

Round 52 made one open complaint per reading the only way a reading stays contested, and nothing measured
how long it stayed that way. The age now comes from the row (`on` against `checked_on`, both in the tree)
rather than from a clock, so a green build does not turn red because of the day it is run. Past
`MAX_SILENT_DAYS = 30` the row must carry `pending`, a sentence of at least fifteen characters saying who
is looking and where it is stuck, with `pending_sha256` beside it; shorter is refused at the writer
(`--pending <digest> --says "..."`), and a sentence swapped afterwards is refused by `check()` and again
by the independent verifier. `state_of` gained `oldest_open_days` and `pending`.

Rehearsed on a temp ledger with the real key: filed today, no note asked for; aged to 2026-10-01,
refused at 69 days with `oldest_open_days=69 pending=0`; `soon` and the empty string refused; a real
sentence recorded, 0 problems, `pending=1`, 4 facts of 4 in the verifier; the sentence rewritten by hand,
refused by both, naming `c39dd2b56e2423ca` against `9caad228a3ef8fa9`; and with no `--as-of` the verifier
reports the age as unchecked instead of passing it. The repository's ledger is still zero lines.

Neighbours: 5 U.S.C. §555(b) requires an agency to "proceed to conclude a matter presented to it"
"within a reasonable time" -- a duty with no number and no consequence; GDPR Art. 12(3) answers "within
one month", extends by two, and requires the controller to inform the data subject of the extension
"together with the reasons for the delay". The GDPR is the closer model, and better in two respects: it
tells the person, and a supervisory authority polices it. Here the note sits in a file nobody is sent,
and the only consequence is a red build.

What it still does not do: thirty is a chosen number; `pending` is written by the operator and no field
says who typed it; and the sentence has to exist and stay the same, but nothing makes it true.

## The note that says who is looking is signed

Round 53 took the operator's word for the sentence past thirty days, which made a note and a name the same
shape: anyone who can write to the ledger can make a dispute look attended to. The note is now signed over
four fields, `claim_sha256|pending_sha256|pending_by|pending_on`, with the same published ed25519 key that
answers a dispute, and with the same two refusals (a key that is not published, a key that was revoked).
`release/dispute.py --pending <digest> --says "..." [--on YYYY-MM-DD]` writes it; a checkout without the
private key can read a note and cannot write one. `pending_problems` verifies it in `dispute.py`, and
`offline_verifier/verify.py` rebuilds the same four-field message from its own constant and reports one
fact per note. Round 53's digest check stays, because a signature over a digest does not notice the
sentence behind it being swapped.

Rehearsed on a temp ledger with the real key: a complaint aged to 2026-10-01 with no note was red on both
sides; a note signed by `ed25519:658a2ae150e0cbd5` on 2026-11-02 passed with 0 problems and 5 facts of 5
in the verifier; deleting the signature, re-attributing it to another key, rewriting the sentence and
moving the day were each refused by both. The repository's ledger is still zero lines.

Neighbours: FRCP 11(a) requires every paper to be signed and says "the court must strike an unsigned paper
unless the omission is promptly corrected"; EPC Rule 50(3) provides that an unsigned document, if not
signed in time, "shall be deemed not to have been filed". Both remove the paper; a human decides when.
Here nothing is removed and nobody is invited -- the build goes red. What both have and this does not is a
certification beyond identity: Rule 11(b) makes the signature a promise about purpose. This signature says
who and when, and does not promise the note is true.

What it still does not do: one key is one signer, nothing separates the person who answers from the person
who says somebody is looking, and the sentence remains prose that no mechanism can check.

## Two keys, because one key was doing both jobs

Round 54 signed the note that says who is looking with the key that answers disputes -- the person behind on
a dispute certifying that they are not behind on it. The note now has its own key: `standing-2026.pub.pem`,
`ed25519:40970108745af73b`, signed with `~/.orb_standing_key.pem`, while `report-signing-2026.pub.pem`
(`ed25519:658a2ae150e0cbd5`) keeps answering. A note bearing the answering key's id is refused by name
rather than by verification, in `pending_problems` and in `offline_verifier/verify.py` (which looks for the
standing public half beside the key it was handed, or at `--standing-key`); `dispute.py --pending` refuses to
run with the answering key even when its signature would verify.

Rehearsed on a temp ledger with the real keys: the answering key was refused at the writer; the standing key
signed it, 0 problems, 5 facts of 5; a row forged with the answering key's real signature was refused by
both, the message naming the key rather than the signature; and a verifier run without the standing key was
red on that fact. The repository's ledger is still zero lines.

Neighbours: 17 CFR 210.2-01 asks whether a relationship "places the accountant in the position of auditing
his or her own work"; 28 U.S.C. §47 says "No judge shall hear or determine an appeal from the decision of a
case or issue tried by him." Both disqualify the person; this bench cannot, so it refuses the signature and
prints which key did it -- mechanically, with no motion and no discretion.

What it still does not do: this is a role in the ledger, not two people. One operator holds both private
keys on one machine, so the standing key names a job and not an independent party; a determined operator
can sign a note saying anything. Real separation needs a second person holding the standing key.


## Round 56 — the key has to be the one the chain leaves in the role

Round 55 refused the answering key by name. That named one wrong key; it did not say which key was right, and
`standing-2026.pub.pem` was right because it sat in a directory. A key is in a role now because a line in
`release/custody.jsonl` says so, signed by that key, with the line it took over from named beside it.

What the tools do:

* `--pending` asks the chain before it signs. If the key it is about to use is not the last line in the
  standing role, it refuses and prints the id the chain does leave there -- so a key that has been handed on
  cannot keep saying who is looking.
* `--render` writes `custody` into `release/dispute-state.json`: the two ids, the two holder names, whether the
  keys differ, whether the holders do. `--check` refuses a state whose `custody` no longer matches the chain,
  because a document about an arrangement that has ended is worse than no document.
* `--check` also runs the whole chain: unbroken parents, a second signature on every handover, no key in both
  roles, both roles named.

The chain's five fields are `role|kid|holder|from|at`, signed by the named key. A handover adds `accepts`, the
same five fields signed by the key being left behind. `python release/standing.py --show` prints the summary;
`--check` prints every objection; `--selftest` runs 22 checks on generated keys.

Its self-test 91/91 covers the round-56 cases: the chain leaves the standing role with the published standing
key and the answering role with the answering key, the summary admits one holder, the gate refuses the
answering key for the standing role, and the state carries the custody it was written under.


## Round 57 - the note's signature has a shelf life

Round 56 refused to sign a note unless the key was the one the chain left in the standing role. It asked who,
and never asked when. A line signed in December 2026 would have answered for that role in 2036, and nothing in
the file would have had to be said twice.

Each custody line now carries `until`, signed with the rest. What that changes here:

* `--pending` refuses to sign once the standing line's `until` has passed. The key is right and the gate still
  refuses, with the message that says so: "the last custody line for the standing role stopped speaking on
  2027-12-09, and today is ...". The right key is not the same as a current holder;
* `--render` writes `custody` including `until` for each role and an `expired` flag, so the state records the
  arrangement **and its end**; `--check` refuses a state whose `custody` block no longer matches the chain, and
  that now includes the day the chain stopped speaking;
* `--check` runs `chain_problems`, which is where an expired role is reported, so a repository that let its
  custody lapse fails the same check it always ran rather than a new one nobody wired in.

The self-test went from 91 to 94: the chain in the tree is still speaking today, every role names the day its
line stops, and past the end date the right key no longer signs as the standing role.

A renewal is the same key saying "still me" -- `from` is its own id, flagged `renews`, and it must extend the
end date. It needs no second signature, because there is nobody else to ask, and the tools say that in as many
words instead of implying that a renewal has been witnessed.

## Round 58 - the chain the state describes is the chain that was signed for

The dispute state is rendered against the custody chain: it records which key holds which role, and a state
that describes an arrangement that has ended is refused. It recorded the chain's *contents* and not its
*length*, so the same edit round 57 named -- deleting the last custody line -- produced a different chain
under which an old state still looked current.

The state now carries the anchor it was written under, and `--check` refuses when the two differ:

* `custody.anchor_problems` is run over the tree, so a shortage, a rewrite, an unanchored append, an expired
  anchor, a one-sided anchor and an anchor edited after signing all fail the ledger check;
* the rendered state carries the anchor's day, its end date, the two counts and the two short heads, so a
  state written under a two-line chain and read beside a one-line chain is a refusal and not a silence;
* `--pending`'s custody gate is unchanged: the signer still has to be the key the chain leaves in the
  standing role, on the day asked about.

The self-test is 97/97, three of them new: the anchor in the tree covers the chain in the tree; the two
signatures come from the two roles and are different; the rendered state carries the anchor. The independent
verifier checks the same anchor on its own, in `anchor_facts`, with its own `365` and its own head function.

What this does not do: it does not make the state more authoritative than the tree. A writer who re-renders
the state after re-anchoring produces a state that agrees with the new chain, and both are signed by the same
two keys -- which is why the anchor being published outside the repository matters more than anything the
state can say about itself.

## Round 59 - the state, the anchor and the place the head went

The rendered state already carried the custody arrangement and the anchor it was written under. It now
carries the witness line as well: the day the head was published, the place, the anchor digest it pinned,
and how many lines the log held at that moment. A state rendered before a new witness line and read after it
is refused, the same way a state rendered under an older chain is refused.

`--check` also runs `witness.witness_problems` over the tree: a missing log, an empty log, a place that is a
path in this checkout, a count that fell, two heads for one length, a last line that is not about the anchor
in the tree, an anchor rewritten after it was witnessed, and a head nobody republished for a year.

The self-test is 100/100, three of them new: the witness log holds up against the tree's anchor; the place it
names is not a path in this checkout; the rendered state carries the witness line it was written under.

What this does not do: it does not fetch the outside copy. The check is written for a machine with nothing but
the tree, so the claim "this head was published at X on Y" is a claim the tree makes about itself, and the
only way to test it is for somebody with network access to go and look.

## Round 60: the date of the claim belongs to somebody else

An empty docket with a signed head is still a repository saying "nothing has been disputed, as of whenever we
say". Round 59 moved the head outside; this round moves the clock.

Each witness line now has to carry an RFC 3161 token over its exact bytes, filed under
`release/stamps/<day>-<digest8>.tsr` with a row in `release/stamps/index.jsonl`, and verified against a
public key pinned in `trust/tsa/pins.json` before any token was asked for. `check()` refuses a line with no
token, a token about other bytes, a token signed by an unpinned key, a token issued under another policy,
a token dated around a different day, and a token file edited after issue.

The distinction that matters for this file: a dispute is answered in a signature, and a signature can be
made at any time with a clock the signer controls. A token cannot. So the reader who wants to know whether
the answer existed before the complaint, or the complaint before the answer, is no longer relying on the same
two keys that wrote both.

The state records `stamps` beside `witness` and `anchor`, and a state rendered under two tokens beside a tree
holding three is refused as a document about a tree that has moved.

What this does not fix, said plainly: the tokens come from an operator-run command, and CI only re-checks
them offline; the authority says when, not who; and the same person still holds both keys.

## Round 61 - an undated line is a clock, not a hole

Round 60 put a token on every witness line. It left one thing outside the tree's reach: whether anybody
asked. Two shapes looked identical from inside -- an authority that did not answer, and an operator who did
not try -- and CI, which is not allowed to reach the network, could not tell them apart either.

So the asking side now keeps a record. `release/stamps/attempts.jsonl` holds one row per ask: the line's
digest, the day it was asked about, what came back, and why. `emit()` writes that row on every path,
including the ones that raise, so a failed ask is in the tree before the operator sees the error.

The state then has three values instead of two. A line with a token renders as before. A line without one
is tolerated for `MAX_WAIT_DAYS = 2` and is named in the render as waiting. Past that it is refused -- "a
publication that stays undated stops being a publication and becomes a claim about intent". A line with no
token and no attempt is refused as a day the tree cannot account for, and an attempt row that says `issued`
with no token filed under it is refused as a claim of success with nothing to show.

What this does not do: the attempt log is unsigned, so a plausible row can be inserted afterwards, and the
deadline is a policy rather than a measurement. What it does do is close the quiet version of the gap.

## Round 62 - how late the date was, in numbers a reader can recompute

Rounds 60 and 61 gave every witness line a date from a public clock and put a deadline on the undated ones.
Both were claims a reader could only check by running our code. This round publishes the claim as four
numbers and a digest:

    orb-wait v1 lines=2 dated=2 open=0 worst=0 b1b2c9110a2e

`worst` is the largest number of days between the day a line claims and the day a clock answered for it;
`open` is how many lines are still waiting. The digest covers one canonical line per witness line, built from
`release/witness.jsonl`, `release/stamps/index.jsonl` and `release/stamps/attempts.jsonl`. Nothing else is
read, so a tree with a different history cannot print the same string.

`check()` now refuses a line dated more than two days after it claims, a line still undated after two days,
and a line dated more than two days before it claims (the token's UTC date may legitimately precede the local
claim day). The rendered state carries the account and the credential it was rendered under, so a state
written before a line was dated is refused rather than silently stale.

The honest limit: the digest covers the account, not the honesty of its inputs. The attempt log is unsigned;
a forger who moves both the attempt row and the token's filing day is not caught here, which is why the
tokens are checked separately and this file is not the last word.

## Round 63 - the round number the counter could not see

Round 62 registered a fault in the instrument: round 53 wrote its number after a conventional-commit prefix
(`feat(dispute): round 53 - ...`), and the counter anchored at the start of the line, so eighty commits were
counted behind round 52's census. This round strips the one prefix the public convention defines and anchors
again at what follows it.

The recount moves the published numbers, and that is the point of publishing them:

- closed rounds **28 -> 38**: rounds 48 and 51 to 62 were in the log all along, invisible
- overhead **41.9% -> 46.1%** on the same history, because `re-sign` was never in the verb table and every
  re-sign had been counted as work
- commits after the last work commit **43 -> 61**

Two rounds the recount can now see do not pass their gates, and both are recorded where their gate lives
rather than forgiven: round 56 has four renders behind its census, round 60 froze the census twice after a fix
that had to land. Round 52's excuse is retired, because the problem it excused no longer exists.

The honest limit is unchanged: this is a reading of 461 commit subjects, and a subject that lies is still
counted wrong. Rounds 38 to 47 and 49 to 50 named no round at all, so no parser can recover them, and the span
that covers them says so in as many words.

## Round 64 - the round number, moved from prose into a field a parser owns

The loop measurement used to decide where a round began by matching a regular expression against the commit
subject. Round 63 widened that match; this round stops depending on it. A commit now says `Round: N` in its
trailer block, and the measurement reads it through `%(trailers:key=Round,valueonly)`, which `git-log(1)`
documents as case-insensitive with `only` implied. A round boundary that git parses is a boundary a stranger
can check without agreeing with us about English.

None of the history is rewritten, so the file says which source each commit's round came from. Over the 470
closed-round commits: `by_footer` 0, `by_subject` 352, `unnumbered` 118, disagreements 0. The 118 is the part
that was never printed before -- commits counted into a round only by sitting between two numbered ones. The
three counts must sum to the commit count they sit beside, and a file where they do not is refused by name:
an attribution that does not add up is worse than no attribution, because it looks like a decomposition.

Disagreement is reported, not resolved. Two `Round` trailers that differ, a trailer that is not a number, and
a subject that contradicts its own trailer all produce a named refusal or a written finding; the instrument
does not choose and does not average. This is the same rule the rest of this file runs on -- a claim that
cannot be checked is not made more checkable by being made quieter.

## Round 65 - a count of unnamed commits now comes with the commits

`unnumbered 118` was a total with nothing behind it. The file now publishes `unnumbered_list`: every commit
counted into a closed round that names no round anywhere, with its round, its sha and its subject, sorted by
round and then sha so that two honest renderings produce the same bytes. 118 entries, 475 commits over 40
closed rounds, and the attribution `by_footer` 5 / `by_subject` 352 / `unnumbered` 118 / disagreements 0 -- the
first non-zero `by_footer` in the project, because round 64 had to close before the trailer it introduced
could be counted.

A count with no list, a list whose length is not the count, an entry that names no round or commit, a list in
another order: each is refused by name. `check()` compares the list to the log line by line, so a file that
keeps the total and drops one commit is refused by the missing line rather than by a sum that still adds up.
That is the same rule this file has run on since round 37 -- a number that cannot be recomputed is not a
number -- applied one level down, to the 118 commits that have no round number to recompute from.

### Round 65, after the census: an outside record arrived, and the census was retaken

`REPORTS.md` gained its first line from an account that does not work on this repository (`zambodotdev`,
issue #32, an outside run record for the conformance corpus at commit `90ee9938`). It arrived between census
v215 and the end of the push, so `publish_parity.py` reported `changed: 1` in CI on a file this round had not
touched. Deleting the line to make the check green was never on the table; the census was retaken (v216) and
round 65 is recorded beside round 60 as a round that froze twice, with the reason written down.

What it does not do is close the standing gap: no outside party has recomputed `orb-read` or `orb-wait`. A
record about a different instrument is not a recomputation of this one, and it is not counted as one.

### Round 65, after the second census: the file that grows on somebody else's schedule

`REPORTS.md` is appended by the record workflow when an outside issue arrives, and one such line landed
twenty seconds after this round's second freeze. Rather than freeze a third time, the checker changed:
`REPORTS.md` left byte parity for a rule the file actually obeys -- it may grow by appending, it may not be
rewritten or cut -- and `publish_parity.py` reports `REPORTS.md only grew since the freeze: yes (1 line(s)
appended after it)`. A rewrite is refused by line number, a truncation is refused as a removal, and a
checkout that cannot see the frozen commit says so.

The cost is stated where the rule is: an append-only edit of our own lines is no longer caught by bytes. The
gain is that an outside person filing an issue cannot turn this repository's CI red, and that a freeze is no
longer something a stranger's schedule can move.

## Round 66 - the two readings of "which round", and why neither wins

A commit that names no round has been counted into a round by its position since round 64, and that was
always a reading of a list rather than of the commit. Round 66 adds the second reading and publishes the
difference.

The second reading is the census: the first ledger line whose frozen commit contains this one, and the round
that line's note says was over. It is accepted only when the previous named census is at most one round
away. It answers `open end` past the last one, and where the ledger is several rounds wide it names the width
and refuses to choose.

Where the two disagree, the disagreement goes into `boundary_drift` -- commit, round counted, round frozen
into, and the census pair that says so. `check()` refuses a file that is missing that list, that omits a
drifted commit, that names a commit which no longer drifts, or that is in another order. Read the list and
you can argue with a single line; read a count and you can only trust it.

The finding: 91 of 107 bracketable commits were counted into an earlier round than the one that froze them,
68 in round 37, which is the span covering rounds 38 to 47. A dispute about "which round was this commit in"
now has a place to land that is not a paragraph in a report.

## Round 67 - a boundary row a stranger can re-run

Round 66's drift table had a weakness that only a reader would notice: each row said which round a commit
was counted into and which round froze it, and then asked to be believed about the pair of censuses in
between. This round puts the pair in the row -- version, round and the frozen commit, on both sides --
which turns every row into two `git merge-base --is-ancestor` calls.

The note-reading step is published as two named cases and nothing else: the round the note opens with, or
the only round it names. A note that names two and opens with neither is not a mark, and it is printed by
version so the interval is visibly wider. Of the ledger's 141 lines, 52 are marks and 89 name no round at
all; that second number is the width of the limit that leaves 13 commits unanchored.

`unanchored_list` names those 13 with their interval and reason. A number would let the instrument's own
refusal pass unexamined; a row can be checked and objected to. `loop.py --explain <sha>` prints one
commit's derivation and the commands to redo it, so an objection can be specific.

## Round 68: what a reader can now dispute without asking us

An objection used to need a reader who could run this repository. `publish/explain.md` puts the whole
derivation of every unnumbered commit on one page -- 120 rows, 107 placed and 13 refused with the interval
they fell in -- with the two ancestry commands that redo any one of them. A dispute can now quote a line
of it instead of quoting us.

The page states its own limit on itself: it is rendered by the same code that derives the rows, so it is a
readable copy and not a second opinion. That is not a defect to be fixed by writing the page twice; it is
the difference between a claim and a check, and it belongs where the reader is, not in a footnote of a
design document.

## Round 69: an objection can now point at a missing sentence

A reader could already dispute a row by quoting it. What they could not do was dispute a refusal, because
a refusal gave them nothing to hold: "not placed" states a gap without saying where the record ends and
the rule begins. `publish/explain.md` now names, for each of the thirteen, the ledger line that is missing
-- two commits whose left side has no marked round at all, eleven inside one span where no census between
v136 and v172 names a round.

That turns a refusal into two distinct claims a reader can attack separately. Either the record is
incomplete, and the page says exactly which sentence would complete it, or the rule is too strict, and the
page makes the rule visible enough to argue with. Both are better than a count, and both are cheaper to
refute than a number with no derivation under it.

## Round 70: the refusal door, and the three mistakes it catches

A refusal can now be disputed. `release/dispute-intake.py` takes a four-line draft -- `who`, `refusal`,
`recomputed`, `ran` -- and judges it against the table in `publish/explain.md`: the sha has to appear
there as a refusal, the round claimed has to be one the page's own interval leaves available, and the
fourth line has to name `git merge-base --is-ancestor`, which is how anybody knows anything about rounds
in the first place.

Three of the refusals are worth reading as a small catalogue of how people get rounds wrong, because they
are the mistakes this repository has made itself, twice, in writing:

- naming the census that closed *before* the commit, on the theory that the commit must be in the round
  that ended just before it -- a round closes at a census and contains the commits made up to it, so a
  commit is never in the round that closed before it;
- naming the census that closed *after* it, on the theory that the commit is inside that round -- it is,
  and that is exactly why the page refuses it: what is missing is what came between, not what contains it;
- claiming a round for a commit at the open end, where no census has frozen anything yet.

The filing goes in as `credential: refusal <sha12>`. That prefix was chosen over a new `kind` branch so
that the ledger's existing rules apply without being reopened: one open complaint per credential, a second
one being a rehearing, and an answer that names what it weighed. A refusal complaint that is answered and
re-filed is therefore a rehearing of a refusal, in the same shape as a rehearing of a reading.

The page itself moved while this round was being written: the owner's #45 landed on origin, twelve commits
came with it inside round 69's interval, and the reading in the tree had been taken before they existed.
`converge.py --check` refused at the loop step with 518 against 530, and re-taking the reading put three of
them on the page -- 133 rows now, 120 placed and 13 refused. One of those three was the owner's #45, which
arrived at the open end and was refused for exactly one census: this round's own freeze bracketed it, and it
became a row with two censuses around it with nothing edited to make it so. That is the best demonstration
the door could have had of what a refusal is -- a claim about where the record ends, which a later census
extends -- and it happened to us, not to a reader.

A door that reads the page needs the page to be current, and this is the fourth round in which the page was
not.

The door has no git. It parses the page and checks the draft against the page, which means it inherits the
page's errors -- the same single-copy limit the page prints about itself. What it buys is that the filer
learns their round was mis-stated before an answer has to be written, and that an answer starts from a
draft that names the command it ran.

## Round 71: the answer quotes the row, and the signature covers it

The refusal door opened last round with nothing behind it: a complaint about a refusal could be filed, and
an answer to one could say anything, because a refusal is not a credential and there was nothing to check
the answer against. An answer now carries `quoted_row` -- the page's line, byte for byte -- and
`quoted_row_sha256`, and the signed message has a seventh field for the digest. The field is always there
and empty when nothing is quoted, so the shape is one shape.

Five refusals follow from that, and they are five different things going wrong rather than five spellings
of one. No quote means the reader cannot see what was answered. A digest that is not over its own bytes
means the answer changed after signing. A line that is not a refusal row means the answer was written
against something else. A row about another commit means the answer belongs to another complaint. A row no
committed version of the page ever carried means the row was typed to answer with.

The check reads the page's history, not the page. A refusal that has since been placed is exactly the case
this has to survive: the answer was right when it was written, and the row it quoted is still the row it
answered. Reading the current file would fail the honest answer and pass an invented row.

The ledger is still empty, so the widening of the signed shape cost nothing: no answer has ever been
signed, and the seventh field is a rule waiting for its first case.

## Round 72: what a reader without the repository can still check

The dispute script is the writer here: it builds the seven-field message, signs it, and checks the answer
against every committed version of the page. Someone who receives a single answer does not have any of
that. This round gives that reader a smaller judge, in `offline_verifier/verify.py --answer`, which reads
the answer file, the bytes it quotes, and the public key, and returns ten facts.

The interesting part is what it deliberately does not do. It does not read the page, so it cannot tell you
the row was ever placed; it can only tell you the row has the shape the page states, that its bytes match
the digest beside them, and that the signature covers the message this file rebuilt from the row. The
docstring says which question it is not answering, because a checker that quietly checks less than the
reader assumes is worse than no checker.

Two implementations now hash the same line the same way: `release/dispute.py` and
`offline_verifier/verify.py`. Neither imports the other, and the cost is exactly what it sounds like —
this round found that the digest and the seven-field order had to be copied by hand, and the self-tests
now hold both copies to the same answers. A green pair that agrees because one borrowed the other's
reasoning would prove nothing; a pair held in step by eight shared cases proves a little.

Self-tests 84/84, one live answer checked outside the tree with ten facts and zero refused, and the ledger
still has never carried a signature.

## Round 73: the reader who will not install anything

Three programs now rebuild the same seven fields: the writer here, the verifier that uses
`cryptography`, and `offline_verifier/check-answer.py`, which uses nothing but the standard library.
The third one exists because the reader this line of work is aimed at will not install a package to
check a claim, and should not have to.

Keeping three copies in step is the price and this round paid it three times: a string-date comparison
in the retirement branch -- lesson L1/L6, recorded here and not applied -- was caught by CI's scanner and
by no test inside the file. Fixing it came with three cases that would have failed before the fix.

The first two were: the key id has to be over the
whole SubjectPublicKeyInfo, and `led_to` has to keep all three of its shapes. Both were found by
running the new checker against a real answer and reading why it refused — not by reading the code.

What none of the three can say is that the quoted row was on the page. The writer can, because it
reads every committed version; the two checkers cannot, and the one-command checker prints
`history=not-checked` in its receipt so that nobody quotes a PASS for more than it bought.

## Round 74: a receipt is a line, and a line is not a person

The reply to a pasted receipt now says what the machine checked and what it did not. Seven checks, and the
seventh is about who sent it: a login in `trust/maintainers.json` is recorded `own dry run` and never
`outside`. Anyone else is `outside`, and a receipt with no login at all is `unattributed`.

What no version of this can do is establish that the sender ran the checker. A receipt is text; text is
reproducible. So the reply states the limit in its own body rather than letting a `PASS` imply a person was
verified, and the ledger records the standing word next to the login instead of a conclusion about the login.

The ledger is empty. It becomes non-empty when someone who is not us submits one, and until then any
sentence about outside confirmation in this tree still reads zero.

## Round 75: a standing word has to name the list behind it

`own dry run` and `outside` are one field apart in a JSON row, and that field is the difference between
evidence and a compliment. The list that produces it — `trust/maintainers.json` — is editable by the same
people it judges, so this round made every row record the digest of the list as it stood when the row was
written, and added a reader that refuses a row whose digest this file has never had in any commit.

The honest limit stays where it was: a digest proves which list judged a row, not that the receipt came
from a run. What it removes is the quieter failure — the standing word reinterpreted later by an edit
nobody recorded. The ledger is still empty; an empty ledger that is checkable is the point of the round.
## Round 76: a dispute about a receipt needs the row to be readable first

A dispute can now name a row of `outward/answer-receipts.jsonl`, and that is only worth something if the row
survives being read back by someone who is not us. Round 75 made each row carry the digest of the maintainers
list that judged it; round 76 found that the check which reads that digest could only see history in a
working copy, which is the one thing the archive we send people does not contain. In an extracted copy the
check accused every honest row of citing a version the file never had.

The three answers are now separate and stay separate: `confirmed`, `changed` (*the list changed after the
row was written*), and `unchecked` — the last one counted and named, printed as a state rather than resolved
into either verdict. `outward/maintainers-history.json` carries the list's versions, with commit and date, so
a copy without `.git` can be judged; `--check-history` fails CI when that file falls behind the list, because
a stale file turns the next honest row into a suspected rewrite.

What this does not fix: the digest says which version of the list judged the row, never that the list is
honest. The list is still editable by the same people whose standing it decides, and there is still no row
written by anyone else to test any of this against.


### §77 · Which history the default call reaches for

`--check-ledger` with no flags used to read `git log` and nothing else, so in the shipped archive -- no
`.git` in it -- the check had no history and returned `unchecked` for every row, while the published
digest list sat one directory away unread. `history_for_ledger()` now returns the digests, the source
and the reason: git first because a working copy can see versions the published file may have missed,
`outward/maintainers-history.json` second because it is the only one a zip carries, and the summary
line prints which answered. `--history <path>` still overrides both.

A list on disk that no published version carries is now refused once, by digest, before the rows --
either it was edited and not committed, or the published history has fallen behind it, and both leave
the ledger judged against a version no reader can obtain. The program can see the symptom and not the
cause, so it names the symptom and does not guess. It fires at zero rows: a list nobody can verify is
worth nothing before anyone has been judged by it.


### §78 · The second opinion was available and was not taken

`--check-ledger --both` judges the ledger under git and under the published digest list, prints both
readings with their sources, and prints each difference attributed to the side that makes it. Any
difference exits 1. With one readable source it prints `one source only: ... there is nothing to
compare it with, which is not agreement` rather than a clean bill.

The distinction the flag exists to keep: two readings that match are evidence about the sources; one
reading is evidence about one source. A check that says "agree" when it has only one reading has
reported a conclusion it could not reach, which is the failure this bench is built to catch in other
people's work.


### §79 · The comparison now travels as a line, not as a sentence

`--check-ledger --both --credential` prints `orb-ledger-dual v1 rows= sources= agree= git= published=`,
each digest taken over a canonical rendering of that reading. `agree=n/a` is what a copy with one
readable source prints, and `--check-credential "<line>"` re-derives the line and refuses every
mismatched field by name.

The line is copy-specific on purpose: one taken in an extracted archive (`sources=1 agree=n/a`) is
refused in a working copy on three fields, and a line from the working copy is not a claim about what
the archive could see. Both directions refuse rather than reconcile.


### §80 · The line is published, and it is a gate

`outward/ledger-dual.txt` carries the `orb-ledger-dual v1` line with a header stating what it proves
and what it does not. `--check-dual` re-derives it from the bytes beside it; a change to the ledger,
the maintainers list or its published history fails CI until `--write-dual` runs again. A file that is
absent, carries no line, or carries two lines is refused by name in each case.

The equality of `git=` and `published=` in this tree is the honest limit written into the file: with
zero rows the two readings are identical, so the digests agree. That says the readings agree, not that
either source is honest.


#### §80b · A smaller source is not a defect

Run inside the extracted archive, `--check-dual` first called our own published line stale: the line was
written where two sources were readable and a zip carries one. It now prints a third state -- `current
in this copy's part`, naming `git`, `sources` and `agree` as fields this copy cannot check -- while
still refusing the row count and the `published=` digest, which the archive can derive. An edited
ledger or digest list in the archive still fails.


#### §81 · The archive is a subject, not an output

`--make-archive` writes what we ship (tracked files, no `.git`); `--check-archive` extracts it to a
directory with no `.git`, makes the copy judge itself -- the published line must come back `current in
this copy's part`, admitting which fields it cannot derive -- and then doctors the row count and the
`published=` digest, each of which the copy must refuse. A check inside the archive that passes a
doctored line is reported as a rubber stamp. Both commands run in CI, so the artifact a reader gets is
the artifact that was tested.


#### §82 · The count comes from the census

`--check-archive` reads `publish/inventory.json` out of the archive and holds the real file count
against the `files` the census named: fewer is `a file is missing`, more is `a file the census does not
know about`, and neither is an improvement. Proven on a real copy of this round's archive with one
answer deleted: 738 against 739, refused by name.


#### §83 · The delivery keeps the receipt

`--check-archive --record` writes one line to `outward/archive-checks.jsonl` carrying the digest of the
program that took the reading; `--check-archive-record` refuses the round unless the last line was taken
by the program in the tree, so changing the checker without running it against a real archive goes red in
CI. What it cannot do: prove the file a reader downloads is the file in the record.


#### §83b · The line you typed is the line bash runs

A backtick written where a newline was meant turned a `run: |` block into one line; bash ran the word
after it (`nvm`), and the prompt's output landed in `sys.argv`, so CI failed in a step unrelated to the
mistake. `docs/workflow_check.py` now reads the bytes of every workflow file: an executed backtick is
refused by line and column, a tab is refused, a line indented less than its block is refused with both
numbers, and so are an empty `run: |`, a missing final newline and CRLF. Comments, escaped backticks
and quoted heredocs are not refused, because bash does not expand them. Self-test 13/13; the round-83
defect re-injected into a copy is refused at line 299 column 92. It does not execute the workflow and
cannot see a `$(...)`.


#### §83c · The battery must not write into the tree it judges

Running `acceptance.py --ci` in the repository root leaves `run_id: local-<timestamp>`,
`tree_dirty: true` in the archived report -- a run no workflow made, from a checkout that already
differed from its commit -- and the publish gate refuses exactly that. Local runs belong in
`--out-dir`. The archived report was restored to the last workflow run and parity passes.


#### §84 · The record names a file, the file is published, the count meets the census

`--ship-archive ZIP` runs the archive check and, only if it passes, writes the `orb-archive-check v1`
line plus an entry in `outward/shipped-archives.jsonl` with the name, file count, byte length and full
sha256. `--check-archive-record` now refuses a record whose archive is not published with the same
digest and byte length, and a file count that disagrees with the census. The two record files are
excluded from the archive by name, because a file cannot carry the digest of itself. Self-test 95/95.
What it cannot do: prove that the file a reader downloaded is the file in the list.


#### §85 · The archive holds the census this tree names

`--ship-archive` refuses, before writing anything, an archive whose `publish/inventory.json` names a
different census version than the tree's, or the same version over a different file count, or no census
at all. The two record files became exempt from `publish_parity`'s byte comparison -- because a line
recording a shipped digest cannot sit inside the tree that digest is taken of -- while staying subject
to an append-only check that asks git for `frozen + appended lines`. Measured: one census freeze this
round, against three and six in the two before. Self-test 98/98 and 47/47. What it cannot do: the
comparison happens on the shipping machine; a reader holding the zip has to run it by hand.


#### §86 · The reader's comparison, written down

The published entry now carries `census=v262@ecb01392` -- the census the file holds, which the shipping
gate has already proved equals the tree's -- so `--check-archive-record` can re-judge that agreement
afterwards instead of only at the till, and refuses both a record one census behind and an entry that
says nothing. `--check-archive-against ZIP` takes a file in a reader's hands as its subject: it hashes
the bytes here, then holds them against what the record says about the file with this name -- digest,
length, and the census the file carries against the census of the tree being read. Self-test 106/106.
What it cannot do: prove the tree the reader fetched is the one on GitHub.


#### §87 · The copy has to stand behind itself

`--check-archive-against` now runs a second leg that trusts nothing in the record: `archive_problems()`
extracts the copy, lets it read its own published line, doctors that line twice, and requires both
refusals. Drill on the real delivered archive: rewrite `rows=0` to `rows=999` in its dual line, rebuild,
and publish a list that names that file's own digest -- the digest leg says NO PROBLEM, the second leg
refuses in the copy's own words. `--no-self-check` switches the leg off and says so. Self-test 111/111.
What it cannot do: prove the checker inside the file was written honestly.


#### §87b · The after-census excuse became a check

`AFTER_CENSUS_EXCUSED` had one entry for round 85 and would have needed the same entry every round.
It was retired: a commit behind the census is now allowed only when every path it touched is one of the
two record files, read from `git show --name-only` per commit, and anything else is refused with the
offending path named. On this history that is two notes and no refusals. `loop --selftest` 70/70.
The limit: it proves which paths a commit touched, not why.

### §87c · A second census number in the same round is a collision, not a re-freeze

Round 86's census and another seat's census were both v264, taken from the same parent on two lines
that never met until the merge. When a reader finds two census commits behind one round, the honest
reading is: the count is right, the round is not, and the tree that shipped is the merged one. The
record says which collision, which commits and which paths, and `loop --check` now refuses a round
that tries to answer a collision with an excuse instead of a merge.

### §88 · When a copy says which commit it is, you can hold it to that

A dispute about provenance used to end at "the digest matches the list". Now a copy that carries
`orb-archive-source v1` in its zip comment can be held against GitHub's own tree for the commit it
names: `--check-tree-against <file>`. The refusal names the file that differs. One bound is written
into the section and the drills: the comparison runs with the two record files removed, so two
commits that differ only in those files are indistinguishable, and a copy from either passes.

### §89 · A published row now names a commit you can look up

The order used to be ship-then-push, which meant a row could name a commit that existed only on the
author's machine; round 88's own new check refused the file it had just published, for exactly that
reason. `--ship-archive` now refuses to write for a commit GitHub cannot serve, with the sentence
that names the fix: push, then ship. The row also carries `tree` and `tree_at_commit`, so a reader can
see which pair of numbers to compare without running the tool.

### §90 · A claim of outside use now has a table, and the table refuses me

`--outside-run` prints the one line a reader can paste back; `--check-outside-row` reads it back and
holds every field against the published list. A row under a maintainer's login is refused by name, so
the count of outside runs cannot be inflated by our own dry runs. The count is still zero, and zero is
now produced by a gate. What the desk cannot show is distance: the login is a claim, and the list is
the only screen for it.

### §91 · The outside count is a file now, and the file refuses our own rows

`outward/outside-runs.jsonl` holds one row per (file, login, day); `--accept-outside-row` refuses a row
under a maintainer's login or a repeat of the same run, and `--check-outside-ledger` re-asks every row
against the published list as it stands. The ledger is empty, and `GAP-8E750B` now reads that emptiness
instead of describing it. A row's login is a claim: the desk checks the numbers, not the distance.

### §92 · A row now says which machine produced it

The line carries `host`, sixteen characters of digest over platform, node and machine type, and the
desk refuses a row whose host is the machine doing the checking: a run on the publishing machine is not
an outside run under any login. The borrowed-name drill that passed in rounds 90 and 91 now fails at
the desk, and the ledger stays empty. Two logins on one machine are reported and not judged, because
the ledger holds no rows and a rule written from nothing would be a guess with a refusal attached.

### §93 · The name of the machine is asked of the machine

`host_ident()` reads the platform's own identifier first (`MachineGuid` on Windows, then the interface's
MAC address) and falls back to the round-92 platform digest only when neither answers, never raising.
The line carries `host_src` with it, so `registry`, `mac` and `platform` are not read as equals; the
desk refuses `host_src=given` and unknown sources, and the ledger summary says where its names came
from. Here the two differ, `44180f3e98c0e94e` against the fallback `290f8af4ccd78e36`. This narrows
what a default run needs to be trusted for; it is not a proof of distance.

### §94 · The name carries its place and a commitment

The line adds `host_ev` (the exact registry value or the API the name came from) and `host_check`, a
separately salted digest of the same underlying value. A third party who can read that machine
recomputes both numbers and learns whether the line told the truth about the value, without trusting
this program. The desk requires the place to match the kind of name (`registry` → the MachineGuid path,
`mac` → `uuid.getnode`, `platform` → `none`/`none`), and refuses a row whose `host_check` is this
machine's commitment under another machine's name. `--host-fingerprint` prints the four fields for a
machine owner to hand over. Self-tests 149 → 154. Still not a proof of distance: a forger who has read
another machine's value can produce a consistent pair.

### §95 · A fingerprint now belongs to a row

`host_bind = sha256("bind|host|src|ev|check|archive|sha256|by|checked_on")[:16]` makes the six numbers
that describe a machine inseparable from the run they were taken for, and the desk recomputes it from
the row's own fields: a good fingerprint from an outsider's machine can no longer be moved onto another
archive, login or day. `--host-fingerprint --for-archive ZIP --by LOGIN` prints the whole thing as one
postable `orb-host-claim v1` line. This round asked first whether two digests could be *proved* to come
from one value; they cannot, and the documents say so rather than adding a check that always agrees.
Self-tests 154 → 158. The bind makes fingerprints belong; it does not make them true — a forger who
invents a machine and computes the bind agrees with himself, and the desk will take the row.

### §96 · Two kinds of machine

`ledger_split()` divides the rows into those that point at a value somebody can recompute and those
whose machine could not name itself, and the ledger prints both counts — never one. Where a row claims
*this* machine the desk now holds all three parts (source, place, commitment) against what this machine
reads and names each mismatch separately, instead of saying only that "one of the two was edited". For
another machine the desk still checks shape and self-agreement and not the value, because it does not
hold that machine's registry; that limit is now a printed count, not a caveat. Self-tests 158 → 161.

### §97 · A raised check is not an answer

The diagnosis is the file this repository reads when it wants to know how good its own checks are. It had
three words for a row that did not pass: FAIL, GAP, UNKNOWN. Round 97 adds the fourth, BROKEN, because a
check that raised had not been asked at all -- and the summary had been able to count it as if it had.
The consequence for a reader of this document: a `9 of 10 checks pass` that came with no `raised and
measured nothing` clause meant every row had actually read something. That sentence is now the one to
look for, and `--check` refuses to print a clean summary over a row that never ran.


### §98 · How long a finding has been standing

A gap in this repository's own diagnosis is now dated. `diagnose/gap-age.json` records, per gap, the
first sighting, the last time its evidence changed, and how many reports have carried it unchanged; the
backlog prints that number and names every gap at or past six. The number counts reports, not days --
stated in the table, because a count that reads like a duration and is not one is the kind of claim this
repository refuses elsewhere. The age is evidence and not a gate: `--check` does not fail because a
finding is old, it fails when a finding is wrong.

### §99 · An age somebody else can arrive at, or an honest refusal

The rule this file keeps is that a dispute is judged on bytes and the rule that judged them. Round 98 put
an age on every finding; every one of those numbers was the author's own reading of itself. So round 99
shipped a second reader: `offline_verifier/check-age.py`, standard library only, which recomputes the
digest of the finding's row, the order of its two dates, the same-wording count against the threshold, and
the sentence the backlog prints -- and which returns `PARTIAL`, not `PASS`, when the count itself is not in
the bytes it was given. `PARTIAL` exits 3 and its receipt says `count=not-in-these-bytes`. A dispute about
an age can now be filed against something a stranger can run, and the answer will be one of three words
rather than two.
### §100 · A report a stranger can carry, and a shorter one that is refused

The gate against a stale battery has two exits, and the second one -- writing the station down as
waiting -- was taken twice in round 99 because carrying meant retyping a file nobody could check.
`stations/carry.py --run <id>` now reads the bytes and digests the workflow has been printing all
along, and refuses a report that names another run, a dirty tree, a branch other than main, a commit
this repository does not have or that sits ahead of HEAD, a log carrying only the JSON half, or --
the clause that makes it a gate -- a report answering fewer stations than `acceptance.py` asks of a
CI run. Carrying must not be cheaper than answering, or a new station stops being asked.

### §101 · A refusal for the report nobody should carry

The acceptance step prints its report even when the battery fails (`set +e`), so a red run leaves a
red report in its log -- 65 passed, 8 failed, every station present, digests intact. Round 100's tool
checked identity and never read `ok`, so that was the report it would have carried. It now refuses any
report with a station that carries no PASS, naming the failed stations (a real refusal from run
49006987101 lists all eight), refuses a report whose `passed` / `total` disagree with its own rows, and
refuses one that counts nothing. A dispute about "the tree's report says the bench is green" can now
point at a gate instead of at a reader's diligence.

### §102 · Whose rules was it green under?

A report can be carried, be green, and still answer a question this tree stopped asking. `binding.rule_version` names the rules a run applied (a hash of `acceptance.py`, `requirements/requirements.json`, `governance/rule_changes.json`), and until this round nothing read it. The gate now refuses three shapes: a report naming no rules; a report naming a version the commit it names does not hash to (`git show <commit>:<path>` over the same three files); and a report green under rules this tree has moved away from -- "re-run and carry that". The two latter faults are named separately because a liar and a stale file are different things to argue with. A dispute that says "the tree's report says 73 of 73" can now be answered with the rule version that count was reached under, and with the admission that the file in this tree predates the move.

### §103 · The tree's own report passes the gate it wrote

Round 102's gate refused a report green under rules the tree had left, and the report in the tree was that report. A dispute could have said so and been right. This round re-made it from the run of the commit it pushes and took the whole chain with it -- carry, report --make, sign, anchor (DigiCert 2026-12-12T20:17:14Z), stamp, Chinese render, lifecycle republish with the reason recorded (bd6196612c4b -> cfd835ec8c16), audit, trust, diagnosis -- so the numbers a reader quotes are the numbers a workflow produced under the rules the tree now asks under. preflight.py prints both versions on every run and refuses a report that names none; a report from older rules is allowed to stay but says out loud that a re-run is owed.

### §104 · Which rule file moved, not just that the rules moved

A dispute that says "the numbers in this tree were measured under something else" is hard to answer while the tree can only print two version numbers: the answer is either "trust mine" or "show me". This round makes the answer showable. `binding.rules` carries one digest per rule file; preflight now refuses rows that are not the three files in order, refuses rows that do not hash back to the printed version, and -- when the versions differ -- names the moved file with both digests and names the ones that stayed. On this tree the first true reading was: `the difference is in requirements/requirements.json (the report hashes d951278ee16c, this tree hashes 2b59413f1429); acceptance.py, governance/rule_changes.json did not move`. Whoever answers a dispute can now point at a filename instead of a hash, and a reader can check that one file without opening the other two. What it still does not say is which change inside the file moved it; a digest names bytes, not intent.

### §105 · Whether anybody answered for the move

A dispute can now be answered in two steps rather than one. Round 104 names the file; this round says whether a written reason covers the bytes the tree has -- `the move is registered as RC-nnnn`, or `no governance entry records these bytes` with both digests, or `no governance entry covers it at all`. That sounds administrative until you notice what was missing: `requirements/requirements.json`, the file every count in this tree is read against, was not governed at all, so a row could be added to the bar without a line saying why. It is now a declared rule with RC-0002 as its starting point, and `governance/rule_changes.py --check` refuses the file until a later move has its own entry. The gate bit twice while being built -- once for R159, once for five re-signs that moved the same file's bytes without moving a promise (RC-0004). What it cannot check is whether the reason is a good one.

### §106 · Whether the register can be asked about itself

The last gap in the answer chain was the shortest one. A dispute about a moved file is now answered in two steps -- round 104 names the file, round 105 says whether a written reason covers its bytes -- and the second step ends, for one file, in `no governance entry covers it at all`: the register. The file that records why every other bar moved was the one file whose own changes needed no reason, so an entry rewritten or dropped after the fact would leave every reason present and none checkable. A file cannot carry the digest of its own bytes, so round 106 governs it by prefix: an entry about the register records the digest of the entries before it, recomputed from the same file. Appending is free; editing, inserting or dropping is refused by id with both digests. The answer a dispute gets about this file now reads `the move is registered as RC-0006 -- the register governs itself by prefix, so its entry names the entries behind it rather than these bytes`. It closes the silent-edit door and not the plausible-sentence door: a writer can still invent an entry and a reason in one sitting, and the digest will agree with both.

### §107 · Whether the reason rests on anything

Round 105 gave a moved rule a written reason and round 106 made the register account for itself; the reason's content was still untested beyond its length. An entry may now be answered with one more question: *what did you read?* Each entry carries a reading -- report bytes in the lifecycle log, a census in the publish ledger, a run id some log mentions, or a file hashing to the digest it names -- and `--check` resolves it in the tree. A dispute that says "this reason is decoration" can now be met with an artefact, or the register refuses to load. The backfill of nine entries rewrote the prefix digest RC-0006 records, so round 106's gate refused its own author mid-edit -- the clearest evidence yet that the checks are not ornaments. What remains unanswerable is whether the reading supports the reason, which no digest can decide.

### §108 · Whether the citation can be opened

Round 107 accepted four kinds of reading; one of them, a census, named a frozen tree that this checkout replaces every round. A dispute could then point at an entry that looked sourced and led nowhere -- worse than an entry admitting it rests on a sentence. The kind is removed, eleven entries are re-pointed to report bytes the lifecycle log still holds, and a census citation is refused with that reason spelled out. The re-point touched the five entries the register's own prefix digest covers, so the round-106 gate refused its author a second time. What a citation now proves is that the artefact exists and opens; what it does not prove is that the sentence beside it is true.

### §109 · Whether the sentence agrees with what it cites

Round 108 made every reading openable and stopped there. A sentence could name a lifecycle line that exists and put a figure beside it the line does not hold -- "the report answers 424242 stations" over a report that answers 73 -- and every check passed, because they inspected the door rather than the words on it. From round 109 a reading sentence must carry a number of two digits or more, and every such number must appear in the bytes it cites. A sentence with no figure is refused as unable to disagree with anything. The check caught two of this round's own sentences -- requirement ids `R159` and `R161` cited beside lifecycle lines that do not contain them -- before they were committed, which is the only kind of evidence worth quoting for a gate like this: it refused its author first.

### §110 · Whether the reason can be false

Round 109 proved a sentence carried a number from its citation; a number is not an assertion, and "seq 313 holds these bytes" is true of the line and says nothing the line can refuse. From round 110 a reading that names a record -- a lifecycle line or the acceptance report -- must carry `claim {field, op, value}`, and `--check` parses the record and compares that field. A field the record lacks is refused with the fields it has; a mismatch prints both values; a record reading with no claim is refused because prose fits any record. A file reading is exempt and the exemption is written into the requirement: its id already is the digest of its own bytes. What a stranger can now do is falsify a reason by parsing a line, which is more than prose allowed. What they still cannot do is stop a writer from choosing a field that is trivially true.

### §111 · Whether the field can be chosen

Round 110 let the writer pick the field a claim queries, and named that as the hole. Round 111 fixes it: a report reading may only claim `sha256 startswith <the digest it names>`, a run reading only `run_id == <the run it names>`, and a value that is not a prefix of the cited digest is refused, so a true claim about a different record cannot stand as a citation. The round also records a mistake of its own: round 110 said its self-tests went 17 to 20 and the committed file had 23. The wrong number is left in R164 and corrected in R165, because a row that records what was claimed is worth more than one rewritten to look right; and the count is now printed by `--selftest` instead of being stated in prose by whoever writes the section.

### §112 · Whether the log describes the file

Every citation up to round 111 checked itself against `reports/lifecycle.jsonl`, and that log is written by the same hand that writes the entries. Round 112 compares the record with the bytes: if a line is the newest for its report, the digest it declares must equal the digest of `reports/<report_id>.json`, recomputed now. Older lines are exempt by design -- they describe bytes replaced on purpose, and a log that matched today's file throughout would not be a log. The negative case is built in a temporary copy of the tree, so the refusal is demonstrated rather than asserted. What remains uncompared is the report's content against the stations it answers; that is the chain's job, and it is named here so the boundary is visible.

### §113 · Whether the numbers are the run's

Round 112 compared the log with the file. The file was still testimony about itself: it printed `summary: PASS`, carried 73 cases, and nothing held either number against the run it names -- a report that calls one case FAIL and still says PASS is a report whose summary is a mood. Round 113 reads `acceptance_report.json`, which is the run's own arithmetic, and holds three things to it: the report's case count must equal the run's `total`, its PASS count must equal the run's `passed`, and its summary word must agree with that count. When the two files name different runs there is nothing to compare, and the check says so by name rather than passing quietly -- a count taken from another run is the count of another run. Two negatives, both built in a temporary copy: a tree whose report has one case flipped to FAIL is refused because one of the two counts was written by hand; a tree whose report names run 0 is refused because the count belongs to another run.
