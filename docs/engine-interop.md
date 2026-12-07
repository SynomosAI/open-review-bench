# Two engines, one shape, no agreement

v2.2 says ORB may propose rules but may not monopolise evaluation, and section four asks for a shared
report format with third-party engines able to plug in. Before this round the repository had no such
format. It had a conformance table mapping *our* behaviour to upstream specs, which is the opposite
direction: us reading them, not them reading us.

Two files close that, and one station holds the line between them.

## The contract

`interop/engine_format.json` — version 1.3.0 — names nineteen required fields: `format_version`,
`format_uri`, `engine_id`, `engine_version`, `operator`, `rules_id`, `rules_digest`, `subject`,
`subject_digest`, `subject_canonical`, `subjects`, `result_fingerprint`, `invocation`, `verdict`,
`verdict_scale`, `evidence`, `limitations`, `produced_at`, `signature`.

Four of them carry the politics:

- **`operator`** is `self` when the author of ORB ran the engine. It exists so that a self run cannot
  later be counted as an outside one. The merge prints `outside_engines: 0` and that number is not
  a formality.
- **`verdict_scale`** is declared by the engine. There is no master vocabulary. `pass/fail`,
  `E0–E4`, `GAP` and `inconclusive` are all legal, and the file says explicitly that equal strings
  across engines are not evidence of equal meaning.
- **`limitations`** must be non-empty. A report that admits nothing is a claim about the engine.
- **`signature`** may be `null`, but then a limitation has to say `unsigned`. An unsigned report is
  still a report; it is just not attributable.

## What 1.1.0 adds, and what it does not

Version 1.0.0 could be read by a person and not attached by a machine: it had no resolvable
identifier, no execution record, and room for exactly one subject. Compared field by field against
SARIF 2.1.0, the in-toto Statement and SLSA Provenance, those were the three structural gaps, and
1.1.0 closes them:

- **`format_uri`** — an `https` url a consumer can fetch without asking us, in place of a version
  string that only means something inside this repository.
- **`invocation`** — `command`, `started_at`, `finished_at`, `exit_code`, `execution_successful`.
  A report that says only when it was written cannot be told apart from one written by a run that
  crashed afterwards. `exit_code` may be `null`, but then a limitation has to say why; this bench's
  own reports say so, because a process cannot observe its own exit status from the inside.
- **`subjects`** — a list of `{name, sha256}`, so one report can bind several artifacts. The first
  entry must equal `subject_digest`: the same fact is written twice, and a report where the two
  disagree is refused rather than resolved in favour of one of them.

None of this moves the outside count. A format that a machine can attach is still a format nobody
outside has attached anything to.

## What 1.2.0 adds, and what it does not

1.1.0 made the binding *stated*. 1.2.0 makes it *checkable*, in two places where the three reference
formats had run ahead of us.

**Several digests of one subject.** in-toto's `subject[].digest` is a map from algorithm to hex, and
SARIF's `artifactLocation.hashes` is a list of `{algorithm, value}` — both let one artifact be bound
by more than one function. Ours bound it by one, which is a single point of quiet failure. So
`subjects[].hashes` is now required, `sha256` must be in it, and each value is recomputed from the
bytes when the bytes are reachable. The disagreement rule is the point: where two algorithms describe
one file and one of them does not match, the report is **refused**. The set is never resolved toward
the stronger algorithm, because these are not opinions and there is nothing to weigh. An algorithm
this build cannot compute — `whirlpool`, say — is kept in the report and never counted as evidence:
a subject whose only digests are unknown travels as unverified, not as verified.

Two places where we are deliberately stricter than in-toto: `sha256` is required, and a report
carrying only one computable algorithm must say in `limitations` that a collision in it would go
undetected. in-toto requires neither. Being stricter is allowed; being silent about it is not.

**A fingerprint that is recomputed, not trusted.** SARIF §3.27.16 requires each fingerprint to be a
*stable identifier*: "the same for all results that are logically identical", and "resistant to
changes that do not affect the logical identity of the result, such as ... the line number". The
property names must be versioned hierarchical strings. Our `result_fingerprint` follows that shape —
key `orb/verdict/v1`, value lowercase sha256 — and, unlike SARIF's, its preimage is written into the
contract rather than left to the producer: the bytes of `orb/result-fingerprint/v1` then a newline,
then `subject_digest=`, `rules_digest=`, `verdict=`, `verdict_scale=` joined by newlines in sorted
field order. A reader recomputes it; a value that does not reproduce is refused.

The difference from SARIF is worth naming rather than glossing. SARIF's fingerprint identifies *a
finding*; ours identifies *a claim*. `verdict` is inside our preimage, so two equal fingerprints
must carry equal verdicts — that is what lets `merge.py` refuse a pair that claims one fingerprint
while carrying two verdicts. It also means our fingerprint cannot be used to match the same defect
seen by two different tools with different rule ids, and we do not pretend otherwise: the merge
groups by subject digest and never by fingerprint.

What 1.2.0 does **not** add: `partialFingerprints`, per-result fingerprints (this harness reports one
verdict per run, not a list of results), or any notion that two engines agreeing on a fingerprint
agree on a meaning. There is still no master verdict vocabulary, and the new fields do not create one.

## What 1.3.0 adds: the subject an explanation is pinned to

`subject_digest` digests the subject's **bytes**, and the bytes of an acceptance run carry the second
it ran. So every re-render produced a new subject, every re-render therefore produced a stale
explanation, and the machinery answered by moving the old one onto the new key — an explanation that
renewed itself without ever being re-read. That is the one thing a record of a disagreement must not
do: the sentence stays, the thing it explains is quietly replaced, and the reader cannot tell.

1.3.0 adds `subject_canonical`: a digest over **what the run decided**, with what the run cannot be
held to left out. The preimage is written into the contract — canonical JSON of `schema`,
`binding.tested_commit_sha`, `stations` as `[id, status]` in order, and `status_counts`. Excluded on
purpose: `at`, `binding.run_id`, `binding.started_at`, `binding.python`, `binding.platform` (when and
where a reader looked) and `binding.tree_dirty` (a fact about the working copy, not about the finding).
Station `detail` is excluded too: the canonical covers verdicts, not prose.

Three consequences, all of them intended:

- **Two runs of one commit that reach the same verdicts are one subject**, wherever and whenever they
  ran. That is the comparison "two machines agree" is trying to make; the clock was never part of it.
- **A report whose station decides differently is a different subject**, so the explanation goes
  stale, is refused, and has to be rewritten by a person. The entry keyed this way sits still until
  something actually changes, and then it is stale on purpose.
- **The value is recomputed, not believed.** `interop/engine.py` loads the subject named in
  `subjects[0]`, recomputes the canonical digest from its stations, and refuses a report that does
  not reproduce. A canonical digest nobody can recompute would be a timestamp with better manners.

`merge.py` groups by `subject_canonical` (falling back to `subject_digest` for a report written before
1.3.0, and saying which it used). The one published entry in `interop/divergence.json` was moved onto
the canonical key **by hand**, not by `--emit`, and it says so in `key_note` with the key it came from
in `moved_by_hand_from`; it no longer carries `replaces`, so the tooling will not move it again — a
tool move and a person's correction are different acts and are now recorded as different acts.

## The station that was not in the workflow

Until this round, `interop/engine.py` and `interop/merge.py` were published, documented, and **not
run by any workflow step**. When the acceptance run changed, `divergence.json` went on pointing at a
digest that no report was about any more, and `merge.py --check` refused — correctly, quietly, and
unnoticed. Two changes came out of that: the reasons file is now keyed to the subject it explains and
a stale entry is itself refused (`an explanation is pinned to a subject no report here is about`),
and the four commands below run in `selftest.yml` on every push.

## Two engines that disagree without either being wrong

`interop/engine.py` emits two reports over the same bytes — the acceptance run:

| engine | question it asks | verdict on this run |
|---|---|---|
| `foreign-minimal` | did any station fail | `pass` |
| `orb-adapter` | what does the run summarise as under `uc30-record/1.1` | `FAIL` |

Same subject digest, two vocabularies, and on this run they reach the same conclusion in different
words: `pass` from the engine that asks whether any station failed, `PASS` from the engine that reads
the signed report's summary. A round earlier the same pair read `pass` against `FAIL`. Neither reading
is declared correct, and the two words are not declared equivalent either: `interop/merge.py` groups
by subject, keeps both rows, counts two spellings as two verdicts, and refuses to merge until the
difference is written down by hand in `interop/divergence.json` — twelve words of reason minimum, both
rule ids, a command a reader can run, and where each rule set comes from. The entry now on disk says
both things: what this run shows, and what the previous run showed, so the next difference is compared
against a written account rather than against a memory.

That is deliberate friction. A merge tool that silently picks one, or averages two verdicts into a
third, is the mechanism by which a project becomes the only correct answer without ever saying so.

## What the merge refuses

1. A report that does not answer to the format **is listed with its missing fields and still counted**.
   Dropping it would be a quiet correction.
2. Two verdicts under one subject with no written reason, a reason shorter than twelve words, one rule
   id instead of two, no command, or no provenance.
3. Any text containing *consensus*, *authoritative*, *the correct verdict* or *single source of truth*.
   Those words turn a group of reports into a decision.
4. An engine that appeared in the previous merge and is absent from this one. Removing a result is a
   way of deciding it.
5. The same named artifact, the same algorithm, two values. Someone digested different bytes, so the
   two reports are refused rather than reconciled — a digest is not an opinion.
6. Two reports claiming one `result_fingerprint` while carrying different verdicts. The verdict is in
   the preimage, so at most one of them holds the facts it claims.
7. A `result_fingerprint` value that does not reproduce from the four facts it covers, or a subject
   whose several digests disagree with the bytes on disk.

## The six v2.2 acceptance targets, honestly

| target | state |
|---|---|
| one non-maintainer has run ORB independently | **0**. Nobody outside this account has run it. |
| one third-party verifier verifies an ORB report | **0** outside. The second implementation lives here, is written here, and says so. |
| one outside engine plugs into the shared format | **0**. Two engines exist and both carry `operator: self`. |
| one outside team files and reproduces a counterexample | **0**. `interop/filed.jsonl` is still empty. |
| one rule dispute has a full handling record | **0** disputes. The mechanism (divergence record + lifecycle) exists, unused. |
| one governance rule change has a public version record | **1**, and it is ours: `governance/rule_changes.json`. |

None of these are marked done. The format is the part that can be built without a second party, and
building it does not move a single row of that table from 0 to 1. That is the whole difference between
"ready for outside engines" and "has outside engines".

## What the nearest practice does

SPDX and CycloneDX share a *format* and are careful never to claim that a shared SBOM implies a shared
risk judgement; the discipline is in the spec and the ecosystem still argues about scores.
OpenSSF Scorecard is the counter-example worth naming: one aggregate number with published weights,
which projects display as if the number settled the question — exactly the shape v2.2 forbids.
Evaluation harnesses (HELM, Inspect, lm-evaluation-harness) each publish their own result formats and
cross-framework comparison is largely manual. NIST AI RMF's MEASURE function asks for documented
measurement without producing an artifact that can fail.

What is narrower here and checkable: an eighteen-field contract, several digests of one subject that
are recomputed rather than believed, one fingerprint whose preimage is printed in the contract, two
engines kept side by side on the same bytes without either being deleted, and a merge that fails if
the difference between them is not explained.

    python interop/engine.py --emit && python interop/merge.py --check
    python interop/engine.py --selftest   # 30 reports broken on purpose, every one refused
    python interop/merge.py --selftest    # 11 shortcuts refused
    python interop/merge.py --emit        # write merged.json, merged.md and one history line

An explanation is pinned to the digest of the subject it explains, and that digest is taken over the
acceptance run, which carries the minute it started. So every regeneration moves the digest, and an
entry keyed to yesterday's bytes is a correction nobody reads. `--check` keeps refusing that, on
purpose. `--emit` is allowed to move an entry **it wrote itself** — one that already names what it
replaced — onto the current bytes and to record the move; an entry a person wrote, with no
`replaces`, is never moved and stays red until a person looks again. Two failure modes are thereby
kept apart: the tool drifting off its own subject, which it can repair, and a human's correction
attached to bytes that are gone, which only a human can re-read.

`--check` renders into a temporary directory and touches nothing in the repository, including the
history file; only `--emit`, run on purpose, writes the two documents and appends the history line.
This was not true in the first draft of this round, and the CI job that compares the tree before and
after the checks caught it: the check was quietly rewriting the very files it reported on. Station 46
now hashes `merged.json`, `merged.md` and the history before and after the merge and fails if any byte
moved.