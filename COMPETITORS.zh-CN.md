# COMPETITORS

**[English](https://github.com/SynomosAI/open-review-bench/blob/main/COMPETITORS.md)** · **[中文](https://github.com/SynomosAI/open-review-bench/blob/main/COMPETITORS.zh-CN.md)** &nbsp;|&nbsp; [Open this page machine-translated into English ↗](https://github-com.translate.goog/SynomosAI/open-review-bench/blob/main/COMPETITORS.zh-CN.md?_x_tr_sl=zh-CN&_x_tr_tl=en&_x_tr_hl=en)

### 分赛道看现存的东西

| 赛道 | 例子 | 它能自动答什么 | 它停在哪 |
|---|---|---|---|
| GitHub 上的智能体式 issue 分诊 | GitHub Next `gh-aw` 的 issue-triage 工作流 | 打标签并说明为什么，靠 Actions 里的模型 | 答案是**标签**；不形成证据，对错取决于当天那个模型 |
| 重复检测 / 受理机器人 | GitHub Models 的去重示例 | "这条像 #1234" | 同样是建议性的、依赖模型 |
| 仓库级分诊技能 | 我们读到的两份公开 `triage` SKILL.md | 一套角色状态机；第二份用 Jaccard 相似度（≥0.60 判重）**完全不用模型** | 最终仍落到人的动作清单，且明确不自动关闭 |
| AI PR 评审 | CodeRabbit（1300 万 PR、200 万仓）、Greptile、Qodo、PR-Agent | 带严重级别的评审意见与一键修复 | 全是**建议性**；独立基准与厂商基准互相打架；没有可签名产物、没有托管链 |
| 多智能体 issue"站会" | 社区的实测报告 | 起草、汇总、标阻塞 | 那份实测自己的结论：关闭与优先级必须留在人手上；吵的 agent 会被弃用 |

### 别人几乎不做的三件事

1. **不用模型也能答。** 我们找到的公开案例里，唯一同类是那个 Jaccard 判重——而它只会说"相似"。我们的 `probe.py` 答的是**你落在 23 张具名缺口卡的哪一张、谁能关门**，靠停用词表与字段权重，且自测里有一条：一旦它声称结论就判失败。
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

## 分阶段对标：每一段工作里最强的那家（2026-12-01）

上面那张表问的是「谁不需要人也能回答」。这张表问的是另一个问题：**在每一段工作里，谁已经比我们强，靠的是什么机制**。在某一阶段胜过我们，并不等于整体上是竞品——但假装这一阶段不存在，正是让一个台子被第一个翻它的专家看穿的方式。

| 阶段 | 该阶段最强 | 他们做了我们没做的 | 我们的做法 | 老实说差在哪 |
|---|---|---|---|---|
| 论证结构与可视化 | Adelard ASCE：GSN v3、CAE、模块化 GSN、叙述／结构／证据三层变更控制、给评审者用的只读浏览器 | 可导航的论证图、可复用的案例模式、节点变更后的影响分析 | 一句进来，出去一张具名卡或一个 `HUMAN` | 我们完全没有论证图；我们把字符串匹配选定，而不是一种记号语言 |
| 证据变更追踪 | ASCE：跟踪底层证据文档的变化并让人评估影响 | 工具内部的逐项证据变更检测 | 两把锁（`cards-lock.json`、`ledger-lock.json`）加 `remote-pins.json` 里的逐文件 sha256 | 我们更粗：整文件摘要，没有逐节点影响 |
| 映射到标准条款 | OpenCert（Eclipse 开源，含 ISO 26262 合规模块）、NOR-STA（ISO/IEC 15026 TRUST-IT） | 针对标准模型的条款级合规检查 | 23 张按字段编号的 gap card，不按条款 | 没有条款映射；我们有意不解释标准 |
| 免安装的开放命令行 | gsn2x（开源 GSN CLI） | 能产出文档的 GSN 命令行 | 纯 Python、一个依赖、无需安装 | 没有记号输出——给不了偏图表型评审者任何东西 |
| 带出处的事项级档案 | OpenEval：每事项一套 JSON schema、环境快照、15.5 万条目、1000 万回答 | 规模，以及带贡献者与出处字段的事项 schema | 52 个带 `EXPECTED.json` 的夹具，每次运行稳定摘要 | 小两个数量级；我们的夹具出处更少 |
| 由外人验证的基准真值 | ReviewBench：219 个 PR，由外部资深工程师对每条发现重标，一致率 96.6%，六项指标，公开榜 | 由没参与建集的人盲标，再加排名 | 一列写明的 `expected`，以及边界对 | **没有任何外人碰过我们的期望值。这是我方最大的真实缺口。** |
| 抗污染 | Vals：留出的孪生、私有测试材料、用「具名的一半」与「藏起来的一半」之差作为度量 | 分数本身就暴露测试是否泄题 | 8 组边界对（一句必须命中、一句形似必须不命中） | 同一思路，缩到极小，只覆盖四个主题 |
| 可审计的提交与同行评审 | MLPerf Endpoints：第三方审计、同行评审、不插值 | 附着在每份提交结果上的审计痕迹 | 每条回复里印出可复现命令 | 没有提交流与审计流水线；一次运行可复现，不等于被审计 |
| 规模与社区 | Kaggle：社区自建评测、公开 notebook、5.3 万模型 | 体量，以及随之而来的网络效应 | 23 张卡、52 个夹具、数十个验收站 | 我们没有社区，也没有制造社区的计划 |

### 我们从这里拿走什么，以及拒绝什么

拿走（用我们自己的写法，就在这一周）：

1. **孪生规则**。每张卡都应配一句必须**不**落在它上面的反例句——Vals 的留出孪生，按我们的尺度。今天只有四对，目标是一卡一对。
2. **夹具带出处**。每个夹具给一个 id、一个来源、一个期望值，让陌生人能判断数字指的是什么。`EXPECTED.json` 已完成一部分。
3. **逐文件变更追踪**。把锁扩到被 pin 的理论文本，这样一份被换掉的 `SPEC.md` 和一张被改过的卡一样响。

拒绝，并说明理由：

- **论证图编辑器**。那会让我们成为论证的作者，而这恰恰是台子最不能成为的东西。
- **条款级合规映射**。那会把我们放到「替你读标准」的位置，这个位置我们守不住。
- **排行榜**。给提交排名就是给结论；我们用形态回答，而形态不是分数。

### 这一节不证明什么

- 不证明我们找到了每一阶段最强的工具——这是一个下午读厂商页面与综述的结果，不是系统综述；
- 不证明我们列出的每一阶段都对第一个外人重要，他可能一个都不在乎；
- 不证明「除回复形态外处处落后」是可以承受的——那是一个开放问题，不是一个可以定下来的主张。

## 委托链，对的是先到的系统与草案 (2026-12-02)

这一周我们给「AI 委托 AI 的记录」加了判定项：2026-12-01 四项，2026-12-02 又加三项
（`expires_widens`、`budget_widens`、`depth_exceeded`），并加了一个直接读 AIP 字段名的输入方言。诚实读这个领域，
意味着在同一份文档里写清：谁已经规范了这件事、他们比我们领先多远。领先得很远。

我们这七项不变量与它们各自的关系，只允许用六个标记写，不许更软：
**Exact**（同一条规则、同一个对象）、**Partial**（他们规范了我们检查的一部分，或我们检查了他们规范的一部分）、**Conceptual**（同一个想法，不同对象）、**Unsupported**（我们这里没有能映射上去的东西，反之亦然）、**Conflict**（他们允许我们判为缺口的事）、**Unknown**（读得不够，说不清）。标记是读法，不是分数；今天这六个里能诚实给出的最强标记就是 Partial。

| 工作 | 已经规范了什么 | 我们的七项如何对应 | 读于 |
|---|---|---|---|
| `draft-prakash-aip`（v00、v01） | 一条规范性的衰减走法：每一跳上工具、预算、域、时间只能收窄；具体父值下不许出现通配；有深度上限；每次调用要求持有方证明；失败有名字（`aip_scope_insufficient`） | 2026-12-01 | | **Partial** |
| `draft-niyikiza-oauth-attenuating-agent-tokens`（AAT） | 类型化的约束词汇 + 规范性的包含关系，所以单调性可以按结构判定、不必调服务；非对称持有证明；链位声明 | 2026-12-01 | | **Partial** |
| [Eclipse Biscuit](https://doc.biscuitsec.org/) | 开源的、基于令牌的授权系统：用公钥做去中心化验证；**离线衰减**——从每个令牌都能造出权利更窄的新令牌；用逻辑语言执行策略；有 Rust、Haskell、Go、Java、WebAssembly、C 实现 | 2026-12-02 | | **Conceptual** |
| [Macaroons](https://www.ndss-symposium.org/ndss2014/macaroons-cookies-contextual-caveats-decentralized-authorization-cloud/)（Google，2014） | 嵌套串联 MAC 的凭据；任何持有方都能追加 caveat 来衰减；服务在使用时逐条检查 caveat | 2026-12-02 | | **Conceptual** |
| [OpenFGA](https://openfga.dev/)（CNCF） | 基于关系的细粒度授权：DSL 写的模型 + 关系元组；由系统在运行时回答“这个主体能不能做这个动作” | 2026-12-02 | | **Unsupported** |
| [RFC 9396](https://www.rfc-editor.org/rfc/rfc9396)（OAuth RAR） | 一个请求参数 `authorization_details`，在 OAuth 消息里携带细粒度授权数据 | 2026-12-02 | | **Conceptual** |

### 他们领先在哪，不打折扣地说

1. **维度。** AIP 沿工具、预算、域、时间四个维度收窄。自 2026-12-02 起，我们把工具与域当作两个字符串集合读
   （`tool:` / `domain:` 前缀）、把时间当作日历日读（`2027-3-31` 与 `2027-03-31` 是同一天）、按声明的深度数跳数。**预算现在读了，但它是四项里最薄的**：
   只比同一币种内的一个上限数字，按工具分配的预算、百分比、以及两跳币种不同，都记为无法比较，不去猜。通配只在字面是 `*` 时才被抓到；写成 `all`、或“默认同父域”，
   都没有建模。
2. **判定程序。** AAT 定义了按结构可判的包含关系，并在规范里明说。我们是集合成员判定加字符串比较。
3. **执行与判定——这张表里最宽的差距。** Biscuit、Macaroons、OpenFGA 是**执行**：它们运行时决定某个动作是否被允许，
   并且可以拒绝。我们从不对任何动作做决定。我们读一份文档、点出一个缺失字段，然后停。这一页其余差距都比这个小。
4. **密码学绑定。** Biscuit 与 AAT 把每一跳绑到密钥与持有方。我们的记录带的是标签；没有任何签名，`ats/pics.md`
   是这样声明的，而不是暗示相反。
5. **错误词汇。** AIP 已经有具名失败。我们的六个缺口名不是对它的改进，而是同一类东西、更小的范围。

所以这七项仍然是 **AIP §3.4 的弱子集**，读过那份草案的人第一分钟就能看出来。`ats/ats.md` 把这一点写在明处，
不留给人去发现。

### 剩下的、确实属于我们的，作为立场而不是优越

- **没有签名的记录。** 上面每一件工作都假定链是签过、机器可验的。我们为的是另一种情形：某一跳只是政策文档里的
  一句话，从来没有密钥碰过它。这是更窄、价值也更低的情形，而它恰好是能离线判的那一种。
- **拒绝评级。** 它们没有一家拒绝回答“这次委托是否合法”；它们定义合法的收窄并检查它。我们只给一个字段名就停，
  这是更弱的回答，也更难被误用。
- **零依赖。** 一个 JSON 文件加一个脚本。它们的验证需要令牌格式的解析器、Datalog 引擎、跑着的服务或密钥库。
  我们只需要 Python。

### 这一节不证明什么

- 不证明我们这六个名字是委托标准需要的——AIP 的作者没看过它们，他们的词汇更丰富；
- 不证明“无签名记录”这个情形值得一个台子——它是有道理的情形，不是被测过的情形；
- 不证明这张表在同类相比：Biscuit、Macaroons、OpenFGA 授权的是**动作**，我们读的是**记录**；两栏描述的是不同对象，
  两边在这里都没有被测量；
- 不证明我们把这些工作读全了——我们只在上面写的日期读了上面链接的页面，没读到的章节不在这张表的覆盖里。

### 引文周围那段话怎么记

（这一节说的是测量做法，不是比较结论。）

对方页面可以在我们引的那句话周围重写：引文还在，段落已经是另一段话。所以每次取页都记两份指纹——整页字节一份，引文前后各 300 字一份；同一路线上两份对不上，这一行就标成“引文周围被改写”，哪怕引文一字未动。

但一段话的指纹只能说明“动了”，说不出“少了哪句话”。所以周围变了的时候，这一行要点名消失的那几句：删掉限定作用的那一句、同时补一句无关的话，不许只报“少了一些字符”。只报字符数、不点名的行会被判红。

现在用的是英文页与中文页同一份 rows.json，所以两页说的是同一批句子。

<!-- quotes:begin - written by competitors/check.py --render-zh, do not edit -->

## 他们的原话（机器生成，不手改）

下表由 `competitors/check.py --render-zh` 从 `competitors/rows.json` 直接写出，每一行的引文都是英文页同一行的同一段原话，字数与「整句/片段」也一字不改。译文不在这里：一旦译一句，就得有人对着原文核对，而我们没有这个人。

| 工作 | 层 | 引文类型 | 字数 | 引文前面印着什么 | 原话（英文） | 同时放弃的另一句 | 放弃它的理由（机器可查的缺陷码） | 为什么选这句不选那句 | 不能用它来支持什么（缺口码） | 引文是否真的提到该能力 | 引文里指向该缺口的短语 | 这句话支持哪半句、不支持哪半句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
已记录 45 行，其中 26 行按现行字段表比较，19 行写在该规则之前。

下面的数量从 `competitors/rows.json` 重算，页面逐行与数据对账：

| 数量 | 统计的是什么 |
|---|---|
| 29 | 表内作品 |
| 11 | 上游层 |
| 11 | 同伴层 |
| 5 | 下游层 |
| 2 | 周边层 |
| 20 | 引文本身提到了它被用来支撑的缺口 |
| 9 | 引文没有提到 |
| 22 | 只能在折叠换行后才对得上原文 |
| 2 | 走了与所引 url 不同的路线 |
| 1 | 不能用来支持：no_analysis |
| 2 | 不能用来支持：no_binding |
| 2 | 不能用来支持：no_deployment |
| 3 | 不能用来支持：no_execution |
| 2 | 不能用来支持：no_implementation |
| 1 | 不能用来支持：no_mapping |
| 2 | 不能用来支持：no_parser |
| 1 | 不能用来支持：no_provenance |
| 1 | 不能用来支持：no_runtime |
| 3 | 不能用来支持：no_threshold |
| 4 | 不能用来支持：no_transparency_log |
| 6 | 不能用来支持：no_verifier |
| 1 | 不能用来支持：no_weights |

自首次记录以来引文被改过的行：agt-audit-compliance（1次）。

末行未记录任何句子从引文周围消失。

引文里出现的全大写名称，以及页面自己说它指什么：

| 名称 | 引用它的行 | 页面怎么说 |
|---|---|---|
| ADR | agt-audit-compliance | 我们读到的上下文里没有给出展开 |
| AIP | aip | 我们读到的上下文里没有给出展开 |
| BOM | agt-audit-compliance | 我们读到的上下文里没有给出展开 |
| JM | rge-bench | 我们读到的上下文里没有给出展开 |
| MCP | assay-metrics | 我们读到的上下文里没有给出展开 |
| PRML | falsify | 我们读到的上下文里没有给出展开 |
| RFC9942 | rfc9943 | 我们读到的上下文里没有给出展开 |
| SPIRE | spire | 我们读到的上下文里没有给出展开 |

上面引文里出现 8 个全大写名称，其中 0 个能在这句话前后 300 字里找到展开，8 个找不到。这个数说的是那个窗口，不是整页，全部 29 行都按这个窗口读过。找不到的，读的人只能相信我们知道它指什么——所以这里印“没有展开”，而不是替它补一个。

上面的宽度是读取端取的宽度，不是每张页面都有的宽度：1 / 29 行记下了窗口被页面自身边缘截短。页面到边了就照实记，不把没读到的字算成读到了。

窗口是一个宽度，不是一段话：我们比对引文用的那份正文，换行早就被压平了，在上面数段落只能永远数出零，本页早先的版本就是这么数的。现在的数取自同一批字节的第二次读法，保留块边界：29 / 29 行有数，其中 21 行至少跨一个边界，最宽的窗口跨 21 个。这里的边界是标记位置——只在页面收掉某个块级标签的地方切——所以这说的是读的时候合看了几个标记块，不说段落，也不说章节。

这张表说不出什么，集中写在一处：4 行的页面整篇不到三个标记块，块数在那些行上没有意义（in-toto-threshold、scitt-ai-receipt、spdx-3-completeness、verievals）；5 / 13 种缺口只靠一行（no_analysis、no_mapping、no_provenance、no_runtime、no_weights）；一共只有 3 句引文被页面边界切开，其中 2 句被标题切开（assay-metrics、touchstone）。另有三条：27 / 29 行从半段读起、24 行结束在半段，切得最多的一处 109397 字；1 行拿到的上下文不足一个窗口，已在各自那行写明；每行读数从 4 到 20 次，0 行只读过一次。
那一段中英两边印的是同样 14 个数，顺序也一样；比的是数字本身，不是把两句话当彼此的译文来读。
这 29 行是从 20 个不同的站、29 份不同的文档读来的，没有两行同用一份文档，没有一行被数了两遍；最大的一个站独自撑着 4 行（raw.githubusercontent.com：falsify、in-toto-threshold、spdx-3-completeness、verievals）。同一个站不等于同一个发布者——代码托管站尤其不是——所以这个数说的是读得有多集中，不是那些页面上的话由谁定。
29 行背后都是同一个答案“us”，这个字段从建表至今只装过这一个值。所以这张表里没有一行是由我们以外的人核过的——这一栏能说的到此为止。
5 / 29 行带了到对方判据的映射，另外 24 行没有：aat、aip、biscuit、macaroons、rfc9396。10 个映射格里，判读是 Conceptual 5、Partial 5，没有任何一格说我们完整满足某条判据。没有映射的行只说缺什么，不说它没过哪条判据——所以这张表是深浅不一的缺口清单，不是一张矩阵。
29 行每行只挂一个词，这些词把行分成：Conceptual 15、Partial 7、Unsupported 7。 这几个词本页一个都没定义，也没有公布它们的强弱次序：读者想知道哪个词比哪个词重，只能去看行本身。定义不写在这里，是因为它是对“这张表主张什么”的决定，不是一个计数，不该由页面替人下。
Conceptual 15 行（带映射 3，引文与缺口句之间隔 0-393 字）；Partial 7 行（带映射 2，引文与缺口句之间隔 3-34 字）；Unsupported 7 行（带映射 0，引文与缺口句之间隔 0-374 字）。各标签的区间互相重叠，说明标签不是这个距离的函数：离缺口句只有几个字的行，和隔了几百字的行，可以挂同一个词；读者无法从一个推出另一个。
一行是 69 个字段的记录。其中没有任何一个字段写“缺口在什么条件下会关上”：这记录有地方写缺什么、谁读的、什么时候读的、怎么量的，没有地方写“缺到什么程度就不缺了”。读者能看见我们缺什么，从这张表看不见什么能让我们不缺。各行读取日期：2026-12-06（29 行）。所有行都是同一天，所以这张表只有一个时间戳，而不是 29 个：它无法显示任何一行在整表读过之后又被读过。
每行背后的引文从 86 字到 316 字，中间那行 137 字。其中 10 / 29 行的引文短于 120 字——也就是短于本检查器判定“一句被截短”的那条线——这几行的主张就落在半句上，而这张表没有说每句引文是按多大的主张挑的（ai-act-12、concord-journal、macaroons、openfga、rge-bench、scorecard、sigstore-rekor、touchstone、vc-dm-2、verievals）。
引文在哪里结束，是我们剪的，不是文档给的：25 / 29 行停在句号上，4 行越过句号、在半句上就停了（agt-audit-compliance、ai-act-12、concord-journal、sigstore-rekor）。 表还给每句引文标了“一句”或“一段”：这个标记现在是从文字里算出来的，不是判出来的——只有页面自己写成一段、开头是大写、结尾是句号、里面不含第二句，才算“一句”。21 / 29 行标为一句，它们每一行都是这样。标为“一段”的 8 行是其余那些，各行都注明了理由：agt-audit-compliance、ai-act-12、concord-journal、sigstore-rekor 没通过这三项里的至少一项，falsify、spdx-3-completeness 是页面在句号之外的地方起的头，assay-metrics、touchstone 是被页面在两个块之间切开的，开头那个大写属于标题、不属于这句话。现在读者可以用这个标记反过来预测文字：标为“一句”的每一行都是能通过测试的单段；标为“一段”的行，要么不是这样的单段，要么是页面在句号之外起的头，要么是被页面在标题那里切开的。
一条引用会不会在读者手里变，看它的地址：10 / 29 个网址带着版本号——RFC 编号、草案修订号、发布标签、版本号或记录号（agt-audit-compliance、assay-metrics、c2pa-2-2、rfc9396、rfc9943、rge-bench、scitt-ai-receipt、touchstone、vc-dm-2、wimse_chain）；另外 19 个网址什么版本都没带（aat、ai-act-12、aip、aivs、allowly-readme、biscuit、concord-journal、falsify、in-toto-threshold、macaroons、openfga、scorecard、sigstore-policy-controller、sigstore-rekor、slsa、spdx-3-completeness、spire、tuf-threshold、verievals），读者明天打开看到的可能是另一段文本，而这张表在那天只能告诉他我们读到的是什么。而网址里带版本号也只是一个字符串：这里没有任何一步去问服务器，它今天给的还是不是那天给的那一份。
这里的引用指的是一份文档，不是一个位置：0 / 29 个地址的网址里带 # 指到页内某处，想要看到那句话，读者得自己在页面里找。这些页面里最大的一份 483,598 字、中间那份 33,604 字，那是搜索，不是链接。顶替位置的，是一个拿来搜的词；而 18 / 29 行的这个词本来就出现在引文里（agt-audit-compliance、ai-act-12、allowly-readme、assay-metrics、biscuit、c2pa-2-2、concord-journal、falsify、in-toto-threshold、openfga、rfc9943、rge-bench、slsa、spdx-3-completeness、touchstone、tuf-threshold、vc-dm-2、verievals），所以它没能定位到引文之外任何东西。

每种缺口靠几行撑着，记在册上：no_verifier 靠 6 行（assay-metrics、rfc9943、scitt-ai-receipt、touchstone、vc-dm-2、wimse_chain）；no_transparency_log 靠 4 行（agt-audit-compliance、concord-journal、sigstore-rekor、verievals）；no_execution 靠 3 行（ai-act-12、aip、allowly-readme）；no_threshold 靠 3 行（falsify、in-toto-threshold、tuf-threshold）；no_binding 靠 2 行（c2pa-2-2、spdx-3-completeness）；no_deployment 靠 2 行（sigstore-policy-controller、spire）；no_implementation 靠 2 行（biscuit、rge-bench）；no_parser 靠 2 行（aat、rfc9396）；no_analysis 靠 1 行（macaroons）；no_mapping 靠 1 行（aivs）；no_provenance 靠 1 行（slsa）；no_runtime 靠 1 行（openfga）；no_weights 靠 1 行（scorecard）。5 / 13 种只靠一行（no_analysis、no_mapping、no_provenance、no_runtime、no_weights）；对这些种类说一句关于“这类”的话，其实就是说一个页面。

每行被读过几次也记在册上：29 行里 0 行只读过一次（无）；读得最少的一行 4 次，最多的一行 20 次。只读一次，就是对别人页面的单次一瞥，这张表把是哪几行说出来。

4 / 29 行的整个页面正文不到三个标记块：scitt-ai-receipt（1）、in-toto-threshold（1）、verievals（1）、spdx-3-completeness（1）。这些行上的块数说的是标记有多粗，不是段落，本页任何一句都不该被读成对它们段落的判断。

窗口切断了哪一段，就记下来：29 / 29 行记下了窗口两端各把所在的那一段切掉了多少字，27 行是从半段开始的，24 行结束在半段，切得最多的一处 109397 字。半段进来的也算页面自己的话，但它在那一块里前面写了什么，记录里没有。

引文能算一句话，得是页面自己写成一句：29 / 29 行记下了引用的那句里跨了几个块边界，其中 3 行至少跨一个，最多跨 3 个。跨了的地方，词还是页面自己的，但把它连成一句是我们接的。

引文跨了块边界的 3 行里，收掉那一块的是哪个标签也记下了：h2 在 2 行，列表项 li 在 1 行（一行跨几种就各计一次）。收掉的 p 是一个段落标签，li 是列表项标签，br 只是换行，未标标签是指页面正文自己带着这个断点、前面没有闭合标签；这两个名字本身都不等于段落结束。其中 2 行跨过的边界是页面收掉一个标题的地方，那样的两边根本不是同一段行文（assay-metrics、touchstone）。

2 行被标题切断，标题原文照印、不作改写：assay-metrics：“Open profile: privileged-mcp-action/v0”；touchstone：“Feature flags and targets”。这些字是页面放在两段之间的；跨过它把两句连起来，是我们做的。

引文被标题切开的地方，两半按读到的顺序照印，好让这个拼接经得起看：assay-metrics 读作：Open profile: privileged-mcp-action/v0 | privileged-mcp-action/v0 is a composition and verification contract over evidence records that already exist: what a privileged MCP tool call decided, what was observed of its effect, and what stays unproven.；touchstone 读作：Feature flags and targets | touchstone-identity default: Ed25519 signing + verification, all platforms.。存的引文没有改；这是同一段文字，在页面自己给的边界上切开。

没被标题切开的 1 行里，没有一行出现那种接缝（一边不在句末、另一边也不起句）。被标题切开的 2 行不按这条判：标题本就不以句号收尾，它的接缝看上去永远是断的，该看的是上面印出来的标题原文。

引文提不到它所支撑缺口的 9 行：agt-audit-compliance（no_transparency_log）、concord-journal（no_transparency_log）、macaroons（no_analysis）、openfga（no_runtime）、rfc9396（no_parser）、rfc9943（no_verifier）、scitt-ai-receipt（no_verifier）、spdx-3-completeness（no_binding）、vc-dm-2（no_verifier）。

- **agt-audit-compliance**（no_transparency_log），137 字——“ADR-0017: Merkle Audit Chain ADR-0018: Reconstructible Decision BOM ADR-0019: OTel Event Sink Pattern ADR-0020: Circuit Breaker for Sinks”
- **concord-journal**（no_transparency_log），90 字——“Hash-chained journal of lifecycle operations; one ed25519 attestation signs the chain head”
- **macaroons**（no_analysis），99 字——“Thus, macaroons can flexibly confine how, by whom, and in what context, authority can be exercised.”
- **openfga**（no_runtime），103 字——“Checks reference your authorization model against your relationship tuples for authorization authority.”
- **rfc9396**（no_parser），144 字——“Whether enrichment is allowed and specifics of how it works are necessarily part of the definition of the respective authorization details type.”
- **rfc9943**（no_verifier），161 字——“Receipt Profiles implemented by a TS MUST support inclusion proofs and MAY support other Proof Types (see Section 3 of [ RFC9942 ] ), such as consistency proofs.”
- **scitt-ai-receipt**（no_verifier），263 字——“It explicitly does not claim that the agent was correct, safe, or wise, that the recorded inputs were true or complete, that a named approver authorized this exact action before it ran, that a downstream controller succeeded, or that any physical effect occurred.”
- **spdx-3-completeness**（no_binding），147 字——“Completeness gives information about whether the provided relationships are complete, known to be incomplete or if no assertion is made either way.”
- **vc-dm-2**（no_verifier），114 字——“A verifiable credential is a set of tamper-evident claims and metadata that cryptographically prove who issued it.”

| draft-prakash-aip | upstream | 整句 | 137 | …ation: NOT MET. | “AIP has no way to mark a class of actions as requiring execution-time evidence of a human approval, nor to carry or verify such evidence.” | “In the flows of AIMS Sections 10.4 through 10.6, narrowing is done by an authorization server or a transaction token service, which evaluates its policy and issues a new token, through token exchange [RFC8693], transaction tokens [I-D.ietf-oauth-transaction-tokens], or identity and authorization chaining across domains [I-D.ietf-oauth-identity-chaining].” | different_subject（narrowing） | The chosen sentence is AIP saying it cannot require execution-time evidence, which is the gap we own; the passed-over sentence describes which server narrows in the AIMS flows they cite, a different mechanism. | no_execution | 提到 | “requiring execution-time evidence of a human approval” | It supports that AIP states no way to require execution-time evidence of a human approval; it does not show their 3.4 wildcard semantics being executed, nor any run of theirs by us. |
| draft-niyikiza-oauth-attenuating-agent-tokens | upstream | 整句 | 181 | …ssible numbers. | “A parser or protocol binding MUST preserve the exact mathematical value until this check is complete; once an input has been reduced to a double, lost precision cannot be recovered.” | “This ordering prevents parser-based denial-of-service attacks on maliciously crafted payloads.” | different_subject（denial-of-service） | The chosen sentence states the precision rule a parser has to keep for the subsumption check; the passed-over sentence only explains why one step is ordered that way against hostile payloads. | no_parser | 提到 | “A parser or protocol binding” | It supports that their typed constraints are carried as JSON whose numeric values a parser must preserve exactly; it does not show the subsumption relation itself, nor any parser of ours that reads their grammar. |
| draft-asor-wimse-agent-delegation-chain | upstream | 整句 | 124 | …nstraint types. | “A verifier that encounters an unknown constraint type MUST treat the action as denied (fail-closed), never as unconstrained.” | “Offline verification means an enforcement point may honor a token that has been revoked but whose status-list update it has not yet fetched.” | different_subject（revoked） | The chosen sentence is the verifier's own fail-closed rule on an unknown constraint type, which is what a verifier has to implement; the passed-over sentence is about revocation latency instead. | no_verifier | 提到 | “A verifier that encounters” | It supports that the document puts an obligation on the verifier for unknown constraint types, which is the half our records never exercise; it does not show the narrowing algorithm the verifier runs, nor any signature check of ours. |
| RFC 9396 | upstream | 整句 | 144 | …details object. | “Whether enrichment is allowed and specifics of how it works are necessarily part of the definition of the respective authorization details type.” | “In addition to the user authorizing less than what the client requested, there are some use cases where the AS enriches the data in an authorization details object.” | different_subject（enriches） | That sentence is about the AS adding data, the opposite direction from narrowing; quote it and this row would look like the RFC discusses narrowing when it discusses enrichment. | no_parser | 没有提到 | “definition of the respective authorization details type” | supports that what a type permits lives in a definition written elsewhere; it does not describe how authorization_details narrows a request, and our checks never touch an OAuth message. |
| draft-stone-aivs | upstream | 整句 | 129 | …concatenation. | “Implementations MUST check the aivs_version field in manifest.json to determine which serialization to apply during verification.” | “Audit Row A JSON object recording one action with its inputs, outputs, timestamp, cost, and hash chain fields.” | different_subject（audit row） | The chosen sentence says which field decides serialization at verification time, which is the field-level rule we would have to map to; the passed-over sentence only names one row's contents. | no_mapping | 提到 | “the aivs_version field” | It supports that a version field in the manifest selects the serialization a verifier applies. The field-to-field correspondence with our chain is not in this sentence; it is in docs/aivs-crosswalk.md, which this sentence neither supports nor contradicts. |
| OpenSSF Scorecard | peer | 整句 | 109 | …a risk level . | “The risk level adds a weighting to the score, and this weighting is compiled into a single, aggregate score .” | “Scorecard assesses open source projects for security risks through a series of automated checks.” | different_subject（checks） | The chosen sentence says the risk level carries a weight that is compiled into the aggregate score, which is the weighting we would need published; the passed-over sentence is the general statement of what the checks do. | no_weights | 提到 | “a weighting to the score” | It supports that a weighting exists and is folded into one aggregate score; it does not publish the weight values, nor let us recompute a score from our own inputs. |
| SLSA | peer | 整句 | 147 | …ion’s security? | “Here’s the documentation behind the framework, with use cases, specific threats (and their prevention), provenance and fully detailed requirements.” | “We’ve put together a walkthrough with the steps you’ll need to take and available tools you can use.” | missing_anchor | That is a pointer to a tutorial. Quoting it would have supported 'they publish tools', which is true and useless for the claim that provenance is what SLSA is built on. | no_provenance | 提到 | “provenance and fully detailed requirements” | supports that the documentation covers threats, provenance and detailed requirements; it does not show that we produce provenance for our own build - we cannot. |
| Eclipse Biscuit | downstream | 整句 | 156 | …was generated. | “Since a Biscuit implementation at version N can receive a valid token generated at version N-1, new implementations must be able to recognize older formats.” | “An implementation must refuse a token containing blocks with a newer format than the range they know.” | different_subject（blocks） | The chosen sentence gives the compatibility rule an implementation owes between two versions; the passed-over sentence is the refusal rule for a block format instead. | no_implementation | 提到 | “Biscuit implementation at version N” | It supports that version compatibility is a rule implementations must meet, which is one thing we could test; it does not show the signature chain itself, nor any implementation of it running in our repository. |
| OpenFGA | downstream | 整句 | 103 | …ct and a user . | “Checks reference your authorization model against your relationship tuples for authorization authority.” | “Below are explanations of basic FGA concepts, like type and authorization model , and a playground to test your knowledge.” | page_chrome | That is page furniture pointing at explanations - quoting a table of contents - while the sentence we quote states the operation a check performs. | no_runtime | 没有提到 | “your relationship tuples” | supports that a check reads the model and the relationship tuples; it does not show a decision any of our checks make, since we make none, and no engine has run against this repository. |
| SPIFFE / SPIRE | downstream | 整句 | 171 | …trust domains. | “SPIRE supports configuring federation relationships in the SPIRE Server configuration file (static relationships) and through the Trust Domain API (dynamic relationships).” | “The server will not generate JWT keys, sign JWT-SVIDs, or implement JWT-related API calls.” | different_subject（JWT） | The chosen sentence says where federation is configured, which is the part of their trust story our records never stand up; the passed-over sentence is about which key types one server setting leaves off. | no_deployment | 提到 | “SPIRE Server configuration file” | It supports that federation relationships live in the server's configuration file and in a Trust Domain API; it does not show a server ever started by us, nor any bundle exchange we have watched. |
| Macaroons | adjacent | 整句 | 99 | …like SPKI/SDSI. | “Thus, macaroons can flexibly confine how, by whom, and in what context, authority can be exercised.” | “Unlike cookies, macaroons support efficient, widely-applicable forms of decentralized delegation, with expressiveness that rivals public-key-based mechanisms like SPKI/SDSI.” | comparative | It makes a comparison we cannot test; the sentence we quote states what caveats confine, which is the behaviour our reproduced step actually touches. | no_analysis | 没有提到 | “macaroons can flexibly confine” | supports that caveats confine how, by whom and in what context authority is used; it does not carry the paper's security analysis, and we reproduce the chain mechanism only. |
| draft-noa-scitt-ai-agent-receipt-01 | peer | 整句 | 263 | …eceipt carries. | “It explicitly does not claim that the agent was correct, safe, or wise, that the recorded inputs were true or complete, that a named approver authorized this exact action before it ran, that a downstream controller succeeded, or that any physical effect occurred.” | “The profile makes a deliberately narrow, checkable claim: this is an issuer-authenticated, signature-verifiable, tamper-evident record of the action, the recorded principal class, the recorded verdict, and any policy identity the receipt carries.” | different_subject（policy identity） | The chosen sentence is the one that limits the claim, which is the discipline we are trying to borrow; the passed-over sentence describes what a receipt does carry, including a policy identity we never record. | no_verifier | 没有提到 | “explicitly does not claim” | It supports that the profile states in normative language what a receipt does not establish; it does not show a Transparency Service we could register with, nor any receipt of ours an outside verifier has checked. |
| RFC 9943 (SCITT architecture) | upstream | 整句 | 161 | …VDS properties. | “Receipt Profiles implemented by a TS MUST support inclusion proofs and MAY support other Proof Types (see Section 3 of [ RFC9942 ] ), such as consistency proofs.” | “The identity of a TS is captured by a public key that must be known by Relying Parties in order to validate Receipts.” | different_subject（Relying Parties） | The chosen sentence names the proofs a receipt must carry, which is the mechanism we reproduce privately; the passed-over sentence is about key distribution to relying parties, a different obligation. | no_verifier | 没有提到 | “inclusion proofs” | It supports that inclusion and consistency proofs are obligations a transparency service's receipt profiles carry; it does not show any service issuing such a receipt over this repository's tree. |
| W3C Verifiable Credentials Data Model 2.0 | upstream | 整句 | 114 | …ion, and so on. | “A verifiable credential is a set of tamper-evident claims and metadata that cryptographically prove who issued it.” | “Examples of verifiable credentials include, but are not limited to, digital employee identification cards, digital driver's licenses, and digital educational certificates.” | different_subject（digital） | The chosen sentence states what the model is at its core, which is the shape we imitate; the passed-over sentence lists example credentials, a catalogue rather than a model. | no_verifier | 没有提到 | “tamper-evident claims” | It supports that the model is about claims that carry their own proof rather than about a registry; it does not show any independent verifier consuming a credential produced here. |
| Regulation (EU) 2024/1689, Article 12 (record-keeping, high-risk systems) | upstream | 片段 | 86 | …the system. 2. | “In order to ensure a level of traceability of the functioning of a high-risk AI system” | “High-risk AI systems shall technically allow for the automatic recording of events (logs) over the lifetime of the system.” | different_subject（lifetime） | The chosen run names the purpose the logs serve, which is what our receipts cannot do; the passed-over sentence names the logging duty but says nothing about what the logs are for. | no_execution | 提到 | “traceability” | It supports that traceability of the running system is the obligation the article serves; it does not show this repository capturing any runtime event. |
| C2PA 2.2 specification (content credentials) | adjacent | 整句 | 316 | …soft bindings. | “A hard binding (also known as a cryptographic binding) enables the validator to ensure that (a) this manifest belongs with this asset and (b) that the asset has not been modified, by determining values that can match only this asset and no other, not even other assets derived from it or renditions produced from it.” | “One or more cryptographic hashes that uniquely identifies either the entire asset or a portion thereof.” | missing_anchor | The chosen sentence says what the binding buys a validator, which is the part we do not have; the passed-over sentence defines the hash list without saying what it is for. | no_binding | 提到 | “hard binding” | It supports that a binding is what lets a validator tie a manifest to one set of bytes; it does not show any binding computed over this repository's artefacts. |
| Sigstore Rekor transparency log | downstream | 片段 | 97 | …s to provide an | “immutable, tamper-resistant ledger of metadata generated within a software project’s supply chain” | “The Rekor project provides a restful API-based server for validation, and a transparency log for storage.” | different_subject（server） | The chosen run says what a reader gets from Rekor, which is the part we do not have; the passed-over sentence lists the server's parts without saying what a reader gains. | no_transparency_log | 提到 | “tamper-resistant ledger” | It supports that Rekor's purpose is a shared, tamper-resistant record; it does not show that this repository's tree head sits in any log a third party can query. |
| in-toto specification, step threshold and link metadata | upstream | 整句 | 121 | …p descriptions. | “THRESHOLD must contain an integer value indicating how many pieces of link metadata must be provided to verify this step.” | “If only one functionary is expected to perform the step, then THRESHOLD must be set to 1.” | no_consequence（integer value） | The chosen sentence defines what the threshold buys, which is the rule we do not have; the passed-over sentence only fixes the minimum value of one. | no_threshold | 提到 | “THRESHOLD must contain an integer value” | It supports that a step can require several independent attestations; it does not show that this repository accepts more than one, since a receipt is signed by a single operator. |
| falsify / PRML | peer | 片段 | 145 | …-text-2026-10/) | “**PRML** is an open format for writing down, before a test runs, what the test has to achieve: metric, comparator, threshold, dataset hash, seed.” | “That the reported result is true: the observed value is asserted by whoever ran the test” | missing_anchor | The chosen run is the one place the page names what gets written down before the run - threshold with dataset hash and seed; the passed-over line is from their receipt table, which says what a receipt cannot show but never says what is locked. | no_threshold | 提到 | “threshold, dataset hash” | It supports that a threshold is one of the items written down before the run, inside one canonical record; it does not by itself lock the number or decide the verdict, both of which their lock and verify commands do. |
| Assay (assay-metrics) | peer | 片段 | 247 | …utrality guard. | “Open profile: privileged-mcp-action/v0 privileged-mcp-action/v0 is a composition and verification contract over evidence records that already exist: what a privileged MCP tool call decided, what was observed of its effect, and what stays unproven.” | “Offline-first No backend required for core enforcement and bundle verification.” | missing_anchor | The chosen run states the one thing we would have to adopt and have not - a verification contract over records that already exist; the passed-over line is the deployment claim, which says where it runs and nothing about what verification means. | no_verifier | 提到 | “composition and verification contract” | It supports that their profile defines how existing evidence records are composed and verified, and that the unproven part is kept explicit; it does not say who may verify, with what key, or that a stranger can do it. |
| touchstone (touchstone-cli) | peer | 片段 | 101 | …rror semantics. | “Feature flags and targets touchstone-identity default: Ed25519 signing + verification, all platforms.” | “touchstone The verify-don't-trust toolkit for personal AGI claims.” | missing_anchor | The chosen run names the mechanism - Ed25519 signing plus verification as the default - while the passed-over line is the project's slogan, which names the posture and not the operation. | no_verifier | 提到 | “signing + verification” | It supports that their identity crate signs and verifies on every platform by default; it does not say what the signature covers, so a valid signature over a false verdict is still possible here and only their own verifier rule rules it out. |
| RGE-Bench v1.0.0 | peer | 整句 | 104 | …d tamper rules. | “JM-Lab independently reproduced all 71 vectors from the contract text in a separate Java implementation.” | “RGE-Bench v1.0.0 is the first stable release of the language-neutral reviewability contract.” | missing_anchor | The chosen sentence is the only one on the page that records a reproduction by someone else, which is exactly the artifact we lack; the passed-over sentence introduces the release and says nothing about who ran it. | no_implementation | 提到 | “separate Java implementation” | It supports that reproduction happened once, by a named lab, from the contract text alone; it does not support that reproduction happened for us, since nothing of ours has been rebuilt outside. |
| verievals (Verifiable Evals) | peer | 整句 | 91 | …regate metrics. | “That record is signed and its content hash is appended to an append-only **Merkle ledger**.” | “The ledger's single root hash commits to every result it contains, and a compact inclusion proof lets anyone confirm a specific record is committed under a published root.” | missing_anchor | The chosen sentence is the one that names the append-only Merkle ledger itself, which is the structure we do not have; the passed-over sentence explains what that ledger buys a reader, and explaining the benefit is not the same as naming the artifact. | no_transparency_log | 提到 | “append-only **Merkle ledger**” | It supports that each run's record is signed and its hash appended to an append-only Merkle ledger; it does not support that the ledger is published, that a root is anchored anywhere, or that any record of theirs was verified by someone other than its author. |
| SPDX 3.0.1 model, the completeness of relationships | upstream | 片段 | 147 | …## Description | “Completeness gives information about whether the provided relationships are complete, known to be incomplete or if no assertion is made either way.” | “Provides information about the completeness of relationships.” | no_consequence（assertion） | The chosen paragraph says what the three states are and that saying nothing is one of them, which is the rule we lack; the summary only names the property it defines. | no_binding | 没有提到 | “whether the provided relationships are complete” | It supports that the model has a way to say a relationship set is complete or known incomplete; it does not support that this repository has any field of the kind, since nothing here binds a verdict to the set it was made over. |
| The Update Framework (TUF) specification | upstream | 整句 | 212 | …fied by itself. | “For example, if there is a 1.root.json that has threshold 2 and a 2.root.json that has threshold 3, 2.root.json MUST be signed by at least 2 keys defined in 1.root.json and at least 3 keys defined in 2.root.json.” | “If a threshold of root keys is compromised, the Root keys should be updated out-of-band, however, the threshold should be chosen so that this is extremely unlikely.” | different_subject（compromised） | The passed-over sentence is about what a repository does once keys are compromised; the chosen sentence states the rule a client applies to a file before trusting it. | no_threshold | 提到 | “has threshold 2” | supports that a metadata file is trusted only after a stated number of listed keys sign it, and that the number can change between versions; it says nothing about how many independent operators stand behind any verdict in this repository |
| Sigstore policy-controller | downstream | 整句 | 182 | …to be deployed. | “Note that we use Duck typing here, so when we say PodSpec, we enforce these against higher level resources that result in pods, for example, Deployment, StatefulSet, etc. by default.” | “The ClusterImagePolicy supports a new field that defines which type of core resources a policy will enforce against the defined authorities for a given glob pattern.” | different_subject（ClusterImagePolicy） | The passed-over sentence catalogues a field on the policy object; the chosen sentence says where enforcement lands once a workload is deployed, which is the part of their story no record here stands up. | no_deployment | 提到 | “Deployment, StatefulSet” | supports that enforcement is aimed at the resources that produce pods, not only at the pod, which is a statement about where a deployed admission controller acts; it does not show any admission decision, because there is no webhook here to make one |
| Concord (Softsensor) | peer | 片段 | 90 | …anch at landing | “Hash-chained journal of lifecycle operations; one ed25519 attestation signs the chain head” | “Every lifecycle transition is attributed to a specific agent, under a specific reviewer, in an append-only journal — so multi-agent work can be replayed and audited.” | missing_anchor | The passed-over sentence says who is credited for each transition; the chosen sentence says what is signed, which is the object this row compares. | no_transparency_log | 没有提到 | “one ed25519 attestation signs the chain head” | supports that a single signature covers the head of the chain rather than each entry, and that the provider itself limits the journal to lifecycle operations; it says nothing about how a reader would know the head it was given is the newest one |
| Microsoft Agent Governance Toolkit, v3.6.0 release notes | peer | 片段 | 137 | …ing Propagation | “ADR-0017: Merkle Audit Chain ADR-0018: Reconstructible Decision BOM ADR-0019: OTel Event Sink Pattern ADR-0020: Circuit Breaker for Sinks” | “Security Hardening Sprint ¶ 319 fixes including: - Path traversal guards across SRE, signing, and spec modules - SSRF blocklist expansion” | missing_anchor | The passed-over run is a hardening changelog with no record shape in it; the chosen run names the records themselves, which is what this row compares. | no_transparency_log | 没有提到 | “Reconstructible Decision BOM” | supports that these four decision records exist as separate published items; it says nothing about whether any of them is implemented, or what a decision bill of materials must contain |
| Allowly Receipt Format, README, verifier version 5.1.0 | peer | 整句 | 134 | …r not_checked . | “It does not prove final transaction enforcement, input truth, human approval, provider execution or full receipt-history completeness.” | “Package publication and runtime deployment are separate release steps.” | different_subject（publication） | The passed-over sentence is about release engineering for their own package - true, checkable, and about nothing this bench compares. The chosen one names the unproven links themselves, which is the only reason this row exists. | no_execution | 提到 | “provider execution” | supports that the neighbour states, in one sentence and in its own words, exactly which links of the chain its receipts leave unproven; it says nothing about whether our ledger closes any of them |
缺口什么时候会关上：这张表原来没有一栏能写这件事，现在每一行都写下一个读者可以去看的实物，而不是一句承诺。共 29 行、13 类缺口：8 行要等第三方；19 行要等该工作的作者；1 行要等任何跑过它的人；1 行我们自己就能补。逐类与它们的行：no_analysis（macaroons）；no_binding（c2pa-2-2、spdx-3-completeness）；no_deployment（sigstore-policy-controller、spire）；no_execution（ai-act-12、aip、allowly-readme）；no_implementation（biscuit、rge-bench）；no_mapping（aivs）；no_parser（aat、rfc9396）；no_provenance（slsa）；no_runtime（openfga）；no_threshold（falsify、in-toto-threshold、tuf-threshold）；no_transparency_log（agt-audit-compliance、concord-journal、sigstore-rekor、verievals）；no_verifier（assay-metrics、rfc9943、scitt-ai-receipt、touchstone、vc-dm-2、wimse_chain）；no_weights（scorecard）。每一类的具体条件以英文页为准，这一页不译它们——译了就得有人对着原文核对，而我们没有这个人。没有一类会因为“路线图说要做”而关上。页面最后一次读是 2026-12-06：0 行记下了已观察到的关上，其余 29 行还在等；这张表没有说任何一个已经关上了。

<!-- quotes:end -->
