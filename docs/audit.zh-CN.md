# 这份审计，以及它值多少

演进计划第一阶段要的是一份陌生人能重复的只读审计。数字本来就有——`acceptance.py --ci` 会写 `acceptance_report.json`——但没人把它变成计划点名的那六个文件，所以"外部开发者能不能跑一遍、看见发生了什么"的答案，一直是一堆 markdown。

`audit.py --write` 读真正写下来的那份报告，生成：

```
audit/environment.json           解释器、平台、提交、站数
audit/test-results.json          每站一行，判定与细节
audit/test-results.md            同样一张表，给人读
audit/reproducibility-report.md  怎么重跑，以及 commit 字段能证明什么、不能证明什么
audit/dependency-report.md       每个声明的依赖与它解析到的版本
audit/security-findings.md       五项会跑的检查，各自不覆盖什么
```

`audit.py --check` 会拒绝跑偏的审计：缺文件、只在一边出现的站、判定不一致、或者某个通过的站细节为空。

## 两件它故意不做的事

它不重跑整套。重跑会得到第二个结果，可能与第一个不同，于是两份文档都声称描述同一次运行。它描述磁盘上的报告；报告来自一次执行。

它不把自己说成独立证据。文件里明写 `E2`：维护者跑的自动化测试，任何人可重复。`E3` 要别人复跑，`E4` 要别人评审。本台的外部记录仍是 0，一个 audit 目录不会改变它。
