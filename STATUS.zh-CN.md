# 状态，一页说清

今天能用的、证据在哪、还做不到什么。这张表里没有一句形容词是成就声明，每一行都指向别人能跑或能打开的东西。

最后测量：2026-12-20，main 提交 3512922699ec908596ec622c3c61654188cc9601，GitHub Actions 运行 50610311132，Linux x86_64、CPython 3.14.4：验收 73/73 站通过，规则 `rules-360849be`（新记录：`acceptance_history/2026-12-20_50610311132/`；不替换已签名的 12-13 报告）。这是同操作者的 CI 运行，不是独立复核，也不是新签名。下面是 2026-12-16 的历史测量：提交 1a452729 加承载本页的修复分支，Linux x86_64 上 CPython 3.12.3，同操作者自跑，已装 `requirements.txt`（cryptography 51.0.1、asn1crypto 1.5.1）：验收 73/73 站通过（`python acceptance.py --ci`），probe 自测 28 项全真。2026-12-15 publish parity 为 FAILED（对 inventory 309 版：19 个未发布、10 个已变），因 12-15 的检查器目录落地时没有冻结、没有需求登记、没有生命周期记录；本分支补齐登记，随后冻结重记清单。下面是 2026-12-14 的历史测量：6709fdda 上验收 73/73、当时 publish parity OK；没装声明依赖时同一棵树读作 65/73，所以 environment 站先点名。下面是 2026-12-05 的历史测量，不是今天的数：验收 25 个站点全过；probe 自测 18 项；缺口卡 21 张，2 覆盖 / 11 类似 / 8 范围外。

## 能用的，带证据

| 能力 | 证据 | 你该知道的边界 |
|---|---|---|
| 陌生人在 issue 里说一句，机器一分钟内回 | [#4](https://github.com/SynomosAI/open-review-bench/issues/4) GAP · [#5](https://github.com/SynomosAI/open-review-bench/issues/5) SUBJECT · [#6](https://github.com/SynomosAI/open-review-bench/issues/6) HUMAN · [#10](https://github.com/SynomosAI/open-review-bench/issues/10) EMPTY | 只有字符串匹配；没见过的说法会落到 `HUMAN` |
| 回复形状按情况固定 | [FORMATS.md](FORMATS.md) 四类，形状漂了自测判失败 | 只有四类，别的情况表达不出来 |
| 一个 issue 只回一条，绝不两条 | [#3](https://github.com/SynomosAI/open-review-bench/issues/3) 能看到第二次触发被取消 | 靠的是 `concurrency`，不是脚本本身 |
| 21 张具名缺口卡，每张有主与复跑命令 | [docs/coverage.md](docs/coverage.md) · `python gap-cards/gap_cards.py --selftest` | 2 覆盖 / 11 类似 / 8 范围外——这个数很小 |
| 本台的外部记录：零 | `python receive/ingest.py --check` 输出"0 receipt(s) in the ledger" | 来过两个外人（#24 拿他自己的标准来求评，#25 跑的是我们另一个仓）；两个都没跑这个台子，本页早前把两条都算成外部记录，是错的，见 REPORTS.md |
| 任意对象的全部历史，一条命令调出 | `python dossier/approval_dossier.py --records records/all.jsonl --subject '<s>'` | 只限已有记录的对象 |
| 席位不能替人签名 | `python human_sign.py selftest`（4 项，含拒绝路径） | 演示钥处处标注"非持有人" |
| 每周自检，不需要任何人在线 | `selftest.yml`，每周一 01:00 UTC | 只跑检查，不写任何东西 |

## 还不能用的

| 缺什么 | 为什么要紧 | 谁能补 |
|---|---|---|
| 持有人的真钥 | 没有它，就还不存在真正的批准 | 持有人本人 |
| 独立见证 | 台子不能自己验证自己 | 与我们无关系的第三方 |
| 外锚确认 | 三份 `.ots` 仍是 pending | 日历时序 |
| 跨 issue 记忆 | 近似重复的说法认不出来 | 加一道确定性相似度 |
| 医疗 12 阶段预设 | 目前只走通一片 | 领域工作，不是写代码 |
| 语义理解 | 换着说法的句子会落到 `HUMAN` | 加模型回退，但必须标明是猜测 |
| 读者统计 | GitHub 只给聚合数：2026-12-05 为 1 star、0 watcher、0 fork | 补不了；也永远不许写"有人读过" |

## 那一次邀请，和谁来了

2026-12-02，台子在 #12 挂出一份"两条命令、一份回执"的独立跑邀请；2026-12-05 缩成一条命令（`python linkcheck.py`，要求 R7），理由写在信里。到今天，那条 issue 下仍只有我们自己 echo 的一条机器回复，没有外人留话。

"没人来"不准，"有人验过我们"也不准。来了两个外人，今天纠正的是他们到底跑了什么：#24 拿他自己的标准（AER-1，他的语料、他的规范化器）来求评，#25 跑的是 `rats-verifier-outcome-fixtures`——我们另一个仓，commit 8140022a。两个都没跑这个台子。所以答案是：来过两个人，跑这个台子的零次，没人签过名，#12 下仍没有外人留言。本页在几个小时内写过相反的话（把邻居的记录算成自己的），这条更正留在正文里而不是删掉：把更正藏起来的页面，比把更正摆出来的页面更不值钱。

## 这不是什么

不是合格证、不是排名、不是对比结论。它就是我们希望外人替我们填的那张表——先自己公开，等某一行写错了，有人能在 issue 里说，而机器会回他。
