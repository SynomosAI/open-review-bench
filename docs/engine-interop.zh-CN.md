# 两个引擎，一种格式，没有一致

v2.2 说 ORB 可以提出规则但不能垄断评价，第四节要求有一套统一报告格式、让第三方引擎接得进来。在这一轮之前，这个仓库没有这套格式。它有一张一致性对照表，是把**我们**的行为对照上游规范——方向正好相反：我们在读他们，不是他们在读我们。

两个文件补上这一块，一个站点守住它们之间的那条线。

## 契约

`interop/engine_format.json`——版本 1.2.0——规定十八个必需字段：`format_version`、`format_uri`、`engine_id`、`engine_version`、`operator`、`rules_id`、`rules_digest`、`subject`、`subject_digest`、`subjects`、`result_fingerprint`、`invocation`、`verdict`、`verdict_scale`、`evidence`、`limitations`、`produced_at`、`signature`。

其中四个字段带政治性：

- **`operator`**：由 ORB 作者跑的引擎，写 `self`。它存在的意义是让"自己跑的一次"以后没机会被算成"外部跑的一次"。合并输出里 `outside_engines: 0` 不是一句客套。
- **`verdict_scale`**：由引擎自己声明。没有主词表。`pass/fail`、`E0–E4`、`GAP`、`inconclusive` 都合法，文件里明写：不同引擎用了同一个字符串，不构成"同一个意思"的证据。
- **`limitations`**：必须非空。什么都不承认的报告，是对引擎的主张，不是对被测对象的主张。
- **`signature`**：可以是 `null`，但那时某条限制里必须写 `unsigned`。未签名的报告仍是报告，只是不可归因。

## 1.1.0 加了什么，没加什么

1.0.0 能被人读，不能被机器接：没有可解析的标识、没有执行记录、只容得下一个主体。逐字段对照 SARIF 2.1.0、in-toto Statement 与 SLSA Provenance 之后，这就是三处结构性缺口，1.1.0 把它们补上：

- **`format_uri`**：一个 `https` 地址，消费方不问我们就能取回格式本身，替代只在本仓里有意义的版本串。
- **`invocation`**：`command`、`started_at`、`finished_at`、`exit_code`、`execution_successful`。只写"何时写成"的报告，与"写完之后崩了"的报告分不开。`exit_code` 允许为 `null`，但那时必须有一条限制说明原因；本台自己的报告就是这么写的——进程没法从内部观察自己的退出状态。
- **`subjects`**：`{name, sha256}` 的列表，一份报告可以绑定多个产物。第一项必须等于 `subject_digest`：同一个事实写了两处，两处不一致的报告被拒绝，而不是从中挑一个信。

这些都没有改变外部计数。机器能接的格式，仍然是一个没有任何外部方往里接过东西的格式。

## 1.2.0 加了什么，没加什么

1.1.0 把绑定**写清楚**了。1.2.0 把它变成**可核**的，补的正好是三种参考格式已经走在我们前面的两处。

**同一个主体，多个摘要。** in-toto 的 `subject[].digest` 是"算法→十六进制"的映射，SARIF 的 `artifactLocation.hashes` 是 `{algorithm, value}` 的列表——两者都允许一个产物被多个函数绑定。我们只允许一个，那是一个安静失败的单点。所以 `subjects[].hashes` 现在是必需的，其中必须含 `sha256`，并且只要字节可达，每个值都会被重算。分歧规则才是重点：两个算法描述同一个文件，其中一个对不上，报告就**被拒绝**——这个集合永远不会朝着"更强的算法"收敛，因为这些值不是意见，也没有什么可权衡的。本构建算不出的算法（比如 `whirlpool`）原样留在报告里，但永远不计为证据：一个只带未知摘要的主体，以"未验证"的身份旅行，而不是"已验证"。

有两处我们比 in-toto 更严：`sha256` 是必需的；只带一个可算算法的报告，必须在 `limitations` 里写明"该算法发生碰撞将无法发现"。in-toto 两个都不要求。更严可以，不说出来不行。

**一个被重算、而不是被相信的指纹。** SARIF §3.27.16 要求每个 fingerprint 是**稳定标识**：对"逻辑上同一"的结果取值相同，并且"不受那些不影响结果逻辑身份的变化影响，例如……行号"。属性名必须是版本化的层级字符串。我们的 `result_fingerprint` 沿用这个形状——键 `orb/verdict/v1`，值为小写 sha256——但与 SARIF 不同的是：它的原像写进了契约，而不是留给生产者自己解释：先写 `orb/result-fingerprint/v1` 的字节与一个换行，再写 `subject_digest=`、`rules_digest=`、`verdict=`、`verdict_scale=`（按字段名排序、以换行连接）。读者自己重算；算不出来的值被拒绝。

与 SARIF 的区别值得点名，而不是含糊过去。SARIF 的 fingerprint 标识**一个发现**；我们的标识**一个主张**。`verdict` 在我们原像里，所以两个相同的指纹必须带相同的判定——这正是 `merge.py` 能拒绝"同一个指纹、两个判定"那一对报告的依据。代价也要说清：我们的指纹不能用来把两个不同规则 id 的工具看到的同一个缺陷对上，我们也不假装可以——合并按 subject 摘要分组，从不按指纹分组。

1.2.0 **没有**加的：`partialFingerprints`、逐结果的指纹（本台一次运行给一个判定，不是一张结果表）、以及"两个引擎指纹相同就等于意思相同"这种想法。主判定词表仍然不存在，新字段也没有造出一个。

## 这个站点，此前不在工作流里

到本轮为止，`interop/engine.py` 与 `interop/merge.py` 是发布了、写了文档、**却没有任何工作流步骤在跑**的。验收运行一变，`divergence.json` 就仍然指着没有报告认领的摘要，`merge.py --check` 于是拒绝——拒绝是对的，安静地拒绝，没人发现。由此改了两件事：理由文件现在按它解释的 subject 归档，且过期的条目本身就会被判红（`an explanation is pinned to a subject no report here is about`）；下面四条命令现在每次推送都在 `selftest.yml` 里跑。

## 两个引擎，不一致，但谁都没错

`interop/engine.py` 对同一份字节（验收运行）产出两份报告：

| 引擎 | 它问的问题 | 这次运行的判定 |
|---|---|---|
| `foreign-minimal` | 有没有站点失败 | `pass` |
| `orb-adapter` | 按 `uc30-record/1.1` 这次运行汇总成什么 | `PASS` |

同一个 subject 摘要，两套词表，这次两个引擎用不同的词得出同一个结论：问"有没有站点失败"的那个说 `pass`，读签名报告汇总的那个说 `PASS`。上一轮同一对引擎是 `pass` 对 `FAIL`。两个读法都不被宣布为正确，两个词也不被宣布等义：`interop/merge.py` 按 subject 分组，两行都保留，把两种拼法算作两个判定，并且在 `interop/divergence.json` 里手写出差异之前拒绝合并——至少十二个词的理由、两个规则 id、一条读者能跑的命令、以及两套规则各自的来处。现在写在盘上的条目说了两件事：这次运行显示了什么，上一次运行显示了什么——下一次的差异，比对的是写下来的账，不是记忆。

这是刻意的摩擦。一个悄悄挑一个、或把两个判定平均成第三个的合并工具，正是一个项目在不声不响中成为"唯一正确答案"的机制。

## 合并拒绝什么

1. 不符格式的报告**会被列出缺哪些字段，并且仍然计数**。丢掉它等于替它改答案。
2. 同一 subject 两个判定却没有手写理由、理由短于十二个词、只写一个规则 id、没有命令、没有出处。
3. 文本里出现 *consensus*、*authoritative*、*the correct verdict*、*single source of truth*。这些词会把一组报告变成一次裁决。
4. 上一轮合并里有、这一轮消失的引擎。删掉一个结果，就是一种做决定的方式。
5. 同一个具名产物、同一个算法、两个值。有人算的是不同的字节，于是两份报告被拒绝而不是被调解——摘要不是意见。
6. 两份报告声称同一个 `result_fingerprint`，却带着不同判定。判定在原像里，所以最多只有一份真正持有它声称的事实。
7. 一个重算不出来的 `result_fingerprint`，或是几个摘要与盘上字节不符的主体。

## v2.2 六条验收指标，如实

| 指标 | 状态 |
|---|---|
| 至少一个非维护者独立运行 ORB | **0**。这个账号之外没人跑过。 |
| 至少一个第三方验证器能验证 ORB 报告 | **0 个外部**。第二实现在这里、由这里写、并且自己说了这一点。 |
| 至少一个外部引擎能接入统一格式 | **0**。两个引擎存在，都写着 `operator: self`。 |
| 至少一个外部团队提交并复现反例 | **0**。`interop/filed.jsonl` 仍是空的。 |
| 至少一次规则争议有完整处理记录 | **0 次争议**。机制（分歧记录 + 生命周期）在，没用过。 |
| 至少一次治理规则修改有公开版本记录 | **1 次**，是我们自己的：`governance/rule_changes.json`。 |

没有一条被标成完成。格式是"不需要第二方就能建"的部分，而把它建出来，也没让表里任何一行从 0 变成 1。这就是"已经为外部引擎做好准备"和"已经有外部引擎"之间的全部差别。

## 最近的外部实践在做什么

SPDX 与 CycloneDX 共享一种**格式**，并且谨慎地从不声称"共享 SBOM 就等于共享风险判断"；纪律写在规范里，生态仍为评分争论。OpenSSF Scorecard 是值得点名的反面：一个带公开权重的聚合数字，项目把它摆出来，像是这个数字把问题定论了——正是 v2.2 禁止的形状。评估框架（HELM、Inspect、lm-evaluation-harness）各发各的结果格式，跨框架比较基本靠人。NIST AI RMF 的 MEASURE 要求记录测量，却不产出一个会失败的物件。

这里更窄、但可核的部分是：十八个字段的契约，一个主体的多个摘要会被重算而不是被相信，一个原像印在契约里的指纹，两个并排放在同一份字节上、谁都不会被删掉的引擎，以及一个"分歧没被解释就失败"的合并。

    python interop/engine.py --emit && python interop/merge.py --check
    python interop/engine.py --selftest   # 30 份故意写坏的报告
    python interop/merge.py --selftest    # 9 条捷径被拒
    python interop/merge.py --emit        # 写出 merged.json、merged.md 与一行历史

`--check` 只渲染到临时目录，仓库里的东西一律不碰，历史文件也不碰；只有被有意运行的 `--emit` 才写这两份文档并追加一行历史。本轮初稿并不是这样，是 CI 里那道"检查前后比对工作树"的门抓住的：检查器在悄悄改写它自己报告的那个文件。站 46 现在会在合并前后对 `merged.json`、`merged.md` 与历史取哈希，动一个字节就判失败。

<small>This page is a translation of [engine-interop.md](engine-interop.md); the English page is the one that gets reviewed.</small>