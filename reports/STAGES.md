# Where the report stands

Three marks, in order: `draft`, `verified`, `reviewed`. Each names different work and a different person, and a report may not skip one. The log behind this page is `reports/stage_steps.jsonl`, appended and never edited.

| at | commit | from | to | by | why |
|---|---|---|---|---|---|
| 2026-12-08T05:51:19+0800 | `bad34439515a` | draft | verified | maintainer | the checker recomputed the four binding fields, the manifest hashed the list of files this run stood on, and the signatu |
| 2026-12-08T07:11:08+0800 | `bc0f5a679aef` | verified | verified | maintainer | the workflow wrote the report for bc0f5a67, the checker recomputed the four binding fields from the tree, the manifest h |
| 2026-12-08T08:50:11+0800 | `0435e144b290` | verified | verified | maintainer | the report was regenerated over the green 54-station run that now carries the claim ledger and its two pages; the bindin |
| 2026-12-08T08:51:15+0800 | `0435e144b290` | verified | verified | maintainer | the manifest was written after the report rather than before it, so the previous step could not point at it; this step i |
| 2026-12-08T09:07:46+0800 | `7cd33e5eb981` | verified | verified | maintainer | the workflow wrote this report for 7cd33e5; the checker recomputed the binding fields from the tree, the manifest names  |
| 2026-12-08T09:37:14+0800 | `99833889a1bf` | verified | verified | maintainer | 55 of 55 stations pass on this tree, including the deletion boundary; the report is the one this run wrote, the manifest |
| 2026-12-08T09:43:20+0800 | `c968fe94397b` | verified | verified | maintainer | 55 of 55 pass after the merge; the report is the one this run wrote, the manifest names its commit, the signature verifi |
| 2026-12-08T09:54:48+0800 | `a3f79c2988a5` | verified | verified | maintainer | 55 of 55 pass; the deletion checker's dates are parsed after the lessons scan caught them; one operator ran both instrum |
| 2026-12-08T10:06:39+0800 | `c4f36f6c7ccf` | verified | verified | maintainer | 55 of 55 pass and the requirement governing the deletion checker is bound to the committed bytes; one operator ran both  |
| 2026-12-08T10:16:34+0800 | `873f36c3d669` | verified | verified | maintainer | the workflow wrote this report for 873f36c and 55 of 55 passed; the checker recomputed the binding fields, the manifest  |
| 2026-12-08T10:49:33+0800 | `7df0e6fa2d27` | verified | verified | the maintainer | the retention station joined the battery and the report was rebuilt and republished; seven steps are recorded against th |
| 2026-12-08T12:07:57+0800 | `f13d286f1e64` | verified | verified | the maintainer | the retention station joined the battery and the report was rebuilt, republished and re-bound in the tree this round reb |
| 2026-12-08T12:08:12+0800 | `f13d286f1e64` | verified | verified | the maintainer | the manifest was re-rendered after the ip freeze, so the verified step names the bytes it now stands on |
| 2026-12-08T12:28:01+0800 | `0f5e951e6f9a` | verified | verified | the maintainer | the retention station joined the battery and the report was rebuilt, republished and re-bound in the tree this round reb |
| 2026-12-08T12:48:04+0800 | `a422caa22867` | verified | verified | the maintainer | the battery grew the retention station and the report was rebuilt, republished and signed over the tree this round |
| 2026-12-08T13:01:48+0800 | `9a666ac29521` | verified | verified | the maintainer | the battery grew the retention station and the report was rebuilt, republished and signed over the tree this round rebas |
| 2026-12-08T13:11:16+0800 | `14e9d9d7c4fb` | verified | verified | the maintainer | the battery grew the retention station and the report was rebuilt, republished and signed over the tree this round rebas |
| 2026-12-08T13:20:49+0800 | `43a1fb41bf1a` | verified | verified | the maintainer | the battery grew the retention station and the report was rebuilt, republished and signed over the tree this round rebas |
| 2026-12-08T13:25:01+0800 | `6baa564c6abc` | verified | verified | the maintainer | the battery grew the retention station and the report was rebuilt, republished and signed over the tree this round rebas |
| 2026-12-08T15:09:11+0800 | `08191ef92d72` | verified | verified | the maintainer | the tree keeps the report the workflow wrote at 08191ef, and the manifest is re-stated over those bytes |
| 2026-12-08T15:13:11+0800 | `08191ef92d72` | verified | verified | the maintainer | the tree keeps the report the workflow wrote at 08191ef, and the manifest is re-stated over those bytes |

Now: **verified** on `08191ef92d72`.

## What the next mark would cost

`reviewed` needs a person with a name: someone who read the report and the evidence beside it and said which parts they read. An agent cannot write this line for its own report, and the checker refuses the line if it tries.

## The honest limit

A `reviewed` line is a claim with a name on it, not proof of reading. What the mark does is make the claim cost something traceable: a person, a date, and the list of what they said they read.
