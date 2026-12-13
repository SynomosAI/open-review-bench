# Where a receipt goes, and what it is worth

This directory is the return path. `offline_verifier/check-answer.py` prints one line; this reads it
back, and says what that line does and does not prove.

## Try it

Two files and `python3`, on any machine:

```
python3 offline_verifier/check-answer.py --answer outward/answers/690ef959ec4c.json \
        --key trust/keys/report-signing-2026.pub.pem --receipt
```

What it should print, on the tree at the census this file was written in:

```
orb-answer-check v1 facts=10 refused=0 verdict=PASS key=ed25519:658a2ae150e0cbd5 \
answer_sha256=dcb48ba0e45bbf73 history=not-checked
```

Then open an issue with the **I checked an answer** form and paste that line. A workflow reads it and
replies with `ACCEPTED` or `REFUSED` and the reason for each check. Nothing in your issue is executed.

## What the machine checks

Six things, and no more:

1. the line has the exact shape our checker prints, fields in order;
2. the fact and refusal counts are plausible and the verdict agrees with them;
3. the line admits `history=not-checked` — a receipt that claims otherwise is claiming more than the
   checker can know;
4. the key id is one this repository published, computed from the PEMs in `trust/keys/`;
5. the answer hash is a file in `outward/answers/`, computed from the bytes here;
6. the login that submitted it is not a maintainer's — see `trust/maintainers.json`.

## What it cannot check

Whether you ran anything. A receipt is a line of text; anyone can type it. The machine checks that the
line could have come from a real run and that it is about something we actually shipped, and it says
so in its reply rather than implying a person was verified.

For the same reason, a maintainer's receipt is filed as **own dry run** and is never counted as
outside evidence — including the receipts this repository generates about itself while testing this
path. `trust/maintainers.json` is the list that decides this, and every outside receipt in this
repository is only worth as much as that list is honest.

## The ledger

`outward/answer-receipts.jsonl` starts empty. It gains a row when a receipt arrives from a login that
is not on that list, and the row records the login, the standing, the key id and the answer hash — not
a verdict about the person. Today it holds zero rows, which is the honest state of a door that has
just been built.

Every row also records **which version of the list judged it**: a digest of `trust/maintainers.json`
as it stood when the row was written. That is the one field that makes an edit visible, because a
login list is the whole difference between `outside` and `own dry run`, and a list that can be edited
without trace can turn our own dry run into a second opinion by deletion.

```
python3 receipts/answer_receipt.py --check-ledger
```

reads the ledger back and refuses a row that: is the older schema, names no digest, names a digest
this file has never had, records a standing its own receipt no longer supports, or was judged against
a list that has since changed — the last one is reported as *the list changed after the row was
written*, not as a lie, because an edit that flips nobody's standing is still an edit a reader has to
be told about. Zero rows passes: an empty ledger and an unreadable one are not the same thing, and the
program says which it is looking at.

## Where that check gets its history, and what it says when it cannot get any

Deciding whether a row named a list version this file ever had means knowing every version the file
has had. There are two sources, and the archive you are probably holding has only the second:

```
python3 receipts/answer_receipt.py --check-ledger                                  # reads git log
python3 receipts/answer_receipt.py --check-ledger --history outward/maintainers-history.json
python3 receipts/answer_receipt.py --write-history                                # rebuild the list
```

`outward/maintainers-history.json` is every version of `trust/maintainers.json` git knows about, with
its commit, its date, its digest, and the logins on it. It is written by the same program, and its
own header says what it is worth: you can rebuild it with `--write-history` from the public repository
and diff the two. A copy of the tree with no `.git` in it — every zip we ship — can then be checked
without git, and that is the only reason the file exists.

The third state matters more than either source. With no git and no published list, the program does
**not** decide that each row cites a version that never existed; it counts the rows as `unchecked`,
prints the number, and says no digest list could be read. A missing source is not a verdict. The
version of this program before round 76 got that wrong, and got it wrong exactly in the shipped
archive: the check accused every row of citing a digest the file never had, because the only history
it could see was the one in `.git`, and a zip has none.

## Which source the plain call used, and why you do not have to know

Round 77 asks a smaller question than round 76: why should the reader of an extracted archive have to
pass `--history` at all? The default should be the strongest answer this copy can actually reach, and
it should say out loud which source answered.

```
python3 receipts/answer_receipt.py --check-ledger
```

now tries git first, and falls back to `outward/maintainers-history.json` when git cannot be read.
Git comes first because a working copy can see versions the published file may have missed; the
published file comes second because that is the only one a zip carries. The summary line names the
source and the reason, so the same command in two different copies does not print the same thing
while meaning different amounts:

```
ledger: 0 rows -- no receipt from anyone has arrived; the list's history has 1 digest(s),
  read from git (read from git log in this working copy)
ledger: 0 rows -- no receipt from anyone has arrived; the list's history has 1 digest(s),
  read from the published list (git cannot be read here, so the list's history was taken
  from maintainers-history.json)
```

The third source is none, and it is still named as none: `neither source: git cannot be read here
and no published digest list could be read either`. `--history <path>` still overrides both, for
when you want to check against a specific file rather than whichever is nearest.

One new refusal comes with this. If the list now on disk is not any version this history carries,
the check says so **once**, before the rows, instead of leaving it to appear row by row:

```
BROKEN the list on disk is 51cd236ae8ddce0e, and that is not one of the 1 version(s) this history
  carries -- either it was edited and not committed, or the published history has fallen behind it
```

Both halves are real failures with the same symptom. Edit the list and forget to commit it, and the
ledger's rows are being judged against a version no reader can obtain. Commit it and forget
`--write-history`, and the published file is behind the list, which is the state that makes the next
honest row look like a rewrite after the fact. The message names the digest on disk and the count of
versions it checked, and refuses to guess which of the two happened.

This is a check on the tree, not on any person: it fires with zero rows in the ledger, because a list
nobody can verify is worth nothing whether or not anyone has been judged by it yet.

## Two readings, and what they owe each other

Once the check can reach two sources, it has a new way to be wrong: it can reach one and report as if
that were the only answer. The published list can be behind git or ahead of it, and then the two
readings disagree about which rows are accused — each one confidently wrong about the rows the other
sees differently.

```
python3 receipts/answer_receipt.py --check-ledger --both
```

judges the ledger twice and prints both, then the difference:

```
ledger [git]: 0 row(s), 0 problem(s), 0 unchecked (read from git log in this working copy)
ledger [the published list]: 0 row(s), 1 problem(s), 0 unchecked (read from maintainers-history.json)
  BROKEN [the published list] the list on disk is 95280ef2ed0431ac, and that is not one of the 1
    version(s) this history carries -- either it was edited and not committed, or the published
    history has fallen behind it
  DISAGREE only the published list refuses: the list on disk is 95280ef2ed0431ac, ...
both readings: 1 difference(s); the two sources do not give the same answer
```

Any difference exits 1, and so does a problem inside either reading. When only one source can be read
the program says so and refuses to call it agreement:

```
one source only: the published list -- there is nothing to compare it with, which is not agreement
```

That sentence is the point of the flag. Two readings that match are evidence about the sources; one
reading is evidence about one source, and printing "agree" for it would be the same error this whole
line of work keeps finding in other people's checks. `selftest.yml` runs `--both` beside
`--check-history`, so a published list edited without `--write-history` fails in CI twice over: the
drift gate names it as stale, and the two readings name the rows that would have been judged
differently.

## One line you can carry, and recompute without trusting us

`--both` prints a verdict. A verdict is worth what the reader can check, so the same command can
print one line that names the reading instead of asserting it:

```
python3 receipts/answer_receipt.py --check-ledger --both --credential
  ->  orb-ledger-dual v1 rows=0 sources=2 agree=yes git=458f7b2871790cce published=458f7b2871790cce
```

Each digest is the sha256 of a canonical rendering of that reading — sorted keys, sorted lists, no
spaces — so it does not depend on the order a dictionary happened to iterate in. `rows` is the count,
`sources` is how many readings this copy could take, and `agree` is `yes`, `no` (with a `differences=`
count) or `n/a`. The word `n/a` is the important one: `sources=1` is never printed as agreement.

A reader who has the archive, and does not trust the line, runs:

```
python3 receipts/answer_receipt.py --check-credential "orb-ledger-dual v1 rows=0 ..."
```

which re-derives the line from the bytes in front of it and refuses every field that does not match,
by name — `the git= digest is deadbeefdeadbeef in the line and 458f7b2871790cce when this copy
re-derives it, so either the tree differs or the reading was not taken from these bytes`.

The line is **copy-specific on purpose**, and this is where it earns its keep: a credential taken in
an extracted archive says `sources=1 agree=n/a`, and checking it against a working copy that can read
git is refused — `the line says agree=n/a and this copy finds agree=yes`, `the line has no git= field`.
A line that travelled from the weaker copy to the stronger one cannot be passed off as the stronger
one's evidence, and a line from the stronger copy is not a claim about what the archive could see.
Both directions are refused by name rather than reconciled.

## And the archive carries it: `outward/ledger-dual.txt`

A line that exists only in a terminal scrollback is not published. `--write-dual` writes
`outward/ledger-dual.txt`: a short header saying what the file is, how to recompute it, and what it
does **not** prove, followed by the line itself.

```
python3 receipts/answer_receipt.py --write-dual     # write it from the bytes here
python3 receipts/answer_receipt.py --check-dual     # fail if the tree has moved since
```

`--check-dual` re-derives the line and refuses every field that does not match, which makes the
published line a gate and not a souvenir: `selftest.yml` runs it, so a change to the ledger, the
maintainers list or its published history without re-running `--write-dual` goes red. The refusal says
which file went stale and names the command that fixes it.

It has a third state, and it exists because the archive is the whole point. The line was written where
two sources were readable; a zip carries one. Calling that file stale would cry wolf at every reader of
every archive, and calling it current would pretend to have checked a field that is not there:

```
published line: current in this copy's part -- agree, git, sources cannot be checked here, because
  this copy can read fewer sources than the one that wrote the line; the fields it can derive agree
```

So the fields a weaker copy cannot derive are named as unchecked, and the fields it can derive — the
row count and the digest of the reading it did take — are still refused when they disagree. An edited
ledger or an edited published list in the archive still fails; only the fields the archive genuinely
cannot see are excused, and each one is printed by name.

## And the archive is run by itself, on every push

That third state was found the hard way: the check was green in the repository and called its own
shipped line `STALE` the first time it was read in an extracted zip. So the archive is now a subject
rather than an output, and CI does both halves:

```
python3 receipts/answer_receipt.py --make-archive OUT      # tracked files, no .git
python3 receipts/answer_receipt.py --check-archive OUT     # the copy inside judges itself
```

`--check-archive` refuses an archive that is not there, is not a zip, carries `.git` (a copy that can
read the repository's history is not the copy a reader gets), or lacks the program or the published
line. A sound archive is extracted into a directory with no `.git`, and the copy there runs its own
`--check-dual` (which must answer `current in this copy's part`, naming what it cannot derive) and its
own `--check-ledger --both`. Then the extracted line is doctored twice — the row count to `rows=999`,
the digest to `deadbeefdeadbeef` — and each edit must be refused. A check inside the archive that
passes a doctored line is reported as a rubber stamp, because that is what it would be.

What this proves: the artifact a reader gets was run, in the state it will be read in. What it does
not prove: that the reader runs it, or that the run happened anywhere but here.

The header is part of the artifact on purpose. A stranger who finds only this file should not have to
find this README first to learn the thing that matters most about it: the digests are digests of
**readings**, not of sources, so when both sources are readable and their readings are identical the
two digests are equal — and that equality says the readings agree, not that either source is honest.
The file also records how many sources the copy that wrote it could read, so a line taken in an
archive cannot be mistaken for a line taken in a working copy.

The count is read, not typed. Before anything is extracted, the archive's real file count is held
against the `files` that `publish/inventory.json` names -- the number the freeze wrote:

```
FAIL archive -- 738 file(s), census v249 names 739
  REFUSED the archive holds 738 file(s) and census v249 names 739: a file is missing
```

Fewer files is a missing file; more is a file the census does not know about. An archive with no census
file is refused before the count can be reported as unchecked, because "I could not tell how many files
there should be" is exactly the state that lets one go missing.

## And the check is recorded, because a habit is not a criterion

`--check-archive --record` appends one line to `outward/archive-checks.jsonl`, and the line names the
digest of the program that took the reading:

```
orb-archive-check v1 tool=60f33cbe4cd7ad62 files=739 bytes=2486417 sha256=080af094f126950b refused=0 verdict=PASS
```

`--check-archive-record` is the gate CI runs. It refuses a missing or empty record, a line whose
`tool=` is not this file's digest -- the checker changed after the last archive was run, so the artifact
has not been tested by the code that ships with it -- and a recorded failure. What it cannot do: prove
that the file a reader downloads is byte-for-byte the archive in the record.

## And the record names a file that was published

`--ship-archive ZIP` is how an archive enters the record. It runs the same check `--check-archive`
runs, and only if that passes does it write two lines from one reading: the `orb-archive-check v1` line
with a 16-character digest prefix, and an entry in `outward/shipped-archives.jsonl` carrying the
archive's name, file count, byte length and full sha256. An archive that fails publishes nothing.

`--check-archive-record` refuses a record whose archive is not in that list with the same digest and
byte length, and refuses a file count that disagrees with the census. The two record files are left out
of the archive by name, because writing the line changes the file that the line would name.

What it cannot do: prove that the zip a reader downloaded is the file in the list. The list gives the
reader a value to compare against; the comparison is theirs to run.

## And the file holds the tree's own census

`--ship-archive` refuses an archive whose `publish/inventory.json` names a different census version
than the tree's -- or the same version over a different file count, or no census at all. It refuses
before writing anything, so a shipped line always describes a file that is a copy of this tree.

The two record files are exempt from `publish_parity`'s byte comparison, because a line that records a
shipped digest cannot be inside the tree that digest is taken of. They are not exempt from being read:
`records_append_only` asks git whether each is the frozen file plus appended lines, so a rewrite or a
deletion is still refused.

What it cannot do: run the comparison on the reader's machine. A reader holding the zip can compare its
`publish/inventory.json` against the tree they fetched, and that is the whole check outside the repo.

## And the reader's comparison is a command, not an instruction

The published entry carries `census=v262@ecb01392`, the census the file holds. The shipping gate has
already proved that value equals the tree's; writing it down is what lets the agreement be re-judged
later.

```
python3 receipts/answer_receipt.py --check-archive-against ORB-....zip
```

takes the file as its subject: it hashes the bytes here and holds them against what the record says
about the file with this name -- the digest, the byte length, and the census the file carries against
the census of the tree being read. A file rebuilt from another tree fails on the digest; a file the
record never named is refused by name and the refusal lists what the record does name.

`--check-archive-record` re-judges the same facts without the file: it refuses a record one census
behind the tree, and refuses an entry that does not say which census its file carries.

What it cannot do: prove that the tree a reader fetched is the tree on GitHub. Fetch it again from the
commit the record names.

## And the file has to stand behind itself

`--check-archive-against` has two legs, and they answer different questions.

The first trusts the record: hash the bytes, compare with the digest the tree published for this name,
compare the census the file carries with the census of the tree you are reading. If the record says a
doctored file's digest, this leg agrees -- that is all a digest can say.

The second trusts nothing: `archive_problems()` extracts the copy, lets it read its own published line,
doctors that line twice, and requires both doctored runs to be refused by the copy itself. Every problem
it finds reads `the copy in your hands does not pass its own check:`. `--no-self-check` switches it off.

Drill, on the real archive: rewrite `rows=0` to `rows=999` in `outward/ledger-dual.txt`, rebuild, and
publish a list naming that file's own digest. The digest leg says `NO PROBLEM`; both legs refuse in the
copy's own words.

What it cannot do: prove that the checker inside the file was written honestly. That is not a check
missing -- it is a seat that has not arrived.

## And the ordering gate checks the claim instead of accepting it

A commit behind the census is allowed only when every path it touched is one of the two record files,
read from `git show --name-only` per commit. Anything else is refused and the path is named. A table
that grows one excuse per round stops being read; this one stopped growing in round 87.

## A round that shipped on a merged tree says which tree it read

This round's tree is not the tree the round started from. Another seat's fifty commits landed on
`origin/main` first, including its own census carrying the same number as ours. The fix is not a
renumbered freeze but a freeze on the merged tree, twice, because the loop reading had to be emitted
after the merge. `outward/shipped-archives.jsonl` carries the census the shipped archive was cut
from; if that census is `v267` and the tree is `16a7771d`, the reader holding the archive can check
both without asking us anything.

## §88 · A copy that names a commit can be checked against that commit

An archive built from this round on carries `orb-archive-source v1 commit=<sha> tree=<sha> files=<n>`
in its zip comment. `receipts/answer_receipt.py --check-tree-against <zip>` reads the copy into git's
tree hash, asks GitHub for the commit's tree and its listing, and compares. Two numbers come back and
they differ by design: the commit's own tree includes the two files that record archive checks, and a
copy cannot carry those, so the number your files match is that tree with those two paths removed.
`--offline` prints the number and refuses to call it a pass.

## §89 · Ship after the push, not before it

`outward/shipped-archives.jsonl` rows now carry `tree` (the hash of the files in the archive) and
`tree_at_commit` (the same tree with the two record files removed). More important than the fields is
the order: `--ship-archive` refuses to write a row for an archive whose commit GitHub cannot serve, so
a row can only be written after the push. Round 88 published a file whose note named a commit that
existed on one machine; the leg added in that round refused it, and this round made the refusal happen
before the row instead of after the reader.

## §90 · The line a reader pastes back

`python3 receipts/answer_receipt.py --outside-run ZIP --by LOGIN` runs the archive the way its reader
will and prints one line: login, name, file count, bytes, full digest, tree, census, checker digest,
fact count, refusal count, verdict, date. `--check-outside-row FILE` reads it back: the login must not
be a maintainer, the name and digest must be in `outward/shipped-archives.jsonl`, and the count, tree,
census and checker digest must be the ones that line carries; the date cannot be earlier than the
publication. A maintainer's own run is refused, so the outside count stays a count of other people --
which is still zero, and now a number a gate produced.

## §91 · Where a passed row goes

`--accept-outside-row FILE` runs the round-90 desk and, only on a pass, appends to
`outward/outside-runs.jsonl`: archive, sha256, login, day, tree, census, checker digest, facts, and the
pasted line. The key is (file, login, day), so the same run cannot be counted twice and the same file
on another day can. `--check-outside-ledger` re-asks every row against the published list as it now
stands, and refuses a row whose login is a maintainer's. The file is empty today: the count is zero and
`GAP-8E750B` reads it.

## §92 · Which machine answered

`--outside-run` adds `host=<16 hex>`, a digest of platform, node name and machine type; no hostname and
no address travels in the line. `--check-outside-row` and `--accept-outside-row` refuse a row whose host
is the machine doing the check — a run on the publishing machine is a dry run under whatever login it
wears. `--check-outside-ledger` prints rows, logins and machines, and reports (without refusing) a
machine that answered under more than one login, because the ledger is still empty and a rule written
from no data is a guess.

## §93 · Where the name of the machine comes from

`--outside-run` now prints `host=<16 hex> host_src=<registry|mac|platform>`. `host_ident()` takes the
Windows `MachineGuid` when the system offers one, else the interface's MAC address, else the round-92
platform digest — and it never raises, so a system that will not answer yields `host_src=platform` and
the line says so instead of promising otherwise. `--check-outside-row` and `--accept-outside-row`
refuse `host_src=given` (a name the program was handed) and refuse a source they do not know. The
ledger summary prints where its names came from. On this machine: registry, `44180f3e98c0e94e`,
distinct from the fallback `290f8af4ccd78e36`. Self-tests 145 → 149. Still not a proof of distance:
whatever can read the registry can write any tag.

## §94 · The name comes with its place and a number to recompute

`--outside-run` now writes `host_ev=` (the exact registry value, or `uuid.getnode`, or `none`) and
`host_check=` — a second digest of the same underlying value, salted differently, so that anyone who
can read that machine recomputes both numbers and sees whether the line told the truth about the value
without believing this program. `--check-outside-row` and `--accept-outside-row` require the place to
match the kind of name, require `platform` to carry `none`/`none`, and refuse this machine's commitment
under another machine's name. `--host-fingerprint` prints the four fields on their own. Self-tests
149 → 154. Boundary: a forger who has read another machine's value can produce a consistent pair; what
this adds is a check that lives outside our hands.

## §95 · The fingerprint belongs to the row it was taken for

`--outside-run` now ends its line with `host_bind`, a digest over host, source, place, commitment,
archive, digest, login and day — eight fields anyone can recompute, so a genuine fingerprint taken on
an outsider's machine cannot be pasted onto another archive, login or day without the bind disagreeing.
`--host-fingerprint --for-archive ZIP --by LOGIN` prints one postable `orb-host-claim v1` line. The
round asked first whether the two digests could be *proved* to come from one value; they cannot, and
that is written down rather than papered over with a check that always agrees. Self-tests 154 → 158.
Boundary: a forger who invents a machine and computes the bind for it is self-consistent, and the desk
will take that row.

## §96 · Counting the machines that can be checked apart from those that cannot

`--check-outside-ledger` now prints two numbers instead of one: how many rows point at a value anyone
who has that machine can recompute (`registry` or `mac`), and how many are machines that could not name
themselves (`platform`). `ledger_split()` computes the pair. When a row claims *this* machine the desk
holds source, place and commitment against what this machine reads and names each mismatch separately,
with the value it read quoted in the refusal. Self-tests 158 → 161. Boundary: for a machine that is not
this one the desk can check shape and self-agreement, not the value.

## §97 · When a check has never opened the file

The outside-receipt counter lives in `diagnose`. Between round 91 and round 96 the check that reads
`outward/outside-runs.jsonl` raised on every run (no `import io`), and the summary showed it as one
`UNKNOWN`. So the honest-looking zero in this file -- `0 row(s), 0 login(s), 0 machine(s)` -- was for six
rounds a zero produced by a check that had never read the ledger. It reads the same zero today; the
difference is that a row which raises is now `BROKEN`, is a P0 finding, appears in the headline in words,
and makes `--check` fail. A zero from a check that ran and a zero from a check that did not are no longer
the same line.


## §98 · A zero that has stood for six reports

The empty outside ledger is the oldest finding in this repository: six reports have carried
`outward/outside-runs.jsonl is empty` without a word changing. That is now measured rather than implied.
`diagnose/gap-age.json` holds the first sighting, the last change and the count, and the backlog prints
`6 time(s), same wording since ...` when a gap has stopped moving. The count is reports, not days. It does
not turn the outside count red -- an old zero is still a zero -- but a reader can now see the difference
between "nobody has run this yet" and "nobody has run this yet and nobody has been asked lately".

## §99 · A green line over a number nobody measured

The receipt this repository hands out is only worth the limit printed beside it. Round 99 added one:
`orb-age-check v1 facts=13 refused=0 verdict=PARTIAL gap=GAP-8E750B record=9 recomputable=9
count=not-in-these-bytes`. Read the last field first. It says the count of six was not confirmed here --
one report ships, six were claimed -- so the receipt carries the number and the fact that it could not be
reached in the same line. A receipt that dropped that field would be a shorter, greener, less true
sentence, and the drill that produced it (count raised to forty with the page rewritten) is kept in the
self-test so the tool cannot quietly regress to two words.
## §100 · The receipt a refusal prints

Carrying a run's report is now a command, and the command refuses more often than it carries. Every
refusal prints one line -- `orb-report-carry v1 run=... commit=... stations=... json=... md=...
refused=N verdict=REFUSED` -- so that a reader who keeps the line keeps the reason, not only the
absence. The same line with `verdict=CARRIED` is what a successful carry leaves behind: the run, the
commit it named, how many stations it answered, and the digest of each of the two files written into
the tree. Neither line is a claim that the run was green; that is in the report's statuses, which
carrying does not read.

## §101 · The receipt a red report cannot get

That last sentence was a limit for exactly one round. A refusal now also happens when the report is a
run that did not pass: `refused=8` with the failed stations named is what run 49006987101 gets, because
the acceptance step prints its report under `set +e` and a red run therefore leaves a full-length red
report in its log. A receipt with `verdict=CARRIED` now says something stronger than it did last round
-- not only that the bytes and the run match, but that every station in those bytes carries a PASS and
that the report's own counts agree with its rows. The limit that remains is the one a receipt cannot
reach: whether the log is the log.

## §102 · The receipt a stale report cannot get

`verdict=CARRIED` always meant "these bytes, this run, this commit". Round 101 added "every station passed". This round adds the fourth clause, and it is the one a receipt could not reach before: the rules. `binding.rule_version` is recomputed from the commit the report names and from the tree that would receive it, so `CARRIED` now says the verdict was reached under rules this tree still asks under. Run 49017542562 carries (`refused=0`); run 49006987101 gets two sentences -- red *and* older than the rules -- rather than one. The limit is unchanged and is the receipt's oldest: whether the log is the log.

## §103 · The receipt the tree's own report now earns

The archive built after round 103 carries a report made from run 49020455913 at d800e93b, whose rule version is the one the tree asks (rules-45354e95), with the anchor cfd835ec8c16 taken from DigiCert and the lifecycle event that says why the bytes changed. A reader who opens the zip can follow that chain with the four commands printed in docs/render-order.md §103. What the chain does not add is a second operator: the same person ran the carry, the anchor and the audit.

## §104 · A receipt that says which rule file moved

`binding.rules` has been in every report since the rule version was introduced, and until this round nothing read it. Round 104 reads it: rows must be the three rule files in the order the version is computed over, rows must hash back to the version printed, and a divergence names the file with both digests instead of two opaque version numbers. So a receipt can now say "these bytes, this run, this commit, and the rules differ in exactly one named file", which is a claim a reader can act on: check that one file, leave the other two alone. Self-test 26/26. The limit shifts by one step and stays: a digest names bytes, not the intent behind them -- a reformat and a new requirement look the same to it, which is why `governance/rule_changes.json` sits beside the requirements file.

## §105 · A receipt that says whether the move was answered for

The receipt's rule clause had one shape until this round: the version matches, or it does not. Now a divergence carries a second fact -- whether a governance entry records the bytes the tree actually has. `requirements/requirements.json` was outside the register entirely, which meant the file every count is read against could move with nothing written down; it is now a declared rule (`orb-requirements/1`) with RC-0002 registering its starting bytes, RC-0003 for R159, and RC-0004 admitting the honest case that a digest move is not always a rule move -- five re-signs changed the bytes and no promise. A reader of the receipt can now follow a moved file to an entry id. What the receipt still cannot carry is the quality of the reason in that entry.

## §106 · A receipt whose rule clause can be asked about the register

`binding.rules` has three rows, and one of them is the register. Until this round the receipt's rule clause could say a move was registered for two rows and never for the third, because the register was not one of the rules it governed -- the one file whose quiet edit would uncheck every other reason. It cannot record its own digest, so it records the digest of the entries that preceded its own entry, canonically serialised and recomputed from the same file. The receipt therefore reads: these bytes, this run, this commit, the rules differ in two named files, both moves carry an entry id (RC-0006 for the register by prefix, RC-0007 for the requirements file), and RC-0006 is checked against the entries behind it rather than against bytes that the entry itself changes. What the receipt still cannot carry is whether the reason in either entry is a good one; prefix governance makes an edit loud, not a lie false.

## §107 · A receipt whose reasons point at readings

The receipt could already carry an entry id beside a moved rule file. It can now carry the artefact the entry says it read: a report's bytes, a census in the ledger, a run id, or a file digest. `governance/rule_changes.py --check` resolves each against the tree, so a receipt line that names `RC-0010` also names `census v295@c4294529`, and a reader can walk from the reason to the frozen tree in one step. The backfill of nine entries moved the bytes RC-0006's prefix covers, and the register refused until the prefix was rewritten -- the round's own tool refusing the round's own edit. It does not tell a reader whether the census supports the claim; a receipt can now point at what was read, not at what it meant.

## §108 · A receipt whose citations open

The receipt line that names `RC-nnnn` could, since round 107, also name what the entry read. One of the four kinds was a census, and a census is a picture of a single tree: this checkout replaces `publish/inventory.json` every round, so a citation of an older one is confirmable and unopenable. Round 108 removes the kind and re-points eleven entries to report bytes that `reports/lifecycle.jsonl` still holds. A reader of the receipt can now follow every entry to something in the zip: report bytes, a run id in a log, or a file whose digest they can recompute. Citations that merely record that something once existed are gone, and the entry that removes them says so in the word `removed`.

## §109 · A receipt whose sentences carry a figure from the record

Until round 108 a receipt line could name a reading and then say anything about it. The citation opened; the sentence was unread. Round 109 requires every reading sentence to carry a number of two digits or more and requires each such number to appear in the bytes the entry cites: `311`/`312`/`313` are the `seq` of the lifecycle line holding the cited report digest, `256` is the sha256 checker's own body. A figure the citation does not hold is refused with the figure and the id printed. What a reader can now check is that the number exists in the record; what they still cannot check is that the sentence uses it honestly. That distance is named here rather than closed.

## §110 · A receipt whose reason is a query

The receipt line cites a register entry, and the entry's reading is now a query rather than a phrase: `claim {field, op, value}` checked against the record the reading names. `RC-0002`..`RC-0005` assert `seq == 311`, `RC-0006`..`RC-0010` `seq == 312`, `RC-0011`..`RC-0014` `seq == 313`, each equal to the `seq` of the lifecycle line that holds the digest the entry cites. A file reading carries no claim and the entry says why: its id is the digest, so identity and assertion coincide. What this makes checkable is that the sentence uses a field the record holds; what it leaves open is that the writer may choose a field that is trivially true. Both halves are written here, because a gate described only by what it catches is a brochure.

## §111 · A receipt whose claim has no field to choose

The receipt line points at a register entry, and from round 111 the entry's claim is fixed by the record it cites: `sha256 startswith <digest>` for a lifecycle line, `run_id == <run>` for the acceptance report. A value that is not a prefix of the cited digest is refused, so a true claim about a different record cannot be used as a citation. The round also publishes its own arithmetic error -- round 110 stated 20 self-tests where the file held 23 -- and leaves the wrong sentence in R164 with the correction beside it in R165. A receipt that only ever cites rounds which were right about themselves would be a stranger's receipt, not this tree's.

## §112 · A receipt whose record is compared with the file

From round 112 one comparison in this tree is between a record and the bytes it describes: the newest lifecycle line's `sha256` must equal the digest of `reports/ORB-REPORT-0001.json`, recomputed when the check runs. Older lines stay as history, and the reason is written down rather than assumed. A reader holding this zip can repeat the comparison with `sha256sum` and one `jq`; they do not need to trust either the log or the entry. The boundary is named too: the report's 73 verdicts are checked by the chain, not by this register.

## §113 · A receipt whose numbers are the run's

The archive this receipt rides in carries a report that prints three numbers: 73 cases, 73 passes, the word PASS. Round 112 made the log answer for the file; round 113 makes the file answer for the run. All three numbers are re-derived from `acceptance_report.json` when `governance/rule_changes.py --check` runs, so a reader holding the zip can do the same with `jq` in one line each, and a report of another run is refused by name instead of being compared to a count that is not its own. What this still does not prove is that the 73 stations were the right stations to run; it proves the report did not invent its own arithmetic.
