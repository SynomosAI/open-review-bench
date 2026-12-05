# 检查不许改动它所检查的东西

连着好几轮，在这里跑一遍验收都会留下两个被改动的文件：`uc30/uc30_report.json` 和 `acceptance_report.{json,md}`。两个都是运行时自己写的。影响很小，害处不小：每次本地跑完 `git status` 都是脏的，于是真正的改动和一次运行的残留长得一样，提交前必须先 `git checkout -- uc30/uc30_report.json` 才能得到干净的 diff。有两次，这个习惯正好是"发现真缺陷"和"没发现"之间的差别。

根子在 `uc30/check_uc30.py` 的一行：报告总是写在脚本旁边。对人来说这是合理默认，对检查来说是错误的默认。

## 改了什么

- `python uc30/check_uc30.py --report <path>` 把报告写到指定位置；不给路径仍写在脚本旁，旧习惯不受影响。
- `python acceptance.py --ci --out-dir <dir>` 把两个报告写到 `<dir>`。默认仍是仓库根，因为 `acceptance_report.md` 是可能要被提交的发布物。
- 那个原来读 `uc30/uc30_report.json` 的验收站，改为读它刚写进临时目录的那一份，仓库里的副本不再被运行碰到。

## 让它保持这样的是断言

CI 把整套跑进 `$RUNNER_TEMP`，然后只要检出树里有任何变化就拒绝：

```
git status --porcelain
```

输出非空即失败，并列出路径。这一条是故意钝的：一个更精细的检查（"允许这两个文件变"）会连着七轮都通过，而真正的问题——检查器在悄悄改写自己的证据——一直没人看。

它顺手还能抓住的：以后任何往树里写缓存、探针文件或报告的步骤。抓不住的：写完之后又还原成同样字节的脚本，那会改 mtime 但没有 diff。这一类不值得为它造机制，它在这里也没造成过问题。

## 断言顺带找出的其余写手

把这条检查放到工作流末尾，立刻找出 acceptance 碰不到的四个写手——它们在 CI 里跑，不在 `acceptance.py` 里：

| CI 跑的东西 | 它写的东西 |
| --- | --- |
| `python finance_probe.py` | `finance_report.json`、`finance_report.md` |
| `python uc30/tools/mutation_score.py` | `uc30/tools/mutation_score.json` |
| `python uc30/check_uc30.py --receipt` | `uc30/uc30_receipt.json` |
| `python import_plan.py --selftest` | 一个 `import/` 目录，以及台账路径 |

现在它们都读 `ORB_REPORT_DIR`，设了就写在那里而不是脚本旁边。CI 整个 job 设一次，于是 fork 跑这个工作流拿到的树仍然可 diff。变量不设时每个脚本的行为和以前完全一样——默认值是有意不改的，因为 `acceptance_report.md` 和 `uc30/uc30_receipt.json` 是可能被人有意提交的发布物。

这件事暴露出来的话应该直说：检查这个仓库的 CI，在这几个步骤存在的全部时间里，每次推送都在悄悄改它自己。要是有人从 CI 的检出里提交，他会把一份报告当成一次改动提交上去。

## 这次改动另外暴露的两处缺陷

两处都不在写报告的代码里，而在新变量碰到的地方。

**工作流一个 job 都没跑起来。** 把 `ORB_REPORT_DIR` 放进 job 级 `env:` 并写成 `${{ runner.temp }}`，得到的是一次同一秒开始又结束、零 job 的运行——PyYAML 能解析，GitHub 不能。现在变量由第一步追加进 `$GITHUB_ENV`，那里 `runner.temp` 才真的存在。这个信号值得记住：一次运行的显示名是文件路径 `.github/workflows/selftest.yml` 而不是工作流自己的名字，说明它在任何 job 出现之前就失败了。

**一个环境变量被当成原因码。** `uc30/tools/code_coverage.py` 把 `check_uc30.py` 里所有带引号的大写名字都当原因码收集，于是 `ORB_REPORT_DIR` 被判成 `unreachable`，这一步就红了。现在它和 `UTF_8`、`SHA_256` 一起列在 `NOT_A_REASON` 里，并写清理由。那条检查是尽责的：一个看起来像原因码、却永远不会被任何记录产生的字符串，正是它该发现的东西。

**发布出去的回执也得重生成。** 包校验会拿压缩包里那份回执和构建它的检查器比对；检查器一改，它的 sha256 就变，于是 `uc30/uc30_receipt.json` 和 `uc30/uc30_report.json` 重建了。判定的摘要没有动——动的只是算出它的那个程序的身份。这种改动应当是有意的、摆在明处做的，而不是放着不管让它过期。

## 为什么这是规则不是杂务

要记住的那句是：**一个会改写它所检查之物的检查，不能用来对那件事做报告。** 由运行重新生成的报告文件，不是树里有什么的证据，而是这次运行算出了什么的证据；只有在别处都没漂移时，两者才相等。让运行写到别处，提交进仓库的那一份才有意义。

和本仓 checkpoint 那件事是同一个道理，只是高一层：一个被检查方可无声替换的产物，不是对被检查方的检查。

这条现在是要求 R21，绑在 `acceptance.py` 今天被审的那份字节上。和这里每一行一样，它的裁定是 `UNVERIFIED`：证据是我们自己的运行、单个操作者，没有外人复跑过。