# The key that signs reports

`report-signing-2026.pub.pem` is the public half of an Ed25519 key. Its identifier is
`ed25519:658a2ae150e0cbd5`, the first sixteen hex digits of the sha256 of its DER encoding. Every
signature file carries that identifier, and a verifier refuses a signature whose identifier does not
match the key it was handed. That refusal is the point: a signature is only meaningful next to the
key you decided to trust.

## What is published and what is not

| item | where | why |
|---|---|---|
| public key | this directory, in the repository | a reader needs it and it is meant to be copied |
| private key | the operator's machine, outside the repository, mode 0600 | a repository that holds a signing key has published it |
| signature | beside each report, `<report>.sig` | travels with the bytes it covers |

The private key path is `~/.orb_report_key.pem`. It is not in the repository, not in the archive, and
not in CI. CI can verify a signature; it cannot produce one, and that is deliberate -- a build that
can sign is a build that can sign anything.

## Rotating a key

A key is named by the year it was made. A new key is published under a new name; the old public key
stays in this directory forever, because reports signed with it must remain checkable after rotation.
Removing an old public key would silently turn old reports into unverifiable ones, which is a way of
retracting them without saying so.

## Revoking a key

`revocations.json` sits here, beside the key, and is read offline by both the signer and the
independent verifier. An entry names the key id, a date, a kind and a reason; the newest entry for a
key wins.

Two kinds, because one would have to fail at something:

| kind | counts as | what it is for |
|---|---|---|
| `compromised` | nothing this key signed, at any date | a stolen key must not protect its own past |
| `retired` | signatures dated on or before the entry; nothing after | an old key must not retract a year of reports |

```
python reports/sign.py --revoke ed25519:658a2ae150e0cbd5 --kind retired \
    --why "replaced at the end of the year; the new key signs from January"
```

A reader without the table gets a failed fact, not a silent pass: not seeing the table means not
being able to tell whether the key still counts, and "probably" is not a verdict. The signer refuses
any key that has an entry at all.

The table carries no signature of its own, because the key that would sign it may be the key it
revokes. That gap, and what would close it, is written out on `docs/key-revocation.md`.

## What a signature here means

It means one holder signed these exact bytes. It does not mean the result is true, the evidence is
complete, or any person approved the report. Those are separate objects, and the pages that carry
them are separate pages.

## The second key: who says somebody is looking

`standing-2026.pub.pem` is the public half of a second Ed25519 key, `ed25519:40970108745af73b`, and it
signs one thing: the note that says a dispute older than thirty days is still being attended to. It is not
the key that answers disputes, and a note carrying the answering key's id is refused by name. That is the
whole point of a second file: an answerer certifying that they are not behind on their own queue is a
sentence with no content, and one key could not tell the two jobs apart.

| job | key | private half | what it signs |
|---|---|---|---|
| answer a dispute | `report-signing-2026.pub.pem` | `~/.orb_report_key.pem` | `claim_sha256|why_sha256|more|weighed|led_to|answered_on` |
| say who is looking | `standing-2026.pub.pem` | `~/.orb_standing_key.pem` | `claim_sha256|pending_sha256|pending_by|pending_on` |

Both public halves sit here, both are revocable through `revocations.json`, and neither private half is in
the repository. One operator holds both today, which makes the separation a role and not two people; that
limit is written down in `docs/render-order.md` rather than papered over.


## The custody chain: who holds which key, and who let go of it

`release/custody.jsonl` says which key is in which role. Every line names `role`, `kid`, `holder`, `from` and
`at`, and is signed by the key it names over exactly those five fields:

```
python release/standing.py --show     # the two ids, the two holders, and whether either is split
python release/standing.py --check    # every objection to the chain
```

A first line for a role has `from: null`. A later line is a handover, must name the key it took over from, and
must also carry `accepts` -- the same five fields signed by the key being left behind. Without that second
signature the line is refused: a role that changes hands on the arriving party's word alone is a claim to a
role, not a transfer of one. One key may not appear in both roles, which is round 55's rule stated where a
reader can check it.

Both lines in this repository name the same holder, `Steven Zhao`, and the tools print that rather than
smoothing it: the split is between keys, not between people. The `custody` block in
`release/dispute-state.json` is what makes a later change to that arrangement visible instead of silent.


## The end date: a custody line that never ends is a claim nobody has to confirm

Every line in `release/custody.jsonl` carries `until`, the last day it speaks for its role, and it is signed
with the other five fields:

```
role|kid|holder|from|at|until
python release/standing.py --check --as-of 2027-12-10   # who holds a role on a day that has not happened
```

A line may not speak for more than 365 days, and a line with no end date is refused when it is written. After
the last line for a role stops speaking, that role has no holder at all -- not an old one, none -- and the
signer's gate refuses the key until somebody renews the line.

A renewal is the same key saying "still me": `from` is its own id, `renews: true`, and the end date must move
forward past the line it replaces. It carries no `accepts`, because there is nobody else to ask, and the tools
print that rather than implying the renewal was witnessed.

Both roles in this repository currently speak until 2027-12-09. On 2027-12-10, `--check` turns red on its own,
without anybody editing anything: the failure is scheduled in the file the claim is made in.

## The anchor, and what it means for these keys

Since round 58 the two keys also sign `release/custody-anchor.json`: the number of custody lines each role
has, and a sha256 head over every signed line in that role, in one message:

```
anchor|answering=<count>:<head>|standing=<count>:<head>|at|until
```

Both signatures are required. The anchor is dated and expires; the current one is dated 2026-12-09 and speaks
until 2027-12-09. Any change to `release/custody.jsonl` -- a handover or a renewal -- makes the anchor stale,
and both `release/standing.py --check` and `release/dispute.py --check` refuse until the anchor is re-signed
by both keys:

```
python release/standing.py --anchor --answering-key <answering.pem> --standing-key <standing.pem>
```

That is the point of the file. A chain can be shortened and still verify; it cannot be shortened and still
match a length two keys signed for.

## The witness line

Since round 59 the anchor's head is also recorded as having been published somewhere else, in
`release/witness.jsonl`, one line per publication. The line is not signed: it restates numbers the anchor has
already signed twice, and adding a third signature by the same two keys would add ceremony, not evidence. What
the log enforces is history: the counts may only rise, one length has one head, and the last line must be
about the anchor that is in the tree.

The current line is dated 2026-12-09 and names `git:zhaoxinghua09-cell/ai-seats-bridge`. If the anchor is
re-signed, the witness log has to grow with it:

```
python release/witness.py --emit --where git:owner/repo
```

and the text it prints is meant to be pasted somewhere that survives this repository -- which, today, is a
second repository under the same account. That is a second location, not an independent witness, and the
README says so rather than letting the word do the work.

## The timestamp

`trust/tsa/pins.json` names the authorities whose tokens this tree accepts. A pin is the digest of a
SubjectPublicKeyInfo -- the key at the end of the chain -- plus the policy OID that authority issues under.
Nothing else about a token is believed: the imprint is recomputed from the witness line, the signature is
checked over the DER of the signed attributes, and the chain is walked to the pinned key with validity judged
at the token's own time.

The certificate the pin was taken from is in this directory as `digicert-trusted-root-g4.pem`, so a reader can
see what was pinned without running anything. It is a copy for reading, not an input: deleting it would not
change a single check, and replacing it would change nothing except the reader's convenience. The pin, not
the file, is what the verifier uses.

This is a weaker instrument than the two keys in `trust/keys/`, and deliberately so. A key in this tree says
"this repository said this"; a token says "somebody outside agreed that these bytes existed on that date".
Neither says the claim is true. The difference is that the second one cannot be re-dated by whoever wrote it.

## The attempt log: the asks that produced no token

`release/stamps/index.jsonl` records the tokens that exist. That is the successful half of the story, and
on its own it is exactly the half that cannot distinguish "the authority was unreachable" from "nobody
asked". So the asking side keeps its own file:

    release/stamps/attempts.jsonl     on | for_day | line_sha256 | outcome | why | tsa [| token_sha256]

`outcome` is `issued`, `unavailable`, or `refused`. `release/stamp.py --emit` writes a row on every path,
including the paths that raise, so the failure is recorded before it can be forgotten.

The two rules that read it:

- a witness line with no token is accepted only while it is younger than `MAX_WAIT_DAYS` (2) **and** has an
  attempt row behind it; the render names it as waiting rather than passing it silently;
- the attempt's own day may not sit more than `MAX_WAIT_DAYS` before the day of the line it is for.

Rows may carry `backfilled_on` when they were reconstructed from a token's `gen_time` rather than written at
the moment of asking. The two rows at the top of the file carry it. A row without it claims to have been
written when the ask happened, and nothing in this tree can prove that claim -- which is written here, in
the same file's neighbourhood, rather than left for someone to discover.

One more rule reads this file and not the tokens: a row whose `outcome` is `issued` while no token is filed
under that line is refused. An optimistic line in an attempt log costs nothing to write and would otherwise
be the cheapest way to make a stale witness line look temporarily acceptable.

## The wait account: how late each date was

The tokens say when a clock answered. They do not, on their own, say whether the answer came soon enough to
count as "published on the day it claims". That question is answered by four numbers and a digest:

    python release/wait.py --credential
    orb-wait v1 lines=2 dated=2 open=0 worst=0 b1b2c9110a2e

`worst` is the largest number of days between the day a witness line claims and the day a clock answered for
it. `open` counts the lines still waiting. The digest is over one canonical line per witness line -- day, line
digest, the day it was dated, the token's `gen_time`, and the wait in days -- so two trees with different
histories cannot print the same credential.

A reader can recompute all of it from three files and no code of ours; `offline_verifier/verify.py` does
exactly that and prints the credential it derived, so the two strings can be compared. `--compare "<the
credential you were given>"` answers whether this tree reproduces it.

Two limits written down rather than discovered later: the credential is a hash, not a proof, so equality
means the arithmetic agrees, not that the record of asking was written honestly; and the attempt log it reads
is unsigned. The tokens, not this account, are the evidence about time.

## What the loop measurement reads, and what it cannot

`publish/release-loop.json` is a reading of commit subjects: which round each commit belongs to, what kind of
act it was, and what share of the loop was overhead. Round 63 widened the reader to strip a conventional-commit
prefix (`feat(dispute): `, `chore(census): `) and look for the round number after it. Re-taken, the same log
reads **38 closed rounds, 466 commits, 46.1% overhead**, where it read 28 rounds and 41.9% before: nine rounds
were invisible, and every `re-sign` had been counted as work.

Two rounds are named in the tool's own tables because the recount can now see them and their gates fail: round
56 (four commits behind its census) and round 60 (two census freezes, after a fix that had to land). Both
entries say what happened and that the gate could not see the round while it was running.

Where the reader stops: rounds 38 to 47 and rounds 49 to 50 named no round anywhere in their subject, so they
remain one declared span rather than an invented numbering. And a subject that lies is still counted wrong --
this is prose read carefully, not a proof.

## What "the round" means now, and why the key matters

`Round: N` in the trailer block is the one place in a commit where the round number is a field rather than a
sentence. It is read with `%(trailers:key=Round,valueonly)`, so git does the parsing, matching is
case-insensitive, and `key=` implies `only` -- the field can only hold trailers someone wrote for this purpose.
Nothing is signed here: a trailer is as forgeable as a subject, and both are only as good as the push access
that wrote them. What changed is that a reader no longer has to agree with us about how a sentence is phrased
in order to check the boundary.

The measurement prints where each closed-round commit got its round: `by_footer` 0, `by_subject` 352,
`unnumbered` 118, disagreements 0. The zero is honest and temporary -- the trailer starts with this round --
and the 118 are commits that never named a round and were counted by position alone. A trailer is not a
signature and this round claims nothing about who wrote one; it claims only that the slot exists, that git
parses it the same way for everyone, and that the count now says how much of itself still depends on prose.

## The list behind the count

`publish/release-loop.json` carries `unnumbered_list`: the commits counted into closed rounds that name no
round anywhere, each with its round, sha and subject, sorted by round then sha. It is 118 entries over 475
closed-round commits. Nothing here is signed and nothing is claimed about who wrote these commits -- what is
claimed is narrower and checkable: the count and the list are the same set, the list is in an order two
readers would reproduce, and `check()` compares it to the log line by line rather than to its own total.

The attribution beside it reads `by_footer` 5, `by_subject` 352, `unnumbered` 118, disagreements 0. The 5 is
the first non-zero the footer count has had: round 64 introduced the trailer and could not be in the table it
made, so it appears only now that round 65 has closed it.

### Round 65, after the census: one outside line, and what it does not cover

The first line in `REPORTS.md` written by someone outside this repository appeared between census v215 and
the end of the push: an outside run record for the conformance corpus at commit `90ee9938`. It does not touch
the key material in this directory and it does not recompute `orb-read` or `orb-wait`; it points at a commit,
which is checkable, and says what was run, which is a claim. The census was retaken so that the line is
inside a freeze rather than outside one.

## Where a commit landed, and what that says about the instrument

The census ledger is signed here for a reason that round 66 made concrete: it is the only record in the tree
that says at the same time which commit the tree was and which round was over, and it is what lets an
unnumbered commit be placed without reading a subject line. `git rev-list <census commit>` needs no key and no
trust; the note on the ledger line needs the ledger to be the one that was frozen.

What the second reading shows is uncomfortable and belongs here rather than in a footnote: 91 of the 107
commits that could be bracketed landed in a later round than the one their date put them in, and 68 of those
landed in round 37's envelope because rounds 38 to 47 never named themselves. The key material in this
directory is not what is at stake in that; what is at stake is that a reading taken from a date order and a
reading taken from a freeze disagree about a third of the commits, and both are checkable.

The fix is available and has not been made: counting commits by the census they were frozen into would move
round boundaries for ten rounds of history and change every number this project has published about its own
overhead. That is a decision, not a refactor, and it is written down here as one.

## What the ledger could be read for, in numbers

Round 67 finishes the accounting that rounds 66 and 67 opened: of the 141 lines in the census ledger, 52
name a round -- 41 in the opening clause, 11 as the only round named anywhere -- and 89 name none at all.
No line names two rounds without opening with one, which is the rule that keeps the note-reading step
reproducible with grep rather than dependent on which match a pattern returns first.

These four numbers are in this file and not in `publish/release-loop.json`, and the reason is the one
thing this round learned by failing: the first version published them, the census that carried that file
then wrote one more ledger line naming the round, and the same reading disagreed with the ledger one
commit later -- 141 against 142 with nothing changed in the history. A count that the act of freezing
moves can never agree with the tree that carries it, so the counts are printed by `release/loop.py --emit`
and the check refuses a file that publishes them.

Those 89 unread lines are why 13 of the 120 unnumbered commits stay unanchored, and why the interval
around them is thirteen rounds wide. That is a limit of the record, not of the key material in this
directory: nothing here changes if the ledger is signed by someone else, and nothing here would get
better if it were. What would get better is the count, and only by naming the round on a line written
before the freeze rather than after it.

The remaining exposure is unchanged and stated: 91 commits still land in a later round than the one their
date put them in, the instrument still refuses to choose between the two readings, and no one outside this
repository has re-run a single row.

## Round 68: one page, no key needed

Nothing about the key material changes this round, and that is the point of mentioning it. `publish/
explain.md` is readable by anyone, carries no signature, and asks for no trust: it is the derivation laid
out so that a reader can disagree with the rule. The two keys this project holds still answer two
different questions -- one signs replies, one signs standing -- and neither is a prerequisite for checking
a boundary row. A page that needed a key to be read would be a page only the key holder could dispute.

## Round 69: nothing about trust, and that is the point

No key material changes this round. `publish/explain.md` now spells out, for each of the thirteen commits
it refuses to place, the census sentence that is missing -- and every one of those sentences is a
statement about the record, checkable with two ancestry commands and a `grep`, not about who signed what.
The two keys still answer two different questions, and a reader who wants to know why a boundary row says
"not placed" needs neither of them. The page's own limit is unchanged and still printed on the page: it is
rendered by the same code that derives the rows, so it is a readable copy, not a second measurement, and
no one outside this repository has yet re-run a single row.

## Round 70: the refusal door needs no key either

Nothing about key material changes this round, and the new door was built to keep it that way.
`release/dispute-intake.py` now accepts a complaint about a refusal as four plain lines -- who, refusal,
recomputed, ran -- and checks it against the table in `publish/explain.md`, which is public text with no
signature on it. Filing one needs no key, reading one needs no key, and the answer to one goes through
the same signed reply path as every other dispute: `release/dispute.py`, the reply key
`ed25519:658a2ae150e0cbd5`, and `offline_verifier/verify.py --key trust/keys/report-public.pem`.

The distinction the two keys carry is unchanged and still worth stating: the reply key says who answered,
the standing key says what this repository will and will not claim about itself, and neither is a
precondition for deciding whether a commit is inside a census. A reader who thinks the page has wrongly
refused a commit can settle most of it by running the two `git merge-base --is-ancestor` calls printed on
the page, which is why the draft has to name that command. The remaining question -- whether the filer is
right -- is answered by us, signed, and open to being judged by anyone holding the public key on file.

## Round 71: the seventh signed field, and why it cost no key anything

The answer to a dispute is signed over seven fields now instead of six: the last one is the digest of the
row of `publish/explain.md` the answer quotes, and it is empty for an answer that quotes nothing. This is
the second time the signed shape has been widened -- round 48 put the reason into it by digest -- and the
first time it has been widened for free, because `release/disputes.jsonl` is still zero bytes. A shape that
has never carried a signature can still be changed; that is the whole reason the change is safe, and it is
worth writing down rather than leaving as an accident.

Nothing about the keys moves. `ed25519:658a2ae150e0cbd5` still signs answers and
`ed25519:40970108745af73b` still signs standing, `offline_verifier/verify.py --key
trust/keys/report-public.pem` still checks an answer from the bytes and the public key alone, and the
seventh field needs no new key material: it is one more string inside the message the existing key already
signs. A verifier written against the six-field message would refuse these answers by name rather than
verify them against a rule the record never claimed -- which is the intended behaviour, and the reason the
record publishes its shape at all.

## Round 72: the public key is now enough to judge one answer

Until this round, checking an answer took two keys' worth of context and a checkout: the digest comes from
the page line, the message from the row, the revocation state from a table beside the key. Round 72 adds
`verify.py --answer <file> --key <pub>`, and the key is now the only thing you need besides the answer.

Nothing new is signed, so no new key material is needed. The revocation check reuses the same table
(`revocations.json` beside the public key), and its two kinds keep their meaning: `compromised` voids
everything the key ever signed; `retired` only voids what is dated after the retirement. An entry with a
kind this verifier does not know is treated as a refusal, not a pass — a table that says something
unexpected is a table you cannot read.

One consequence worth stating plainly: the reader holding the answer and the key still cannot learn that
the quoted row was ever on the page. That is a claim about committed history, and it needs the repository.
This mode answers the narrower question honestly instead of blurring the two.

Self-tests 84/84. A live answer built from the `690ef959ec4c` row and signed with the report key verified
from outside the tree with ten facts and zero refused.

## Round 73: the key is enough, and no library is needed to use it

`offline_verifier/check-answer.py` reads the public key with a regular expression and verifies the
signature with an ed25519 implementation written inside itself, so a reader with `python3` and this
file can check an answer on a machine that has nothing installed. The key id it prints is sha256 over
the whole SubjectPublicKeyInfo, first sixteen hex — the same name the tree uses, which matters
because a key id taken over the 32 raw bytes would look right and disagree with every record here.

The revocation table is read from `revocations.json` beside the public key, same file, same two
kinds. A missing table is a refusal, not a pass: "I could not tell whether this key still counted"
is not the same sentence as "it counted", and printing the first as the second is how a silence
becomes a clean bill.

No new key material. Nothing new is signed. The same answer, the same key, one fewer dependency.

## Round 74: which key id a receipt may name

`receipts/answer_receipt.py` accepts a key id only if it can compute that id from a PEM sitting in this
directory. There is no allow-list to drift out of date and no stored copy of the hash: the reader walks
`trust/keys/*.pub.pem`, derives the id over the whole SubjectPublicKeyInfo, and compares. A receipt naming
`ed25519:658a2ae150e0cbd5` is accepted because `report-signing-2026.pub.pem` hashes to it; a receipt naming a
key we never published is refused before anyone argues about the answer.

The same rule applies to the answer hash: it must be the sha256 prefix of a file in `outward/answers/`,
computed from those bytes at check time. So a receipt cannot be about a document that does not exist here,
which is the cheapest way for a receipt to be wrong.

No new key material, and no key is reissued this round. The maintainers list that decides `outside` from
`own dry run` is `trust/maintainers.json` — a list of logins, not a list of keys, and it is worth exactly as
much as it is honest.

## Round 75: the maintainers list is now part of what a receipt means

This directory is about keys, and the round-74 receipt path judges a login rather than a signature: the
check is `trust/maintainers.json`, not a PEM here. Round 75 put that list on the same footing as the key
material by giving every ledger row the digest of the list it was judged against, and by making
`receipts/answer_receipt.py --check-ledger` compare that digest with every version the file has had in git.

The rule this follows is the one the key table already followed: a name for a thing is computed from the
bytes of that thing, never typed from memory. A row that says `outside` against a digest the file never
had is a row rewritten after the fact, and it is refused by the same program that would have written it.

No new key material, no reissue. The maintainers list has had exactly one digest in this history, and
`--check-ledger` says so every time it runs.
## The list's own history is a published file, and it is not a key

`trust/maintainers.json` decides one word: whether a submitted receipt is recorded `outside` or `own dry run`.
A digest of that file is attached to every ledger row, so that an edit to the list cannot silently reclassify
a row already written. Reading that digest back needs the list's history, and the history is now published:
`outward/maintainers-history.json`, written by `python3 receipts/answer_receipt.py --write-history`, holding
every version git has with its commit, its date, its sha256 prefix and the logins on it.

This is a record, not a credential, and it is not signed. It is worth what rebuilding it costs: anyone with
the public repository runs the same command and diffs the result. What it buys is that the answer to "was
this row judged against a version that existed" no longer depends on having a `.git` directory — the archive
we ship is a zip, and the check used to answer that question by accusing every row in it.

`--check-history` fails when the published file has fallen behind the list. Stale is not cosmetic here: the
next honest row would name a digest the published file does not carry, and the reader whose copy has no git
would have no way to tell that row from one rewritten after the fact. Neither the file nor the digest says
anything about whether the list itself is honest — it is edited by the same people whose standing it decides.


### §77 · 默认调用读到的是哪一份历史

不带参数的 `--check-ledger` 过去只读 `git log`，所以在发出去的压缩包里（没有 `.git`）它没有历史、每一行都答
`unchecked`，而发布件就在隔壁没被读。`history_for_ledger()` 现在返回摘要、来源和原因：git 在前，因为工作副本
能看见发布件可能漏掉的版本；`outward/maintainers-history.json` 在后，因为压缩包只有它；摘要行打印是哪个答的。
`--history <path>` 仍可覆盖两者。

磁盘上名单的摘要若不在任何已发布版本里，检查会在逐行之前按摘要拒绝一次——要么改了没提交，要么发布件落后，
两种都让台账按读者拿不到的版本判定。程序看得见症状、看不见原因，因此只写症状不猜原因。零行时同样触发：
一份没人能核的名单，在有人被它判过之前就已经一文不值。


### §78 · 第二意见本来拿得到，没有去拿

`--check-ledger --both` 用 git 和发布件各判一次，把两种读法连同来源打出来，再把每处差异标上是哪一侧说的；任何差异退出 1。
只有一个源可读时，它打印 `one source only: ... there is nothing to compare it with, which is not agreement`，而不是一句清白。

这个开关要守住的分界：两种读法一致是对来源的证据，一种读法只是一个来源的证据。只有一种读法却说「一致」，就是报告了一个
它不可能得出的结论——正是这座台子专门在别人工作里抓的那种错。


### §79 · 对照现在是一条可以带走的行，而不是一句话

`--check-ledger --both --credential` 打印 `orb-ledger-dual v1 rows= sources= agree= git= published=`，
每个摘要都取自那条读法的规范化渲染。只有一种读法的副本打印 `agree=n/a`；`--check-credential "<line>"`
把这一行重新推导一遍，逐字段点名拒绝。

这一行故意与副本绑定：在解包目录里取的行（`sources=1 agree=n/a`）在工作副本里会被三条字段拒绝，
而工作副本的行也不是关于解包目录能看见什么的断言。两个方向都拒绝，不调和。


### §80 · 那一行已发布，而且它是门

`outward/ledger-dual.txt` 带着 `orb-ledger-dual v1` 那一行，表头写明它证明什么、不证明什么。`--check-dual` 用旁边的字节重推；
改了台账、名单或名单的发布历史，CI 会红，直到重跑 `--write-dual`。文件不在、没有行、有两行，三种情形各自按名字拒绝。

本树里 `git=` 与 `published=` 相等，这是写进文件里的诚实边界：零行时两种读法相同，所以摘要一致。这只说明两种读法一致，
不说明任一来源诚实。


#### §80b · 来源更少不是缺陷

在解包目录里跑，`--check-dual` 曾把自家的发布件判成 STALE——那一行是在能读两个来源处写的，而 zip 只带一个。
现在它打印第三种状态：`current in this copy's part`，点名 `git`、`sources`、`agree` 三项此处无法核验，
同时仍拒行数与 `published=` 摘要（压缩包推得出来）。压缩包里改了台账或名单仍会红。


#### §81 · 压缩包是被检查的对象，不是产物

`--make-archive` 写我们真正发的那份（受管文件，不含 `.git`）；`--check-archive` 把它解到没有 `.git` 的目录，让这份拷贝判自己——发布行必须回 `current in this copy's part` 并点名它推不出的字段——再把行数与 `published=` 摘要各改一次，两次都必须被这份拷贝拒。压缩包里的检查若放过了被改的行，直接报为橡皮章。两条命令都进 CI，所以读者拿到的那一件就是被测试过的那一件。


#### §82 · 数量取自 census

`--check-archive` 从包里读出 `publish/inventory.json`，用它点名的 `files` 对包里真实的文件数：少了叫「缺一个文件」，多了叫「census 不知道的文件」，两种都不叫改进。本轮实测：把本轮归档里的一个答案删掉，738 对 739，被点名拒绝。


#### §83 · 交付留回执

`--check-archive --record` 往 `outward/archive-checks.jsonl` 写一行，带做这次读数的程序摘要；`--check-archive-record` 拒绝收工，除非最后一行是树里这个程序写的。于是「改了检查程序却没拿真包跑一遍」在 CI 里直接红。它做不到的：证明读者下载的那件就是记录里那件。


#### §83b · 你敲的那一行就是 bash 跑的那一行

本该换行处写成反引号，`run: |` 块被压成一行，bash 跑了后面那个词（`nvm`），提示输出进了 `sys.argv`，CI 在一个不相干的步名上变红。`docs/workflow_check.py` 现在按字节读每个工作流：会执行的反引号按行列拒绝，制表符拒绝，缩进少于所在块的行连两个数一起拒绝，空 `run: |`、末尾缺换行、CRLF 同样拒。注释、转义反引号、带引号 heredoc 不拒，因为 bash 不展开它们。自检 13/13；把第 83 轮的缺陷放回拷贝，在第 299 行第 92 列被拒。它不执行工作流，也看不见 `$(...)`。


#### §83c · 电池不许写进它评判的树

在仓库根跑 `acceptance.py --ci`，会让归档报告带 `run_id: local-<时间戳>`、`tree_dirty: true`——一次没有 workflow 编号、且来自已脏检出的运行；发布门正是拒这个。本地跑要用 `--out-dir`。归档报告已恢复到最后一个 workflow 运行的版本，parity 通过。


#### §84 · 记录点名文件，文件发布，文件数对 census

`--ship-archive ZIP` 先跑归档检查，只有通过才写 `orb-archive-check v1` 行，并往 `outward/shipped-archives.jsonl` 写一条带文件名、文件数、字节数、完整 sha256 的条目。`--check-archive-record` 现在拒绝「归档未以同一摘要和字节数发布」以及「文件数与 census 不符」。两个记录文件按名排除在归档外，因为文件不能包含关于自己摘要的记录。自检 95/95。做不到的：证明读者下载的那件就是清单里那件。


#### §85 · 归档带着这棵树点名的 census

`--ship-archive` 在写任何东西之前，先拒绝「归档里的 `publish/inventory.json` 版本与树上不同」「同版本但文件数不同」「完全没有 census」三种情况。两个记录文件从 `publish_parity` 的字节比对里豁免——因为记录某个已发摘要的行不能待在那个摘要所在的树里——但仍受「只增」校验约束，由 git 判断是不是「冻结那份＋追加的行」。量到的：这一轮只冻一次 census，前两轮分别是三次和六次。自检 98/98、47/47。做不到的：比较发生在发货那台机器上，拿着 zip 的读者得自己跑一次。


#### §86 · 读者的那次比较，写成了检查

发布行现在带 `census=v262@ecb01392`——文件所带的 census，发货门已经证明它等于树上那版——于是 `--check-archive-record` 能在事后重判这个一致，而不只在柜台判一次，并同时拒绝「落后一版」与「什么都没写」。`--check-archive-against ZIP` 把读者手里的文件当主体：在这里哈希它的字节，再拿记录关于同名文件说的话来对——摘要、长度、以及文件所带的 census 对读者正在读的那棵树的 census。自检 106/106。做不到的：证明读者取到的那棵树就是 GitHub 上那棵。


#### §87 · 拷贝必须自己站得住

`--check-archive-against` 现在多了一条不信记录任何话的腿：`archive_problems()` 把拷贝解出来，让它读自己那行读数，把那行做两次手脚，两次都必须被拒绝。用真实交付件的演练：把双读行里的 `rows=0` 改成 `rows=999` 重新打包，再发布一条点名它自己摘要的清单——摘要腿说「没问题」，第二条腿用拷贝自己的话拒绝。`--no-self-check` 可以关掉这条腿并明说。自检 111/111。做不到的：证明文件里那套检查器是诚实写成的。


#### §87b · census 后的豁免变成了一道核

`AFTER_CENSUS_EXCUSED` 里只有第 85 轮一条，往后每轮都得再加一条。它被退休了：census 之后的提交，只有在它碰到的每个路径都是那两个记录文件之一时才允许，逐个提交用 `git show --name-only` 读；其它情况一律拒绝并点名那个路径。在这台机器的历史上，这是两条 note、零拒绝。`loop --selftest` 70/70。边界：它证明提交碰到了哪些路径，不证明为什么。

#### §87c · 合并之后，两个 v264 都在，账上只能有一个是真的

第 86 轮的 v264 与另一条线的 v264 同父不同树。合并后这一轮在合并树上重冻了 v266、v267，并把第 86 轮
的两个提交（另一个座位的一次 census 与一个合并提交）写进两张豁免表，各自说清是哪一个、碰了哪些路径。
没有人把另一个座位的 census 号改掉：冻住的读数是一个事实，改写事实比记下它更便宜、也更坏。

#### §88 · 注记写在压缩包注释里，因为它不能写进它所描述的树

`orb-archive-source v1 commit=… tree=… files=…` 放在 zip 注释，不在任何文件里：一个文件装不下包含它
自己那棵树的哈希。检查会先看注释里的 `tree=` 是否等于 GitHub 报的那个提交的树——不等就在比文件之前
被拒——再把去掉两个记录文件后的树逐字节对上。没有注记的旧包退回 census 提交，并且被拒。

#### §89 · 账上的每一行，点着的是推送之后才查得到的提交

`--ship-archive` 现在先问 GitHub：这个包点名的提交能不能读到、字节与它是否相符。查不到就什么都不写，
并在拒绝里说「先推、后记」。记录行因此从 census 之后的「打包时」挪到「推送后」，仍是唯二允许落在
census 之后的文件。行里带 `tree` 与 `tree_at_commit` 两个数，读者不必先跑一遍才知道该比哪一对。

#### §90 · 外部那一行里的检查器摘要，把一次运行绑在判过这个文件的那份拷贝上

`--outside-run` 打出的行带 `tool=`，桌子要求它等于发布那一行里的 `tool=`。所以用新程序去跑旧包、
或者把一行改标成别人的登录名，都过不了桌。候选行还会被比对数、树、census 与发布日；早于发布日的行被拒。

#### §91 · 收件台账只追加，且与归档互斥

`outward/outside-runs.jsonl` 与另两个记录文件一样被排除在归档之外（归档不能携带关于自己的记录），
在发布一致性检查里按名字豁免、只许追加。行里带登录名、文件名、日期、树、census、检查器摘要与原始那一行；
重复键是（文件、登录名、日期）。

#### §92 · 机器标签是十六进制摘要，不是主机名

`host=` 由平台、机器名、机器类型三者算出，取前十六位十六进制；行里不出现主机名或地址。桌子拒收 host 等于
检查机的行，也拒收不是十六位的值。台账按机器列出数量，但**一台机器多个登录名只是注释，不是拒绝**——
台账还没有行，没有证据可依。

### §93 · The machine's name comes from outside the tree

`host_ident()` asks Windows for `MachineGuid` (written at install time, readable without this tree's
code), falls back to the interface's MAC address, and only then to the round-92 platform digest. The
line carries `host_src` beside `host` — `registry`, `mac`, or `platform` — so the reader can weigh the
name, and `platform` says plainly that the machine did not identify itself. The desk refuses
`host_src=given`: a name handed to the program is what the field exists to rule out. Here the two
differ (`44180f3e98c0e94e` from the registry against `290f8af4ccd78e36` from the fallback), which is
the standing evidence that the field is not the fallback renamed. Self-tests 145 → 149. Boundary
unchanged in kind: anything that can read the registry can print any tag, so this raises what a default
run needs to be trusted for, it does not prove where the run happened.

#### §94 · 名字带上来处与承诺

行里新加 `host_ev`（读到该值的具体位置：注册表值路径或 API 名）与 `host_check`（同一个底层值的另一份加盐摘要）。
任何能读到那台机器的人把两个数各自重算一遍，就知道这行有没有如实描述这个值——不必相信这个程序。
桌子要求来处与名字种类相符（`registry`→MachineGuid 路径，`mac`→`uuid.getnode`，`platform`→`none`/`none`），
并拒收「本机的承诺挂在别人机器名下」的行。`--host-fingerprint` 把这四个数打出来，供机器主人交付。自检 149→154。
仍然不是距离的证明：读过别人机器值的伪造者能凑出一致的一对。

#### §95 · 指纹绑在它被取样的那一行上

`host_bind = sha256("bind|host|src|ev|check|archive|sha256|by|checked_on")[:16]`：描述机器的六个数与那次运行
不可分割，桌子从这一行自己的字段重算。于是一枚来自外人机器的好指纹，不能再挪到别的归档、登录名或日期上。
`--host-fingerprint --for-archive ZIP --by LOGIN` 把整件事打成一行可张贴的 `orb-host-claim v1`。
这一轮先问「两份摘要能否被证明同源」——不能，文档如实这么写，而不是加一个永远答「是」的检查。自检 154→158。
bind 让指纹有归属，不让它变真：凭空造机器、自己算 bind 的人与自己一致，桌子会收下那一行。

#### §96 · 两种机器分开数

`ledger_split()` 把账上的行分成两类：指向一个能被重算的值的，与没有自我介绍的，台账两个数都打出来，从不合成一个。
当某行声称的是本机，桌子把来源、来处、承诺三样都对着本机此刻读到的东西核，每一处不符单独点名，而不是只说「一对里有一个被改过」。
对别的机器，桌子仍只查形状与自洽，查不了值——这一点现在是台账里一个打出来的计数，而不是文档里的免责。自检 158→161。

#### §97 · 抛异常的检查不算一次回答

诊断是本仓库问自己「检查好不好」时读的那份文件。它对没通过的行走有三个词：FAIL、GAP、UNKNOWN。第 97 轮
加第四个 `BROKEN`：抛异常的检查根本没被问过，而汇总之前能把它当成"答过、答不上来"一起数。对这份信任说明
的后果是：一句不带「raised and measured nothing」的「9 of 10 checks pass」，才意味着十行都真的读了东西；
`--check` 也不会在有行从未跑过时印出干净的汇总。


#### §98 · 一个发现站了多久

本仓库自我诊断里的每个缺口现在都有日期：`diagnose/gap-age.json` 记下第一次出现、证据最后一次改变、被多少份报告原样带着；待办表打出这个数，并点名所有达到六次的缺口。这个数数的是报告，不是天数——这一点写在表里，因为一个读起来像时长、其实不是的数字，是这份仓库在别处拒绝过的那类说法。年龄是证据不是门：`--check` 不会因为发现旧而红，只会因为发现错而红。

#### §99 · 别人能不能得出同一个年龄

第 98 轮的年龄是作者自己对自己读出来的。第 99 轮多了一个读者：`offline_verifier/check-age.py`，只用标准库，重算缺口那一行的摘要、两个日期的先后、同措辞数与阈值的比较，以及待办页印出的那句话；当「报告数」本身不在给定字节里时，它返回 `PARTIAL` 而不是 `PASS`，退出码 3，凭据串写 `count=not-in-these-bytes`。关于年龄的异议，现在可以对着一件陌生人能跑的东西提，答复只有三种词，不是两种。
#### §100 · 搬得动的报告，与搬不动的短报告

防「树里的报告停在旧电池」这道门有两个出口，第二个（把新站登记成等待）在第 99 轮一轮里被用了两次，
因为「搬」意味着手工重打一份没人能核的文件。`stations/carry.py --run <id>` 现在读回工作流一直在打印的
字节与摘要，并拒绝：写着另一次运行的、树是脏的、分支不是 main 的、提交此仓库没有或不在 HEAD 之前的、
只带 JSON 一半的，以及——让它成为门的那一条——答出的站少于 `acceptance.py` 要求的 CI 站的报告。
搬，不能比答更省事，否则新站就不再被问了。

#### §101 · 一份红灯的报告搬不进来

验收步用 `set +e`，所以电池红了也会打印报告：65 过、8 不过、站一个不少、摘要完好。第 100 轮的工具核的
全是身份，从没读 `ok` —— 那份最不该搬的报告，正是它会搬的。现在它拒绝任何一个站没有 PASS 的报告并点出
这些站（run 49006987101 的真拒绝里八个站全列），也拒绝 `passed` / `total` 与自己行不符的、以及什么都不
计的。于是「树里的报告说这台机器是绿的」这句话，可以对着一道门提，而不是对着某个人的勤快。

#### §102 · 绿灯，是按谁家的规则绿的

一份报告可以是绿的，却是在回答这棵树早就不再问的问题。`binding.rule_version` 本来就说出了那次运行用的规则（三份文件的哈希），一直到本轮没人读它。现在门拒三种形状：没说规则的；说出的版本与它点名的提交算不出来的（用同三份文件在 `git show <commit>:<路径>` 上重算）；以及按这棵树已经走开的规则绿的 —— 「重跑，再搬那一份」。后两种分开命名，因为说谎和过期是两件不同的事需要分开争。这棵树里的报告早于本次规则移动，这一点写在 `docs/render-order.md` §102 里，而不是留给别人去发现。

#### §103 · 树里的报告也过得了它自己写的门

第 102 轮的门拒绝按树已离开的规则绿的报告，而树里的报告正是那一份。本轮把它改由本轮推送的提交的运行重造，并把整条链走完 —— 搬、重造、签名、锚（DigiCert 2026-12-12T20:17:14Z）、盖章、中文页、生命周期重发（理由入账，bd6196612c4b → cfd835ec8c16）、审计、信任、诊断。于是读者引用的数字，是在这棵树现在提问的规则下、由一次工作流运行产出的。`preflight.py` 每次运行都印两个版本，并拒绝没说规则的报告；旧规则下的报告可以留着，但它会明说自己欠一次重跑。

#### §104 · 指的不是「规则动过」，而是哪一份规则文件动过

当这棵树只会印两个版本号时，一句「这里的数字是在别的规则下量的」几乎没法回答：答案要么是「信我」，要么是「你证明给我看」。本轮让这句话变得可以指。`binding.rules` 每份规则文件一行摘要；preflight 现在拒绝不是那三份文件、不是那个顺序的行，拒绝哈希不回它印出的版本的行，并且在版本不同时指名动了的那份、给出两个摘要、把没动的也点出来。在这棵树上第一条真读数是：`the difference is in requirements/requirements.json (the report hashes d951278ee16c, this tree hashes 2b59413f1429); acceptance.py, governance/rule_changes.json did not move`。答复异议的人从此可以指一个文件名而不是一个哈希，读的人只查那一份、不必打开另外两份。它仍然说不出文件里是哪一处改动动了它 —— 摘要命名的是字节，不是意图。

#### §105 · 有人为这次移动答过吗

从这一轮起，答复一句异议要走两步而不是一步。第 104 轮指出是哪份文件，本轮说出树上的字节有没有一条写下的理由覆盖：`the move is registered as RC-nnnn`、或带两个摘要的 `no governance entry records these bytes`、或根本没被治理时的 `no governance entry covers it at all`。这听起来像簿记，直到看见原来缺的是什么：`requirements/requirements.json` —— 这棵树所有数字都拿它对照的那份 —— 完全不受治理，一行可以加在标尺上而不留一个字。现在它是受声明的规则，起点是 RC-0002，`governance/rule_changes.py --check` 在后续移动有自己的条目之前会一直拒绝这个文件。这道门在建成过程中咬了两次：一次是 R159 登记，一次是五次重签动了同一份文件的字节却没动任何承诺（RC-0004）。它查不了的，是那条理由是不是好理由。

#### §106 · 登记册自己那条路径怎么读

第 105 轮给每条漂移句配了一句「有没有人答过」，而在其中一个文件上那句永远读到 `no governance entry covers it at all` —— 那就是登记册本身。记录所有标尺为何移动的那份文件，恰恰是它自己的移动不需要理由的那一份。文件没法装下自己字节的摘要，于是第 106 轮改用前缀：一条关于登记册的条目，记录的是它之前那些条目的摘要，从同一个文件重算。追加不花钱；改写、插入、删除都会被指名拒绝，并给出两个摘要。此后关于这份文件的回答读作 `the move is registered as RC-0006 -- the register governs itself by prefix, so its entry names the entries behind it rather than these bytes`。它关上的是静默改动的门，不是「句子说得通」那道门：作者仍可在同一段时间里把条目与理由一起写出来，而摘要会同意的，正是这两样。

#### §107 · 理由要能指到一件东西

第 105 轮给规则移动配了写下的理由，第 106 轮让登记册为自己作答；理由的**内容**始终没被检验，只数了词数。现在条目还要回答一句：你读了什么。每条带一个读数——生命周期日志里的报告字节、发布台账里的某次 census、某个日志提到过的 run、或某个哈希对得上的文件——`--check` 在树里把它找出来。九条旧条目的回填重写了 `RC-0006` 记录的前缀摘要，于是第 106 轮的门当场拒绝了自己作者的手——这是这些检查不是摆设的最清楚的证据。仍然回答不了的是：那次读数是否支持这条理由，而任何摘要都决定不了这件事。

#### §108 · 引证打不打得开

第 107 轮接受四种读数，其中 `census` 指的是每轮被替换掉的冻结树。于是异议可以指到一条看起来有出处、却走不到任何地方的条目——比承认「只写了句话」更糟。这一种删掉，十一条重指到生命周期日志仍持有的报告字节，census 引证连同原因一起被拒绝。重指动了登记册前缀覆盖的那五条，第 106 轮的门第二次拒绝了它的作者。引证现在证明的是「那件东西存在且能打开」；它不证明旁边那句话为真。

#### §109 · 句子与它所引的东西是否一致

第 108 轮让每条读数都打得开，到此为止。一句话可以点名一条真实存在的生命周期行，旁边放一个那行里没有的数字（「报告回答 424242 个站」，而报告回答 73），所有检查照样通过——它们查门，不查门上的字。第 109 轮起，读数那句话必须带一个两位以上数字，且每个这样的数字都要出现在它引的字节里；一个数字都没有的句子被拒绝，因为它无法与任何东西不一致。这条检查先咬住了本轮自己的两句话（需求编号 `R159`、`R161` 被写在并不含它们的生命周期行旁边），才轮到提交——对于这样一道门，唯一值得引的证据就是：它先拒绝了自己的作者。

#### §110 · 理由能不能被判假

第 109 轮证明了句子带着引证里的一个数字；数字不是断言，「seq 313 持有这些字节」对那行为真，却说不出那行能拒绝的任何东西。第 110 轮起，记录型读数（生命周期行、验收报告）必须带 `claim {field, op, value}`，`--check` 解析记录并比较该字段。记录里没有的字段会被连带它有哪些字段一起拒绝；值不符两个值都打印；记录型读数没有 claim 也拒绝，因为散文对任何记录都成立。文件型读数豁免，且豁免写进了需求：它的 id 本就是自己字节的摘要。外人现在能靠解析一行来证伪一条理由，这比散文允许的多；他们仍然挡不住作者挑一个必然为真的字段。

#### §111 · 字段能不能由作者挑

第 110 轮让作者挑 claim 查哪个字段，并把这个洞写在自己的末段。第 111 轮关上它：报告型读数只能 claim `sha256 startswith <它写的摘要>`，运行型只能 claim `run_id == <它写的运行>`；值不是所引摘要前缀的一律拒绝，于是「关于另一条记录的真断言」不能充当引证。本轮还记下自己的一处错：第 110 轮说自检从 17 条到 20 条，而提交的文件是 23 条。错数留在 `R164` 里，由 `R165` 更正——记下声称了什么的一行，比改成看起来正确的一行更有价值；自检条数自此由 `--selftest` 打印，不再由写这一节的人报。

#### §112 · 日志是否描述了那个文件

到第 111 轮为止，每条引证都对 `reports/lifecycle.jsonl` 自核，而这份日志与条目出自同一只手。第 112 轮把记录与字节比：若某行是它那份报告的最新一行，它声明的摘要必须等于现算的 `reports/<report_id>.json` 摘要。更早的行按设计豁免——它们描述的是被有意替换的字节，一份处处与今天文件一致的日志就不是日志。反例在临时副本里造出来，拒绝是演示的，不是断言的。仍未比较的是报告内容与它回答的站点，那是报告链的活，写在这里是为了让边界看得见。

#### §113 · 那些数字是不是那次运行的

第 112 轮把日志与文件比了。文件仍然是关于它自己的证词：它印着 `summary: PASS`、携着 73 个用例，而这两个数字没有一个被拿去和它点名的运行比——一份把一个用例判成 FAIL 却仍写 PASS 的报告，它的摘要是一种心情。第 113 轮读 `acceptance_report.json`（那是运行自己算出来的账），把三件事压上去：报告的用例数必须等于运行的 `total`，它的 PASS 数必须等于运行的 `passed`，它的摘要词必须与那个数一致。两个文件点名的运行不同时，没有可比的，检查按名字说出来而不是静静放过——取自另一次运行的计数就是另一次运行的计数。两个反例都在临时副本里造：报告里有一个用例被改成 FAIL 的树被拒，因为两个计数里有一个是手写的；报告点名运行 0 的树被拒，因为那是另一次运行的计数。
