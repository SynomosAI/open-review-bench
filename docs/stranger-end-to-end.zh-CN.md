# 把外人的路走到底

[stranger-dry-run](stranger-dry-run.zh-CN.md) 那次干跑停在第一条命令上：树取得下来，`linkcheck.py` 有回答。这正是信里要求的全部，所以停在那里是忠于信的。但它不忠于信背后那个问题——**一个不是我们的人，能不能让这整台机器跑起来？**

2026-12-06 我把这条路走完了：一个空目录，一台从没放过这个仓库的机器。**这仍然不是外部运行**：操作者就是仓库维护者，所以这里没有任何东西能计入 R7 或任何一行。它是一次同操作者对"外人会走的路"的走查，而它产出的东西是这条路一直在藏的一个缺陷。

## 步骤与代价

机器：Windows 10.0.19045，Python 3.13.18，空的 `%TEMP%` 目录。

| 步骤 | 命令 | 耗时 | 结果 |
| --- | --- | --- | --- |
| 取件 | `codeload.github.com/SynomosAI/open-review-bench/zip/refs/heads/main` | 3.8 秒 | 997,963 字节，sha256 `bdc7c61298c1e5bd…`，351 个文件 |
| 解压 | `Expand-Archive` | 3.6 秒 | 一个目录，没有 `.git` |
| 隔离 | `python -m venv .venv` | 6.2 秒 | Python 3.13.18 |
| 装依赖 | `.venv\Scripts\python -m pip install -r requirements.txt` | 5.0 秒 | `cryptography` 51.0.1 |
| 跑 | `.venv\Scripts\python acceptance.py --ci --out-dir ..\acc` | 41.5 秒 | **25 站里过了 24 站** |

二十四是那个有意思的数。信里说 zip 这条路没问题；真走它的读者，第一次全套跑就会撞上一站红，而且没有任何办法判断是这台机器的问题还是他那份副本的问题。

## 失败的那一站，以及为什么

`packet provenance`——`a_fresh_statement_for_a_file_passes` 返回 false。那个工具为一个包生成 in-toto 语句，语句里用 `git rev-parse HEAD` 记下它出自哪个 commit。codeload 的 zip 没有 `.git`，这条命令什么都不打印，语句里 commit 是空的，于是工具自己的校验拒绝它：*"no commit is recorded"*。

工具拒绝得对。错的是那份语句在无 git 的副本里根本造不出来。那一站跟这台机器对不对无关——机器是好的——它全部关于一个假设：这个仓库的副本是一个 git 检出。

## 修法，以及它在诚实上要付的代价

`commit_id()` 现在返回一对：commit，以及它从哪来。检出里有 git，答案就是 `git`，与以前一样。没有，就从 `publish/inventory.json` 读——那是随树发布的、在发布时冻结的文件——并在语句里写 `commit_source: "publish/inventory.json"`。

第二个来源是副本自带的自述，不是从副本自身历史里读出的事实。两者不等价，所以这个字段存在、而不是被悄悄填上：读者能看见自己看的是哪一个。校验器拒绝任何它不能按名字识别的 `commit_source`，于是这个区分不会被后来的编辑抹掉。

自检加了两条：commit 取自随包文件的语句通过；写了别的来源名的语句被拒。验收站的期望条数从 6 变成 8。

## 复跑

同一目录，只换掉两个文件，别的不动：

```
25 of 25 stations passed -> ...\acc2\acceptance_report.md
```

这条路于是从头到尾立得住：998 KB 的 zip、五秒装依赖、四十一秒计算、运行期间不碰网络、全程没有 git。这就是信里"可选第二件事"现在可以要求的东西。

## 这仍然不是什么

它不是"别人能跑"的证据。它是"没有 git 检出的副本不是二等副本"的证据——一小时前这句是假的，现在是真的。信里要的那种失败回执仍然没人寄来过：**本台的对外记录仍是 0。**

一个读者在一台我们从没见过的机器上把这五步跑一遍，就能把这一页从描述变成检查。那个人正是 `outreach/review-request.md` 在等的。