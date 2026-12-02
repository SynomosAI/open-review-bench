# Competitors: who else answers without a human, and how far they go

A field note, written 2026-12-01. English first, Chinese after. 英文在前，中文在后。

We looked only at things we can point a link at, and only at the question this bench actually asks: **can a stranger say one sentence and get a computable answer, with nobody from the team online?** Not "does the product have more features".

---

## English

### What exists, by lane

| Lane | Examples | What they answer automatically | Where they stop |
|---|---|---|---|
| Agentic issue triage on GitHub | GitHub Next `gh-aw` issue-triage workflow ([blog](https://github.github.io/gh-aw/blog/2026-01-13-meet-the-workflows/)) | labels an issue and comments why, using a model inside Actions | the answer is a *label*; nothing is recorded as evidence, and correctness depends on the model that day |
| Duplicate / intake bots | GitHub Models dedup pattern ([GitHub Blog](https://github.blog/open-source/maintainers/how-github-models-can-help-open-source-maintainers-focus-on-what-matters/)) | "this looks like #1234" | same: advisory, model-dependent |
| Repo-level triage skills | two public `triage` SKILL.md files we read ([1](https://raw.githubusercontent.com/ecology9191/skills/HEAD/skills/engineering/triage/SKILL.md), [2](https://raw.githubusercontent.com/FlorianBruniaux/claude-code-ultimate-guide/main/examples/skills/issue-triage/SKILL.md)) | a state machine of roles; the second computes Jaccard similarity (≥0.60 → duplicate) with **no model at all** | it still ends in a human action list, and it deliberately refuses to auto-close |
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

## 中文

### 分赛道看现存的东西

| 赛道 | 例子 | 它能自动答什么 | 它停在哪 |
|---|---|---|---|
| GitHub 上的智能体式 issue 分诊 | GitHub Next `gh-aw` 的 issue-triage 工作流 | 打标签并说明为什么，靠 Actions 里的模型 | 答案是**标签**；不形成证据，对错取决于当天那个模型 |
| 重复检测 / 受理机器人 | GitHub Models 的去重示例 | "这条像 #1234" | 同样是建议性的、依赖模型 |
| 仓库级分诊技能 | 我们读到的两份公开 `triage` SKILL.md | 一套角色状态机；第二份用 Jaccard 相似度（≥0.60 判重）**完全不用模型** | 最终仍落到人的动作清单，且明确不自动关闭 |
| AI PR 评审 | CodeRabbit（1300 万 PR、200 万仓）、Greptile、Qodo、PR-Agent | 带严重级别的评审意见与一键修复 | 全是**建议性**；独立基准与厂商基准互相打架；没有可签名产物、没有托管链 |
| 多智能体 issue"站会" | 社区的实测报告 | 起草、汇总、标阻塞 | 那份实测自己的结论：关闭与优先级必须留在人手上；吵的 agent 会被弃用 |

### 别人几乎不做的三件事

1. **不用模型也能答。** 我们找到的公开案例里，唯一同类是那个 Jaccard 判重——而它只会说"相似"。我们的 `probe.py` 答的是**你落在 19 张具名缺口卡的哪一张、谁能关门**，靠停用词表与字段权重，且自测里有一条：一旦它声称结论就判失败。
2. **明说判不了什么。** 上面每一个机器人都停在"这是一个观察"。没有一个会出厂自带"我们判不了这个，某域专家能"——因为那会削弱它显得有用。我们把它设成未知输入的默认回答。
3. **把轮次分开。** 分诊机器人把"机器说了"和"维护者决定了"混在同一条串、同一个口吻里。我们拆成 R0–R3（见 `ROUNDS.md`）：只有 R2 能产生批准，只有 R3 能称"已验证"。

### 它们比我们强的地方（照实写）

| 它们的优势 | 我们的现状 | 老实话 |
|---|---|---|
| 语义匹配（模型读懂意图） | 只有字符串与别名匹配 | 换一种说法我们可能接不住；换来的是确定性、无密钥、无成本。加模型回退**可以**，但必须标明是猜测，不是读数 |
| 用户量与缺陷语料 | 14 天 0 次外部阅读 | 它们有 1300 万 PR 的反馈；我们只有 3 条测试 issue |
| 跨 issue 记忆与判重 | 没有——只比对缺口卡与 subject | Jaccard 那套值得抄：纯集合运算，不花成本 |
| 自动修复 / 一键建议 | 没有 | 不在范围内：我们不改，我们记 |
| 多语言、多平台 | 只有 GitHub | 现阶段可接受；上 GitLab 是加一条工作流，不是重写 |

### 学到手的（与没抄的）

- **抄**：`concurrency: <workflow>-<issue>` 这个并发护栏（GitHub 自己的去重示例用的就是它）——我们曾经在没有它的时候真的回了两条，现在它写在 `triage.yml` 里。
- **抄（候选）**：确定性相似度做第一道筛（它们的阈值 0.60），尚未实现。
- **不抄**：每次状态变化都发一条机器人评论（它们的 agent 随便改标签；我们的回复是一个 issue 一条，这是设计）。
- **不抄**：让模型来措辞。模型一旦写出"你的发现成立"，这个台子就发布了没人签过的结论。
- **不抄**：自动关闭。四家评审产品与两份分诊技能都把关闭留给人；我们同意，而且更远一步——我们的机器**没有关闭这个调用**。

### 我们不会写的那句话

不写"比 CodeRabbit 更好"、"首个确定性评审台"、"唯一把轮次分开的"。这些都无法核验，一旦有一个数字错，整台就被读成营销。今天可核验的只有：三次实跑、每次一条回复、CI 两轮全绿、一份见到结论就判失败的自测。

---

## Stage by stage, against the best in each stage (2026-12-01)

The lane table above asks who answers without a person. This table asks a different question: **at each stage of the work, who is already better than us, and by what mechanism**. A tool that beats us at one stage is not a competitor overall — but pretending the stage does not exist is how a bench ends up looking naive to the first expert who opens it.

| Stage | Best in class | What they do that we do not | What we do instead | Honest gap |
|---|---|---|---|---|
| argument structure and visualisation | Adelard ASCE: GSN v3, CAE, modular GSN, change control across narrative / structure / evidence, a read-only viewer for reviewers | a navigable argument graph, reusable case patterns, impact analysis when a node changes | one sentence in, one named card or one `HUMAN` out | we have no argument graph at all; we chose a string matcher over a notation |
| evidence change tracking | ASCE: flags changes in the underlying evidential documents and lets you assess impact | per-evidence change detection inside the tool | two lock files (`cards-lock.json`, `ledger-lock.json`) plus per-file sha256 in `remote-pins.json` | ours is coarser: whole-file digests, no per-node impact |
| mapping to a standard's clauses | OpenCert (Eclipse, open source, ISO 26262 compliance module), NOR-STA (ISO/IEC 15026 TRUST-IT) | clause-level compliance checking against a standard model | 19 gap cards keyed to fields, not to clauses | no clause mapping; we deliberately do not interpret standards |
| open, no-install command line | gsn2x (open-source GSN CLI) | a GSN CLI that emits documents | plain Python, one dependency, no install step | no notation output — nothing to hand a diagram-oriented reviewer |
| item-level archive with provenance | OpenEval: one JSON schema per item, environment snapshots, 155k+ items, 10M responses | scale, and an item schema with contributor and provenance fields | 52 fixtures with `EXPECTED.json`, stable digest per run | two orders of magnitude smaller; our fixtures carry less provenance |
| ground truth validated by outsiders | ReviewBench: 219 PRs, outside senior engineers re-labelled every finding with 96.6% agreement, six metrics, public leaderboard | blind re-labelling by people who did not build the set, plus a ranking | a written `expected` column, and boundary pairs | **zero outsiders have touched our expected values.** This is the largest real gap we have. |
| resisting contamination | Vals: held-out twins, private test material, gap between named and hidden halves as the measurement | the score itself shows whether the test leaked | 8 boundary pairs (a sentence that must hit, a lookalike that must not) | same idea at miniature scale, four topics only |
| audited submission and peer review | MLPerf Endpoints: third-party auditing, peer review, no interpolated numbers | an audit trail attached to each submitted result | reproducibility commands printed in every reply | no submission or audit pipeline; a run is reproducible, not audited |
| scale and community | Kaggle: community-built evals, public notebooks, 53k models | volume, and the network effects that come with it | 19 cards, 52 fixtures, 15 acceptance stations | we have no community, and no plan to manufacture one |

### What we take from this, and what we refuse

Take, in our own idiom and this week:

1. **The twin rule.** Every card should ship with a negative-control sentence that must *not* land on it — Vals's held-out twin, at our scale. We have four pairs today; the target is one per card.
2. **Provenance on fixtures.** Each fixture gets an id, a source, and an expected value, so a stranger can tell what a number refers to. Partly done via `EXPECTED.json`.
3. **Per-file change tracking.** Extend the locks to the pinned theory texts, so a swapped `SPEC.md` is as loud as an edited card.

Refuse, and say why:

- **an argument-graph editor.** It would make us authors of arguments, which is the one thing a bench must not be.
- **clause-level compliance mapping.** It would put us in the position of reading a standard for you, which we cannot defend.
- **a leaderboard.** Ranking submissions is a verdict; we answer with shapes, and a shape is not a score.

### What this does not prove

- that we found the best tool in each stage — this is one afternoon of reading vendor pages and surveys, not a systematic review;
- that a stage we name is a stage that matters to the first outsider, who may care about none of them;
- that being behind on every stage except the reply shape is survivable — that is an open question, not a settled claim.


## Delegation chains, against the systems and drafts that got there first (2026-12-02)

We built invariants for an AI-to-AI delegation record this week: four on 2026-12-01, three more
(`expires_widens`, `budget_widens`, `depth_exceeded`) on 2026-12-02, plus an input dialect that reads a chain
written in AIP's field names. Reading the field honestly means saying, in the same document,
who already specifies this and how far past us they are. They are well past us.

How our seven invariants map onto each of these is stated with six labels and nothing softer: **Exact** (same rule, same object), **Partial** (they specify part of what we check, or we check part of what they specify), **Conceptual** (same idea, different object), **Unsupported** (nothing of ours maps onto it, or nothing of theirs onto us), **Conflict** (they permit what we report), **Unknown** (we have not read enough to say). A label is a reading, not a score, and Partial is the strongest honest label any of these six can carry today.

| work | what it already specifies | read | label |
|---|---|---|---|
| [`draft-prakash-aip`](https://datatracker.ietf.org/doc/draft-prakash-aip/) (v00, v01, v02) | a normative attenuation walk: at each hop, tools, budget, domains and time may only narrow; a wildcard may not appear under a specific parent value; a bound on depth; holder-bound proof of possession per invocation; names failures (`aip_scope_insufficient`) | 2026-12-02 | **Partial** |
| [`draft-niyikiza-oauth-attenuating-agent-tokens`](https://datatracker.ietf.org/doc/draft-niyikiza-oauth-attenuating-agent-tokens/) (AAT, v02) | a typed constraint vocabulary with a normative subsumption relation, so monotonicity is checkable structurally without calling a service; asymmetric proof of possession; chain-position claims | 2026-12-02 | **Partial** |
| [Eclipse Biscuit](https://doc.biscuitsec.org/) | an open-source token-based authorization system: decentralized verification with public keys; **offline attenuation**, where a narrower token can be made from each token; policy enforced with a logic language; implementations in Rust, Haskell, Go, Java, WebAssembly and C | 2026-12-02 | **Conceptual** |
| [Macaroons](https://research.google/pubs/macaroons-cookies-with-contextual-caveats-for-decentralized-authorization-in-the-cloud/) (Google, 2014) | credentials with nested chained MACs; any holder attenuates by appending a caveat; the service checks every caveat when it is used | 2026-12-02 | **Conceptual** |
| [OpenFGA](https://openfga.dev/) (CNCF) | relation-based, fine-grained authorization: a model written in a DSL plus relationship tuples; the system answers "may this subject do this action" at runtime | 2026-12-02 | **Unsupported** |
| [RFC 9396](https://www.rfc-editor.org/rfc/rfc9396) (OAuth RAR) | one request parameter, `authorization_details`, carrying fine-grained authorization data in OAuth messages | 2026-12-02 | **Conceptual** |

### Where they are ahead, without softening it

1. **Dimensionality.** AIP narrows across tools, budget, domains and time. Since 2026-12-02 we
   read tools and domains as two string sets (`tool:` / `domain:` prefixes) and time as calendar dates
   (so `2027-3-31` and `2027-03-31` are the same day), and we count hops against a declared depth. **Budget is now read, and it is the thinnest
   of the four**: one ceiling number inside one currency, so a per-tool budget, a percentage, or a
   hop pair in two currencies is counted as not comparable instead of guessed at. A wildcard is caught only when it is
   literally `*`; `all`, or "same domains as the parent", is not modelled.
2. **A decision procedure.** AAT defines a subsumption relation that is decidable by structure
   and says so normatively. Ours is set membership plus string comparison.
3. **Enforcement versus judgement — the widest gap in this table.** Biscuit, Macaroons and
   OpenFGA *enforce*: they decide, at runtime, whether an action is allowed, and they can refuse
   it. We never decide anything about an action. We read a document, name a missing field, and
   stop. Everything else on this page is a smaller gap than that one.
4. **Cryptographic binding.** Biscuit and AAT bind hops to keys and to a holder. Our records carry
   labels; nothing is signed, which `ats/pics.md` declares rather than implies otherwise.
5. **Error vocabulary.** AIP already emits named failures. Our six finding names are not an
   improvement on that; they are six of the same kind, at a smaller scope.

So the seven invariants are still a **weak subset of AIP §3.4**, and a reader who knows that draft
will see it in the first minute. `ats/ats.md` says this in the open instead of leaving a reader to
discover it.

### What is left that is genuinely ours, stated as a position and not as superiority

- **A record with no signatures.** Every work above assumes a signed, machine-verifiable chain.
  The case we are built for is the one where a hop exists as prose in a policy document and no key
  ever touched it. That is a narrower and less valuable case, and it is the one we can decide
  offline.
- **Refusal to grade.** None of them refuses to say whether a delegation is lawful; they define
  lawful narrowing and check it. We answer with a field name and stop, which is a weaker answer
  that is harder to misuse.
- **Zero dependencies.** A JSON file and a script. Their verification needs a parser for a token
  format, a Datalog engine, a running service, or a key store. Ours needs Python.

### What this does not prove

- that our six names are what a delegation standard needs — AIP's authors have not seen them, and
  their vocabulary is richer;
- that the no-signature case is worth a bench — it is a plausible case, not a measured one;
- that this table compares like with like: Biscuit, Macaroons and OpenFGA authorize actions, we
  read a record; the two columns describe different objects and neither side was measured here;
- that we read these works completely — we read the pages linked above on the dates above, and a
  section we did not read is not covered by this table.
