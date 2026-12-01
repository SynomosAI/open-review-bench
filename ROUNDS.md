# Rounds · 分轮设计

> A week-long review does not fail because one check is wrong. It fails because nobody knows **who is supposed to speak next**. So the bench runs in rounds, each with one owner and one exit condition.

Languages: English first, Chinese after. 英文在前，中文在后。

---

## English

### The four rounds

| Round | Who acts | Triggered by | What comes out | Exit condition |
|---|---|---|---|---|
| **R0 · echo** | a deterministic script (`probe.py`) | someone opens an issue | a machine-stamped reply: which gap card you landed on, or which subject's dossier to pull | a reply exists (once per issue) |
| **R1 · seat** | one named AI seat (`seat_voice.py`) | a maintainer runs it, or a comment asks for it | a statement that quotes only computed readings, carrying `AI-AMBASSADOR` and `PASSPORT-PENDING` | the statement's numbers match a fresh run |
| **R2 · human** | the holder, with their own key | R1 exists and the holder decides | a signed record, or a refusal | signature verifies, or the reason is written down |
| **R3 · witness** | someone with no relationship to us | they volunteer | an independent signature | they sign; we never sign for them |

Rounds never skip. R0 can answer in a minute because it claims nothing; R1 may speak only facts it just computed; R2 is the only round that can turn anything into an approval; R3 is the only round that can call it verified.

### What each round may not do

- **R0** may not say a finding is valid, and may not create a record.
- **R1** may not approve, may not use a forbidden word, and may not speak without both stamps.
- **R2** may not sign for a seat, and may not sign an unreviewed diff.
- **R3** may not be played by us, and may not be replaced by a model reading the file.

### Why rounds, and not one pipeline

A single pipeline can only report red or green. Rounds separate **"the machine answered"** from **"a person decided"** — which is exactly the distinction an outside reviewer cares about, and the one that is easiest to blur when everything runs in one job.

### What runs by itself

- R0 runs on GitHub, on every new issue, with no model and no key.
- The self-test suite runs on every push and every Monday (schedule) — a red run is visible without anyone logging in.
- Nothing in R1–R3 runs by itself. That is deliberate: a seat that speaks without being asked, or a human approval produced without a human, would be the one thing this bench exists to prevent.

---

## 中文

### 四轮

| 轮 | 谁动 | 由什么触发 | 产出 | 退出条件 |
|---|---|---|---|---|
| **R0 · 回声** | 确定性脚本 `probe.py` | 有人开 issue | 机器回复：你落在哪张缺口卡上，或该调哪个 subject 的卷 | 有一条回复（一个 issue 只一条） |
| **R1 · 席位** | 一个具名 AI 席位 `seat_voice.py` | 维护者跑，或有人要求 | 只写刚算出来的读数的发声稿，带 `AI-AMBASSADOR` 与 `PASSPORT-PENDING` 两枚章 | 稿里的数字与一次新跑一致 |
| **R2 · 人** | 持有人用自己的钥 | R1 已存在且持有人决定 | 一条签了名的记录，或一条拒绝 | 验签通过，或把拒绝的理由写下来 |
| **R3 · 见证** | 与我们无关系的人 | 他自愿 | 一条独立签名 | 他自己签；我们永不代签 |

不许跳轮。R0 能一分钟答，是因为它什么都不主张；R1 只能说刚算出的事实；只有 R2 能把东西变成批准；只有 R3 能说"已验证"。

### 每轮不许做什么

- **R0** 不许说某个发现成立，不许生成记录；
- **R1** 不许批准、不许出现禁用词、不带两枚章不许发声；
- **R2** 不许替席位签，不许签没看过的 diff；
- **R3** 不许由我们扮演，不许用"模型读了一遍"顶替。

### 为什么要分轮，而不是一条流水线

一条流水线只能报红或绿。分轮把**"机器答了"**和**"人决定了"**分开——这正是外部评审人最在意、也最容易在一条作业里被抹平的区别。

### 什么会自己跑

- R0：每次新 issue 在 GitHub 上自动跑，不调模型、不带密钥；
- 自检：每次 push 与每周一（定时）各跑一次，红了不用任何人登录就能看见；
- R1–R3 不会自己跑。这是有意的：没人要求就发声的席位、没有人却产生的批准，正是这个台子唯一要防的事。
