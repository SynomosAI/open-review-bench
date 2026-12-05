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

| # | 改之前 | 改之后 | 卡片 | 对不对 |
| - | ------ | ------ | ---- | ------ |
| 1 | known-gap | known-gap | `GAP-21` receipt_size_binding | **不对**，见下 |
| 2 | HUMAN | known-gap | `GAP-07` scope_present | 对 |
| 3 | HUMAN | HUMAN | — | **不对**，句子太薄 |
| 4 | HUMAN | HUMAN | — | **不对**，句子太薄 |

四句邻居的原话：一张判错、一张修好、两张漏判。`--concept-rate` 在我们自己的用例集上仍是 7/7、误命中 0/4，因为那套用例是用我们自己的话写的。这正是这次实测暴露的弱点，也是首页那个数字必须标"作者自标"的原因。

## 判错的那张，为什么先不修

第 1 句讲的是"签名绑住了某次决定和时间戳"，落到了 `receipt_size_binding`（讲的是回执不绑定树大小和叶子序号）。原因是机械的：匹配器同时给字段名打分，而 `receipt` 这个词就长在那张卡的字段名里。任何含 "receipt" 的句子都会白拿这张卡的分。

诚实的修法是"必须先出现 size 或 index 词才允许这张卡得分"。这里没做，因为同一套字段名打分跑在已经发布并逐行核对过的 26 行上，悄悄改会让那些行底下的卡平移。那件事需要自己一次提交、自己的前后对照表、以及重读受影响的行——而不是在钉一个摘要的时候顺手塞进去。

## 做了的那个修

一份主动说明自己边界的文件，就是在做一次范围声明，而范围声明正是 `GAP-07` 的对象。原来只覆盖了"签名并验证过"这一种说法，"不能证明"没覆盖，所以第 2 句一路掉到 `HUMAN`。加了一条模式：

```
("scope_present", r"\b(does not|doesn't|do not|cannot|can ?not)\b[^.]{0,90}\b(independently )?prove\b", 2)
```

自测 18 项仍全过；`--concept-rate` 仍是 7/7、0/4。这句话现在落到 `GAP-07`，卡面写的是"我们要求带范围；这不是缺口"——对一个把限制说出口的邻居，这就是正确答案：它把边界写明了，我们把边界当作要求，两边都没有要补的洞。

## 这次实测不说明什么

它不说明 Allowly 的回执能不能用、Concord 的日志是否可靠、两家谁更强。四句话不是一件产品。它说的是更窄、可核对的一件事：**我们的匹配器在不是自己写的材料上，四句中答对一句，第二句是教出来的**。任何在这里读对比表的人，应该先知道这个数。

复跑：上面四句逐字照抄，命令两行，不用下载、不用密钥、不用账号。