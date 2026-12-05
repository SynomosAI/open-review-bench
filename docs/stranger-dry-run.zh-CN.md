# 按邀请原文走了一遍

2026-12-06 记录。这一页记的是：一个人在一个干净目录里，严格照着 `outreach/review-request.md` 走了一遍，不额外做任何它没说的事，并写下哪里不对。**这不是外人实测。** 操作者维护这个仓库，所以这里任何内容都不能记作 R7 需要的那份失败回执；它是一次同一操作者的干跑，凡引用处都这样标注。

## 照着哪一版走

2026-12-05 那版信：一条命令 `python linkcheck.py`，在读者第一次看到的 commit 上跑，然后把回执写进 `claims/outside_receipts.jsonl`。

机器：Windows 10.0.19045，Python 3.13.18，目录在 `%TEMP%` 下，事先无任何缓存。

## 第一步：把仓库拿到手

```
git clone --depth 1 https://github.com/SynomosAI/open-review-bench.git repo
```

22 秒后失败：`fatal: unable to access ... Recv failure: Connection was reset`。

这是这台机器到 `github.com:443` 的路由问题，不是仓库的问题——同一台机器几分钟前用 SSH 推送是通的。记下来是因为：网络受限的读者会撞到同一堵墙，而信里没有说撞上了该怎么办。

信里隐含允许的 zip 路径是通的：

```
https://codeload.github.com/SynomosAI/open-review-bench/zip/refs/heads/main
```

3.3 秒，959,153 字节，解压成一个目录。

## 第二步：跑那条命令

```
python linkcheck.py
```

0.2 秒。五行输出（`pages` 是这次干跑所用 commit 上的页数，每加一页它就变）：

```json
{
  "ok": true,
  "broken": 0,
  "pages": 92
}
```

没有发出任何网络请求。工具自己的说明写着："No network. Pure string and filesystem work, so it can run in CI with no key."

## 干跑发现的两件事

**信描述的是另一条命令。** 信里说它"读树里的对外 URL 清单，逐个抓取，逐行打印"。它什么都不抓。抓取是 `outward_probe.py` 干的事，那是另一个文件，信里从没提。照着信走的外人，会运行一条打印摘要的命令——而他被承诺的是逐行结果，在这类机器上那件事根本不会发生。这可以读成写得潦草，也可以读成没跑过就写了。两种都是问题，所以是改掉而不是解释掉。

**要求里写了交付物做不到的事。** R7 原文是"公开页上的每个链接都以可达状态回应"——那是关于网络的陈述，而 `linkcheck.py` 不开任何 socket。现在 R7 写的是这个文件真正做的事：树里每个相对链接都能解析到一个存在的文件。网络可达留在它真正被测量的地方：`outward_probe.py`，回执列着 83 个 URL。

**请求比信里说的更容易，而这一点从来没写出来。** 不需要网络，是这份邀请最好的性质：它不会因为某个主机被墙、证书过期或超时而失败。旧的那段把这个优点写成了负担，因为它承诺了网络工作。

## 由此改了什么

- `outreach/review-request.md` 与中文版现在写的是真实输出、真实耗时、以及"不开任何 socket"这个事实；两版都点名这一页，也都写明早前那段说的是什么。
- R7 的要求文本与 `review_scope` 重写并重签（`27a567189b09`），理由记在 `requirements/requirements.json`。交付物没变，描述它的句子变了。
- 承载邀请的 GitHub issue 已同步编辑，外人读到的那一份就是改正后的。

## 这一页不成立什么

它不让 R7 变成 `VERIFIED`。判定需要一个不维护本仓的人，而同一个操作者把自己的信跑两遍，仍然是一个操作者。这一页成立的更窄：这封邀请按已发布的形状不可能再更便宜地照着做；它点名的命令在 959 KB 的下载上、离线、五分之一秒跑完；信与代码不一致的两处，现在是同一处。

复跑，在空目录里：

```
curl -L -o orb.zip https://codeload.github.com/SynomosAI/open-review-bench/zip/refs/heads/main
unzip orb.zip && cd open-review-bench-main
python linkcheck.py
```