# Eight tests about surviving the founder

v2.1 section seven asks the project to prove it does not depend on one person, and lists eight
tests. A brief like that is easy to satisfy on paper: write the eight sentences into a table, put
`PROVEN` beside each one, and the section is done. This repository had exactly that failure mode
available, because it already keeps a register of eleven single points — `risk/single-points.json`,
where the first entry is `the founder`, `has_alternative: false`, `recovery_plan: "none written"`.

Two files that both read fine and contradict each other are worse than one file that admits a gap.
So the round produced a table that is allowed to say `REFUTED`, and a check that reads both files at
once.

## The table

`exit/v21.json` answers the eight tests, one row each, with one of three verdicts:

| verdict | what it means | what the row must carry |
|---|---|---|
| `PROVEN` | the claim was exercised here, and the command that exercises it can be re-run | a scope of at least four words, and a command whose script exists in this tree |
| `NOT_TESTABLE` | the claim cannot be settled without a party who is not us | a reason of at least eight words, and the single point that blocks it |
| `REFUTED` | the claim is false, and the register says why | the single point that refutes it |

The current answers are four proven, three not testable, one refuted:

1. Base CI runs without the founder — proven. The runner is triggered by a push or the weekly
   schedule; this machine is not in that path.
2. A stranger can complete the contributor path — not testable. Nobody outside this account has
   ever opened an issue, sent a pull request, or filed a worksheet.
3. A maintainer can take over a module — not testable. There is one maintainer.
4. Revoked permissions stop working — not testable. This repository issues no roles, and the
   account's GitHub permissions cannot be read from inside the tree.
5. A backup restores — proven, for the published archive only. Unzip it and 43 stations run with no
   git history, no key, no network. The private working copy and the ledgers outside the tree are
   not covered by that sentence.
6. A key report verifies alone — proven. A second implementation, no imports from this tree, no
   socket, nine facts over the exact bytes.
7. The project moves to another environment — proven, weakly. Two operating systems, two Python
   versions, recorded by the same operator, which is not a stranger's machine.
8. No personal account is the only way this runs — **refuted**. The founder holds the signing key,
   the only personal access token, and the only account that can push to main.

## What the check refuses

`exit/v21.py --check` is not a formatter. Six refusals, all of them things a polite table would do:

1. Fewer or more than eight tests. The brief names eight; a table with seven is answering a
   different brief.
2. A `PROVEN` test with no scope, or one whose command names a script that is not in the tree.
   "Proven" and "reproducible" are the same claim, or the first one is an opinion.
3. A `NOT_TESTABLE` row with a reason shorter than eight words. `nobody asked` is not a reason.
4. A `REFUTED` row that cites nothing. A refutation has a cause; name it.
5. A `PROVEN` row that cites a single point with no alternative and no way back. One of the two is
   wrong, and the register was written first.
6. **A single point with no alternative and no way back that no short-of-proven test cites.** This
   is the one that matters. It means the register says a hole exists and the acceptance table does
   not mention it, which is exactly how a project talks itself into believing it is portable.

Test 8's row is therefore not a formality: it is the row the sixth refusal depends on.

## A real hole found while building it

The first draft of the check treated `recovery_plan` values of `""`, `"none"` and `"none written"`
as "no plan". `s7`, the signing key, says:

> `none; a lost key means re-issuing identity and re-signing every filing`

That string starts with `none` and then explains itself, so the first draft read it as a plan. The
consequence was concrete: rewriting test 8 to `PROVEN` and dropping its citations passed the check,
because `s7` no longer counted as unbacked. The station caught it — the on-disk bad copy was accepted
when it should have been refused — and the fix is that a plan beginning with `none` is not a plan,
however much follows the semicolon. After the fix the same bad copy is refused with
`has no alternative and no plan`.

This is the same class of mistake the bench keeps finding in other people's work: a field that is
present is not a field that is true.

## What this does not claim

Four proven does not mean the project survives its founder. Three of the eight tests need a second
person to exist, and the eighth is refuted on the repository's own evidence. The honest summary is
in the file: a reader can see which four things were exercised, which three were not, and why.

The nearest external practice is not a proof either. The CNCF graduation application asks for
"Project maintainers from at least 2 organizations that demonstrates survivability", and for a
contributor ladder that has produced a maintainer from a second organisation; this repository would
fail that bar today, which is why the eighth test is refuted rather than argued. The Linux
Foundation's succession work and Apache's meritocratic model both describe roles and handovers;
neither ships a command that fails when the handover has not happened. OpenSSF Scorecard's
*Maintained* check scores commit activity, which a single busy person satisfies perfectly. TUF
specifies key rotation, and this repository's revocation table is still unsigned and single-signer —
a gap named in `docs/key-revocation.md` and not closed here.

What is new in this round is narrower and checkable: the eight sentences are answered one by one, a
`REFUTED` is allowed to stand, and the acceptance table cannot read all green while the register
says one person is the only way this runs.

    python exit/v21.py --check     # 8 tests, 0 contradictions
    python exit/v21.py --selftest  # 9 fixtures, including the table that says proven eight times
    python exit/exit_test.py       # 4 measured, 3 refused, and why