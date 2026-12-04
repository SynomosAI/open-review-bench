# Why we print no scores

There is a leaderboard for memory systems now, and every number on it was produced by the party that also made the system.

Mem0 reports 92.5 on LoCoMo, against a hosted platform with top-200 retrieval and a model grading the answers. Zep reports 75.14 on the same set. Letta reports 74.0. Three numbers, three harnesses, three graders, and a set whose questions have been publicly argued over since it was published. A reader who compares those three numbers is comparing the way each vendor chose to measure itself.

That is not an accusation of dishonesty. It is a statement about what a number can carry. A benchmark score published by the system's author is a marketing document with a decimal point, and the same criticism we aim at other people's verification claims lands on it.

A 2026 preprint makes the point sharper: on the same benchmarks, naive retrieval over the raw log beat the designed memory frameworks in six of seven configurations. If the floor is a plain read of the whole history, then most of the ranking is measuring the annotation, not the memory.

## What we do instead

We do not say "we are better than X". We print, per item, whether a specific claim holds against a specific pinned artifact, and we show the artifact. The output is a count of items and a list of the ones that failed, reproducible by a stranger with the shipped reader. Nobody has to trust our harness: `probe.py --selftest` regenerates its own checks from the card table, and a rerun on another machine either produces the same bytes or it does not.

| Question | What a score answers | What we answer |
|---|---|---|
| Is this system good? | a number, from the author | nothing; we do not have that question |
| Does a claim hold here? | nothing | yes or no, against this artifact, with the bytes shown |
| Can I check it myself? | no | yes, the reader is shipped and the inputs are pinned |

## The cost of this position

We will lose any comparison that is settled by a table with numbers in it, and we will be asked for one at every review. The answer is the same each time: show us the harness you want run, and we will run the reader on it and publish per-item results with the failures listed. A count with failures named can be argued with. A score cannot.

If we ever publish a number, it will be a count of items with a printed denominator, produced by `acceptance.py` on a commit that anyone can check out, and it will say what the denominator excludes.
