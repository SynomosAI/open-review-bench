# 用一句话试一下

三分钟，除了你已有的 GitHub 账号不需要别的，什么都不用装。

## 怎么做

1. 打开 **[新建一条 review-request issue](https://github.com/SynomosAI/open-review-bench/issues/new?template=review-request.yml)**；
2. 在**正文**里写**一句**话（不要写在标题里），说清你想让人看什么；
3. 提交，会回来一条机器评论。2026-12-06 我们自己计时的那一条是 4 秒落地；别人的没人计过，所以这里不印平均。

## 回来的是什么

只有四种形状之一，而且它会自己说明是哪一种：

| 你拿到 | 什么时候 | 它告诉你 |
|---|---|---|
| `GAP` | 你这句话命中我们承认的 23 个缺口之一 | 卡号、为什么判不了、谁能关门 |
| `SUBJECT` | 你点到了我们有记录的对象 | 一条能把该对象全部历史重建出来的命令 |
| `HUMAN` | 什么都没命中 | 人需要你补的三样 |
| `EMPTY` | 正文是空的 | 该填什么 |

输出只写到你用 `--out` 指定的目录。`out/`、`out_nine/`、`out_demo/` 下的东西都是草稿：
这几条路径被 gitignore，没有任何检查读它们，删掉不影响任何结果。仓里没有别的命令会写到你没指定的位置。

每条回复都会印出这台机器能做什么、不能做什么，以及怎么用 `python probe.py --text "<你那句话>" --out out/x`（回复写在 `out/x/reply.md`；不带 `--out` 只打印状态） 自己复跑。

## 说什么能落到某张卡上

匹配器是一张表，表里有两套词：我们写这个字段的样子（`stage_evidence`），和映射到它上面的日常说法
（“阶段证据”、“去重”、“外部复跑”）。2026-12-07 用 `python probe.py --vocab` 实测：**23 张卡全部不用打字面
字段名也够得着**；列出的 70 个说法全部真的跑过匹配器，每条都落在它对应的那张卡上，没有一条落到第二张——
这张表很窄，一个说法只对一张卡。

两天前同一条命令说的是 20/23。那三张只能打字段名的是 `inclusion`、`policy_eval`、`policy_ref`，我们为它们
写的六句大白话当时全部落到 `HUMAN`。现在这六句本身就进了表，自测盯着它们必须落回原位：

| 句子 | 卡 |
|---|---|
| “we cannot show that our result was included in their ledger” | GAP-03 `inclusion` |
| “nothing proves the item was taken into the register” | GAP-03 `inclusion` |
| “the rule was checked against the policy in force that day” | GAP-22 `policy_eval` |
| “we cannot show which policy version judged the request” | GAP-22 `policy_eval` |
| “the record does not name the policy it was decided under” | GAP-23 `policy_ref` |
| “we cite a policy but never say which one” | GAP-23 `policy_ref` |

加词的代价是误命中，不是漏命中。所以加词**之前**先写了八句“必须什么都不命中”的句子——政策某年发布、公司登记册、
域名注册、软件版本号——自测把这八句钉在“零命中”上。

这一切都不等于“人会这么说话”：它数的是我们选的词，列出来的说法可能是没人会说的；一张卡列六个说法，
不等于它比只列一个的卡好找六倍。

## 会命中的例句

| 句子 | 大概率的回答 |
|---|---|
| "the `stage_evidence` field is never checked for a pacemaker case" | `GAP` → GAP-14 |
| "show me everything you hold on the invariant backbone" | `SUBJECT` |
| "our vendor sends us a PDF and we trust it" | `HUMAN` —— 它会要对象、证据位置、你能走到哪一步 |

## 它不会做的事

- 不会告诉你工作好不好——它没有结论可给；
- 不会生成记录——这里写的东西，在人签名之前不算证据；
- 不会回答两次——一个 issue 一条机器评论，人的回复（如果有）另起一条；
- 不会因为你客气就变聪明——匹配器是一张表，不是模型。

## 如果答错了

那是你能给我们最有用的东西。在 issue 里写"这条本来应该是 #<卡号>"——错配就是卡表的真实缺陷，修法是一次任何人能读到的提交。

## 想再往前一步

| 层级 | 你要花 | 你会得到 |
|---|---|---|
| 说一句话 | 一分钟 | 一条机器回复 |
| 复跑一个检查 | 十分钟，`pip install cryptography` | 你自己的输出，可以贴回来 |
| 独立见证 | 不花什么，但只有你能做 | 唯一能把记录变成"已验证"的东西 |

联系方式：在仓里开 issue。我们没有邮件列表，也不声称任何组织背书。
