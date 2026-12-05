# 状态，一页说清

今天能用的、证据在哪、还做不到什么。这张表里没有一句形容词是成就声明，每一行都指向别人能跑或能打开的东西。

最后测量：2026-12-05。验收 25 个站点全过；probe 自测 18 项；缺口卡 21 张，2 覆盖 / 11 类似 / 8 范围外。

## 能用的，带证据

| 能力 | 证据 | 你该知道的边界 |
|---|---|---|
| 陌生人在 issue 里说一句，机器一分钟内回 | [#4](https://github.com/SynomosAI/open-review-bench/issues/4) GAP · [#5](https://github.com/SynomosAI/open-review-bench/issues/5) SUBJECT · [#6](https://github.com/SynomosAI/open-review-bench/issues/6) HUMAN · [#10](https://github.com/SynomosAI/open-review-bench/issues/10) EMPTY | 只有字符串匹配；没见过的说法会落到 `HUMAN` |
| 回复形状按情况固定 | [FORMATS.md](FORMATS.md) 四类，形状漂了自测判失败 | 只有四类，别的情况表达不出来 |
| 一个 issue 只回一条，绝不两条 | [#3](https://github.com/SynomosAI/open-review-bench/issues/3) 能看到第二次触发被取消 | 靠的是 `concurrency`，不是脚本本身 |
| 21 张具名缺口卡，每张有主与复跑命令 | [docs/coverage.md](docs/coverage.md) · `python gap-cards/gap_cards.py --selftest` | 2 覆盖 / 11 类似 / 8 范围外——这个数很小 |
| 外部有两人跑过我们发布的单件材料并写了下来 | [#24](https://github.com/SynomosAI/open-review-bench/issues/24) · [#25](https://github.com/SynomosAI/open-review-bench/issues/25) · `python receive/ingest.py --check` | 两份都是未签名的运行报告，各覆盖一件材料；还没有外人在整台上跑过 |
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

2026-12-02，台子在 #12 挂出一份"两条命令、一份回执"的独立跑邀请。到今天，那条 issue 下仍只有我们自己 echo 的一条机器回复，没有外人留话。

但"没人来"这个说法已经不准了。#24 和 #25 两个人确实来了，各自跑了一件材料、写了公开报告——他们没有走 #12 的路径，而是各跑各的。所以诚实的读法是：门是开的，来的人只肯跑"一件材料、一条命令"，不肯跑"整台"。下一版邀请就按他们实际做的事来写：单件材料、一条命令，不再要求整台复跑。至今仍没有人签过名，也没有外人把台子端到端跑过。

## 这不是什么

不是合格证、不是排名、不是对比结论。它就是我们希望外人替我们填的那张表——先自己公开，等某一行写错了，有人能在 issue 里说，而机器会回他。
