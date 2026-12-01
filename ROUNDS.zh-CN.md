# 分轮设计

**[English](https://github.com/SynomosAI/open-review-bench/blob/main/ROUNDS.md)** · **[中文](https://github.com/SynomosAI/open-review-bench/blob/main/ROUNDS.zh-CN.md)** &nbsp;|&nbsp; [Open this page machine-translated into English ↗](https://github-com.translate.goog/SynomosAI/open-review-bench/blob/main/ROUNDS.zh-CN.md?_x_tr_sl=zh-CN&_x_tr_tl=en&_x_tr_hl=en)

```mermaid
flowchart LR
  IN["有人说一句话"] --> E{"R0 · Echo<br/>字符串匹配，不调模型"}
  E -->|"落在某张缺口卡"| G["GAP<br/>卡号 · 为什么判不了 · 谁能关门"]
  E -->|"点了某个对象"| S["SUBJECT<br/>一条命令调全部历史"]
  E -->|"什么都没命中"| H["HUMAN<br/>人需要的三样"]
  E -->|"正文为空"| M["EMPTY<br/>该填什么"]
  G --> S1["R1 · 具名席位<br/>只写刚算出来的读数"]
  H --> S1
  S --> S1
  S1 --> P["R2 · 持有人<br/>签名，或书面拒绝"]
  P --> W["R3 · 独立见证<br/>唯一能说已验证的轮"]
```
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
