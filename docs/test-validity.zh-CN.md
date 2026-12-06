# 这套测试值多少

一次全绿的运行，回答的问题比它看起来要窄。v2.3 列出四种成功，并且明说：前两种不得冒充后两种。

| 层级 | 它说的是什么 | 本站状态 | 依据 |
|---|---|---|---|
| ran（跑起来了） | 程序执行没有报错 | PROVEN | `acceptance.py --ci` 跑了 45 站并打印了计数 |
| completed（跑完了） | 规定的步骤走完 | PROVEN | 45 of 45 通过，且在没有 `.git` 的 zip 里读出同一个计数 |
| valid（测的是那件事） | 测试确实测量了它声称的能力 | NOT_TESTABLE | 不存在有标注、有总体的样本；每一条夹具都是写检查器的那只手写的 |
| credible（结论站得住） | 结论经过独立复核 | NOT_REFERENCED | `claims/outside_receipts.jsonl` 里 0 行 |

只有前两项是一次运行能证明的。后两项不是"再跑一次"能到达的，把它们和前面放进同一张表、而不是放进脚注，这就是全部要点。

## 十项测试质量，洞留在明处

`validity/acceptance.validity.json` 十项全写。三项 measured，七项 `UNKNOWN`，而工具拒绝给 `UNKNOWN` 挂一个数字。

| 项 | 类型 | 值 |
|---|---|---|
| coverage 覆盖率 | measured | 109 个脚本中 44 个被某条要求管辖 |
| repeat_consistency 重复一致性 | measured | 2 条记录运行，36 站，36 一致，0 不同 |
| environment_sensitivity 环境敏感性 | measured | 已比较 windows 与 ubuntu；macOS、ARM、python 3.10、离线机器未覆盖 |
| representativeness 样本代表性 | UNKNOWN | 没有定义总体，样本也就无从代表 |
| stability 稳定性 | UNKNOWN | 没有重复抽样，就没有方差可报 |
| false_positive_rate 误报率 | UNKNOWN | 没有"已知合格"的分母 |
| false_negative_rate 漏报率 | UNKNOWN | 没有带真值的"已知不合格"分母 |
| cost 成本 | UNKNOWN | 墙钟时间会被打印，但没有任何一次运行记录它，写出来的数只能是回忆 |
| adversarial_robustness 对抗鲁棒性 | UNKNOWN | 夹具数按脚本打印、从不汇总，汇总数就只能手打 |
| external_reproduction 外部复现 | UNKNOWN | 零个外部方；两次矩阵运行是同一位操作者 |

一份报出十个数字的质量章节，通常有九个是凭记忆写的。七个 `UNKNOWN` 是这个仓库今天诚实的形状；在项目之外有人抽出一份不是我们抽的样本之前，它都会是这个形状。

## 四类基准，各自有版本、有重跑方式

| 类别 | 名称 | 重跑 |
|---|---|---|
| 正常 | 验收运行 | `python acceptance.py --ci` |
| 对抗 | 拒绝夹具 | `python interop/merge.py --selftest` |
| 边界 | 两台机器跑同一批站 | `python envmatrix/matrix.py --compare` |
| 回归 | 页面上重打的数字 | `python docs/number_check.py --check` |

每一项都以它运行时的提交为版本，每一项都给出一条读者不必问我们就能跑的命令。

## v2.3 七条验收，逐条

| 目标 | 状态 | 为什么 |
|---|---|---|
| 测试用例有明确的预期 | PROVEN | 每一站都打印它期望什么、得到什么 |
| 负向样本能发现预期问题 | PROVEN | 站 47 在磁盘上重跑三份故意写坏的声明，每一份都必须被拒 |
| 故意植入的已知缺陷能被识别 | PARTIAL | 缺陷由写检查器的同一只手植入 |
| 改规则后能跑回归 | PROVEN | 每次重签重绑一个 sha256，数字清扫重读页面 |
| 结果能在声明的环境中复现 | PARTIAL | windows 与 ubuntu 在 36 站上一致；两次运行同一位操作者 |
| 外部人员能审查测试方法 | BLOCKED | 方法是公开的，但没人读过：记录在案的外部复核为 0 |
| 质量不足时拒绝高置信度结论 | PROVEN | 回执文件为空时，B 部分印不出 `credible` |

四条成立、两条部分、一条被堵死。被堵死的那条，正是这份文档的主题。

## 这不能证明什么

它不能证明某一站的"预期"就是对的预期。预期与检查出自同一只手，还没有第二只手读过其中任何一个。它也没有把 `E2` 变成 `E3`：报告仍然写着 `NOT_GRANTED`，外部记录计数仍然是 0。

要留住的一句：一份说不出自己这套测试值多少的报告，是在要求被信任，而不是被阅读。

<small>This page is a translation of [test-validity.md](test-validity.md); the English page is the one that gets reviewed.</small>