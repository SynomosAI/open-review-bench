# Known limitations

Rendered from `trust/registry.json` on 2026-12-07. Each line names who can close it: **self** means this
repository can, **outside** means it needs a person who is not the maintainer, **approval** means it
needs a governance decision first. A limitation that closes is deleted from the registry, and the
history of that decision belongs in the commit, not in this table.

| id | limitation | who can close it |
|---|---|---|
| LIM-01 | No one outside this repository has reproduced the battery as a whole, so every statement here is E2 at best and none of them is a review. | outside |
| LIM-02 | There is no second implementation of the checkers, so agreement between implementations has not been shown. | self |
| LIM-03 | One station reads five pinned texts that are not in a checkout, so on a clean clone it is skipped rather than run. | outside |
| LIM-04 | Two environments are recorded, Windows and Linux on x86_64; macOS, ARM and older interpreters have never been run. | self |
| LIM-05 | No calibration dataset and no known-answer sample set exist, so whether a threshold is the right threshold is untested. | self |
| LIM-06 | There is no hidden test set, so a submission can be tuned against every input the bench has. | self |
| LIM-07 | Conflicting evidence is routed to a person, and there is no network of people who have agreed to receive it. | outside |
| LIM-08 | Every review on record was done by the maintainer, so no claim has been read by a second person. | outside |
| LIM-09 | The checkpoint chain has one link, and a chain of one proves nothing about continuity. | self |
| LIM-10 | No public benchmark dataset exists, so nothing here can be compared across organisations yet. | self |
| LIM-11 | The rule register starts at 1.1.0: earlier versions of the checker were not kept, so their digests cannot be checked and the history before this row rests on our word. | self |
| LIM-12 | The Python dependency is pinned to a version, not to a digest: pip's hash mode requires every wheel for every platform to be listed, and this machine can only verify the two platforms it runs on. | self |
| LIM-13 | Three of the eight exit tests cannot be settled without a second person, so they read NOT_TESTABLE rather than PROVEN; the eighth is REFUTED, because the founder holds the signing key, the only token and the only push access. | self |
| LIM-14 | All six v2.2 acceptance targets that need another party stand at zero: no outside engine, no outside verifier, no outside counterexample, no rule dispute, no second maintainer has run this. The format exists and the count says so. | self |
| LIM-15 | Seven of the ten v2.3 quality items are UNKNOWN on purpose: no labelled population, no repeated sampling, no ground-truth bad cases, no recorded cost, no aggregated fixture count, no outside reproduction. The B report prints UNKNOWN where a number would be invented. | self |
| LIM-16 | All ten v2.4 scenarios were walked by the operator who wrote the machine. The five powers have one holder, no authorisation service exists, L4 is declared but never exercised, and separation.separated is false in the declaration itself. | self |
| LIM-17 | There are no external users, no independent contributors, no third-party implementations, no repeated use and no research output with a doi or an external anchor. The survival assessment therefore prints one yes of eight and the verdict 'partly demonstrated, not sustainable'. This module makes the zero visible and refuses fakes; it does not produce a user. | self |
| LIM-18 | Each peer advantage is bound to a station of this bench, not to a head-to-head run of their tool and ours. No competitor was installed, and nothing here shows that our station would fail their case or that theirs would pass ours; the claim is only that we run a check they do not. Comparing the table with the previous commit needs a checkout, so an archive unpacked from a zip cannot run that part. | self |
| LIM-19 | One person owns every module, so the owner field reads the same on all 71 entries and passes the stage rules for a reason that has nothing to do with the module; and `since` is the day the record was written, not the day the module began, because the repository has no record of that. | self |
| LIM-20 | The binding block is written by the same process that ran the battery, so anyone with write access can edit the report and the block together: it shows diligence, not honesty. What resists that is the report signature and the publish parity check, not this block. And no outside reader has yet checked a binding end to end; every one of these reports was produced by one operator on one machine. | self |
| LIM-21 | A released archive has no .git, so a reader who unpacks the zip cannot ask which commit holds the tree. There the binding is judged against the report beside it: a copy that names another commit or the wrong dirtiness is refused, but two files can be wrong together. Confirming the commit independently needs a checkout or a signature verified against a published fingerprint, and the archive carries only the second. | self |

Two of these are the reason every capability above is capped at E2: no repository-level
reproduction exists, and no second person has reviewed anything. Those are not project
modesty; they are the two facts that would have to change first.
