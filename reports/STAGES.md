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
| 2026-12-08T15:53:32+0800 | `08191ef92d72` | verified | verified | seat:maintainer-0900 | the local layer landed and the battery is green at 57 stations |
| 2026-12-08T16:24:49+0800 | `feb31983b4dc` | verified | verified | seat:maintainer-0900 | CI run 48018927857 on feb3198 is green at 57 stations |
| 2026-12-08T16:25:34+0800 | `feb31983b4dc` | verified | verified | seat:maintainer-0900 | the manifest now names the run this report quotes |
| 2026-12-08T16:45:39+0800 | `feb31983b4dc` | verified | verified | seat:maintainer-0900 | the redaction layer landed and the battery is green at 58 stations |
| 2026-12-08T16:52:03+0800 | `e46d2d11094e` | verified | verified | seat:maintainer-0900 | CI run 48023346288 on e46d2d1 is green at 58 stations |
| 2026-12-08T16:52:04+0800 | `e46d2d11094e` | verified | verified | seat:maintainer-0900 | the manifest now names the run this report quotes |
| 2026-12-08T17:10:21+0800 | `e46d2d11094e` | verified | verified | Steven Zhao | 59 of 59 stations pass on this commit |
| 2026-12-08T17:50:42+0800 | `f1ccbaf9a02c` | verified | verified | Steven Zhao | 60 of 60 stations pass on this commit |
| 2026-12-08T18:12:47+0800 | `a855ab364ee9` | verified | verified | Steven Zhao | 61 of 61 stations pass on this commit |
| 2026-12-08T19:08:55+0800 | `82641f1c46a6` | verified | verified | Steven Zhao | round 13 chain run on the working tree, station 62 included |
| 2026-12-08T19:36:44+0800 | `cf06017628e3` | verified | verified | Steven Zhao | the CI run on cf06017 passed every station; the report in the tree is the one that run wrote |
| 2026-12-08T21:03:51+0800 | `cf06017628e3` | verified | verified | Steven Zhao | round 14 chain run on the working tree, station 63 included |
| 2026-12-08T21:36:46+0800 | `e3efdac3178f` | verified | verified | Steven Zhao | the CI run on e3efdac passed every station; the report in the tree is the one that run wrote |
| 2026-12-08T21:57:30+0800 | `e3efdac3178f` | verified | verified | Steven Zhao | round 15 chain re-run, station 64 passing |
| 2026-12-08T21:58:13+0800 | `e3efdac3178f` | verified | verified | Steven Zhao | round 15 chain re-run, station 64 passing |
| 2026-12-08T22:10:29+0800 | `e3efdac3178f` | verified | verified | Steven Zhao | round 15 manifest re-rendered after the diagnosis gap closed |
| 2026-12-08T22:12:59+0800 | `beebc6b28a3f` | verified | verified | Steven Zhao | round 15 chain re-run, station 64 passing |
| 2026-12-08T22:13:12+0800 | `beebc6b28a3f` | verified | verified | Steven Zhao | round 15 chain re-run, station 64 passing |
| 2026-12-08T22:45:06+0800 | `beebc6b28a3f` | verified | verified | Steven Zhao | round 16 chain re-run, station 65 passing |
| 2026-12-08T22:51:26+0800 | `b724f9a48ac6` | verified | verified | Steven Zhao | round 16 chain re-run, station 65 passing |
| 2026-12-08T23:12:43+0800 | `b724f9a48ac6` | verified | verified | Steven Zhao | round 17 chain re-run, station 66 passing |
| 2026-12-08T23:34:21+0800 | `b724f9a48ac6` | verified | verified | Steven Zhao | round 17 chain re-run, station 66 passing |
| 2026-12-08T23:44:57+0800 | `5f8e612cdd39` | verified | verified | Steven Zhao | round 17 chain re-run, station 66 passing |
| 2026-12-09T00:05:30+0800 | `5f8e612cdd39` | verified | verified | Steven Zhao | round 17 chain re-run, station 66 passing |
| 2026-12-09T00:22:35+0800 | `9e8e53ebc1f4` | verified | verified | Steven Zhao | round 17 chain re-run, station 66 passing |
| 2026-12-09T00:40:43+0800 | `9e8e53ebc1f4` | verified | verified | Steven Zhao | round 19 chain re-run, station 68 passing |
| 2026-12-09T01:29:28+0800 | `ca7af072e5cd` | verified | verified | Steven Zhao | round 19 chain re-run, station 68 passing |
| 2026-12-09T01:30:03+0800 | `ca7af072e5cd` | verified | verified | Steven Zhao | round 19 chain re-run, station 68 passing |

Now: **verified** on `ca7af072e5cd`.

## What the next mark would cost

`reviewed` needs a person with a name: someone who read the report and the evidence beside it and said which parts they read. An agent cannot write this line for its own report, and the checker refuses the line if it tries.

## The honest limit

A `reviewed` line is a claim with a name on it, not proof of reading. What the mark does is make the claim cost something traceable: a person, a date, and the list of what they said they read.
