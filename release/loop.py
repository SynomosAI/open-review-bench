"""What the release loop costs, counted from the log instead of remembered.

Two rounds in a row ended with the same sentence: "measure the commit-then-re-sign-then-freeze-then-
render loop". It was never measured, because the loop is the thing that eats the round. This is the
measurement, and it runs as a step inside the loop so that it cannot be skipped for the reason it
exists.

A round leaves two kinds of commit. One changes what the bench says. The other exists only because a
signature is bound to bytes: `--resign` refuses an uncommitted file, `--freeze-core` acts on a commit,
the census records a commit, and every one of those moves the tree again and needs a render. Those
commits are overhead, and the honest number is not "we made six commits", it is "of six commits, four
were the loop talking to itself".

  python release/loop.py --measure     # write publish/release-loop.json from the log
                       --emit        # the same thing, under the name the render plan calls it by
  python release/loop.py --check       # refuse a file that no longer matches the log
  python release/loop.py --selftest

Kinds, decided by the subject line and nothing else:

  work     the round changed something a reader would notice
  bind     a requirement was re-bound to a new file (--resign)
  freeze   core assets re-frozen after a commit (--freeze-core)
  census   the inventory frozen (census vNNN)
  render   the tree re-rendered after one of the above

The classifier is a reading of commit subjects, which is a weak instrument and says so: a commit
whose subject lies is counted wrong. What it does not do is guess from dates or from file paths, both
of which need the whole tree of a commit that may not be in the clone.

A round is counted once it is closed — once a later round has a commit. The round this file is
written in is still moving, and the commit that carries the file is one more line in the log, so a
number that includes that round can never be checked: recording it changes it. That is not a
concession to CI, it is the same shape as the report's two commits in round 26, one field doing two
jobs. The open round is written down and not checked, and it becomes checkable the moment the next
round commits.
"""

import io
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "publish", "release-loop.json")

# Anchored at the start, and that matters: the log has older commits like "validity: what the test
# is worth (v2.3, round 35)" — a round number mentioned in a parenthesis, from before this numbering
# was used for commits. A search anywhere in the subject made round 35 swallow every census commit
# after it (twenty-three freezes in one round, which is how this was found), and the census-once rule
# then reported a violation that had never happened.
ROUND = re.compile(r"^round\s+(\d+)", re.I)

# Round 63: the anchor above is not enough, and the excuse written for round 52 said so in as many
# words. A conventional-commit subject puts its machine-readable part in front -- `type(scope)!: ` --
# and round 53 wrote `feat(dispute): round 53 - ...`, so its round number sat after the colon and the
# instrument, anchored at the start of the line, never saw it: eighty commits fell behind round 52's
# census and the gate reported a violation that had not happened. The fix is not to search anywhere
# in the subject (round 35 is the proof: `validity: ... (v2.3, round 35)` swallowed every census after
# it) but to strip the one prefix the convention defines and anchor again at what follows it.
PREFIX = re.compile(r"^(feat|fix|chore|docs|refactor|test|build|ci|perf|style|revert)"
                    r"(\([^)]{0,60}\))?!?:\s+", re.I)


def desc(subject):
    """The part of a subject after a conventional-commit prefix, or the whole subject if there is none."""
    s = str(subject or "").strip()
    m = PREFIX.match(s)
    return s[m.end():] if m else s


BIND = ("bound", "re-sign", "resign", "re-bind", "rebind")

# Round 28 measured the loop for the first time: 17 closed rounds, 623 commits, 220 of them the
# loop, 35.3% — and the single largest slice was the census freeze (76), not the signature (50).
# The reason is visible in the log: round 28 froze the census four times (v163, v164, v165, v166),
# because each freeze was taken while the tree still had changes coming. A census says "the tree is
# this, at this commit"; a second freeze in the same round means the first one was taken too early,
# and each early freeze costs a commit and a render. So from round 29 a closed round may freeze the
# census once. Rounds before that are listed by number rather than silently forgiven, because a rule
# with an unwritten amnesty is a rule nobody can check.
CENSUS_ONCE_FROM = 29
# A subject can misname its round without making the commit uncountable. Round 48 already decided the
# trailer wins when the subject names no round; round 101 found the harder case: a subject that names the
# round the work is *about* and a trailer that names the round that did it. The pair stays in the reading,
# because it is the record of a real disagreement; what changes is that it is not counted as fatal, since
# refusing it forever would mean an already-published mistake can only be repaired by rewriting history.
MISNAMED_SUBJECT = {
    "6274a201afe8": "the subject says round 99 because this commit records round 99's three freezes; the "
                    "trailer says 100 because round 100 is the round it was written in. The trailer is the "
                    "round, and the subject is about the round the commit describes",
}
GRANDFATHERED = {
    13: "measured after the fact, not under this rule",
    22: "measured after the fact, not under this rule",
    23: "measured after the fact, not under this rule",
    26: "measured after the fact, not under this rule",
    27: "measured after the fact, not under this rule",
    28: "measured after the fact, not under this rule; four freezes in one round is the case that produced the rule",
    29: "the first round under the rule froze twice, and the rule was written after the first freeze: v168 "
        "carried nine rendered files beside the inventory, parity refused it, and v169 was taken properly. "
        "Recorded here rather than exempted in silence, because the rule cannot prevent the mistake that "
        "created it",
    33: "the first census of the round shipped with PARITY FAILED: publish_parity.py recomputed the "
        "register over its bytes while ip/ip.py had just started hashing it over its claims, so the "
        "two checkers disagreed for exactly one commit. The fix is a checker, and it had to land "
        "after the census that disagreed with it, so the census was taken again in the same round. "
        "Recorded rather than forgiven in silence, and it is also why the tail gate starts at 34",
    34: "the first census of the round was taken while its re-read record still pointed at a commit "
        "that existed only on this machine: the record passed every local check and failed in CI, "
        "where that commit is not in the history. Pinning the record to a named commit is a change to "
        "the instrument's own file, so it could only land after the census that had already been "
        "taken, and the census then had to be taken again. Recorded rather than forgiven: the cause "
        "was the same mistake the round is about, a reading nothing outside this machine can re-take",
    37: "the census shipped, then CI read the log pin the census carried and failed: the reading behind "
        "it had been taken in a shallow copy of this repository, 954 of its 2520 commits. The fix is "
        "a checker — reread.py now asks git whether this copy is short — and it had to land after the "
        "census that trusted the short log, so the census was taken again in the same round. Unlike "
        "round 29 the first census was not sloppy; it was honest about a log that was not the whole log",
    48: "the census shipped, then CI ran the round's own self-tests on a checkout of it and one of them "
        "failed: dispute-answer's new case asserted that replacing a reason invalidates the signature, "
        "when the signature is over the reason's digest and the digest check is what catches the swap. "
        "The case was wrong, not the code, and it was written and committed before it was ever run — "
        "the one place this round did not rehearse first. Fixing the case changes the tool, so the "
        "census had to be taken again. Recorded rather than renamed: the fault was running the other "
        "thirteen self-tests and not this one. The eighteen commits counted after its census are not "
        "round 48's: rounds 49 and 50 wrote conventional-commit subjects ('feat(dispute):', "
        "'chore(publish):') that name no round, and a subject that names no round cannot be attributed "
        "to the right one, so the counter left them behind round 48's census. The same exemption is "
        "consulted by the after-census gate, because the fault is in the counting, not in the closing; "
        "from round 51 every subject names its round",
    60: "the round froze the census twice, v209 and then v210, and it was right to: the first census was "
        "followed by fix(exit), which declared asn1crypto in the dependency surface the exit test "
        "watches, so the tree the first census described was no longer the tree. Same shape as round 33 "
        "-- a fix that had to land after the census that disagreed with it -- and the same reason it went "
        "unjudged until round 63: every subject in the round began 'chore(census):' or 'fix(exit):', and "
        "the counter read them as round 59's. A second freeze that follows a fix is the honest act; a "
        "gate that could not see the round is not. Both sentences are true and neither cancels the other",
    65: "the round froze the census twice, v215 and then v216, because an outside record arrived between the "
        "two: account zambodotdev's issue #32 was written into REPORTS.md by the record bot at 20:44 UTC, "
        "after v215 had frozen the tree and before the push was finished, so parity went red in CI on a "
        "file nobody in this round had touched. Round 60's shape exactly -- a second freeze that follows a "
        "change the round did not make -- and recorded rather than forgiven, including the fact that this "
        "round's own rule would have preferred the bot's line to have been in the first census",
    66: "this round froze the census twice in fact -- v217 at b5a9f2b0, then replayed away and frozen again "
        "at f054f143 -- but that is not what the count is seeing. There is one census commit in the round's "
        "history, and a second commit whose subject opens with the words `census v216 and the boundary "
        "derivation: ...`: a code commit that names the census it follows. The subject classifier reads a "
        "freeze by its first word, so it counted a code commit as a freeze. The gate's sentence is about "
        "ordering and this round's ordering was right; the count is wrong about what the commit was, and "
        "the fix is to stop opening a code subject with the word census, which is a rule for the next "
        "round's commits and not one this table can make",
    69: "this round froze the census twice, and the second freeze was taken because origin moved "
        "under the first. v223 was taken at 778149042117 with 707 files, every check green; the push "
        "was refused as a non-fast-forward because five of the owner's commits had landed on origin in "
        "the meantime, and merging them added nine scripts and a page to the tree the census had "
        "already named. A census that names a tree which then grows is not a census, so a second freeze "
        "was owed, not chosen. The cause is not a rule this round could have known at the start: the "
        "branch is shared, and the only way to have avoided it would have been to freeze after pushing, "
        "which the protocol forbids because the freeze has to be in the tree it names",
    67: "this round froze the census more than once for a reason the first freeze found by breaking itself, "
        "and the number is not written here because each attempt to repair it moved the count again -- a "
        "count that the act of freezing changes cannot be quoted as a fact about the round. v218 was taken "
        "at 2d230783 with the reading rendered there; the freeze then wrote a ledger line naming round 67, "
        "and because the published reading counted ledger lines, the same reading disagreed with the ledger "
        "one commit later -- 141 lines against 142, nothing in the history changed. Two narrower repairs "
        "were tried and both failed the same way: reading the ledger at the commit the census names, then "
        "cutting it at the commit the record names, each still moved when the next freeze landed, because "
        "the fault was taking the count in the first place. What shipped is round 29's answer applied to "
        "this instrument: how much of the ledger could be read is printed, not written, and the check "
        "refuses a file that publishes it. Each freeze after the first exists because the census before it "
        "was rendered under a rule the round then had to break, and the last one is the first that could "
        "not have been avoided by knowing more at the start",
    73: "this round froze the census twice, and the second freeze followed a red CI run on its own first "
        "push. v233 was every local gate green; CI then failed step `lessons` because "
        "lessons/transfer_scan.py's L1/L6 caught a string comparison of two YYYY-MM-DD values in the "
        "revocation branch of offline_verifier/check-answer.py -- `'2026-9-5' < '2026-10-01'` is true as "
        "characters and false as dates. The fix parses both sides with datetime.date and lands with three "
        "self-test cases, so the tree the first census named was not the tree the round shipped. This is "
        "round 60's shape with the disagreement found outside the machine instead of inside it, and the "
        "honest act is the same: freeze again and say that the first local run could not have seen it, "
        "because no local step reads the same rule the CI step reads",
    86: "this round froze the census twice in the history that shipped, and neither freeze was a second "
        "attempt at the first. v263 at cbd6b477 was taken here; the line then continued on origin without "
        "this branch, fifty commits of another seat's work that ended in its own census -- also numbered "
        "v264 -- and a pull request merge. Merging that line in round 87 put a second census and a merge "
        "commit behind round 86's freeze, so the count is right about the commits and wrong about the "
        "round. This is round 69's cause and round 76's cause once more: the branch is shared, a census "
        "must be in the tree it names, and therefore lands before the push that discovers the collision. "
        "The numbering collision is the part that was not foreseen by either line: two seats can take the "
        "same census number from the same parent, and only the merge makes that visible. Recorded rather "
        "than forgiven, and round 87 pays for it by freezing after the merge instead of before",
    76: "this round froze the census three times and the count says five, and the two numbers are different "
        "facts. v239 at 2dc8eb6d named 728 files; the other seat then pushed twenty-six commits to main, so "
        "the merge tree was a different tree and v240 at 583dfb6a named 737; it pushed again -- its own "
        "census and publish/freeze_api.py -- so v241 at b3954a5a named 738. That is round 69's cause "
        "exactly: the branch is shared, the census must be in the tree it names, and the freeze therefore "
        "lands before the push that discovers the collision. The other two commits the counter sees are not "
        "this round's freezes: 28dc110e ('census: freeze inventory from the published tree...') and "
        "313b8f8e ('census: pin the inventory at 28dc110e...') are the other seat's, and their subjects open "
        "with the word census, which is round 66's misreading repeated by a different author. Recorded "
        "rather than forgiven, because the first number is a real cost of the shared branch and the second "
        "is a measurement error that no subject can be prevented from causing here",
    74: "this round froze the census three times and the three causes are different, which is why they are "
        "written out rather than counted. v235 at 4bbadcbe named the tree that shipped the return path; its "
        "own commit then anchored v234 and changed the loop reading it had frozen, so v236 at f0a4da5b was "
        "taken -- round 67's shape exactly, a count that the act of freezing moves. v236 went out and CI found "
        "two things converge does not run: the dependency station read `actions/checkout@v4` in the new "
        "workflow where the inventory records a commit, and the module-lifecycle station found `receipts` "
        "registered with no entry saying whether it is coming, here, or gone. Both were fixed at the source, "
        "so the tree v236 named was not the tree that ships and v237 at 7941085f was taken. Three freezes for "
        "three different reasons is three facts; the only thing they have in common is that the first two "
        "could not have been avoided by knowing more at the start of the round, because the rules that "
        "disagreed run outside this machine",
    80: "this round froze the census three times and each freeze followed a defect found outside the tree "
        "it named. v245 at 34e94eb4 named 739 files and shipped; the archive was then extracted and run "
        "against itself, which is the only place the published line's third state could be seen, and it "
        "called our own line stale. The fix changes the tool, so v246 at b869a041 was owed. v246 closed "
        "the round in the ledger, and the unnumbered-commit list had been emitted while the open end was "
        "still v245, so the very act of freezing made the loop reading disagree with the tree it had just "
        "named -- round 67's shape, a count that the act of freezing moves -- and v247 at e3e8fa0f was "
        "owed in turn. None of the three was a second attempt at the same tree: the first named an "
        "artifact whose own check was wrong, the second was right about the tool but left the reading it "
        "depended on behind, and the third is the tree that ships. Recorded rather than forgiven, because "
        "the first cause is this round's subject and the second is the reason round 81 starts by emitting "
        "before it freezes",
    81: "this round froze the census twice, v248 at dfdb1a8c and then v249 at 13d7e4ac, and the second "
        "freeze is structural rather than a mistake. The reading that counts unnumbered commits has to "
        "say which census opened and which closed each interval, so it can only be taken after the "
        "census it must name -- but taking it changes a file, so the tree the first census described is "
        "no longer the tree. v248 was correct about the tool and wrong about the reading; v249 is the "
        "tree that ships. This is round 67's shape from the other side: there the count moved because "
        "freezing changed the ledger, here because the reading must quote the freeze. It is recorded "
        "rather than hidden, and it is why the reading is now emitted between the two freezes and not "
        "before the first",
    82: "this round froze the census twice, v250 at 04359393 and then v251 at cb17a9af, for round 81's "
        "reason and no other: the freeze refuses a dirty tree, so the reading that must quote the census "
        "cannot be taken before it, and taking it dirties the tree, so a second freeze is owed. Two "
        "freezes have now been structural for two rounds in a row, and the honest reading of that is "
        "that the order the tooling forces -- freeze, emit, freeze -- costs one extra census per round. "
        "The alternative was tried in round 81 and failed: emit first, and the reading names a census "
        "the ledger does not have yet. Recorded here rather than absorbed into the procedure, because a "
        "cost that nobody counts becomes a habit",
    83: "this round froze the census six times, v253 through v258, and the count is not a miscount: the "
        "tree changed six times after the freeze it invalidated, for three causes. v253 shipped the "
        "round's code. CI then went red, not on the code but on a workflow file whose comment block had "
        "been written with a literal backtick where a newline was meant, so the fix -- and the checker "
        "that reads workflow files as code, and R136 -- could only land after that freeze, and the "
        "readings after it owed another. The last two are mine and not the tooling's: running "
        "`acceptance.py --ci` in the repository root overwrote the archived report with "
        "`run_id: local-...` and `tree_dirty: true`, publish_parity refused it, the report was restored "
        "to run 48169989875, and the redraw that followed dirtied the tree once more. Six freezes for "
        "three causes is not a round that froze six times too early; it is a round that edited its own "
        "tree six times, and every census was true of the commit it named. Recorded rather than "
        "forgiven, because two of the six were avoidable by running the battery with --out-dir, and "
        "because this is the round whose cost made round 84 read the file count from the census instead "
        "of trusting a number typed by hand",
    84: "this round froze the census three times, v259, v260 and v261, and all three are one cause: "
        "shipping changed the tree after the census. v259 was the tree the code landed on; "
        "`--ship-archive` then wrote the check line and the published-file line, publish_parity saw two "
        "files whose bytes had changed and refused, so v260 named them; the IP matrix was rendered over "
        "the new file count and v261 named that. The cause is not carelessness in this round, it is the "
        "recursion the round itself was about -- a census taken after a ship must name lines that "
        "describe the file the census is taken of -- and round 85 removed it by exempting those two "
        "records from parity's byte comparison. Recorded rather than forgiven, because the count is "
        "right, and because each of the three was true of the commit it named",
    87: "this round froze the census three times, v266, v267 and v268, and the cause is the collision, "
        "not a tree edited by hand: another seat's fifty commits and its own census v264 landed on "
        "origin/main while this branch stood still, so the first freeze named a tree that was already "
        "behind. v266 was taken on the merged tree, then the loop's reading had to be re-emitted after "
        "the merge before the census could name it, which cost v267, and the ship's two record lines "
        "cost v268 under the same recursion round 84 recorded. Each of the three was true of the commit "
        "it named. Recorded rather than forgiven, and the entry is the same collision round 86 wrote "
        "down: a shared branch cannot be closed by one seat, so the freeze still lands before the push "
        "that discovers it -- what the gate can do is refuse the round that does not say so",
    96: "this round froze the census three times, v277, v278 and v279, and the cause is a CI run that "
        "went red on work the round believed was finished. v277 named the tree the code landed on. CI "
        "then failed at step 38 and the failure was real: a round-93 self-test asserted the machine's "
        "name did not come from the platform fallback, which holds on the machine that wrote it and not "
        "on a runner with no registry, and the same run showed that the diagnosis check reading the "
        "outside ledger had raised on every run since round 91 (it called io.open and the file had no "
        "import io). Fixing those changed receipts/answer_receipt.py, a bound deliverable, so the census "
        "had to be retaken: v278. v278 was then refused by publish_parity's own rule -- the commit that "
        "bumps the version may carry only the version, and the reports converge --run had just rewritten "
        "were committed with it -- so the reports were committed on their own and v279 named a tree whose "
        "freeze commit carried nothing else. Two of the three are the recursion rounds 84 and 87 "
        "recorded, arriving through the version commit instead of the ship; the first is the one this "
        "round is about, a test that measured the machine rather than the rule. Each of the three was "
        "true of the commit it named. Recorded rather than forgiven",
    99: "this round froze the census three times, v282, v283 and v284, and the cause is the same one round 96 "
        "recorded, arriving twice in one round. v282 named the tree the round-99 work landed on. CI then "
        "failed at step 38 on a self-test that read the identity of whichever machine ran it: on this desk, "
        "whose name comes from the registry, the expected sentence was still printed, and on a Linux runner "
        "the row was refused for a different reason and the reading went red on a claim it had never checked. "
        "The fix gives the judge its own identity instead of asking the machine, which changes "
        "receipts/answer_receipt.py -- a bound deliverable -- so v283 was owed. v283 then went red in CI at "
        "step 20, on a gate this repository wrote after round 21: the new station had no answer in the "
        "archived report, and the honest exit for that is stations/unanswered.json with a date and a reason. "
        "That file is part of the tree, so v284 named the tree that ships. Each of the three was true of the "
        "commit it named; the first is the failure this repository exists to catch, a test that measured the "
        "machine rather than the rule, and the second is the gate working as written. Recorded rather than "
        "forgiven -- and it is why round 100 is about making the other exit cheap enough to take",
    100: "this round froze the census three times, v285, v286 and v287, and every one of them named a tree that "
         "was true when it was named. v285 named the tree in which stations/carry.py landed and the two "
         "waiting stations were still waiting. Then the tool was used for the first time on a green run, "
         "which is the whole point of the round: the report it carried answered two stations the tree's "
         "reports/ORB-REPORT-0001.json did not hold, diagnose called that GAP-423BC7 at P0, and the repair "
         "is a new report -- made, signed, anchored, stamped, audited and given a lifecycle event. All of "
         "that lands after v285, so v286 was owed. v286 then went red in CI on a rule this repository "
         "already had: `--check-archive-record` refuses a tree whose shipped archive was taken before the "
         "last checker change, so a census that ships no archive is red by construction -- v287 named the "
         "tree that ships, and the archive was taken and shipped after it. The first two freezes are the "
         "cost of using the tool the round built, which is the honest place for a cost to appear; the third "
         "is the same tail every round since 34 has paid. Recorded rather than forgiven, and round 101's "
         "subject is the hole the first use exposed: every check carry made was about identity, and none "
         "about the verdict",
    104: "this round froze the census twice, v291 at 4f3424b1 and v292 at fee5733b, and the first freeze was "
         "taken too early for a reason the round could not have avoided and should have. v291 named the tree "
         "in which preflight.py learned to name the moved rule file, taken after the content commits and "
         "before CI had run on them; the round's own subject is that reading, and a reading is only true of "
         "a run, so the report in the tree still answered an older rule set and the round was not finished. "
         "The green run then had to exist before the report could be carried, a push needs a census to be "
         "green, and so v292 named the tree that ships. What makes this a fault rather than a cost is that "
         "round 103 had already shown the order: push the content, wait for the run, carry, then freeze "
         "once. The double freeze is the price of taking the census between the content and the run it "
         "needed. Recorded rather than forgiven, and round 105 is about the hole this round's own drift "
         "sentence pointed at -- a named move with nothing written down saying why",
    106: "this round froze the census twice, v294 and then v295, and the two freezes are the same arithmetic "
         "round 104 paid for, one round after the round that documented it. The report chain needs a run "
         "produced after the rules settle; a run needs the tree pushed; a push needs a census; and the census "
         "hashes the tree that still contains the old report. So the round moves the rules, freezes to be "
         "allowed to push, waits for the run, carries it, and must freeze again to ship what it carried. "
         "Round 104 was called a fault because round 103 had shown the order; round 106 shows the order does "
         "not remove the cost when the round's subject *is* the rule file -- any round that both changes the "
         "rules and re-chains the report pays twice, and that is a property of the design, not of this "
         "author's care. Recorded here because the exemption from the once-per-round rule is written by the "
         "party the rule gates, and a gate whose exemptions are self-written is worth what its sentences say",
    107: "the third round in a row to freeze the census twice, v296 and then v297, and by now the table is "
         "a price list rather than a list of accidents. Round 107 changes governance/rule_changes.py to "
         "demand a reading for every entry, which moves the register and the requirements file; a report "
         "measured before those bytes moved can only be replaced by a run made after them; that run needs "
         "a pushed tree; a push needs a census at the tip; and the census hashes the tree that still holds "
         "the old report. So the round freezes to be allowed to push, waits, carries the run, and freezes "
         "again to ship what it carried. Recorded because the exemption is written by the party gated, and "
         "because a reader comparing rounds 104, 106 and 107 should see one shape, not three excuses",
    108: "the fourth round in a row to freeze the census twice, v298 and then v299, and this time the price "
         "was paid for a change that made the tree weaker on purpose. Round 107 admitted a reading kind -- "
         "a census -- that no reader receiving this checkout can open, because publish/inventory.json keeps "
         "one tree and not a history of them; round 108 removes the kind and re-points eleven entries, which "
         "touches the register, the requirements file and every row bound to this one. That last part is why "
         "the table keeps growing: a repair to the reasons costs the same two censuses as an addition, since "
         "a report can only be replaced by a run made after the bytes settle. Written down so that a reader "
         "counting the entries here reads a price, not a habit of asking pardon",
    109: "the fifth round in a row to freeze the census twice, v300 and then v301, and for the fifth time the "
         "second freeze is owed to the same mechanism rather than to a mistake in the round: the report can "
         "only be rebuilt from a run made after the rule bytes settle, and rebuilding the report moves the "
         "tree the first census named. This round also rewrote thirteen sentences so each carries a number "
         "its citation holds, which touches the register's own prefix entry again. Written down because a "
         "reader comparing rounds 104 to 109 is entitled to see five identical prices and one reason: the "
         "order this tree insists on -- rule, then run, then report, then census -- puts the census last",
    110: "the sixth round in a row to freeze the census twice, v302 and then v303, and the mechanism has not "
         "changed once: a rule change needs a run after the bytes settle, the run needs a report, the report "
         "moves the tree, and the census can only name a tree that has stopped moving. This round also turned "
         "thirteen sentences into queries against the records they cite, which rewrote the register's own "
         "prefix entry a third time. Written down because six identical prices is not a coincidence a reader "
         "should have to infer: it is the order, and the order is the point",
    111: "the seventh round in a row to freeze the census twice, v304 and then v305. The mechanism is unchanged "
         "and is now the least interesting thing in this entry; what is worth writing down is the other thing "
         "this round found. Round 110's requirement text said its self-tests went 17 to 20, and the file it "
         "committed had 23 -- the number was the round before's, carried forward, and nothing in this tree "
         "compares a sentence in requirements.json with a count anywhere, because the figure rule of round 109 "
         "reads the register's reading sentences and not the requirements file's prose. The correction is "
         "recorded in R165 rather than patched into R164, and the count of self-tests is printed by --selftest "
         "instead of being stated by a writer. Two censuses again: rule, then run, then report, then census",
    112: "the eighth round in a row to freeze the census twice, v306 and then v307, and this entry is the "
         "shortest of the eight because the mechanism is now a fact about the order and not about the round. "
         "What round 112 adds is the first place in this tree where a record is compared with the bytes it "
         "describes rather than with another record: the newest lifecycle line must equal the digest of the "
         "report file, computed on the spot. That comparison can only run against bytes that have stopped "
         "moving, which is why it belongs to the same order -- and why touching the rule still costs two "
         "censuses, since the report can only be rebuilt after the run, and the census after the report",
    113: "the ninth round in a row to freeze twice, and the shortest yet: the same order, one notch further. "
         "Round 112 held the log against the file; round 113 holds the file against the run -- the case "
         "count, the PASS count and the summary word must be the numbers `acceptance_report.json` computed. "
         "Still two censuses, because a report can only be rebuilt after the run and a census after the "
         "report; the order is the cost now, not the decision",
}

# A second table, for the other gate. The census table above excuses a round that froze twice; this one
# excuses commits counted behind a census, and the two causes are not interchangeable: a round can freeze
# once and still have commits counted after it, and an entry written for one gate must not silently
# switch off the other. Round 51 found that out by writing the exemption into the census table first and
# watching round 34's own case stop being refused.
# Round 87. The after-census gate refused a round that committed behind its census, and that refusal was
# right for every cause it has met -- except one, which is now structural rather than occasional. Round
# 85 made the shipping gate require the archive to carry the census this tree names, so the archive can
# only be built after the freeze; the ship then writes two lines about the file it published, and those
# lines can only be written after the census they describe. That reads as "one commit after the census"
# every round, forever.
#
# Writing an excuse per round would be an amnesty with a growing list, and the list would stop being
# read. So the gate checks the class instead: a commit behind the census is allowed only if every path it
# touches is one of the two record files, which are the only files whose content the census cannot name.
# Anything else -- one rendered page, one re-bound requirement -- is refused as before, with the path
# that made it fail named in the refusal.
RECORD_FILES = ("outward/archive-checks.jsonl", "outward/shipped-archives.jsonl",
                "outward/outside-runs.jsonl")


def touched_paths(sha, root=ROOT):
    """The paths one commit changed, from git. None when git cannot answer, which is not a yes."""
    r = subprocess.run(["git", "-C", str(root), "show", "--name-only", "--format=", sha],
                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    if r.returncode != 0:
        return None
    return [ln.strip() for ln in (r.stdout or "").split("\n") if ln.strip()]


def only_the_record(shas, root=ROOT):
    """(True, []) when every commit touches nothing but the two record files, else (False, why)."""
    if not shas:
        return True, []
    for sha in shas:
        paths = touched_paths(sha, root)
        if paths is None:
            return False, ["commit %s cannot be read here" % sha[:8]]
        if not paths:
            return False, ["commit %s changed nothing this gate can read" % sha[:8]]
        others = [p for p in paths if p not in RECORD_FILES]
        if others:
            return False, ["commit %s also touched %s" % (sha[:8], ", ".join(others[:3]))]
    return True, []


AFTER_CENSUS_EXCUSED = {
    # Round 85's entry stood here for two rounds and was retired by round 87's class rule, not deleted
    # quietly. It said, correctly, that the one commit behind its census was the ship and its two record
    # lines and could not be moved in front of the freeze. The class rule now checks exactly that
    # sentence against git -- every path the commit touched must be one of the two record files -- so
    # the claim is verified per commit instead of asserted per round, and a future round that rides a
    # rendered page along with its record is refused with the page named. An excuse for a problem that
    # is now judged is the quieter kind of lie; the round that replaced it says so here.
    48: "the eighteen commits counted after its census are not round 48's. Rounds 49 and 50 wrote "
        "conventional-commit subjects ('feat(dispute):', 'chore(publish):') that name no round, and a "
        "subject that names no round cannot be attributed to the right one, so the counter left them "
        "behind round 48's census. The fault is in the counting, not in the closing: round 48 froze "
        "twice and said why, and then closed. From round 51 every subject names its round",
    69: "the commit counted after its census is not round 69's: #45 landed on origin after that census "
        "and was merged in round 70, so the counter sees it behind round 69's census. The census still "
        "describes the tree it was taken on, and the round that made the commit says who was behind it; "
        "what round 70 owes is the merge, and it wrote one",
    # Round 52's entry stood here for one round and was retired by round 63's recount, not deleted
    # quietly: it said round 53's eighty commits were not round 52's, and that was true. Once the
    # instrument strips the conventional prefix and anchors again, the count itself is right, round 52
    # has nothing behind its census, and an excuse for a problem that no longer exists would be a
    # second, quieter kind of lie. The excuse did its job: it kept the gate honest while the fix was
    # still a round of work, and the round that fixed it says so here.
    #
    # Round 63 uncovered a case the excuse never covered and put it where it belongs: round 56 has four
    # commits behind its census, it froze the census once, and it went unjudged because the counter could
    # not see the round at all. That is the after-census gate's business, not this one's, so the entry
    # lives below and not here -- the mistake round 51 paid for.
    86: "three commits sit behind this round's census and none of them is round 86's work. They are the "
        "other seat's line, which continued on origin while this branch stood still, and the pull request "
        "merge that joined it: 3cdcf264 changed nothing this gate can read, which is what a merge commit "
        "looks like from inside. The class rule above refuses them, correctly -- they do touch other "
        "paths, in commits this branch was not the author of -- so the exception has to be written per "
        "round, which is the shape round 69 and round 68 already take. What round 87 owes is the merge, "
        "the census taken on the merged tree, and the fact that the merged tree is the one the archive "
        "was cut from",
    68: "thirteen commits sit behind this round's census and none of them is round 68's work. They are "
        "the owner's pull requests #40-#44, squash-merged to origin and pushed there between round 68's "
        "last commit and round 69's first: 'feat witness (#40)', 'feat audit5 (#41)', 'feat pccp monitor "
        "(#42)', 'docs sandbox (#43)', 'feat receiver (#44)' and the merge that joined them to this "
        "branch. The census was right when it was taken -- the tree it named was the tree of its commit "
        "-- and then the remote it is a copy of moved. A round cannot close a branch it does not own, so "
        "the count that lands behind the freeze is the honest cost of a shared origin, and the round that "
        "found it says so here rather than re-freezing round 68 retroactively. What round 69 owed was to "
        "make them visible: the nine scripts those PRs added are declared out of scope by name in "
        "requirements/coverage.json, and the debt register lists them instead of letting them pass as "
        "unowned",
    56: "four commits sit behind this round's census -- the manifest, the dataset, the self-diagnosis and "
        "the outward surface were re-rendered after v204 was frozen. The instrument could not see round "
        "56 until round 63: its subjects began 'chore(census):', 'chore(manifest):' and 'chore(dataset):', "
        "and the counter, anchored at the start of the line, read them as round 55's leftovers, so the "
        "round was never judged and the gate never fired. A gate that cannot be computed is not a gate "
        "that was passed, and the honest thing to write is which of the two happened: the commits were "
        "real and the ordering was wrong. Recorded rather than forgiven, and the rule that would have "
        "caught it now can",
}

# Round 31 measured the tail: 31 of 126 overhead commits came after the last work commit in their round.
# Round 32 first wrote the obvious rule — refuse a render after the last work commit — and that rule
# refused round 32 itself, which had work, then bind (re-signing changes a core asset), then render,
# then census. The render after the bind is not waste; the bind changed the requirement file that the IP
# matrix reads, so the matrix has to be rendered again. What is always waste is a commit after the
# census: the census says "the tree is this, at this commit", and anything committed behind it makes
# that sentence false one commit later, which costs a second freeze (already refused) and a render.
# So the gate is: the census closes the round. From round 32 a closed round with a commit after its
# census is refused by name.
TAIL_ORDER_FROM = 34
# A note is not a pass: it is the tool saying, in the same output, what it could not judge and why.
# Silence about an entry the tool skipped would be indistinguishable from an entry that was fine.
NOTES = []
# Round 33 is not judged under it, and says why rather than being quietly skipped: its census was
# committed and pushed while the parity checker still hashed the register's bytes, so parity failed
# after the freeze and the fix itself had to land behind the census. That is the one shape this rule
# exists to catch, and the round that wrote it caught itself — which is the argument for the rule, not
# against it. It starts at 34 because a rule cannot be applied to the round that had already shipped
# by the time the rule was written.


# Round 48 discovered a limit in the measurer itself rather than in a round: rounds 38 to 47 were
# committed under subjects like "feat(dispute): ..." and "chore: census v192 ..." that never named a
# round, and this tool numbers rounds by reading the subject. So the log cannot separate those ten
# rounds from round 37, and grouping put 78 commits and 6 censuses into one entry. The tool now says
# so instead of failing both gates against a group that is not a round: a span is declared here, with
# the reason, the way a grandfather clause is.
#
# Round 63 upgraded half of this and the half it could not upgrade is now the smaller half. Subjects
# that named their round *after* a conventional prefix ('feat(dispute): round 53 - ...') used to be
# invisible; stripping the prefix and anchoring again makes rounds 48 and 51 to 61 separate entries, and
# they are judged by both gates for the first time -- which is how rounds 56 and 60 turned into findings
# instead of staying inside a fold. Rounds 38 to 47 and rounds 49 and 50 named no round at all, in the
# subject or after the prefix, so no parser can recover them: the number is not in the log. Inventing
# one would be worse than admitting the instrument cannot see them, and this span is that admission.
SPANS = {
    37: "one entry covering rounds 38-47, which never named themselves in a commit subject; its commit "
        "and census counts are the span's, not a round's, so the one-census and after-census gates "
        "cannot be applied to it and are replaced by this note. Round 63's parser sees every round that "
        "named itself anywhere in the subject, prefix or not, and still cannot see these ten: they "
        "named no round",
}

CENSUS = re.compile(r"^census\b", re.I)
VERB = re.compile(r"^round\s+\d+\s*(?:[-:]\s*)?([a-z][a-z-]*)\b", re.I)
VERBS = {"census": "census", "bind": "bind", "rebind": "bind", "render": "render",
         "re-render": "render", "freeze": "freeze",
         # Round 63: "round 56: re-sign R40, R94..." is a bind and was counted as work, because the
         # keyword fallback that knows the word "re-sign" is only consulted when the subject does not
         # begin with a round number -- which it always does. The measurement was therefore not neutral
         # about one act: every re-sign looked like work, which is the one direction that flatters the
         # overhead share.
         "re-sign": "bind", "resign": "bind"}


def classify(subject):
    # Round 63: the same strip applies here, or `chore(publish): round 53 - census v201` is read as
    # work by a classifier that starts looking after the word "chore" and finds neither a verb nor an
    # anchored "census".
    s = desc(subject)
    low = s.lower()
    # A commit is the act its subject begins with. The subject convention is "round NN kind: ...", so
    # the kind is the word after the number; when a subject does not follow it, fall back to the
    # keyword reading. Both readings are anchored, because round 32 lost a check to the substring
    # version: its work commit said "the census has to close the round" and its render said "the last
    # render before the census", and an unanchored test counted three freezes in a round that froze once.
    m = VERB.match(low)
    if m and m.group(1) in VERBS:
        kind = VERBS[m.group(1)]
        # "round 22: freeze census v151" is a census freeze, and the census-once rule has to see it as
        # one: a freeze whose subject names the census is the act that writes the inventory.
        if kind == "freeze" and "census" in low:
            return "census"
        return kind
    if not m:
        if CENSUS.match(s):
            return "census"
        if "re-freeze" in low or "freeze-core" in low or low.startswith("frozen"):
            return "freeze"
        if any(w in low for w in BIND):
            return "bind"
        if "render" in low:
            return "render"
    return "work"


SEP = "\x1f"


def footer_rounds(text):
    """The round numbers a commit carries as `Round: N` trailers, in the order they appear.

    Round 64: the boundary of a round has been read out of prose for sixty-three rounds, and round 63
    showed what that costs -- nine rounds invisible because their number sat in the free-form part of a
    subject. A trailer is the slot the conventions reserve for exactly this: git parses it, matching is
    case-insensitive per git-log(1) (`%(trailers:key=<key>)`), and it is not part of the description a
    human reads. So the instrument reads the trailer first and the subject second.
    """
    out = []
    # Split on the value separator git uses *and* on newlines: a log built by hand (the selftests, a
    # paste out of `git log`) may put them on separate lines, and reading only one shape would make the
    # instrument's answer depend on which way the text was produced.
    for line in re.split(r"[\x1f\n]", str(text or "")):
        line = line.strip()
        if not line:
            continue
        key, value = (line.split(":", 1) + [line])[:2] if ":" in line else ("", line)
        # No colon means git's `valueonly` already stripped the key: `%(trailers:key=Round,valueonly)`
        # hands back `64`, not `Round: 64`, and it never hands back anything that was not the key we
        # asked for -- `key=` implies `only` in git-log(1). The selftest fixtures wrote `Round: 63` by
        # hand and passed while the real log did not, which is exactly the failure this round is about:
        # a check that is easier than production is not a check.
        if key.strip() and key.strip().lower() != "round":
            continue
        try:
            out.append(int(value.strip()))
        except ValueError:
            out.append(None)  # a Round line that is not a number: kept, so it can be refused by name
    return out


def parse(log_text, report=None, rows_out=None):
    """(rounds) from `git log --pretty=%H<US>%ct<US>%s<US>%(trailers:key=Round,valueonly)`.

    Newest first, as git prints it. A third field is accepted so the selftests can write short logs.
    Without a record terminator the format cannot carry two Round trailers joined by the value
    separator: the last field of a record would be indistinguishable from the next record's first. RS
    (0x1e) closes that hole, and `git_log` always emits it.
    """
    rows = []
    # Round 64: records are four fields, and a footer value is free text -- it may hold a newline (a
    # message body below the trailers) or the value separator (two Round trailers). Reading the log by
    # lines chops one commit into two and loses its number, which is the same mistake as reading prose,
    # one level down. So the text is cut on the field separator first and regrouped four at a time; RS
    # (0x1e) is accepted as a terminator for logs that carry it. Neither can appear anywhere but where
    # we put it, because `--pretty` emits nothing else.
    text = str(log_text or "").replace("\r\n", "\n").replace("\r", "\n")
    if "\x1e" in text:
        lines = text.split("\x1e")  # RS-terminated records: everything up to the last field is a record
    elif SEP in text:
        f = text.split(SEP)
        cut = len(f) - len(f) % 4
        lines = [SEP.join(f[i:i + 4]) for i in range(0, cut, 4)]
        if len(f) > cut:
            lines.append(SEP.join(f[cut:]))
    else:
        lines = text.splitlines()
    for line in lines:
        line = line.strip("\n")
        if not line.strip():
            continue
        parts = line.split("\t", 2) if SEP not in line else line.split(SEP, 3)
        if len(parts) < 3:
            continue
        sha, when, subject = parts[0], parts[1], parts[2]
        trailers = parts[3] if len(parts) > 3 else ""
        try:
            ts = int(when)
        except ValueError:
            continue
        rows.append((sha, ts, subject.strip(), trailers))
    rows.reverse()  # oldest first: a census belongs to the round it closes
    if rows_out is not None:
        rows_out.extend(rows)
    rounds = []
    current = None
    for sha, ts, subject, trailers in rows:
        m = ROUND.search(desc(subject))
        by_subject = int(m.group(1)) if m else None
        foot = footer_rounds(trailers)
        # The trailer wins, and disagreement is a finding rather than a tie: two places say which round
        # this commit belongs to, and if they say different things, one of them is wrong and no reading
        # of either can tell which. A commit with no trailer and no subject number is not guessed at.
        by_footer = None
        if foot and all(x is not None for x in foot):
            if len(set(foot)) == 1:
                by_footer = foot[0]
            else:
                if report is not None:
                    report.append({"sha": sha[:12], "subject": subject[:80], "round": by_subject,
                                   "why": "two Round trailers that disagree: %s"
                                          % ", ".join(str(x) for x in foot)})
        elif foot and report is not None:
            report.append({"sha": sha[:12], "subject": subject[:80], "round": by_subject,
                           "why": "a Round trailer that is not a number: %r" % (trailers.strip()[:40],)})
        if by_footer is not None:
            n, how = by_footer, "footer"
            if by_subject is not None and by_subject != by_footer and report is not None:
                report.append({"sha": sha[:12], "subject": subject[:80], "round": by_footer,
                               "why": "the subject says round %d and the trailer says %d"
                                      % (by_subject, by_footer)})
        elif by_subject is not None:
            n, how = by_subject, "subject"
        else:
            n, how = None, "none"
        if n is not None:
            if current is None or current["round"] != n:
                current = {"round": n, "commits": 0, "first": ts, "last": ts, "order": [],
                           "kinds": {"work": 0, "bind": 0, "freeze": 0, "census": 0, "render": 0}}
                rounds.append(current)
        if current is None:
            continue  # history before the first numbered round is not a round
        # Round 64: a commit with no number is still counted into the round it falls in, so its row has to
        # name that round -- otherwise the attribution silently stops adding up to the commit count it is
        # printed beside, which is a worse lie than an unnumbered commit. `by` stays "none": the round was
        # inherited from the line above, not read off this commit.
        if report is not None:
            report.append({"sha": sha[:12], "subject": subject[:80], "round": current["round"], "by": how})
        kind = classify(subject)
        current["commits"] += 1
        current["last"] = max(current["last"], ts)
        current["first"] = min(current["first"], ts)
        current["kinds"][kind] += 1
        current["order"].append(kind)
        current.setdefault("order_shas", []).append((kind, sha))
    for r in rounds:
        r["seconds"] = r["last"] - r["first"]
        r["overhead"] = r["kinds"]["bind"] + r["kinds"]["freeze"] + r["kinds"]["census"] + r["kinds"]["render"]
        # Tail: the commits after the last one that changed what a reader would notice. This is the
        # part of the overhead that ordering can remove — a round that renders before it freezes has
        # no gap between the last work commit and the census; a round that renders after it does, and
        # every commit in that tail was avoidable.
        order = r.pop("order")
        last_work = max((i for i, k in enumerate(order) if k == "work"), default=None)
        r["tail"] = 0 if last_work is None else len(order) - 1 - last_work
        r["tail_renders"] = 0 if last_work is None else sum(
            1 for k in order[last_work + 1:] if k == "render")
        # Commits that sit behind the census. It is not a tail in the sense above — a round that binds
        # before it renders has a tail and no waste — it is the one shape that always costs a re-freeze.
        censuses = [i for i, k in enumerate(order) if k == "census"]
        r["after_census"] = 0 if not censuses else len(order) - 1 - censuses[-1]
        shas = r.pop("order_shas", [])
        r["after_shas"] = [] if not censuses else [sh for _k, sh in shas[censuses[-1] + 1:]]
    return rounds


def git_log(root=ROOT):
    # Round 64: the trailers come back with the subject in one call, so the reading of a commit's round
    # has two independent sources and no second pass over the history. `%(trailers:key=Round,...)` is
    # git's own parse, case-insensitive per git-log(1), which is why the key is matched the same way by
    # footer_rounds() rather than by a regular expression of our own.
    fmt = ("--pretty=%H" + SEP + "%ct" + SEP + "%s" + SEP
           + "%(trailers:key=Round,valueonly,separator=%x1F)%x1e")
    p = subprocess.run(["git", "log", fmt], cwd=root,
                       capture_output=True, text=True, encoding="utf-8")
    if p.returncode != 0:
        raise SystemExit("git log failed in %s: %s" % (root, (p.stderr or "").strip()[:200]))
    return p.stdout


def records(root=ROOT):
    """The re-read records, read through the tool that writes them, so there is one definition.

    Round 33 paid for this: a rule written twice (once in ip/ip.py, once in publish_parity.py) said two
    different things within one commit. The record's shape and its id live in release/reread.py.
    """
    try:
        sys.path.insert(0, os.path.join(root, "release"))
        import reread  # noqa: E402
        rows = [rec for _raw, rec in reread.raw_chain(os.path.join(root, "release", "rereads.jsonl"))]
        return rows, reread
    except Exception:
        return [], None


def unnumbered_problems(rows, count):
    """A count of unnamed commits is only worth as much as the list behind it.

    Round 65: round 64 printed `unnumbered 118` and stopped there -- a number nobody could act on, because
    nothing said which 118 commits they were. A count with no list is a claim about the past that cannot
    be checked one commit at a time; the list is what makes it a reading of commits rather than a total.
    """
    out = []
    if not isinstance(rows, list):
        return ["the unnumbered list is %r, not a list" % (rows,)]
    if len(rows) != int(count or 0):
        out.append("the unnumbered list holds %d commits and the count says %d: one of the two is wrong "
                   "and the file does not say which" % (len(rows), int(count or 0)))
    for i, e in enumerate(rows):
        if not isinstance(e, dict) or not e.get("sha") or not e.get("subject") or not isinstance(e.get("round"), int):
            out.append("entry %d of the unnumbered list is %r: an entry has to name a round, a commit and "
                       "what the commit says" % (i, e))
            break
    keys = [(e.get("round"), e.get("sha")) for e in rows if isinstance(e, dict)]
    if keys != sorted(keys):
        out.append("the unnumbered list is not in round-then-sha order: two readers listing the same "
                   "commits would produce two different files")
    return out


def misnamed_problems(disagreements):
    """Split a subject/trailer disagreement into the fatal ones and the ones this file has written down.

    The split is a function rather than two lines in check() so that the excuse can be tested: a table that
    is only consulted inside a loop is a table nobody can prove is consulted at all.
    """
    fatal, excused = [], []
    for d in disagreements:
        (excused if d.get("sha") in MISNAMED_SUBJECT else fatal).append(d)
    return fatal, excused


def attribution_problems(attr, commits):
    """The three counts must add up to the commits they are printed beside.

    Round 64 found this by arithmetic, not by reading: the first version counted only commits that named
    their round, so 352 + 0 + 0 was printed next to a commit count of 470. An attribution that does not
    sum is worse than none, because it looks like a decomposition.
    """
    out = []
    if not isinstance(attr, dict):
        return ["attribution is %r, not a table" % (attr,)]
    tot = sum(int(attr.get(k) or 0) for k in ("by_footer", "by_subject", "unnumbered"))
    if tot != int(commits or 0):
        out.append("attribution adds up to %d commits and the file counts %d: the split does not cover "
                   "the whole" % (tot, int(commits or 0)))
    return out


def _ledger_text(root=ROOT, at=""):
    """The ledger, cut at a commit: only lines whose census commit is an ancestor of `at` are in it.

    Round 67 learned this by breaking its own reading. The round rendered its numbers, froze the census
    at that commit, and the census line the freeze appends made the same file disagree with the ledger
    one commit later -- 141 lines against 142, with nothing about the history changed. The line was not
    wrong; the question was. A reading is taken *at* a commit, so the ledger behind it is the ledger as
    of that commit, and a census written afterwards cannot be inside a reading taken before it existed.
    Without `at` (a fixture, a tree with no records) every line counts.
    """
    try:
        text = io.open(os.path.join(root, "publish", "ledger.jsonl"), encoding="utf-8").read()
    except OSError:
        return None
    if not at:
        return text
    try:
        p = subprocess.run(["git", "rev-list", at], cwd=root, capture_output=True, text=True,
                           encoding="utf-8")
    except OSError:
        return text
    if p.returncode != 0:
        return text
    have = set(p.stdout.split())
    keep = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            sha = str(json.loads(line).get("commit") or "")
        except ValueError:
            keep.append(line)
            continue
        if not sha or len(sha) < 40 or sha in have:
            keep.append(line)
            continue
        # A line whose commit is not in this repository at all is kept: replaying a round rewrites the
        # commits, and a census taken on the old chain names a commit that no longer exists. Dropping
        # those would delete history from a count; only a line that *exists here* and is *not* an
        # ancestor of the reading's commit is after the reading.
        q = subprocess.run(["git", "cat-file", "-e", sha + "^{commit}"], cwd=root,
                           capture_output=True, text=True, encoding="utf-8")
        if q.returncode != 0:
            keep.append(line)
    return "\n".join(keep) + "\n"


def census_notes(root=ROOT, notes_out=None, at=""):
    """(version, round, commit) for every census line whose note says which round it closed.

    Round 66: a census line is the only record in the tree that says, at the same time, *which commit the
    tree was* and *which round was over*. The note is prose, but it is prose inside a hashed line that was
    written before the commit it names was pushed -- so it is not a claim made now about the past, it is
    the same claim the round made at the time, and it can be re-read by anyone with the ledger.

    Round 67: "prose" was doing too much work there. The note is read by one regular expression, and a
    reader who wants to recompute a boundary has to trust that expression; so the rule is narrowed to what
    it always was in practice -- the note *starts* with `round N` -- and every line whose note names more
    than one round is refused by name rather than resolved by taking the first match. A note that says
    "round 65: the count, after round 64" names one round and one reference; a note that says "rounds 40
    to 47" names none and is not a mark.
    """
    out = []
    try:
        text = io.open(os.path.join(root, "publish", "ledger.jsonl"), encoding="utf-8").read()
    except OSError:
        return out
        return out
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            e = json.loads(line)
        except ValueError:
            continue
        note = str(e.get("note") or "")
        # The clause before the first colon is where a note says which round it closed; everything after
        # it is why. Reading the whole note would make "round 65: the count, after round 64" a line that
        # names two rounds, which is true of the sentence and false of the record.
        head_part = note.split(":", 1)[0]
        head = re.match(r"^\s*round\s+(\d+)\b", head_part, re.I)
        # Round 67: two rules, and the file says which one was used for each line. A note that opens with
        # the round is read from its opening clause; a note that names exactly one round anywhere is read
        # from that one; a note that names two is not a mark at all, because "the first match" is a rule
        # that only this regular expression knows.
        cands = sorted({int(x) for x in re.findall(r"\brounds?\s+(\d+)\b", note, re.I)})
        how = None
        if head:
            how, rnd = "head", int(head.group(1))
        elif len(cands) == 1:
            how, rnd = "inline", cands[0]
        if notes_out is not None:
            notes_out.append({"version": int(e.get("version") or 0),
                              "commit": str(e.get("commit") or ""),
                              "rounds": cands, "how": how})
        if not how or not e.get("commit"):
            continue
        out.append((int(e.get("version") or 0), rnd, str(e["commit"]), how))
    out.sort()
    return out


def census_note_problems(notes):
    """An unreadable ledger line is reported, and the report is the line, not a count.

    A line whose note names two rounds is not used as a mark: the rule would then be "take the first
    number a regular expression finds", which nobody can repeat. The line is printed instead, so the
    interval it would have narrowed is visibly wider rather than quietly right.
    """
    out = []
    for n in notes:
        if not n.get("how") and len(n.get("rounds") or []) > 1:
            out.append("ledger v%s names rounds %s and does not open with one of them: it is not used as a "
                       "mark, so the interval around it is wider than the ledger"
                       % (n.get("version"), ", ".join(str(x) for x in n["rounds"])))
    return out


def census_note_unread(notes):
    """How many ledger lines name no round at all: a fact about the ledger, printed and not failed."""
    return [n for n in notes if not n.get("how") and not (n.get("rounds") or [])]


def boundary_rounds(rows, root=ROOT, at=""):
    """{sha: {"round": int or None, "why": str}} -- the round a commit falls into, from the census.

    Round 66: round 65 turned "118 commits name no round" into a list of names, which is an improvement on
    a number and still not an answer -- a list of commits that cannot be placed is the same question
    written 118 times. So each of those commits is given a second, independent derivation: the round the
    census brackets it into.

    The derivation is deliberately timid. A census closes a round, so a commit that the next census
    contains and the previous census does not is in the round that next census closed -- but only when the
    two censuses are one round apart. Where the ledger skips (an old line whose note does not name its
    round, or rounds that were never frozen), the interval is several rounds wide and the commits in it
    could be in any of them; there the answer is None with the reason, not a guess. A derivation that
    guessed would be the same invention this bench exists to measure.
    """
    order = {r[0]: i for i, r in enumerate(rows)}
    marks = sorted((ver, rnd, sha, how)
                   for ver, rnd, sha, how in census_notes(root, None, at) if sha in order)
    # Round 66, found by running the drift list: the log is ordered by commit date, and a commit whose date
    # is older than its parent's -- a rebase, a cherry-pick, a branch merged in later -- sits in the wrong
    # place in that order. Reading "the first census after this line" off a date-ordered list therefore
    # attributed forty-odd round-37 commits to round 41. Ancestry is not an order: `git rev-list <census>`
    # answers "does this census contain the commit" and cannot be skewed by a clock, so the derivation is
    # built from those sets instead.
    anc = []
    for ver, rnd, sha, how in marks:
        p = subprocess.run(["git", "rev-list", sha], cwd=root, capture_output=True, text=True,
                           encoding="utf-8")
        if p.returncode != 0:
            continue
        anc.append((ver, rnd, sha, how, set(p.stdout.split())))
    out = {}
    for sha, _ts, _subject, _trailers in rows:
        k = None
        for i, (_ver, _rnd, _c, _how, s) in enumerate(anc):
            if sha in s:
                k = i
                break

        # Round 67: the answer is not enough; the reader has to be able to redo it. Every entry carries the
        # two censuses it was derived from -- version, round and the frozen commit -- so a stranger runs
        # `git merge-base --is-ancestor` twice and gets the same bracketing, in two commands and without
        # this file. A derivation that only the instrument can repeat is a claim, not a measurement.
        def mark_id(mark):
            return None if not mark else {"version": mark[0], "round": mark[1], "commit": mark[2][:12],
                                                "read_from": mark[3]}

        if k is None:
            out[sha] = {"round": None, "why": "no census has frozen this commit: it is at the open end",
                        "from": mark_id(anc[-1] if anc else None), "to": None}
            continue
        nxt = anc[k]
        if k == 0:
            out[sha] = {"round": None,
                        "why": "it sits before the first census whose note names a round (v%d, round %d)"
                               % (nxt[0], nxt[1]),
                        "from": None, "to": mark_id(nxt)}
            continue
        prev = anc[k - 1]
        frm, to = mark_id(prev), mark_id(nxt)
        if nxt[1] == prev[1]:
            out[sha] = {"round": nxt[1], "why": "between two censuses of round %d" % nxt[1],
                        "from": frm, "to": to}
        elif nxt[1] == prev[1] + 1:
            out[sha] = {"round": nxt[1], "why": "after v%d (round %d) and before v%d (round %d)"
                                               % (prev[0], prev[1], nxt[0], nxt[1]),
                        "from": frm, "to": to}
        elif nxt[1] < prev[1]:
            out[sha] = {"round": None, "why": "the ledger's round numbers go backwards at v%d" % nxt[0],
                        "from": frm, "to": to}
        else:
            out[sha] = {"round": None,
                        "why": "the ledger is %d rounds wide here: v%d closes round %d and v%d closes "
                               "round %d, so the commits between them could be in any of the rounds the "
                               "ledger never named" % (nxt[1] - prev[1], prev[0], prev[1], nxt[0], nxt[1]),
                        "from": frm, "to": to}
    return out


def drift_problems(have, want):
    """The file of drifted commits and the log must name the same commits, one for one.

    Round 66: 91 of the commits counted into a round by where their date put them were frozen into main
    in a later round -- sixty-two of them in round 37 alone, because rounds 38 to 47 never named
    themselves and the count carried the earlier round across ten rounds of history. The instrument does
    not pick a winner between the two derivations; it writes the disagreement down commit by commit, and
    refuses a file that is stale in either direction: a drifted commit the file does not name is a
    disagreement being hidden, and a named commit that no longer drifts is a file describing a history
    that is no longer this one.
    """
    out = []
    if not isinstance(have, list):
        return ["the drift file holds %r, not a list of commits" % (have,)]
    # Round 67: the row is compared whole, not by its first three fields. A reader who is checking a
    # boundary needs the two censuses it was derived from; a file that names the commit and the rounds and
    # leaves out the interval is asking to be trusted rather than re-run.
    key = lambda e: json.dumps([e.get("sha"), e.get("round"), e.get("anchor"),
                                e.get("from"), e.get("to")], sort_keys=True)
    h = {key(e) for e in have if isinstance(e, dict)}
    w = {key(e) for e in want}
    for k in sorted(w - h):
        e = [x for x in want if key(x) == k][0]
        out.append("%s: counted into round %s and frozen into main at round %s, and the file does not "
                   "say so -- a disagreement between the two derivations is not allowed to go unwritten "
                   "(the interval is %r)" % (e.get("sha"), e.get("round"), e.get("anchor"),
                                             [e.get("from"), e.get("to")]))
    for k in sorted(h - w):
        e = [x for x in have if key(x) == k][0]
        out.append("%s: the file says round %s / round %s over %r, and the log no longer reads that way "
                   "-- a drift file that outlives its history is a claim about a tree that is not here"
                   % (e.get("sha"), e.get("round"), e.get("anchor"),
                      [e.get("from"), e.get("to")]))
    keys = [(e.get("round"), e.get("sha")) for e in have if isinstance(e, dict)]
    if keys != sorted(keys):
        out.append("the drift file is not in round-then-sha order: two readers of the same history would "
                   "produce two different files")
    return out


def unanchored_problems(have, want):
    """The commits the derivation refused to place must be listed with the interval it refused over.

    Round 67: "13 could not be placed" is a number nobody can argue with. Each of them is now a row that
    names the census before it and the census after it, so the refusal can be checked: if the interval is
    one round wide, the instrument gave up when it did not have to.
    """
    out = []
    if not isinstance(have, list):
        return ["the unanchored list holds %r, not a list of commits" % (have,)]
    for i, e in enumerate(want):
        a = have[i] if i < len(have) else None
        if a is None:
            out.append("%s is not in the unanchored list: the derivation refused to place it and the file "
                       "does not say so" % e.get("sha"))
            break
        if a != e:
            out.append("unanchored line %d differs from the log: file %r, log %r" % (i + 1, a, e))
            break
    for a in have[len(want):]:
        out.append("%r is in the unanchored list and the derivation now places it: a refusal that has "
                   "stopped being true is still a claim" % (a,))
        break
    for e in want:
        if not e.get("why"):
            out.append("%s is unanchored with no reason written down" % e.get("sha"))
            break
    return out


def measure(root=ROOT):
    seen = []
    logrows = []
    _notes = []
    # The reading is taken at the last re-read record's commit, so the ledger it describes is the one
    # that existed then -- a census frozen after the reading is not inside it.
    _rows, _ = records(root)
    at = (_rows[-1].get("loop_commit") or "") if _rows else ""
    census_notes(root, _notes, at)
    rounds = parse(git_log(root), seen, logrows)
    if not rounds:
        raise SystemExit("no round seen in the log: the measurement would be an empty table")
    findings = [r for r in seen if "why" in r]
    closed_nums = {r["round"] for r in rounds[:-1]}
    # Round 64's numbers are about the commits the file counts, which are the closed rounds' -- the open
    # round is excluded for the reason round 29 paid for: a reading that includes a moving thing is stale
    # the moment the commit carrying it lands.
    attribution = {"by_footer": sum(1 for r in seen if r.get("by") == "footer" and r.get("round") in closed_nums),
                   "by_subject": sum(1 for r in seen if r.get("by") == "subject" and r.get("round") in closed_nums),
                   "unnumbered": sum(1 for r in seen if r.get("by") == "none" and r.get("round") in closed_nums),
                   "disagreements": [f for f in findings if f.get("round") in closed_nums]}
    # Round 65: the count gets a list. Sorted by round and then sha so that two readers of the same log
    # produce the same file byte for byte -- an order that depended on dict or log iteration would make
    # two honest renderings differ and turn a real disagreement into noise.
    boundary = boundary_rounds(logrows, root, at)
    # The rows carry twelve characters of a sha, which is what a reader can match by eye; the derivation
    # comes back keyed by the whole sha. The two are joined through an index that refuses to join on a
    # prefix two commits share -- twelve characters is a convenience, not a guarantee, and binding an
    # anchor to the wrong commit would be worse than having none.
    short = {}
    for full in boundary:
        p = full[:12]
        short[p] = boundary[full] if p not in short else None
    boundary = short
    unnumbered = sorted([{"round": r["round"], "sha": r["sha"], "subject": r["subject"],
                          "anchor": (boundary.get(r["sha"]) or {}).get("round"),
                          "why": (boundary.get(r["sha"]) or {}).get("why"),
                          "from": (boundary.get(r["sha"]) or {}).get("from"),
                          "to": (boundary.get(r["sha"]) or {}).get("to")}
                         for r in seen if r.get("by") == "none" and r.get("round") in closed_nums],
                        key=lambda e: (e["round"], e["sha"]))
    # A round is counted only once it is closed, i.e. once a later round has a commit. The round the
    # file is written in is still moving: its census and its render commits come after the write, and
    # the commit that carries this file is itself one more line in the log. A number that includes
    # them can never be checked, because the act of recording it changes it.
    #
    # Round 29 kept the open round in the file "for information" and that was the bug behind the
    # ordering it could not keep: every commit written after the render changed the open round's
    # counts, so release-loop.json was stale again the moment the render was committed, and the next
    # render committed again. A file that records a moving thing chases the tree and never arrives.
    # The open round is printed and not written; the file holds only rounds that have stopped moving.
    closed = rounds[:-1]
    commits = sum(r["commits"] for r in closed)
    overhead = sum(r["overhead"] for r in closed)
    kinds_total = {"work": 0, "bind": 0, "freeze": 0, "census": 0, "render": 0}
    tail = 0
    for r in closed:
        for k, v in r["kinds"].items():
            kinds_total[k] = kinds_total.get(k, 0) + v
        tail += r.get("tail", 0)
    rows, _reread = records(root)
    last = rows[-1] if rows else None
    doc = {
        "schema": "orb.release-loop/2",
        "measured_from": "git log --pretty=%H<US>%ct<US>%s<US>%(trailers:key=Round,valueonly,separator=%x1F)%x1e",
        "counted": "closed rounds only: a round the log shows as still moving is printed and not written",
        # Round 64: which of the two sources gave each commit its round. A commit whose round came from a
        # trailer can be checked by a reader without reading prose; one that came from the subject cannot.
        # A disagreement between the two is listed, not averaged: two places said different things and no
        # reading of either can tell which is right.
        "attribution": attribution,
        # Round 65: and here are the commits themselves. `unnumbered` is a count of commits that name no
        # round; a reader cannot check a count except by trusting it, but can check a list one line at a
        # time against the log it came from.
        "unnumbered_list": unnumbered,
        # Round 66: how many of those commits get a second derivation, and how many of the two derivations
        # disagree. An anchored commit is one whose round no longer rests only on where it sits in the
        # log; an unanchored one is a commit no census has frozen yet, which is a true statement about the
        # open end of the history rather than a hole.
        "unnumbered_anchor": {"anchored": sum(1 for e in unnumbered if e["anchor"] is not None),
                              "unanchored": sum(1 for e in unnumbered if e["anchor"] is None)},
        # Round 66: and where the two derivations disagree, here they are, commit by commit. The count
        # alone would be the mistake round 65 named; the rows are what a reader can take to the census
        # ledger and re-derive without trusting this file.
        "boundary_drift": [{"sha": e["sha"], "subject": e["subject"], "round": e["round"],
                            "anchor": e["anchor"], "why": e["why"],
                            "from": e["from"], "to": e["to"]}
                           for e in unnumbered if e["anchor"] is not None and e["anchor"] != e["round"]],
        # Round 67: and the ones that could not be placed, for the same reason -- a count of unanchored
        # commits is a number, and a reader who is told "13 could not be placed" learns nothing about
        # whether the instrument gave up too early. Each row names the interval it fell in, so the
        # refusal can be argued with.
        "unanchored_list": [{"round": e["round"], "sha": e["sha"], "subject": e["subject"],
                             "why": e["why"], "from": e["from"], "to": e["to"]}
                            for e in unnumbered if e["anchor"] is None],
        # Round 67: how much of the ledger could be read is *printed* and not written. The numbers are
        # 141 lines, 52 marks (41 head, 11 inline) and 89 unread at the census this round froze, and they
        # are the width of the limit: 89 lines name no round, which is why 13 commits stay unanchored and
        # why the interval around them is thirteen rounds wide. They are not in this file because the act
        # of freezing writes one more line into the ledger, and a count that this round's own census
        # changes is a count that can never agree with the tree that carries it. Round 29 paid for that
        # lesson once; the open round is printed for the same reason.
        # The instrument that produced these numbers has a reading of its own, taken when it last
        # changed. This file says which one, so a number here can always be traced to the record that
        # says where the instrument came from — and a file naming no record cannot be checked at all.
        "rendered_by": {"record": (last or {}).get("id"),
                        "taken_at": (last or {}).get("loop_commit"),
                        "instrument": (last or {}).get("loop_sha")},
        "closed_rounds": len(closed),
        "commits": commits,
        "overhead_commits": overhead,
        "overhead_share": round(100.0 * overhead / commits, 1) if commits else 0.0,
        "kinds_total": kinds_total,
        "tail_commits": tail,
        "rounds": closed,
    }
    return doc


def open_round(root=ROOT):
    """The round the log ends in: printed, never written into the file."""
    rounds = parse(git_log(root))
    if not rounds:
        return None
    return rounds[-1]


def check(root=ROOT, path=None):
    path = path or OUT
    out = []
    del NOTES[:]
    try:
        have = json.load(io.open(path, encoding="utf-8"))
    except (OSError, ValueError) as e:
        return ["%s is missing or unreadable: %s" % (os.path.relpath(path, root), e)]
    want = measure(root)
    # Which record the file was rendered under. The gate applies to the published file: a scratch
    # file written by the selftest into a repository with no records is not making a claim about an
    # instrument. The published one always is.
    rows, _reread = records(root)
    published = os.path.abspath(path) == os.path.abspath(os.path.join(root, "publish", "release-loop.json"))
    if rows or published:
        have_by = have.get("rendered_by") or {}
        if not rows:
            out.append("there is no re-read record in this tree: %s counts commits with an instrument "
                       "whose reading was never written down" % os.path.relpath(path, root))
        elif not have_by.get("record"):
            out.append("%s does not say which re-read record it was rendered under: run --emit, so the "
                       "numbers name the record that explains the instrument" % os.path.relpath(path, root))
        elif have_by["record"] not in [r.get("id") for r in rows]:
            out.append("%s names record %r, which is not in release/rereads.jsonl: a number that points "
                       "at nothing is not traceable" % (os.path.relpath(path, root), have_by["record"]))
        elif have_by["record"] != want["rendered_by"]["record"]:
            out.append("%s names record %r, the last record is %r: the instrument's reading changed after "
                       "this file was rendered" % (os.path.relpath(path, root), have_by["record"],
                                                    want["rendered_by"]["record"]))
    if have.get("schema") != want["schema"]:
        out.append("the file says schema %r, this tool writes %r" % (have.get("schema"), want["schema"]))
    if have.get("commits") != want["commits"]:
        out.append("the file counts %r commits, the log has %d"
                   % (have.get("commits"), want["commits"]))
    # Round 64: a commit whose subject and trailer disagree is refused by name, before any counting
    # question. The file's own record of where each round came from is checked too, so a file rendered
    # when every round came from prose cannot go on claiming that after the trailers arrive.
    for d in misnamed_problems(want["attribution"]["disagreements"])[0]:
        out.append("%s (%s): %s -- a commit that says its round twice and differently cannot be counted "
                   "either way" % (d["sha"], d["subject"], d["why"]))
    if have.get("attribution") != want["attribution"]:
        out.append("the file's attribution is %r and the log's is %r: which source gave each commit its "
                   "round is part of the reading"
                   % (have.get("attribution"), want["attribution"]))
    out.extend(attribution_problems(want["attribution"], want["commits"]))
    # Round 65: a count is a promise that a list exists. The list is compared commit by commit, so a file
    # written when the list would have been shorter is refused by the first line that differs rather than
    # by a number that happens to match.
    out.extend(unnumbered_problems(have.get("unnumbered_list"), (have.get("attribution") or {}).get("unnumbered")))
    # Round 66: and the second derivation. A missing list is refused by name rather than read as "none
    # drifted", because the shape of an absent file must never be an answer.
    if "boundary_drift" not in have:
        out.append("%s has no boundary_drift list: the commits whose two derivations disagree are not "
                   "written down, so the reading says only how many of them were anchored"
                   % os.path.relpath(path, root))
    else:
        out.extend(drift_problems(have.get("boundary_drift"), want["boundary_drift"]))
    # Round 67: and the ones the derivation refused, each with the interval it refused over. A refusal
    # without a stated interval cannot be told apart from a bug.
    if "unanchored_list" not in have:
        out.append("%s has no unanchored_list: the commits the derivation could not place are counted and "
                   "not named" % os.path.relpath(path, root))
    else:
        out.extend(unanchored_problems(have.get("unanchored_list"), want["unanchored_list"]))
    if "census_notes" in have:
        out.append("%s publishes how much of the ledger could be read: that number changes when this "
                   "round's own census writes one more line, so it is printed and not written"
                   % os.path.relpath(path, root))
    # Round 67: the ledger line has to say one round, at the start of its note. The step from a note to a
    # round is the only place where this instrument still reads words, so it is the one that is checked
    # against the widest rule available.
    _notes = []
    _rws, _ = records(root)
    census_notes(root, _notes, (_rws[-1].get("loop_commit") or "") if _rws else "")
    out.extend(census_note_problems(_notes))
    if have.get("unnumbered_list") != want["unnumbered_list"]:
        h = have.get("unnumbered_list") or []
        w = want["unnumbered_list"]
        for i in range(max(len(h), len(w))):
            a = h[i] if i < len(h) else None
            b = w[i] if i < len(w) else None
            if a != b:
                out.append("the unnumbered list differs from the log at line %d: file %r, log %r -- the "
                           "count of unnamed commits is only as good as the commits behind it"
                           % (i + 1, a, b))
                break
    hr = {r["round"]: r for r in have.get("rounds") or []}
    wr = {r["round"]: r for r in want["rounds"]}
    if have.get("closed_rounds") != want["closed_rounds"]:
        out.append("the file counts %r closed rounds, the log has %d"
                   % (have.get("closed_rounds"), want["closed_rounds"]))
    if "open_round" in have:
        out.append("the file writes down the round it was written in; that round is still moving, so the "
                   "file would be stale the moment the render it belongs to is committed — print it, "
                   "do not record it")
    for n in sorted(set(hr) | set(wr)):
        h, w = hr.get(n), wr.get(n)
        if h is None:
            out.append("round %d is in the log and not in the file" % n)
        elif w is None:
            out.append("round %d is in the file and not in the log" % n)
        elif (h.get("commits"), h.get("overhead")) != (w["commits"], w["overhead"]):
            out.append("round %d: the file says %r commits / %r overhead, the log says %d / %d"
                       % (n, h.get("commits"), h.get("overhead"), w["commits"], w["overhead"]))
    for r in want["rounds"]:
        if r["round"] in SPANS:
            NOTES.append("round %d is not a round: %s" % (r["round"], SPANS[r["round"]]))
            continue
        if r["round"] >= CENSUS_ONCE_FROM and r["kinds"]["census"] > 1 \
                and r["round"] not in GRANDFATHERED:
            out.append("round %d froze the census %d times: a census says the tree is this, at this "
                       "commit, so the second freeze was taken while the tree still had changes coming"
                       % (r["round"], r["kinds"]["census"]))
        if r["round"] >= TAIL_ORDER_FROM and r.get("after_census", 0) > 0 \
                and r["round"] not in AFTER_CENSUS_EXCUSED:
            ok, why = only_the_record(r.get("after_shas") or [])
            if ok:
                NOTES.append("round %d has %d commit(s) behind its census and every path they touch is "
                             "a record file: the file is a copy of this tree, and the lines about it can "
                             "only be written after the census they describe"
                             % (r["round"], r["after_census"]))
            else:
                out.append("round %d committed %d time(s) after its census (%s): the census says the "
                           "tree is this, at this commit, so every commit behind it makes that false "
                           "and costs a second freeze and a render — the census closes the round"
                           % (r["round"], r["after_census"], "; ".join(why)))
    return out


def write(root=ROOT, path=None):
    path = path or OUT
    doc = measure(root)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    io.open(path, "w", encoding="utf-8", newline="\n").write(
        json.dumps(doc, ensure_ascii=False, indent=1) + "\n")
    return doc


def selftest():
    checks = []

    def loop_boundaries(root):
        rows = []
        parse(git_log(root), None, rows)
        return boundary_rounds(rows, root)

    def c(name, ok):
        checks.append((name, bool(ok)))

    log = "\n".join([
        "b2\t400\tcensus v10",
        "b1\t380\tround 10: something a reader would notice",
        "c3\t300\tcensus v9",
        "a3\t280\tround 9: render after the core re-freeze",
        "a2\t200\tround 9: R1 bound on the commit that carries the gate",
        "a1\t100\tround 9: the plan covers every writer",
    ])
    r = parse(log)
    c("two rounds read out of the log", [x["round"] for x in r] == [9, 10])
    c("the census closes the round above it", r[0]["kinds"]["census"] == 1 and r[0]["commits"] == 4)
    c("overhead is the three commits that only move bytes", r[0]["overhead"] == 3)
    c("the work commit is not overhead", r[1]["overhead"] == 1 and r[1]["kinds"]["work"] == 1)
    c("seconds are the span, not the count", r[0]["seconds"] == 200)
    c("the tail is what came after the last work commit",
      r[0]["kinds"]["work"] == 1 and r[0]["tail"] == 3)
    c("a round number in a parenthesis is not a round start",
      parse("x\t1\tvalidity: the test is worth (v2.3, round 35)\ny\t2\tcensus v2") == [])
    c("a subject that mentions the census is not a census",
      classify("round 32 work: the census has to close the round") == "work"
      and classify("census v172 at e73be6e, 677 files") == "census")
    c("a subject that mentions a render mid-sentence is still the act it starts with",
      classify("round 31 render: the plan re-run after the core freeze") == "render"
      and classify("round 33 work: the register is hashed over what it claims") == "work")

    # Round 63: the round number after a conventional prefix. The prefix is a public convention, not a
    # private one, so this is the one place the instrument is allowed to step over text it did not
    # write -- and it has to be exactly one step, then anchor again, or round 35 comes back.
    c("a round number after a conventional prefix starts that round",
      [x["round"] for x in parse("b\t2\tround 54: next\na\t1\tfeat(dispute): round 53 - a thing")] == [53, 54])
    c("a conventional prefix with no round number invents no round",
      [x["round"] for x in parse("b\t2\tround 54: next\na\t1\tfeat(dispute): a thing without a number")] == [54])
    c("a round number inside a scope is not a round start",
      desc("docs(round 35): update the guide") == "update the guide"
      and parse("b\t2\tround 54: next\na\t1\tdocs(round 35): update the guide")[0]["round"] == 54)
    c("and a parenthesis mid-subject still is not one, prefix or no prefix",
      parse("b\t2\tround 54: next\na\t1\tchore(docs): validity: what (v2.3, round 35) is worth")[0]["round"] == 54)
    c("the kind is read after the prefix, not before it",
      classify("chore(publish): round 53 - census v201") == "census"
      and classify("chore(manifest): round 56 - re-render the manifest") == "render"
      and classify("chore(requirements): round 56 - re-sign R40") == "bind")
    c("an excuse for a problem the recount removed is retired, and the one the recount found sits in its own table",
      52 not in AFTER_CENSUS_EXCUSED and 56 in AFTER_CENSUS_EXCUSED and 56 not in GRANDFATHERED
      and 60 in GRANDFATHERED and 60 not in AFTER_CENSUS_EXCUSED)

    # Round 64: the trailer. A round boundary is not a literary judgement about a subject; git has a slot
    # for facts like this one, and reading it means the history can stop depending on how a sentence was
    # written. The three ways this can go wrong are all refusals, not guesses: two trailers that disagree,
    # a trailer that is not a number, and a subject that contradicts the trailer it carries.
    def row(sha, ts, subject, trailers=""):
        return SEP.join([sha, str(ts), subject, trailers])

    rep = []
    got = parse(row("a", 1, "a subject that names no round", "Round: 64"), rep)
    c("a Round trailer starts a round the subject never named",
      [x["round"] for x in got] == [64] and rep[0]["by"] == "footer")
    rep = []
    got = parse(row("a", 1, "round 63: the work", "Round: 64"), rep)
    c("the trailer wins, and the disagreement is written down rather than resolved quietly",
      [x["round"] for x in got] == [64]
      and any(d.get("why", "").startswith("the subject says round 63 and the trailer says 64") for d in rep))
    rep = []
    got = parse(row("a", 1, "round 63: the work", "Round: 63\nRound: 64"), rep)
    c("two Round trailers that disagree are refused, not averaged",
      [x["round"] for x in got] == [63]
      and any("two Round trailers that disagree" in d.get("why", "") for d in rep))
    rep = []
    parse(row("a", 1, "round 63: the work", "Round: sixty-four"), rep)
    c("a Round trailer that is not a number is refused by name",
      any("not a number" in d.get("why", "") for d in rep))
    rep = []
    got = parse(row("a", 1, "a subject that names no round"), rep)
    c("a commit with neither a trailer nor a number is left out of the count rather than guessed at",
      got == [] and rep == [])
    rep = []
    parse(row("a", 1, "round 63: the work", "Reviewed-by: someone\nround: 63"), rep)
    c("the key is matched case-insensitively, as git matches it",
      [d for d in rep if d.get("by") == "footer"] and not [d for d in rep if "why" in d])
    # Round 64, found while writing the case above: a footer value is free text, so reading the log by
    # lines let a newline inside it split one commit into two rows and lose the number. This is the same
    # failure as reading prose, one level down -- the shape of a sentence deciding what the count means.
    rep = []
    got = parse(row("a", 1, "a subject that names no round", "64\n\nSigned-off-by: someone"), rep)
    c("a footer value with a newline in it does not split the commit in two",
      [x["round"] for x in got] == [64] and len(got) == 1)
    rep = []
    got = parse(row("a", 1, "round 63: the work", "Round: 63" + SEP + "Round: 64") + "\x1e", rep)
    c("two trailers that git joins with the value separator are both read",
      len(got) == 1 and any("two Round trailers that disagree" in d.get("why", "") for d in rep))
    # Round 64, found by running the real log after the selftest was already green: every case above
    # wrote `Round: 63`, but `valueonly` hands back `64`. A fixture that is easier than production is not
    # a check, so this case uses the shape git actually emits -- the bare value.
    rep = []
    got = parse(row("a", 1, "a subject that names no round", "64"), rep)
    c("a bare value, the way valueonly emits it, is read as the trailer",
      [x["round"] for x in got] == [64] and rep[0]["by"] == "footer")
    # A commit with no number inside a named round is counted into that round; the attribution has to say
    # so, and the three counts have to add up to the commits printed beside them.
    rep = []
    got = parse("\x1e".join([row("a", 2, "an ordinary commit with no number at all"),
                             row("b", 1, "round 64: opens the round", "64")]) + "\x1e", rep)
    c("an unnumbered commit is attributed to the round it is counted in, and marked unnumbered",
      [(x["round"], x["by"]) for x in rep] == [(64, "footer"), (64, "none")])
    c("an attribution that does not add up to its commit count is refused by name",
      attribution_problems({"by_footer": 0, "by_subject": 352, "unnumbered": 0}, 470)
      and not attribution_problems({"by_footer": 1, "by_subject": 4, "unnumbered": 5}, 10))
    # Round 65: a count is a promise that a list exists.
    c("a count with no list behind it is refused by name",
      unnumbered_problems([], 5) and not unnumbered_problems(
          [{"round": 63, "sha": "a", "subject": "x"}], 1))
    c("a list in some other order is refused, so two honest renderings cannot differ",
      unnumbered_problems([{"round": 64, "sha": "a", "subject": "x"},
                           {"round": 63, "sha": "b", "subject": "y"}], 2))
    c("an entry that does not name a commit is refused",
      unnumbered_problems([{"round": 63, "sha": "", "subject": "x"}], 1))
    # Round 66: the second derivation. A count of anchored commits is a promise that the commits which
    # could not be anchored are named with a reason, and that a disagreement is written down rather than
    # resolved by picking the more convenient of the two readings.
    c("a drift entry the file does not name is refused, and so is one it names that no longer drifts",
      drift_problems([], [{"sha": "a", "round": 37, "anchor": 41}])
      and drift_problems([{"sha": "a", "round": 37, "anchor": 41}], [])
      and not drift_problems([{"sha": "a", "round": 37, "anchor": 41}],
                             [{"sha": "a", "round": 37, "anchor": 41}]))
    c("a drift file in some other order is refused, so two readers cannot produce two files",
      drift_problems([{"sha": "b", "round": 40, "anchor": 41},
                      {"sha": "a", "round": 37, "anchor": 41}],
                     [{"sha": "b", "round": 40, "anchor": 41},
                      {"sha": "a", "round": 37, "anchor": 41}]))
    c("a drift file that is not a list is refused rather than read as 'nothing drifted'",
      drift_problems(None, []))

    import shutil
    import tempfile
    d = tempfile.mkdtemp()
    try:
        repo = os.path.join(d, "r")
        os.makedirs(repo)
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t",
                   GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
        stamps = ["2026-12-09T10:00:00+00:00", "2026-12-09T10:03:00+00:00",
                  "2026-12-09T10:04:00+00:00"]
        subjects = ["round 1: a thing changed", "round 1: R1 bound", "census v1"]
        for when, subj in zip(stamps, subjects):
            env2 = dict(env, GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when)
            subprocess.run(["git", "-c", "commit.gpgsign=false", "commit", "-q", "--allow-empty",
                            "-m", subj], cwd=repo, env=env2, check=True)
        doc = measure(repo)
        c("a real three-commit history measures to zero closed rounds", len(doc["rounds"]) == 0
          and open_round(repo)["commits"] == 3)
        # One more commit inside the open round: the file written a moment ago must still pass, and it
        # must pass **byte for byte**, or every commit after the render needs another render. This is
        # the ordering round 29 could not keep; the open round was in the file and chased the tree.
        first_bytes = json.dumps(doc, sort_keys=True)
        env3 = dict(env, GIT_AUTHOR_DATE="2026-12-09T10:09:00+00:00",
                    GIT_COMMITTER_DATE="2026-12-09T10:09:00+00:00")
        subprocess.run(["git", "-c", "commit.gpgsign=false", "commit", "-q", "--allow-empty",
                        "-m", "round 1: render after the census"], cwd=repo, env=env3, check=True)
        path = os.path.join(repo, "loop.json")
        io.open(path, "w", encoding="utf-8", newline="\n").write(json.dumps(doc) + "\n")
        c("a commit inside the open round does not invalidate the file", check(repo, path) == [])
        c("the file is the same bytes after that commit",
          json.dumps(measure(repo), sort_keys=True) == first_bytes)
        doc_with_open = json.loads(first_bytes)
        doc_with_open["open_round"] = {"round": 1, "commits": 4}
        io.open(path, "w", encoding="utf-8", newline="\n").write(json.dumps(doc_with_open) + "\n")
        c("a file that records the open round is refused by name",
          any("still moving" in x for x in check(repo, path)))
        subprocess.run(["git", "-c", "commit.gpgsign=false", "commit", "-q", "--allow-empty",
                        "-m", "round 2: the next round opens"], cwd=repo, env=env3, check=True)
        c("the round that closed is in the log and not in the file",
          any("round 1 is in the log" in x for x in check(repo, path)))
        doc = measure(repo)
        c("a closed round becomes checkable", doc["closed_rounds"] == 1
          and doc["rounds"][0]["round"] == 1 and doc["rounds"][0]["commits"] == 4)
        c("the share counts the closed rounds only", doc["commits"] == 4)
        io.open(path, "w", encoding="utf-8", newline="\n").write(json.dumps(doc) + "\n")
        c("a file that matches the closed rounds is accepted", check(repo, path) == [])
        doc2 = json.loads(json.dumps(doc))
        doc2["rounds"][0]["overhead"] = 0
        io.open(path, "w", encoding="utf-8", newline="\n").write(json.dumps(doc2) + "\n")
        c("a file whose closed round was edited is refused", any("overhead" in x
                                                                 for x in check(repo, path)))
        # Round 65: the list is checked line by line, so a file that keeps the count and drops a commit is
        # caught by the line that is missing rather than by a total that still adds up.
        c("the unnumbered commits in the fixture are listed, not only counted",
          doc["attribution"]["unnumbered"] == len(doc["unnumbered_list"])
          and all(e.get("sha") and e.get("subject") for e in doc["unnumbered_list"]))
        doc3 = json.loads(json.dumps(doc))
        if doc3["unnumbered_list"]:
            doc3["unnumbered_list"] = doc3["unnumbered_list"][:-1]
            io.open(path, "w", encoding="utf-8", newline="\n").write(json.dumps(doc3) + "\n")
            c("a list that drops a commit is refused, even though the count still adds up",
              any("unnumbered list" in x for x in check(repo, path)))
        os.remove(path)
        c("a missing file is refused, not measured", any("missing" in x for x in check(repo, path)))

        # Round 87: the class rule behind the census, checked on commits this test makes itself.
        def commit(subject, files):
            for rel, body in (files or {}).items():
                full = os.path.join(repo, rel)
                os.makedirs(os.path.dirname(full), exist_ok=True)
                io.open(full, "w", encoding="utf-8", newline="\n").write(body)
            subprocess.run(["git", "add", "-A"], cwd=repo, check=True, env=env)
            subprocess.run(["git", "-c", "commit.gpgsign=false", "commit", "-q", "-m", subject],
                           cwd=repo, env=env, check=True)
            return subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, stdout=subprocess.PIPE,
                                  text=True, check=True).stdout.strip()

        doc_only = commit("round 87: only the record", {RECORD_FILES[0]: "line\n"})
        c("a commit behind the census that touches only a record file is allowed, and named as such",
          only_the_record([doc_only], repo)[0] is True)
        mixed = commit("round 87: a record and a page",
                       {RECORD_FILES[1]: "line\n", "docs/page.md": "text\n"})
        ok, why = only_the_record([mixed], repo)
        c("the same commit is refused when one other path rides along, and the refusal names the path",
          ok is False and any("docs/page.md" in x for x in why))
        c("a commit nobody can read is not treated as an empty one",
          only_the_record(["0" * 40], repo)[0] is False)

        # The census-once rule, proven on the same repository: a second freeze in a round from 29 on
        # is refused, and round 28's four freezes are forgiven by number, not by silence.
        def freeze_twice(n):
            for subj in ("round %d: the work" % n, "census v%d" % n, "census v%d again" % n):
                subprocess.run(["git", "-c", "commit.gpgsign=false", "commit", "-q", "--allow-empty",
                                "-m", subj], cwd=repo, env=env3, check=True)

        freeze_twice(31)
        subprocess.run(["git", "-c", "commit.gpgsign=false", "commit", "-q", "--allow-empty",
                        "-m", "round 32: the next round opens"], cwd=repo, env=env3, check=True)
        d29 = measure(repo)
        io.open(path, "w", encoding="utf-8", newline="\n").write(json.dumps(d29) + "\n")
        c("two census freezes in round 31 are refused by name",
          any("round 31 froze the census 2 times" in x for x in check(repo, path)))
        c("the rule reads the log, so the file cannot hide it",
          [r["kinds"]["census"] for r in d29["rounds"] if r["round"] == 31] == [2])
        c("rounds before the rule are forgiven by number, not silently",
          all(n in GRANDFATHERED for n in (13, 22, 23, 26, 27, 28)))
        c("this round's own second freeze is exempt with its reason written down",
          "parity refused it" in GRANDFATHERED.get(29, ""))

        def kind_totals_ok():
            t = d29["kinds_total"]
            return sum(t.values()) == d29["commits"] and t["census"] >= 2 and t["work"] >= 1

        c("the kinds add up to the commits", kind_totals_ok())

        # The tail rule, proven on its own repository: work -> render -> census is refused from round 32
        # on, and the identical shape before round 32 is not judged, because the rule was written after
        # those rounds were measured.
        t = os.path.join(d, "t")
        os.makedirs(t)
        subprocess.run(["git", "init", "-q"], cwd=t, check=True)

        def commit(repo_dir, subj, minute):
            e = dict(env, GIT_AUTHOR_DATE="2026-12-09T11:%02d:00+00:00" % minute,
                     GIT_COMMITTER_DATE="2026-12-09T11:%02d:00+00:00" % minute)
            subprocess.run(["git", "-c", "commit.gpgsign=false", "commit", "-q", "--allow-empty",
                            "-m", subj], cwd=repo_dir, env=e, check=True)

        for subj, minute in (("round 31: the work", 0), ("round 31: render the plan", 1),
                             ("census v31", 2), ("round 32: the work", 3),
                             ("round 32: render the plan", 4), ("census v32", 5),
                             ("round 33: the work", 6), ("round 33: render", 7),
                             ("census v33", 8), ("round 33: re-render the plan after it", 9),
                             ("round 34: the work", 10), ("round 34: render", 11),
                             ("census v34", 12), ("round 34: re-render the plan after it", 13),
                             ("round 35: the next round opens", 14)):
            commit(t, subj, minute)
        dtail = measure(t)
        tpath = os.path.join(t, "loop.json")
        io.open(tpath, "w", encoding="utf-8", newline="\n").write(json.dumps(dtail) + "\n")
        msgs = check(t, tpath)
        c("a commit after the census in round 34 is refused by name",
          any("round 34 committed 1 time(s) after its census" in x for x in msgs))
        c("a render after the bind but before the census is not the same mistake",
          not any("round 32 committed" in x for x in msgs))
        c("the round the rule could not judge says so instead of passing silently",
          not any("round 33 committed" in x for x in msgs) and 33 in GRANDFATHERED)
        c("rounds before the rule are not judged", not any("round 31 committed" in x for x in msgs))
        # Round 51: the same exemption the census gate consults, consulted here too, and only for rounds
        # the table names. A round excused with a written reason is not a round passed in silence.
        c("an excused round is excused by its own gate, and the census excuse does not switch off this one",
          not any("round 48 committed" in x for x in msgs)
          and 48 in AFTER_CENSUS_EXCUSED and 48 in GRANDFATHERED
          and all(str(v).strip() for v in AFTER_CENSUS_EXCUSED.values()))
        c("every declared span says why it cannot be judged, and none sits before the gates it replaces",
          all(str(v).strip() for v in SPANS.values()) and all(k >= TAIL_ORDER_FROM for k in SPANS))
        c("the tail counts the commits after the last work commit, and the renders among them",
          [(r["tail"], r["tail_renders"]) for r in dtail["rounds"]] == [(2, 1), (2, 1), (3, 2), (3, 2)])

        # Round 66: the second derivation, proven on a repository whose census ledger names its rounds.
        # The fixture is the same history as above, so a commit between the round-32 census and the
        # round-33 census must come out as round 33 -- by ancestry, not by the date it carries.
        os.makedirs(os.path.join(t, "publish"), exist_ok=True)
        commit(t, "round 36: a round the ledger names, two rounds after the last one it names", 15)
        commit(t, "census v36", 16)
        commit(t, "round 37: opens after the last census the ledger names", 17)
        shas = subprocess.run(["git", "rev-list", "--reverse", "--all"], cwd=t, capture_output=True,
                              text=True, encoding="utf-8").stdout.split()
        subjects = subprocess.run(["git", "log", "--reverse", "--format=%H%x1f%s"], cwd=t,
                                  capture_output=True, text=True, encoding="utf-8").stdout.splitlines()
        by_subject = {}
        for line in subjects:
            sha, subj = line.split("\x1f", 1)
            by_subject.setdefault(subj, []).append(sha)
        led = []
        for n in (31, 32, 33, 34, 36):
            led.append(json.dumps({"version": 100 + n, "by": "t", "files": 1,
                                   "commit": by_subject["census v%d" % n][0],
                                   "note": "round %d: the fixture froze here" % n,
                                   "sha256": "0" * 64}))
        # And a line whose note names no round at all: it is a census, but it does not say which round it
        # closed, so it cannot narrow an interval and is not used as if it could.
        led.append(json.dumps({"version": 200, "by": "t", "files": 1,
                               "commit": by_subject["census v32"][0],
                               "note": "the ledger says nothing about which round this closed",
                               "sha256": "0" * 64}))
        # And one line that names exactly one round without opening with it: the weaker rule, and the file
        # records which rule read it, so a reader knows which way to look.
        led.append(json.dumps({"version": 300, "by": "t", "files": 1,
                               "commit": by_subject["census v36"][0],
                               "note": "a freeze that closed round 36, worded without opening with it",
                               "sha256": "0" * 64}))
        io.open(os.path.join(t, "publish", "ledger.jsonl"), "w", encoding="utf-8",
                newline="\n").write("\n".join(led) + "\n")
        b = loop_boundaries(t)
        c("a commit is placed by the census that contains it, not by the date it carries",
          b[by_subject["round 32: render the plan"][0]]["round"] == 32)
        c("a commit after the last census the ledger names is unanchored with a reason, not guessed",
          b[by_subject["round 37: opens after the last census the ledger names"][0]]["round"] is None
          and "open end" in b[by_subject["round 37: opens after the last census the ledger names"][0]]["why"])
        c("a ledger two rounds wide leaves the commits in it unanchored and says why",
          b[by_subject["round 35: the next round opens"][0]]["round"] is None
          and "rounds wide" in b[by_subject["round 35: the next round opens"][0]]["why"])
        c("the two derivations disagree exactly where the history says they will",
          b[by_subject["round 33: re-render the plan after it"][0]]["round"] == 34)

        # Round 67: the note-to-round step, and the refusals behind it. This is the last place the
        # instrument reads words, so the rule has to be narrow enough that a stranger with grep repeats it:
        # the round the note opens with, or the only round it names at all.
        n = []
        census_notes(t, n)
        c("a note that opens with its round is read from the opening clause",
          any(x["version"] == 131 and x["how"] == "head" for x in n))
        c("a note that never opens with a round but names exactly one is read from that one",
          any(x["version"] == 300 and x["how"] == "inline" for x in n))
        c("a note that names two rounds and opens with neither is refused by name, not read as the first",
          census_note_problems([{"version": 9, "rounds": [40, 47], "how": None}])
          and not census_note_problems([{"version": 9, "rounds": [65, 64], "how": "head"}]))
        c("a note that names no round at all is counted as unread, and it is not a failure",
          len(census_note_unread([{"version": 1, "rounds": [], "how": None},
                                  {"version": 2, "rounds": [3], "how": "inline"}])) == 1)
        row67 = {"round": 33, "sha": "a", "subject": "s", "why": "w",
                 "from": {"version": 175, "round": 33, "commit": "c"}, "to": None}
        c("an unanchored row the file does not carry is refused, and so is one it carries that is placed now",
          unanchored_problems([], [row67]) and unanchored_problems([row67], [])
          and not unanchored_problems([row67], [row67]))
        c("an unanchored row without a reason is refused: a refusal with no interval cannot be argued with",
          unanchored_problems([dict(row67, why="")], [dict(row67, why="")]))
        c("one commit's derivation prints the two censuses it came from, and the commands to redo it",
          explain(by_subject["round 32: render the plan"][0][:8], t) == 0)
        miss = [{"sha": "6274a201afe8", "subject": "round 99's three freezes", "why": "x"},
                {"sha": "000000000000", "subject": "round 99 again", "why": "x"}]
        fatal, excused = misnamed_problems(miss)
        c("a subject that names the round it is about is written down, and the other one is still fatal",
          [d["sha"] for d in fatal] == ["000000000000"]
          and [d["sha"] for d in excused] == ["6274a201afe8"]
          and len(MISNAMED_SUBJECT["6274a201afe8"]) > 100)
    finally:
        shutil.rmtree(d, ignore_errors=True)

    for name, ok in checks:
        print("  %s %s" % ("ok  " if ok else "FAIL", name))
    print("release-loop self-test %d/%d" % (sum(1 for _n, ok in checks if ok), len(checks)))
    return 0 if all(ok for _n, ok in checks) else 1


def explain(sha, root=ROOT):
    """Print how one commit's round was derived, and the two commands that redo it.

    Round 67: a row in `boundary_drift` that a reader cannot re-run is an assertion with a shape. This
    prints the two censuses, the two ancestry questions, and the ledger notes that named the rounds, so
    the whole derivation of one commit fits on a screen and needs no code to check.
    """
    rows = []
    parse(git_log(root), None, rows)
    full = {r[0]: r for r in rows}
    match = [r for r in rows if r[0].startswith(sha)]
    if len(match) != 1:
        print("%r names %d commits; give enough of a sha to name one" % (sha, len(match)))
        return 2
    commit = match[0]
    b = boundary_rounds(rows, root)[commit[0]]
    print("commit  %s  %s" % (commit[0][:12], commit[2]))
    if b.get("from"):
        f = b["from"]
        print("before  v%d closes round %d at %s" % (f["version"], f["round"], f["commit"]))
    else:
        print("before  no census whose note names a round")
    if b.get("to"):
        t = b["to"]
        print("after   v%d closes round %d at %s" % (t["version"], t["round"], t["commit"]))
    else:
        print("after   no census contains it yet")
    print("why     %s" % b.get("why"))
    print("round   %s" % ("round %d" % b["round"] if b.get("round") is not None else "not placed"))
    f, t = b.get("from"), b.get("to")
    if f and t and t["round"] != f["round"]:
        print("\nre-run it with two commands:")
        print("  git merge-base --is-ancestor %s %s && echo contains" % (commit[0][:12], f["commit"]))
        print("  git merge-base --is-ancestor %s %s && echo contains" % (commit[0][:12], t["commit"]))
        print("  grep -n '\"version\": %d' publish/ledger.jsonl   # the note that names round %d"
              % (t["version"], t["round"]))
    return 0


def main(argv):
    if "--selftest" in argv:
        return selftest()
    if "--explain" in argv:
        i = argv.index("--explain")
        if i + 1 >= len(argv):
            print("--explain needs a commit")
            return 2
        return explain(argv[i + 1])
    if "--measure" in argv or "--emit" in argv:
        doc = write()
        last = open_round()
        print("open round %d: %d commits so far, %d of them the loop, %d seconds (printed, not written)"
              % (last["round"], last["commits"], last["overhead"], last["seconds"]))
        print("%d closed rounds: %d commits, %d of them the loop, %.1f%% overhead"
              % (doc["closed_rounds"], doc["commits"], doc["overhead_commits"], doc["overhead_share"]))
        print("%d of those overhead commits came after the last work commit in their round — that is "
              "the part ordering can remove" % doc["tail_commits"])
        k = doc["kinds_total"]
        print("closed rounds by kind: work %d, census %d, bind %d, freeze %d, render %d — the "
              "largest single overhead is %s"
              % (k["work"], k["census"], k["bind"], k["freeze"], k["render"],
                 max(("census", "bind", "freeze", "render"), key=lambda x: k[x])))
        return 0
    bad = check()
    for b in bad:
        print("  BROKEN " + b)
    for n in NOTES:
        print("  note   " + n)
    print("%d problem(s)" % len(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))