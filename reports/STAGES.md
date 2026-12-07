# Where the report stands

Three marks, in order: `draft`, `verified`, `reviewed`. Each names different work and a different person, and a report may not skip one. The log behind this page is `reports/stage_steps.jsonl`, appended and never edited.

| at | commit | from | to | by | why |
|---|---|---|---|---|---|
| 2026-12-08T05:51:19+0800 | `bad34439515a` | draft | verified | maintainer | the checker recomputed the four binding fields, the manifest hashed the list of files this run stood on, and the signatu |
| 2026-12-08T07:11:08+0800 | `bc0f5a679aef` | verified | verified | maintainer | the workflow wrote the report for bc0f5a67, the checker recomputed the four binding fields from the tree, the manifest h |

Now: **verified** on `bc0f5a679aef`.

## What the next mark would cost

`reviewed` needs a person with a name: someone who read the report and the evidence beside it and said which parts they read. An agent cannot write this line for its own report, and the checker refuses the line if it tries.

## The honest limit

A `reviewed` line is a claim with a name on it, not proof of reading. What the mark does is make the claim cost something traceable: a person, a date, and the list of what they said they read.
