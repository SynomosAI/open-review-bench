# 第一次用这个台子判别人写的话

2026-12-06 记录。这一页写的是：把 `probe.py` 指向别人写的四句话（而不是指向我们自己的用例）时，发生了什么。这是这个台子第一次判不是自己写的材料，结果不好看，所以写下来。

## 跑了什么

```
python probe.py --text-file <一句话>          # 只看结论
python probe.py --text-file <一句话> --out DIR  # 连同落在哪张卡
```

四句原文，逐字照抄：

| # | 原句 | 出处 |
| - | ---- | ---- |
| 1 | A valid receipt proves that the selected private key signed the exact recorded decision and timestamp for the recorded subject/action. | `@allowly/verifier` npm README |
| 2 | It does not independently prove when signing happened, that the action actually happened, that the user's authorization was informed. | Allowly 规范 §7.1，npm README 里的转述 |
| 3 | Allowly evaluates your rules before an action executes and signs a decision receipt as evidence. | 第三方转述 |
| 4 | The journal covers Concord lifecycle operations, not every agent tool call. | softsensor.ai/concord |

## 回来了什么

| # | 本页之前 | 现在 | 卡片 | 对不对 |
| - | -------- | ---- | ---- | ------ |
| 1 | known-gap | HUMAN | — | **没命中**，但不再是错卡 |
| 2 | HUMAN | known-gap | `GAP-07` scope_present | 对 |
| 3 | HUMAN | HUMAN | — | **不对**，句子太薄 |
| 4 | HUMAN | HUMAN | — | **不对**，句子太薄 |

四句邻居的原话：一句答对、两句没匹配上、第四句从"判错卡"变成"没匹配上"。`--concept-rate` 在我们自己的用例集上仍是 7/7、误命中 0/4，因为那套用例是用我们自己的话写的。这正是这次实测暴露的弱点，也是首页那个数字必须标"作者自标"的原因。

## 判错的那张，以及修好它的那次改动

第 1 句讲的是"签名绑住了某次决定和时间戳"，落到了 `receipt_size_binding`（讲回执不绑定树大小和叶子序号）。原因是机械的：匹配器还会给"卡片自己的散文里的词"打分，而 `receipt` 和 `signed` 都长在那张卡的文字里。两个普通词就够过阈值，于是这张卡被白拿了。

第一次尝试是把散文分上限压到 1。第 1 句修好了，代价比收益大：21 张卡自己的散文里 16 张结果变了，多数直接不再命中任何卡。一段关于某张卡的长文，本来就该落到那张卡上——散文词的存在就是为了这个。

最终发布的是两级：一个不同的散文词算 1 分，三个不同词算 2 分。同样这 21 段散文上实测：

| | 数量 |
| - | ---- |
| 仍能落到自己的卡 | 19 / 21 |
| 少了一张虚假的额外卡 | 15 |
| 不再落到自己的卡 | 2 —— `GAP-07`（"我们要求带范围；这不是缺口"）与 `GAP-13`（"我们有阶段字段，能查它在不在"） |

这两处掉的都是我们自己写的概括句，不是外人的句子，也不是读者会发进来的一句话。邻居那句现在返回 `HUMAN`：它没有点出 size、index 或任何字段，没有可确定性判的东西——判不出来就说要人来答，这是这个台子该给的答案。

新规则下还有两张卡丢了自己的孪生句——`GAP-01`（"registry root，登记机构签名所依据的根"）与 `GAP-16`（"公告机构的利益相关方证据"）——它们都是用两个普通词、不带下划线地点出字段。没有再放松评分，而是把这两个短语补进别名表，那正是仓库里存放"必须落到某张卡的措辞"的地方。`twin_check.py` 回到 21/21，形近的干扰句仍然落不到任何卡。

自测钉了一条：`a_neighbours_binding_sentence_does_not_reach_the_size_card`。字段名仍然能到自己的卡（`field_name_reaches_its_card`，21 张全过），这是那 26 行已发布内容依赖的保证。19 项自测全过。

## 做了的那个修

一份主动说明自己边界的文件，就是在做一次范围声明，而范围声明正是 `GAP-07` 的对象。原来只覆盖了"签名并验证过"这一种说法，"不能证明"没覆盖，所以第 2 句一路掉到 `HUMAN`。加了一条模式：

```
("scope_present", r"\b(does not|doesn't|do not|cannot|can ?not)\b[^.]{0,90}\b(independently )?prove\b", 2)
```

自测 18 项仍全过；`--concept-rate` 仍是 7/7、0/4。这句话现在落到 `GAP-07`，卡面写的是"我们要求带范围；这不是缺口"——对一个把限制说出口的邻居，这就是正确答案：它把边界写明了，我们把边界当作要求，两边都没有要补的洞。

## 这次实测不说明什么

它不说明 Allowly 的回执能不能用、Concord 的日志是否可靠、两家谁更强。四句话不是一件产品。它说的是更窄、可核对的一件事：**我们的匹配器在不是自己写的材料上，四句中答对一句，第二句是教出来的**。任何在这里读对比表的人，应该先知道这个数。

复跑：上面四句逐字照抄，命令两行，不用下载、不用密钥、不用账号。