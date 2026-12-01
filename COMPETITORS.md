# Competitors: who else answers without a human, and how far they go

**[English](https://github.com/SynomosAI/open-review-bench/blob/main/COMPETITORS.md)** · **[中文](https://github.com/SynomosAI/open-review-bench/blob/main/COMPETITORS.zh-CN.md)** &nbsp;|&nbsp; [Open this page machine-translated into your language ↗](https://github-com.translate.goog/SynomosAI/open-review-bench/blob/main/COMPETITORS.md?_x_tr_sl=en&_x_tr_tl=zh-CN&_x_tr_hl=zh-CN)



We looked only at things we can point a link at, and only at the question this bench actually asks: **can a stranger say one sentence and get a computable answer, with nobody from the team online?** Not "does the product have more features".

---

## English

### What exists, by lane

| Lane | Examples | What they answer automatically | Where they stop |
|---|---|---|---|
| Agentic issue triage on GitHub | GitHub Next `gh-aw` issue-triage workflow ([blog](https://github.github.io/gh-aw/blog/2026-01-13-meet-the-workflows/)) | labels an issue and comments why, using a model inside Actions | the answer is a *label*; nothing is recorded as evidence, and correctness depends on the model that day |
| Duplicate / intake bots | GitHub Models dedup pattern ([GitHub Blog](https://github.blog/open-source/maintainers/how-github-models-can-help-open-source-maintainers-focus-on-what-matters/)) | "this looks like #1234" | same: advisory, model-dependent |
| Repo-level triage skills | two public `triage` SKILL.md files we read ([1](http://raw.githubusercontent.com/ecology9191/skills/HEAD/skills/engineering/triage/SKILL.md), [2](http://raw.githubusercontent.com/FlorianBruniaux/claude-code-ultimate-guide/main/examples/skills/issue-triage/SKILL.md)) | a state machine of roles; the second computes Jaccard similarity (≥0.60 → duplicate) with **no model at all** | it still ends in a human action list, and it deliberately refuses to auto-close |
| AI PR reviewers | CodeRabbit (13M PRs, 2M repos), Greptile, Qodo, PR-Agent ([comparison](https://awesomeagents.ai/tools/best-ai-code-review-tools-2026/), [sizes/limits](https://aicodereview.cc/blog/ai-code-review-large-codebase/)) | a review comment with severity and one-click fixes | all of them are **advisory**; independent benchmarks disagree with vendor benchmarks; no signed artefact, no custody |
| Multi-agent issue "scrum" | community write-ups ([test report](https://partnerinai.com/blogs/open-source-ai-scrum-team-github-issues-review)) | drafting, summarising, flagging | the honest conclusion in that test: closures and prioritisation must stay human; noisy agents get abandoned |

### The three things almost nobody does

1. **Answer without a model.** The one public case we found that matches ours is the Jaccard duplicate detector — and it only says "similar". Our `probe.py` answers *which of 19 named gaps you landed on, and who can close it*, from a stop-word table and field weights, with a self-test that fails if it ever claims a verdict.
2. **Say what it cannot decide.** Every bot above stops at "here is an observation". None of them ships a sentence like "we cannot judge this; a domain expert can" — because that costs them usefulness. We ship it as the default answer for unknown input.
3. **Keep the rounds separate.** Triage bots mix "machine spoke" and "maintainer decided" in one thread, in the same voice. We split them into R0–R3 (`ROUNDS.md`), where only R2 can produce an approval and only R3 can call anything verified.

### Where they are ahead of us — plainly

| Their advantage | Our state | Honest note |
|---|---|---|
| Semantic matching (models read intent) | string + alias matching only | we lose on wild phrasing; we gain determinism, no key, no cost. A model fallback is *possible*, but it would have to be labelled a guess, not a reading |
| Volume of users and bug corpus | 0 external reads in 14 days | they have 13M PRs of feedback; we have 3 test issues |
| Cross-issue memory and dedup | none — we match gap cards and subjects only | the Jaccard idea is worth copying; it is pure set algebra and costs nothing |
| Auto-fix / one-click suggestion | none | out of scope: we do not fix, we record |
| Multi-language, multi-platform | GitHub only | acceptable for now; GitLab would be a second workflow, not a rewrite |

### What we take from them (and did not copy)

- **Take:** the `concurrency: <workflow>-<issue>` guard (GitHub's own dedup example uses exactly this) — we already had it fail once without it, and now it is in `triage.yml`.
- **Take:** deterministic similarity as a *first* pass (their Jaccard threshold 0.60) — candidate, not yet built.
- **Do not take:** posting a bot comment on every state change (their agents relabel freely; our reply is once per issue, by design).
- **Do not take:** letting a model phrase the answer. The moment a model writes "your finding is valid", the bench has published a verdict nobody signed.
- **Do not take:** auto-close. All four reviewer products and both triage skills keep closure human; we agree, and we went further — our machine cannot close anything, it has no such call.

### The claim we will not make

We will not write "better than CodeRabbit", "first deterministic review bench", or "the only one that separates rounds". None of that is checkable, and the moment one number is wrong the whole bench reads as marketing. What is checkable today: three runs, one reply each, two rounds' worth of CI green, and a self-test that refuses a verdict.

---
